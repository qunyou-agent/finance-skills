# opentdx → FastAPI → Next.js 全栈模板

## 项目结构
```
project/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI入口 + WebSocket + lifespan
│   │   ├── config.py        # pydantic-settings
│   │   ├── data/
│   │   │   ├── provider.py  # opentdx DataProvider 单例
│   │   │   ├── models.py    # Pydantic 响应模型
│   │   │   └── transform.py # 原始数据→响应模型转换
│   │   ├── routers/
│   │   │   ├── quotes.py    # 行情 /api/v1/quotes
│   │   │   ├── klines.py    # K线 /api/v1/klines
│   │   │   ├── market.py    # 市场扫描 /api/v1/market
│   │   │   └── analysis.py  # 技术指标 /api/v1/analysis
│   │   ├── services/
│   │   │   └── indicator.py # 纯Python指标(MA/MACD/RSI/KDJ/BOLL/ATR)
│   │   └── ws/
│   │       └── market.py    # WebSocket实时推送
│   └── data/                # SQLite数据库文件
└── frontend/
    └── src/
        ├── app/
        │   ├── layout.tsx   # RootLayout + TooltipProvider
        │   ├── globals.css  # Binance暗色主题
        │   └── page.tsx     # 自选股Dashboard
        ├── components/ui/   # shadcn/ui组件
        └── lib/
            └── api.ts       # API客户端 + TypeScript类型
```

## 后端关键模式

### DataProvider (单例 + 懒连接)
```python
class DataProvider:
    _instance = None
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._client = MacStandardClient(True, True, True)
            cls._instance._connected = False
        return cls._instance
    
    @property
    def client(self):
        if not self._connected:
            self._client.connect()
            self._client.login()
            self._connected = True
        return self._client
```

### 市场自动推断
```python
def infer_market(code: str) -> int:
    if code.startswith(("000","001","002","003","300","301")):
        return 0  # 深圳
    if code.startswith(("8","4")):
        return 2  # 北证
    return 1  # 上海(默认)
```

### 指数代码映射
```python
INDEX_CODES = {
    "sh": (1, "000001"), "sz": (0, "399001"),
    "cyb": (0, "399006"), "kcb": (1, "000688"),
    "bj": (2, "899050"), "hs300": (1, "000300"),
    "zz500": (1, "000905"),
}
```

### 技术指标（纯Python，不依赖opentdx）
- MACD: EMA12/EMA26/DEA9
- RSI: 14周期SMA平滑
- KDJ: 9日RSV → 3日平滑
- BOLL: 20日MA ± 2σ
- ATR: 14日真实波幅均值
- 全部接受 `list[float]` 输入

## 前端关键模式

### Next.js 16 + shadcn/ui 初始化
```bash
npx create-next-app@latest frontend --typescript --tailwind --app
npx shadcn@latest init -d
npx shadcn@latest add card table badge scroll-area tabs separator select dialog sheet tooltip -y
```

### Binance暗色主题 (globals.css)
- `--background: #0b0e11`
- `--card: #1e2329`
- `--primary: #f0b90b` (Binance黄)
- `--border: #2b3139`
- A股红涨绿跌: `text-up: #ef4444`, `text-down: #14b8a6`

### API客户端模式
```typescript
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8889";

async function fetchJSON<T>(url: string): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
```

### 5秒轮询 + useEffect
```typescript
useEffect(() => {
  refresh();
  const timer = setInterval(refresh, 5000);
  return () => clearInterval(timer);
}, []);
```

## 踩坑

1. **opentdx返回的datetime是Python对象**，不是字符串 → 需 `.strftime("%Y-%m-%d")`
2. **get_quotes不返回name字段** → 前端用NAME_MAP硬编码映射
3. **change_pct需自行计算**，raw data无此字段
4. **MacStandardClient的get_symbol_info返回None** → 不要依赖
5. **Next.js 16用Tailwind v4**，shadcn@latest兼容
6. **FastAPI WebSocket中调用同步opentdx会断开连接(code=1006)** → 用SSE或polling代替
