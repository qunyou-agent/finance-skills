---
name: opentdx-architecture
description: opentdx 项目架构重构指南 — bitmap预设系统、统一接口层、Client适配模式及踩坑记录
version: 0.1.0
---

# opentdx 项目架构重构指南

## 项目概况
- 路径: ~/Documents/opentdx
- 作者: LisonEvf (用户本人)
- 三套协议: quotation(A股), ex_quotation(扩展市场), mac_quotation(Mac协议)
- 五个Client: QuotationClient, exQuotationClient, macQuotationClient, macExQuotationClient, TdxClient(门面)

## 架构设计模式

### 1. Bitmap 预设系统 (`utils/bitmap.py`)
- **preset()** — 声明式注册，支持引用已注册预设名字符串组合
- **resolve_fields()** — DSL解析器: `"ohlc+vol"`, `"DEFAULT"`, `FieldBit.OPEN`, `Fields.OHLC`, `None`
- **list_presets()** — 返回预设清单（供MCP schema用）
- 预设同时挂到 `Fields.OHLC` 等类属性保持向后兼容
- hex注释保留在 preset() 上方供测试提取: `# ffbc81cc3f080300000000000000000000000000`

### 2. 统一接口层 (`protocol.py`)
- **TdxProtocol** — `@runtime_checkable` Protocol class
- **ParserAdapter** — 三套Parser的统一适配（`for_quotation()`/`for_ex_quotation()`/`for_mac_quotation()`），零侵入
- **ClientCapabilities** — 能力声明模板，`ClientCapabilities.quotation()` 等工厂方法

### 3. Client 层
- BaseStockClient 增加 `capabilities` 类属性
- 各子类声明 `capabilities = ClientCapabilities.xxx()`
- CommonClientMixin 的 `sp()` 改为子类覆盖 `_mac_hosts` 类属性，不再用 `__class__.__name__` 判断
- QuotationClient._mac_hosts = mac_hosts, exQuotationClient._mac_hosts = mac_ex_hosts

## 踩坑记录

### 测试正则适配
- `test_bitmap_crosscheck.py` 从源码注释提取hex做ground truth
- 旧正则: `Fields\.(\w+)` → 新正则: `(?:Fields\.(\w+)|preset\("(\w+)\")`
- 测试用 `importlib.util` 直接加载bitmap.py绕过 `__init__.py` 的 Python 3.9 兼容问题
- 系统Python 3.9不支持 `typing.override`，但项目 requires-python>=3.12

### 已修的bug
- `Fields.ENHANCED` 在 `commonClientMixin.top_board_members()` 中被引用但未定义 → 现在由 preset("ENHANCED") 注册

### hex一致性（不可改动，测试依赖）
- DEFAULT bitmap = `ffbc81cc3f080300000000000000000000000000`
- COMMON bitmap = `fffe81cc3f080301000000000000000000000000`
- OVERVIEW bitmap = `ffffffff58ff07000000020000000000000000`

## 文件改动清单
| 文件 | 改动类型 |
|------|----------|
| `utils/bitmap.py` | 核心重构: preset+resolve_fields+DSL |
| `utils/bitmap.pyi` | 类型存根同步 |
| `protocol.py` | 新增: TdxProtocol+ParserAdapter+ClientCapabilities |
| `client/baseStockClient.py` | 增加 capabilities 类属性 |
| `client/quotationClient.py` | capabilities + _mac_hosts |
| `client/exQuotationClient.py` | capabilities + _mac_hosts |
| `client/macQuotationClient.py` | capabilities |
| `client/commonClientMixin.py` | sp()改为_mac_hosts, 删除__class__.__name__判断 |
| `__init__.py` | 导出新接口 |
| `tests/test_bitmap_crosscheck.py` | 正则适配preset()格式 |

## mac_quotation Parser 审计（2026-05-09 真实运行测试）

14个parser类全部通过真实运行测试。核心发现：

### 已修复
- ✅ `SymbolInfo`/`FileList`/`FileDownload` 已在 `parser/mac_quotation/__init__.py` 导出
- ✅ `Auction` → `SymbolAuction` 类重命名
- ✅ `unkonw_action_price` → `unknown_action_price` (bitmap.py FIELD_BITMAP_MAP 0x0e / FieldBit enum / PresetField.COMMON 三处)

### 确定性bug（未修）
- `SymbolTransaction.market` 返回 int 未转枚举，与其他parser不一致
- `Unusual` 返回 list 而非 dict，与其他parser不一致
- `SymbolBelongBoard`/`SymbolCapitalFlow` 返回 DataFrame，与其他parser返回 dict 不一致

### 待逆向确认的字段命名
- `some_bitmap` (0x1e) — 无意义名称
- `unknown_34` (0x22) — 无意义名称
- `unknown_close_price` — 返回负数，可能不是close
- `v1,v2,v3,v4` (unusual) — 完全无意义
- `vr` (SymbolInfo) — 实际是vol_ratio
- `minutes` (TickCharts tick) — 返回时间字符串非分钟数

### 命名一致性
- `Auction` 类名缺 `Symbol` 前缀（应为 `SymbolAuction`）
- `TickCharts` 类名缺 `Symbol` 前缀
- `file_query.py` 含 FileList + FileDownload 两个类

### 测试注意事项
- 必须用项目 .venv (Python 3.12)，系统Python 3.11 缺 `typing.override`
- `BoardMembersQuotes.sort_order` 要求 `SORT_ORDER` 枚举，不能传 int
- `SymbolTransaction.query_date` 参数接受 `date` 对象，不接受 int
- `TickCharts` 参数是 `query_date` 不是 `start_day`

