# Sector Rotation and Opportunity Discovery

## Cross-Sector First

Do not only inspect sectors where the user holds positions. A held sector with many active stocks can still be weaker than the true market main line.

Minimum cross-sector pack:
- market breadth and emotion;
- limit-up reason list;
- theme/plate ranking by涨幅 and成交;
- turnover leaders;
- sector membership of limit-up or near-limit-up stocks.

## Limit-Up Source Tracing

1. Pull full-market increase/limit-up list.
2. For each limit-up or near-limit-up stock, identify sector membership.
3. Group by sector/theme.
4. Compare sector limit-up count, turnover, leading-stock strength, and follow-through candidates.
5. Determine main line, diffusion line, or no-main-line market.

Signals:
- full-market limit-ups below 5: funds are highly concentrated;
- one sector has batch limit-ups: main line likely confirmed;
- 20cm names dominate: short-term money is leading, volatility is high;
- leaders lock limit-up but followers lag: look for rotation candidates, not chase locked names.

## Diffusion Logic

For chain-like sectors such as semiconductor, AI, new energy, or optical communication, classify where money is moving:

```text
design/IP -> memory -> power semiconductor -> materials -> PCB/IC carrier -> packaging/test -> equipment
```

Healthy diffusion:
- prior leader remains stable;
- adjacent chain segments begin to rise;
- turnover expands beyond one stock.

Late-stage or risky diffusion:
- money flows backward to earlier hot leaders after followers fail;
- leader shows huge volume stalling;
- sector breadth shrinks while headline stock rises.

## Candidate Ranking

Rank candidates by:
1. sector resonance;
2. big-order net flow;
3. transaction confirmation;
4. daily structure and distance to support;
5. extension risk;
6. holdings/cash fit.

Candidate output:
```text
第一梯队: code | sector | price | reason | trigger | stop
第二梯队: ...
观察池: ...
放弃: code | reason
```

## Detailed References

- `cross-sector-tracking.md`: avoid single-sector blind spots.
- `cross-sector-screening.md`: board-member cross-screening.
- `sector-diffusion-play.md`: single-main-line diffusion play.
- `progressive-scanning.md`: multi-stock scanning workflow.
- `connector-sector-watchlist.md`: connector/electronic component watchlist.

