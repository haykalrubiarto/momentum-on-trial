"""The README's results tables must match the saved results, so no number in them is typed by hand and forgotten."""
import json
from pathlib import Path

import pandas as pd

README = Path("README.md").read_text()
development = json.loads(Path("results/development.json").read_text())
locked = json.loads(Path("results/locked_test.json").read_text())


def test_results_table():
    columns = [development["selected"], development["benchmark"], locked["selected"], locked["benchmark"]]
    rows = {
        "Annual return": ("annual_return", "{:.1%}"),
        "Volatility": ("volatility", "{:.1%}"),
        "Sharpe ratio over cash": ("sharpe", "{:.2f}"),
        "Maximum drawdown": ("max_drawdown", "{:.1%}"),
        "Yearly turnover, buys plus sells": ("yearly_turnover", "{:.1f}x"),
    }
    for label, (key, style) in rows.items():
        assert f"| {label} | " + " | ".join(style.format(column[key]) for column in columns) + " |" in README


def test_three_tests_table():
    tests = development["tests"]
    assert f"| at least 0.95 | {tests['deflated_sharpe']:.2f} |" in README
    assert f"| below 5% | {tests['overfitting_probability']:.0%} |" in README
    assert f"| above 0 | {locked['information_ratio']:.2f} |" in README


def test_cost_table():
    for cost, ratio in development["selected_information_ratio_by_cost"].items():
        label = "0.10%, the one that counts" if cost == "0.10%" else cost
        assert f"| {label} | {ratio:.3f} | {locked['information_ratio_by_cost'][cost]:.3f} |" in README
    by_cost = development["luck_tests_by_cost"].values()
    assert f"never gets above {max(t['deflated_sharpe'] for t in by_cost):.2f}" in README
    assert f"never drops below {min(t['overfitting_probability'] for t in by_cost):.0%}" in README


def test_etfs_held_table():
    table = pd.read_csv("results/by_setting.csv").query("setting == 'held'")
    for row in table.itertuples():
        assert f"| {row.value} | {row.average_information_ratio:.2f} | {row.beat_benchmark:.0%} |" in README
