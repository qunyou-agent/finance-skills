# opentdx-viewer：纯前端 A 股看盘系统

基于 opentdx-ts 的实盘看盘系统 — 纯前端 SPA + Bun HTTP/WS 数据网关。

## 架构

```
浏览器 (React SPA) ──REST/WS──▶ Gateway (Bun) ──TCP 7709──▶ TDX 行情
   137KB gzip                    59MB binary
```

## Gateway 关键模式

### URLSearchParams 陷阱（必记）

Bun.serve 的路由 handler 中 `req.query` 是 URLSearchParams 对象，**不支持属性访问**：

```ts
// ❌ 错误 — 永远返回 undefined
const q = req.query.q;

// ✅ 正确
const q = req.query.get('q');
```

示例：封装 `q(p, key)` helper：
```ts
const q = (p: URLSearchParams, key: string) => p.get(key) || '';
const period = +q(p, 'period') || 4;
```

### 轻量 URL 模式路由

不依赖 Express/Fastify，自实现路径参数匹配：
```ts
function compile(path: string): { pattern: RegExp; paramKeys: string[] } {
  const paramKeys: string[] = [];
  const regexStr = path.replace(/:([^/]+)/g, (_, key) => { paramKeys.push(key); return '([^/]+)'; });
  return { pattern: new RegExp(`^${regexStr}$`), paramKeys };
}
```

### 连接池管理

opentdx 客户端通过 `TdxClient.init()` 建立三条连接（MAC stock + 标准协议 + 扩展市场），全生命周期复用：
```ts
const tdx = new TdxClient();
await tdx.init();  // stock.connect + login, standard.shareTransport + login, goods.connect
```

### 标准客户端兼容性

标准客户端通过 `shareTransport(stockClient)` 复用 MAC 连接。在此环境下 `std.count()`, `std.list()` 实测返回空。替代方案：
- 使用 `stock.boardMembers('881001', count)` 获取活跃 A 股列表
- 使用 `stock.topBoard('881001', count)` 获取涨幅排行

### K-line 复权参数

StockClient.kline 的 fq 参数是 `ADJUST` 枚举（数字），不是字符串：
```ts
const fq = fqParam === 'hfq' ? 2 : fqParam === 'none' ? 0 : 1; // default QFQ=1
```

### Tick 数据格式规范化

TDX 返回 `{preClose, ticks: [...]}`，前端期望 `{preClose, data: [...]}`，在 gateway 层做格式转换。

### WebSocket 实时推送

订阅制模式：客户端发送 `{action:'subscribe', codes:[...]}`，gateway 每 3s 轮询批量报价并广播给所有客户端。

## 前端架构

### 技术栈

- React 19 + Vite 6 + Tailwind CSS
- lightweight-charts (TradingView) — 蜡烛图引擎
- Zustand — 轻量状态管理
- react-router-dom — SPA 路由

### 设计系统

Binance 暗色主题 CSS 变量：
```css
--bg-primary: #0B0E11;    --bg-secondary: #1E2329;
--green: #0ECB81;         --red: #F6465D;
--yellow: #F0B90B;
```

涨跌闪动动画：
```css
@keyframes flash-green { 50% { background: var(--green-bg); } }
.flash-up { animation: flash-green 0.6s ease; }
```

### K线图实现

lightweight-charts 集成：
- 蜡烛图 + 均线叠加（MA5/10/20/60 可开关）
- 成交量柱状图（副图1）
- MACD（DIF/DEA/柱，副图2）
- RSI（14周期 + 70/30 参考线，副图3）
- KDJ（9/3/3 参数）
- BOLL（20周期/2σ）

### 分时图自绘

Canvas 2D 自绘，避免引入额外库：
- 价格折线 + 半透明渐变填充
- 昨日收盘虚线基准
- 均价虚线
- 成交量柱状图
- 5 段 Y 轴标注
- Retina 适配（devicePixelRatio）

### 状态管理

Zustand stores：
- `useAppStore` — 连接状态、指数数据、自选列表
- `useQuoteStore` — 实时报价 Map
- `useKlineStore` — K线缓存 (key, bars)

### 页面结构

| 路由 | 页面 | 功能 |
|------|------|------|
| `/` | Dashboard | 涨幅榜 + 成交额榜 |
| `/watchlist` | 自选列表 | localStorage 持久化 + 实时报价 |
| `/stock/:code` | 个股详情 | K线/分时/盘口/资金/板块 |
| `/market` | 行情中心 | 涨幅/跌幅/成交额/换手 四榜 |
| `/sectors` | 板块热力图 | Canvas treemap + 点击选股 |
| `/capital-flow` | 资金流向 | 主力资金排行 |

### 离线缓存

IndexedDB 缓存 K线数据（1h TTL）：
```ts
const DB_NAME = 'opentdx'; const STORE = 'klines';
// cacheGet(key) → data | null
// cacheSet(key, data) — 存储 {key, data, updatedAt}
```

### 响应式断点

移动端适配：`sm:`, `md:`, `lg:`, `xl:` 断点
- 侧边栏：移动端可折叠
- 表格：小屏幕隐藏次要列
- 图表：全宽自适应

## 构建与部署

```bash
# 编译 Gateway 二进制
cd gateway && bun build src/index.ts --compile --outfile dist/gateway
# → 59MB standalone executable

# 构建前端
cd web && npx vite build
# → 434KB JS / 138KB gzip

# 生产部署
./gateway/dist/gateway &
cp nginx.conf /etc/nginx/sites-enabled/opentdx
```

Nginx 配置要点：
- SPA fallback: `try_files $uri $uri/ /index.html`
- API 代理: `/api` → `http://127.0.0.1:8890`
- WebSocket 代理: `/ws` → `http://127.0.0.1:8890` with `Upgrade` headers
