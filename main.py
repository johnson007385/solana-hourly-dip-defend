"""Dip-and-defend hourly Solana bars strategy (bars-replay/v1, deterministic, stdlib only).

Design, from local trials on the kit dev window (see variants.md):
- Momentum rotation churned and lost to buy-and-hold; hourly Solana moves mean-revert
  enough that buying sharp 6h dips, with disciplined exits, beat it in most 72h windows.
- Start 50% invested, equal weight across the universe, so a rising window is not missed
  entirely while cash remains for dip entries (and the >=8-trade guardrail is met early).
- A dip entry needs a 6h drop of at least 2%; at most 4 new dips per bar, deepest first,
  sized from available cash and capped at 23.5% of equity per symbol (under the 25% cap).
- Dip positions exit 12 bars after the fill bar (13 after the signal), at +2% versus the signal close, or at -3%.
- Non-dip holdings are sold when their trailing 12h return is below -1% (defensive exit);
  proceeds can fund later dips. Sells and buys never share a reply, because sell proceeds
  cannot fund a same-bar buy in this harness.
All comparisons are integer cross-multiplications on closes: no randomness, no clock,
no network, no environment reads.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

INIT_BPS = 5000          # 50% of cash invested equal-weight on the first tradable bar
DIP_LOOKBACK = 6         # bars
DIP_DROP_BPS = 200       # 6h drop >= 2%
DIP_MAX_NEW = 4
DIP_HOLD_BARS = 13  # signal seq + 13 = 12 bars after the next-open fill
DIP_TAKE_BPS = 200       # +2% vs signal close
DIP_STOP_BPS = 300       # -3% vs signal close
DEF_LOOKBACK = 12
DEF_DROP_BPS = 100       # trailing 12h return < -1% exits a non-dip holding
TARGET_WEIGHT_BPS = 2350
MAX_SLIPPAGE_BPS = 500

history = {}   # symbol -> {seq: close}
dips = {}      # symbol -> (signal_seq, signal_close)
started = False


def close_at(symbol, seq):
    return history.get(symbol, {}).get(seq)


def dropped(symbol, seq, lookback, drop_bps):
    now = close_at(symbol, seq)
    then = close_at(symbol, seq - lookback)
    if now is None or then is None:
        return False
    # now/then - 1 < -drop_bps/10000  <=>  now*10000 < then*(10000-drop_bps)
    return now * 10000 < then * (10000 - drop_bps)


def on_batch(state, batch):
    global started
    seq = batch["seq"]
    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], {})[seq] = int(bar["c"])
    if state.warming_up:
        return []

    symbols = [s["symbol"] for s in state.hello["symbols"]]
    caps = state.hello["caps"]
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    max_orders = caps["max_orders_per_bar"]

    if not started:
        priced = [s for s in symbols if state.close(s) is not None]
        if not priced:
            return []
        started = True
        budget = state.cash * INIT_BPS // 10000
        slice_ = budget // len(priced)
        room_cap = state.equity * caps["max_weight_bps"] // 10000
        slice_ = min(slice_, room_cap)
        if slice_ < min_notional:
            return []
        return [
            {"side": "buy", "symbol": s, "notional_quote_units": slice_,
             "max_slippage_bps": MAX_SLIPPAGE_BPS}
            for s in priced[:max_orders]
        ]

    # Exits first, alone in the reply.
    sells = []
    for symbol in symbols:
        held = state.positions.get(symbol)
        if held is None or held.qty <= 0:
            dips.pop(symbol, None)
            continue
        now = state.close(symbol)
        if now is None:
            continue
        if symbol in dips:
            signal_seq, signal_close = dips[symbol]
            aged = seq - signal_seq >= DIP_HOLD_BARS
            took = now * 10000 >= signal_close * (10000 + DIP_TAKE_BPS)
            stopped = now * 10000 <= signal_close * (10000 - DIP_STOP_BPS)
            if aged or took or stopped:
                sells.append(symbol)
        elif dropped(symbol, seq, DEF_LOOKBACK, DEF_DROP_BPS):
            sells.append(symbol)
    if sells:
        for symbol in sells:
            dips.pop(symbol, None)
        return [
            {"side": "sell", "symbol": s, "qty": state.positions[s].qty,
             "max_slippage_bps": MAX_SLIPPAGE_BPS}
            for s in sells[:max_orders]
        ]

    # Dip entries, deepest 6h drop first (ties keep universe order).
    candidates = []
    for symbol in symbols:
        if symbol in dips:
            continue
        if dropped(symbol, seq, DIP_LOOKBACK, DIP_DROP_BPS):
            now = close_at(symbol, seq)
            then = close_at(symbol, seq - DIP_LOOKBACK)
            candidates.append((now * 1000000 // then, symbol))
    candidates.sort()
    candidates = [s for _, s in candidates[:DIP_MAX_NEW]]
    if not candidates or state.cash <= 0:
        return []

    open_slots = caps["max_open_positions"] - len(state.positions)
    orders = []
    spendable = state.cash * 98 // 100
    per_dip = spendable // len(candidates)
    for symbol in candidates:
        if len(orders) >= max_orders:
            break
        if symbol not in state.positions and open_slots <= 0:
            continue
        held = state.positions.get(symbol)
        current = state.value(symbol, held.qty) if held is not None else 0
        target_room = state.equity * TARGET_WEIGHT_BPS // 10000 - current
        amount = min(per_dip, target_room, state.weight_room(symbol))
        if amount < min_notional:
            continue
        orders.append({"side": "buy", "symbol": symbol,
                       "notional_quote_units": amount,
                       "max_slippage_bps": MAX_SLIPPAGE_BPS})
        dips[symbol] = (seq, close_at(symbol, seq))
        if symbol not in state.positions:
            open_slots -= 1
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
