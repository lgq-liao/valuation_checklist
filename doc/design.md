# Modules & step-by-step TODOs — Checklist Score Python app

Nice — below is a practical, developer-friendly breakdown of the application into modules plus a prioritized, runnable TODO list you can follow step-by-step. For each module I give file names, exact functions to implement, tests to write, dependencies, acceptance criteria, and complexity (low/med/high) so you can implement in small increments.

---

## Quick recap of goals (so the TODOs stay focused)

Input: a single stock symbol (e.g. `WOLF`, `TSLA`, `0005.HK`)
Output: JSON with overall score (0–100), subscores per bucket, diagnostics (passed/failed checklist items), confidence and data-source trace.

Design constraints: automated online data, pluggable providers, robust to rate limits, configurable scoring rules.

---

# 1) High-level module map (what to implement)

1. `main` / CLI entrypoint
2. `api_server` (FastAPI; optional)
3. `fetchers` (one module per data provider: `yfinance`, `finnhub`, `alphavantage`, etc.)
4. `normalizer` (unify provider outputs into canonical schema)
5. `cache` (filesystem or Redis caching + TTL)
6. `scoring.rules` (per-check functions, atomic scoring functions)
7. `scoring.engine` (compose rules → bucket scores → total score; handle missing data & confidence)
8. `config` (weights, thresholds, provider order) — `config.yaml`
9. `storage` (optional SQLite for historical scores)
10. `utils` (HTTP client helpers, retry/backoff, logging helpers)
11. `tests` (unit & integration tests)
12. `ci/docker` (Dockerfile, GitHub Actions)

---

# 2) Canonical repo layout (use these files)

```
checklist_score/
├─ README.md
├─ requirements.txt
├─ Dockerfile
├─ config.yaml
├─ src/
│  ├─ main.py
│  ├─ api_server.py
│  ├─ fetchers/
│  │   ├─ __init__.py
│  │   ├─ base_fetcher.py
│  │   ├─ yfinance_fetcher.py
│  │   └─ finnhub_fetcher.py
│  ├─ normalizer.py
│  ├─ cache.py
│  ├─ scoring/
│  │   ├─ __init__.py
│  │   ├─ rules.py
│  │   └─ engine.py
│  ├─ storage.py
│  ├─ utils.py
│  └─ tests/
│      ├─ test_fetchers.py
│      ├─ test_normalizer.py
│      ├─ test_rules.py
│      └─ test_integration.py
└─ .github/workflows/ci.yml
```

---

# 3) Detailed TODO list per module (follow in order)

> Implementation order recommended: **Phase A (skeleton & MVP)** → **Phase B (robustness, caching, tests)** → **Phase C (API, DB, CI, extra providers)**. Each TODO has acceptance criteria and complexity.

---

## Phase A — Minimal working MVP

### A.0 — Project skeleton (low)

* [ ] Create repo and folder structure above.
* [ ] Add `requirements.txt` with minimal deps: `yfinance`, `pandas`, `numpy`, `requests`, `PyYAML`, `fastapi` (optional), `uvicorn` (optional), `pytest`.
* Acceptance: `python -c "import pandas,yfinance,requests"` runs without errors.

---

### A.1 `main.py` — CLI entrypoint (low)

* Tasks:

  * [ ] Implement CLI that accepts `--symbol` (e.g. `python main.py --symbol TSLA`) and `--provider` optional.
  * [ ] Calls orchestrator (e.g. `orchestrator.get_score(symbol)`).
  * [ ] Prints JSON output.
* Functions to create:

  * `main()` → parse args → call `orchestrator.get_score(symbol)`.
* Acceptance:

  * Running CLI with a ticker returns JSON containing `symbol`, `price`, `score_total`, `subscores`.

---

### A.2 `fetchers/base_fetcher.py` (low → med)

* Tasks:

  * [ ] Create abstract `BaseFetcher` class with methods:

    * `get_price(symbol)` → latest price + currency
    * `get_market_info(symbol)` → market\_cap, shares\_outstanding
    * `get_financials(symbol)` → revenue\_ttm, ebitda\_ttm, fcf\_ttm, net\_income\_ttm, cash, total\_debt, capex\_ttm
    * `get_ratios(symbol)` → pe, ev\_ebitda, ps, pb
  * [ ] Methods should raise a clear `DataUnavailable` exception when data is missing.
