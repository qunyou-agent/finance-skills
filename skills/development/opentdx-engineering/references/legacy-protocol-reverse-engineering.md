---
name: opentdx-protocol-reverse-engineering
description: Reverse engineer unknown binary protocol fields in opentdx (通达信 TCP protocol). Cross-market comparison method for identifying unknown bitmap bits in SymbolQuotes and other parsers.
version: 1.0
tags: [opentdx, protocol, reverse-engineering, tdx, binary, bitmap]
---

# opentdx Protocol Reverse Engineering

Reverse engineer unknown binary protocol fields in the opentdx library (通达信 TCP protocol). Use when analyzing unknown bitmap bits in SymbolQuotes or other parsers.

## Project Setup

```bash
cd ~/Documents/opentdx
source /tmp/opentdx_env/bin/activate  # Python 3.12 venv with opentdx editable
python3 /tmp/test_xxx.py 2>&1
```

## Architecture

- **3 protocol stacks**: quotation (7709), ex_quotation (7727), mac_quotation (7709)
- **Parser pattern**: `@register_parser(msg_id)` + `BaseParser.serialize/deserialize`
- **Bitmap system**: `FieldBit(IntEnum)` → `FIELD_BITMAP_MAP{name, format, desc}` → `Fields` combinator → `build_bitmap()`
- **Client hierarchy**: `macQuotationClient` (A股) / `macExQuotationClient` (港股/美股)

## Cross-Market Field Discovery Method

When unknown bitmap bits return zero for A-shares, **query HK and US stocks** to reveal market-specific fields:

```python
from opentdx.client.macQuotationClient import macQuotationClient, macExQuotationClient
from opentdx.parser.mac_quotation.symbol_quotes import SymbolQuotes
from opentdx.utils.bitmap import FieldBit, Fields, FIELD_BITMAP_MAP
from opentdx.const import MARKET, EX_MARKET

# A-shares
a_client = macQuotationClient(True, True)
a_client.connect(); a_client.sp()

# HK/US
ex_client = macExQuotationClient(True, True)
ex_client.connect(); ex_client.sp()

# Build bitmap with unknown bits
bits = [FieldBit.CLOSE, FieldBit.UNK_35, FieldBit.UNK_36, ...]
bm = Fields(*bits)

# Query multiple markets
result = client.call(SymbolQuotes([(EX_MARKET.US_STOCK, 'TSLA')], fields=bm))
```

### Discovery Patterns

| Pattern | What It Reveals |
|---------|----------------|
| A=0, HK=0, US≠0 | US-exclusive field (e.g., `prev_settle_price`) |
| A=0, HK≠0, US=0 | HK-exclusive field |
| A=const, HK=const, US=const | Market type flag (e.g., `market_type`: A=5, HK=2, US=0) |
| All markets same const | Protocol constant (e.g., `decimal_places` = 15) |
| All markets non-zero | Universal field — compare with known fields |

## Format String Debugging & uint32→float Reinterpretation

### Core technique: IEEE754 reinterpretation

TDX protocol frequently stores float values in uint32 fields (same 4 bytes, different type tag).
When a uint32 field has large values (>1e8) that don't make sense as integers, **reinterpret as float**:

```python
import struct

def u32_to_f(u): return struct.unpack('<f', struct.pack('<I', u))[0]

# Example: add_position=1123811329 → float=126.0 = close price!
u32_to_f(1123811329)  # 126.0
u32_to_f(1140419133)  # 498.83 = TSLA 52-week high!
```

**Key discovery**: `unpack_futures` has 3 such fields:
- `close_int_copy` (原add_position) — 股票=close的uint32副本, 期货=0
- `high_52w_int` (原u3[2]) — 52周最高价存为uint32
- `low_52w_int` (原u3[3]) — 52周最低价存为uint32

### When `<f>` reads garbage

When `<f>` reads garbage values (|val| > 1e8), the field format may be wrong:

```python
# Test both interpretations
val_u32 = 3440824908
val_f = struct.unpack('<f', struct.pack('<I', val_u32))[0]
```

