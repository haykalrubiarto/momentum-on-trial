import numpy as np
import pandas as pd
import pytest

import trial


def test_deflated_sharpe_matches_the_published_example():
    # Bailey and Lopez de Prado (2014): annual Sharpe 2.5, 100 trials with variance 0.5, 1,250 days, skew -3, kurtosis 10
    sharpes = np.array([-1.0, 1.0] * 50)
    sharpes *= (0.5 / 250 / sharpes.var(ddof=1)) ** 0.5
    hurdle = trial.expected_best_sharpe(sharpes, 100)
    assert hurdle == pytest.approx(0.1132, abs=1e-4)
    assert trial.deflated_sharpe(2.5 / 250**0.5, hurdle, 1250, -3, 10) == pytest.approx(0.9004, abs=1e-4)


def noise(seed, days=800, variants=20):
    return pd.DataFrame(np.random.default_rng(seed).normal(0, 0.01, (days, variants)))


def test_overfitting_probability_separates_luck_from_skill():
    assert 0.35 < np.mean([trial.overfitting_probability(noise(s), blocks=8) for s in range(60)]) < 0.65
    skilled = noise(0)
    skilled[3] += 0.004
    assert trial.overfitting_probability(skilled) == 0


def test_overfitting_probability_matches_a_plain_loop():
    returns = noise(5, days=101, variants=7)
    parts, bad = np.array_split(np.arange(101), 4), []
    for half in trial.combinations(range(4), 2):
        inside = np.concatenate([parts[i] for i in half])
        a, b = returns.loc[inside], returns.drop(inside)
        outside = (b.mean() / b.std()).rank()
        bad.append(outside[(a.mean() / a.std()).idxmax()] / 8 <= 0.5)
    assert trial.overfitting_probability(returns, blocks=4) == np.mean(bad)


def test_overfitting_probability_ignores_float_noise_in_ties():
    first = np.random.default_rng(6).normal(0, 0.01, (400, 6))
    returns = np.hstack([first, first])
    returns[200:, 6:] += np.random.default_rng(7).normal(0, 0.01, (200, 6))  # copies that only part ways in the second half
    noisy = returns * (1 + np.random.default_rng(8).normal(0, 1e-15, returns.shape))
    assert trial.overfitting_probability(pd.DataFrame(returns), 4) == trial.overfitting_probability(pd.DataFrame(noisy), 4)


def test_deflated_sharpe_rejects_the_luckiest_of_many():
    passed = 0
    for seed in range(40):
        active = noise(seed, days=1000, variants=50)
        best = (active.mean() / active.std()).idxmax()
        per_day = active.mean() / active.std()
        hurdle = trial.expected_best_sharpe(per_day, 50)
        passed += trial.deflated_sharpe(per_day[best], hurdle, 1000, active[best].skew(), active[best].kurt() + 3) >= 0.95
    assert passed <= 4


def test_active_statistics_by_hand():
    rng = np.random.default_rng(9)
    a, b = rng.standard_t(4, (2, 2000)) * 0.01
    a, b = a - a.mean(), b - b.mean()
    b -= a * (a @ b) / (a @ a)  # now a and b have no correlation at all
    active = pd.DataFrame({0: a + 0.004, 1: 2 * a + 0.004, 2: b - 0.0025, 3: 2 * b - 0.005})
    figures = trial.active_statistics(active, 0)
    # Of the 6 pairs, two are perfect copies: average correlation 1/3, so 1/3 + 2/3 * 4 = 3 independent trials.
    assert figures["average_correlation"] == pytest.approx(1 / 3)
    assert figures["independent_trials"] == pytest.approx(3)
    best = active[0]
    away = (best - best.mean()) / best.std(ddof=0)
    per_day = active.mean() / active.std()
    hurdle = trial.expected_best_sharpe(per_day, 4)
    by_hand = trial.deflated_sharpe(per_day[0], hurdle, 2000, (away**3).mean(), (away**4).mean())
    assert 0.5 < by_hand < 0.95
    assert figures["deflated_sharpe"] == pytest.approx(by_hand, abs=1e-4)


def test_how_hard_to_pass_matches_simulated_strategies():
    days, hurdle = 2520, 0.4 / 252**0.5
    figures = trial.how_hard_to_pass(0.02, hurdle, days, 0, 3)
    needed = figures["information_ratio_needed_to_pass"]
    assert trial.deflated_sharpe(needed / 252**0.5, hurdle, days, 0, 3) >= 0.95
    assert trial.deflated_sharpe((needed - 0.01) / 252**0.5, hurdle, days, 0, 3) < 0.95
    # Give 4,000 made-up strategies a true yearly ratio of 0.5 and count how many reach the needed ratio.
    returns = np.random.default_rng(10).normal(0.5 / 252**0.5, 1, (4000, days))
    measured = returns.mean(axis=1) / returns.std(axis=1, ddof=1) * 252**0.5
    assert figures["chance_of_passing_by_true_ratio"]["0.5"] == pytest.approx((measured >= needed).mean(), abs=0.02)


def test_luck_tests_let_each_cost_pick_its_own_winner(monkeypatch):
    seen = []
    monkeypatch.setattr(trial.bt, "run", lambda prices, targets, cost: (0.0, None))
    monkeypatch.setattr(trial, "active_statistics", lambda active, best: seen.append(best) or {"deflated_sharpe": best, "overfitting_probability": 1})
    good, bad = (pd.Series([0.02, 0.03]), None), (pd.Series([0.02, -0.03]), None)
    results = trial.luck_tests_by_cost(None, None, {0: (good, bad), 0.001: (bad, good)})
    assert seen == [0, 1] and list(results) == ["0.00%", "0.10%"]


def test_averages_by_setting_by_hand():
    table = pd.DataFrame(trial.bt.VARIANTS)
    table["information_ratio"] = np.where(table["held"] == 2, -0.1, 0.3)
    rows = trial.averages_by_setting(table).set_index(["setting", "value"])
    assert rows.loc[("held", 2)].tolist() == pytest.approx([-0.1, 0])
    assert rows.loc[("skip", 1)].tolist() == pytest.approx([0.2, 0.75])


def test_results_table_measures_against_the_benchmark():
    returns, benchmark, cash = pd.Series([0.02, 0.05]), pd.Series([0.01, 0.02]), pd.Series([0.0, 0.0])
    row = trial.results_table([(returns, pd.Series([1.0, 0.5]))], benchmark, cash).loc[0]
    # The gaps are 0.01 and 0.03: 0.02 on average, each 0.01 away from it.
    assert row["information_ratio"] == pytest.approx(0.02 / (2 * 0.01**2) ** 0.5 * 252**0.5)
    assert row["yearly_turnover"] == pytest.approx(1.5 * 252 / 2)
    assert row["held"] == trial.bt.VARIANTS[0]["held"]
