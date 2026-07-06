# opentdx MAC Protocol — Complete msg_id Reference

## MAC Protocol Parser Registry (all verified 2026-05-16)

| msg_id | head | Parser | Python class | TS class | Notes |
|--------|------|--------|-------------|----------|-------|
| 0x120F | 1 | ServerInit | ServerInfo | ServerInitParser | **Must call first** — MAC login; body=4+8+4+52 bytes magic |
| 0x1215 | 1 | FileList | FileList | FileListParser | File query: offset + filename(70s) + 30x |
| 0x1217 | 1 | FileDownload | FileDownload | FileDownloadParser | File chunk: index + offset + size + filename(70s) + 30x |
| 0x1218 | 2 | SymbolCapitalFlow | SymbolCapitalFlow | SymbolCapitalFlowParser | **head=2**; JSON response; 16x padding |
| 0x122B | 1 | SymbolQuotes | SymbolQuotes | SymbolQuotesParser | Batch quotes with bitmap |
| 0x122C | 1 | BoardMembers | BoardMembersQuotes | BoardMembersParser | Board code must go through exchange_board_code() |
| 0x122D | 1 | TickChart | SymbolTickChart | SymbolTickChartParser | Single day; serialize has 5H padding |
| 0x122E | 1 | SymbolBar | SymbolBar | SymbolBarParser | K-line; categoryFlag=H(u16) |
| 0x122F | 1 | SymbolTransaction | SymbolTransaction | SymbolTransactionParser | Each tx=18B; serialize has 10x padding |
| 0x1231 | 1 | BoardList | BoardList | BoardListParser | Board directory; each record=160B |
| 0x1237 | 0x0c | Unusual | Unusual | UnusualParser | **head=0x0c** (standard); no login needed |
| 0x123D | 1 | Auction | Auction | AuctionParser | Each item=16B; serialize has 10x padding |
| 0x123E | 1 | TickCharts | TickCharts | TickChartsParser | Multi-day; preCloseDates=5×u32+5×f32 |

## head values meaning
- `0x0c` — Standard protocol header (最早的通达信协议)
- `0x01` — MAC protocol header (新版MAC行情协议)
- `0x02` — Extended MAC? (SymbolCapitalFlow uses this)
- `0x1c` — Standard with zlib compression (0x0c | need_zip flag?)

## Compression detection
- **Request**: `zipSize == unzipSize` means no compression
- **Response**: `zipSize != unzipSize` means zlib decompress
- **Format**: zlib (RFC 1950), NOT raw deflate (RFC 1951)
- **Python**: `zlib.decompress(body)`
- **Bun/Node**: `inflateSync(body)` from `node:zlib`

## Frame layout

### Request (8-byte header + body)
```
[u8:head] [u32:customize] [u8:1] [u16:zipSize] [u16:unzipSize] [u16:msgId] [payload...]
```
- customize is filled by transport layer (sequential counter)
- body = msgId(2 bytes) + parser.serialize()

### Response (16-byte header + body)
```
[u32:prefix] [u8:zipped] [u32:customize] [u8:unknown] [u16:msgId] [u16:zipSize] [u16:unzipSize] [body...]
```
- prefix is 4 bytes (u32) — common parsing mistake: reading as u8
- customize matches the request's customize value (used for dispatch)
