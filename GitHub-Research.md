# ASEAN Lead Studio｜15 个 GitHub 仓库复用研究

2026-12-29 · 新加坡与马来西亚 · 个人经营版

## 结论

第一笔订单最需要解决三个问题。找到有公开经营信号的公司，确认采购窗口和规格，测算能否在起订量、物流与付款条件下盈利。建议先跟进有公开分店计划的中小连锁，再去比较供应商。对大型连锁先问清集中采购和供应商准入，避免先报无法兑现的价格。

| 场景 | 选择 | 取舍 |
|---|---|---|
| 搜索与来源 | Tavily、SearXNG、Overpass、授权 CSV | 文本结果只是候选。收录前核对官网和商家身份 |
| 补全与证据 | 原文规则、Tavily Extract、Firecrawl | 不猜邮箱。来源冲突时复核，保留可信字段 |
| 决策与交易 | 本机 SQLite、可解释评分、按需 DeepSeek / Gemini | 提示与计算分离，金额按录入成本计算，生成稿需审阅 |
| 验收 | Playwright、本地接口测试 | 验证完整业务路径，未使用真实密钥产生付费调用 |

本次通过 GitHub 读取各项目默认分支的源码、说明与许可文件。下列短码是所读文件的 Git blob SHA 前八位，标识文件内容，并非仓库提交号。链接随分支更新。未把关注数作为选型依据，也没有运行或审计全部上游仓库。许可摘要用于工程筛选，发布或商业化之前应按实际使用版本复核。

## 逐项复用清单

### 1. [Firecrawl](https://github.com/firecrawl/firecrawl) · 已接接口

**可复用部分**　通过 v2/scrape 提交已授权 URL，接收 markdown 与 metadata，在本地提取联系方式。scrapeController 是服务端入口，带鉴权和限流上下文，不能只拷一个函数。

**落地与边界**　优先读联系页，必要时读产品或批发页。动态页面有额外成本。保留最终 URL 和提取时间，失败时允许粘贴原文。

