# Portfolio and Cron Watch Rules

## Account Reconciliation

Do not trust a single aggregate account number when holdings detail is available.

Preferred account calculation:
```text
cash = read_zichan.cash
market_value = sum(read_chicang.position.market_value)
total_assets = cash + market_value
```

If `total_market_value` from an account tool is zero or inconsistent, use per-position rows.

## Holdings Snapshot

Use this schema in analysis and watch prompts:

```text
code:
name:
lots/shares:
cost:
buy_date:
sellable_today: yes/no
current_price:
market_value:
unrealized_pnl:
stop:
target:
last_operation:
special_rule:
```

Examples of special rules:
- "only one lot, no partial take-profit";
- "already took profit near 74, do not repeat that alert";
- "today bought, cannot sell today";
- "跌破 70 才预警, 78-80 才考虑止盈";
- "recently cleared, continue watching for re-entry".

## Cron Prompt Requirements

Cron runs have no reliable conversational memory. The prompt must be self-contained.

Include:
- holdings snapshot;
- available cash;
- watchlist;
- prior operations from the same day and recent days;
- per-stock trigger rules;
- market state rules;
- output rule: push only decisive triggers, otherwise short status;
- stop time and whether the job should be removed after close.

No-trigger output:
```text
无触发: 持仓未到买卖点。下一触发: 603986 上破 X / 跌破 Y; 000725 回踩 Z.
```

Trigger output:
```text
触发: 600487 跌破 106.8, 且大单继续流出。若可卖: 清仓; 若不可卖: 标记明日止损优先.
```

## Update Discipline

After user reports a trade:
1. Reflect it in the next response.
2. Recalculate cost, cash, lot count, sellability, and repeated-alert rules.
3. If a cron watch is active, update or recreate the cron prompt with the new holdings. Do not assume cron sees the chat memory.

