(() => {
  'use strict';

  const rawCatalog = `__CATALOG_DATA__`;
  const guides = __GUIDES_DATA__;

  const $ = (selector) => document.querySelector(selector);
  const all = (selector) => [...document.querySelectorAll(selector)];
  const pad2 = (n) => String(n).padStart(2, '0');

  const ICONS = {
    star: 'M12 2l3.1 6.4 7 1-5 5 1.2 7-6.3-3.3-6.3 3.3 1.2-7-5-5 7-1z',
    book: 'M12 6Q6 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15',
    moon: 'M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12Z',
    sun: 'M12 3v2M12 19v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M3 12h2M19 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
    grid: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
    list: 'M3 5h1m4 0h13M3 12h1m4 0h13M3 19h1m4 0h13',
    up: 'M5 12l7-7 7 7M12 5v15',
    close: 'M6 6l12 12M18 6 6 18',
    search: 'M18 10a8 8 0 1 0-16 0 8 8 0 0 0 16 0M16 16l6 6',
    go: 'M7 17 17 7M8 7h9v9',
    back: 'M19 12H5M11 6l-6 6 6 6',
    copy: 'M9 9h11v11H9zM5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1',
    check: 'M5 13l4 4L19 7',
    chevron: 'M6 9l6 6 6-6',
    alert: 'M12 9v4M12 17h.01M10.3 3.9 1.8 18.2A2 2 0 0 0 3.5 21h17a2 2 0 0 0 1.7-2.8L13.7 3.9a2 2 0 0 0-3.4 0Z',
    compass: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20ZM16.2 7.8l-2.1 6.3-6.3 2.1 2.1-6.3z',
    briefcase: 'M4 7h16a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2ZM9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2',
    note: 'M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9zM14 3v6h6M8 13h8M8 17h5',
    cloud: 'M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z',
    globe: 'M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20ZM2 12h20M12 2a15 15 0 0 1 4 10 15 15 0 0 1-4 10 15 15 0 0 1-4-10 15 15 0 0 1 4-10Z',
    building: 'M4 21h16M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16M9 8h2M13 8h2M9 12h2M13 12h2M10 21v-4h4v4',
    pen: 'M12 19l7-7 3 3-7 7-3-3ZM18 13l-1.5-7.5L2 2l3.5 14.5L13 18M2 2l7.5 7.5',
    wallet: 'M3 7h18v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7ZM3 7V5a2 2 0 0 1 2-2h13M16 14h2',
    terminal: 'M4 17l6-5-6-5M12 19h8'
  };

  const CATEGORY_SYMBOLS = [
    'grid',
    'compass',
    'briefcase',
    'note',
    'book',
    'cloud',
    'globe',
    'building',
    'pen',
    'wallet',
    'terminal'
  ];

  const TYPES = { A: '全部', M: 'MCP', S: 'Skill', C: 'CLI' };
  const FEE_OPTIONS = [
    '免费接入',
    '有免费额度',
    '会员或席位',
    '按量或积分',
    '视云服务而定',
    '待确认'
  ];

  const BRANDS = {
    '高德地图': {
      color: '#ffffff',
      label: '高',
      mark: '<path fill="#14c373" d="M1 9 21 20 8 42H1Z"/><path fill="#ffc331" d="M8 42 20 22 40 42Z"/><path fill="#2978ff" stroke="#fff" stroke-width="2" d="M4 18 38 4 23 39l-4-16z"/><path fill="#004edf" d="M19 23 35 8 23 36Z"/>'
    },
    '百度地图': {
      color: '#ffffff',
      label: '百',
      mark: '<path fill="#40cf82" d="M0 0h42v42H0z"/><path fill="#3398ff" stroke="white" stroke-width="2" d="M0 13 40 41H0z"/><path stroke="white" stroke-width="4" d="M3 37 39 7"/><path fill="#ef3838" d="M22 36Q10 22 10 16a12 12 0 1 1 24 0q0 6-12 20"/><circle cx="22" cy="16" r="5" fill="white"/>'
    },
    '腾讯地图': {
      color: '#ffffff',
      label: '腾',
      mark: '<path fill="#228dff" d="M21 40S4 25 4 18a17 17 0 1 1 34 0q0 7-17 22"/><path fill="#16d79a" d="M6 11q15-22 30 0l-15 9z"/><path fill="#ffd544" d="M6 12 21 21 9 27Z"/><circle cx="21" cy="18" r="8" fill="white"/>'
    },
    '滴滴出行': {
      color: '#ffffff',
      label: '滴',
      mark: '<path fill="#ff7d00" d="M3 7h36v12a18 18 0 0 1-36 2h7a11 11 0 0 0 22-2v-5H3z"/>'
    },
    '美团': { color: '#ffd32b', label: '美团', twoChar: true, textColor: '#302509' },
    '淘宝': { color: '#ff5500', label: '淘' },
    '麦当劳中国': {
      color: '#da1924',
      label: 'M',
      mark: '<path d="M6 34Q7 -14 21 15Q35 -14 36 34M21 15v18" stroke="#ffce15" stroke-width="4" fill="none"/>'
    },
    '瑞幸咖啡': { color: '#13398a', label: '瑞' },
    '飞猪': { color: '#ffb515', label: '飞' },
    '同程商旅': { color: '#00b9ac', label: '同' },
    '飞书': { color: '#197afb', label: '飞' },
    '钉钉': { color: '#138af8', label: '钉' },
    '企业微信': { color: '#2679ef', label: '企' },
    '腾讯文档': { color: '#3198fe', label: '文' },
    '腾讯会议': { color: '#1474ff', label: '会' },
    'WPS': { color: '#e94247', label: 'W' },
    '金山文档': { color: '#2980f8', label: '金' },
    '语雀': { color: '#14b576', label: '雀' },
    'QQ邮箱': { color: '#f49421', label: '@' },
    'Get笔记': { color: '#141415', label: 'G' },
    'flomo': { color: '#13b279', label: 'f' },
    '印象笔记': { color: '#00ab67', label: '印' },
    '有道云笔记': { color: '#ef4756', label: '道' },
    '微信读书': { color: '#3270c7', label: '读' },
    '腾讯 ima': { color: '#234de8', label: 'i' },
    '夸克网盘': { color: '#3246f3', label: '夸' },
    '腾讯微云': { color: '#218aff', label: '微' },
    '百度网盘': { color: '#268eff', label: '盘' },
    '知乎': { color: '#1677ff', label: '知' },
    '博查搜索': { color: '#3955cc', label: '博' },
    '抖音开放平台': { color: '#141414', label: '♪' },
    '巨量引擎': { color: '#1771ff', label: '巨' },
    '企查查': { color: '#0082fe', label: '查' },
    '天眼查': { color: '#169bee', label: '天' },
    'MasterGo': { color: '#191a26', label: 'M' },
    '墨刀': { color: '#f65043', label: '墨' },
    'Pixso': { color: '#8455ea', label: 'P' },
    '可灵': { color: '#17181d', label: 'K' },
    'MiniMax': { color: '#ff485a', label: 'M' },
    '网易云音乐': { color: '#eb2635', label: '云' },
    '支付宝': { color: '#1677ff', label: '支' },
    '微信支付': { color: '#06bf62', label: '微' },
    '银联': { color: '#007894', label: '银' },
    '同花顺 iFinD': { color: '#dd2733', label: 'i' },
    '同花顺问财': { color: '#e63836', label: '问' },
    '东方财富妙想': { color: '#fc612b', label: '妙' },
    '阿里云': { color: '#ff6a00', label: '云' },
    '腾讯云': { color: '#2383f8', label: '云' },
    '华为云': { color: '#e82732', label: '华' },
    '火山引擎': { color: '#2677ff', label: '火' },
    '百度智能云': { color: '#196aff', label: '百' },
    '七牛云': { color: '#087ac1', label: '七' },
    '智谱': { color: '#3559cc', label: '智' },
    'Gitee': { color: '#d93033', label: 'G' },
    '极狐 GitLab': { color: '#f37425', label: '狐' },
    '飞常准': { color: '#0066ff', label: '准' },
    '途牛旅游': { color: '#2bb835', label: '牛' },
    '快递100': { color: '#1c77f2', label: '快' },
    '金数据': { color: '#2979ff', label: '金' },
    '问卷星': { color: '#0095ff', label: '问' },
    '腾讯乐享': { color: '#1677ff', label: '享' },
    'MinerU': { color: '#2563eb', label: 'M' },
    '秘塔AI搜索': { color: '#1d4ed8', label: '塔' },
    '华宇元典': { color: '#8b1e24', label: '典' },
    'TextIn 合合信息': { color: '#1e5eff', label: 'T' },
    'AntV 图表': { color: '#873bf4', label: 'V' },
    'Vidu 生数科技': { color: '#141418', label: 'V' },
    'LibTV 哩布哩布': { color: '#ff3b30', label: 'L' },
    '长桥证券': { color: '#1a1d26', label: '桥' },
    '腾讯云开发 CloudBase': { color: '#006eff', label: '云' },
    '阿里云云效': { color: '#ff6a00', label: '效' },
    'Apifox': { color: '#f24e63', label: 'A' },
    'OceanBase': { color: '#0068ff', label: 'O' },
    'Notion': { color: '#111111', label: 'N' },
    'Atlassian': { color: '#0052cc', label: 'A' },
    'Linear': { color: '#5e6ad2', label: 'L' },
    'Slack': { color: '#4a154b', label: 'S' },
    'Firecrawl': { color: '#ff4d00', label: 'F' },
    'Exa': { color: '#1f40ed', label: 'E' },
    'Tavily': { color: '#0f62fe', label: 'T' },
    'Perplexity': { color: '#1a7f8e', label: 'P' },
    'Figma': { color: '#0acf83', label: 'F' },
    'Stripe': { color: '#635bff', label: 'S' },
    'PayPal': { color: '#003087', label: 'P' },
    'GitHub': { color: '#161b22', label: 'G' },
    'Context7': { color: '#00e9a3', label: 'C7', twoChar: true, textColor: '#0c1220' },
    'Chrome DevTools': { color: '#1a73e8', label: 'C' },
    'Playwright': { color: '#2ead33', label: 'P' },
    'Anthropic Skills': { color: '#c96442', label: 'A' },
    'MCP 官方参考服务': { color: '#111827', label: 'M' },
    'Google MCP Toolbox': { color: '#4285f4', label: 'G' },
    'AWS MCP': { color: '#ff9900', label: 'A' },
    'Cloudflare': { color: '#f38020', label: 'C' },
    'Hugging Face': { color: '#ff9d00', label: 'HF', twoChar: true, textColor: '#1f1600' },
    'Grafana': { color: '#f46800', label: 'G' },
    'Supabase': { color: '#3ecf8e', label: 'S', textColor: '#062819' },
    'Vercel': { color: '#09090b', label: '▲' },
    'Sentry': { color: '#362d59', label: 'S' },
    'MongoDB': { color: '#00684a', label: 'M' },
    'Neon': { color: '#00e599', label: 'N', textColor: '#042a1d' },
    'Skills CLI（skills.sh）': { color: '#000000', label: 'SK', twoChar: true },
    'Apify MCP': { color: '#00a0a0', label: 'Ap', twoChar: true },
    'SkillOpt': { color: '#0078d4', label: 'SO', twoChar: true },
    'MCP Registry': { color: '#2563eb', label: 'MR', twoChar: true },
    'MobileBuildMCP': { color: '#362d59', label: 'MB', twoChar: true },
    'SkillHub（科大讯飞）': { color: '#0b63f6', label: '讯飞', twoChar: true },
    '阿里云盘企业版（PDS）': { color: '#4f46e5', label: '云盘', twoChar: true },
    'Dropbox': { color: '#0061ff', label: 'DB', twoChar: true },
    'Google Drive': { color: '#1a73e8', label: 'GD', twoChar: true },
    'Box': { color: '#0061d5', label: 'Box', twoChar: true },
    'Microsoft OneDrive': { color: '#0078d4', label: 'OD', twoChar: true },
    'ownCloud（oCIS）': { color: '#041e42', label: 'oC', twoChar: true },
    'Egnyte': { color: '#00968f', label: 'Eg', twoChar: true },
    'Zoho WorkDrive': { color: '#e42527', label: 'ZW', twoChar: true },
    'Files.fm': { color: '#2563eb', label: 'FF', twoChar: true },
    'Qwen Code': { color: '#6b4fbb', label: 'Q' },
    'Azure MCP': { color: '#0078d4', label: 'Az', twoChar: true },
    'Browserbase Skills': { color: '#f97316', label: 'BB', twoChar: true },
    'Microsoft Skills': { color: '#0067b8', label: 'MS', twoChar: true },
    'MCP Inspector': { color: '#2563eb', label: 'MI', twoChar: true },
    'Supabase Agent Skills': { color: '#3ecf8e', label: 'SB', twoChar: true },
    'Apify Agent Skills': { color: '#ff9013', label: 'AP', twoChar: true },
    'MCP Apps': { color: '#1d4ed8', label: 'MA', twoChar: true },
    'Qdrant MCP Server': { color: '#dc244c', label: 'Qd', twoChar: true },
    'skill-up': { color: '#ff6a00', label: '阿里', twoChar: true },
    'Terraform MCP Server': { color: '#7b42bc', label: 'TF', twoChar: true },
    'Microsoft Fabric Skills': { color: '#0f7b6c', label: 'FB', twoChar: true },
    'Azure DevOps MCP': { color: '#0078d4', label: 'AD', twoChar: true },
    'Azure Skills': { color: '#0078d4', label: 'Az', twoChar: true },
    'Power BI 建模 MCP': { color: '#f2c811', label: 'PB', twoChar: true },
    'Cloudflare API MCP': { color: '#f38020', label: 'CF', twoChar: true },
    'Power Platform Skills': { color: '#0078d4', label: 'PP', twoChar: true },
    'Sentry Skills': { color: '#362d59', label: 'SE', twoChar: true },
    'mcpc': { color: '#ff9012', label: 'mc', twoChar: true },
    'Wassette': { color: '#0078d4', label: 'WS', twoChar: true },
    'Microsoft MCP Gateway': { color: '#0078d4', label: 'MS', twoChar: true },
    'Secure MCP Tunnel 客户端': { color: '#10a37f', label: 'OA', twoChar: true },
    'mcp-handler': { color: '#000000', label: 'MH', twoChar: true },
    'K-12 教师 Skills': { color: '#d97757', label: '教' },
    'Docker Skills': { color: '#2496ed', label: 'Dk', twoChar: true },
    'ElevenLabs Skills': { color: '#111111', label: 'EL', twoChar: true },
    'Redis MCP Server': { color: '#dc382d', label: 'R' },
    'Elastic Agent Skills': { color: '#00bfb3', label: 'EL', twoChar: true },
    'AntV 图表 Skills': { color: '#ff6a00', label: 'An', twoChar: true },
    'Skills for Copilot Studio': { color: '#6a4cf5', label: 'CS', twoChar: true },
    'IAM Policy Autopilot': { color: '#ff9900', label: 'IP', twoChar: true },
    'UModel': { color: '#ff6a00', label: 'UM', twoChar: true },
    'Postman MCP Server': { color: '#ff6c37', label: 'PM', twoChar: true },
    'Qdrant Skills': { color: '#dc244c', label: 'QD', twoChar: true },
    'MCPBench': { color: '#4b0082', label: 'MB', twoChar: true },
    'iFly-Skills': { color: '#0072ce', label: '讯飞', twoChar: true },
    'Firecrawl Skills': { color: '#ff5a1f', label: 'FC', twoChar: true },
    'Brave 搜索 API Skills': { color: '#fb542b', label: 'Br', twoChar: true },
    'GitHub Agentic Workflows MCP Gateway': { color: '#24292f', label: 'GH', twoChar: true },
    'Redis Agent Skills': { color: '#dc382d', label: 'RD', twoChar: true },
    'Neon Agent Skills': { color: '#00e599', label: 'Ne', twoChar: true },
    '阿里云容器服务 ACK MCP Server': { color: '#ff6a00', label: '阿' },
    'Vidu 生数科技 Skills': { color: '#6b4eff', label: 'Vd', twoChar: true },
    '腾讯云开发 CloudBase Skills': { color: '#006eff', label: 'CB', twoChar: true },
    'Vercel Agent Skills': { color: '#000000', label: 'V' },
    'Postgres Skills': { color: '#0078d4', label: 'PG', twoChar: true },
    'Netlify MCP Server': { color: '#00c7b7', label: 'NL', twoChar: true },
    '华为云 DevKit': { color: '#c7000b', label: '华' },
    'k6 MCP Server': { color: '#f46800', label: 'k6', twoChar: true },
    '阿里云 DMS MCP Server': { color: '#ff6a00', label: 'DM', twoChar: true },
    'Groq Compound MCP Server': { color: '#f55036', label: 'GQ', twoChar: true },
    'Plausible MCP': { color: '#362d59', label: 'PR', twoChar: true },
    'Rider Skills': { color: '#dd1265', label: 'RS', twoChar: true },
    'AWS 医疗与生命科学 Skills': { color: '#ff9900', label: 'HC', twoChar: true },
    'WebMCP Nexus': { color: '#ff6a00', label: 'WN', twoChar: true },
    'Groq MCP Server': { color: '#f55036', label: 'GQ', twoChar: true },
    '百度地图 JSAPI Skills': { color: '#2468f2', label: '百' },
    'Together AI Skills': { color: '#7c3aed', label: 'TG', twoChar: true },
    'Resource2Skill': { color: '#0078d4', label: 'R' },
    'Atlassian Forge Skills': { color: '#0052cc', label: 'FS', twoChar: true },
    '阿里云 OpenAPI MCP Server': { color: '#ff6a00', label: 'AC', twoChar: true },
    'Upstash Agent Skills': { color: '#00e9a3', label: 'US', twoChar: true }
  };

  const CTA_ACTIONS = {
    wps: '申请企业试用',
    meeting: '获取 Token 与技能包',
    bocha: '申请 API Key',
    minimax: '获取国内 API Key',
    modao: '获取安装说明',
    dingtalk: '打开 MCP 广场',
    weread: '获取 API Key',
    gitee: '获取项目文件',
    youdao: '获取技能包',
    didi: '获取 MCP Key',
    amap: '查看快速接入',
    mcd: '获取 MCP Token',
    luckin: '获取连接凭证',
    qcc: '选择接入工具',
    unionpay: '获取服务包',
    yinxiang: '前往技能商店',
    douyin: '查看开通流程',
    aliyun: '选择云服务',
    ocean: '前往账号授权',
    zhihu: '查看 MCP 配置',
    flomo: '查看客户端教程',
    variflight: '获取 API Key',
    jinshuju: '查看官方接入文档',
    lexiang: '获取企业 Token',
    mineru: '查看开放 API 文档',
    metaso: '申请 API Key',
    yuandian: '查看官方接入页',
    vidu: '获取 API Key',
    cloudbase: '查看接入指南',
    yunxiao: '前往云效控制台',
    apifox: '查看 MCP 文档',
    notion: '查看官方 MCP 文档',
    atlassian: '查看远程接入指引',
    linear: '查看 Linear MCP 文档',
    slack: '查看 Slack MCP 文档',
    figma: '查看 Figma MCP 指南',
    stripe: '查看 Stripe MCP 文档',
    github: '查看官方仓库',
    vercel: '查看 Vercel MCP 文档',
    sentry: '打开 Sentry MCP 指南',
    'aliyun-pds': '查看 PDS MCP 文档',
    dropbox: '查看 Dropbox MCP 指南',
    'google-drive': '查看 Google Drive MCP 文档',
    box: '查看 Box MCP 文档',
    'microsoft-onedrive': '查看 OneDrive MCP 文档',
    egnyte: '查看 Egnyte MCP 文档',
    'zoho-workdrive': '了解 Zoho WorkDrive MCP',
    'files-fm': '查看 Files.fm API 与 MCP'
  };

  const ENV_TEMPLATES = {
    bocha: { BOCHA_API_KEY: 'YOUR_API_KEY' },
    minimax: {
      MINIMAX_API_KEY: 'YOUR_API_KEY',
      MINIMAX_API_HOST: 'https://api.minimaxi.com',
      MINIMAX_MCP_BASE_PATH: '/path/to/output'
    },
    qiniu: {
      QINIU_ACCESS_KEY: 'YOUR_ACCESS_KEY',
      QINIU_SECRET_KEY: 'YOUR_SECRET_KEY',
      QINIU_REGION_NAME: 'YOUR_REGION',
      QINIU_ENDPOINT_URL: 'YOUR_ENDPOINT',
      QINIU_BUCKETS: 'YOUR_BUCKET'
    },
    variflight: { VARIFLIGHT_API_KEY: 'YOUR_API_KEY' },
    mineru: { MINERU_API_TOKEN: 'YOUR_API_TOKEN' },
    textin: { APP_ID: 'YOUR_APP_ID', APP_SECRET: 'YOUR_APP_SECRET' },
    vidu: { VIDU_API_KEY: 'YOUR_API_KEY', VIDU_API_HOST: 'YOUR_API_HOST' },
    apifox: { APIFOX_ACCESS_TOKEN: 'YOUR_ACCESS_TOKEN' },
    firecrawl: { FIRECRAWL_API_KEY: 'YOUR_API_KEY' },
    perplexity: { PERPLEXITY_API_KEY: 'YOUR_API_KEY' },
    grafana: {
      GRAFANA_URL: 'YOUR_GRAFANA_URL',
      GRAFANA_SERVICE_ACCOUNT_TOKEN: 'YOUR_TOKEN'
    },
    mongodb: { MDB_MCP_CONNECTION_STRING: 'YOUR_MONGODB_URI' },
    'owncloud-ocis': {
      OCIS_MCP_OCIS_URL: 'https://ocis.example.com',
      OCIS_MCP_APP_TOKEN_USER: 'YOUR_USER',
      OCIS_MCP_APP_TOKEN_VALUE: 'YOUR_APP_TOKEN'
    },
    'ack-mcp-server': { ACCESS_KEY_ID: 'YOUR_ACCESS_KEY_ID', ACCESS_KEY_SECRET: 'YOUR_ACCESS_KEY_SECRET' },
    netlify: { NETLIFY_PERSONAL_ACCESS_TOKEN: 'YOUR_ACCESS_TOKEN' },
    'groq-compound-mcp-server': { GROQ_API_KEY: 'YOUR_API_KEY' }
  };

  const esc = (v) =>
    String(v)
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;');

  function icon(name, size = 15) {
    const path = ICONS[name] || ICONS.grid;
    return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>`;
  }

  function getStorage(key) {
    try {
      return JSON.parse(localStorage.getItem('atlas-' + key));
    } catch {
      return undefined;
    }
  }

  function setStorage(key, value) {
    try {
      localStorage.setItem('atlas-' + key, JSON.stringify(value));
    } catch {
      // Ignore storage errors
    }
  }

  // Parse catalog.txt
  const cats = ['全部服务'];
  const items = [];
  for (const rawLine of rawCatalog.trim().split('\n')) {
    const line = rawLine.trim();
    if (!line) continue;
    if (line.startsWith('#')) {
      cats.push(line.slice(1));
    } else {
      const [name, type, desc, alias, path] = line.split('|');
      items.push({
        name,
        type,
        desc,
        alias,
        url: 'https://' + path,
        c: cats.length - 1,
        id: items.length
      });
    }
  }

  const guide = (item) => guides[item.name];
  const route = (item) => '#/service/' + guide(item).slug;

  function feeTone(tag) {
    if (!tag) return 'neutral';
    if (tag.startsWith('免') || tag.startsWith('有')) return 'free';
    if (tag.startsWith('会') || tag.startsWith('按')) return 'paid';
    return 'neutral';
  }

  function renderLogo(item) {
    const brand = BRANDS[item.name];
    if (!brand) {
      return `<span class="logo" style="background:#1d5cff" aria-hidden="true">${esc(item.name[0])}</span>`;
    }
    const cls = brand.twoChar ? 'logo logo-twochar' : 'logo';
    const textStyle = brand.textColor ? `;color:${brand.textColor}` : '';
    const inner = brand.mark
      ? `<svg viewBox="0 0 42 42" aria-hidden="true">${brand.mark}</svg>`
      : esc(brand.label);
    return `<span class="${cls}" style="background:${brand.color}${textStyle}" aria-hidden="true">${inner}</span>`;
  }

  function renderFeeBadge(g) {
    if (!g.fee) return '';
    const tag = g.fee[0];
    const tone = feeTone(tag);
    return `<span class="fee-badge" data-fee-tone="${tone}"><span class="fee-dot" data-tone="${tone}" aria-hidden="true"></span>${esc(tag)}</span>`;
  }

  const NEW_DAYS = 3;
  function isNew(item) {
    const added = guide(item).added;
    if (!added) return false;
    const t = Date.parse(added + 'T00:00:00');
    if (Number.isNaN(t)) return false;
    const ageDays = Math.floor((Date.now() - t) / 86400000);
    return ageDays >= 0 && ageDays < NEW_DAYS;
  }
  function renderNewBadge(item) {
    return isNew(item) ? '<span class="new-badge" title="最近新增">NEW</span>' : '';
  }

  function renderTags(item) {
    return Array.from(item.type, (k) => `<span class="tag tag-${k}">${TYPES[k]}</span>`).join('');
  }

  function setPressed(el, value) {
    el.classList.toggle('on', value);
    el.setAttribute('aria-pressed', String(value));
  }

  // Application State
  const state = {
    saved: new Set(getStorage('saved') || []),
    fav: false,
    cat: 0,
    type: 'A',
    fee: '',
    query: '',
    view: getStorage('view') ? 1 : 0,
    dark: !!getStorage('dark')
  };

  let oldY = 0;
  const homeTitle = document.title;
  const detailEl = $('#detail');
  const qInput = $('#q');
  const clearQBtn = $('#clearQ');
  const searchKbd = $('#searchKbd');

  // Inject static button icons
  all('[data-i]').forEach((el) => {
    const size = el.classList.contains('search-box') ? 17 : 15;
    el.insertAdjacentHTML('afterbegin', icon(el.dataset.i, size));
  });
  clearQBtn.innerHTML = icon('close', 14);

  // Theme management
  function applyTheme(dark) {
    state.dark = dark;
    document.body.classList.toggle('dark', dark);
    $('#themeColor').setAttribute('content', dark ? '#0b0f17' : '#f6f8fb');
    const themeBtn = $('#theme');
    themeBtn.innerHTML = `${icon(dark ? 'sun' : 'moon', 15)}<span class="nav-label">${dark ? '浅色' : '暗色'}</span>`;
    themeBtn.setAttribute('aria-label', dark ? '切换浅色模式' : '切换暗色模式');
  }
  applyTheme(state.dark);

  // Cover ledger stats & summary
  const mCount = items.filter((x) => x.type.includes('M')).length;
  const sCount = items.filter((x) => x.type.includes('S')).length;
  const cCount = items.filter((x) => x.type.includes('C')).length;
  $('#statM').textContent = pad2(mCount);
  $('#statS').textContent = pad2(sCount);
  $('#statC').textContent = pad2(cCount);
  $('#summary').textContent = `收录 ${items.length} 个国内外官方工具服务，覆盖 ${cats.length - 1} 大场景。按协议、费用或场景精准索引，直达接入文档与官方仓库。`;

  const sidebarTotal = $('#sidebarTotal');
  if (sidebarTotal) sidebarTotal.textContent = String(items.length);

  const feeAnnotatedCount = items.filter((x) => guide(x).fee).length;
  $('#feeHint').textContent = `已标注 ${feeAnnotatedCount} 项 MCP · 订单和模型费用另计`;

  // Initialize Indexed Category Sidebar
  $('#sidebar').innerHTML = cats
    .map(
      (name, idx) =>
        `<button class="cat-btn" type="button" data-cat="${idx}">` +
        `<span class="cat-icon">${icon(CATEGORY_SYMBOLS[idx] || 'grid', 15)}</span>` +
        `<span class="cat-label">${esc(name)}</span>` +
        `<span class="cat-count"></span>` +
        `</button>`
    )
    .join('');

  // Initialize Type Tabs
  $('#typeTabs').innerHTML = Object.entries(TYPES)
    .map(([key, label]) => `<button type="button" data-type="${key}">${label}</button>`)
    .join('');

  // Initialize View Switcher
  $('#viewToggle').innerHTML =
    `<button type="button" data-view="0" aria-label="卡片视图">${icon('grid', 14)}<span>卡片</span></button>` +
    `<button type="button" data-view="1" aria-label="列表视图">${icon('list', 14)}<span>列表</span></button>`;

  function applyView(viewIdx) {
    state.view = viewIdx ? 1 : 0;
    $('#grid').classList.toggle('list', !!state.view);
    all('#viewToggle button').forEach((btn, idx) => setPressed(btn, idx === state.view));
    setStorage('view', state.view);
  }
  applyView(state.view);

  function matchesSearch(item) {
    const raw = state.query.trim().toLowerCase();
    if (!raw) return true;
    const g = guide(item);
    const haystack = [
      item.name,
      item.desc,
      item.alias,
      cats[item.c],
      ...Array.from(item.type, (k) => TYPES[k]),
      g.mode,
      g.fee?.[0] || ''
    ]
      .join(' ')
      .toLowerCase();
    return raw.split(/\s+/).every((term) => haystack.includes(term));
  }

  function renderFeePills(poolForFees) {
    const allBtn =
      `<button class="fee-pill${state.fee === '' ? ' on' : ''}" type="button" data-fee="" aria-pressed="${state.fee === ''}">` +
      `<span>全部</span><span class="fee-pill-count">${poolForFees.length}</span></button>`;

    const optionBtns = FEE_OPTIONS.map((feeName) => {
      const count = poolForFees.filter((x) => guide(x).fee?.[0] === feeName).length;
      const isOn = state.fee === feeName;
      const tone = feeTone(feeName);
      const cls = ['fee-pill', isOn ? 'on' : '', count === 0 && !isOn ? 'is-zero' : '']
        .filter(Boolean)
        .join(' ');
      return (
        `<button class="${cls}" type="button" data-fee="${esc(feeName)}" aria-pressed="${isOn}">` +
        `<span class="fee-dot" data-tone="${tone}" aria-hidden="true"></span>` +
        `<span>${esc(feeName)}</span>` +
        `<span class="fee-pill-count">${count}</span></button>`
      );
    }).join('');

    $('#feePills').innerHTML = allBtn + optionBtns;
  }

  function renderActiveFilters() {
    const chips = [];
    if (state.fav) chips.push({ key: 'fav', prefix: '范围', value: '仅看收藏' });
    if (state.cat !== 0) chips.push({ key: 'cat', prefix: '分类', value: cats[state.cat] });
    if (state.type !== 'A') chips.push({ key: 'type', prefix: '协议', value: TYPES[state.type] });
    if (state.fee !== '') chips.push({ key: 'fee', prefix: '费用', value: state.fee });
    if (state.query.trim() !== '') {
      chips.push({ key: 'query', prefix: '检索', value: state.query.trim() });
    }

    const bar = $('#activeFilters');
    if (chips.length === 0) {
      bar.hidden = true;
      $('#filterChips').innerHTML = '';
      return;
    }

    bar.hidden = false;
    $('#filterChips').innerHTML = chips
      .map(
        (c) =>
          `<button class="filter-chip" type="button" data-clear="${c.key}" aria-label="移除筛选 ${esc(c.prefix)} ${esc(c.value)}">` +
          `<span class="chip-prefix">${esc(c.prefix)}：</span><span>${esc(c.value)}</span>${icon('close', 12)}</button>`
      )
      .join('');
  }

  function syncFavBadge() {
    const count = state.saved.size;
    const badge = $('#favCount');
    badge.textContent = String(count);
    badge.hidden = count === 0;
    setPressed($('#fav'), state.fav);
  }

  function render() {
    const basePool = items.filter(
      (x) =>
        (!state.fav || state.saved.has(x.url)) &&
        (state.type === 'A' || x.type.includes(state.type)) &&
        matchesSearch(x)
    );

    const poolForCats = basePool.filter((x) => !state.fee || guide(x).fee?.[0] === state.fee);
    const poolForFees = basePool.filter((x) => !state.cat || x.c === state.cat);
    const shown = poolForCats.filter((x) => !state.cat || x.c === state.cat);

    // Update category ribbon counts & active state
    all('#sidebar .cat-btn').forEach((btn, idx) => {
      setPressed(btn, idx === state.cat);
      btn.querySelector('.cat-count').textContent = String(
        poolForCats.filter((x) => !idx || x.c === idx).length
      );
    });

    // Update cover stat cells & type tabs
    all('.stat-cell').forEach((btn) => {
      setPressed(btn, btn.dataset.statType === state.type);
    });
    all('#typeTabs button').forEach((btn) => {
      setPressed(btn, btn.dataset.type === state.type);
    });

    renderFeePills(poolForFees);
    renderActiveFilters();
    syncFavBadge();

    const hasQuery = state.query.trim().length > 0;
    clearQBtn.hidden = !hasQuery;
    searchKbd.hidden = hasQuery;

    $('#headingCode').textContent = state.fav ? 'SAVED' : 'CAT ' + pad2(state.cat);
    $('#heading').textContent = state.fav ? '我的收藏' : cats[state.cat];
    $('#resultCount').textContent = `${shown.length} / ${items.length}`;

    $('#empty').hidden = shown.length > 0;
    $('#emptyText').textContent =
      state.fav && state.saved.size === 0
        ? '还没有收藏条目，点击右上角星标即可加入收藏。'
        : '没有符合当前筛选条件的服务';

    $('#grid').innerHTML = shown
      .map((x) => {
        const g = guide(x);
        const isSaved = state.saved.has(x.url);
        const feeBadge = renderFeeBadge(g);
        return (
          `<article class="cell">` +
          `<div class="cell-top">` +
          `<span class="cell-num">NO. ${pad2(x.id + 1)}</span>` +
          `<span class="cell-cat-tag">${esc(cats[x.c])}</span>` +
          renderNewBadge(x) +
          `<button class="star-btn${isSaved ? ' on' : ''}" type="button" data-id="${x.id}" aria-label="${isSaved ? '取消收藏' : '收藏'} ${esc(x.name)}" aria-pressed="${isSaved}">${icon('star', 15)}</button>` +
          `</div>` +
          `<div class="cell-head">` +
          `${renderLogo(x)}` +
          `<div class="cell-title-wrap">` +
          `<a class="cell-link" href="${route(x)}">${esc(x.name)}</a>` +
          `<div class="cell-mode">${esc(g.mode)}</div>` +
          `</div>` +
          `</div>` +
          `<p class="cell-desc">${esc(x.desc)}</p>` +
          `<div class="cell-foot">` +
          `<div class="card-tags">${renderTags(x)}</div>` +
          `<div class="cell-right">${feeBadge || '<span class="more-hint">查看详情</span>'}<span class="cell-arrow">${icon('go', 13)}</span></div>` +
          `</div>` +
          `</article>`
        );
      })
      .join('');
  }

  function resetAll(favOnly = false) {
    oldY = 0;
    state.fav = favOnly;
    state.cat = 0;
    state.type = 'A';
    state.fee = '';
    state.query = '';
    qInput.value = '';
    const ribbon = $('#sidebar');
    if (ribbon) ribbon.scrollLeft = 0;
    if (location.hash) {
      location.hash = '';
    } else {
      render();
      scrollTo(0, 0);
    }
  }

  // Code formatting & syntax highlighting
  function codeFor(g) {
    const s = g.code;
    if (!s) return '';
    if (!/^[@!]/.test(s)) return s.split('~').join('\n');
    const [cmd, ...args] = s.slice(1).split(' ');
    const config =
      s[0] === '@'
        ? { url: cmd, headers: args.length ? { Authorization: 'Bearer ' + args[0] } : undefined }
        : { command: cmd, args, env: ENV_TEMPLATES[g.slug] };
    return JSON.stringify({ mcpServers: { [g.slug]: config } }, null, 2);
  }

  function highlightPlaceholders(escapedText) {
    return escapedText.replace(
      /(YOUR_[A-Z0-9_]+|\/path\/to\/[^\s&"'<]+)/g,
      '<span class="tok-ph">$1</span>'
    );
  }

  function highlightCode(code, isJson) {
    if (!isJson) {
      return code
        .split('\n')
        .map((line) => `<span class="cmd-line">${highlightPlaceholders(esc(line))}</span>`)
        .join('');
    }
    return esc(code).replace(/(&quot;.*?&quot;)(\s*:)?/g, (_, str, colon) => {
      if (colon) {
        return `<span class="tok-key">${str}</span>${colon}`;
      }
      return `<span class="tok-str">${highlightPlaceholders(str)}</span>`;
    });
  }

  async function copyText(btn, value, originalHtml) {
    const prevHtml = originalHtml || btn.innerHTML;
    try {
      await navigator.clipboard.writeText(value);
      btn.disabled = true;
      btn.innerHTML = `${icon('check', 14)}<span>已复制</span>`;
      setTimeout(() => {
        btn.innerHTML = prevHtml;
        btn.disabled = false;
      }, 1500);
    } catch {
      const dialog = $('#copyFallback');
      const textarea = dialog.querySelector('textarea');
      textarea.value = value;
      dialog.showModal();
      textarea.select();
    }
  }

  function feeCardHtml(g) {
    if (!g.fee) return '';
    const [tag, note, url] = g.fee;
    const tone = feeTone(tag);
    return (
      `<div class="fee-card">` +
      `<div class="fee-card-head">` +
      `<span class="fee-badge" data-fee-tone="${tone}"><span class="fee-dot" data-tone="${tone}" aria-hidden="true"></span>${esc(tag)}</span>` +
      (url
        ? `<a class="fee-source-link" target="_blank" rel="noopener noreferrer" href="${esc(url)}">计费依据${icon('go', 12)}</a>`
        : '') +
      `</div>` +
      `<p>${esc(note)}</p>` +
      `<small>2027-01-02 整理 · 具体额度以账户为准</small>` +
      `</div>`
    );
  }

  function externalLink(href, label, cls = '') {
    return `<a class="${cls}" href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(label)}${icon('go', 14)}</a>`;
  }

  function showRoute() {
    const x = items.find((item) => route(item) === location.hash);
    const wasHome = detailEl.hidden;
    if (x && wasHome) oldY = window.scrollY;

    $('#hero').hidden = !!x;
    $('#workspace').hidden = !!x;
    detailEl.hidden = !x;

    if (!x) {
      document.title = homeTitle;
      render();
      if (!wasHome) scrollTo(0, oldY);
      return;
    }

    const g = guide(x);
    const code = codeFor(g);
    const isJson = /^[@!]/.test(g.code);
    const pending = g.mode === '待核实';
    const related = items.filter((y) => y !== x && y.c === x.c).slice(0, 3);
    const altUrl = g.link ? 'https://' + g.link : x.url;
    const actionLabel =
      CTA_ACTIONS[g.slug] ||
      (pending
        ? '查看平台入口'
        : altUrl.includes('github.com')
          ? '获取项目文件'
          : '前往接入页面');
    const isSaved = state.saved.has(x.url);
    const favBtnHtml = (savedFlag) =>
      `${icon('star', 14)}<span>${savedFlag ? '已收藏' : '收藏'}</span>`;
    const sourceHost = new URL(x.url).hostname.replace(/^www\./, '');

    document.title = `${x.name} · 用途与安装 | ga.fyi`;

    detailEl.innerHTML = `
      <nav class="trail" aria-label="面包屑导航">
        <button id="back" class="trail-btn" type="button">${icon('back', 14)}<span>返回目录</span></button>
        <span aria-hidden="true">/</span>
        <button id="crumbCat" class="trail-cat" type="button">${pad2(x.c)} ${esc(cats[x.c])}</button>
        <span aria-hidden="true">/</span>
        <span class="trail-current">${esc(x.name)}</span>
      </nav>

      <header class="detail-masthead">
        <div class="detail-identity">
          ${renderLogo(x)}
          <div class="detail-title-group">
            <div class="detail-kicker">
              <span>NO. ${pad2(x.id + 1)}</span>
              <span aria-hidden="true">/</span>
              <span>${esc(cats[x.c])}</span>
            </div>
            <h1>${esc(x.name)}</h1>
            <p class="detail-desc">${esc(x.desc)}</p>
            <div class="card-tags">${renderTags(x)}${renderNewBadge(x)}</div>
          </div>
        </div>
        <div class="detail-actions">
          ${externalLink(altUrl, actionLabel, 'btn-primary')}
          <div class="btn-secondary-row">
            <button id="saveOne" class="btn-bookmark${isSaved ? ' on' : ''}" type="button" aria-label="收藏此服务" aria-pressed="${isSaved}">${favBtnHtml(isSaved)}</button>
            <button id="share" class="share-btn" type="button">${icon('copy', 13)}<span>分享链接</span></button>
          </div>
        </div>
      </header>

      <div class="detail-layout">
        <div class="detail-main">
          <section class="detail-section" aria-labelledby="secUses">
            <div class="section-head">
              <span class="section-num">01 /</span>
              <h2 id="secUses">能做什么</h2>
            </div>
            <div class="duo">
              ${g.uses
                .map(
                  ([title, body]) =>
                    `<div class="duo-item"><h3>${esc(title)}</h3><p>${esc(body)}</p></div>`
                )
                .join('')}
            </div>
            <div class="prompt-box">
              <div class="prompt-head">
                <span>PROMPT // 可以这样问</span>
                <button id="copyPrompt" class="copy-btn" type="button">${icon('copy', 12)}<span>复制示例</span></button>
              </div>
              <p>${esc(g.prompt)}</p>
            </div>
          </section>

          <section class="detail-section" aria-labelledby="secSetup">
            <div class="section-head">
              <span class="section-num">02 /</span>
              <h2 id="secSetup">怎么安装</h2>
            </div>
            ${
              pending
                ? `<div class="pending-notice">${icon('alert', 16)}<span>暂未核实完整安装步骤，以下为获取建议。</span></div>`
                : ''
            }
            <ol class="steps">
              ${g.steps.map((step) => `<li>${esc(step)}</li>`).join('')}
            </ol>
            ${
              code
                ? `<p class="code-note">${
                    isJson
                      ? '将示例合并到客户端的 mcpServers 配置中，在本地替换占位符。'
                      : '在助手运行的设备上逐行执行，先核对来源并替换示例路径。'
                  }</p>`
                : ''
            }
            ${
              code
                ? `<div class="codebox"><div class="codebox-head"><span>${
                    isJson ? 'MCP CONFIG · JSON' : 'TERMINAL · SHELL'
                  }</span><button id="copyCode" class="codebox-copy" type="button">${icon('copy', 12)}<span>${
                    isJson ? '复制配置' : '复制命令'
                  }</span></button></div><pre><code>${highlightCode(code, isJson)}</code></pre></div>`
                : ''
            }
          </section>

          <section class="detail-section" aria-labelledby="secFaq">
            <div class="section-head">
              <span class="section-num">03 /</span>
              <h2 id="secFaq">常见问题</h2>
            </div>
            <details class="faq" open>
              <summary><span>${esc(g.question)}</span><span class="faq-chevron">${icon('chevron', 15)}</span></summary>
              <p>${esc(g.answer)}</p>
            </details>
          </section>
        </div>

        <aside class="detail-rail" aria-label="服务参数">
          <div class="rail-sticky">
            <h3 class="rail-heading">SPEC // 档案参数</h3>
            <dl class="spec-table">
              <div class="spec-row"><dt>接入方式</dt><dd>${esc(g.mode)}</dd></div>
              <div class="spec-row"><dt>前置条件</dt><dd>${esc(g.req)}</dd></div>
              <div class="spec-row"><dt>工具类型</dt><dd><div class="card-tags">${renderTags(x)}</div></dd></div>
              <div class="spec-row"><dt>所属场景</dt><dd><button id="railCat" class="rail-cat-btn" type="button">${esc(cats[x.c])}</button></dd></div>
            </dl>
            ${feeCardHtml(g)}
            <div class="rail-sources">
              ${externalLink(x.url, `查看原文 · ${sourceHost}`, 'ref-link')}
              <small class="stamp">2027-01-02 整理 · 本页介绍一种接入方式，未实机安装验证。</small>
            </div>
          </div>
        </aside>
      </div>

      <section class="related" aria-label="同类服务">
        <div class="related-head">
          <h3>同类服务</h3>
          <span>CAT ${pad2(x.c)} · ${esc(cats[x.c])}</span>
        </div>
        <div class="related-grid">
          ${related
            .map(
              (y) =>
                `<a class="related-card" href="${route(y)}">` +
                `<div class="related-top">${renderLogo(y)}<span class="related-name">${esc(y.name)}</span><span class="cell-arrow">${icon('go', 13)}</span></div>` +
                `<p class="related-desc">${esc(y.desc)}</p>` +
                `<div class="card-tags">${renderTags(y)}</div>` +
                `</a>`
            )
            .join('')}
        </div>
      </section>
    `;

    const jumpCategory = () => {
      state.fav = false;
      state.cat = x.c;
      oldY = 0;
      location.hash = '';
    };

    $('#back').onclick = () => {
      location.hash = '';
    };
    $('#crumbCat').onclick = jumpCategory;
    $('#railCat').onclick = jumpCategory;

    const saveBtn = $('#saveOne');
    saveBtn.onclick = () => {
      state.saved.has(x.url) ? state.saved.delete(x.url) : state.saved.add(x.url);
      setStorage('saved', [...state.saved]);
      const nowSaved = state.saved.has(x.url);
      setPressed(saveBtn, nowSaved);
      saveBtn.innerHTML = favBtnHtml(nowSaved);
      syncFavBadge();
    };

    const copyPromptBtn = $('#copyPrompt');
    copyPromptBtn.onclick = () => copyText(copyPromptBtn, g.prompt);

    if (code) {
      const copyCodeBtn = $('#copyCode');
      copyCodeBtn.onclick = () => copyText(copyCodeBtn, code);
    }

    const shareBtn = $('#share');
    if (location.protocol === 'file:') {
      shareBtn.hidden = true;
    } else {
      shareBtn.onclick = () => copyText(shareBtn, location.href);
    }

    scrollTo(0, 0);
  }

  // Event Bindings
  $('#brandHome').onclick = (e) => {
    e.preventDefault();
    resetAll(false);
  };

  $('#fav').onclick = () => {
    if (!state.fav) {
      resetAll(true);
    } else {
      state.fav = false;
      if (location.hash) {
        location.hash = '';
      } else {
        render();
      }
    }
  };

  $('.ledger-stats').onclick = (e) => {
    const btn = e.target.closest('.stat-cell');
    if (!btn) return;
    const t = btn.dataset.statType;
    state.type = state.type === t ? 'A' : t;
    render();
  };

  $('#sidebar').onclick = (e) => {
    const btn = e.target.closest('.cat-btn');
    if (!btn) return;
    state.cat = Number(btn.dataset.cat);
    render();
    if (window.scrollY > $('#hero').offsetHeight + 48) {
      $('#workspace').scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  $('#typeTabs').onclick = (e) => {
    const btn = e.target.closest('button[data-type]');
    if (!btn) return;
    state.type = btn.dataset.type;
    render();
  };

  $('#viewToggle').onclick = (e) => {
    const btn = e.target.closest('button[data-view]');
    if (!btn) return;
    applyView(Number(btn.dataset.view));
  };

  $('#feePills').onclick = (e) => {
    const btn = e.target.closest('.fee-pill');
    if (!btn) return;
    const fee = btn.dataset.fee;
    state.fee = state.fee === fee && fee !== '' ? '' : fee;
    render();
  };

  $('#filterChips').onclick = (e) => {
    const btn = e.target.closest('.filter-chip');
    if (!btn) return;
    const key = btn.dataset.clear;
    if (key === 'fav') state.fav = false;
    else if (key === 'cat') state.cat = 0;
    else if (key === 'type') state.type = 'A';
    else if (key === 'fee') state.fee = '';
    else if (key === 'query') {
      state.query = '';
      qInput.value = '';
    }
    render();
  };

  $('#clearFilters').onclick = () => resetAll(false);
  $('#emptyReset').onclick = () => resetAll(false);

  qInput.oninput = () => {
    state.query = qInput.value;
    render();
  };

  clearQBtn.onclick = () => {
    state.query = '';
    qInput.value = '';
    render();
    qInput.focus();
  };

  $('#grid').onclick = (e) => {
    const btn = e.target.closest('.star-btn');
    if (!btn) return;
    const id = btn.dataset.id;
    const item = items[id];
    if (!item) return;
    state.saved.has(item.url) ? state.saved.delete(item.url) : state.saved.add(item.url);
    setStorage('saved', [...state.saved]);
    render();
    $(`[data-id="${id}"]`)?.focus({ preventScroll: true });
  };

  $('#theme').onclick = () => {
    applyTheme(!state.dark);
    setStorage('dark', state.dark);
  };

  const helpDialog = $('#helpDialog');
  $('#help').onclick = () => helpDialog.showModal();
  $('#footerHelp').onclick = () => helpDialog.showModal();
  $('#closeHelp').onclick = () => helpDialog.close();
  helpDialog.onclick = (e) => {
    if (e.target === helpDialog) helpDialog.close();
  };

  const copyDialog = $('#copyFallback');
  $('#closeCopy').onclick = () => copyDialog.close();
  copyDialog.onclick = (e) => {
    if (e.target === copyDialog) copyDialog.close();
  };

  document.addEventListener('keydown', (e) => {
    if (helpDialog.open || copyDialog.open) return;
    if (detailEl.hidden) {
      if (e.key === '/' && document.activeElement !== qInput) {
        e.preventDefault();
        qInput.focus();
      } else if (e.key === 'Escape' && document.activeElement === qInput) {
        if (qInput.value) {
          state.query = '';
          qInput.value = '';
          render();
        } else {
          qInput.blur();
        }
      }
    } else if (e.key === 'Escape') {
      location.hash = '';
    }
  });

  window.addEventListener('scroll', () => {
    $('#up').hidden = window.scrollY < 420;
  });
  $('#up').onclick = () => scrollTo({ top: 0, behavior: 'smooth' });

  history.scrollRestoration = 'manual';
  window.addEventListener('hashchange', showRoute);
  showRoute();
})();
