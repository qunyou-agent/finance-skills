# tdx_mcp 工具诊断记录

## 5/13 全工具诊断结果

### ✅ 正常工作的工具 (12个)
`goods_server_info`, `stock_quotes`, `stock_quotes_details`, `stock_quotes_list`, `stock_top_board(category=6)`, `stock_kline`, `stock_tick_chart`, `symbol_info`, `symbol_belong_board`, `symbol_zjlx`, `stock_auction`, `stock_index_momentum`

### 🔴 已修复 (2个)
- **get_index_overview**: 始终空返回 → FastMCP无法序列化list[dict]中的MARKET枚举 → 修复为`json.dumps(data, default=str)`
- **board_members_quotes**: 返回错误数据(看起来像symbol_belong_board结果) → 修复为JSON序列化，返回类型改为str

### ⚠️ 间歇性
- **get_index_overview** 修复前始终空返回，即使底层库get_index_info正常

### 🔴 非Bug
- `stock_top_board(category=4)`: 4不在CATEGORY枚举中，有效值: 0,2,6,7,8,12,14
- `stock_kline(period=0)`: 返回5分钟线而非日线，日线要用period=4

## 通用修复模式

当MCP工具返回空字符串但底层库正常时:
```python
# Before (broken)
return hq().some_function(...)

# After (fixed)
data = hq().some_function(...)
return json.dumps(data, ensure_ascii=False, default=str)
```

这是FastMCP无法序列化某些enum类型的通用解决方案。
