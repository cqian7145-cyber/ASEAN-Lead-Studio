# ASEAN Lead Studio 2.0

面向跨境采购和外贸销售团队的多租户工作台，覆盖线索发现、联系人核验、1688 货源、组套 DDP、形式发票、商机监测与人工审批触达。

## 本地启动

在仓库根目录使用 Python 3.11+ 和 Node.js 24。Windows 也可以双击 Start.cmd。首次全新安装需要能访问 PyPI 和 npm。

```powershell
python start.py
```

打开 [工作台](http://127.0.0.1:8000)。未提供环境配置时，启动器使用 SQLite、进程内队列、离线提供方和仅限本机的监听地址。首次创建的本地账号是 `owner@studio.local`，密码为 `Local-Studio-2026`。生产环境禁止沿用该密码。新建的空库包含实战空间 8 家官网初筛候选和演示空间 36 家虚构样本。企业事实需要人工复核。演示空间始终模拟外部业务操作。

启动器会安装依赖、构建前端并执行 Alembic。默认数据库地址为 `sqlite+aiosqlite:///./studio_v2.db`。FastAPI 直接托管 frontend/dist。需要热更新时，另开终端运行 `npm --prefix frontend run dev`，代理指向本机 8000 端口。开发接口文档位于 [/docs](http://127.0.0.1:8000/docs)。

## 验收

```powershell
python start.py --check
Set-Location frontend
npx playwright install chromium
Set-Location ..
python start.py --check --e2e
```

第一条命令执行正式构建、数据库升级、Python 编译、pytest、Vitest 与 MV3 校验。最后一条还会在临时数据库和独立 Chromium 配置中测试登录、空间切换、档案、移动布局、组套报价、PDF 及扩展加载。浏览器测试不会写入本地业务库。已有完整依赖时，也可以分开执行以下检查。

```powershell
python -m alembic -c backend/alembic.ini upgrade head
python -m alembic -c backend/alembic.ini check
python -m pytest -q
npm --prefix frontend run build
npm --prefix frontend test
node extension/validate.cjs
```

## 从旧版迁移

1. 停止旧服务，保留原数据库及 WAL、SHM 的一致备份。默认自动读取根目录的 studio.sqlite3，也可设置 LEGACY_PATH 指向其他文件。原始数据源以只读方式打开。
2. 在目标库执行迁移。空库按旧空间导入，没有备份的默认空间使用随仓库提供的原始种子。CLI 可以追加导入，文件名中有空格时加引号。
3. 比对企业、联系人、报价、跟进与监测数量。旧报价标为 legacy，保留原始金额，不伪造缺失的箱规和税费。先补齐旧供应商的重量、箱规和装箱数，再创建新的 DDP 报价。

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD\.offline"
python -m app.cli.migrate_v1 .\studio.sqlite3
python -m app.cli.migrate_v1 .\Studio-live.json
python -m app.cli.migrate_v1 .\Leads-live.csv --space live
```

上述独立命令需使用已安装后端依赖的解释器。全新安装的启动器把解释器放在 .venv-studio。JSON 支持旧版 space / format / data 包装，CSV 支持 UTF-8 BOM 和原中文列头。也可在“客户发现”中导入当前空间的 JSON 或 CSV。相同空间相同内容可重复执行，不会重复扣费或插入。不同版本的备份按批次追加，不自动覆盖用户修改。同一企业在不同来源可能需要人工复核去重。管理员通过 GET /api/v1/imports 与 GET /api/v1/imports/{id} 可回查该批次导入的字段。迁移失败会回滚本次事务。回退时停止新版，继续使用原库与 archive/v1 中的旧版程序。不要对已投入使用的生产库执行 downgrade。

## Docker 部署

```powershell
python start.py --configure
docker compose config --quiet
docker compose up -d --build --wait
docker compose ps
```

首次配置生成独立随机密码和密钥，不会改写已有 .env。默认 Web 地址为 [127.0.0.1:8088](http://127.0.0.1:8088)，管理员初始密码读取 .env 中的 ADMIN_PASSWORD。PostgreSQL 数据与 Redis AOF 使用命名卷。API 在对外提供服务前执行迁移，Worker 在 API 健康后启动。验证全新离线容器可执行 `python deploy/smoke.py`，它会在两个种子空间各计一次模拟搜索，只用于测试环境。

公网发布前，在独立环境生成并托管密钥，设置 PRODUCTION=true、OFFLINE=false、PUBLIC_URL 为 HTTPS 域名，配置 TLS 反向代理、数据库备份及告警，核对代理传递的客户端地址。修改 ADMIN_PASSWORD 只影响首次建号。请保管 ENCRYPTION_KEY，丢失会导致既有 BYOK 和通知凭证无法解密。不要提交 .env、.secret.local、数据库或客户备份。配置文件里的运价及模型单价是可调参数，需要自行核价。

独立客户可以由运营人员开通，已有账号只增加空间成员关系，不覆盖密码。

```powershell
docker compose exec api python -m app.cli.create_tenant "North Trading" owner@example.com --plan Solo
```

对旧库执行容器内导入时，可将备份只读挂载到 API 的 /imports，再运行 `docker compose exec api python -m app.cli.migrate_v1 /imports/studio.sqlite3`。导入目标为配置的初始管理员所拥有的对应空间。

## 业务配置与操作

| 工作流 | 设置与限定 |
| --- | --- |
| 发现 | 配置 GOOGLE_PLACES_KEY、SERPER_KEY、TAVILY_API_KEY 或 SEARXNG_URL。未配置的在线渠道不参与请求。OSM 采集已关闭。 |
| 正文 | READER 可选 direct、jina、firecrawl。相应密钥为 JINA_API_KEY、FIRECRAWL_API_KEY。默认直连执行 DNS 校验和地址固定。 |
| 邮箱 | 先查 MX，再调用 REACHER_URL 与 REACHER_KEY，或者显式启用 SMTP_PROBE 并设置 SMTP_SENDER。仅有 MX 时为 risky，禁止放行邮件。 |
| AI | DEEPSEEK_API_KEY 和 GEMINI_API_KEY 启用主备。模型和每百万输入输出 token 美元价可由对应 MODEL、IN_USD、OUT_USD 环境变量覆盖。Team 可保存租户密钥。 |
| 触达 | SMTP_HOST、SMTP_PORT、SMTP_USER、SMTP_PASSWORD、SMTP_SENDER。465 使用 TLS，其他端口使用 STARTTLS。可在团队设置中配置租户邮箱登录名及密码，服务器由平台限定。 |
| 通知 | 飞书和企微填写机器人 Webhook。Telegram 使用 botToken 与 chatId，以竖线分隔。默认不外发。公开报价页按访问累计可见时间，15 秒触发一次提醒。下载的独立 PDF 无法持续上报。 |
| 收费 | 配置 STRIPE_KEY、STRIPE_WEBHOOK_SECRET、STRIPE_PRICES，后者为套餐名到周期价格 ID 的 JSON 字典。将订阅创建、更新、删除事件发送至 /api/v1/stripe。收银台可用支付方式由商户后台和币种决定。 |
| 物流 | RATES 可对各分区覆盖 kg、cbm、min_cbm、delivery、cbd、clearance、inclusive_multiplier。报价前必须输入结汇买入价。未核实的税费和承运价不应直接对客承诺。 |

操作示例：在 SG 市场新建亚克力展示架，采购 14 元、定制 2 元、国内进仓 320 元、毛重 0.09 kg、每箱 50 件、箱规 52 × 42 × 38 cm。进入组套报价，选择新加坡客户，填写 500 件、SGD 6.80、结汇价 5.38。确认运费、税费、保本线后生成 PI，可复制短链、打印或撤销。触达队列中选同一企业的联系人和 PI，保存草稿，逐封审批。离线操作不会发送真实邮件。

## 浏览器伴侣

在 Chrome 或 Edge 扩展管理页面启用开发者模式，加载仓库中的 extension 目录。团队设置里复制当前空间的 Token，粘贴到扩展并授权工作台域名。令牌 12 小时到期，切换空间后需重新配置。只将令牌交给可信工作台域名。

- 1688 详情页读取页面可见字段，核对单位、图片、阶梯价和装箱信息后入库。站点改版、未登录或动态隐藏的字段可手动补录。
- 企业站、Google Maps、Shopee、Instagram 等页面可读取标题、网址、选中文本和可见联系方式。逐条确认后保存。
- 从工作台打开 WhatsApp Web，插件须识别到对应号码才会预填。由用户核对后点击发送，扩展根据点击和编辑框清空回写跟进。回写不代表服务商已送达。无法识别时使用工作台人工确认。

详细计算、职责分界和审计映射见 ARCHITECTURE.md。商业授权见 LICENSE。远端仓库可见性由仓库所有者控制，代码改造不会自动改变 GitHub 公开状态。
