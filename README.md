# Momentum on trial

A backtester that tries to prove its own strategy wrong.

Test 256 versions of a momentum strategy and one of them will look good by luck alone. This project measures how much of the winner's performance is luck, then checks the winner on a test period that was locked in advance.

**Status:** the rules are set and the engine is built and tested on made-up prices. No results on real prices yet. The rules are in [PROTOCOL.md](PROTOCOL.md).

## Get the data

```
pip install -r requirements.txt
python fetch_data.py
```

This downloads daily prices from Yahoo Finance into `data/` and checks them. The prices are not stored in this repository because they are not mine to redistribute.

## The engine

`backtest.py` builds the 256 variants and the equal-weight benchmark, and simulates monthly trading with costs. It leaves out prices after 2019 unless told otherwise, which keeps the locked test period shut by default.

Run the tests with `python -m pytest`. Among other things, they check that:

- scrambling all prices after a given day changes none of the 256 variants' decisions up to that day
- trades happen one day after the decision, and costs match a calculation done by hand
- the engine agrees with a separate, slower day-by-day simulation
