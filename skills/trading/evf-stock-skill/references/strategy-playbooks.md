# Strategy Playbooks

Use this file to decide which legacy playbook or script to load. Do not load every strategy by default.

## Chan Theory

Use when the user asks for 缠论, 分型, 笔, 线段, 中枢, 背驰, 买卖点, or wants a probability/position view grounded in structure.

Resources:
- `scripts/chan_theory.py`
- `legacy-chan-theory-analysis.md`

Workflow:
1. Pull daily and 30-minute K-lines.
2. Run the script if enough K-line data is available.
3. Explain structure, divergence, buy/sell point, probability, and invalidation.

## Ten Perfect Signals

Use for "十全十美", technical signal screening, or成交额TOP signal scans.

Resources:
- `scripts/ten_signals.py`
- `ten-perfect-signals.md`

Use as a screening aid, not a final trade decision. Confirm with sector and order-flow data before recommending action.

## EVF Short-Term Funnel

The EVF model has been merged into `order-flow.md`. Use it for short-term selection based on sector resonance, big-order trend, transaction validation, and entry timing.

## Gelan Trinity Trading

Use when the user asks about 均线, 55/233, ABCD结构, 时空级别, 主涨段, 做T, 关键K, or a fuller methodology view.

Resource:
- `legacy-gelan-trinity-trading.md`

Use it for structural and swing framing. Still enforce live order-flow and T+1 execution rules before giving action.

## Yeren Trading System

Use when the user asks about 情绪周期, 题材龙头, 预期差, 弱转强, 二次回踩, 一肉三吃, or broader short-term market psychology.

Resource:
- `legacy-yeren-trading-system.md`

Use it to frame the market cycle and crowd behavior. Confirm with breadth and sector data.

## Yanchixia Short-Term System

Use when the user asks about 打板, 一进二, 二进三, 反包, 竞价爆量, 分歧转一致, 弱转强, or 龙头战法.

Resource:
- `legacy-yanchixia-short-term.md`

This playbook is aggressive. Use only when the task explicitly involves board-hitting or short-term leader tactics.

## Legacy Case Files

For specific patterns, load matching files:
- `auction-patterns-case-studies.md`
- `deep-control-intent-analysis.md`
- `deep-v-case-study.md`
- `detect-fake-accumulation.md`
- `v-reversal-air-refueling.md`
- `washout-vs-distribution.md`
- `triple-top-bearish-reversal.md`