* Acceptance: Instantiating `BaseFetcher` subclass and calling methods returns dicts (or raises DataUnavailable).

---

### A.3 `fetchers/yfinance_fetcher.py` (low)

* Tasks:

  * [ ] Implement `YFinanceFetcher(BaseFetcher)` using `yfinance.Ticker`.
  * [ ] Implement the above methods using `yfinance` fields; map to normalized keys.
* Acceptance:

  * `YFinanceFetcher().get_financials("AAPL")` returns a dict with keys from canonical schema (some may be `None`).

---

### A.4 `normalizer.py` (low)

* Tasks:

  * [ ] Define canonical schema and field names: `price`, `currency`, `market_cap`, `shares_outstanding`, `revenue_ttm`, `ebitda_ttm`, `fcf_ttm`, `net_income_ttm`, `cash`, `total_debt`, `eps_ttm`, `pe_ttm`, `ev_to_ebitda`, `price_to_sales`, `price_to_book`, `revenue_cagr_3y`, `roic` (if available).
  * [ ] Implement `normalize(provider_output)` which maps provider keys → canonical keys and coerces numeric types.
* Acceptance:

  * `normalize` output always returns dictionary with the canonical set (values may be `None`).

---

### A.5 `scoring/rules.py` — atomic scoring functions (med)

* Tasks:

  * [ ] For each checklist item implement a function returning 0.0–1.0 (float).
  * Map checklist items → function names (exact):

    * `score_revenue_growth(revenue_cagr_3y, industry_cagr=None)`
    * `score_margin(margin, industry_margin=None)`
    * `score_fcf(fcf_ttm, revenue_ttm)`
    * `score_roic_vs_wacc(roic, wacc)` (wacc fallback config)
    * `score_debt_level(total_debt, ebitda)` → uses net\_debt/ebitda
    * `score_dividend_buyback(dividend_yield, buyback_flag)`
    * `score_pe_vs_peer(pe, peer_pe)`
    * `score_ev_ebitda_vs_peer(ev_ebitda, peer_ev_ebitda)`
    * `score_pb(pb)`
    * `score_peg(pe, growth_percent)`
    * `score_ps(ps, peer_ps)`
    * `score_moat_proxies(gross_margin_vs_peer, r_and_d_ratio_vs_peer, patent_flag)` → combine proxies
    * `score_sentiment(price_vs_book, drawdown)` or `score_sentiment_short_interest(...)`
  * [ ] Implement docstrings and simple unit tests per function.
* Acceptance:

  * Unit tests for each function covering edge cases (None, zeros, negative) exist.

**Scoring logic / thresholds** — implement as configuration constants (so you can tune later). Example for FCF:

```py
def score_fcf(fcf_ttm, revenue_ttm):
    if fcf_ttm is None:
        return 0.5
    if fcf_ttm >= 0:
        return 1.0
    if fcf_ttm >= -0.5 * revenue_ttm:
        return 0.5
    return 0.0
```

---

### A.6 `scoring/engine.py` — compose buckets to final score (med)

* Tasks:

  * [ ] Implement `compute_scores(normalized_data)`:

    * Calls atomic functions in `rules.py`.
    * Aggregates item scores into bucket averages.
    * Applies bucket weights from `config.yaml`.
    * Computes `score_total = sum(bucket_score * bucket_weight) * 100`.
    * Returns JSON output structure with `subscores`, `diagnostics`, `confidence`.
  * [ ] Implement confidence logic: `confidence = low/medium/high` based on % of non-None critical fields.
* Acceptance:

  * Given synthetic normalized data, `compute_scores` returns expected numeric total and subscores.

---

## Phase B — robustness, caching, tests, DCF (optional)

### B.1 `cache.py` — caching + TTL + fallback (med)

* Tasks:

  * [ ] Implement filesystem cache as default (e.g. `pickle` with TTL), and abstract `Cache` interface.
  * [ ] Optionally add Redis cache driver.
  * [ ] Use cache keys per `(provider_name, endpoint, symbol)`.
* Acceptance:

  * Fetcher calls use cache; repeated calls return cached value until TTL expires.

Design note: TTL default: price endpoints short (60s–300s), fundamentals longer (6–24 hours).

---

### B.2 `utils.py` — HTTP client + retry/backoff (low)

* Tasks:

  * [ ] Implement `request_with_retry(url, params, retries=3)` using `requests` + `urllib3.util.retry` or `tenacity`.
  * [ ] Standard headers + user agent.
