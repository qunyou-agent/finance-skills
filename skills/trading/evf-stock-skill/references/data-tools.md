# Data Tools and Failure Discipline

## Market and Code Mapping

For tdx_mcp integer market parameters:
- SZ = 0
- SH = 1
- BJ = 2

Common code inference:
- `6xxxxx`, `688xxx`: SH.
- `000xxx`, `001xxx`, `002xxx`, `003xxx`, `300xxx`, `301xxx`: SZ.
- `8xxxxx`, `4xxxxx`: BJ.
- Main indexes: 上证 `SH:999999`, 深成指 `SZ:399001`, 创业板 `SZ:399006`, 科创50 `SH:000688`, 北证50 `BJ:899050`.

K-line period values commonly seen in tdx_mcp:
- 0 = 5-minute
- 1 = 15-minute
- 4 = daily
- 5 = weekly
- 6 = monthly

Some direct TdxClient paths return prices in jiao. Confirm whether prices need `/10` before output.

## Core Tool Map

OpenTDX:
- `mcp_opentdx_get_index_overview`: index breadth and overview.
- `mcp_opentdx_stock_quotes`: single or small-batch quote.
- `mcp_opentdx_stock_quotes_detail`: five-level quote and detail.
- `mcp_opentdx_stock_kline`: K-line.
- `mcp_opentdx_stock_tick_chart`: intraday tick chart.
- `mcp_opentdx_stock_transaction`: transaction detail.
- `mcp_opentdx_symbol_zjlx`: capital flow.
- `mcp_opentdx_symbol_belong_board`: sector membership.
- `mcp_opentdx_stock_top_board`: increase, decrease, turnover, turnover rate, volume ratio, commission ratio lists.
- `mcp_opentdx_board_members_quotes`: sector member quotes when stable.

OpenKPH:
- `mcp_openkph_get_zd_stat`: rise/down and emotion distribution.
- `mcp_openkph_get_market_energy`: market energy.
- `mcp_openkph_get_plate_ranking`: sector/theme ranking.
- `mcp_openkph_get_zt_reason_list`: limit-up reason and sector source.
- `mcp_openkph_get_stock_dadan_trend`: big-order net trend.
- `mcp_openkph_get_stock_bsvolume`: buy/sell volume by minute.
- `mcp_openkph_get_stock_trade_distribution`: transaction distribution.
- `mcp_openkph_get_stock_weituo_detail`: large entrusted order detail.

THS account:
- `mcp_ths_read_zichan`: cash and asset snapshot.
- `mcp_ths_read_chicang`: per-position holdings.

## Known Failure Patterns

Do not repeatedly retry unstable batch calls. Repeated retries can push MCP into cooldown or unreachable state.

Observed fragile calls:
- `stock_quotes_details` batch mode can return null, validation errors, or list schema failures.
- `stock_quotes` batch mode can fail even for a few codes.
- `stock_tick_chart` can return null for some symbols.
- `symbol_belong_board` can intermittently return None.
- `stock_auction` often times out around 9:15-9:25.
- `stock_top_board` turnover can be polluted by BJ dummy values such as market=2 and value near `7654321.0`.
- `get_index_overview` can return `{}` or pre-open close artifacts.

Fallback sequence:
1. Retry once only if the failure is transient and the tool has not gone unreachable.
2. Split batch into single-symbol calls.
3. Replace missing tick chart with quote OHLC plus transaction/capital flow.
4. Replace missing index overview with recent index K-lines and rise/down counts.
5. Use openkph as a cross-check for market breadth or sector heat.
6. Use direct TdxClient/pytdx2 or Eastmoney only after primary tools are clearly unusable.

## Direct Client Notes

When using opentdx direct Python APIs:
- Connect before login when using lower-level clients.
- Use enum markets and periods where the API expects enums.
- Use the tdx_mcp Python environment when TdxClient requires Python 3.12 features.
- TdxClient return rows are dicts. Use `row.get("close")`, not `row.close`.
- TdxClient method names can differ from MCP names, for example `stock_capital_flow` vs `symbol_zjlx`.

## Data Reliability Rules

For order-flow conclusions, a single source is not enough when the signal is contradictory. Cross-check:
- price path;
- big-order net trend;
- transaction direction and key price levels;
- bsvolume;
- sector breadth.

When data conflicts, price path and executed transactions outrank displayed depth and entrust ratio.

