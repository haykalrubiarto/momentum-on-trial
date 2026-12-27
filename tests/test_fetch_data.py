import pandas as pd

from fetch_data import parse, problems


def clean():
    return pd.DataFrame({"SPY": 100.0, "BIL": 50.0}, index=pd.bdate_range("2007-06-01", periods=30))


def test_clean_prices_pass():
    assert problems(clean()) == []


def test_faults_are_caught():
    prices = clean()
    prices.iloc[5, 0] = None
    prices.iloc[10, 1] = 500.0
    found = " ".join(problems(prices))
    assert "SPY: 1 missing" in found and "BIL: moved more than 25%" in found
    assert "gap" in " ".join(problems(clean().drop(clean().index[5:15])))
    assert "starts late" in " ".join(problems(clean().iloc[3:]))


def test_parse_uses_new_york_dates():
    payload = {"chart": {"result": [{"timestamp": [1180704600], "indicators": {"adjclose": [{"adjclose": [1.5]}]}}]}}
    assert parse(payload).to_dict() == {pd.Timestamp("2007-06-01"): 1.5}
