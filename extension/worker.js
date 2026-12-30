chrome.storage.local.setAccessLevel({ accessLevel: "TRUSTED_CONTEXTS" });
async function api(path, body) {
  const { base, token } = await chrome.storage.local.get(["base", "token"]);
  if (!base || !token) throw Error("请先在插件设置中配置连接");
  const r = await fetch(base + "/api/v1/" + path, {
    method: body ? "POST" : "GET",
    redirect: "error",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + token,
    },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw Error(data.detail || "请求失败");
  return data;
}
async function handle(m, sender) {
  const panel = sender.url === chrome.runtime.getURL("panel.html");
  if (panel && m.type === "me") return api("me");
  if (panel && ["sku", "lead"].includes(m.type))
    return api(
      m.type === "sku" ? "sourcing/skus" : "companies/capture",
      m.data,
    );
  if (!sender.url?.startsWith("https://web.whatsapp.com/") || !sender.tab)
    throw Error("来源无效");
  const key = "pending_" + sender.tab.id;
  if (m.type === "draft") {
    if (!/^\d{8,15}$/.test(m.phone))
      throw Error("请从工作台打开聊天，或显示当前联系人号码");
    const msg = (await api("messages")).find(
      (v) =>
        v.status === "pending" &&
        v.channel === "WhatsApp" &&
        v.phone.replace(/\D/g, "") === m.phone,
    );
    if (!msg) throw Error("当前号码没有草稿");
    await chrome.storage.session.set({ [key]: { id: msg.id, phone: m.phone } });
    return { text: msg.draft };
  }
  if (m.type === "confirmed") {
    const item = (await chrome.storage.session.get(key))[key];
    if (!item || m.phone !== item.phone) throw Error("聊天已改变");
    const msg = (await api("messages")).find(
      (v) =>
        v.id === item.id &&
        v.channel === "WhatsApp" &&
        v.phone.replace(/\D/g, "") === m.phone,
    );
    if (!msg) throw Error("草稿已改变");
    await api("messages/" + item.id + "/approve", {});
    await chrome.storage.session.remove(key);
    return { ok: true };
  }
  throw Error("操作无效");
}
chrome.runtime.onMessage.addListener((message, sender, reply) => {
  handle(message, sender)
    .then(reply)
    .catch((e) => reply({ error: e.message }));
  return true;
});