## Known Confirmed Fields (2026-05-02)

### bitmap.py 字段 (0x0-0x8e)

- **0x35** = `high_52w` (52-week high) `<f>` — ✅ HK/US verified
- **0x36** = `low_52w` (52-week low) `<f>` — ✅ HK/US verified
- **0x3a** = `market_type` `<I>` — A=5, HK=2, US=0
- **0x2e** = `prev_settle_price` `<f>` — US ≈ pre_close/open
- **0x2f** = `ex_security_id` `<I>` — US internal ID
- **0x37** = `prev_ref_price` `<f>` — US previous reference price
- **0x38** = `last_close` `<f>` — US = close price
- Still unknown: 0x28, 0x29, 0x2a (garbage as `<f>`), 0x39 (non-standard %)

### unpack_futures 字段 (help.py, ex_quotation 解析器共用)

**第1段 `<I5f4If4I` (60B):**
| 字节位 | 格式 | 名称 | 说明 |
|--------|------|------|------|
| +0 | I | active | 活跃度 |
| +4 | f | pre_close | 昨收(港股=0) |
| +8-20 | 5f | open/high/low/close | OHLC |
| +24 | f | open_position | 今开仓量(期货>0, 股票=0) |
| +28 | I | **close_int_copy** | ⭐ close的IEEE754 uint32副本(股票), 期货=0 |
| +32 | I | vol | 成交量 |
| +36 | I | curr_vol | 现量 |
| +40 | f | amount | 成交额 |
| +44-52 | 3I | in_vol/out_vol/contract_flag | 内外盘 + 合约标志(期货) |
| +56 | I | **position** | 持仓量(期货>0) |

**第3段 `<HfIffIIIIf` (38B):**
| 字节位 | 格式 | 名称 | 说明 |
|--------|------|------|------|
| +0 | H | **security_type** | ⭐ 证券类型(期货0/1, 股票=2) |
| +2 | f | settlement | 结算价 |
| +6 | I | **valid** | ⭐ 数据有效标志(恒=1) |
| +10 | f | avg | 均价 |
| +14 | f | pre_settlement | 昨结算价 |
| +18 | I | reserved | 保留(全=0) |
| +22 | I | unknown_u3_1 | 未确定(美股有值) |
| +26 | I | **high_52w_int** | ⭐ 52周最高价(uint32存的float) |
| +30 | I | **low_52w_int** | ⭐ 52周最低价(uint32存的float) |
| +34 | f | pre_close2 | 昨收(覆盖第1段) |

## Pitfalls

### 二进制帧格式 (MAC protocol)

**请求帧 `<BIBHH` (8字节头 + body):**
```
[u8:head][u32:customize][u8:1][u16:zipSize][u16:unzipSize][u16:msgId][payload...]
```
- head: 0x0c(标准) 或 0x01(MAC)
- body = msgId(2字节) + payload
- zipSize == unzipSize 表示未压缩

**响应帧 `<IBIBHHH` (16字节头):**
```
[u32:prefix][u8:zipped][u32:customize][u8:unknown][u16:msgId][u16:zipSize][u16:unzipSize]
```
- prefix 是 u32 (不是 u8) — 容易解析错
- zipped != 0 或 zipSize != unzipSize 时才 zlib 解压
- zlib 格式 (不是 raw deflate)

### 常见 parser 字段大小错误 (Python struct → TS 对照)

| Python format | 含义 | TS 对应 | 常见错误 |
|---|---|---|---|
| `B` | u8 | `r.u8()` | 写成 u16 |
| `H` | u16 | `r.u16()` | 写成 u32 或 u8 |
| `I` | u32 | `r.u32()` | 写成 u16 |
| `f` | f32 | `r.f32()` | 写成 u32 |
| `10x` | skip 10 | `r.skip(10)` | 忘记 padding |
| `5H` | 5×u16=10B | `for i<5: r.u16()` | 写成 `u32+u16+...` |

