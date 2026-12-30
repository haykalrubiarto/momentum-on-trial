"""Open the locked test once, for the variant selected on the development period."""
import json
from pathlib import Path

import numpy as np

import backtest as bt

START, END = "2020-01-01", "2026-12-24"
RESULT = Path("results/locked_test.json")


def resampled_rows(days, block, rng):
    """Row numbers for one bootstrap sample: runs of consecutive days, each starting at a random day.

    Runs last `block` days on average, which keeps the way nearby days move together. They wrap round at the end.
    """
    rows = np.arange(days)
    opens_run = rng.random(days) < 1 / block
    opens_run[0] = True
    run_opened = np.maximum.accumulate(np.where(opens_run, rows, 0))  # the row where each day's run began
    random_start = rng.integers(days, size=days)[run_opened]
    return (random_start + rows - run_opened) % days


def bootstrap_interval(returns, samples=10_000, block=21, seed=0):
    """95% interval for the annualised Sharpe ratio, from a stationary block bootstrap."""
    rng = np.random.default_rng(seed)
    values = returns.to_numpy()
    ratios = np.empty(samples)
    for i in range(samples):
        sample = values[resampled_rows(len(values), block, rng)]
        ratios[i] = sample.mean() / sample.std(ddof=1)
    return (np.quantile(ratios, [0.025, 0.975]) * bt.DAYS**0.5).tolist()


def evaluate(prices, variant, start):
    """Compare the variant with the benchmark from `start` on. Both are already invested by then."""
    targets = {"selected": bt.momentum_weights(prices, **variant), "benchmark": bt.equal_weights(prices)}
    returns, report = {}, {}
    cash = prices[bt.CASH].pct_change().loc[start:]
    for name, target in targets.items():
        daily, traded = bt.run(prices, target)
        returns[name] = daily.loc[start:]
        report[name] = bt.summary(returns[name], cash) | {"yearly_turnover": traded.loc[start:].sum() / len(cash) * bt.DAYS}
    active = returns["selected"] - returns["benchmark"]
    return {
        "period": [str(active.index[0].date()), str(active.index[-1].date())],
        "selected_variant": variant,
        **report,
        "information_ratio": bt.sharpe(active),
        "information_ratio_95_interval": bootstrap_interval(active),
        "information_ratio_by_cost": bt.ratio_by_cost(prices, targets["selected"], targets["benchmark"], start),
    }


def save_once(text, path=RESULT):
    """The test is opened once, so a result that is already saved is never replaced."""
    if path.exists():
        return f"This is a replay. {path} keeps the result recorded when the test was first opened."
    path.write_text(text + "\n")
    return f"Saved {path}"


if __name__ == "__main__":
    variant = json.loads(Path("results/development.json").read_text())["selected_variant"]
    text = json.dumps(evaluate(bt.load_prices(END), variant, START), indent=2)
    print(text)
    print(save_once(text))
