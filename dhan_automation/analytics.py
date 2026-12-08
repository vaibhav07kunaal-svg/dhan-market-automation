"""Quantitative analysis helpers operating on price Series / DataFrames."""
from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def simple_returns(close: pd.Series) -> pd.Series:
    return close.pct_change().dropna()


def log_returns(close: pd.Series) -> pd.Series:
    return np.log(close / close.shift(1)).dropna()


def sma(close: pd.Series, window: int) -> pd.Series:
    return close.rolling(window).mean()


def ema(close: pd.Series, span: int) -> pd.Series:
    return close.ewm(span=span, adjust=False).mean()


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Wilder's RSI."""
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(100.0)


def bollinger_bands(close: pd.Series, window: int = 20, k: float = 2.0) -> pd.DataFrame:
    mid = sma(close, window)
    std = close.rolling(window).std()
    return pd.DataFrame({"mid": mid, "upper": mid + k * std, "lower": mid - k * std})


def annualized_volatility(returns: pd.Series) -> float:
    return float(returns.std() * np.sqrt(TRADING_DAYS))


def sharpe_ratio(returns: pd.Series, risk_free_annual: float = 0.065) -> float:
    """Annualised Sharpe. Default risk-free ~ India 10Y G-Sec."""
    excess = returns - risk_free_annual / TRADING_DAYS
    sd = excess.std()
    return float(excess.mean() / sd * np.sqrt(TRADING_DAYS)) if sd else float("nan")


def max_drawdown(close: pd.Series) -> float:
    running_max = close.cummax()
    return float((close / running_max - 1).min())


def historical_var(returns: pd.Series, confidence: float = 0.95) -> float:
    """1-day historical Value-at-Risk (returned as a negative number)."""
    return float(np.percentile(returns, (1 - confidence) * 100))


def cagr(close: pd.Series) -> float:
    years = (close.index[-1] - close.index[0]).days / 365.25
    return float((close.iloc[-1] / close.iloc[0]) ** (1 / years) - 1) if years > 0 else float("nan")


def beta(asset_returns: pd.Series, market_returns: pd.Series) -> float:
    df = pd.concat([asset_returns, market_returns], axis=1, join="inner").dropna()
    cov = np.cov(df.iloc[:, 0], df.iloc[:, 1])
    return float(cov[0, 1] / cov[1, 1])


def correlation_matrix(closes: pd.DataFrame) -> pd.DataFrame:
    return closes.pct_change().dropna().corr()


def summary_stats(close: pd.Series) -> dict:
    r = simple_returns(close)
    return {
        "start": str(close.index[0].date()),
        "end": str(close.index[-1].date()),
        "total_return_%": round((close.iloc[-1] / close.iloc[0] - 1) * 100, 2),
        "cagr_%": round(cagr(close) * 100, 2),
        "ann_volatility_%": round(annualized_volatility(r) * 100, 2),
        "sharpe": round(sharpe_ratio(r), 2),
        "max_drawdown_%": round(max_drawdown(close) * 100, 2),
        "var_95_1d_%": round(historical_var(r) * 100, 2),
        "rsi_14": round(float(rsi(close).iloc[-1]), 1),
    }
