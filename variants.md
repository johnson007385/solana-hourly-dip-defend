# Local trial variants (kit dev window, $10,000 capital)

Metric: net PnL on the forward 72h window; prize requires beating house
buy-and-hold (equal weight, first tradable bar); exact ties go to the earlier
receipt. Guardrails: at least 8 trades, max drawdown <= 25%, max weight 25%
per symbol, fee 10 bps + slippage 5 bps + pool impact, fills at next open.

Evaluation: rolling 72h windows over the 136-bar dev set (65 overlapping
windows), simulated next-open fills with fee/slippage/impact, vs buy-and-hold
in the same window. Dev window is a broad downtrend (buy-and-hold about
-$858 full window), so win rates are regime-dependent; a mirrored (return-
negated) series was also checked as a synthetic up-regime sanity test.

| # | Variant | Full dev PnL | 72h win vs B&H | Median margin |
|---|---------|-------------:|---------------:|--------------:|
| 1 | Buy-and-hold (house baseline) | -$858 | — | — |
| 2 | Momentum 6h top-3, rebalance 12h | -$1,314 | 52.3% | +$13 |
| 3 | Momentum 12h top-4, rebalance 12h | -$1,115 | 49.2% | -$15 |
| 4 | Momentum 6h top-4, rebalance 6h | -$1,201 | 27.7% | -$121 |
| 5 | EMA trend top-4, rebalance 6h | -$896 | 41.5% | -$14 |
| 6 | Stop-loss/trailing + recycle to winner | -$291 | 61.5% | +$14 |
| 7 | Defensive exit only (12h return < -1%) | -$274 | 61.5% | +$109 |
| 8 | Pure dip-buy (6h -2%, hold 12h, TP +2%, SL -3%) | +$113 | 92.3% | +$192 |
| 9 | Dip-buy + 35% initial equal weight | -$38 | 90.8% | +$135 |
| 10 | Dip-buy + 50% initial + defensive exit (chosen) | -$96 | 95.4% | +$147 |

Notes: pure dip-buy (8) can fall below the 8-trade guardrail in quiet windows
(min 6 trades), so the chosen variant keeps a 50% initial equal-weight book
(min 18 trades per 72h window, max drawdown about 7% in dev windows).
Sensitivity around the chosen parameters (dip threshold -1.5%/-2.5%/-3%,
lookback 8h/12h, hold 18h/24h, initial 35%/70%) kept the dev win rate between
about 75% and 95%; 4h lookback and trend-chasing adds degraded it and were
rejected. On the mirrored up-regime series the chosen variant wins less often
(cash drag versus a fully invested baseline), which the 50% initial book
partly offsets.
