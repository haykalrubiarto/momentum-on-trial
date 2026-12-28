"""Download daily prices, check them, and save adjusted closes to data/prices.csv."""
import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

TICKERS = ["SPY", "IWM", "EFA", "EEM", "VNQ", "IEF", "TLT", "LQD", "GLD", "DBC", "BIL"]
START = "2007-06-01"
URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}?period1=1167609600&period2={}&interval=1d"


def fetch(ticker):
    request = urllib.request.Request(URL.format(ticker, int(time.time())), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def parse(payload):
    result = payload["chart"]["result"][0]
    dates = pd.to_datetime(result["timestamp"], unit="s", utc=True).tz_convert("America/New_York")
    return pd.Series(result["indicators"]["adjclose"][0]["adjclose"], index=dates.tz_localize(None).normalize(), dtype=float)


def problems(prices):
    """Return a list of data faults. An empty list means the prices are usable."""
    found = []
    if prices.index.has_duplicates or not prices.index.is_monotonic_increasing:
        found.append("dates are duplicated or out of order")
    if prices.index[0] > pd.Timestamp(START):
        found.append(f"history starts late, on {prices.index[0].date()}")
    gaps = prices.index.to_series().diff().dt.days
    if gaps.max() > 5:
        found.append(f"{gaps.max():.0f}-day gap before {gaps.idxmax().date()}")
    for ticker, series in prices.items():
        if series.isna().any():
            found.append(f"{ticker}: {series.isna().sum()} missing prices, first on {series.index[series.isna()][0].date()}")
        if (series <= 0).any():
            found.append(f"{ticker}: a price is zero or negative")
        jumps = series.pct_change(fill_method=None).abs()
        if jumps.max() > 0.40:  # EEM really moved 23% in a day in 2008; a missed 2-for-1 split is 50%
            found.append(f"{ticker}: moved more than 40% on {jumps.idxmax().date()}")
    return found


if __name__ == "__main__":
    prices = pd.DataFrame({ticker: parse(fetch(ticker)) for ticker in TICKERS}).loc[START:]
    faults = problems(prices)
    if faults:
        raise SystemExit("Data check failed:\n" + "\n".join(faults))
    Path("data").mkdir(exist_ok=True)
    prices.to_csv("data/prices.csv", index_label="date")
    print(f"Saved {len(prices)} days, {prices.index[0].date()} to {prices.index[-1].date()}, all checks passed")
