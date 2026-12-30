import numpy as np
import pandas as pd
import pytest

import backtest as bt
import forward
from fetch_data import TICKERS

SETTINGS = dict(lookback=3, skip=1, held=5, signal="return", weighting="equal", cash_filter=False)


def made_up_prices():
    days = pd.bdate_range("2026-01-01", "2027-06-15").drop("2026-12-25")
    moves = np.random.default_rng(3).normal(0.0003, 0.01, (len(days), len(TICKERS)))
    return pd.DataFrame(100 * np.exp(moves.cumsum(axis=0)), index=days, columns=TICKERS)


def test_record_grows_the_same_way_whenever_it_is_updated():
    prices = made_up_prices()
    record = forward.forward_returns(prices.loc[:"2026-12-24"], SETTINGS)
    assert record.empty
    for end in ("2026-12-28", "2026-12-31", "2027-01-01", "2027-01-29", "2027-03-15", "2027-06-15"):
        record = forward.extend(record, forward.forward_returns(prices.loc[:end], SETTINGS))
    whole = forward.forward_returns(prices, SETTINGS)
    assert record.index[0] == pd.Timestamp("2026-12-28")
    pd.testing.assert_frame_equal(record, whole, check_freq=False)


def test_trades_are_recorded_on_the_day_after_each_month_ends():
    record = forward.forward_returns(made_up_prices(), SETTINGS)
    traded = record.index[record["benchmark_traded"] > 0]
    assert traded[0] == pd.Timestamp("2027-01-01") and len(traded) == 6  # January to June


def test_recorded_days_are_never_rewritten():
    old = pd.DataFrame({"selected": [0.01]}, index=pd.to_datetime(["2026-12-28"]))
    fresh = pd.DataFrame({"selected": [0.0101, 0.02]}, index=pd.to_datetime(["2026-12-28", "2026-12-29"]))
    assert forward.extend(old, fresh)["selected"].tolist() == [0.01, 0.02]


def test_a_revision_that_changes_the_record_stops_the_update():
    old = pd.DataFrame({"selected": [0.01, 0.02]}, index=pd.to_datetime(["2026-12-28", "2026-12-29"]))
    revised = pd.DataFrame({"selected": [0.01, 0.03, 0.01]}, index=pd.to_datetime(["2026-12-28", "2026-12-29", "2026-12-30"]))
    for fresh in (revised, revised.drop(old.index[1])):
        with pytest.raises(SystemExit, match="1 days, first on 2026-12-29"):
            forward.extend(old, fresh)


def test_tiny_losses_show_as_zero():
    assert [forward.percent(x) for x in (-0.0003, 0.0003, -0.0012)] == ["0.0%", "0.0%", "-0.1%"]


def test_page_covers_empty_short_and_long_records():
    prices = made_up_prices()
    held = bt.momentum_weights(prices, **SETTINGS).iloc[-1]
    record = forward.forward_returns(prices, SETTINGS)
    assert "Nothing has been recorded yet" in forward.page(record.iloc[:0], held, prices.index[-1])
    assert ", 1 trading day, after costs" in forward.page(record.iloc[:1], held, prices.index[-1])
    assert "appear after one year" in forward.page(record, held, prices.index[-1])
    assert f"{record['selected_traded'].sum():.1f}x" in forward.page(record, held, prices.index[-1])
    assert "| Volatility |" in forward.page(pd.concat([record] * 3), held, prices.index[-1])
    assert "Sharpe ratio over cash" in forward.page(pd.concat([record] * 3), held, prices.index[-1])
