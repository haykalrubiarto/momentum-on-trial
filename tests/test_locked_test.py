import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from locked_test import bootstrap_interval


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
