# opentdx-ts Parser 全量审计 (2026-05-17)

## MAC协议 (17个) — 全部对齐
| TS Parser | msg_id | Python来源 | 状态 |
|---|---|---|---|
| ServerInitParser | 0x120F | server_info.py | ✅ 实盘通过 |
| SymbolBarParser | 0x122E | symbol_bar.py | ✅ 实盘通过 |
| SymbolQuotesParser | 0x122B | symbol_quotes.py | ✅ 实盘通过 |
| BoardMembersParser | 0x122C | board_members_quotes.py | ✅ 实盘通过 |
| SymbolTickChartParser | 0x122D | symbol_tick_chart.py | ✅ 实盘通过 |
| SymbolTransactionParser | 0x122F | symbol_transaction.py | ✅ 实盘通过 |
| AuctionParser | 0x123D | symbol_auction.py | ✅ 实盘通过 |
| BoardListParser | 0x1231 | board_list.py | ✅ 实盘通过 |
| TickChartsParser | 0x123E | symbol_tick_charts.py | ✅ 实盘通过 |
| SymbolCapitalFlowParser | 0x1218(cust=2) | symbol_capital_flow.py | ✅ 实盘通过 |
| SymbolBelongBoardParser | 0x1218(cust=0) | symbol_belong_board.py | ✅ 实盘通过 |
| UnusualParser | 0x1237 | unusual.py | ✅ 实盘通过 |
| FileListParser | 0x1215 | file_query.py | ✅ |
| FileDownloadParser | 0x1216 | file_query.py | ✅ |
| GoodsListParser | 0x2562 | goods_list.py | ❌ 超时(7727不通) |
| KlineOffsetParser | 0x124A | kline_offset.py | ✅ |
| SymbolInfoParser | 0x122A | symbol_info.py | ✅ 实盘通过 |

## 标准协议 (32个) — 全部对齐，7个已实盘
| TS Parser | msg_id | Python来源 | 状态 |
|---|---|---|---|
| LoginParser | 0x0d | server.py | ✅ |
| HeartBeatParser | 0x04 | server.py(HeartBeat) | ✅ |
| StdInfoParser | 0x15 | server.py(Info) | ✅ |
| StdKlineParser | 0x523 | kline.py | ✅ 实盘通过 |
| StdKlineOffsetParser | 0x52d | kline_offset.py | ✅ |
| StdTopBoardParser | 0x53f | top_board.py | ⚠️ 未测 |
| StdQuotesParser | 0x54c | quotes.py | ✅ 实盘通过 |
| StdQuotesListParser | 0x54b | quotes_list.py | ⚠️ 未测 |
| StdCountParser | 0x44e | count.py | ✅ 实盘通过 |
| StdListParser | 0x44d | list.py | ✅ 实盘通过 |
| ListParser | 0x44d | list.py | ✅ |
| List2Parser | 0x450 | list2.py | ⚠️ 未测 |
| StdTickChartParser | 0x537 | tick_chart.py | ✅ 实盘通过 |
| StdTransactionParser | 0xfc5 | transaction.py | ✅ 实盘通过 |
| StdAuctionParser | 0x56a | auction.py | ⚠️ 未测 |
| StdChartSamplingParser | 0xfd1 | chart_sampling.py | ⚠️ 未测 |
| CompanyCategoryParser | 0x2cf | company_info.py | ⚠️ 未测 |
| CompanyContentParser | 0x2d0 | company_info.py | ⚠️ 未测 |
| StdFileDownloadParser | 0x6b9 | file.py | ⚠️ 未测 |
| StdFileMetaParser | 0x2c5 | file.py | ⚠️ 未测 |
| HistoryOrdersParser | 0xfb4 | history_orders.py | ⚠️ 未测 |
| HistoryTickChartParser | 0xfeb | history_tick_chart.py | ⚠️ 未测 |
| HistoryTransactionParser | 0xfb5 | history_transaction.py | ⚠️ 未测 |
| HistoryTransactionWithTransParser | 0xfc6 | history_transaction_with_trans.py | ⚠️ 未测 |
| IndexInfoParser | 0x51d | index_info.py | ⚠️ 未测 |
| IndexMomentumParser | 0x51c | index_momentum.py | ⚠️ 未测 |
| QuotesDetailParser | 0x53e | quotes_detail.py | ⚠️ 未测 |
| QuotesEncryptParser | 0x547 | quotes_encrypt.py | ⚠️ 未测 |
| StockParser | 0x452 | stock.py | ✅ 实盘通过 |
| StdUnusualParser | 0x563 | unusual.py | ⚠️ 未测 |
| VolumeProfileParser | 0x51a | volume_profile.py | ⚠️ 未测 |

