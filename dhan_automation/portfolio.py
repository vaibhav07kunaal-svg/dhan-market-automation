"""Portfolio tracking: holdings, live P&L, allocation and risk."""
from __future__ import annotations

import pandas as pd

from . import analytics
from .client import DhanClient


def holdings_frame(client: DhanClient) -> pd.DataFrame:
    rows = client.get_holdings()
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    keep = ["tradingSymbol", "securityId", "exchange", "totalQty", "avgCostPrice"]
    df = df[[c for c in keep if c in df.columns]].copy()
    df["securityId"] = df["securityId"].astype(str)
    return df


def attach_live_prices(client: DhanClient, df: pd.DataFrame) -> pd.DataFrame:
    """Add LTP, market value and P&L columns using the market-feed LTP endpoint."""
    if df.empty:
        return df
    ids = [int(x) for x in df["securityId"]]
    resp = client.get_ltp({"NSE_EQ": ids}).get("data", {}).get("NSE_EQ", {})
    df = df.copy()
    df["ltp"] = df["securityId"].map(lambda s: resp.get(s, {}).get("last_price"))
    return compute_pnl(df)


def compute_pnl(df: pd.DataFrame) -> pd.DataFrame:
    """Expects columns: totalQty, avgCostPrice, ltp."""
    df = df.copy()
    df["invested"] = df["totalQty"] * df["avgCostPrice"]
    df["market_value"] = df["totalQty"] * df["ltp"]
    df["pnl"] = df["market_value"] - df["invested"]
    df["pnl_%"] = df["pnl"] / df["invested"] * 100
    total_mv = df["market_value"].sum()
    df["weight_%"] = df["market_value"] / total_mv * 100 if total_mv else 0.0
    return df.sort_values("market_value", ascending=False).reset_index(drop=True)


def totals(df: pd.DataFrame) -> dict:
    invested, mv = df["invested"].sum(), df["market_value"].sum()
    return {
        "invested": round(invested, 2),
        "market_value": round(mv, 2),
        "pnl": round(mv - invested, 2),
        "pnl_%": round((mv - invested) / invested * 100, 2) if invested else 0.0,
    }


def portfolio_risk(closes: pd.DataFrame, weights: pd.Series) -> dict:
    """Risk of the weighted portfolio from per-asset close prices.

    closes: columns = symbols; weights: index = symbols, sums to 1.
    """
    rets = closes.pct_change().dropna()
    w = weights.reindex(rets.columns).fillna(0)
    w = w / w.sum()
    port = rets @ w
    return {
        "ann_volatility_%": round(analytics.annualized_volatility(port) * 100, 2),
        "sharpe": round(analytics.sharpe_ratio(port), 2),
        "var_95_1d_%": round(analytics.historical_var(port) * 100, 2),
        "max_drawdown_%": round(analytics.max_drawdown((1 + port).cumprod()) * 100, 2),
    }
