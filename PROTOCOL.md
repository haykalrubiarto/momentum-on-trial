# Protocol

These rules were written before any strategy was run. Any later change gets its own commit and an entry in the change log at the bottom.

## Question

Does choosing ETFs by momentum beat simply holding all of them in equal weights, after trading costs and after accounting for how many versions were tried?

## Assets

| Ticker | Exposure |
|---|---|
| SPY | US large-cap stocks |
| IWM | US small-cap stocks |
| EFA | Developed-market stocks outside North America |
| EEM | Emerging-market stocks |
| VNQ | US real estate |
| IEF | US Treasuries, 7-10 years |
| TLT | US Treasuries, 20+ years |
| LQD | US investment-grade corporate bonds |
| GLD | Gold |
| DBC | Commodities |

BIL (1-3 month Treasury bills) stands in for cash.

The list covers the main asset classes with large funds that have traded since 2007 or earlier. It was chosen today, so it favours funds that survived. The benchmark holds the same funds, which limits that bias but does not remove it.

## Periods

| Period | Dates | Use |
|---|---|---|
| Warm-up | June 2007 to June 2008 | Signal history only |
| Development | July 2008 to December 2019 | Compare all variants, select one |
| Locked test | January 2020 to December 2026 | Opened once, for the selected variant |
| Forward | From the first trading day after the selected variant is committed | Tracked as it happens |

The locked test is not perfectly blind. I already know roughly what markets did from 2020 to 2026, and that could have influenced these rules. Only the forward period is free of that problem.

## Strategy

At the close of the last trading day of each month, rank the ten ETFs by momentum and hold the top ones. Trade at the close of the next trading day, so no trade uses a price that was unknown when the decision was made.

Every combination of these settings is tested: 4 x 2 x 4 x 2 x 2 x 2 = **256 variants**.

| Setting | Values |
|---|---|
| Lookback | 3, 6, 9, 12 months |
| Skip the most recent month | no, yes |
| Number of ETFs held | 2, 3, 4, 5 |
| Ranking signal | total return; total return divided by daily volatility over the same window |
| Weights | equal; inverse of 63-day volatility |
| Cash filter | off; on (a selected ETF whose total return is not above BIL's over the same window is replaced by BIL) |

No variants will be added after results are seen. If one is, it counts toward the number of trials.

## Benchmark and costs

- **Benchmark:** all ten ETFs in equal weights, rebalanced on the same days at the same cost.
- **Cost:** 0.10% of every dollar bought or sold. Results are also reported at 0%, 0.05%, 0.20% and 0.30%.
- **Prices:** daily closes adjusted for dividends and splits.
- **Not modelled:** taxes, market impact and borrowing. The strategy never borrows or sells short.

## Selection

The *active return* is the variant's daily net return minus the benchmark's. The selected variant is the one with the highest annualised Sharpe ratio of active returns (the information ratio) in the development period.

Active returns are used because all of these ETFs could rise together. A good raw Sharpe ratio might only show that markets went up, not that momentum helped.

## Tests

1. **Deflated Sharpe ratio** ([Bailey and López de Prado](https://papers.ssrn.com/abstract=2460551)) of the selected variant's active returns in the development period, counting all 256 trials. Many variants are near-copies, so 256 overstates the number of independent trials. A second figure adjusts for their average correlation, but the 256 figure decides.
2. **Probability of backtest overfitting** ([Bailey, Borwein, López de Prado and Zhu](https://papers.ssrn.com/abstract=2326253)) across all 256 variants in the development period, with 16 time blocks and the selection rule above.
3. **Locked test**: the selected variant's information ratio from 2020 to 2026, with a 95% interval from a stationary block bootstrap (10,000 samples, average block of 21 trading days, seed 0).

## What counts as success

I will say the evidence supports momentum here only if all three hold:

1. The deflated Sharpe ratio is at least 0.95.
2. The probability of backtest overfitting is below 0.05.
3. The information ratio in the locked test is above zero.

Otherwise the README will say the evidence does not support it. Seven years is short: even a real edge can fail to show, and a lucky one can pass. The interval is reported either way.

Net return, volatility, Sharpe ratio over cash, maximum drawdown and turnover are reported for the strategy and the benchmark in every period.

## Change log

Clarified while building the engine, before running any strategy on real prices. No rule changed.

- "Skip the most recent month" moves only the end of the window. A 12-month lookback with a skip runs from 12 months ago to 1 month ago, often written 12-1.
- Every variant and the benchmark start from cash with the decision made on 30 June 2008, so shorter lookbacks get no head start.

Clarified after the development run, before opening the locked test. No rule changed.

- The selected variant is recorded in `results/development.json`. The commit that adds it starts the forward period, and the locked test ends on the last trading day before that, 24 December 2026, so the two do not overlap.

Clarified on 28 December 2026, after all results were known. No verdict changed.

- When two variants tie for best in the overfitting test, the first one in the list is picked. Before this, rounding noise decided, and the result moved between 67.4% and 67.7%. It is now 67.4%, and `results/` was saved again from freshly downloaded prices. The locked test was not run again.

Added on 30 December 2026, after all results were known. No rule or verdict changed, and none of this decides anything.

- `trial.py` now also works out how hard the deflated Sharpe test was to pass (`strength` in `results/development.json`) and averages the 256 results by setting (`results/by_setting.csv`).
- "Turnover" counts both buys and sells, so replacing the whole portfolio is 2. The label now says so. The figures are the same.
- The development results were saved again from freshly downloaded prices, which moved some figures in the sixth or seventh digit. The locked test result was left as first recorded.

Added later on 30 December 2026, after a review of the code against these rules. No rule or verdict changed.

- Results at the other four trading costs were only in the saved files. The README and the website now show them. `trial.py` also reruns the first two tests at each cost (`luck_tests_by_cost` in `results/development.json`), which decides nothing.
- The live record now reports turnover from the first day. Volatility and the Sharpe ratio wait until it is a year long, because a few weeks of either are mostly noise.
- `locked_test.py` no longer replaces the saved result when it is run again.
- The development results were saved again from freshly downloaded prices, which moved some figures in the sixth or seventh digit. The locked test result was left as first recorded.
