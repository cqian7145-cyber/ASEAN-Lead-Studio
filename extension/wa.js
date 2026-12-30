(() => {
  const button = document.createElement("button");
  button.id = "asean-compose";
  const show = (s) => {
    button.textContent = s;
  };
  show("ASEAN · 获取破冰草稿");
  document.body.append(button);
  const editor = () =>
    document.querySelector('#main footer [contenteditable="true"]');
  const header = () => document.querySelector("#main header")?.innerText || "";
  const phone = () =>
    (
      (header().match(/\+\d[\d \-()]{6,18}\d/) || [])[0] ||
      new URL(location.href).searchParams.get("phone") ||
      ""
    ).replace(/\D/g, "");
  let active;
  button.onclick = async () => {
    const id = phone(),
      box = editor(),
      name = header();
    if (!box || !id) return show("请从工作台打开带号码的会话");
    const v = await chrome.runtime.sendMessage({ type: "draft", phone: id });
    if (v.error) return show(v.error);
    if (name !== header() || id !== phone())
      return show("会话已切换，重新获取");
    if (box.innerText.trim() && box.innerText.trim() !== v.text.trim())
      return show("请先处理现有输入");
    if (!box.innerText.trim()) {
      box.focus();
      document.execCommand("insertText", false, v.text);
    }
    if (box.innerText.trim() !== v.text.trim())
      return show("预填失败，请手动核对");
    active = { name, id, text: v.text.trim() };
    show("请核对后手动点击发送");
  };
  document.addEventListener(
    "click",
    (e) => {
      if (
        !active ||
        !e.isTrusted ||
        active.name !== header() ||
        active.id !== phone() ||
        editor()?.innerText.trim() !== active.text
      )
        return;
      const btn = e.target.closest(
        "#main footer button,#main footer [role=button]",
      );
      if (
        !btn?.querySelector('[data-icon*="send"]') &&
        !/send|发送/i.test(btn?.ariaLabel || "")
      )
        return;
      const current = active;
      active = null;
      setTimeout(async () => {
        if (header() !== current.name || !editor() || editor().innerText.trim())
          return show("未确认发送，请手动记录");
        const res = await chrome.runtime.sendMessage({
          type: "confirmed",
          phone: current.id,
        });
        show(res.error || "跟进已记录");
      }, 800);
    },
    true,
  );
})();
