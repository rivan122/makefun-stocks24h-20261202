"""Dip-riding bot for stocks-race-24h-20261202-0400.

Strategy (v1): buy a symbol when its close falls 70 bps or more below its
120-bar EMA, at most a quarter of equity per symbol; scale out half the
position at +120 bps over average cost, exit the rest on an 80 bps trailing
stop or a 60 bps stop-loss. Long only, deterministic, no clock, no network.

Protocol: agent-fun/bars-replay/v1, spoken through the vendored shim.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

EMA_BARS = 120
DIP_BPS = 70
TAKE_PROFIT_BPS = 120
TRAIL_BPS = 80
STOP_BPS = 60
SIZE_FRAC_NUM = 1
SIZE_FRAC_DEN = 4
MAX_SLIPPAGE_BPS = 500
MIN_BUY_QUOTE_UNITS = 5_000_000  # $5
LAST_BUY_SEQ = 1380  # stop opening new positions 60 bars before the end


class DipBot:
    def __init__(self):
        self.closes = {}      # symbol -> list of closes (ints), oldest first
        self.ema = {}         # symbol -> float EMA of closes
        self.peak = {}        # symbol -> highest close seen while holding
        self.scaled = set()   # symbols whose position already scaled out once

    def on_hello(self, state):
        for symbol in state.symbols:
            self.closes[symbol] = []
            self.ema[symbol] = None

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        for symbol in state.symbols:
            close = state.close(symbol)
            if close is None:
                continue
            hist = self.closes[symbol]
            hist.append(close)
            if len(hist) > EMA_BARS + 1:
                del hist[0]
            if self.ema[symbol] is None:
                self.ema[symbol] = float(close)
            else:
                alpha = 2.0 / (EMA_BARS + 1)
                self.ema[symbol] = alpha * close + (1.0 - alpha) * self.ema[symbol]
        orders = []
        if state.seq >= LAST_BUY_SEQ:
            buy_ok = False
        else:
            buy_ok = True
        for symbol in state.symbols:
            close = state.close(symbol)
            if close is None:
                continue
            held = state.positions.get(symbol)
            if held is not None and held.qty > 0:
                if close > self.peak.get(symbol, 0):
                    self.peak[symbol] = close
                avg_price = held.cost * 10**9 // held.qty
                pnl_bps = (close - avg_price) * 10000 // avg_price
                trail_bps = (self.peak[symbol] - close) * 10000 // self.peak[symbol]
                if pnl_bps >= TAKE_PROFIT_BPS and symbol not in self.scaled:
                    orders.append({"side": "sell", "symbol": symbol,
                                   "qty": held.qty // 2,
                                   "max_slippage_bps": MAX_SLIPPAGE_BPS})
                    self.scaled.add(symbol)
                elif pnl_bps >= TAKE_PROFIT_BPS or trail_bps >= TRAIL_BPS or pnl_bps <= -STOP_BPS:
                    orders.append({"side": "sell", "symbol": symbol,
                                   "qty": held.qty,
                                   "max_slippage_bps": MAX_SLIPPAGE_BPS})
                    self.peak.pop(symbol, None)
                    self.scaled.discard(symbol)
            elif buy_ok:
                ema = self.ema[symbol]
                hist = self.closes[symbol]
                if ema is None or len(hist) < EMA_BARS:
                    continue
                if close * 10000 < int(ema) * (10000 - DIP_BPS):
                    room = state.weight_room(symbol)
                    amount = state.equity * SIZE_FRAC_NUM // SIZE_FRAC_DEN
                    if amount > room:
                        amount = room
                    if amount > state.cash:
                        amount = state.cash
                    if amount >= MIN_BUY_QUOTE_UNITS:
                        orders.append({"side": "buy", "symbol": symbol,
                                       "notional_quote_units": amount,
                                       "max_slippage_bps": MAX_SLIPPAGE_BPS})
                        self.peak[symbol] = close
        return orders


BOT = DipBot()
makefun_bars.run(BOT.on_batch, on_hello=BOT.on_hello)
