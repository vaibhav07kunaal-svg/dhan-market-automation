"""Thin REST client for the DhanHQ v2 API with retries and error handling."""
from __future__ import annotations

import logging
import os
from typing import Any

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger(__name__)

BASE_URL = "https://api.dhan.co/v2"


class DhanAPIError(RuntimeError):
    """Raised when the DhanHQ API returns an error response."""


class DhanClient:
    def __init__(self, client_id: str | None = None, access_token: str | None = None,
                 base_url: str = BASE_URL, timeout: int = 15):
        self.client_id = client_id or os.getenv("DHAN_CLIENT_ID")
        self.access_token = access_token or os.getenv("DHAN_ACCESS_TOKEN")
        if not self.client_id or not self.access_token:
            raise DhanAPIError("Missing DHAN_CLIENT_ID / DHAN_ACCESS_TOKEN (see .env.example)")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        self.session = requests.Session()
        self.session.headers.update({
            "access-token": self.access_token,
            "client-id": self.client_id,
            "Content-Type": "application/json",
            "Accept": "application/json",
        })
        retry = Retry(total=3, backoff_factor=0.8,
                      status_forcelist=(429, 500, 502, 503, 504),
                      allowed_methods=("GET", "POST"))
        self.session.mount("https://", HTTPAdapter(max_retries=retry))

    # ---- low level -------------------------------------------------------
    def _request(self, method: str, path: str, **kwargs) -> Any:
        url = f"{self.base_url}{path}"
        resp = self.session.request(method, url, timeout=self.timeout, **kwargs)
        if not resp.ok:
            raise DhanAPIError(f"{method} {path} -> {resp.status_code}: {resp.text[:300]}")
        return resp.json()

    # ---- account / portfolio --------------------------------------------
    def get_holdings(self) -> list[dict]:
        return self._request("GET", "/holdings")

    def get_positions(self) -> list[dict]:
        return self._request("GET", "/positions")

    def get_fund_limits(self) -> dict:
        return self._request("GET", "/fundlimit")

    # ---- market data -----------------------------------------------------
    def get_ltp(self, instruments: dict[str, list[int]]) -> dict:
        """Last traded prices. Example: {"NSE_EQ": [11536, 1333]}"""
        return self._request("POST", "/marketfeed/ltp", json=instruments)

    def get_historical_daily(self, security_id: str, from_date: str, to_date: str,
                             exchange_segment: str = "NSE_EQ",
                             instrument: str = "EQUITY") -> pd.DataFrame:
        """Daily OHLCV candles as a DataFrame indexed by date (dates as YYYY-MM-DD)."""
        payload = {
            "securityId": str(security_id),
            "exchangeSegment": exchange_segment,
            "instrument": instrument,
            "expiryCode": 0,
            "oi": False,
            "fromDate": from_date,
            "toDate": to_date,
        }
        data = self._request("POST", "/charts/historical", json=payload)
        return candles_to_frame(data)


def candles_to_frame(data: dict) -> pd.DataFrame:
    """Convert Dhan's column-oriented candle payload into a tidy DataFrame."""
    if not data or "close" not in data:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    df = pd.DataFrame({k: data[k] for k in ("open", "high", "low", "close", "volume")})
    ts = pd.to_datetime(data["timestamp"], unit="s", utc=True).tz_convert("Asia/Kolkata")
    df.index = ts.tz_localize(None).normalize()
    df.index.name = "date"
    return df.sort_index()
