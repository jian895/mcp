# ga.fyi · 全球与国内 MCP 与 Skill 导航

独立静态目录（当前收录 10 大场景 100 项国内外官方服务）。打开 index.html 即可使用。页面不加载第三方脚本或字体，不需要服务器、数据库或密钥。收藏及显示偏好存在当前浏览器，不会跨设备同步。

## 发布到 GitHub Pages

1. 确保 main 分支根目录直接包含 index.html（以及绑定主域名所需的 CNAME 文件，内容为 `ga.fyi`）。仅部署网页时也可只上传 index.html。
2. 在仓库 Settings → Pages → Build and deployment 选择 Deploy from a branch，选 main 和 / (root)，保存并配置自定义域名 `ga.fyi` 与强制 HTTPS。
3. 等待部署完成，访问 https://ga.fyi/ 。检查搜索、收藏及外链跳转。若仓库没有 Pages 权限，先检查仓库可见性及组织策略。

## 维护

编辑 src/catalog.txt，每条记录一行，使用半角竖线分隔名称、类型、简述、检索别名、去掉 https:// 的链接。类型 M 表示 MCP，S 表示 Skill，C 表示 CLI，可组合。以 # 开头的行是分类。每次修改后运行 python3 build.py 并提交更新的数据和 index.html。页面结构在 src/template.html，样式在 src/styles.css，交互逻辑在 src/app.js；新增服务可在 BRANDS 中补充图标配置（未配置时默认展示首字），新增分类请同步更新 CATEGORY_SYMBOLS 图标列表。

## 产品规划

- 首版面向已有 Agent 客户端、需要找到国内平台接入文档的人。默认完整展示 10 类 55 项。用场景缩小范围，再按类型筛选，先看站内详情，再按需获取安装包、授权或查阅来源。名称、功能和别名均可搜索，多个关键词以空格隔开。按 / 聚焦搜索。
- 目录按提供的文章清单整理。MCP 43 项，Skill 27 项，CLI 2 项，类型可重叠。用途简述用于检索。没有逐项安装验证，链接并不等于 MCP 服务器地址。部分图标是文字或简化图形。
- 下一版优先补充每种类型的独立入口、个人或企业账号要求、费用、系统依赖、鉴权方式和最近核验日期。未核实的字段保留未知。先复核同时有多种类型、需桌面客户端及涉及交易的条目。
- 维护建议采用 GitHub Issues 接收新服务与失效链接，提交者提供平台文档、服务名称、接入类型和用途。维护者核验来源后再合并。每月检查重定向和失效链接，对需登录或限制自动访问的页面进行人工复核。
- 后续按实际需求增加可分享的筛选链接。保持纯静态，不代管账号，不代理付款，不要求用户输入密钥。

## 详情页与编辑规范

详情地址使用 #/service/slug，支持从 GitHub Pages 子目录直达。每个服务一个稳定的英文 slug。主页保持筛选条件，点击星标直接收藏。直接打开 index.html 可离线浏览，获取第三方资源和分享在线链接需要网络。

编辑 src/guides.json，以 catalog.txt 中的服务名为键。新增服务时两个文件一起修改。保持现有 slug 不变，避免破坏已分享的地址。

- mode 为本页接入方式。缺少公开说明时使用“待核实”，不要虚构命令。
- req 为接入条件。steps 为三条说明。prompt 为测试问题。question 和 answer 为一组常见问题。
- code 留空表示平台操作。终端命令用 ~ 分行。@ 后面写远程 URL，可加一个空格和 Bearer 占位符。! 后面写本地服务启动命令，按空格拆分，环境变量由模板中 envs 定义。复杂参数需要另行适配。
- link 可填写补充获取地址，不带 https://。原始出处始终取自 catalog.txt。
- 每次运行 python3 build.py 后检查生成的 index.html。不要把真实令牌写进数据或仓库。

本版说明按公开页面、项目文档和可读摘要自行整理。部分动态页面仅可获取入口，接入步骤是建议，未通过账号实际安装或执行收费调用。JSON 采用常见 mcpServers 结构，不同客户端可能需要改写。命令含手工整理的参数，执行前请核对来源。
每个服务的 uses 字段含两个用途，每项由短标题和具体任务描述组成。示例跟随用途展示，安装区集中展示权限、步骤、配置与平台入口。
费用字段 fee 为三项数组，依次填写费用分类、适用条件、官方计费说明网址。未查到官方定价时选择待确认，网址留空。费用标签仅覆盖 MCP。更新时同步修改模板中的核验日期和标注数量。

## 自动化抓取与更新（GitHub Actions）

仓库已内置基于 GitHub Actions 与 Python 标准库的零依赖自动化巡检与收录流水线：

- **每日定时抓取、直推上线与每周一巡检（`.github/workflows/auto-sync.yml` + `.github/workflows/deploy-pages.yml`）**：每日北京时间 `10:27`（错峰避开整点队列）自动从三路官方源（`scripts/sources.json` 中的 111 个国内外官方 GitHub 组织、GitHub 全球/中文官方雷达查询、官方 MCP Registry）抓取新发布的 MCP、Skill 与 CLI 项目，并通过 `scripts/rejected_repos.json` 对已拒绝仓库做 90 天去重缓存；通过 `verify_build.py` 门禁校验后直接提交到 `main` 分支并自动触发 GitHub Actions 部署站点至 `https://ga.fyi/`；每周一额外执行全量目录外链及 GitHub 仓库归档/迁移健康巡检，异常条目汇总到滚动巡检 Issue。
- **Issue 投稿自动收录（`.github/ISSUE_TEMPLATE/submit-service.yml` + `.github/workflows/issue-submit.yml`）**：通过「提交官方 MCP / Skill 服务」表单提交服务后，当仓库所有者创建或为其添加 `approved-for-ingest` 标签时，流水线会自动抓取官方文档、结构化入库并生成关联 PR。
- **持续构建门禁与站点发布（`.github/workflows/ci.yml` + `.github/workflows/deploy-pages.yml`）**：在每次推送和 PR 时校验 `build.py` 编译一致性、内联 JS 语法、MCP/费用 1:1 标注与防密钥泄露规则；通过 GitHub Actions 工作流模式自动构建并发布 Pages 站点。
- **AI 结构化入库配置（Secrets）**：在仓库 Settings → Secrets and variables → Actions 中配置 `LLM_API_KEY`（当前已接入 OpenCode Go / `deepseek-v4.1-flash`，亦兼容 DeepSeek、通义千问、OpenAI 等 OpenAI 协议接口），以及可选 `LLM_BASE_URL` 与 `LLM_MODEL` 后，每日自动发现即可读取官方 README 生成中文结构化词条、校验后直接推送上线。未配置时仍会自动完成链接健康巡检与官方候选仓库清单汇总。
- **本地命令**：
  - 构建与门禁：`python3 scripts/verify_build.py --check-clean`
  - 链接巡检：`python3 scripts/check_links.py --md-out /tmp/health.md`
  - 三源候选发现预览：`python3 scripts/discover_and_ingest.py --mode discover --dry-run --max-candidates 5`

