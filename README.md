# Momentum on trial

A backtester that tries to prove its own strategy wrong.

Test 256 versions of a momentum strategy and one of them will look good by luck alone. This project measures how much of the winner's performance is luck, then checks the winner on a test period that was locked in advance.

**Status:** rules written, nothing run yet. The rules are in [PROTOCOL.md](PROTOCOL.md).

## Get the data

```
pip install -r requirements.txt
python fetch_data.py
```

This downloads daily prices from Yahoo Finance into `data/` and checks them. The prices are not stored in this repository because they are not mine to redistribute.
