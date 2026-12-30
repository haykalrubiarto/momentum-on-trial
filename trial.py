"""Run all 256 variants on the development period, select one, and measure how much of its edge is luck."""
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

import backtest as bt

NORMAL = NormalDist()
EULER = 0.5772156649015329
PASS_MARK = 0.95  # the deflated Sharpe ratio must reach this, from the protocol
OVERFITTING_LIMIT = 0.05  # the overfitting probability must stay below this, also from the protocol


def expected_best_sharpe(trial_sharpes, trials):
    """The best Sharpe ratio that this many skill-free trials would be expected to produce.

    This is the estimate in Bailey and Lopez de Prado (2014) for the average highest of many draws from a bell curve.
    """
    spread = np.std(trial_sharpes, ddof=1)
    # One draw in `trials` lands above the first level, and one in 2.718 times as many lands above the second.
    # The average highest draw lies between them, and for many trials Euler's constant says how far along.
    one_in_n = NORMAL.inv_cdf(1 - 1 / trials)
    one_in_more = NORMAL.inv_cdf(1 - 1 / (trials * np.e))
    return spread * ((1 - EULER) * one_in_n + EULER * one_in_more)


def deflated_sharpe(sharpe, hurdle, days, skew, kurtosis):
    """Probability that the true Sharpe ratio is above the hurdle. Sharpe ratios are per day, not annualised."""
    error = (1 - skew * sharpe + (kurtosis - 1) / 4 * sharpe**2) ** 0.5
    return NORMAL.cdf((sharpe - hurdle) * (days - 1) ** 0.5 / error)


def how_hard_to_pass(sharpe, hurdle, days, skew, kurtosis):
    """How hard the deflated Sharpe test was to pass. Added after the results were known, and decides nothing."""
    per_year = bt.DAYS**0.5
    for needed in np.arange(0, 10, 0.01):
        if deflated_sharpe(needed / per_year, hurdle, days, skew, kurtosis) >= PASS_MARK:
            break
    # A measured yearly ratio misses the true one by about 1 / sqrt(years). The hurdle is taken as fixed.
    years = days / bt.DAYS
    return {
        "information_ratio_needed_to_pass": needed,
        "chance_of_passing_by_true_ratio": {str(true): NORMAL.cdf((true - needed) * years**0.5) for true in (0.25, 0.5, 0.75, 1.0)},
        "probability_true_ratio_above_zero": deflated_sharpe(sharpe, 0, days, skew, kurtosis),  # as if only one variant was tried
    }


def half_sharpes(in_half, days, sums, squares):
    """Sharpe ratio of every variant (columns) on every half (rows), from each block's totals."""
    n = (in_half @ days)[:, None]
    mean = in_half @ sums / n
    variance = in_half @ squares / n - mean**2
    # Rounded so that ties are real ties: the first variant wins, and float noise decides no rank.
    return (mean / np.sqrt(variance)).round(10)


