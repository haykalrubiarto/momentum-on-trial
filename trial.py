"""Run all 256 variants on the development period, select one, and measure how much of its edge is luck."""
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

import backtest as bt

COSTS = (0, 0.0005, 0.001, 0.002, 0.003)
NORMAL = NormalDist()
EULER = 0.5772156649015329


def expected_best_sharpe(trial_sharpes, trials):
    """The best Sharpe ratio that this many skill-free trials would be expected to produce."""
    spread = np.std(trial_sharpes, ddof=1)
    return spread * ((1 - EULER) * NORMAL.inv_cdf(1 - 1 / trials) + EULER * NORMAL.inv_cdf(1 - 1 / (trials * np.e)))


def deflated_sharpe(sharpe, hurdle, days, skew, kurtosis):
    """Probability that the true Sharpe ratio is above the hurdle. Sharpe ratios are per day, not annualised."""
    error = (1 - skew * sharpe + (kurtosis - 1) / 4 * sharpe**2) ** 0.5
    return NORMAL.cdf((sharpe - hurdle) * (days - 1) ** 0.5 / error)


def ranks_on_other_half(returns, blocks=16):
    """For every split of the time blocks into halves, how the best variant on one half ranks on the other (1 is the worst)."""
    parts = np.array_split(returns.to_numpy(), blocks)
    counts = np.array([len(p) for p in parts])
    sums = np.array([p.sum(axis=0) for p in parts])
    squares = np.array([(p**2).sum(axis=0) for p in parts])
    halves = list(combinations(range(blocks), blocks // 2))
    picks = np.zeros((len(halves), blocks))
    np.put_along_axis(picks, np.array(halves), 1, axis=1)

    def sharpes(chosen):
        n = (chosen @ counts)[:, None]
        mean = chosen @ sums / n
        # rounded so that ties are real ties: the first variant wins, and float noise decides no rank
        return (mean / np.sqrt(chosen @ squares / n - mean**2)).round(10)

    winners = sharpes(picks).argmax(axis=1)
    other_half = sharpes(1 - picks)
    winning_scores = np.take_along_axis(other_half, winners[:, None], axis=1)
    return (other_half < winning_scores).sum(axis=1) + 1


def overfitting_probability(returns, blocks=16):
    """How often the best variant on one half of the time blocks lands in the bottom half on the other half."""
    return float((ranks_on_other_half(returns, blocks) / (returns.shape[1] + 1) <= 0.5).mean())


def active_statistics(active, selected):
    """Both tests from the protocol, on daily returns over the benchmark (one column per variant)."""
    per_day = active.mean() / active.std()
    best = active[selected]
    trials = active.shape[1]
    correlation = active.corr().to_numpy()[np.triu_indices(trials, 1)].mean()
    independent = correlation + (1 - correlation) * trials
    shape = dict(days=len(best), skew=best.skew(), kurtosis=best.kurt() + 3)
    return {
        "best_information_ratio": per_day[selected] * bt.DAYS**0.5,
        "best_expected_from_luck": expected_best_sharpe(per_day, trials) * bt.DAYS**0.5,
        "deflated_sharpe": deflated_sharpe(per_day[selected], expected_best_sharpe(per_day, trials), **shape),
        "average_correlation": correlation,
        "independent_trials": independent,
        "deflated_sharpe_independent_trials": deflated_sharpe(per_day[selected], expected_best_sharpe(per_day, independent), **shape),
        "overfitting_probability": overfitting_probability(active),
    }


def run_variant(variant):
    prices = bt.load_prices()
    return bt.run(prices, bt.momentum_weights(prices, **variant))


def run_variants():
    with ProcessPoolExecutor() as pool:
        return list(pool.map(run_variant, bt.VARIANTS, chunksize=8))


def main():
    prices = bt.load_prices()
    benchmark_targets = bt.equal_weights(prices)
    benchmark, benchmark_traded = bt.run(prices, benchmark_targets)
    cash = prices[bt.CASH].pct_change().loc[benchmark.index]
    runs = run_variants()
    active = pd.DataFrame({i: returns - benchmark for i, (returns, _) in enumerate(runs)})

    years = len(benchmark) / bt.DAYS
    table = pd.DataFrame(
        [v | bt.summary(r, benchmark, cash) | {"yearly_turnover": traded.sum() / years} for v, (r, traded) in zip(bt.VARIANTS, runs)]
    )
    selected = int(table["information_ratio"].idxmax())
    held_even = bt.summary(benchmark, cash, cash) | {"yearly_turnover": benchmark_traded.sum() / years}
    del held_even["information_ratio"]  # the benchmark has no ratio against itself
    selected_targets = bt.momentum_weights(prices, **bt.VARIANTS[selected])
    by_cost = {}
    for cost in COSTS:
        base, _ = bt.run(prices, benchmark_targets, cost)
        by_cost[f"{cost:.2%}"] = bt.sharpe(bt.run(prices, selected_targets, cost)[0] - base)

    report = {
        "period": [str(benchmark.index[0].date()), str(benchmark.index[-1].date())],
        "selected_variant": bt.VARIANTS[selected],
        "selected": table.loc[selected].drop(list(bt.VARIANTS[0])).to_dict(),
        "benchmark": held_even,
        "variants_beating_benchmark": int((table["information_ratio"] > 0).sum()),
        "tests": active_statistics(active, selected),
        "selected_information_ratio_by_cost": by_cost,
    }
    Path("results").mkdir(exist_ok=True)
    table.to_csv("results/development_variants.csv", index_label="variant", float_format="%.6f")
    text = json.dumps(report, indent=2, default=float)
    Path("results/development.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
