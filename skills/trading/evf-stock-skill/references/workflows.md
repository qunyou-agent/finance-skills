# Trading Workflows

## 盘前分析

Goal: turn overnight context, current holdings, market emotion, and opening scenarios into concrete action rules.

Required checks:
- Date and trading session state.
- Holdings, cost, lot count, buy date, available cash, and whether each position is sellable today.
- Index state: 上证, 深成指, 创业板, 科创50, 北证50 when available.
- Market breadth: rise/down count, limit-up/limit-down, real limit-up/limit-down, emotion sign.
- Sector heat: concept/industry ranking, limit-up reasons, overseas lead if relevant.
- Existing watchlist and prior plan triggers.

Output:
```text
今日主线假设:
持仓处理:
新开仓候选:
9:15-9:25竞价关注:
9:30-10:00第一动作:
风险边界:
```

## 盘中分析

First pass is trigger scan, not narration.

1. Check whether any held or watched stock has entered a pre-defined buy/sell/stop zone.
2. Check T+1 sellability and lot count before suggesting action.
3. Pull quote and intraday data for holdings first, then market/sector context.
4. Use order-flow tools for names where action is possible or where price is near a trigger.
5. Output the action window before tables.

Avoid long "market overview first" responses during fast moves. In WeChat-style usage, a delayed signal can become a missed trade.

## Single-Stock Deep Dive

Minimum data pack:
- quote or quote detail;
- daily K-line, usually 60-120 bars;
- weekly K-line when swing position matters;
- intraday quote/tick/transaction;
- capital flow or openkph dadan trend;
- sector membership and same-sector leaders;
- recent support/resistance and invalidation level.

Analysis layers:
1. Structure: daily/weekly trend, support, pressure, gap, breakout or failure.
2. Intraday order flow: big orders, transaction direction, bsvolume if available.
3. Sector position: core leader, follow-up, laggard, or isolated move.
4. Trade plan: action now, wait trigger, stop, target, and scenario invalidation.

## 全市场扫描和机会发掘

Use breadth first, then sector source tracing, then candidate filtering.

1. Pull market breadth and limit-up/limit-down distribution.
2. Pull concept/industry rankings and limit-up reasons.
3. Cross-check turnover leaders with rising leaders.
4. Identify the main line, diffusion stage, and whether the move is broad or single-name.
5. Filter candidates by sector resonance, big-order trend, transaction confirmation, position in daily structure, and chase risk.

Do not overweight a sector just because the user's holdings belong to it. If the holding sector is not in full-market top heat, say it clearly.

## 收盘复盘

Review the day as a trading loop:
- Morning plan vs actual market.
- Triggered actions, missed actions, and invalid triggers.
- Whether holding changes were reflected in later advice.
- Which data source failed or misled.
- Tomorrow's auction scenarios: high open, flat open, low open.

End with concrete next-day watch prices and what each scenario means.