**已确认的陷阱 (2026-05-16 完整列表，来自 TS 重构实盘调试):**
- `SymbolBar.serialize()`: count=`H`(u16), fq=`H`(u16) **不是** u32+u8 — 2字节偏移
- `SymbolBar.deserialize()`: categoryFlag=`H`(u16) **不是** `B`(u8) — 1字节偏移致全错
- `BoardMembers.serialize()`: pageSize=`B`(u8) **不是** `H`(u16) — 多1字节致服务器返回0条
- `SymbolTickChart.serialize()`: 缺少 `5H`(10字节) padding
- `SymbolTickChart.deserialize()`: 每tick=`<HffIf`(18B) **不是** `<HfH`(8B) — 缺avg/vol/momentum
- `SymbolTransaction.serialize()`: 缺少 `10x`(10字节) padding
- `SymbolTransaction.deserialize()`: 每笔=`<IfIIH`(18B) **不是** `<IfI`(12B) — 缺trade_count+bs_flag
- `Auction` msg_id=`0x123D`(MAC) **不是** 0x1231 — 旧版格式完全不匹配
- `Auction.serialize()`: 缺少 `10x`(10字节) padding
- `Auction.deserialize()`: 每笔=`<IfIi`(16B) —完全重写
- `TickCharts.deserialize()`: preCloseDates=`5×I + 5×f`(40B) **不是** 简单的日期数组
- `ServerInit.deserialize()`: date1+ts1(8B) 在 sessions 之前 — 漏掉致全局解析偏移
- `SymbolBelongBoard` vs `SymbolCapitalFlow`: 同msg_id=0x1218，head不同(1 vs 2)，query_string区分

### 板块代码转换规则

String board symbols 必须通过 `exchange_board_code()` 转换:
```
"881001" → 881001 - 880000 + 20000 = 21001
"HK0283" → 20000 + 283 = 20283
"US0401" → 30000 + 401 = 30401
"000686" → 31000 + 686 = 31686
"399372" → 399372 - 399000 + 30000 = 30372
"899050" → 899050 - 899000 + 32000 = 32050
```
直接 `parseInt("881001")` 返回 881001 会导致服务器返回0条记录。

### MAC协议登录

- msg_id=0x120F, head=1 (ServerInit)
- 请求 body: `0x04002d31 + 8 zeros + 0x0027060e + 52 zeros`
- 必须先调用此初始化消息，后续数据请求才会响应
- 响应包含交易时段、日期、服务器状态

### 2026-05-17 新增：TS vs Python 协议对齐新发现 (实盘测试修复)

以下为本次 TS 重构 `api-surface.test.ts` 全接口测试中发现的解析器差异（通过逐字段对比 Python 源码+实盘返回修复）:

| 解析器 | 问题 | Python 格式 | TS 旧格式 | 修复 |
|--------|------|------------|----------|------|
| **UnusualParser** | serialize 短12字节 | `<H H 2x H 2x H 5H`(22B) | `<HII`(10B) | 补充 padding+5个参数H |
| **UnusualParser** | deserialize code 长2字节 | `H6sBBBHH`(15B) | `u16+gbk(8)+skip(3)`(13B) | gbk(8)→gbk(6), skip(3)→skip(1)+u8 |
| **SymbolTickChart** | preClose 硬编码0 | tail section 读取 | `{preClose:0}` | 从 tailOffset 读 preClose |
| **SymbolTickChart** | tick 多4字节 | `<HffIf`=18B | 22B(误读) | 修正为 skip(2)+price+avg+vol+skip(4) |
| **SymbolCapitalFlow** | serialize 错 | `<H8s16x21s`(47B) | `<H22sHH`(30B) | 修正 code=8s,pad=16B,魔术字="Stock_ZJLX" |
| **SymbolCapitalFlow** | deserialize 全错 | JSON parse | 逐 f32 读 | 改为 `JSON.parse(iconv.decode(...))` |
| **SymbolInfo** | vol 异常(1.36e-39) | `III5ffIfII` → vol=I(u32) | vol=r.f32() | f32→u32 |
| **SymbolInfo** | turnover 异常(1e-40) | `HIf20xI3f` → offset 182 | skip(4)漏掉b(f) | skip(4)→a(u32)+b(f32), 修正4B偏移 |
| **TickCharts** | vol 多2字节 | `<HffHH`=14B → vol=H(u16) | vol=r.u32() | u32→u16 |
| **TickCharts** | count 少1字节 | `<HBHH` → count=H(u16) | count=r.u8() | u8→u16 |
| **TickCharts** | preClose 硬编码0 | header 5I5f 读取 | `{date:0,preClose:0}` | 从5dates+5preCloses读取 |