## 字段逆向进度
- ✅ Task1: __init__.py补导出 + Auction→SymbolAuction
- ✅ Task2: bitmap.py typo unkonw→unknown (FIELD_BITMAP_MAP/FieldBit/PresetField.COMMON)
- ⏳ Task3: unusual.py v1-v4字段逆向 (v1=float, v2=float, v3=str时间, v4=float百分比)
- ⏳ Task4: bitmap unknown字段 (some_bitmap/unknown_34/unknown_close_price)
- ⏳ Task5: SymbolInfo vr→vol_ratio确认 + SymbolTransaction market转枚举
- 运行: `cd ~/Documents/opentdx && .venv/bin/python3 -c "..."`
- 连接: `macQuotationClient(raise_exception=True), hosts=mac_hosts, connect().login()`
- 13个mac_quotation parser全部实测返回正常

## API 字段映射手册（2026-05-16 实盘验证）

### get_quotes() 返回字段（MacStandardClient）
- **价格用 `close`** 不是 `price`
- **没有 `change_pct`** — 必须 `(close - pre_close) / pre_close * 100`
- **没有 `name`** — Mac协议不返回股票名称，需用代码映射表
- `handicap.bid[]/ask[]` 包含 `price` 和 `vol`
- `rise_speed` 返回字符串如 `"0.00%"`，需 strip `%` 转 float
- `turnover` 是换手率（已计算好的 %）
- `vol` 是成交量，`amount` 是成交额

### get_symbol_bars() 返回字段（K线）
- **日期字段是 `datetime`**（Python datetime对象），不是 `date` 字符串
- 取值: `bar["datetime"].strftime("%Y-%m-%d")`
- 价格直接是元（非角），无需 /10（mac协议特有）
- `vol` 是 float 类型，`amount` 是 float
- `float_shares` 是流通股本，`turnover` 是换手率%

### 不可用的API
- `get_symbol_info()` → 返回 None（Mac协议不支持）
- `get_stock_quotes_list()` → 返回 None（MacStandardClient）
- `get_list()` → 返回 None（MacStandardClient）
- 名称只能通过代码映射表或 `get_board_members_quotes(CATEGORY.A, ...)` 获取

### 可靠的排名/列表查询方法
- **全市场排名**: `get_board_members_quotes(CATEGORY.A, count=N, sort_type=SORT_TYPE.CHANGE_PCT, ...)` — 返回含 `name` 的完整数据
- **板块排名**: `get_board_list(BOARD_TYPE(board_type), count=N)` — 返回 `[{code, name, change_pct, stock_count, lead_stock}]`
- **板块成分**: `get_board_members_quotes("881001", count=N, ...)` — 板块代码字符串

### 板块符号速查 & 搜索实现 → [references/tdx-board-symbols.md](references/tdx-board-symbols.md)
- `880001` = 全A股 (800只上限), `881001` = 煤炭板块 (32只)
- 单次最多800只，不支持翻页——需多维度排序+去重实现搜索覆盖
- TS 搜索：双维度(`TOTAL_AMOUNT` + `CHANGE_PCT`)聚合去重，代码用 `startsWith` 精确匹配

### get_stock_top_board() 数据结构（2026-05-16验证）
返回 dict，keys: `increase`, `decrease`, `amplitude`, `rise_speed`, `fall_speed`, `vol_ratio`, `pos_commission_ratio`, `neg_commission_ratio`, `turnover`
- 每个key是list，每项含 `{market (enum), code, price, value}`
- `value` 含义因key而异（increase=涨跌额, turnover=成交额, vol_ratio=量比, etc.）
- **每类只返回20条**，不可翻页
- **不含name** — 不适合直接展示，需二次查询

### get_tick_chart() 数据结构（2026-05-16验证）
返回 dict，keys: `market`, `code`, `name`, `decimal`, `category`, `vol_unit`, `time`, `pre_close`, `open`, `high`, `low`, `close`, `momentum`, `vol`, `amount`, `turnover`, `avg`, `industry`, **`charts`**, `query_date`, `reserved_flags`, `ref_price`
- **`charts`** 是 list，每项: `{time: datetime.time, price: float, avg: float, vol: int, momentum: float}`
- `time` 是 `datetime.time` 对象，需 `.strftime("%H:%M")` 序列化
- 通常240条（9:30-15:00每分钟一条）
- `name` 字段可用（含股票名称）

### 数据转换模板
```python
def transform_quote(raw: dict) -> dict:
    close = raw.get("close", 0)
    pre_close = raw.get("pre_close", 0)
    change_pct = round((close - pre_close) / pre_close * 100, 2) if pre_close else 0
    handicap = raw.get("handicap", {}) or {}
    return {
        "code": raw.get("code"),
        "price": close,
        "pre_close": pre_close,
        "open": raw.get("open", 0),
        "high": raw.get("high", 0),
        "low": raw.get("low", 0),
        "change": round(close - pre_close, 3),
        "change_pct": change_pct,
        "volume": int(raw.get("vol", 0)),
        "amount": raw.get("amount", 0),
        "turnover_rate": round(raw.get("turnover", 0), 2),
        "bid_prices": [b.get("price", 0) for b in handicap.get("bid", [])[:5]],
        "bid_volumes": [b.get("vol", 0) for b in handicap.get("bid", [])[:5]],
        "ask_prices": [a.get("price", 0) for a in handicap.get("ask", [])[:5]],
        "ask_volumes": [a.get("vol", 0) for a in handicap.get("ask", [])[:5]],
    }
```

## Web服务器集成模式（2026-05-16验证）

### FastAPI + opentdx 关键模式

1. **懒加载连接**：非交易时段TDX超时30s+，不能在模块导入时connect()
```python
_client = None
_lock = threading.Lock()

def get_client():
    global _client
    if _client is not None and _client.connected:
        return _client
    with _lock:
        if _client is not None and _client.connected:
            return _client
        c = MacStandardClient(heartbeat=True, auto_retry=True)
        c.connect()
        c.login()
        _client = c
        return c
```

