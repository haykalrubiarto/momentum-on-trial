"""Open the locked test once, for the variant selected on the development period."""
import json
from pathlib import Path

import numpy as np

import backtest as bt
from trial import COSTS, FIRST_DECISION

START, END = "2020-01-01", "2026-12-24"


def bootstrap_interval(returns, samples=10_000, block=21, seed=0):
    """95% interval for the annualised Sharpe ratio, from a stationary block bootstrap."""
    rng = np.random.default_rng(seed)
    values = returns.to_numpy()
    days = np.arange(len(values))
    ratios = np.empty(samples)
    for i in range(samples):
        new_block = rng.random(len(values)) < 1 / block
        new_block[0] = True
        opened = np.maximum.accumulate(np.where(new_block, days, 0))
        sample = values[(rng.integers(len(values), size=len(values))[opened] + days - opened) % len(values)]
        ratios[i] = sample.mean() / sample.std(ddof=1)
    return (np.quantile(ratios, [0.025, 0.975]) * bt.DAYS**0.5).tolist()


def evaluate(prices, variant, start):
    """Compare the variant with the benchmark from `start` on. Both are already invested by then."""
    targets = {"selected": bt.momentum_weights(prices, **variant), "benchmark": bt.equal_weights(prices)}
    returns, report = {}, {}
    cash = prices[bt.CASH].pct_change().loc[start:]
    for name, target in targets.items():
        daily, traded = bt.run(prices, target.loc[FIRST_DECISION:])
        returns[name] = daily.loc[start:]
        report[name] = bt.summary(returns[name], cash, cash) | {"yearly_turnover": traded.loc[start:].sum() / len(cash) * bt.DAYS}
        del report[name]["information_ratio"]  # that was against cash; the real one is below
    active = returns["selected"] - returns["benchmark"]
    by_cost = {}
    for cost in COSTS:
        chosen, base = (bt.run(prices, t.loc[FIRST_DECISION:], cost)[0].loc[start:] for t in targets.values())
        by_cost[f"{cost:.2%}"] = bt.sharpe(chosen - base)
    return {
        "period": [str(active.index[0].date()), str(active.index[-1].date())],
        "selected_variant": variant,
        **report,
        "information_ratio": bt.sharpe(active),
        "information_ratio_95_interval": bootstrap_interval(active),
        "information_ratio_by_cost": by_cost,
    }


if __name__ == "__main__":
    variant = json.loads(Path("results/development.json").read_text())["selected_variant"]
    text = json.dumps(evaluate(bt.load_prices(END), variant, START), indent=2)
    Path("results/locked_test.json").write_text(text + "\n")
    print(text)
