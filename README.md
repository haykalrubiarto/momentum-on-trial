# Momentum on trial

[![Tests](https://github.com/haykalrubiarto/momentum-on-trial/actions/workflows/tests.yml/badge.svg)](https://github.com/haykalrubiarto/momentum-on-trial/actions/workflows/tests.yml)

This Python project tests 256 versions of a momentum strategy on ten ETFs. It asks whether buying what has gone up most beats holding all ten equally, after trading costs and after allowing for how many versions I tried.

**It didn't.** The best version looked good on 2008 to 2019: a 7.6% yearly return against 5.7% for holding everything. But trying 256 versions with no skill at all would be expected to turn up a better one by luck, and on 2020 to 2026, which I had kept out of the search, it fell slightly behind.

![Histogram of 256 momentum strategies by information ratio. Most are below zero. The best reached 0.17, against 0.40 expected from luck alone, and the same strategy got -0.02 in 2020 to 2026.](results/verdict.png)

[Website](https://haykalrubiarto.github.io/momentum-on-trial/) · [The rules I set first](PROTOCOL.md) · [How the winner is doing now](LIVE.md) · [What I got wrong](LESSONS.md)

## Results

The information ratio is the yearly return above the equal-weight portfolio, divided by how much that gap swings around. Zero means no better than holding all ten ETFs.

| Test | In plain words | Needed | Result |
|---|---|---|---|
| Deflated Sharpe ratio, 2008-2019 | How sure can I be that the winner beats the best of 256 lucky guesses? | at least 0.95 | 0.22 |
| Probability of backtest overfitting, 2008-2019 | How often does the best strategy on half the data land in the bottom half on the rest? | below 5% | 67% |
| Information ratio, 2020-2026 | Did the winner beat equal weight on data it wasn't picked on? | above 0 | -0.02 |

An ordinary backtest would have shown only the first two columns here:

| After costs of 0.10% of every dollar traded | Winner, 2008-2019 | Equal weight, 2008-2019 | Winner, 2020-2026 | Equal weight, 2020-2026 |
|---|---|---|---|---|
| Annual return | 7.6% | 5.7% | 6.5% | 6.9% |
| Volatility | 12.0% | 12.5% | 13.8% | 11.9% |
| Sharpe ratio over cash | 0.63 | 0.47 | 0.32 | 0.38 |
| Maximum drawdown | -19.2% | -33.5% | -20.7% | -22.2% |
| Yearly turnover, buys plus sells | 3.5x | 0.5x | 3.4x | 0.3x |

The size of the trading cost decides which side of zero the 2020 to 2026 result falls on. I set 0.10% before running anything:

| Cost of every dollar traded | Winner's information ratio, 2008-2019 | 2020-2026 |
|---|---|---|
| 0.00% | 0.197 | 0.029 |
| 0.05% | 0.182 | 0.005 |
| 0.10%, the one that counts | 0.167 | -0.019 |
| 0.20% | 0.136 | -0.068 |
| 0.30% | 0.105 | -0.116 |

So with trading at 0.05% or cheaper, the winner would have passed the third test, barely. The first two tests fail at all five costs, even if each cost gets to pick its own winner: the deflated Sharpe ratio never gets above 0.28, and the overfitting probability never drops below 61%.

The winner holds the five ETFs with the strongest 12-month return, skipping the latest month.

Only 44 of the 256 versions beat equal weight in 2008-2019. The number of ETFs held made the biggest difference:

| ETFs held | Average information ratio | Share that beat equal weight |
|---|---|---|
| 2 | -0.28 | 0% |
| 3 | -0.15 | 11% |
| 4 | -0.08 | 28% |
| 5 | -0.05 | 30% |

I made this table after seeing the results, so it describes what happened and doesn't test anything. The other settings are in [`results/by_setting.csv`](results/by_setting.csv).

## Try it

On the [website](https://haykalrubiarto.github.io/momentum-on-trial/) you can build any of the 256 strategies, see where it ranks, and rerun the luck tests.

[![Changing a strategy's settings on the website redraws its growth and its results against equal weight.](images/website.gif)](https://haykalrubiarto.github.io/momentum-on-trial/)

## Method, and why

At the end of each month, every strategy ranks the ten ETFs by past return and buys the top few at the next day's close. The delay means no trade uses a price it couldn't have known. The 256 versions come from changing how far back to look, whether to skip the latest month, how many ETFs to hold, how to rank and weight them, and whether to move to cash.

- Equal weight is the benchmark because all ten ETFs could rise together. Beating cash would only show that markets went up.
- The luck tests count all 256 tries because the best of many strategies looks good even if none of them works.
- I split off 2020 to 2026 and ran only the winner on it, so the search couldn't adapt to those years.
- The rules and pass marks went in first. The commits show the [rules](https://github.com/haykalrubiarto/momentum-on-trial/commit/0628da3), then the [winner](https://github.com/haykalrubiarto/momentum-on-trial/commit/1e0427e), then the [2020-2026 result](https://github.com/haykalrubiarto/momentum-on-trial/commit/42a92d5). All three were made within 16 minutes, so they show the order I published things in. They can't prove I hadn't looked at anything beforehand.
- New prices settle what the past can't. A GitHub Action follows the winner on paper every week, starting 28 December 2026, and past days are never rewritten.

## Limitations

- The first test was very hard to pass. The winner needed an information ratio of 0.89 over 2008-2019. A strategy with a true ratio of 0.5 would be good, and I estimate it would pass less than 10% of the time. So failing doesn't show that momentum has no edge. The winner is unconvincing on a gentler test too: ignoring the other 255 tries, the chance that its true ratio is above zero is 71%, short of the usual 95%.
- Seven years is short. The 95% interval for the 2020-2026 ratio runs from -0.59 to 0.58, which leaves room for a modest gain or a modest loss.
- I already knew roughly what markets did after 2020 when I wrote the rules. Only the live record avoids that.
- I picked the ETFs in 2026, which favours funds that survived. The benchmark holds the same funds, so both sides get that help.
- This covers ten asset-class ETFs, traded monthly and never sold short. It says nothing about momentum in single stocks.
- Taxes and market impact are left out.

## Run it

You need Python 3.12 or newer. Check with `python3 --version`.

```
git clone https://github.com/haykalrubiarto/momentum-on-trial.git
cd momentum-on-trial
python3 -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -r requirements.txt

python fetch_data.py     # download and check prices, needed before the rest
python trial.py          # run all 256 strategies on 2008-2019
python locked_test.py    # replay the winner on 2020-2026, without replacing the saved result
python chart.py          # draw the chart above
python site_data.py      # write the numbers behind the website
python -m pytest         # run the tests
```

`forward.py` updates the live record. GitHub runs it every Saturday, so you don't need to.

Prices are daily closes from Yahoo Finance, adjusted for dividends and splits. `fetch_data.py` stops if it finds missing prices, long gaps or impossible jumps. The prices aren't in this repo because they aren't mine to share, and Yahoo revises them slightly, so your last digits may differ.

| File | What it does |
|---|---|
| `backtest.py` | Ranks the ETFs, trades them and charges the costs |
| `trial.py` | Picks the winner and runs the two luck tests |
| `locked_test.py` | Runs the winner on 2020-2026, with the 95% interval |
| `fetch_data.py`, `forward.py`, `chart.py`, `site_data.py` | Prices, live record, chart and website data |
| `index.html`, `site/` | The website |

The [tests](tests) scramble future prices to check that none of the 256 strategies can see them, compare the backtest with a slower day-by-day version, and check the deflated Sharpe ratio against the example in the original paper. One test fails if a number in the results tables above stops matching `results/`.

## References

- Bailey and López de Prado, [The Deflated Sharpe Ratio](https://papers.ssrn.com/abstract=2460551)
- Bailey, Borwein, López de Prado and Zhu, [The Probability of Backtest Overfitting](https://papers.ssrn.com/abstract=2326253)
