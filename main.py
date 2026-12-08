"""CLI entry point.

Examples
  python main.py portfolio                    # live holdings + P&L
  python main.py history 1333 --days 365      # fetch OHLCV to data/1333.csv
  python main.py analyze 1333 --days 365      # quant stats + chart
  python main.py analyze --demo               # no credentials needed
"""
import argparse
import logging
from datetime import date, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from dotenv import load_dotenv

from dhan_automation import DhanClient, analytics, portfolio
from dhan_automation.demo import synthetic_prices

DATA = Path("data")


def fetch_history(client, security_id, days):
    end = date.today()
    return client.get_historical_daily(security_id, str(end - timedelta(days=days)), str(end))


def cmd_portfolio(args):
    client = DhanClient()
    df = portfolio.attach_live_prices(client, portfolio.holdings_frame(client))
    if df.empty:
        print("No holdings found.")
        return
    pd.set_option("display.width", 160)
    print(df.round(2).to_string(index=False))
    print("\nTotals:", portfolio.totals(df))
    DATA.mkdir(exist_ok=True)
    out = DATA / f"portfolio_{date.today()}.csv"
    df.to_csv(out, index=False)
    print(f"Saved {out}")


def cmd_history(args):
    df = fetch_history(DhanClient(), args.security_id, args.days)
    DATA.mkdir(exist_ok=True)
    out = DATA / f"{args.security_id}.csv"
    df.to_csv(out)
    print(f"Saved {len(df)} rows -> {out}")


def cmd_analyze(args):
    if args.demo:
        close, label = synthetic_prices(("DEMO",))["DEMO"], "DEMO"
    else:
        close, label = fetch_history(DhanClient(), args.security_id, args.days)["close"], args.security_id
    for k, v in analytics.summary_stats(close).items():
        print(f"{k:>18}: {v}")

    bb = analytics.bollinger_bands(close)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [3, 1]})
    ax1.plot(close, label="Close")
    ax1.plot(analytics.sma(close, 50), label="SMA50")
    ax1.fill_between(bb.index, bb["lower"], bb["upper"], alpha=0.15, label="Bollinger")
    ax1.legend(); ax1.set_title(f"{label} price")
    ax2.plot(analytics.rsi(close), color="purple")
    ax2.axhline(70, ls="--", c="r"); ax2.axhline(30, ls="--", c="g"); ax2.set_ylabel("RSI")
    DATA.mkdir(exist_ok=True)
    out = DATA / f"{label}_analysis.png"
    fig.savefig(out, dpi=120, bbox_inches="tight")
    print(f"Chart saved -> {out}")


def main():
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser(description="DhanHQ automation toolkit")
    sub = p.add_subparsers(required=True)

    sub.add_parser("portfolio", help="Holdings with live P&L").set_defaults(fn=cmd_portfolio)

    h = sub.add_parser("history", help="Download daily OHLCV")
    h.add_argument("security_id"); h.add_argument("--days", type=int, default=365)
    h.set_defaults(fn=cmd_history)

    a = sub.add_parser("analyze", help="Quant stats + chart")
    a.add_argument("security_id", nargs="?"); a.add_argument("--days", type=int, default=365)
    a.add_argument("--demo", action="store_true", help="Use synthetic data")
    a.set_defaults(fn=cmd_analyze)

    args = p.parse_args()
    if args.fn is cmd_analyze and not args.demo and not args.security_id:
        p.error("analyze needs a security_id or --demo")
    args.fn(args)


if __name__ == "__main__":
    main()