[apps/api/src/controllers/v2/scrape.ts](https://github.com/firecrawl/firecrawl/blob/main/apps/api/src/controllers/v2/scrape.ts) · `ea9f8d7d`　|　[AGPL-3.0（仓库根）](https://github.com/firecrawl/firecrawl/blob/main/LICENSE) · `c3670aec`

### 2. [n8n](https://github.com/n8n-io/n8n) · 可选外部编排

**可复用部分**　用 Schedule Trigger 触发 HTTP Request，再接条件分支与错误通知。节点源码封装了版本，复用对象应为完整节点和工作流。

**落地与边界**　少量任务由本机进程调度。开放给付费客户使用前另审授权，特别是 .ee 文件。不要暴露本机服务到公网。

[packages/nodes-base/nodes/HttpRequest/HttpRequest.node.ts](https://github.com/n8n-io/n8n/blob/master/packages/nodes-base/nodes/HttpRequest/HttpRequest.node.ts) · `2a175a54`　|　[Sustainable Use License，另含企业例外](https://github.com/n8n-io/n8n/blob/master/LICENSE.md) · `f85f59ba`

### 3. [Browser Use](https://github.com/browser-use/browser-use) · 人工辅助

**可复用部分**　当前入口导出 Agent，支持把任务交给浏览器代理，读取 final_result。可用于人工确认后的交互式目录研究。

**落地与边界**　代理会执行代码，只放在隔离环境，限定网站、时间与权限。结果需要原始证据。首版不接管个人浏览器。

[browser_use/__init__.py](https://github.com/browser-use/browser-use/blob/main/browser_use/__init__.py) · `69bae8b1`　|　[MIT](https://github.com/browser-use/browser-use/blob/main/LICENSE) · `1ea3836c`

### 4. [Playwright](https://github.com/microsoft/playwright) · 已用于验收

**可复用部分**　用 Chromium、Locator 和按角色定位的点击、输入与断言，覆盖导入、画像、报价和成交。还可在获准访问的动态站点内等候目标元素。

**落地与边界**　测试与生产采集分离。只在开发机需要浏览器依赖，避免给用户增加安装负担。

[packages/playwright-core/src/client/locator.ts](https://github.com/microsoft/playwright/blob/main/packages/playwright-core/src/client/locator.ts) · `b8200dbe`　|　[Apache-2.0](https://github.com/microsoft/playwright/blob/main/LICENSE) · `df112373`

### 5. [Crawl4AI](https://github.com/unclecode/crawl4ai) · 可选本地采集

**可复用部分**　AsyncWebCrawler 的异步上下文和 arun 可供本地 worker 使用。将每次读取的 markdown、成功标志和来源 URL 归一后传入解析流程。

**落地与边界**　大量获准页面才值得安装浏览器。保留站点级限速，使用前阅读 LICENSE 末尾 Attribution Requirement，并按其指定位置和原文署名。

[crawl4ai/async_webcrawler.py](https://github.com/unclecode/crawl4ai/blob/main/crawl4ai/async_webcrawler.py) · `c8c4153e`　|　[Apache-2.0 正文附加署名要求](https://github.com/unclecode/crawl4ai/blob/main/LICENSE) · `ade44a78`

### 6. [Scrapy](https://github.com/scrapy/scrapy) · 可选目录采集

**可复用部分**　CrawlSpider、Rule 和链接提取器适合固定结构、允许自动读取的商协会或展会目录。解析回调输出一行一家公司。

**落地与边界**　把目录详情页放在 source，官网放在 website。限制域名、翻页与频率，先做一页样本验证，勿把整页会员当成同一家公司。

[scrapy/spiders/crawl.py](https://github.com/scrapy/scrapy/blob/master/scrapy/spiders/crawl.py) · `8b1b7b61`　|　[BSD-3-Clause](https://github.com/scrapy/scrapy/blob/master/LICENSE) · `4d0a0863`

### 7. [Twenty CRM](https://github.com/twentyhq/twenty) · 架构参考

**可复用部分**　CompanyWorkspaceEntity 可用于核对 name、domainName、address 等字段。团队化后优先经独立服务或 SDK 对接 Company、Person 和 Opportunity。

**落地与边界**　本地数据库承担跟进与订单，暂不双写。迁移时新增外部 ID 映射，避免把一次报价当成多个客户。

[packages/twenty-server/src/modules/company/standard-objects/company.workspace-entity.ts](https://github.com/twentyhq/twenty/blob/main/packages/twenty-server/src/modules/company/standard-objects/company.workspace-entity.ts) · `6ed2f0c5`　|　[主体 AGPL-3.0，部分包 MIT，企业文件另计](https://github.com/twentyhq/twenty/blob/main/LICENSE) · `7f79939e`

### 8. [Streamlit](https://github.com/streamlit/streamlit) · 可选内部分析

**可复用部分**　Arrow 数据表组件可快速实现内部表格核验，配合 dataframe、data_editor 和 download_button 复核待确认数据。

**落地与边界**　主界面需在多个视图保留当前公司和报价，使用浏览器原生界面。后期分析可用只读导出的 CSV，避免双向编辑冲突。

[lib/streamlit/elements/arrow.py](https://github.com/streamlit/streamlit/blob/develop/lib/streamlit/elements/arrow.py) · `a31d6820`　|　[Apache-2.0](https://github.com/streamlit/streamlit/blob/develop/LICENSE) · `57bc88a1`

### 9. [SearXNG](https://github.com/searxng/searxng) · 已接接口

**可复用部分**　使用自托管 /search，指定 q、format=json，读取 results 的 title、url 和 content。需在实例配置启用 JSON 格式。

**落地与边界**　仅由本机环境变量配置可信实例。403 或 HTML 返回应提示配置错误。上游引擎的使用条件仍需核对。

[searx/webapp.py](https://github.com/searxng/searxng/blob/master/searx/webapp.py) · `5a35b1a8`　|　[AGPL-3.0 或更新版本](https://github.com/searxng/searxng/blob/master/LICENSE) · `dba13ed2`

### 10. [Google LangExtract](https://github.com/google/langextract) · 架构参考

**可复用部分**　extract 支持提供 prompt_description、examples、model_id 和 text_or_documents。适合标注询价数量、规格、交付时间等原文片段。

**落地与边界**　先用原文子串校验和确定性规则。积累人工标注后再引入抽取框架，按字段统计证据命中及误报率。

[langextract/extraction.py](https://github.com/google/langextract/blob/main/langextract/extraction.py) · `bec15fd7`　|　[Apache-2.0](https://github.com/google/langextract/blob/main/LICENSE) · `d6456956`

### 11. [Reacher](https://github.com/reacherhq/check-if-email-exists) · 按需采用

**可复用部分**　Rust 核心可返回语法、域名、邮件服务器和可投递性相关信息。可用作独立校验服务，保留未知、不可投递等状态。

**落地与边界**　本版只校验格式与来源，不主动探测第三方邮箱。可投递不代表采购意向或联系许可。历史版本要另查授权。

[core/src/lib.rs](https://github.com/reacherhq/check-if-email-exists/blob/master/core/src/lib.rs) · `83c0feba`　|　[MIT（本次查看的根许可及 core 清单）](https://github.com/reacherhq/check-if-email-exists/blob/master/LICENSE.md) · `e3d42ba6`

### 12. [Google Maps Scraper](https://github.com/gosom/google-maps-scraper) · 仅做字段参考

**可复用部分**　gmaps.Entry 的结构和序列化思路可用于标准化地址、网站、业务类型和来源标识。

**落地与边界**　软件许可与内容使用权限分开判断。未启用批量地图下载。用有权处理的目录、企业网站或 OSM 数据。

[gmaps/entry.go](https://github.com/gosom/google-maps-scraper/blob/main/gmaps/entry.go) · `d5e24555`　|　[MIT](https://github.com/gosom/google-maps-scraper/blob/main/LICENSE) · `3370b025`

### 13. [Fire Enrich](https://github.com/firecrawl/fire-enrich) · 重点架构参考

**可复用部分**　app/api/enrich/route.ts 处理 rows、fields、emailColumn、取消和输入检查。AgentEnrichmentStrategy.enrichRow 是单行补全入口，配有跳过列表。

**落地与边界**　将行键改为本地企业 ID，先取来源，再补公开渠道，再推断商品。先缓存和去重，再分配模型预算。该路由依赖 Next.js、配置与模型服务，不能直接作为 Python 库导入。

[lib/strategies/agent-enrichment-strategy.ts](https://github.com/firecrawl/fire-enrich/blob/main/lib/strategies/agent-enrichment-strategy.ts) · `3b95894e`　|　[MIT](https://github.com/firecrawl/fire-enrich/blob/main/LICENSE) · `1d439d1a`

### 14. [Overpass API](https://github.com/drolbr/Overpass-API) · 已接接口

**可复用部分**　复用 Overpass QL 查询能力，按城市中心小半径查询带 name 的 nwr，按 shop、amenity 或 leisure 筛选并返回 tags 和 center。

**落地与边界**　查询受公共实例容量约束，按需执行。保留对象 URL 及贡献者署名，核实后再开发客户。地图底图使用单独的 Natural Earth 数据。

[src/overpass_api/statements/query.cc](https://github.com/drolbr/Overpass-API/blob/master/src/overpass_api/statements/query.cc) · `76b2d190`　|　[AGPL-3.0 或更新版本，数据另按 ODbL](https://github.com/drolbr/Overpass-API/blob/master/COPYING) · `dba13ed2`

### 15. [Firecrawl Workflows](https://github.com/firecrawl/firecrawl-workflows) · 流程参考

**可复用部分**　当前目录包含 firecrawl-lead-gen 与 firecrawl-lead-research 两份工作说明，分别处理找新企业和补既有名单，可用于定义代理的交付字段与验收清单。

**落地与边界**　没有把说明文件当成本地执行引擎。运行时按任务记录证据、时间、错误及新增结果，发信由人工决定。

[skills/firecrawl-lead-gen/SKILL.md](https://github.com/firecrawl/firecrawl-workflows/blob/main/skills/firecrawl-lead-gen/SKILL.md) · `1be5b7df`　|　[ISC](https://github.com/firecrawl/firecrawl-workflows/blob/main/LICENSE) · `ee221a21`

## 在这套工作台中怎样使用

1. 客户发现先运行本地搜索，检查生成的英语、中文、马来语关键词和国家、行业限制。联网结果逐条查看源站。不要把所在城市、企业类型的查询条件直接当成已核实事实。
2. 对允许读取的企业官网，依次读取联系页、产品页和合作页。相同域名或相同公开邮箱可能指向同一企业，连锁分店要复核。资料来源、信号时间、人工核验和客户的真实回复分别记录。
3. 采购公告、分店计划、新品和展会等信号用于制定下一步问题。先询问现有供应商、数量、材质、送达地区和采购周期，再发供应商询价。标记拒绝后停止跟进。
4. 报价时先对比同口径的单价、起订量和物流，再计入定制、税费、收款费用和汇率。客户可见的报价不得带出内部成本。成交后用实收、实际总成本核算已实现利润。
5. 小样本要同时看分子和分母。分行业、产品和话术比较，先排除样本极少的组，再把表现较好的产品带回下一轮搜索。模型不自行修改权重。

## 进一步核对

- [Fire Enrich 路由](https://github.com/firecrawl/fire-enrich/blob/main/app/api/enrich/route.ts)、[Firecrawl Lead Research](https://github.com/firecrawl/firecrawl-workflows/blob/main/skills/firecrawl-lead-research/SKILL.md)、[Reacher core 清单](https://github.com/reacherhq/check-if-email-exists/blob/master/core/Cargo.toml)
- [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search) 和 [Extract](https://docs.tavily.com/documentation/api-reference/endpoint/extract)、[Firecrawl Scrape](https://docs.firecrawl.dev/api-reference/endpoint/scrape)、[SearXNG Search](https://docs.searxng.org/dev/search_api.html)
- [DeepSeek](https://api-docs.deepseek.com/)、[Gemini 兼容接口](https://ai.google.dev/gemini-api/docs/openai)
- [Google Maps 附加条款第 2 节](https://www.google.com/intl/en_US/help/terms_maps/)、[Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API)、[OpenStreetMap 署名与许可](https://www.openstreetmap.org/copyright)、[Natural Earth 使用说明](https://www.naturalearthdata.com/about/terms-of-use/)
