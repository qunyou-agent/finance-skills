# QuotationClient K线数据结构速查

当 MCP opentdx 的 `stock_kline` 不可用时（参数bug/MCP宕机），用 tdx_mcp venv + QuotationClient 直连获取K线。

## 环境

```bash
/Users/lisonevf/Documents/tdx_mcp/venv/bin/python3
```

## 最小可用代码

```python
import sys
sys.path.insert(0, '/Users/lisonevf/Documents/tdx_mcp')
sys.path.insert(0, '/Users/lisonevf/Documents/tdx_mcp/opentdx')
from opentdx.client import QuotationClient
from opentdx.const import MARKET, PERIOD

client = QuotationClient(True, True)
client.connect().login()

# 日K线 60根
daily = client.get_kline(MARKET.SH, '603986', PERIOD.DAILY, 0, 60)

client.disconnect()
```

## 关键枚举

| PERIOD | 含义 |
|--------|------|
| PERIOD.DAILY | 日线 |
| PERIOD.WEEKLY | 周线（不是 WEEKS） |
| PERIOD.MONTHLY | 月线 |

## 返回数据结构

每条K线是 **dict**，不是具名元组：

```python
{
    'datetime': datetime.datetime(2026, 6, 9, 15, 0, 0),  # datetime对象
    'open': 4930.0,      # 开盘价，单位: 角 → 需 /10
    'close': 5005.0,     # 收盘价，单位: 角 → 需 /10
    'high': 5028.8,      # 最高价，单位: 角 → 需 /10
    'low': 4770.3,       # 最低价，单位: 角 → 需 /10
    'vol': 419683.0,     # 成交量(手)
    'amount': 20592668672.0,  # 成交额(元) → /1e8转亿
    'turnover': 628.41   # 换手率(%)
}
```

## 使用陷阱

1. **价格单位是角**：OHLC 需 `/10` 得到元
2. **datetime 是对象不是字符串**：用 `.strftime('%m/%d')`，不能用 `[:10]` 切片
3. **键名是 'datetime' 不是 'date'**：曾用 `row['date']` 触发 KeyError
4. **必须 disconnect()**：用完断开，否则下次连接失败
