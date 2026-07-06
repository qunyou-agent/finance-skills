# Order Flow Analysis

## Priority

Executed flow outranks displayed intent:

```text
transaction direction and amount > big-order net trend > bsvolume > price path > depth/five-level quote/in_vol/out_vol
```

Depth and entrust ratio can be spoofed. In/out volume can disagree between tools. Use them only as auxiliary signals.

## Three-Layer Translation

Layer 1: bsvolume
- Measures minute-level total buy volume vs sell volume.
- sell/buy ratio below 1.0: buyers dominate.
- 1.0 to 1.5: balanced.
- 1.5 to 2.0: visible selling pressure.
- above 2.0: extreme selling pressure.
- Watch trend, not only the latest point.

Layer 2: dadan trend
- Cumulative big-order net flow.
- Rising positive: accumulation or real buying.
- Positive then negative: distribution trap.
- Negative while price rises: likely pull-up distribution.
- Negative to positive with price V-turn: possible reversal, requires persistence.

Layer 3: transaction/weituo detail
- Key price attack/defense.
- Million-level or institution-scale orders.
- Whether sell walls are consumed or price is repeatedly rejected.
- Whether lows rise after each sell-off.

## EVF Four-Layer Funnel

1. Sector resonance: the stock belongs to a strong sector with leaders and limit-up cluster.
2. Big-order filter: dadan net flow direction is positive or clearly reversing.
3. Transaction verification: low-level support, integer-level attack/defense, large orders.
4. Entry timing: avoid extended chase, define stop below support.

Reject if any of these is true:
- big-order net flow turns negative and stays negative;
- price is already up 10-15 percent without fresh confirmation;
- sector is weak and the move is isolated;
- transaction detail shows repeated high-level large sells;
- there is no executable stop.

## Pattern Matrix

Washout and accumulation:
- price falls or V-turns;
- big-order net flow falls then recovers;
- low-level large buys appear;
- lows stop making new lows;
- sector remains supportive.

Pull-up distribution:
- price rises but big-order net flow is negative;
- high-level large sells appear;
- every integer breakout is rejected;
- sector breadth does not confirm.

True breakout:
- price breaks key level with volume;
- big-order net flow accelerates;
- bsvolume turns buyer-dominant;
- sector leaders are also strong.

Fake accumulation:
- surface data says in_vol or depth is strong;
- big-order net flow is negative or deteriorating;
- price cannot hold key levels;
- transaction detail shows selling into rebounds.

## Useful Detailed References

Read these only when the pattern matches:
- `three-layer-deep-analysis.md`: full bsvolume/dadan/weituo method.
- `intraday-deep-dive.md`: transaction and integer-level attack/defense.
- `intraday-mcp-deep-dive.md`: opentdx quote/detail/zjlx/transaction/tick package.
- `detect-fake-accumulation.md`: "明卖暗买" vs fake support.
- `divergence-patterns.md`: buy/sell volume divergence.
- `washout-vs-distribution.md`: limit-up next-day washout vs true distribution.
- `triple-top-bearish-reversal.md`: high-confidence top pattern.
- `2025-06-25-patterns.md`: case examples for washout accumulation and limit-up opening wash.

