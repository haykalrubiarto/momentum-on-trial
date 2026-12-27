import json
from pathlib import Path

import numpy as np
import pytest

import backtest as bt

DATA = json.loads(Path("site/data.js").read_text().removeprefix("const DATA = ").rstrip(";\n"))


def test_site_shows_the_saved_results():
    for name in ("development", "locked"):
        source = {"development": "development", "locked": "locked_test"}[name]
        assert DATA[name] == json.loads(Path(f"results/{source}.json").read_text())


def test_block_sums_reproduce_every_information_ratio():
    blocks, days = DATA["blocks"], sum(DATA["blocks"]["days"])
    mean = np.sum(blocks["sums"], axis=0) / days
    deviation = np.sqrt((np.sum(blocks["squares"], axis=0) / days - mean**2) * days / (days - 1))
    expected = [v["information_ratio"] for v in DATA["variants"]]
    assert mean / deviation * bt.DAYS**0.5 == pytest.approx(expected, abs=2e-4)


def test_growth_matches_the_annual_returns():
    years = sum(DATA["blocks"]["days"]) / bt.DAYS
    for growth, variant in zip(DATA["growth"], DATA["variants"]):
        assert (growth[-1] / 1000) ** (1 / years) - 1 == pytest.approx(variant["annual_return"], abs=1e-3)


def test_only_the_selected_variant_goes_past_2019():
    assert {len(g) for g in DATA["growth"]} == {139}  # the start, then 138 months to December 2019
    best = max(range(256), key=lambda i: DATA["variants"][i]["information_ratio"])
    assert DATA["selected_growth"][:139] == DATA["growth"][best]
    assert len(DATA["selected_growth"]) == len(DATA["benchmark_growth"]) == 223