def ranks_on_other_half(returns, blocks=16):
    """Split the time blocks into two halves in every possible way. Pick the best variant on one half
    and return its rank on the other, where 1 is the worst.
    """
    # Each block is reduced to three totals, so a half's Sharpe ratio comes from adding up its blocks.
    parts = np.array_split(returns.to_numpy(), blocks)
    days = np.array([len(part) for part in parts])
    sums = np.array([part.sum(axis=0) for part in parts])
    squares = np.array([(part**2).sum(axis=0) for part in parts])

    halves = list(combinations(range(blocks), blocks // 2))
    in_half = np.zeros((len(halves), blocks))  # one row per split, with a 1 for each block in the first half
    for row, half in enumerate(halves):
        in_half[row, list(half)] = 1

    first_half = half_sharpes(in_half, days, sums, squares)
    other_half = half_sharpes(1 - in_half, days, sums, squares)
    winners = first_half.argmax(axis=1)
    winning_scores = other_half[np.arange(len(halves)), winners]
    beaten = (other_half < winning_scores[:, None]).sum(axis=1)
    return beaten + 1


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
    hurdle = expected_best_sharpe(per_day, trials)
    looser_hurdle = expected_best_sharpe(per_day, independent)
    return {
        "best_information_ratio": per_day[selected] * bt.DAYS**0.5,
        "best_expected_from_luck": hurdle * bt.DAYS**0.5,
        "deflated_sharpe": deflated_sharpe(per_day[selected], hurdle, **shape),
        "average_correlation": correlation,
        "independent_trials": independent,
        "deflated_sharpe_independent_trials": deflated_sharpe(per_day[selected], looser_hurdle, **shape),
        "overfitting_probability": overfitting_probability(active),
        "strength": how_hard_to_pass(per_day[selected], hurdle, **shape),
    }


def results_table(runs, benchmark, cash):
    """One row per variant: its settings, then its results over the whole period."""
    years = len(benchmark) / bt.DAYS
    rows = []
    for variant, (returns, traded) in zip(bt.VARIANTS, runs):
        against_benchmark = {"information_ratio": bt.sharpe(returns - benchmark)}
        rows.append(variant | bt.summary(returns, cash) | against_benchmark | {"yearly_turnover": traded.sum() / years})
    return pd.DataFrame(rows)


def averages_by_setting(table):
    """Average the variants that share each setting, to see which choices helped. A look back, not a test."""
    rows = []
    for setting, values in bt.SETTINGS.items():
        for value in values:
            ratios = table.loc[table[setting] == value, "information_ratio"]
            rows.append({"setting": setting, "value": value, "average_information_ratio": ratios.mean(), "beat_benchmark": (ratios > 0).mean()})
    return pd.DataFrame(rows)


def luck_tests_by_cost(prices, benchmark_targets, runs):
    """Both luck tests again at every trading cost, letting each cost pick its own best variant. Decides nothing."""
    results = {}
    for cost, variant_runs in runs.items():
        benchmark, _ = bt.run(prices, benchmark_targets, cost)
        active = pd.DataFrame({i: returns - benchmark for i, (returns, _) in enumerate(variant_runs)})
        figures = active_statistics(active, (active.mean() / active.std()).idxmax())
        results[f"{cost:.2%}"] = {name: figures[name] for name in ("deflated_sharpe", "overfitting_probability")}
    return results


def run_variant(variant):
    """The variant's returns and trades at every trading cost, in the order of bt.COSTS."""
    prices = bt.load_prices()
    targets = bt.momentum_weights(prices, **variant)
    return [bt.run(prices, targets, cost) for cost in bt.COSTS]


def run_variants():
    """For each trading cost, the runs of all 256 variants."""
    with ProcessPoolExecutor() as pool:
        by_variant = list(pool.map(run_variant, bt.VARIANTS, chunksize=8))
    return dict(zip(bt.COSTS, zip(*by_variant)))


def main():
    prices = bt.load_prices()
    benchmark_targets = bt.equal_weights(prices)
    benchmark, benchmark_traded = bt.run(prices, benchmark_targets)
    cash = prices[bt.CASH].pct_change().loc[benchmark.index]
    runs_by_cost = run_variants()
    runs = runs_by_cost[bt.COST]
    active = pd.DataFrame({i: returns - benchmark for i, (returns, _) in enumerate(runs)})

    years = len(benchmark) / bt.DAYS
    table = results_table(runs, benchmark, cash)
    selected = int(table["information_ratio"].idxmax())
    selected_targets = bt.momentum_weights(prices, **bt.VARIANTS[selected])

    report = {
        "period": [str(benchmark.index[0].date()), str(benchmark.index[-1].date())],
        "selected_variant": bt.VARIANTS[selected],
        "selected": table.loc[selected].drop(list(bt.VARIANTS[0])).to_dict(),
        "benchmark": bt.summary(benchmark, cash) | {"yearly_turnover": benchmark_traded.sum() / years},
        "variants_beating_benchmark": int((table["information_ratio"] > 0).sum()),
        "tests": active_statistics(active, selected),
        "selected_information_ratio_by_cost": bt.ratio_by_cost(prices, selected_targets, benchmark_targets),
        "luck_tests_by_cost": luck_tests_by_cost(prices, benchmark_targets, runs_by_cost),
    }
    Path("results").mkdir(exist_ok=True)
    table.to_csv("results/development_variants.csv", index_label="variant", float_format="%.6f")
    averages_by_setting(table).to_csv("results/by_setting.csv", index=False, float_format="%.3f")
    text = json.dumps(report, indent=2, default=float)
    Path("results/development.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
