import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import backtest as bt
from locked_test import bootstrap_interval, evaluate, save_once


def test_interval_matches_theory_on_independent_returns():
    returns = pd.Series(np.random.default_rng(0).normal(0.0005, 0.01, 2520))
    low, high = bootstrap_interval(returns, samples=3000)
    assert high - low == pytest.approx(2 * 1.96 / 10**0.5, rel=0.15)  # ten years of data
    assert low < returns.mean() / returns.std() * 252**0.5 < high
    assert bootstrap_interval(returns, samples=50) == bootstrap_interval(returns, samples=50)


def test_interval_widens_when_returns_trend():
    shocks = np.random.default_rng(1).normal(0, 0.01, 2520)
    trending = pd.Series(shocks).rolling(10, min_periods=1).mean()
    low, high = bootstrap_interval(trending, samples=1000)
    assert high - low > 1.5 * 2 * 1.96 / 10**0.5


def test_the_selected_variant_is_the_best_of_the_development_table():
    table = pd.read_csv("results/development_variants.csv")
    best = table.loc[table["information_ratio"].idxmax()]
    chosen = json.loads(Path("results/development.json").read_text())["selected_variant"]
    assert all(best[name] == value for name, value in chosen.items())


def test_a_saved_result_is_never_replaced(tmp_path):
    path = tmp_path / "locked_test.json"
    assert "Saved" in save_once("first", path)
    assert "replay" in save_once("second", path)
    assert path.read_text() == "first\n"


def test_evaluate_counts_only_the_locked_days_and_favours_the_right_side():
    days = pd.bdate_range("2008-01-01", "2010-12-31")
    late = days >= "2010-01-01"
    wobble = np.tile([0.001, -0.001], len(days))[: len(days)]
    rising = np.where(late, 0.002, 0.001) + wobble  # A is always the strongest, and climbs faster in the locked days
    prices = pd.DataFrame({"A": 100 * np.cumprod(1 + rising), "B": 100.0, "C": 100.0, "BIL": 100.0}, index=days)
    variant = dict(lookback=3, skip=0, held=1, signal="return", weighting="equal", cash_filter=False)
    report = evaluate(prices, variant, "2010-01-01")
    assert report["period"] == ["2010-01-01", "2010-12-31"]
    # The portfolio already holds only A, so it never trades and earns exactly what A earns.
    assert report["selected"]["annual_return"] == pytest.approx(np.prod(1 + rising[late]) ** (252 / late.sum()) - 1)
    assert report["selected"]["yearly_turnover"] == pytest.approx(0, abs=1e-9)
    # The benchmark holds a third of A, so the strategy must come out ahead of it.
    chosen, _ = bt.run(prices, bt.momentum_weights(prices, **variant))
    even, _ = bt.run(prices, bt.equal_weights(prices))
    gap = (chosen - even)[days[late]]
    assert report["information_ratio"] == pytest.approx(gap.mean() / gap.std() * 252**0.5) and report["information_ratio"] > 0
