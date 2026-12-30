"""Write site/data.js, the numbers behind the website. Only the selected variant is run past 2019."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import backtest as bt
from locked_test import END
from trial import OVERFITTING_LIMIT, PASS_MARK, ranks_on_other_half, run_variants

BLOCKS = 16
GROUP = 8  # neighbouring ranks drawn as one bar


def month_ends(returns):
    """Growth of 1 at each month end, in thousandths, starting from the 1 invested."""
    growth = (1 + returns).cumprod()
    return [1000] + (growth.groupby(growth.index.to_period("M")).last() * 1000).round().astype(int).tolist()


def block_sums(active):
    """Per time block: first day, number of days, and each variant's sum and sum of squares of active returns."""
    parts = np.array_split(active.to_numpy(), BLOCKS)
    starts = np.cumsum([0] + [len(p) for p in parts[:-1]])
    return {
        "starts": [str(active.index[i].date()) for i in starts],
        "days": [len(p) for p in parts],
        "sums": [[float(f"{x:.8g}") for x in p.sum(axis=0)] for p in parts],
        "squares": [[float(f"{x:.8g}") for x in (p**2).sum(axis=0)] for p in parts],
    }


def main():
    prices = bt.load_prices()
    benchmark, _ = bt.run(prices, bt.equal_weights(prices))
    runs = [returns for returns, _ in run_variants()[bt.COST]]
    active = pd.DataFrame({i: r - benchmark for i, r in enumerate(runs)})

    development = json.loads(Path("results/development.json").read_text())
    selected = development["selected_variant"]
    later = bt.load_prices(END)
    data = {
        "variants": pd.read_csv("results/development_variants.csv").drop(columns="variant").to_dict("records"),
        "growth": [month_ends(r) for r in runs],
        "selected_growth": month_ends(bt.run(later, bt.momentum_weights(later, **selected))[0]),
        "benchmark_growth": month_ends(bt.run(later, bt.equal_weights(later))[0]),
        "blocks": block_sums(active),
        # splits per group of ranks on the other half, best ranks first
        "rank_groups": np.bincount((len(runs) - ranks_on_other_half(active, BLOCKS)) // GROUP, minlength=len(runs) // GROUP).tolist(),
        "pass_marks": {"deflated_sharpe": PASS_MARK, "overfitting_probability": OVERFITTING_LIMIT},
        "development": development,
        "locked": json.loads(Path("results/locked_test.json").read_text()),
    }
    Path("site").mkdir(exist_ok=True)
    Path("site/data.js").write_text("const DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    main()