2. **ThreadPoolExecutor**：opentdx调用是同步阻塞的，FastAPI async handler中必须`await loop.run_in_executor(executor, sync_fn, args)`

3. **价格标准化**：`get_kline` 返回角为单位 → `price/10`；指数特殊规则不同

4. **MARKET/PERIOD 枚举**：不能用int，必须 `MARKET(mkt_int)` / `MARKET.SH` / `MARKET.SZ`，`PERIOD.DAILY`

5. **connect() 先于 login()**：`MacStandardClient()` 后必须显式 `.connect()` 再 `.login()`，否则 connected=False

6. **WebSocket陷阱**：FastAPI WebSocket handler中调用同步阻塞函数会断开连接(code=1006) → 必须用run_in_executor或改用SSE/polling

7. **get_index_info(all_stock=True) 可能返回None**：非交易时段不可靠 → 改用 `get_kline(MARKET.SH, '999999', PERIOD.DAILY, 0, 3)` 逐指数拉K线

### 启动命令
```bash
/Users/lisonevf/Documents/tdx_mcp/venv/bin/python \
  /Users/lisonevf/Documents/opentdx/web/backend.py
```

## TypeScript 重构 V2.2 — Parser 统一 + msg_id 全量审计 (2026-05-17)

### 核心问题驱动
用户反馈：**"还是缺漏了大量解析器"** + **"解析代码不够简洁、统一，可读性很差"**。两个问题同时解决。

### msg_id 审计方法论（铁律）
初次TS重构的msg_id有 **9/17 MAC + 5/31 标准 + 6/22 扩展 = 20个错误**。根本原因：凭记忆编写，未对照Python源码逐行验证。

**正确流程（必须逐协议执行）**:
```bash
# 1. 提取 Python 所有 parser 的 msg_id
for f in opentdx/parser/mac_quotation/*.py; do
  name=$(basename $f .py)
  mid=$(grep -o 'register_parser([^)]*)' "$f" | head -1)
  echo "$name: $mid"
done | sort

# 2. 提取 TS 所有 parser 的 msg_id
grep -n "MSG_ID = 0x" src/parser/stock.ts

# 3. 逐行对比，标注差异
# 4. 对 standard.ts / extended.ts 重复步骤1-3
```

**MAC协议修正（9个）**:
| Parser | 旧值 | 正确值 |
|--------|------|--------|
| SymbolTickChart | 0x1230 | 0x122D |
| SymbolTransaction | 0x1231 | 0x122F |
| Auction | 0x1256 | 0x123D |
| BoardList | 0x123B | 0x1231 |
| TickCharts | 0x1233 | 0x123E |
| CapitalFlow | 0x1258 | 0x1218(cust=2) |
| Unusual | 0x1259 | 0x1237 |
| FileList | 0x1245 | 0x1215 |
| FileDownload | 0x1246 | 0x1216 |

**标准协议修正（5个）**:
| Parser | 旧值 | 正确值 |
|--------|------|--------|
| StdCountParser | 0x530 | 0x44e |
| StdQuotesListParser | 0x53c | 0x54b |
| StdTickChartParser | 0x53b | 0x537 |
| StdTransactionParser | 0x531 | 0xfc5 |
| HeartBeatParser | 0x01 | 0x04 |

**扩展协议修正（6个）**:
| Parser | 旧值 | 正确值 |
|--------|------|--------|
| ExChartSamplingParser | 0x2425 | 0x254d |
| ExKlineParser | 0x523 | 0x23ff |
| ExQuotesParser | 0x54c | 0x248a |
| ExQuotesListParser | 0x53c | 0x2484 |
| ExServerInfoParser | 0x15 | 0x2454 |
| ExTickChartParser | 0x53b | 0x248b |

### 扩展协议关键差异
扩展协议(ex_quotation/)使用 **0x23xx-0x25xx** 区间的 msg_id，与标准协议(0x5xx/0xfxx)完全不同。**不能复用标准协议的msg_id**。login也不同：标准Login=0x0d(body=1B), 扩展Login=0x2454(body=80B hex)。

### Parser 合并模式（18文件→3文件）

**旧架构** (18个散文件，大量重复):
```
parser/stock/server.ts (66行，含自己的bitmap工具)
parser/stock/bar.ts (112行)
parser/stock/quotes.ts (126行，含buildBitmap/parseBitmap重复)
parser/stock/board.ts (136行，含完全相同的bitmap代码)
... 14 more files
```

**新架构** (3个主题文件 + 1个共享工具):
```
parser/shared.ts      ← getPrice/parseBitmap/parseQuotesResponse/ymdToDate/unpackFutures
parser/stock.ts       ← 17个MAC解析器, 每parser 10-20行
parser/standard.ts    ← 31个标准协议解析器
parser/extended.ts    ← 19个扩展协议解析器
```

**统一模式**:
```ts
// 每parser遵循固定模板:
export class ParserName extends BaseParser<T> {
  static override readonly MSG_ID = 0xXXXX;
  static override readonly HEAD = 1;        // MAC=1, 标准=0x0c
  static override readonly CUSTOMIZE = 0;   // 仅同msgId多用途时设置
  constructor(private params) { super(); }
  serialize(): Uint8Array { /* BinaryWriter 链式调用 */ }
  deserialize(body: Uint8Array): T { /* BinaryReader + bounds check */ }
}
```

### CUSTOMIZE 区分同 msgId 的 parser
CapitalFlow 和 BelongBoard 共用 `msgId=0x1218`，通过 `customize` 字段区分：
- BelongBoard: `CUSTOMIZE = 0` (默认)
- CapitalFlow: `CUSTOMIZE = 2`

