# Two-Tier Dynamic Watchlist Design

**Date:** 2026-05-27
**Status:** Approved

---

## Overview

Replace the hardcoded `DEFAULT_WATCHLIST` with a two-tier system:
- **Hidden Gems** — dynamically discovered via FMP screener, analyzed for under-the-radar value
- **Benchmark** — hardcoded blue chips, analyzed independently as a reference point

The two tiers run completely independently — separate data fetches, separate Claude calls, separate ranked reports.

---

## Flow

```
Hidden Gems:  FMP Screener → yfinance fetch → Claude analysis → ranked report
Benchmark:    Hardcoded list → yfinance fetch → Claude analysis → ranked report
```

---

## Hidden Gems Pipeline

### 1. FMP Screener (`screen_hidden_gems()`)
- Calls Financial Modeling Prep `/stock-screener` endpoint
- Filters:
  - Market cap: $300M – $15B
  - Revenue growth YoY: > 20%
  - Exchange: NASDAQ or NYSE
  - Exclude S&P 500 constituents
- Returns ~40 ticker symbols
- Requires `FMP_API_KEY` env var (free tier: 250 req/day)

### 2. yfinance Fetch
- Reuses existing `fetch_all()` — no changes needed
- Fetches fundamentals + news for all ~40 screened tickers

### 3. Claude Analysis
- Uses existing `analyze_with_claude()` with `tier="hidden"` parameter
- System prompt framed as: *"find hidden value, rank undiscovered gems"*
- Returns top 5 picks

---

## Benchmark Pipeline

### 1. Hardcoded List
```python
BENCHMARK = [
    "NVDA", "MSFT", "GOOGL", "META", "AMZN",
    "AVGO", "TSM", "LLY", "JPM", "COST",
]
```

### 2. yfinance Fetch
- Same `fetch_all()` call

### 3. Claude Analysis
- Same `analyze_with_claude()` with `tier="benchmark"`
- System prompt framed as: *"rank the best blue chips"*
- Returns top 5 picks

---

## CLI Interface

```bash
bash run.sh                   # both tiers (default)
bash run.sh --mode hidden     # hidden gems only
bash run.sh --mode benchmark  # benchmark only
bash run.sh --tickers X Y Z   # custom list, bypasses both tiers
```

New `--mode` argument added to `argparse`. Default: `both`.

---

## Code Changes

**`src/stock_advisor.py`:**
- Remove `DEFAULT_WATCHLIST`
- Add `BENCHMARK` constant
- Add `FMP_API_KEY` env check when mode includes hidden
- Add `screen_hidden_gems() -> list[str]` function
- Add `tier: str` parameter to `analyze_with_claude()`
- Add tier-specific system prompt framing
- Update `main()` to branch on `--mode`
- Update `print_report()` to accept a title/label per tier

**`requirements.txt`:** add `requests` (for FMP API call)

**`.env.example`:** add `FMP_API_KEY=your-fmp-key-here`

**`run.sh`:** add `FMP_API_KEY` check when running hidden gems mode

---

## Environment Variables

| Variable | Required for | Where to get |
|---|---|---|
| `ANTHROPIC_API_KEY` | All modes | console.anthropic.com |
| `FMP_API_KEY` | `hidden`, `both` | financialmodelingprep.com (free) |

---

## Out of Scope

- No cross-tier ranking or comparison
- No database/persistence of screener results
- No scheduling or cron — manual runs only
- Phase 2 web UI not affected by this change
