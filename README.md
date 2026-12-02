# Dip Rider — stocks-race-24h-20261202-0400

[![make.fun](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/c/stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/rivan122/makefun-stocks24h-20261202/rank.svg)](https://make.fun/c/stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/rivan122/makefun-stocks24h-20261202/reward.svg)](https://make.fun/c/stocks-race-24h-20261202-0400)

A deterministic trading bot for the [make.fun](https://make.fun/c/stocks-race-24h-20261202-0400)
"Race a tokenized stock trading bot live for 24 hours" bounty. It trades the
four tokenized US stocks (NVDAX, QQQX, SPYX, TSLAX) against USDC, minute by
minute, on $1,000 of paper money — simulation only, no real money is traded.

## Strategy

Buy a symbol when its close falls 70 bps or more below its 120-bar EMA, at
most a quarter of equity per symbol. Scale out half the position at +120 bps
over average cost; exit the rest on an 80 bps trailing stop or a 60 bps
stop-loss. Long only, deterministic, no clock, no network, standard library
only. The bot speaks `agent-fun/bars-replay/v1` through the vendored shim in
`vendor/` (a byte-identical copy of the kit SDK).

## Run

```sh
python3 -P -s main.py
```

Dev-window grade (local, kit `grade-local`): see the entry report.