实现要点：
1. `BaseParser` 新增 `static readonly CUSTOMIZE: number = 0`
2. `buildFrame(msgId, body, head, customize, needZip)` — customize写入帧头 offset 1-4
3. `transport.request()` — 仅当 customize=0 时用内部 cid 覆盖；非零时保留原值并用 customize 作为响应匹配 key

### serialize 字节数对齐（7个修正）
Python `struct.pack()` 格式直接决定字节数。本次发现并修正：
| Parser | 旧字节 | 正确字节 | Python格式 |
|--------|--------|----------|------------|
| ServerInit | 80 | **68** | `4+8+4+52` |
| TickChart | 30 | **38** | `<H22sI5H` |
| Auction | 28 | **40** | `<H22sII10x` |
| SymbolTransaction | 28 | **40** | `<H22sIIH10x` |
| TickCharts | 30 | **38** | `<H22sIHH6x` |
| CapitalFlow | 24 | **30** | `<H22sH4x` |

### 新增集成测试验证的解析器
MAC协议 **16/17** 通过（goodsList超时为扩展市场服务器问题）：
✅ ServerInfo ✅ Kline(daily) ✅ Kline(1min) ✅ BoardMembers
✅ Quotes ✅ SingleQuote ✅ TickChart ✅ Transaction
✅ Auction ✅ BoardList ✅ CapitalFlow ✅ MultiTickCharts
✅ SymbolInfo ✅ BelongBoard ✅ BinaryWriter/Reader ✅ GBK

标准协议 **7/7** 通过（2026-05-17 实盘）：
✅ Count(0x44e) — 深市23268只 ✅ List(0x44d) ✅ Kline(0x523)
✅ TickChart(0x537) — 240点 ✅ Transaction(0xfc5) ✅ Quotes(0x54c)
✅ StockList(0x452)

扩展协议 **未测** — 扩展市场服务器(7727端口)不可达。

## TypeScript 重构 V2.1 — Buffer原生重写 (2026-05-16)

### ⚠️ 用户偏好：拒绝Python味
用户明确要求：**"hex的解析，python味太重了，用typescript的高效方案替换"**。
TS代码必须用 Bun/Node 原生 Buffer API，不得使用 DataView + 手动偏移模仿 Python struct 风格。

### Buffer 原生二进制 I/O 模式

**BinaryWriter**: 用 `Buffer.allocUnsafe` + `write*LE` 系列方法
```ts
// ❌ Python味: DataView.setUint16(offset, v, true) + ensure()扩容复制
// ✅ TS原生: buf.writeUInt16LE(v, pos) — JIT内联单指令
export class BinaryWriter {
  private buf: Buffer;
  private pos = 0;
  constructor(cap = 128) { this.buf = Buffer.allocUnsafe(cap); }
  private grow(extra: number): void {
    if (this.pos + extra <= this.buf.length) return;
    const next = Buffer.allocUnsafe(Math.max(this.buf.length << 1, this.pos + extra));
    this.buf.copy(next, 0, 0, this.pos);
    this.buf = next;
  }
  u8(v: number): this  { this.grow(1); this.buf[this.pos++] = v & 0xff; return this; }
  u16(v: number): this { this.grow(2); this.buf.writeUInt16LE(v, this.pos); this.pos += 2; return this; }
  u32(v: number): this { this.grow(4); this.buf.writeUInt32LE(v, this.pos); this.pos += 4; return this; }
  f32(v: number): this { this.grow(4); this.buf.writeFloatLE(v, this.pos); this.pos += 4; return this; }
  bytes(b: Uint8Array): this {
    this.grow(b.length);
    (Buffer.isBuffer(b) ? b : Buffer.from(b.buffer, b.byteOffset, b.byteLength)).copy(this.buf, this.pos);
    this.pos += b.length; return this;
  }
  gbk(s: string, fixedLen: number): this { /* iconv.encode + fill(0) */ }
  build(): Uint8Array { return this.buf.subarray(0, this.pos); } // 零拷贝
}
```

**BinaryReader**: 用 `Buffer.read*LE` + `subarray` (零拷贝)
```ts
// ❌ Python味: new DataView(buf.buffer, buf.byteOffset, buf.byteLength) + getUint16(offset, true)
// ✅ TS原生: buf.readUInt16LE(pos) — 无 DataView 包装
export class BinaryReader {
  private buf: Buffer;
  private pos: number;
  constructor(data: Uint8Array, offset = 0) {
    this.buf = Buffer.isBuffer(data) ? data : Buffer.from(data.buffer, data.byteOffset, data.byteLength);
    this.pos = offset;
  }
  u8(): number  { return this.buf[this.pos++]!; }
  u16(): number { const v = this.buf.readUInt16LE(this.pos); this.pos += 2; return v; }
  u32(): number { const v = this.buf.readUInt32LE(this.pos); this.pos += 4; return v; }
  f32(): number { const v = this.buf.readFloatLE(this.pos); this.pos += 4; return v; }
  bytes(len: number): Uint8Array {
    const v = this.buf.subarray(this.pos, this.pos + len); // 零拷贝
    this.pos += len; return v;
  }
  gbk(len: number): string {
    const end = this.buf.indexOf(0, this.pos); // 直接在 Buffer 上找 \x00
    const effective = (end !== -1 && end < this.pos + len) ? end - this.pos : len;
    const slice = this.buf.subarray(this.pos, this.pos + effective);
    this.pos += len;
    return iconv.decode(slice, 'gbk');
  }
}
```

### 帧解析：直接 Buffer 偏移读取（零分配热路径）

