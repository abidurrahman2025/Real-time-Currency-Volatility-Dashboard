# Real-time Currency Volatility Dashboard

Live, interactive dashboard that visualizes currency-pair volatility in real time using Python 3. Built for traders, analysts, and researchers who want an always-on view of short- and medium-term currency volatility across multiple FX pairs.

- Language: Python 3
- UI: Plotly Dash (reactive, embeddable)
- Data: Real-time FX quotes (polling or websocket-capable APIs)
- Analytics: rolling volatility (std. dev. of log returns), realized volatility, heatmaps, alerts

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Table of Contents
- [Why this project](#why-this-project)
- [Features](#features)
- [How it works](#how-it-works)
- [Getting started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Quick start (development)](#quick-start-development)
  - [Environment variables](#environment-variables)
  - [Run in production (gunicorn + workers)](#run-in-production-gunicorn---workers)
  - [Docker](#docker)
- [Configuration & Customization](#configuration--customization)
- [Volatility metrics used](#volatility-metrics-used)
- [Deployment suggestions](#deployment-suggestions)
- [Testing & Data Validation](#testing--data-validation)
- [Security & rate limiting](#security--rate-limiting)
- [Contributing](#contributing)
- [License](#license)
- [Contact](#contact)

Why this project
----------------
Real-time volatility is essential for risk management, market making, and algorithmic strategies. This repository delivers:
- A responsive dashboard for monitoring volatility across many FX pairs
- Fast updates with configurable refresh interval
- Multiple visualization types (time series, heatmap, distribution)
- Lightweight architecture so it can run locally or be deployed in production

Features
--------
- Real-time quote ingestion (polling or websocket) from configurable FX/crypto APIs
- Rolling volatility (user-configurable window sizes: e.g., 1m, 5m, 1h)
- Realized volatility and log-return histograms
- Pair selection, pinned pairs, and comparison mode
- Heatmap of relative volatility across selected pairs
- Alerting (threshold-based) with optional webhooks / email
- CSV export of snapshots and downloadable charts
- Simple user settings persisted to local storage (browser) or short-term server storage

How it works
------------
1. Data ingestion: a background process (async) fetches ticks/quotes for configured pairs.
2. Storage: incoming quotes are kept in an in-memory time-series buffer (deque) and optionally persisted to a lightweight database (SQLite) for historical queries.
3. Analytics: new quotes trigger recalculation of returns and rolling volatility metrics.
4. Visuals: Dash front-end consumes processed data via periodic callbacks or websocket updates and redraws charts.

Getting started
---------------

Prerequisites
- Python 3.8+ (3.10+ recommended)
- Git
- (Optional) Docker

Quick start (development)
1. Clone the repository
   ```bash
   git clone https://github.com/abidurrahman2025/Real-time-Currency-Volatility-Dashboard.git
   cd Real-time-Currency-Volatility-Dashboard
   ```

2. Create and activate a venv
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # macOS / Linux
   .venv\Scripts\activate      # Windows (PowerShell)
   ```

3. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```

4. Create an `.env` file (see template below), set your API keys and preferred pairs.

5. Run the app (development)
   ```bash
   python app.py
   # or for Dash:
   # python -m run_dash_app
   ```
   Then open http://127.0.0.1:8050 in your browser.

Environment variables
---------------------
Create a `.env` file in the project root. Example:

```env
# .env - example
FX_API_PROVIDER=ALPHAVANTAGE      # or OANDA, TWELVEDATA, CUSTOM
FX_API_KEY=your_api_key_here
BASE_CURRENCY=USD
PAIRS=EURUSD,GBPUSD,USDJPY,AUDUSD
POLL_INTERVAL_SECONDS=5          # how often to fetch quotes (when polling)
VOL_ROLLING_WINDOWS=60,300,3600  # seconds (1m,5m,1h typical)
ALERT_WEBHOOK_URL=                # optional webhook for alerts
SECRET_KEY=replace_with_random_string
USE_WEBSOCKETS=false              # if your provider supports websockets
DATABASE=sqlite:///data/db.sqlite
```

Note: Never commit your real API keys to git. Use environment variables or a secrets manager.

Run in production (gunicorn + workers)
-------------------------------------
Example using Gunicorn (if the Dash app exposes a WSGI server):

```bash
gunicorn app:server --workers 4 --worker-class gevent --bind 0.0.0.0:8080
```

Docker
------
A simple Dockerfile is included in the repository. To build and run:

```bash
docker build -t fx-volatility-dashboard:latest .
docker run --env-file .env -p 8050:8050 fx-volatility-dashboard:latest
```

You can also use docker-compose with a Redis/DB service for persistence & pub/sub.

Configuration & Customization
-----------------------------
- Pair list: change `PAIRS` in `.env`
- Polling vs websocket: set `USE_WEBSOCKETS` and ensure the provider supports websocket streams.
- Window sizes: modify `VOL_ROLLING_WINDOWS` for different rolling vol buckets (short vs long term).
- Alerting: set `ALERT_*` variables and implement webhook endpoints to receive POST callbacks.
- UI: Dash components can be extended in `dash_app/` (or `app.py`) — add components and callbacks to customize layout.

Volatility metrics used
-----------------------
This app implements commonly used realized/rolling volatility calculations:

- Log returns: r_t = ln(P_t / P_{t-1})
- Rolling volatility: sigma_{t,window} = sqrt( N * variance(r_{t-window+1...t}) )
  - Here N is scaling to annualize (e.g., for minute returns: N = minutes_per_year ~ 525600)
- Realized volatility: sqrt(sum(r_i^2)) over a fixed interval
- You can plug in alternative measures (GARCH, EWMA) by editing analytics modules.

Example (Python pseudocode):
```python
import numpy as np

def log_returns(prices):
    return np.log(prices / prices.shift(1)).dropna()

def rolling_volatility(returns, window, scale=252**0.5):
    # returns: pandas Series indexed by timestamp
    return returns.rolling(window).std() * scale
```

Deployment suggestions
----------------------
- Use a process manager (systemd, supervisor) or container orchestration (Kubernetes) for production.
- If you rely on polling many pairs, use a backend worker pool and caching (Redis) to avoid hitting API rate limits.
- Use HTTPS endpoints and configure secret keys via a vault in production.
- Consider horizontal scaling: separate ingestion workers and web server; share processed data via Redis or a time-series DB (TimescaleDB, InfluxDB).

Testing & Data Validation
-------------------------
- Unit tests: add tests for analytics functions (log returns, rolling vol).
- Integration tests: use mocked API responses to validate ingestion flow.
- Data sanity checks: watch for stale quotes, repeated quotes, and outliers. The ingestion layer should drop or flag suspicious ticks (e.g., > 20% change in one tick).

Security & rate limiting
------------------------
- Do not expose API keys in the UI or public repos.
- Respect provider rate limits; implement backoff and jitter when polling.
- Protect webhook endpoints with tokens or HMAC signatures.
- When deploying publicly, enable HTTPS and set strong session cookies.

Project structure (suggested)
-----------------------------
- app.py / run_dash_app.py — app entrypoint
- dash_app/ — Dash layout and callbacks
- ingest/ — ingestion clients for different providers (polling, websocket)
- analytics/ — volatility calculations, aggregation
- storage/ — in-memory buffers and optional DB persistence (SQLite/TimescaleDB)
- utils/ — helpers, config loaders
- requirements.txt
- Dockerfile
- README.md

Troubleshooting
---------------
- "No data shown": check `.env` keys, provider connectivity, and app logs.
- "Rate limited": increase `POLL_INTERVAL_SECONDS`, reduce pair count, or upgrade your data provider plan.
- "High memory": trim buffer sizes or persist older data to disk.

Contributing
------------
Contributions are welcome — issues, bug reports, feature requests, or pull requests.

Suggested contribution flow:
1. Fork the repository
2. Create a branch for your feature: `git checkout -b feat/my-feature`
3. Add tests and documentation
4. Open a pull request describing your change

Before opening a PR: run linting and unit tests.

License
-------
This project is released under the MIT License. See LICENSE for details.

Contact
-------
Maintainer: abidurrahman2025  
If you find bugs or want to request features, please open an issue on the repository.

Acknowledgements & Resources
----------------------------
- FX / market data providers: Alpha Vantage, Twelve Data, OANDA, Forex.com, or direct broker APIs
- Visualization: Plotly & Dash
- Async ingestion: asyncio, aiohttp, websockets

Appendix: Example requirements.txt
---------------------------------
```
dash>=2.0.0
plotly>=5.0.0
pandas>=1.3
numpy>=1.21
requests>=2.25
aiohttp>=3.8
websockets>=10.0
python-dotenv>=0.20
apscheduler>=3.8
gunicorn>=20.0
```

Appendix: Minimal example of background poller (concept)
--------------------------------------------------------
```python
# ingest/poller.py (concept)
import asyncio
import time
from collections import deque

BUFFER_MAX = 10000

class QuoteBuffer:
    def __init__(self):
        self.buffer = deque(maxlen=BUFFER_MAX)

    def add(self, item):
        self.buffer.append(item)

async def poll_quotes(api_client, pairs, out_buffer, interval):
    while True:
        for p in pairs:
            quote = await api_client.fetch(p)  # async fetch
            out_buffer.add(quote)
        await asyncio.sleep(interval)
```

Thanks for checking out this project — open an issue if you'd like a guided setup, demo data, or a one-click deploy configuration (Heroku / Render / Docker Compose). Happy analyzing!