### ⚠️ 铁律：失败优先怀疑代码，不是环境

**用户明确纠正**：测试失败时应先逐字段对比 Python 源码，不要归因于"服务器限流""环境限制"等未经验证的假设。Python 能跑通的接口，TS 也应该能跑通——差异一定是代码 bug。

**错误案例**: marketMonitor 返回 `ERR_BUFFER_OUT_OF_BOUNDS` → 被误判为"服务器限流", 实际是 serialize 格式短 12 字节。
**错误案例**: StandardClient ECONNREFUSED → 被误判为"同 IP 限流", 实际 Python 同进程多连接正常。
**错误案例**: turnover=1.03e-40 → 被列为"已知局限", 实际是 offset 偏差 4 字节。

**正确流程**: 
1. Python 跑通→抓返回数据作为 ground truth
2. TS 跑→对比差异→定位 Python struct 格式
3. 逐字节修正 TS serialize/deserialize
4. 重新跑 TS 直到输出与 Python 一致

### TS vs Python 协议对齐标准流程 (扩展)

当 TS 解析器返回异常数据时，按以下步骤修复:

1. **定位 Python 对应文件**: `~/Documents/opentdx/opentdx/parser/<protocol>/<name>.py`
2. **3 个必查点**: ① `struct.pack` 序列化格式 (字段类型/padding) ② `struct.unpack` 反序列化格式 ③ 返回 dict 字段名
3. **逐字段对照**: 每个 `H/I/f/B/x` 与 TS `u16/u32/f32/u8/skip` 一一比对
4. **优先查 serialize**: serialize 格式错误会导致服务器返回空/乱码数据
5. **float vs int**: TDX 协议中 vol 常为 u32(int)，不是 f32(float) — `int 974741` 误读为 f32 得 `1.36e-39`
6. **代码 8s vs 22s**: MAC 协议中 code 字段长度因 msg_id 不同而变 (symbol_capital_flow=8s, symbol_tick_chart=22s)
7. **实盘验证**: 每个修复后跑 `bun test tests/api-surface.test.ts` 确认数据正常

### 其他
- **macQuotationClient** can return some HK stocks (00700) but most HK/US return empty — use `macExQuotationClient`
- **macExQuotationClient** for HK/US stocks uses port 7727 (ex_hosts)
- **Rate limiting**: ~1s per request; batch unknown fields into single bitmap queries
- **0x28/0x29/0x2a** garbage floats may not be type errors — could be composite/encoded fields
- **0x39** u32 as float gives plausible numbers (-34 to +80) but matches no standard metric
- **iCloud ~/Documents** is slow — use `/tmp/` for test scripts
- **Requires Python 3.12+** — uses `X | None` syntax incompatible with 3.9
- **System Python is 3.9** — cannot `import opentdx` directly; use importlib trick below
- **Bun TCP**: `open(sock)` 回调参数才是可写socket — `sockRef` 保存; `Bun.connect()` 返回值无 `.end()` 方法
- **Bun inflate vs zlib**: `Bun.inflateSync` 处理 raw deflate, 通达信使用 zlib 格式 → 必须 `import { inflateSync } from 'node:zlib'`
- **TS 重构务必逐文件审计 Python 源码** — 61个Python解析器, 凭记忆会遗漏大量文件
- **head 值含义**: 0x0c=标准协议, 0x01=MAC协议, 0x02=扩展/特殊协议(如CapitalFlow)
- **ServerInit (0x120F)**: MAC协议必须先调用此初始化消息，否则数据请求返回空响应