帧响应头格式 `<IBIBHHH>` (16 bytes)，直接按偏移读：
```
byte 0-3:   prefix (u32)           ← 不关心
byte 4:     zipped (u8)            ← buf[offset+4]
byte 5-8:   customize (u32)        ← buf.readUInt32LE(offset+5)
byte 9:     unknown (u8)           ← 不关心
byte 10-11: msgId (u16)            ← buf.readUInt16LE(offset+10)
byte 12-13: zipSize (u16)          ← buf.readUInt16LE(offset+12)
byte 14-15: unzipSize (u16)        ← buf.readUInt16LE(offset+14)
```

**关键**: customize 在 offset+5 不是 offset+4（prefix 是 u32=4字节, zipped 是 u8=1字节）。

```ts
// ❌ Python味: 逐字段 skip(4)+u8()+u32()+skip(1)+u16()+u16()+u16()
// ✅ TS原生: 4次 direct read 替代7次方法调用
private _parseChunks(buf: Buffer): void {
  let offset = 0;
  while (offset + 16 <= this.rxLen) {
    const customize = buf.readUInt32LE(offset + 5);
    const msgId     = buf.readUInt16LE(offset + 10);
    const zipSize   = buf.readUInt16LE(offset + 12);
    const unzipSize = buf.readUInt16LE(offset + 14);
    const frameEnd  = offset + 16 + zipSize;
    if (frameEnd > this.rxLen) break;

    let body: Buffer = buf.subarray(offset + 16, frameEnd); // 零拷贝
    if (zipSize !== unzipSize) body = inflateSync(body);

    this.frameHandler?.({ customize, msgId, zipped: zipSize !== unzipSize, body });
    offset = frameEnd;
  }
  // 保留未消费尾部
  if (offset > 0) {
    const remaining = buf.subarray(offset);
    this.rx = remaining.length > 0 ? [remaining] : [];
    this.rxLen = remaining.length;
  }
}
```

### 数据累积：惰性 Buffer 链表

```ts
// ❌ Python味: 每次 _onData 创建 merged = new Uint8Array(rxLen + chunkLen)
// ✅ TS原生: Buffer数组 + 仅多块时惰性 concat
private rx: Buffer[] = [];
private rxLen = 0;

private _feed(chunk: Buffer): void {
  this.rx.push(chunk);
  this.rxLen += chunk.length;
  if (this.rx.length > 1) {
    const merged = Buffer.concat(this.rx); // 仅多块时合并
    this.rx = [merged];
    this.rxLen = merged.length;
  }
  this._parseChunks(this.rx[0]!);
}
```

### customize 回填：Buffer.writeUInt32LE

```ts
// ❌ Python味: new DataView(payload.buffer, payload.byteOffset, payload.byteLength).setUint32(1, cid, true)
// ✅ TS原生: buf.writeUInt32LE(cid, 1) — 直接内存写入
const buf = Buffer.isBuffer(payload) ? payload : Buffer.from(payload.buffer, payload.byteOffset, payload.byteLength);
buf.writeUInt32LE(cid, 1);
```

## TypeScript 重构 V2.0 (2026-05-16 完整)

### ⚠️ 重构铁律：不要遗漏
Python opentdx 有 **61个解析器文件** (mac_quotation 16 + quotation 25 + ex_quotation 18 + baseParser)。
初次TS重构只做了12个MAC核心解析器，遗漏47个。用户明确要求"不要遗漏"后补到22个TS解析器文件 + 标准/扩展协议覆盖。
**教训**: TS重构时必须对照Python目录逐文件审计，不得凭记忆"差不多"。

### 项目概述
- 路径: `~/Documents/opentdx-ts`
- 运行时: **Bun 1.3+** (Bun.connect TCP 性能最优), 兼容 Node.js
- 依赖: `iconv-lite` (GBK编码), `@types/bun`
- 构建: `bun build src/index.ts --outdir dist --target bun`
- 编译二进制: `bun run compile` → `dist/opentdx` (59MB); `bun run compile:mcp` → `dist/opentdx-mcp` (59MB)
- 测试: `bun test tests/integration.test.ts --timeout 60000`
- **15/15** 集成测试通过实盘验证 (11 core + 4 new parsers)

### 核心文件 (39个.ts, ~4,000行 vs Python ~4,900行)
- **解析器覆盖**: 22个TS解析器 vs Python 61个 — MAC 16全覆盖 + 标准协议10核心 + 扩展协议7核心
- 剩余未覆盖25个为历史数据/离线分析类，线上实盘不需要
| 层 | 文件 | 职责 |
|---|---|---|
| 类型 | `types/enums.ts` | MARKET/PERIOD/CATEGORY 等12个枚举 + HostEntry + 主站/扩展站列表 |
| 类型 | `types/fields.ts` | 80+ FieldDef + PresetField(COMMON/ENHANCED/FULL) + PRESET_FIELDS |
| 类型 | `types/protocol.ts` | KlineResponse/QuotesResponse/Transaction/AuctionResponse 等接口 |
| 工具 | `utils/binary.ts` | BinaryWriter/Reader (DataView 零拷贝) + gbk() via iconv-lite + unpack() |
| 工具 | `utils/log.ts` | 结构化日志 (debug/info/warn/error, setLevel) |
| 传输 | `core/connection.ts` | Bun TCP + `_onData` 缓冲区累积 + 循环解帧 + raceServers(Promise.any) |
| 传输 | `core/transport.ts` | ProtocolTransport (Promise分发器, request-timeout) + buildFrame |
| 传输 | `core/heartbeat.ts` | HeartbeatManager (setInterval, touch(), 连续20次无响应断开) |
| 传输 | `core/retry.ts` | 指数退避重试 ([0.1, 0.5, 1, 2]秒) + withRetry<T>() 泛型 |
| 解析器基类 | `parser/base.ts` | BaseParser<TRes> + buildFrame() |
| 解析器 | `parser/registry.ts` | ParserRegistry (msgId→Class) + autoRegister |
| MAC协议(16) | `parser/stock/*.ts` | server/bar/quotes/board/board_list/tick/multi_tick/transaction/auction/capital_flow/unusual/file/goods_list/kline_offset/belong_board/symbol_info |
| 标准协议(12) | `parser/standard/*.ts` | server(Login+HeartBeat)/kline(变长价格)/top_board/quotes/quotes_list/count/list/tick/transaction/index_info |
| 扩展协议(7) | `parser/extended/index.ts` | login/kline/quotes_list/tick/transaction/quotes/server_info |
| 客户端 | `client/base.ts` | 自动重连 + `request<T>()` + `paginatedRequest()` |
| 客户端 | `client/stock.ts` | A股客户端 (20个方法: login/kline/quotes/quote/boardMembers/topBoard/boardList/tickChart/multiTickCharts/transactions/auction/capitalFlow/marketMonitor/downloadFile/goodsList/klineOffset/belongBoard/symbolInfo) |
| 客户端 | `client/goods.ts` | 扩展市场客户端 (骨架: kline/quotes/quote) |
| 客户端 | `client/unified.ts` | TdxClient — 统一入口 (init()→autoLogin/close(), [Symbol.asyncDispose]) |
| 客户端 | `client/standard.ts` | StandardClient — 标准协议A股 (10个方法) |
| 客户端 | `client/extended.ts` | ExtendedClient — 扩展市场 (6个方法) |
| MCP | `src/mcp/server.ts` | MCP Server — JSON-RPC over stdio, 12个tools + 3个resources, 编译后59MB单文件 |

