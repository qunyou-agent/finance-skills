# TDX 板块符号速查 & 搜索实现模式

> 2026-05-17 实盘验证

## 板块符号表

| Symbol | 名称 | 覆盖范围 | 最大返回 | 备注 |
|--------|------|---------|----------|------|
| `880001` | 全A股 | 沪深北三市场 | **800只** | 按涨跌幅排序，大市值股可能不在前800 |
| `881001` | 煤炭板块 | 煤炭行业 | 32只 | 行业板块，仅覆盖单行业 |
| `881002` | — | — | **0** (空) | 不可用 |

## 搜索实现：多维度聚合模式

### 问题
`boardMembers` 单次最多返回 800 只，且无法翻页（多次请求返回相同数据）。按默认 CHANGE_PCT 排序时，大市值股票（如贵州茅台 600519，日波动仅 -0.69%）不在前 800 名中。

### 解决方案
双维度排序 + 去重：

```ts
// 按成交额排序 — 覆盖大市值龙头
const byAmount = await client.stock.boardMembers('880001', 800, SORT_TYPE.TOTAL_AMOUNT, SORT_ORDER.DESC);
// 按涨跌幅排序 — 覆盖活跃中小盘
const byChange  = await client.stock.boardMembers('880001', 800, SORT_TYPE.CHANGE_PCT, SORT_ORDER.DESC);
// 去重合并 → 约 1200-1400 只
const seen = new Set<string>();
const all = [];
for (const items of [byAmount, byChange]) {
  for (const item of items) {
    if (!item?.code) continue;
    const key = String(item.code);
    if (!seen.has(key)) { seen.add(key); all.push(item); }
  }
}

// 兜底：881001 小盘活跃股
const extra = await client.stock.boardMembers('881001', 200, SORT_TYPE.TOTAL_AMOUNT, SORT_ORDER.DESC);
// 合并同上...
```

### 代码搜索：前缀精确匹配

```ts
// 纯数字/字母 → startsWith 精确匹配
// 中文 → includes 模糊匹配
const isNumeric = /^[a-z0-9]+$/i.test(query);
results = all.filter(item => {
  const name = String(item.name || '').toLowerCase();
  const code = String(item.code || '');
  return name.includes(query) ||
    (isNumeric ? code.startsWith(query) : code.toLowerCase().includes(query));
});
```

### 不可行的方案（已验证失败）

| 方案 | 结果 | 原因 |
|------|------|------|
| `standard.list()` | 返 `{code, vol, preClose}` 无 name | StdListParser 返回市场指标，非个股 |
| `standard.stockList()` | 数据损坏（乱码 code/name） | ListParser 二进制解析未对齐 |
| `standard.quotesList()` | 超时 | 标准协议 shareTransport 下该指令不稳定 |
| `boardMembers('880001', >800)` | 仍返 800 | 服务端 hard limit |
| 翻页 `boardMembers('880001', 800)` × N | 第2+次返重复数据 | 不支持 offset 翻页 |

### 已知限制
- 覆盖 ~1400/5000+ A股，对小盘冷门股可能搜不到
- 如需全量覆盖，唯一可行方案：预建本地代码-名称映射表（从 TDX 数据文件或定期全量拉取）