## 扩展协议 (22个) — 全部对齐，未实盘
| TS Parser | msg_id | Python来源 |
|---|---|---|
| ExLoginParser | 0x2454 | server.py(Login) |
| ExKlineParser | 0x23ff | kline.py |
| ExKline2Parser | 0x2489 | kline2.py |
| ExTickChartParser | 0x248b | tick_chart.py |
| ExTransactionParser | 0x2412 | history_transaction.py |
| ExQuotesParser | 0x248a | quotes.py |
| ExQuotes2Parser | 0x23fb | quotes2.py |
| ExQuotesSingleParser | 0x23fa | quotes_single.py |
| ExQuotesListParser | 0x2484 | quotes_list.py |
| ExTableParser | 0x2422 | table.py |
| ExTableDetailParser | 0x2423 | table_detail.py |
| ExChartSamplingParser | 0x254d | chart_sampling.py |
| ExFileMetaParser | 0x2458 | file.py(Meta) |
| ExFileDownloadParser | 0x2459 | file.py(Download) |
| ExGoodsF23F6Parser | 0x23f6 | goods.py(F23F6) |
| ExGoodsF2487Parser | 0x2487 | goods.py(F2487) |
| ExHistoryTickChartParser | 0x248c | history_tick_chart.py |
| ExHistoryTransactionParser | 0x2412 | history_transaction.py |
| ExCategoryListParser | 0x23f4 | category_list.py |
| ExCountParser | 0x23f0 | count.py |
| ExListParser | 0x23f5 | list.py |

## CUSTOMIZE 同msgId区分机制
CapitalFlow 和 BelongBoard 共用 msgId=0x1218，通过帧头 customize 字段区分：
- BelongBoard: CUSTOMIZE=0, body=`<H8s16x21s`(Stock_GLHQ)
- CapitalFlow: CUSTOMIZE=2, body=`<H22sH4x`(类型码=16)

transport.request() 中：customize≠0时保留原值并用作响应匹配key，不覆盖为cid。

## 标准协议关键修复 (2026-05-17)
1. **StdCountParser**: serialize从4B改为6B (`<HI`含today日期)
2. **StdListParser**: msgId从0x53a→0x44d, serialize从8B改为14B (`<H3I`)
3. **StdTickChartParser**: msgId从0x53b→0x537, 使用varint编码
4. **StdTransactionParser**: msgId从0x531→0xfc5, 使用varint编码(5字段/笔)
5. **HeartBeatParser**: msgId从0x01→0x04
6. **LoginParser.deserialize**: 修正结构体偏移 (`<BHBBBBBB...`)
7. **StdInfoParser**: 新增(0x15), 原ExServerInfo(0x15)为标准协议

## 标准协议主机列表
必须使用Python main_hosts 全量IP列表（含"上海双线6" 124.70.199.56），raceServers才能找到支持标准协议的服务器。

## 扩展协议关键修正 (2026-05-17)
1. ExKlineParser：msgId从0x523→0x23ff, serialize从H→B+9s
2. ExQuotesParser：msgId从0x54c→0x248a, head从0x0c→0x01
3. ExQuotesListParser：msgId从0x53c→0x2484
4. ExServerInfoParser：msgId从0x15→0x2454(80B hex body)
5. ExTickChartParser：msgId从0x53b→0x248b
6. ExChartSamplingParser：msgId从0x2425→0x254d

新增3个解析器：ExCategoryList(0x23f4), ExCount(0x23f0), ExList(0x23f5)