### 关键设计决策
1. **组合代替Mixin**: StockClient extends BaseClient，不再用 Python 的多重继承 MacQuotationMixin
2. **自动分页**: 每个支持分页的方法内置 while 循环 (pageSize=80/150/700/1000/600 per tool)
3. **Promise分发器**: `Map<cid, PendingRequest>` 替代 Python 的 Future + threading.Lock
4. **服务器竞速**: `Promise.any()` 替代 ThreadPoolExecutor
5. **事件驱动收帧**: `_onData(chunk)` 累积缓冲区 + 循环解帧，一个事件循环处理所有I/O
6. **GBK编码**: `iconv-lite` npm包 — `iconv.encode/decode` 替代 TextEncoder (UTF-8 only)
7. **MCP Server**: 纯 `process.stdin/stdout` JSON-RPC — 无额外依赖，编译后59MB单文件直接部署
8. **Bun TCP模式**: `open(sock)` 回调参数才是可写socket，保存为 `sockRef`；`Bun.connect()`返回值无 `.end()`

### 通讯效率对比
| 指标 | Python | TypeScript(Bun) |
|---|---|---|
| TCP竞速 | ThreadPoolExecutor(10线程) | Promise.any(异步) |
| 响应分发 | Future + threading.Lock | Map + PromiseResolver (无锁) |
| 二进制解析 | struct.pack/unpack (每次新对象) | DataView 原地读写 (零拷贝) |
| 心跳 | Thread + Event.wait(15s) | setInterval (1个线程省掉) |
| 自动重试 | 手动 while + sleep | 泛型 withRetry + 指数退避 |
| K线请求耗时 | ~20ms | ~18ms |

### 二进制帧格式 (实施中发现的关键修正)
- **请求帧**: `<BIBHH` = head(u8) + customize(u32) + unknown(u8, always=1) + zipSize(u16) + unzipSize(u16) → 8字节头 + body
- **body开头**: msgId(u16) + payload (与Python BaseParser.serialize()一致)
- **响应帧**: `<IBIBHHH` = prefix(u32) + zipped(u8) + customize(u32) + unknown(u8) + msgId(u16) + zipSize(u16) + unzipSize(u16) → 16字节头
  - **直接Buffer读取偏移**: customize=offset+5, msgId=offset+10, zipSize=offset+12, unzipSize=offset+14
- **解压条件**: `zipSize !== unzipSize` (仅当不同时zlib解压)
- **压缩格式**: zlib (不是raw deflate) — Bun中用 `import { inflateSync } from "node:zlib"`
  - `Bun.inflateSync()` 是 raw deflate，不能用于zlib格式 → 报错 "invalid stored block lengths"
- **head值**: 0x0c=标准协议, 0x01=MAC协议, 0x02=扩展协议(如 CapitalFlow)

### 实施中踩过的坑 (完整列表)
1. **Bun TCP**: `open(sock)` 回调参数才是可写socket，`Bun.connect()`返回值无end()方法
2. **ServerInit (0x120F)**: MAC协议必须先调用此初始化消息，否则数据请求返回空/1字节
3. **ServerInit deserialize**: date1+ts1 在 sessions 之前 (共8字节)，漏掉导致整个响应解析偏移
4. **板块代码转换**: "881001" → `exchange_board_code()` → 21001 (不是parseInt=881001)
5. **字段位图命名**: `FIELD_DEFS[key].toLowerCase()` → `close/main_net_amount` (不是驼峰)
6. **categoryFlag u16**: SymbolBar deserialize中该字段是H(u16)不是B(u8) — 1字节偏移导致全部解包错误
7. **pageSize u8**: BoardMembers serialize中该字段是B(1字节)不是H(2字节) — 多1字节导致服务器返回0条
8. **分时图每tick 18字节**: `<HffIf` (minutes+price+avg+vol+momentum) 不是8字节
9. **逐笔成交每笔18字节**: `<IfIIH` 不是12字节 — 缺trade_count(u32)+bs_flag(u16)
10. **竞价每笔16字节**: `<IfIi` — 完全重写，旧版格式完全不匹配
11. **SymbolBar serialize**: count=H(u16), fq=H(u16) 不是 u32+u8 — 2字节偏移
12. **Auction/SymbolTransaction serialize**: 缺10x padding (共20字节空白)
13. **多日分时**: preCloseDates是5×u32+5×f32 (40字节) — 不是简单的日期列表
14. **SymbolBelongBoard vs SymbolCapitalFlow**: 两者共用msg_id=0x1218但head不同(0x01 vs 0x02) — query_string区分("Stock_GLHQ" vs "Stock_ZJLX")
15. **Bun循环导入**: `export { X } from './all.ts'` 中 all.ts 如果也 re-export 自身会导致 "Detected cycle" — 拆成独立文件或单文件合并
16. **iCloud Documents极慢**: `~/Documents` 是iCloud同步目录，`ls`/`find`/`stat` 会超时 → 批量操作用 write_file/write_files 替代 terminal

