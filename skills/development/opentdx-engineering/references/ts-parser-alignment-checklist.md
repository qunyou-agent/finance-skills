# TS Parser 对齐检查清单

## 为什么需要这份清单
初次 TS 重构的 **9/17 msg_id 错误** + **6/17 serialize 字节数错误** 都源于：凭记忆编写，未逐行对照 Python 源码。
本清单提供可重复的验证流程，每次新增/修改 Parser 时走一遍。

## 快速审计命令

### 1. 提取 Python msg_id + customize
```bash
for f in opentdx/parser/mac_quotation/*.py opentdx/parser/quotation/*.py opentdx/parser/ex_quotation/*.py; do
  [ "$(basename $f)" = "__init__.py" ] && continue
  mid=$(grep -oP 'register_parser\(\K[^)]+' "$f" 2>/dev/null | head -1)
  [ -n "$mid" ] && echo "$(basename $f .py): $mid"
done
```

### 2. 提取 TS msg_id
```bash
grep -n "MSG_ID = 0x" src/parser/stock.ts src/parser/standard.ts src/parser/extended.ts
```

### 3. 对比差异
将两者列在相邻列，逐行标注 `✅`/`❌`。

## 序列化字节数验证

Python 的 `struct.pack(format, ...)` 直接决定字节数。用 `struct.calcsize()` 验证：
```python
import struct
fmt = "<H22sI5H"  # 例如 TickChart
print(struct.calcsize(fmt))  # → 38
```

TS BinaryWriter 必须写入完全相同的字节数。额外字节会导致服务器返回1字节错误响应。

## 已验证的正确格式 (MAC协议)

| Parser | Python format | 字节 | 备注 |
|--------|--------------|------|------|
| ServerInit | `bytes.fromhex('04002d31')+0*8+bytes.fromhex('0027060e')+0*52` | 68 | 固定hex |
| SymbolBar | `<H22sHHIHHbbbBH4s` | 48 | K线请求 |
| SymbolQuotes | 20B bitmap + H + N×24B | 变长 | 位图报价 |
| BoardMembers | `<I9xHIBBB20s` | 52 | 板块成分 |
| SymbolTickChart | `<H22sI5H` | 38 | 分时图 |
| SymbolTransaction | `<H22sIIH10x` | 40 | 逐笔 |
| Auction | `<H22sII10x` | 40 | 竞价 |
| BoardList | `<HHBBHH8x` | 18 | 板块目录 |
| TickCharts | `<H22sIHH6x` | 38 | 多日分时 |
| CapitalFlow | `<H22sH4x` | 30 | 资金流向(BelongBoard同msgId) |
| BelongBoard | `<H8s16x21s` | 47 | 板块归属(CapitalFlow同msgId) |
| Unusual | `<HII` | 10 | 异动监控 |
| FileList | `<HH` | 4 | 文件列表 |
| FileDownload | `<II300s4x` | 312 | 文件下载 |
| GoodsList | `<HII` | 12 | 商品列表 |
| KlineOffset | `<II5x` | 13 | K线偏移 |
| SymbolInfo | `<H22sI12x` | 40 | 个股信息 |

## 反序列化偏移验证

Python 的 `struct.unpack_from(fmt, data, offset)` 精确指定偏移。
TS 必须匹配完全相同的偏移和顺序。

**验证方法**: 在 TS deserialize 中临时 `console.log(offset, value)`，与 Python 打印对比。

## CUSTOMIZE 字段特殊处理

当两个 Parser 共用同一个 msg_id 时，通过 `customize` 区分：
1. 在 `BaseParser` 中声明 `static readonly CUSTOMIZE = N`
2. `buildFrame()` 写入 customize 到帧头 offset 1
3. `transport.request()` 中：若 customize≠0，保留原值并用它作为响应匹配 key
