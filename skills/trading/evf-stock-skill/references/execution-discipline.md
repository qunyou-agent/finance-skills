# Execution Discipline

## Signal First

In intraday responses, put triggered action signals first:

```text
触发: 603986 价格进入 475-478 计划区间, 可执行建仓/加仓, 失效位 468
```

If nothing is triggered:

```text
未触发: 价格未到计划区间, 大单仍为负, 继续等 10:30 前后确认
```

Do not write several screens of background before the action.

## A-Share Trading Constraints

T+1:
- Same-day bought stock cannot be sold that day.
- Sell proceeds can be used to buy the same day but cannot be transferred out until next trading day.
- If a position was bought today, do not recommend same-day stop, trim, take-profit, or T-out as an executable action. You may define next-day risk rules.

Lot count:
- Main board and ChiNext buy orders use 100-share lots.
- If the user owns only one lot, do not suggest "sell half", "trim one third", or "partial take profit". The valid choices are hold or full exit when sellable.

Board limits:
- Main board normal limit is usually 10 percent.
- ChiNext and STAR normal limit is usually 20 percent.
- BJ can be 30 percent.
- ST and new stock rules differ; verify if relevant.

## Holdings Must Be Complete

Always include every known holding in a holdings-aware answer. If quote data fails, keep the row and mark data failed or fallback.

Minimum holdings fields:
- code and name;
- lots/shares;
- cost;
- current price;
- market value;
- profit/loss;
- buy date or whether sellable;
- stop/target or action rule;
- notes such as "already took profit once" or "do not repeat alert near previous price".

When the user reports an operation, update the working snapshot immediately in the next answer.

## Position Sizing

Do not use fixed positions mechanically. Tie position to market state:
- weak market or unclear main line: small test position or wait;
- confirmed single main line: stronger allocation is allowed, but diversify within the line;
- high-level chase, big-order negative, or sector divergence: no chase or reduce.

Repeated lesson from sessions: when a pre-market target zone is hit, treat it as an execution signal, not merely an observation signal. If price is below the target zone but the thesis is intact, that is a discount, not a reason to freeze.

## Stops and Targets

Use invalidation conditions, not only round-number hopes:
- below intraday panic low;
- below daily support or moving average;
- big-order net turns from positive to negative and stays negative;
- sector leader breaks and sector breadth collapses;
- planned rebound fails to reclaim VWAP or key integer level.

Weak-market rallies are often sell opportunities, not new chase points. If indexes are down, breadth is poor, and the stock spikes without order-flow confirmation, label it as potential exit window.

## One Confirmation Is Sometimes Enough

For fast intraday windows, do not wait for perfect confirmation after a strong trigger:
- target zone hit;
- early panic low in strong sector;
- V reversal with big-order improvement;
- sector main line confirmed and candidate still not extended.

Use staged action: first position, confirmation add, and clear stop.