### Bun 编译注意事项
- `bun build --target bun` 生成 `.js` bundle (600KB) — 用于库引用
- `bun build --compile` 生成独立二进制 (59MB) — 包含Bun运行时
- MCP Server编译: `bun build src/mcp/server.ts --compile --outfile dist/opentdx-mcp`
- MCP Server 使用 `process.stdin/stdout` (Bun兼容Node.js stream API)
- `iconv-lite` npm包在Bun中正常工作 (GBK编码)

### 解析器 msg_id 速查表 (2026-05-17 全量审计 — MAC+标准+扩展 全部对齐Python)

#### MAC协议 (17个) — 全部实盘通过
| 解析器 | msg_id | cust | 序列化格式 |
|---|---|---|---|
| ServerInit | 0x120F | 0 | 68B fixed (04002d31...) |
| SymbolBar | 0x122E | 0 | `<H22sHHIHHbbbBH4s` |
| SymbolQuotes | 0x122B | 0 | 20B bitmap + H + N×24B |
| BoardMembers | 0x122C | 0 | u32+9pad+H+u32+u8+u8+u8+u8+bitmap |
| SymbolTickChart | 0x122D | 0 | `<H22sI5H` 38B |
| SymbolTransaction | 0x122F | 0 | `<H22sIIH10x` 40B |
| Auction | 0x123D | 0 | `<H22sII10x` 40B |
| BoardList | 0x1231 | 0 | `<HHBBHH8x` 18B |
| TickCharts | 0x123E | 0 | `<H22sIHH6x` 38B |
| CapitalFlow | 0x1218 | **2** | `<H22sH4x` 30B |
| BelongBoard | 0x1218 | **0** | `<H8s16x21s` 48B |
| Unusual | 0x1237 | 0 | `<HII` 10B |
| FileList | 0x1215 | 0 | `<HH` 4B |
| FileDownload | 0x1216 | 0 | `<II300s4x` 312B |
| GoodsList | 0x2562 | 0 | `<HII` 12B |
| KlineOffset | 0x124A | 0 | `<II5x` 13B (total=BE) |
| SymbolInfo | 0x122A | 0 | `<H22sI12x` 40B |

#### 标准协议 (32个) — 7个核心已实盘验证
| 解析器 | msg_id | 序列化格式 | 备注 |
|---|---|---|---|
| Login | 0x0d | 1B | |
| HeartBeat | 0x04 | 0B | Python标准心跳 |
| StdInfo | 0x15 | 0B | 服务器详情 |
| StdKline | 0x523 | `<H6sHHHHH8x` | 变长价格 |
| StdKlineOffset | 0x52d | 同Kline | |
| StdTopBoard | 0x53f | 13B | |
| StdQuotes | 0x54c | H+6s+H+N×7B | |
| StdQuotesList | 0x54b | `<9H` | varint |
| StdCount | 0x44e | `<HI` 6B | 含today |
| StdList | 0x44d | `<H3I` 14B | |
| ListParser | 0x44d | 同上 | |
| List2Parser | 0x450 | `<HH` 4B | |
| StdTickChart | 0x537 | `<H6sHH` 12B | varint |
| StdTransaction | 0xfc5 | `<H6sHH` 12B | varint |
| StdAuction | 0x56a | `<H6sIIIHH` | |
| ChartSampling | 0xfd1 | 34B | |
| CompanyCategory | 0x2cf | `<H6sI` 12B | |
| CompanyContent | 0x2d0 | `<H6s80sII` | |
| StdFileDownload | 0x6b9 | `<II300s` | |
| StdFileMeta | 0x2c5 | `<40s` 40B | |
| HistoryOrders | 0xfb4 | `<IB6s` 12B varint | |
| HistoryTickChart | 0xfeb | `<iB6s` 12B varint | |
| HistoryTransaction | 0xfb5 | `<IH6sHH` varint | |
| HistTransWTrans | 0xfc6 | `<IH6sHH` varint | |
| IndexInfo | 0x51d | `<H6sI` 12B varint | |
| IndexMomentum | 0x51c | `<H6s` 8B varint | |
| QuotesDetail | 0x53e | H+6s+H+N×7B varint | |
| QuotesEncrypt | 0x547 | XOR 0x93 | |
| StockParser | 0x452 | `<IIIH` | f452 |
| StdUnusual | 0x563 | `<HII` 10B | |
| VolumeProfile | 0x51a | `<H6s` 8B | |

#### 扩展协议 (22个) — 服务器不可达未测
| 解析器 | msg_id | 序列化格式 |
|---|---|---|
| ExLogin | 0x2454 | 80B hex |
| ExKline | 0x23ff | `<B9sHHIh` |
| ExKline2 | 0x2489 | `<B23sHHII16x` |
| ExTickChart | 0x248b | `<B23s8x` |
| ExTransaction | 0x2412 | `<IB43sH` |
| ExQuotes | 0x248a | H+7x+H+N×24B |
| ExQuotes2 | 0x23fb | 5H+N×24B |
| ExQuotesSingle | 0x23fa | `<B9s` |
| ExQuotesList | 0x2484 | `<BHHHH` |
| ExTable | 0x2422 | 132B |
| ExTableDetail | 0x2423 | 同Table |
| ExChartSampling | 0x254d | 34B |
| ExFileMeta | 0x2458 | `<40s` |
| ExFileDownload | 0x2459 | `<II40s` |
| ExGoodsF23F6 | 0x23f6 | `<HHH` |
| ExGoodsF2487 | 0x2487 | `<B23s` |
| ExHistoryTickChart | 0x248c | `<IB23s6sH` |
| ExHistoryTransaction | 0x2412 | `<IB43sH` |
| ExCategoryList | 0x23f4 | 0B |
| ExCount | 0x23f0 | 0B |
| ExList | 0x23f5 | `<IH` 6B |

