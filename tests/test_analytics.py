import pandas as pd
import pytest

from dhan_automation import analytics, portfolio
from dhan_automation.client import candles_to_frame
from dhan_automation.demo import synthetic_prices


def test_max_drawdown_known_value():
    s = pd.Series([100, 120, 60, 90], index=pd.bdate_range("2024-01-01", periods=4))
    assert analytics.max_drawdown(s) == pytest.approx(-0.5)


def test_rsi_bounds():
    close = synthetic_prices(("X",))["X"]
    assert analytics.rsi(close).between(0, 100).all()


def test_sma_matches_manual():
    s = pd.Series([1, 2, 3, 4, 5.0])
    assert analytics.sma(s, 3).iloc[-1] == pytest.approx(4.0)


def test_var_is_negative_for_noisy_series():
    r = analytics.simple_returns(synthetic_prices(("X",))["X"])
    assert analytics.historical_var(r) < 0


def test_beta_of_asset_with_itself_is_one():
    r = analytics.simple_returns(synthetic_prices(("X",))["X"])
    assert analytics.beta(r, r) == pytest.approx(1.0)


def test_compute_pnl():
    df = pd.DataFrame({"totalQty": [10, 5], "avgCostPrice": [100.0, 200.0], "ltp": [110.0, 180.0]})
    out = portfolio.compute_pnl(df)
    assert portfolio.totals(out)["pnl"] == pytest.approx(0.0)
    assert out["weight_%"].sum() == pytest.approx(100.0)


def test_candles_to_frame():
    payload = {"open": [1, 2], "high": [2, 3], "low": [1, 1], "close": [2, 3],
               "volume": [100, 200], "timestamp": [1704067200, 1704153600]}
    df = candles_to_frame(payload)
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert len(df) == 2


def test_portfolio_risk_keys():
    closes = synthetic_prices(("A", "B"))
    out = portfolio.portfolio_risk(closes, pd.Series({"A": 0.6, "B": 0.4}))
    assert {"ann_volatility_%", "sharpe", "var_95_1d_%", "max_drawdown_%"} <= out.keys()
