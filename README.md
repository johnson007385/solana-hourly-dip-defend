# Dip-and-Defend — Solana Hourly Bars

[![make.fun · u-tidy-panda-57-1115-free-solana-e325f39e](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/johnson007385/solana-hourly-dip-defend/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/johnson007385/solana-hourly-dip-defend/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)

Entry for the make.fun competition
[Free Solana Hourly Bars Sprint: 72h Net PnL (Top 10 Paid)](https://make.fun/c/u-tidy-panda-57-1115-free-solana-e325f39e)
(`bars-replay/v1`, hourly bars, 7 Solana symbols, net PnL ranking, prize requires
beating the house buy-and-hold baseline).

## Strategy

Local trials on the kit dev window showed momentum rotation churned and lost to
buy-and-hold, while buying sharp hourly dips with disciplined exits beat it in
most rolling 72-hour windows. The bot therefore:

1. Starts 50% invested, equal weight across the universe, on the first tradable
   bar — so a rising window is not missed entirely and cash remains for dips.
2. Buys dips: a symbol down at least 2% over 6 hours is a candidate; at most 4
   new dips per bar, deepest first, sized from available cash and capped at
   23.5% of equity per symbol (under the 25% weight cap).
3. Exits dip positions 12 bars after the fill, at +2% versus the signal close,
   or at -3%.
4. Sells non-dip holdings whose trailing 12h return is below -1% (defensive
   exit); proceeds can fund later dips. Sells and buys never share a reply.

## Validation (local, kit dev window)

Simulated fills at the next bar's open with the harness fee (10 bps), slippage
(5 bps) and pool-depth impact, flattening at the final close:

- Full dev window (136 bars): net PnL about -$96 on $10,000 (buy-and-hold about
  -$858), 58 trades.
- Rolling 72h windows (65 overlapping): beat buy-and-hold in 62/65 (95.4%),
  median margin about +$147, minimum 18 trades per window (guardrail is 8).
- Two identical runs produce byte-identical replies (deterministic).

These are dev-window numbers only; the final window is forward data and past
dev performance does not guarantee the final result.

## Layout

- `main.py` — the strategy (Python standard library only, no network, no
  randomness, no clock or environment reads).
- `vendor/makefun_bars.py` — the kit's Python protocol shim, vendored as the
  kit instructs.
- `variants.md` — the local trial variants and their dev numbers.

## License

MIT — see `LICENSE`.