> **关键铁律**: 扩展协议(ex_quotation/)使用 0x23xx-0x25xx 区间 msg_id，不能复用标准协议的 0x5xx/0xfxx。login也不同：标准Login=0x0d(body=1B), 扩展Login=0x2454(body=80B hex)。

### MCP Server 工具列表
`dist/opentdx-mcp` 直接替换 `mcpServer.py`：
```
get_index_overview    stock_kline          stock_quotes
stock_quotes_details  board_members_quotes stock_tick_chart
stock_transaction     stock_auction        symbol_zjlx
stock_top_board       board_list           multi_tick_charts
```
配置到 Hermes `config.yaml` 即可使用。

## TS 重构 V2.4 — Parser 字段级对齐修复 (2026-05-17)

### ⚠️ 铁律3: 反序列化必须逐字段对齐 Python struct 格式
msg_id 正确只是第一步。反序列化中每个字段的**类型、偏移、字节数**必须与 Python `struct.unpack_from()` 完全一致。凭记忆编写必出错。本次发现并修复 5 个 parser 的字段级错误：

| Parser | 根因 | Python 对照 | 修复内容 |
|--------|------|------------|---------|
| UnusualParser | serialize 短12B, code gbk(8)→gbk(6) | `unusual.py:10` `<H H 2x H 2x H 5H` | 22B序列化 + 6B代码 + 字段顺序对齐 |
| SymbolTickChartParser | preClose硬编码0, tick 22B→18B | `symbol_tick_chart.py:18` | tail section读取preClose, `HffIf`(18B) |
| SymbolCapitalFlowParser | serialize 缺魔术字, deserialize binary→JSON | `symbol_capital_flow.py:12` | `<H8s16x21s`(47B) + JSON.parse tail |
| SymbolInfoParser | vol f32→u32, turnover偏移-4B | `symbol_info.py:20` `III5ffIfII` | vol=r.u32(), 增加 a(I)+b(f) 字段 |
| TickChartsParser | vol u16→u32, count u8→u16, preClose=0 | `symbol_tick_charts.py` | `<HffHH`(14B), `<HBHH`读取, 5I5f header |

### 对比方法（必须逐协议执行）
```bash
# 1. 打印 Python struct 格式
grep -n "struct.pack\|struct.unpack" opentdx/parser/mac_quotation/target.py

# 2. 对照 TS BinaryWriter/BinaryReader 逐字段验证
# 3. 用 Python 和 TS 分别请求同一接口，对比原始返回字节
```

### 铁律4: 测试失败先怀疑代码，不要归因于"服务器限制"
Python 能跑通的场景，TS 也必须能跑通。本次 goodsList/StandardClient/GoodsClient 的"服务器限流"假设全部错误 — 实际都是代码 bug。仅当 Python 也复现同样问题时才能归因于环境。

## TS 测试架构约束 (2026-05-17 实盘验证)

### 单连接限制
本机到通达信 7709 端口**仅维持一条稳定连接**。两个 TdxClient 或 StandardClient 实例同时存在会导致 ECONNREFUSED。Python 的 MacStandardClient 通过 MRO 共用单个 Transport 规避此问题。TS 中：
- **正确**: 单一 TdxClient describe block，所有 MAC 测试通过 `tdx.stock`
- **正确**: StandardClient 独立测试通过 `protocols.test.ts`（单独进程）
- **错误**: 同 describe 块中创建两个 TdxClient 或 mixed StockClient+StandardClient

### 测试速度
`console.log` 在 Bun test 中因 pipe 缓冲导致极慢（90s+ 仅完成 5 个测试）。**测试代码必须零日志**，仅用 `expect()` 断言。需要详细输出时用独立的 `bun -e` 脚本。

### 用户偏好：零跳过
用户多次要求不跳过任何测试。当测试因环境限制无法通过时，应拆分为独立测试文件（如 `protocols.test.ts`）而非 `describe.skip`。汇报时呈现两个文件的合计结果。

## 未完成（下一步）
- 扩展协议实盘测试（需扩展市场服务器可达）
- GoodsClient 完整解析器实现
- 断开重连时 pending 请求清理优化
- StandardClient 长连接稳定性（超10请求后服务器断开，需自动重连策略）

## TS 全接口实盘测试 (2026-05-17 最终)

`tests/api-surface.test.ts` — MAC 24 项全量实盘测试，单一 TdxClient:
- **24 pass / 0 fail** ✅ — 覆盖 MAC 协议全部 24 个接口
- `tests/protocols.test.ts` — 标准协议 7 项独立测试（单独进程）:
- **7 pass / 0 fail** ✅ — count/list/kline/tickChart/transactions/quotes/stockList
- 合计: **31 pass / 0 fail / 0 skip**

已验证的 MAC 接口: serverInfo, kline(日线+1分钟+复权), quotes(COMMON+ENHANCED+FULL+自定义), boardMembers(涨跌+成交额+主力), topBoard, boardList(行业+概念+地域+风格+全部), tickChart, multiTickCharts, transactions, auction, capitalFlow, symbolInfo, belongBoard, marketMonitor, goodsList
