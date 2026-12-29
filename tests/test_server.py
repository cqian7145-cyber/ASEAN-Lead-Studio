"""Run python -m unittest discover -s tests -v from Studio. No paid requests."""

from pathlib import Path
import sys
import tempfile
import unittest
import threading
import http.client
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server as s


class Studio(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        mockdb = patch.object(s, "DB", Path(self.tmp.name) / "test.db")
        mockdb.start()
        self.addCleanup(mockdb.stop)
        keys = patch.dict(s.SECRETS, {k: "test-key" for k in s.SECRETS})
        keys.start()
        self.addCleanup(keys.stop)
        s.init()

    def test_conflict_isolation(self):
        body = dict(leads=[], suppliers=[], events=[], quotes=[])
        p = {"version": 0, "data": body}
        self.assertEqual(s.save("demo", p)["version"], 1)
        self.assertIsNone(s.state("live")["data"])
        self.assertRaises(s.Conflict, s.save, "demo", p)
        self.assertEqual(s.state("demo")["data"], body)

    @patch("server.call")
    def test_osm(self, call):
        call.return_value = {
            "elements": [
                dict(
                    id=24,
                    type="node",
                    tags={"name": "ABC", "contact:email": "hello@sample.example"},
                )
            ]
        }
        r = s.search(dict(provider="OSM", city="吉隆坡", industry="美业用品"))[0]
        self.assertEqual(r["email"], "hello@sample.example")
        self.assertIn("3.14,101.69", call.call_args.args[1])
        self.assertEqual(r["url"], "https://www.openstreetmap.org/node/24")

    @patch("server.call")
    def test_search(self, call):
        call.return_value = {
            "results": [
                dict(title="ABC", url="https://shop.example", content="New branch")
            ]
        }
        p = dict(query="test", provider="TAVILY", count=350)
        self.assertEqual(s.search(p)[0]["title"], "ABC")
        self.assertEqual(call.call_args.args[1]["max_results"], 20)
        with patch.object(s, "SEARX", "http://localhost:8080"):
            s.search(dict(p, provider="SEARX"))
            self.assertIn("format=json", call.call_args.args[0])

    @patch("server.call")
    def test_extract(self, call):
        for u in [
            "javascript:alert(1)",
            "http://localhost",
            "http://127.0.0.1",
            "ftp://abc.de",
        ]:
            self.assertRaises(ValueError, s.validate, u)
        call.return_value = {"results": [{"raw_content": "Open"}]}
        self.assertEqual(s.extract(dict(url="https://shop.example"))["content"], "Open")
        call.return_value = {"data": {"markdown": "Open 2"}}
        self.assertEqual(
            s.extract(dict(url="https://shop.example", provider="FIRECRAWL"))[
                "content"
            ],
            "Open 2",
        )

    @patch("server.call")
    def test_models(self, call):
        for provider in s.MODELS:
            call.return_value = dict(
                choices=[
                    dict(message={"content": '{"en":"shop","zh":"商店","ms":"kedai"}'})
                ]
            )
            p = dict(provider=provider, task="plan", input="商店")
            self.assertEqual(s.ai(p)["output"]["en"], "shop")
            self.assertIn("chat/completions", call.call_args.args[0])
            self.assertIn("kedai", s.ai(dict(p, task="reply"))["output"])

    @patch("server.extract")
    def test_monitor(self, extract):
        j = s.jobs(
            "live",
            dict(
                action="create",
                url="https://shop.example",
                provider="TAVILY",
                title="a",
                hours=1,
            ),
        )["jobs"][0]
        extract.return_value = {"url": j["url"], "content": "A"}
        s.tick()
        self.assertEqual(len(s.jobs("live", {})["inbox"]), 1)
        self.assertFalse(s.jobs("demo", {})["inbox"])
        s.jobs("live", dict(action="run", id=j["id"]))
        s.tick()
        self.assertEqual(len(s.jobs("live", {})["inbox"]), 1)
        extract.return_value["content"] = "new branch"
        s.jobs("live", dict(action="run", id=j["id"]))
        s.tick()
        self.assertEqual(len(s.jobs("live", {})["inbox"]), 2)
        s.jobs("live", dict(action="toggle", id=j["id"]))
        self.assertEqual(s.jobs("live", {})["jobs"][0]["active"], 0)
        s.jobs("live", dict(action="remove", id=j["id"]))
        self.assertEqual(len(s.jobs("live", {})["inbox"]), 0)

    def test_http(self):
        srv = s.ThreadingHTTPServer(("127.0.0.1", 0), s.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        c = http.client.HTTPConnection(*srv.server_address, timeout=4)
        for headers, expected in [
            ({}, 403),
            ({"Origin": "https://another.example", "X-Studio": "1"}, 403),
            ({"X-Studio": "1"}, 200),
        ]:
            c.request("POST", "/api/config", "{}", headers)
            r = c.getresponse()
            self.assertEqual(r.status, expected)
            self.assertNotIn(b"test-key", r.read())
        c.request("GET", "/studio.sqlite3")
        self.assertEqual(c.getresponse().status, 404)
        c.close()


if __name__ == "__main__":
    unittest.main()