* Acceptance:

  * Simulated 429 returns retry behavior in tests.

---

### B.3 Add `finnhub_fetcher.py` (med)

* Tasks:

  * [ ] Implement Finnhub fetcher to be primary data provider for fundamentals (requires API key env var).
  * [ ] Map endpoints for company fundamentals, metrics, analyst targets.
* Acceptance:

  * With a valid API key, `FinnhubFetcher().get_financials("AAPL")` returns normalized fields.

---

### B.4 Tests (integration) (med)

* Tasks:

  * [ ] `tests/test_fetchers.py`: mock API responses using `responses` or `requests-mock` and assert normalized schema.
  * [ ] `tests/test_rules.py`: unit tests for each scoring function.
  * [ ] `tests/test_integration.py`: end-to-end run for a well known ticker (AAPL or TSLA) with mocked provider responses.
* Acceptance:

  * `pytest` passes locally.

---

### B.5 DCF quick optional module `valuation/dcf.py` (optional, med)

* Tasks:

  * [ ] Implement a small DCF calculator (optional) used by valuation checklist item (discount to DCF).
  * [ ] Use simple inputs: base FCF, growth schedule, WACC, terminal growth.
* Acceptance:

  * `dcf.compute_value(base_fcf, growths, wacc, terminal_g)` returns present value.

---

## Phase C — API, DB, CI, production features

### C.1 `api_server.py` (FastAPI) (med)

* Tasks:

  * [ ] Implement endpoint `GET /score/{symbol}` that calls orchestrator and returns JSON.
  * [ ] Add basic auth or rate limiting if exposed publicly.
* Acceptance:

  * `uvicorn src.api_server:app` and `GET /score/AAPL` returns JSON.

---

### C.2 `storage.py` (optional, low→med)

* Tasks:

  * [ ] Implement SQLite storage to save `symbol, timestamp, score_total, subscores, data_sources`.
  * [ ] Provide `query_history(symbol, n)` function.
* Acceptance:

  * Running CLI with `--persist` stores a record, query returns the saved row.

---

### C.3 CI + Docker (low)

* Tasks:

  * [ ] Create `Dockerfile` to run app (expose API optionally).
  * [ ] Create `.github/workflows/ci.yml` to run `pytest` and build Docker image.
* Acceptance:

  * GitHub Actions passes tests and builds image.

---

### C.4 Observability (low)

* Tasks:

  * [ ] Add logging (structured JSON) and error tracking hooks (Sentry optional).
* Acceptance:

  * Errors logged and include `symbol`, `time`, `provider`.

---

# 4) Scoring mapping: checklist → function names (so you implement exactly)

Use this mapping when implementing `rules.py`. Each checklist item maps to an atomic scorer.

**Financial & profitability**

* 收入增长 → `score_revenue_growth(revenue_cagr_3y, industry_cagr=None)`
* 毛利率/净利率 → `score_margin(gross_margin, industry_gross_margin=None)`
* 自由现金流 → `score_fcf(fcf_ttm, revenue_ttm)`
* ROIC vs WACC → `score_roic_vs_wacc(roic, wacc)`
* 负债水平 → `score_debt_level(total_debt, ebitda_ttm)`
* 股息/回购 → `score_dividend_buyback(dividend_yield, buyback_flag)`

**Valuation**

* P/E → `score_pe_vs_peer(pe_ttm, peer_pe_ttm)`
* EV/EBITDA → `score_ev_ebitda_vs_peer(ev_ebitda, peer_ev_ebitda)`
* P/B → `score_pb(pb)`
* PEG → `score_peg(pe_ttm, revenue_cagr_3y)`
* P/S → `score_ps(ps, peer_ps)`

**Moat / competitive**

* 护城河 proxies → `score_moat_proxies(gross_margin_vs_peer, r_and_d_ratio_vs_peer, patent_flag)`
* 市场份额 trend → `score_market_share_trend(market_share_history)` (optional)

**Market signals & risk**

* 情绪面 → `score_sentiment(price_to_book, price_drawdown)`
* 分析师预期 → `score_analyst_target(price, analyst_target)`
* 期权 IV → `score_options_iv(iv, sector_iv)`
* 技术指标 → `score_technical_support(historic_prices)`
* 黑天鹅 → `score_black_swan_flag(manual_flags)` — must be boolean/manual input or scraped headlines.

---

