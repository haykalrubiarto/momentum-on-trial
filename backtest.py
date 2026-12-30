"""Momentum variants, the equal-weight benchmark, and a monthly backtest with trading costs."""
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

PRICES = Path("data/prices.csv")
CASH = "BIL"
COST = 0.001
COSTS = (0, 0.0005, 0.001, 0.002, 0.003)  # the protocol asks for results at each of these
DAYS = 252
DEVELOPMENT_END = "2019-12-31"
FIRST_DECISION = "2008-06-30"  # every portfolio starts here, so shorter lookbacks get no head start

SETTINGS = {
    "lookback": (3, 6, 9, 12),
    "skip": (0, 1),
    "held": (2, 3, 4, 5),
    "signal": ("return", "risk_adjusted"),
    "weighting": ("equal", "inverse_vol"),
    "cash_filter": (False, True),
}
VARIANTS = [dict(zip(SETTINGS, values)) for values in product(*SETTINGS.values())]


def load_prices(end=DEVELOPMENT_END):
    """Stops before the locked test by default. Pass end=None only to open it."""
    if not PRICES.exists():
        raise SystemExit("No prices found. Run this first: python fetch_data.py")
    return pd.read_csv(PRICES, index_col="date", parse_dates=True).loc[:end]


def decision_days(prices):
    """Last trading day of each month, leaving out a final day that has no next day to trade on."""
    days = prices.index.to_series().groupby(prices.index.to_period("M")).last()
    return pd.DatetimeIndex(days[days < prices.index[-1]])


def momentum_weights(prices, lookback, skip, held, signal, weighting, cash_filter):
    """Target weights on each decision day, using only prices up to that day.

    The window runs from `lookback` months ago to `skip` months ago, so 12 with a skip is the usual "12-1".
    """
    days = decision_days(prices)
    daily = prices.pct_change()
    funds = prices.columns.drop(CASH)
    targets = pd.DataFrame(0.0, index=days[lookback:], columns=prices.columns)
    for i in range(lookback, len(days)):
        today, first, last = days[i], days[i - lookback], days[i - skip]
        growth = prices.loc[last] / prices.loc[first] - 1
        score = growth[funds]
        if signal == "risk_adjusted":
            # iloc[1:] drops the return earned on the window's first day, before the window opens
            score = score / daily.loc[first:last, funds].iloc[1:].std()
        chosen = score.nlargest(held).index
        weights = pd.Series(1.0, index=chosen)
        if weighting == "inverse_vol":
            weights = 1 / daily.loc[:today, chosen].iloc[-63:].std()
        weights /= weights.sum()
        if cash_filter:
            weights[growth[chosen] <= growth[CASH]] = 0.0
        targets.loc[today, chosen] = weights
        targets.loc[today, CASH] = 1 - weights.sum()
    return targets


def equal_weights(prices):
    """The benchmark: every fund except cash, in equal parts."""
    funds = prices.columns.drop(CASH)
    targets = pd.DataFrame(0.0, index=decision_days(prices), columns=prices.columns)
    targets[funds] = 1 / len(funds)
    return targets


def run(prices, targets, cost=COST):
    """Trade to each target at the next day's close. Return daily net returns and the fraction traded each time.

    The fraction counts buys and sells, so replacing the whole portfolio is 2.
    """
    targets = targets.loc[FIRST_DECISION:]
    values = prices.to_numpy()
    trade_rows = prices.index.get_indexer(targets.index) + 1  # the day after each decision
    next_trades = np.append(trade_rows[1:], len(values) - 1)
    worth = np.ones(len(values))  # the portfolio's value at each close, starting from 1
    holdings = np.zeros(values.shape[1])  # the amount held in each fund
    total = 1.0
    traded = []
    for trade, next_trade, target in zip(trade_rows, next_trades, targets.to_numpy()):
        # Rebalance, and pay the cost on everything bought or sold.
        amount = np.abs(total * target - holdings).sum()
        traded.append(amount / total)
        total -= cost * amount

        # Hold until the next trade: each position grows with its own price.
        growth = values[trade : next_trade + 1] / values[trade]
        positions = growth * (total * target)
        worth[trade : next_trade + 1] = positions.sum(axis=1)

        # The next trade starts from here, and replaces that day's value with the one after costs.
        holdings, total = positions[-1], worth[next_trade]
    returns = pd.Series(worth, index=prices.index).pct_change().iloc[trade_rows[0] :]
    return returns, pd.Series(traded, index=prices.index[trade_rows])


def sharpe(returns):
    return returns.mean() / returns.std() * DAYS**0.5



def ratio_by_cost(prices, targets, benchmark_targets, start=None):
    """The information ratio at each trading cost, on the days from `start` on."""
    ratios = {}
    for cost in COSTS:
        returns, _ = run(prices, targets, cost)
        benchmark, _ = run(prices, benchmark_targets, cost)
        ratios[f"{cost:.2%}"] = sharpe((returns - benchmark).loc[start:])
    return ratios


def max_drawdown(returns):
    worth = np.append(1.0, (1 + returns).cumprod())
    return (worth / np.maximum.accumulate(worth) - 1).min()


def summary(returns, cash):
    """The figures the protocol asks for in every period. Both inputs are daily returns over the same days."""
    return {
        "annual_return": (1 + returns).prod() ** (DAYS / len(returns)) - 1,
        "volatility": returns.std() * DAYS**0.5,
        "sharpe": sharpe(returns - cash),
        "max_drawdown": max_drawdown(returns),
    }
