(() => {
  const text = document.body.innerText;
  const hrefs = Array.from(document.links, (a) => a.href);
  const meta = (k) =>
    document.querySelector('meta[property="' + k + '"]')?.content;
  const name = (
    document.querySelector("h1")?.innerText ||
    meta("og:title") ||
    document.title
  )
    .trim()
    .slice(0, 300);
  const url = location.href;
  if (!/(^|\.)1688\.com$/.test(location.hostname)) {
    const contacts = [
      ...new Set([
        ...(text.match(
          /[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}|\+?(?:6[05]|01)[\d() -]{7,17}\d/g,
        ) || []),
        ...hrefs.filter((l) =>
          /^(tel:|mailto:|https?:\/\/(wa\.me|wa\.link|api\.whatsapp\.com)\/)/i.test(
            l,
          ),
        ),
      ]),
    ];
    return {
      sku: false,
      data: {
        name,
        website: url,
        city: "",
        fact: [String(getSelection()), ...contacts].join("\n").slice(0, 48000),
      },
    };
  }
  const tiers = [];
  for (const el of document.querySelectorAll(
    '[class*="ladder"],[class*="step-price"],[class*="price-range"],[class*="price-item"],tr',
  )) {
    const s = el.innerText || "",
      qty = s.match(/(\d+)\s*(?:[-~至]\s*\d+)?\s*(件|个|套|只|起批|起订)/),
      price = s.match(/[¥￥]\s*(\d+(?:\.\d+)?)/);
    if (qty && price && !tiers.some((t) => t.qty === +qty[1]))
      tiers.push({ qty: +qty[1], unit_cost: +price[1] });
  }
  const found = text.match(
    /(?:包装尺寸|外箱尺寸|箱规|包装规格)\s*[:：]?\s*([\d.]+)\s*[×xX*]\s*([\d.]+)\s*[×xX*]\s*([\d.]+)\s*(cm|mm|厘米|毫米)?/i,
  );
  const weight = text.match(
    /(?:单件毛重|单品重量|毛重|重量)\s*[:：]?\s*([\d.]+)\s*(kg|千克|公斤|g|克)/i,
  );
  const size = (i) =>
    found ? +found[i] / (/mm|毫米/i.test(found[4]) ? 10 : 1) : "";
  const image =
    meta("og:image") ||
    document.querySelector('[class*="gallery"] img, [class*="main-image"] img')
      ?.src ||
    "";
  return {
    sku: true,
    data: {
      name,
      image: image.startsWith("//") ? "https:" + image : image,
      factory_source_url: url,
      moq:
        text.match(/(\d+)\s*(?:件|个|套)?\s*起(?:订|批)/)?.[1] ||
        tiers[0]?.qty ||
        "",
      unit_cost:
        tiers[0]?.unit_cost || text.match(/[¥￥]\s*([\d.]+)/)?.[1] || "",
      tiers: JSON.stringify(tiers),
      weight_kg: weight
        ? +weight[1] / (/^(g|克)$/i.test(weight[2]) ? 1000 : 1)
        : "",
      length: size(1),
      width: size(2),
      height: size(3),
      carton:
        Number(text.match(/(?:装箱数|装箱量|每箱)\s*[:：]?\s*(\d+)/)?.[1]) ||
        "",
    },
  };
})();
