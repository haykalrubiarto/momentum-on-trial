import numpy as np
import pandas as pd
import pytest

import backtest as bt
from fetch_data import TICKERS


@pytest.fixture(scope="module")
def prices():
    """Made-up random prices, so no test can reveal a real result."""
    days = pd.bdate_range("2010-01-01", "2011-06-15")
    moves = np.random.default_rng(1).normal(0.0003, 0.01, (len(days), len(TICKERS)))
    return pd.DataFrame(100 * np.exp(moves.cumsum(axis=0)), index=days, columns=TICKERS)


def test_there_are_256_different_variants():
    assert len({tuple(v.values()) for v in bt.VARIANTS}) == 256


def test_no_variant_sees_the_future(prices):
    cut = pd.Timestamp("2011-03-31")
    changed = prices.copy()
    changed.loc[changed.index > cut] *= np.random.default_rng(2).uniform(0.5, 2, changed.loc[changed.index > cut].shape)
    for variant in bt.VARIANTS:
        before = bt.momentum_weights(prices, **variant)
        after = bt.momentum_weights(changed, **variant)
        pd.testing.assert_frame_equal(before.loc[:cut], after.loc[:cut])
        assert cut in before.index


def test_weights_always_add_to_one_without_borrowing(prices):
    for variant in bt.VARIANTS:
        weights = bt.momentum_weights(prices, **variant)
        assert np.allclose(weights.sum(axis=1), 1) and (weights >= -1e-12).all(axis=None)
        assert ((weights.drop(columns=bt.CASH) > 0).sum(axis=1) <= variant["held"]).all()


def test_picks_the_strongest_and_honours_the_skip():
    days = pd.bdate_range("2010-01-01", "2010-06-15")
    prices = pd.DataFrame(100.0, index=days, columns=["A", "B", "C", "BIL"])
    prices["A"] = np.linspace(100, 120, len(days))
    prices.loc["2010-05-03":, "B"] = 200.0  # jumps only in the final month
    pick = dict(lookback=3, held=1, signal="return", weighting="equal", cash_filter=False)
    assert bt.momentum_weights(prices, skip=0, **pick).loc["2010-05-31", "B"] == 1
    assert bt.momentum_weights(prices, skip=1, **pick).loc["2010-05-31", "A"] == 1


def test_cash_filter_moves_losers_to_cash():
    days = pd.bdate_range("2010-01-01", "2010-06-15")
    prices = pd.DataFrame({t: np.linspace(100, end, len(days)) for t, end in {"A": 120, "B": 90, "C": 80, "BIL": 101}.items()}, index=days)
    settings = dict(lookback=3, skip=0, held=2, signal="return", weighting="equal")
    assert bt.momentum_weights(prices, cash_filter=True, **settings).iloc[-1].to_dict() == {"A": 0.5, "B": 0, "C": 0, "BIL": 0.5}
    assert bt.momentum_weights(prices, cash_filter=False, **settings).iloc[-1].to_dict() == {"A": 0.5, "B": 0.5, "C": 0, "BIL": 0}


def test_costs_and_trade_timing_by_hand():
    days = pd.bdate_range("2010-01-28", "2010-02-03")  # Thu, Fri (month end), Mon (trade), Tue, Wed
    prices = pd.DataFrame({"A": [100, 100, 150, 165, 165], "BIL": 100.0}, index=days)
    returns, traded = bt.run(prices, pd.DataFrame({"A": [1.0], "BIL": [0.0]}, index=days[[1]]), cost=0.01)
    # The 50% jump on the trade day is missed: only the cost is paid. The 10% gain after it is earned.
    assert np.allclose(returns, [-0.01, 0.10, 0.0]) and traded.tolist() == [1.0]


def test_matches_a_slow_day_by_day_simulation(prices):
    targets = bt.momentum_weights(prices, **bt.VARIANTS[-1])
    returns, _ = bt.run(prices, targets, cost=0.002)
    shares, total, expected, yesterday = pd.Series(0.0, prices.columns), 1.0, {}, None
    for today, row in prices.iterrows():
        start = total
        if shares.any():
            total = (shares * row).sum()
        if yesterday in targets.index:
            goal = targets.loc[yesterday] * total
            total -= 0.002 * (goal - shares * row).abs().sum()
            shares = targets.loc[yesterday] * total / row
        if shares.any():
            expected[today] = total / start - 1
        yesterday = today
    pd.testing.assert_series_equal(returns, pd.Series(expected), check_names=False, check_freq=False)


