# A-Share AI Infra Watchtower

Local-first monitoring app for a fixed Chinese A-share AI infrastructure watchlist. It checks whether valuation, price level, and financial statements simultaneously satisfy transparent buy-watch conditions.

This is an investment decision-support checklist, not an automated trading bot. It does not place orders, predict prices, or provide financial advice. Signals are rule-based labels only.

## Watchlist

- `002384.SZ` 东山精密
- `002837.SZ` 英维克
- `002463.SZ` 沪电股份
- `000988.SZ` 华工科技
- `600487.SH` 亨通光电
- `600522.SH` 中天科技
- `000063.SZ` 中兴通讯
- `000938.SZ` 紫光股份
- `601138.SH` 工业富联

## Install

```bash
cd a_share_monitor
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configure

Create `.env` from the example and add your Tushare token:

```bash
cp .env.example .env
```

```dotenv
TUSHARE_TOKEN=your_token_here
```

Optional notification settings are also in `.env`:

- SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_TO`
- Telegram: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`

## Commands

Initialize the SQLite database and load the watchlist:

```bash
python -m src.jobs.init_db
```

Update daily prices and valuation data:

```bash
python -m src.jobs.update_daily
```

Update financial indicators and statements:

```bash
python -m src.jobs.update_financials
```

Recompute scores and generate alerts:

```bash
python -m src.jobs.recompute_scores
```

Run the full pipeline:

```bash
python -m src.jobs.run_all
```

Run the dashboard:

```bash
streamlit run app.py
```

## Scoring

Total score is `valuation_score + price_score + financial_score`.

- Valuation: 30 points
- Price level: 30 points
- Financial statement: 40 points

Signals:

- `BUY_CANDIDATE`: total score >= 80, unless risk overrides apply
- `WATCH_CLOSELY`: total score >= 70
- `TRACKING_ONLY`: total score >= 60
- `DO_NOT_BUY`: total score < 60
- `INSUFFICIENT_DATA`: incomplete data and score below tracking threshold

Risk flags can downgrade or warn:

- `price_overheated`
- `valuation_extreme`
- `financial_deterioration`
- `cashflow_warning`
- `inventory_receivables_warning`
- `margin_deterioration`
- `chasing_risk`
- `insufficient_data`

If data is insufficient, the app never emits `BUY_CANDIDATE`.

## Entry Guidance

The dashboard uses action labels rather than direct trading instructions:

- `First tranche allowed`
- `Watch only`
- `Do not chase`
- `Wait for financial confirmation`
- `Review thesis`

These labels are generated from the same transparent scoring and risk-flag rules. They are checklist outputs, not financial advice.

## Modify Watchlist And Thresholds

Edit:

- `config/watchlist.yaml`
- `config/scoring.yaml`

The dashboard Config page displays both files. Thresholds are loaded dynamically by jobs and views.

## Data Sources

Primary source: Tushare Pro.

Supported endpoints:

- `stock_basic`
- `daily`
- `daily_basic`
- `fina_indicator`
- `income`
- `balancesheet`
- `cashflow`

AKShare is implemented as an optional fallback client, but the core pipeline uses Tushare. The app still runs if AKShare is unavailable.

Raw API responses and endpoint errors are cached in SQLite under `data/database.sqlite`. If Tushare financial endpoints fail due to permission or quota limits, the dashboard shows a warning and scoring marks missing data transparently.

## Tests

```bash
pytest
```

Tests use synthetic DataFrames and do not call Tushare.

## Limitations

- Market data may be delayed depending on the data provider.
- Tushare Pro permissions and point requirements may block some financial endpoints.
- Financial statements lag actual business conditions.
- The signal is a checklist result, not a guarantee.
- This project is not financial advice and does not automate order execution.
