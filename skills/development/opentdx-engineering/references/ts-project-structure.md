# opentdx-ts Project Structure & Testing

## Project Layout

```
opentdx-ts/
├── src/
│   ├── types/           # enums.ts, fields.ts, protocol.ts
│   ├── core/            # connection.ts, transport.ts, heartbeat.ts, retry.ts
│   ├── parser/
│   │   ├── base.ts      # BaseParser + ParserRegistry
│   │   ├── stock.ts     # MAC 17 parsers (413 lines)
│   │   ├── standard.ts  # STD 32 parsers (886 lines)
│   │   ├── extended.ts  # EXT 22 parsers (458 lines)
│   │   └── shared.ts    # bitmap, parseQuotesResponse, ymdToDate
│   ├── client/
│   │   ├── base.ts      # BaseClient (transport + request + shareTransport)
│   │   ├── stock.ts     # StockClient (MAC, 7709)
│   │   ├── standard.ts  # StandardClient (STD, 7709)
│   │   ├── extended.ts  # ExtendedClient (EXT, 7727)
│   │   ├── goods.ts     # GoodsClient (MAC over 7727)
│   │   └── unified.ts   # TdxClient (stock + standard + goods)
│   ├── utils/
│   │   ├── binary.ts    # BinaryWriter/Reader (DataView-based)
│   │   └── log.ts
│   ├── mcp/
│   │   └── server.ts    # MCP JSON-RPC stdio server
│   └── index.ts         # 统一导出 (71 parsers + 5 clients + types + utils)
├── tests/
│   ├── api-surface.test.ts   # MAC 24 接口全测试 (24/24 pass)
│   ├── protocols.test.ts     # STD 7 接口测试 (7/7 pass)
│   ├── integration.test.ts   # 集成测试 (14/15 pass, goodsList 非交易日超时)
│   └── extended.test.ts      # 扩展协议测试 (7727 非交易日超时)
├── dist/
│   ├── opentdx          # 库编译产物
│   └── opentdx-mcp      # MCP 单文件二进制 (~59MB)
├── package.json         # 依赖: iconv-lite only
├── bun.lock
└── tsconfig.json
```

## Key Metrics

| 维度 | 值 |
|------|-----|
| 总行数 | 4,140 (src) |
| 解析器 | 71 (MAC 17 + STD 32 + EXT 22) |
| 源文件 | 23 (vs Python 90) |
| 解析器文件 | 3 (vs Python 63) |
| 运行时依赖 | 1 (iconv-lite) |
| 二进制产物 | 59MB (opentdx-mcp) |

## Test Architecture

### api-surface.test.ts — MAC 全接口回归

24 tests covering all StockClient methods. Pattern:

```typescript
let tdx: TdxClient;
beforeAll(async () => {
  tdx = new TdxClient({ requestTimeout: 10000 });
  await tdx.init();
}, 60000);
afterAll(async () => { await tdx.close().catch(()=>{}); });

test("01 serverInfo", async () => {
  expect((await tdx.stock.serverInfo()).date).toBeGreaterThan(20240101);
});
```

### protocols.test.ts — StandardClient 独立测试

7 tests for StandardClient with its own connection. Run separately from MAC tests to avoid connection conflicts.

### Known Timeout Interfaces

- **goodsList**: 非交易日 7727 端口超时。用 `Promise.race([request, timeout(5000)])` 包装
- **ExtendedClient 全部方法**: 7727 端口可达但数据请求超时（非期货交易日）
- **GoodsClient kline/quotes**: 同上，连接成功但返回空数据

## Connection Management Learnings

### Two-TdxClient Pattern (Recommended)

Use two separate TdxClient instances — one for MAC, one for STD:

```typescript
const mac = new TdxClient({ requestTimeout: 10000 }); await mac.init();
const std = new TdxClient({ requestTimeout: 10000 }); await std.init();
// mac.stock.xxx() / std.standard.xxx()
```

### shareTransport Pattern (Unstable)

`TdxClient.init()` calls `standard.shareTransport(stock)` to reuse the MAC connection for STD requests. This works for ~10 STD requests then times out. Root cause: TDX server behavior, not a code bug. Python's MacStandardClient avoids this because MRO ensures only one BaseClient/Transport is created.

### ECONNREFUSED on Second Connection

After closing one connection and immediately opening another to the same host, the server may refuse. Solution: use different hosts from the MAIN_HOSTS list, or wait between connections.

## Compilation

```bash
bun build src/index.ts --outdir dist --target bun     # 库
bun build src/index.ts --compile --outfile dist/opentdx   # 二进制
bun build src/mcp/server.ts --compile --outfile dist/opentdx-mcp  # MCP
```

## Dependencies

- **Runtime**: `iconv-lite` (GBK encoding)
- **Dev**: `@types/bun`, `@types/iconv-lite`
- **Runtime (included)**: Bun built-in TCP, zlib, crypto