## Reference Files
- `references/msg-id-registry.md` — Complete MAC protocol parser registry (all 14 msg_ids, head values, frame layout, compression rules)
- `references/ts-project-structure.md` — opentdx-ts project architecture, test patterns, and connection management lessons

### Shared Transport vs Separate Connections

**关键发现 (2026-05-17)**: MAC 和 STD 协议共用同一 TCP 连接时，标准协议请求在 ~10 次后 timeout。Python MacStandardClient 通过 MRO 共用单一 Transport 可工作，但 TS 实现中 `shareTransport()` 后 STD 请求不稳定。

**实测结论**: 使用两个独立的 TdxClient 实例（各自创建连接），而不是共用 transport。Python 的 MacStandardClient 实际也只创建一个 BaseClient（MRO 链中 BaseClient.__init__ 只调用一次），MAC 和 STD 都通过同一 Transport — 但这在 Bun 环境下不可靠。

**正确的测试架构**:
```typescript
// 一个 describe block, 两个 TdxClient
let mac: TdxClient, std: TdxClient;
beforeAll(async () => {
  mac = new TdxClient({ requestTimeout: 10000 }); await mac.init();
  std = new TdxClient({ requestTimeout: 10000 }); await std.init();
});
// mac.stock.xxx()  // MAC 协议
// std.standard.xxx() // 标准协议
```

### Bun 测试架构模式

- **最小化 console.log**: 大量日志输出会严重拖慢 `bun test`（每行通过 pipe 传输极慢）。用 `expect()` 断言替代人工日志。
- **Promise.race 处理超时**: goodsList 等非交易日超时接口用 `Promise.race([request, timeout(5000)])` 避免阻塞整个测试套件。
- **单一 describe block**: Bun 的多个 describe block 可能并行连接导致端口冲突，将全部测试放入一个 describe。
- **TdxClient.init 连接顺序**: 先 stock.connect/stock.login，再 standard.shareTransport/standard.login，最后 goods.connect 用 catch 忽略。

## Cross-Market Field Discovery Method

System Python 3.9 lacks `typing.override` (3.12+), so `import opentdx` fails. For testing bitmap.py alone:

```python
import importlib.util, sys
from pathlib import Path

# Load opentdx.utils.log dependency first
_log_spec = importlib.util.spec_from_file_location("opentdx.utils.log", Path("opentdx/utils/log.py"))
_log_mod = importlib.util.module_from_spec(_log_spec)
sys.modules["opentdx.utils.log"] = _log_mod
sys.modules["opentdx"] = type(sys)("opentdx")
sys.modules["opentdx.utils"] = type(sys)("opentdx.utils")
sys.modules["opentdx.utils"].log = _log_mod
_log_spec.loader.exec_module(_log_mod)

# Load bitmap.py
_spec = importlib.util.spec_from_file_location("bitmap", Path("opentdx/utils/bitmap.py"))
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

FIELD_BITMAP_MAP = _mod.FIELD_BITMAP_MAP
FieldBit = _mod.FieldBit
Fields = _mod.Fields
build_bitmap = _mod.build_bitmap
```

## Bitmap Refactoring Cross-Validation Pattern

After refactoring Fields/PresetField/build_bitmap, validate against known hex constants:

1. **Hex round-trip**: `build_bitmap(Fields.X)` must produce the same hex as the old hardcoded constant
2. **Filter int equivalence**: old `convert_fields_to_filter()` int == `int.from_bytes(build_bitmap())`
3. **FieldBit ↔ FIELD_BITMAP_MAP parity**: every enum value must have a map entry (and vice versa)
4. **Struct format validity**: all formats must be 4 bytes (TDX protocol fixed-width fields)
5. **Composition dedup**: `Fields.BASIC + Fields.BASIC` must equal `Fields.BASIC`

### Known Hex Constants (for regression)

```
SYMBOL_QUOTES_DEFAULT = ffbc81cc3f080300000000000000000000000000  → Fields.DEFAULT
BOARD_MEMBERS_QUOTES  = fffce1cc3f080301000000000000000000000000  → Fields.COMMON (⚠️ 新版有意修改)
```

