# DhanHQ Market & Portfolio Automation

Python toolkit that talks to the [DhanHQ](https://dhanhq.co/docs/v2/) REST API to automate
market-data retrieval and portfolio tracking, then runs quantitative analysis on the data.

## Features
- **REST client** with auth headers, retry/backoff (429/5xx) and typed errors
- **Data retrieval**: daily OHLCV history, live LTP, holdings, positions, fund limits
- **Portfolio tracking**: live P&L, allocation weights, CSV snapshots per day
- **Quant analytics**: returns, SMA/EMA, RSI, Bollinger Bands, annualised volatility,
  Sharpe, CAGR, max drawdown, historical VaR, beta, correlation matrix, portfolio-level risk
- **CLI** + charts, and a `--demo` mode that needs no credentials
- Unit tests with synthetic data (no network)

## Setup
```bash
git clone https://github.com/<your-username>/dhan-market-automation.git
cd dhan-market-automation
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # add your DhanHQ client id + access token
```
Generate an access token from the DhanHQ web dashboard (Profile → Access DhanHQ APIs).

## Usage
```bash
python main.py portfolio                  # holdings + live P&L -> data/portfolio_<date>.csv
python main.py history 1333 --days 365    # OHLCV for securityId 1333 -> data/1333.csv
python main.py analyze 1333 --days 365    # stats + chart (price, SMA, Bollinger, RSI)
python main.py analyze --demo             # try it with synthetic data
pytest                                    # run tests
```
`securityId` values come from Dhan's [instrument master CSV](https://images.dhan.co/api-data/api-scrip-master.csv).

## Sample output (`--demo`)
```
total_return_%: ...   ann_volatility_%: ...   sharpe: ...   max_drawdown_%: ...
```

## Project layout
```
dhan_automation/
  client.py      REST client + candle parsing
  portfolio.py   holdings, P&L, portfolio risk
  analytics.py   indicators & risk metrics
  demo.py        synthetic price generator
main.py          CLI
tests/           pytest suite
```

## Security
Credentials are loaded from environment variables / `.env` (git-ignored). Never commit tokens.
This tool is read-only: it does not place orders.

## Disclaimer
For educational purposes only; not financial advice. Verify endpoint payloads against the
official DhanHQ docs, as the API evolves.

## License
MIT
