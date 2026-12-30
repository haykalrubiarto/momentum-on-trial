"""Extend the forward record of the selected variant with every new trading day, and rewrite LIVE.md."""
import json
from pathlib import Path

import pandas as pd

import backtest as bt
from locked_test import END

LAST_SEEN = END  # the last trading day before the selected variant was committed
RECORD = Path("forward/returns.csv")


def forward_returns(prices, variant):
    """Daily returns and trades after LAST_SEEN, continuing the portfolios already held on that day."""
    chosen, chosen_traded = bt.run(prices, bt.momentum_weights(prices, **variant))
    even, even_traded = bt.run(prices, bt.equal_weights(prices))
    table = pd.DataFrame({"selected": chosen, "benchmark": even, "cash": prices[bt.CASH].pct_change()})
    # The fraction of each portfolio traded that day, which is 0 on most days.
    table["selected_traded"] = chosen_traded.reindex(table.index, fill_value=0.0)
    table["benchmark_traded"] = even_traded.reindex(table.index, fill_value=0.0)
    return table.loc[table.index > LAST_SEEN]


def extend(record, fresh):
    """Add new days only. Days already recorded are never rewritten, so stop if revised prices no longer reproduce them."""
    if record.empty:
        return fresh
    same = ((fresh.reindex(record.index) - record).abs() <= 0.0005).all(axis=1)  # a day missing from `fresh` also fails
    if not same.all():
        raise SystemExit(f"Prices were revised: the replay no longer matches the record on {(~same).sum()} days, first on {same.idxmin().date()}")
    return pd.concat([record, fresh.loc[fresh.index > record.index[-1]]])


def percent(x):
    return f"{round(x, 3) + 0.0:.1%}"  # adding 0.0 turns -0.0 into 0.0


def page(record, holdings, checked):
    lines = [
        "# Live record",
        "",
        "The variant selected on 2008-2019 data, followed since it was committed to this repository. This page updates itself every Saturday, and past days are never rewritten. This is a paper record: no money is invested.",
        "",
    ]
    if record.empty:
        lines += ["The first trading day is 28 December 2026. Nothing has been recorded yet."]
    else:
        growth = (1 + record[["selected", "benchmark"]]).prod() - 1
        worst = record[["selected", "benchmark"]].apply(bt.max_drawdown)
        traded = record[["selected_traded", "benchmark_traded"]].sum()
        lines += [
            f"**{record.index[0]:%d %B %Y} to {record.index[-1]:%d %B %Y}, {len(record)} trading {'day' if len(record) == 1 else 'days'}, after costs**",
            "",
            "| | Selected variant | Equal weight |",
            "|---|---|---|",
            f"| Total return | {percent(growth['selected'])} | {percent(growth['benchmark'])} |",
            f"| Maximum drawdown | {percent(worst['selected'])} | {percent(worst['benchmark'])} |",
            f"| Turnover so far, buys plus sells | {traded['selected_traded']:.1f}x | {traded['benchmark_traded']:.1f}x |",
        ]
        if len(record) >= bt.DAYS:
            swings = record[["selected", "benchmark"]].std() * bt.DAYS**0.5
            ratios = [f"{bt.sharpe(record[name] - record['cash']):.2f}" for name in ("selected", "benchmark")]
            lines += [
                f"| Volatility | {percent(swings['selected'])} | {percent(swings['benchmark'])} |",
                f"| Sharpe ratio over cash | {ratios[0]} | {ratios[1]} |",
            ]
        else:
            lines += ["", "Volatility and Sharpe ratios appear after one year. Before that they are mostly noise."]
    held = ", ".join(holdings[holdings > 0].index)
    lines += ["", f"**Held now, in equal parts at the last rebalance:** {held}", "", f"Prices checked through {checked:%d %B %Y}. Daily figures: [`forward/returns.csv`](forward/returns.csv)"]
    return "\n".join(lines) + "\n"


def main():
    variant = json.loads(Path("results/development.json").read_text())["selected_variant"]
    today = pd.Timestamp.now(tz="America/New_York").tz_localize(None).normalize()
    prices = bt.load_prices(end=None)
    prices = prices.loc[prices.index < today]  # today's price may not be final
    fresh = forward_returns(prices, variant)
    record = pd.read_csv(RECORD, index_col="date", parse_dates=True) if RECORD.exists() else fresh.iloc[:0]
    record = extend(record, fresh)
    record.to_csv(RECORD, index_label="date", float_format="%.8f")
    Path("LIVE.md").write_text(page(record, bt.momentum_weights(prices, **variant).iloc[-1], prices.index[-1]))
    print(f"{len(record)} days recorded")


if __name__ == "__main__":
    main()