def test_every_portfolio_starts_on_the_same_day():
    days = pd.bdate_range("2007-06-01", "2008-12-31")
    moves = np.random.default_rng(4).normal(0.0003, 0.01, (len(days), len(TICKERS)))
    prices = pd.DataFrame(100 * np.exp(moves.cumsum(axis=0)), index=days, columns=TICKERS)
    settings = dict(skip=0, held=2, signal="return", weighting="equal", cash_filter=False)
    for targets in (bt.equal_weights(prices), *(bt.momentum_weights(prices, lookback=n, **settings) for n in (3, 12))):
        assert bt.run(prices, targets)[0].index[0] == pd.Timestamp("2008-07-01")


def test_benchmark_and_drawdown(prices):
    assert np.allclose(bt.equal_weights(prices).iloc[0].drop("BIL"), 0.1)
    assert bt.max_drawdown(pd.Series([0.1, -0.5, 0.2])) == pytest.approx(-0.5)
    assert bt.max_drawdown(pd.Series([-0.2, 0.1])) == pytest.approx(-0.2)


def test_locked_period_stays_shut_by_default(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data").mkdir()
    pd.DataFrame({"SPY": 1.0}, index=pd.bdate_range("2019-12-01", "2020-02-01")).to_csv("data/prices.csv", index_label="date")
    assert bt.load_prices().index[-1] == pd.Timestamp("2019-12-31")


def prices_from_moves(moves):
    """Turn daily moves into prices. The first row is the starting price, so it has no move."""
    days = pd.bdate_range("2010-01-01", periods=len(next(iter(moves.values()))) + 1)
    return pd.DataFrame({name: 100 * np.append(1, np.cumprod(1 + move)) for name, move in moves.items()}, index=days)


def test_risk_adjusted_ranking_prefers_the_smoother_climb():
    up_down = np.tile([1, -1], 60)
    prices = prices_from_moves({"SMOOTH": 0.001 + 0.001 * up_down, "WILD": 0.0025 + 0.03 * up_down, "BIL": 0 * up_down})
    settings = dict(lookback=3, skip=0, held=1, weighting="equal", cash_filter=False)
    assert bt.momentum_weights(prices, signal="return", **settings).iloc[-1]["WILD"] == 1
    assert bt.momentum_weights(prices, signal="risk_adjusted", **settings).iloc[-1]["SMOOTH"] == 1


def test_inverse_volatility_uses_the_last_63_days():
    # 1 June 2010 is day 107, so the 31 May decision sees moves 0 to 105, and its last 63 are moves 43 to 105.
    up_down = np.tile([1, -1], 60)
    calm, wild = 0.01 * up_down, 0.02 * up_down
    calm[:43] = 0.09 * up_down[:43]  # too old to count
    calm[96:], wild[96:] = 0.01 * up_down[96:], 0.01 * up_down[96:]  # equally calm at the end
    prices = prices_from_moves({"A": calm, "B": wild, "BIL": 0 * up_down})
    settings = dict(lookback=3, skip=0, held=2, signal="return", weighting="inverse_vol", cash_filter=False)
    weights = bt.momentum_weights(prices, **settings).loc["2010-05-31"]
    vol_a, vol_b = np.std(calm[43:106], ddof=1), np.std(wild[43:106], ddof=1)
    assert vol_b > 1.5 * vol_a
    assert weights["A"] == pytest.approx(vol_b / (vol_a + vol_b))


def test_summary_by_hand():
    days = pd.bdate_range("2010-01-01", periods=4)
    returns = pd.Series([0.02, 0.04, 0.02, 0.04], index=days)
    figures = bt.summary(returns, cash=pd.Series(0.01, index=days))
    spread = (4 * 0.01**2 / 3) ** 0.5  # every return is 0.01 away from the 0.03 average
    assert figures["volatility"] == pytest.approx(spread * 252**0.5)
    assert figures["sharpe"] == pytest.approx((0.03 - 0.01) / spread * 252**0.5)
    assert figures["annual_return"] == pytest.approx((1.02 * 1.04 * 1.02 * 1.04) ** (252 / 4) - 1)
    assert figures["max_drawdown"] == 0


def test_ratio_by_cost_matches_separate_runs(prices):
    targets, even = bt.momentum_weights(prices, **bt.VARIANTS[0]), bt.equal_weights(prices)
    start = prices.index[-200]
    ratios = bt.ratio_by_cost(prices, targets, even, start)
    active = (bt.run(prices, targets, 0.002)[0] - bt.run(prices, even, 0.002)[0]).loc[start:]
    assert ratios["0.20%"] == bt.sharpe(active)
    assert list(ratios) == ["0.00%", "0.05%", "0.10%", "0.20%", "0.30%"]


def test_missing_prices_say_what_to_run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="python fetch_data.py"):
        bt.load_prices()
