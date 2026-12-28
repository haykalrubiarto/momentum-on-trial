# Momentum on trial

[![Tests](https://github.com/haykalrubiarto/momentum-on-trial/actions/workflows/tests.yml/badge.svg)](https://github.com/haykalrubiarto/momentum-on-trial/actions/workflows/tests.yml)
[![Live record](https://github.com/haykalrubiarto/momentum-on-trial/actions/workflows/live.yml/badge.svg)](LIVE.md)

A Python backtester that tries to prove its own strategy wrong.

**[Interactive site](https://haykalrubiarto.github.io/momentum-on-trial/)** · **[Rules set in advance](PROTOCOL.md)** · **[Live record](LIVE.md)**

Test 256 versions of a momentum strategy and one of them will look good by luck alone. This project measures how much of the winner's performance is luck, checks the winner on seven years of data that were locked in advance, and keeps following it as new prices arrive.

**Verdict: the evidence does not support momentum here.** The best variant failed all three tests that were set before anything was run.

![Histogram of the information ratios of 256 momentum variants. Most are below zero. The best reached 0.17, against 0.40 expected from luck alone, and fell to -0.02 in 2020-2026.](results/verdict.png)

## Explore it

On the [interactive site](https://haykalrubiarto.github.io/momentum-on-trial/) you can build any of the 256 strategies, see where it lands among the others, and rerun the luck and overfitting tests.

[![Changing a strategy's settings on the site redraws its growth and its figures against equal weight.](images/website.gif)](https://haykalrubiarto.github.io/momentum-on-trial/)

## The three tests

| Test | Needed | Result |
|---|---|---|
| Deflated Sharpe ratio, 2008-2019 | at least 0.95 | 0.22 |
| Probability of backtest overfitting, 2008-2019 | below 5% | 67% |
| Information ratio on locked data, 2020-2026 | above 0 | -0.02 |

The information ratio is the return over the benchmark per unit of risk taken to get it. The benchmark holds the same ten ETFs in equal weights.

- **Luck sets a high bar.** With no skill at all, the best of 256 tries would be expected to reach an information ratio of about 0.40. The winner reached 0.17, and only 44 of the 256 variants beat the benchmark at all.
- **Picking the best variant did not carry over.** When the 2008-2019 data was split in half many different ways, the best variant on one half was usually below average on the other.

## What a normal backtest would have shown

After trading costs of 0.10%:

| | Winner, 2008-2019 | Equal weight, 2008-2019 | Winner, 2020-2026 | Equal weight, 2020-2026 |
|---|---|---|---|---|
| Annual return | 7.6% | 5.7% | 6.5% | 6.9% |
| Volatility | 12.0% | 12.5% | 13.8% | 11.9% |
| Sharpe ratio over cash | 0.63 | 0.47 | 0.32 | 0.38 |
| Maximum drawdown | -19.2% | -33.5% | -20.7% | -22.2% |
| Yearly turnover | 3.5x | 0.5x | 3.4x | 0.3x |

The first two columns alone would have looked like a success. The winner holds the five ETFs with the strongest 12-month return, skipping the latest month.

## How the test was kept honest

The commit history shows the order:

1. [Set the rules](https://github.com/haykalrubiarto/momentum-on-trial/commit/0628da3): the assets, the 256 variants, the costs, the tests and the pass marks, before any strategy was run.
2. [Build the engine](https://github.com/haykalrubiarto/momentum-on-trial/commit/e1d6289) and [the overfitting tests](https://github.com/haykalrubiarto/momentum-on-trial/commit/1f107c8), before running either on real prices.
3. [Record the winner](https://github.com/haykalrubiarto/momentum-on-trial/commit/1e0427e) on 2008-2019.
4. [Add the locked test](https://github.com/haykalrubiarto/momentum-on-trial/commit/67eeb0e), then [open it once](https://github.com/haykalrubiarto/momentum-on-trial/commit/42a92d5), for that one variant.
5. Follow the winner on new prices in the [live record](LIVE.md), which updates itself every week.

## Limitations

- **Seven years is short.** The 95% interval for the locked test runs from -0.59 to 0.58, so it cannot rule out a modest edge or a modest loss. The verdict means "not shown", not "proven useless".
- **The locked data was not perfectly blind.** I knew roughly what markets did after 2020 when I wrote the rules. Only the live record is free of that.
- **The ETFs were chosen today,** which favours funds that survived. The benchmark holds the same funds, so this affects both sides.
- **The result covers ten asset-class ETFs,** traded monthly and never sold short. It says nothing about momentum in single stocks.
- **Taxes and market impact are ignored.** The prices come from one free source, Yahoo Finance.

## Run it yourself

Needs Python 3.12 or newer.

```
pip install -r requirements.txt
python fetch_data.py    # download and check prices
python -m pytest        # run the tests
python trial.py         # 256 variants, 2008-2019
python locked_test.py   # the winner, 2020-2026
python chart.py         # the chart above
python site_data.py     # the numbers behind the website
```

Yahoo revises its adjusted prices slightly over time, so your figures may differ in the last digits. The prices are not stored here because they are not mine to redistribute.

| File | What it does |
|---|---|
| `backtest.py` | Momentum signals, benchmark, trading costs |
| `trial.py` | Selection and the two overfitting tests |
| `locked_test.py` | The one-time test, with a bootstrap interval |
| `forward.py` | The live record |
| `tests/` | 32 tests, run on every push |
| `index.html`, `site/` | The interactive website, with its data written by `site_data.py` |
| `results/` | Every figure quoted above |

## How the code is checked

The tests check, among other things, that scrambling future prices changes none of the 256 variants' earlier decisions, that the engine matches a separate day-by-day simulation, and that the deflated Sharpe ratio reproduces the example in the original paper.

## References

- Bailey and López de Prado, [The Deflated Sharpe Ratio](https://papers.ssrn.com/abstract=2460551)
- Bailey, Borwein, López de Prado and Zhu, [The Probability of Backtest Overfitting](https://papers.ssrn.com/abstract=2326253)
