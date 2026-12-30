"""Stop only the server started by this launcher via a private, one-use file."""
import asyncio
import secrets
import sys
from pathlib import Path

import uvicorn

from app.core.config import ROOT


async def main():
 port=int(sys.argv[1])
 folder=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT
 stop=folder/".studio.stop.local"
 token=secrets.token_hex(16)
 pid=folder/".studio.pid.local"
 server=uvicorn.Server(uvicorn.Config("app.main:app",host="127.0.0.1",port=port,access_log=False))
 async def listen():
  while not server.started:await asyncio.sleep(.25)
  pid.write_text(token,encoding="utf8")
  print(f"Studio ready at http://127.0.0.1:{port}",flush=True)
  while not server.should_exit:
   if stop.is_file() and stop.read_text(encoding="utf8").strip()==token:
    server.should_exit=True
    stop.unlink(missing_ok=True)
   await asyncio.sleep(.4)
 observer=asyncio.create_task(listen())
 try:await server.serve()
 finally:
  observer.cancel()
  if pid.exists() and pid.read_text(encoding="utf8")==token:pid.unlink()
if __name__=="__main__":asyncio.run(main())