### Resolved Inconsistencies (2026-05-02)

- **FieldBit.UNK_16 (0x16)** — 已恢复 FIELD_BITMAP_MAP 映射
- **Fields.COMMON/DEFAULT/OVERVIEW** — 已修正严格匹配注释 hex
- **OVERVIEW 注释 hex** — 修正 11f→10f 笔误（20字节=40字符）
- **bitmap_crosscheck 测试 25/25 全绿**

## Parser TODO 清理方法

### 扫描未完成解析器

```python
# 用 delegate_task 批量扫描所有 parser 文件的 unk/todo 标记
# 输出优先级排序表:
#   P1: 1-2个unknown字段, 有已知参照 (quotes_detail, tick_chart)
#   P2: bitmap框架已完整, 仅需补充映射
#   P3: 10+个unknown, 需系统性对比
#   P4: 多协议交织, 需联动修改
#   P5: 加密/登录协议, 非关键路径
```

### P1 解析器逆向验证流程

**quotes_detail (0x53e) — unknown 2字节 → flags:**
1. MCP 调 `stock_quotes_detail` 多只不同股票(涨/跌/涨停)
2. 收集 unknown 二进制串，逐位对比
3. 固定位 = 协议标志，变化位 = 数据相关
4. 重命名为语义化名称，保留原始输出供后续拆解

**tick_chart/history_tick_chart (0x248b/0x248c) — 丢弃的第5字段 → trade_count:**
1. 对比 A股主站(0x537) 只有 price/avg/vol 3字段
2. 扩展市场协议多1个 I(4字节) = TDX标准分时第5字段
3. 重命名 `_`/`u` → `trade_count`，输出到结果

### 修改模式

```python
# 1. 清除 TODO 注释
@register_parser(0x53e)  # 删除 "# TODO: xxx"

# 2. 重命名变量 + 输出字段
# unknown → flags (保留 format(x, '016b'))
# u / _ → trade_count (添加到 dict 输出)
```

### 未完成解析器优先级 (2026-05-02)

| 优先级 | 文件 | 协议号 | 状态 |
|:---:|---|---|---|
| ✅ | quotes_detail.py | 0x53e | flags 已命名 |
| ✅ | history_tick_chart.py | 0x248c | trade_count 已输出 |
| ✅ | tick_chart.py | 0x248b | trade_count 已输出 |
| ✅ | symbol_quotes.py | 0x122B | bitmap框架完整 |
| ✅ | quotes.py + help.py | 0x248a | unpack_futures 字段已命名 |
| P3 | list.py | 0x23f5 | 12个未命名(无MCP接口) |
| P4 | chart_sampling.py | 0x254d | 9个header字段 |
| P4 | goods.py | 0x23f6/0x2488 | 多协议交织 |
| P5 | server.py | 0xb/0xd/0x15/0xfde | 加密/登录 |

## Cross-Market Test Script Pattern

After reverse-engineering fields, create a test with hardcoded MCP sample data:

```python
# tests/test_futures_fields_crosscheck.py
import struct, unittest

def u32_to_f(u):
    return struct.unpack('<f', struct.pack('<I', u))[0]

class TestUnpackFuturesCrossCheck(unittest.TestCase):
    # 硬编码 MCP 返回数据 (抓取时刻的快照)
    STOCKS = {
        "HK_09988": {"close": 126.0, "add_position": 1123811329, ...},
        ...
    }
    
    def test_stock_add_position_is_close_float(self):
        """核心验证: add_position(uint32) → float = close"""
        for name, s in self.STOCKS.items():
            fv = u32_to_f(s["add_position"])
            self.assertAlmostEqual(fv, s["close"], places=1)
```

验证流程:
1. MCP抓取3+市场(港股/美股/期货)样本
2. `execute_code` 分析每个unknown字段的 uint32→float 重解释
3. 与已知字段(open/close/high_52w等)交叉对比
4. 写测试锁定发现 (38/38 全绿 = bitmap 25 + futures 13)
5. `patch` 改源码, 更新文档注释