# 5) Config & thresholds (`config.yaml`)

Create a YAML file to store weights & thresholds so you never hardcode numbers.

Example snippet:

```yaml
weights:
  financial_quality: 0.30
  valuation: 0.25
  growth_momentum: 0.15
  moat: 0.15
  risk_liquidity: 0.15

thresholds:
  fcf_to_revenue_half: 0.5
  pe_vs_peer_good: 0.7
  pe_vs_peer_bad: 1.5
  net_debt_to_ebitda_good: 1.0
  net_debt_to_ebitda_bad: 4.0

providers:
  primary: finnhub
  backup: yfinance

cache:
  ttl_fundamentals: 86400  # seconds
  ttl_price: 60
```

---

# 6) Error handling & reliability rules (implement early)

* If a provider fails: fallback to next provider. Log provider fail and include `data_sources` in output.
* If critical fields (price, market\_cap, revenue) missing: return `confidence: "low"` and a partial score.
* Use exponential backoff for 429/5xx: `sleep = base * 2**attempt`.
* Cache all provider responses for at least a short TTL.

---

# 7) Testing checklist (must do before CI)

* [ ] Unit tests for all `rules.py` functions (edge cases)
* [ ] Unit tests for `normalizer` mapping functions
* [ ] Mocked fetcher tests: simulate provider JSON and assert normalized values
* [ ] Integration test: run `main.py --symbol AAPL` with a fixture provider and verify JSON schema fields exist
* [ ] API test: `GET /score/AAPL` returns `200` and valid JSON (if API implemented)

---

# 8) Acceptance criteria — what “done” looks like (MVP)

* CLI: `python main.py --symbol TSLA` prints a JSON payload with:

  * `symbol`, `price`, `currency`
  * `score_total` (0–100)
  * `subscores` object with 5 bucket scores
  * `diagnostics` array with per-check result objects `{item, value, score, comment}`
  * `confidence` (low/medium/high)
* All unit tests pass.
* Caching works (change provider responses, verify cached response is used).
* Missing fields produce `confidence: low` but the CLI does not crash.

---

# 9) Example JSON output (use as test expectation)

```json
{
  "symbol": "WOLF",
  "price": 1.88,
  "currency": "USD",
  "score_total": 41.2,
  "subscores": {
    "financial_quality": 22.5,
    "valuation": 55.0,
    "growth_momentum": 40.0,
    "moat": 30.0,
    "risk_liquidity": 25.0
  },
  "diagnostics": [
    {"item":"fcf_ttm","value":-2418000000,"score":0.0,"comment":"very negative FCF"},
    {"item":"pe_vs_peer","value":0.6,"score":1.0,"comment":"cheap vs peers"},
    {"item":"net_debt_to_ebitda","value":10.2,"score":0.0,"comment":"very high leverage"}
  ],
  "confidence":"medium",
  "data_sources":["finnhub","yfinance"],
  "timestamp":"2025-09-12T08:00:00Z"
}
```

---

# 10) Implementation roadmap (ordered steps you can follow now)

**Phase A (MVP)**

1. Create repo, `requirements.txt`, `config.yaml`. (skeleton)
2. Implement `base_fetcher` + `yfinance_fetcher`.
3. Implement `normalizer` + simple mapping.
4. Implement `scoring.rules` for core financial checks (FCF, margins, PE, debt).
5. Implement `scoring.engine` to aggregate and return JSON.
6. Implement `main.py` CLI and run end-to-end for 1 ticker.
7. Add unit tests for the above.

**Phase B (stability)**

1. Add caching (`cache.py`) and `utils.request_with_retry`.
2. Add `finnhub_fetcher` (requires API key env var).
3. Expand scoring rules to cover full checklist.
4. Add integration tests (mocked providers).
5. Add `storage.py` (persist scores).

**Phase C (production)**

1. Add FastAPI `api_server.py`.
2. Add Dockerfile and GitHub Actions CI.
3. Add Redis cache and Sentry (optional).
4. Add more providers and DCF valuation module.
5. Add dashboard (optional).

---

# Final notes & offer

* This plan is intentionally modular: you can stop at the MVP and still get immediate value.
* If you want, I can now **generate the repository skeleton** (files + minimal `main.py`, `yfinance_fetcher.py`, `rules.py` stubs and tests) and paste it here so you can copy/paste and run locally. Say “generate skeleton” and I’ll produce the files in the conversation.
