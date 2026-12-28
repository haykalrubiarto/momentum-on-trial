"""Momentum variants, the equal-weight benchmark, and a monthly backtest with trading costs."""
from itertools import product

import numpy as np
import pandas as pd

CASH = "BIL"
COST = 0.001
DAYS = 252
DEVELOPMENT_END = "2019-12-31"
FIRST_DECISION = "2008-06-30"  # every portfolio starts here, so shorter lookbacks get no head start

VARIANTS = [
    dict(zip(("lookback", "skip", "held", "signal", "weighting", "cash_filter"), values))
    for values in product((3, 6, 9, 12), (0, 1), (2, 3, 4, 5), ("return", "risk_adjusted"), ("equal", "inverse_vol"), (False, True))
]


def load_prices(end=DEVELOPMENT_END):
    """Stops before the locked test by default. Pass end=None only to open it."""
    return pd.read_csv("data/prices.csv", index_col="date", parse_dates=True).loc[:end]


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
    """Trade to each target at the next day's close. Return daily net returns and the fraction traded each time."""
    targets = targets.loc[FIRST_DECISION:]
    values = prices.to_numpy()
    trade_rows = prices.index.get_indexer(targets.index) + 1
    ends = np.append(trade_rows[1:], len(values) - 1)
    worth = np.ones(len(values))
    holdings = np.zeros(values.shape[1])
    total = 1.0
    traded = []
    for start, end, target in zip(trade_rows, ends, targets.to_numpy()):
        amount = np.abs(total * target - holdings).sum()
        traded.append(amount / total)
        total -= cost * amount
        path = values[start : end + 1] / values[start] * (total * target)
        worth[start : end + 1] = path.sum(axis=1)
        holdings, total = path[-1], worth[end]
        # `end` is the next trading day: its value is overwritten after that day's costs
    returns = pd.Series(worth, index=prices.index).pct_change().iloc[trade_rows[0] :]
    return returns, pd.Series(traded, index=prices.index[trade_rows])


def sharpe(returns):
    return returns.mean() / returns.std() * DAYS**0.5


def max_drawdown(returns):
    worth = np.append(1.0, (1 + returns).cumprod())
    return (worth / np.maximum.accumulate(worth) - 1).min()


def summary(returns, benchmark, cash):
    """The figures the protocol asks for. All three inputs are daily returns over the same days."""
    return {
        "annual_return": (1 + returns).prod() ** (DAYS / len(returns)) - 1,
        "volatility": returns.std() * DAYS**0.5,
        "sharpe": sharpe(returns - cash),
        "max_drawdown": max_drawdown(returns),
        "information_ratio": sharpe(returns - benchmark),
    }
