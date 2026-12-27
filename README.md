# Momentum on trial

A backtester that tries to prove its own strategy wrong.

Test 256 versions of a momentum strategy and one of them will look good by luck alone. This project measures how much of the winner's performance is luck, then checks the winner on a test period that was locked in advance.

**Status:** the development period (2008 to 2019) is done. The locked test (2020 to 2026) has not been opened. The rules are in [PROTOCOL.md](PROTOCOL.md).

## Results so far: the winner looks like luck

July 2008 to December 2019, after trading costs of 0.10%:

| | Best of 256 variants | Equal weight |
|---|---|---|
| Annual return | 7.6% | 5.7% |
| Volatility | 12.0% | 12.5% |
| Sharpe ratio over cash | 0.63 | 0.47 |
| Maximum drawdown | -19.2% | -33.5% |
| Yearly turnover | 3.5x | 0.5x |

On its own, that table looks like a success. The best variant holds the five ETFs with the strongest 12-month return, skipping the latest month. Counting everything that was tried changes the picture:

- **Only 44 of the 256 variants beat equal weight** on the selection measure, the information ratio (return over the benchmark, per unit of risk).
- **The winner's information ratio is 0.17.** With no skill at all, the best of 256 tries would be expected to reach about 0.40.
- **The deflated Sharpe ratio is 0.22.** The protocol requires at least 0.95. Allowing for variants that are near-copies of each other raises it only to 0.27.
- **The probability of backtest overfitting is 67%.** The protocol requires less than 5%. Choosing the best variant on half of the data usually gave a below-average one on the other half.

Two of the three conditions for success have already failed, so the locked test cannot rescue the strategy. It can only show how the winner did on later data.

All figures are in [`results/`](results), and `python trial.py` reproduces them.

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
