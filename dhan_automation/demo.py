"""Synthetic data so the project runs without API credentials."""
import numpy as np
import pandas as pd


def synthetic_prices(symbols=("AAA", "BBB", "CCC"), days=500, seed=42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    data = {}
    for s in symbols:
        r = rng.normal(0.0004, 0.014, days)
        data[s] = 100 * np.exp(np.cumsum(r))
    return pd.DataFrame(data, index=idx)
