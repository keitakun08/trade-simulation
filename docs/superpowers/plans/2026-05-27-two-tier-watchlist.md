# Two-Tier Watchlist Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the hardcoded `DEFAULT_WATCHLIST` with a two-tier system: hidden gems discovered dynamically via FMP screener, and a hardcoded benchmark list — each analyzed independently by Claude.

**Architecture:** `screen_hidden_gems()` calls FMP API to get ~40 small/mid-cap high-growth tickers, `fetch_all()` fetches yfinance data for each tier, `analyze_with_claude()` runs two separate Claude calls with tier-specific prompts, and `main()` branches on `--mode` to run one or both pipelines.

**Tech Stack:** Python 3.10+, `anthropic`, `yfinance`, `requests` (new), Financial Modeling Prep API (free tier)

---

## Files

| File | Change |
|---|---|
| `src/stock_advisor.py` | Primary changes — all new logic goes here |
| `requirements.txt` | Add `requests` |
| `.env.example` | Add `FMP_API_KEY` |
| `run.sh` | Add `FMP_API_KEY` check for hidden/both modes |

---

### Task 1: Add `requests` dependency and env vars

**Files:**
- Modify: `requirements.txt`
- Modify: `.env.example`
- Modify: `run.sh`

- [ ] **Step 1: Update requirements.txt**

```
anthropic
yfinance
requests
```

- [ ] **Step 2: Update .env.example**

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
FMP_API_KEY=your-fmp-key-here
```

- [ ] **Step 3: Update run.sh — add FMP_API_KEY check**

Replace the existing env check block:
```bash
if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
    echo "❌ Error: ANTHROPIC_API_KEY is not set."
    echo "   Run: export ANTHROPIC_API_KEY='sk-ant-...'"
    exit 1
fi
```
With:
```bash
if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
    echo "❌ Error: ANTHROPIC_API_KEY is not set."
    echo "   Run: export ANTHROPIC_API_KEY='sk-ant-...'"
    exit 1
fi

MODE="${1:-both}"
if [[ "$MODE" != "--mode" ]]; then
    MODE="both"
else
    MODE="$2"
fi

if [[ "$MODE" == "hidden" || "$MODE" == "both" ]]; then
    if [ -z "${FMP_API_KEY:-}" ]; then
        echo "❌ Error: FMP_API_KEY is not set (required for hidden gems mode)."
        echo "   Get a free key at: https://financialmodelingprep.com/developer/docs"
        echo "   Run: export FMP_API_KEY='your-key-here'"
        exit 1
    fi
fi
```

- [ ] **Step 4: Commit**

```bash
git add requirements.txt .env.example run.sh
git commit -m "feat: add requests dep and FMP_API_KEY env var"
```

---

### Task 2: Replace DEFAULT_WATCHLIST with BENCHMARK constant

**Files:**
- Modify: `src/stock_advisor.py` lines 26–44

- [ ] **Step 1: Replace the watchlist block**

Remove:
```python
# ─────────────────────────────────────────────
# DEFAULT WATCHLIST  (diversified, ~20 stocks)
# ─────────────────────────────────────────────
DEFAULT_WATCHLIST = [
    # Tech & AI
    "NVDA", "MSFT", "GOOGL", "META", "AAPL",
    # Semiconductors
    "AMD", "TSM", "AVGO",
    # Finance
    "JPM", "V", "BRK-B",
    # Healthcare
    "LLY", "UNH", "JNJ",
    # Energy
    "XOM", "NEE",
    # Consumer
    "AMZN", "COST", "WMT",
    # Industrial
    "CAT",
]
```

Add:
```python
# ─────────────────────────────────────────────
# BENCHMARK  (best-of-mainstream blue chips)
# ─────────────────────────────────────────────
BENCHMARK = [
    "NVDA", "MSFT", "GOOGL", "META", "AMZN",
    "AVGO", "TSM", "LLY", "JPM", "COST",
]
```

- [ ] **Step 2: Add `import requests` to the imports block**

After `import anthropic`, add:
```python
import requests
```

- [ ] **Step 3: Commit**

```bash
git add src/stock_advisor.py
git commit -m "feat: replace DEFAULT_WATCHLIST with BENCHMARK constant"
```

---

### Task 3: Add `screen_hidden_gems()` function

**Files:**
- Modify: `src/stock_advisor.py` — add after `fetch_all()`, before the `# CLAUDE ANALYSIS` section

- [ ] **Step 1: Add the screener function**

Insert this block after `fetch_all()` (after line 136):

```python
# ─────────────────────────────────────────────
# FMP SCREENER
# ─────────────────────────────────────────────

# S&P 500 tickers to exclude from hidden gems
_SP500_SAMPLE = {
    "AAPL","MSFT","AMZN","NVDA","GOOGL","GOOG","META","TSLA","BRK-B","JPM",
    "V","UNH","XOM","LLY","AVGO","JNJ","PG","MA","HD","MRK","COST","ABBV",
    "CVX","PEP","KO","ADBE","WMT","BAC","CRM","TMO","ACN","MCD","CSCO","ABT",
    "NFLX","AMD","TXN","DHR","NEE","INTC","PM","UPS","AMGN","RTX","QCOM",
    "HON","IBM","SPGI","GS","CAT","BLK","INTU","DE","ELV","SBUX","AXP",
    "NOW","GILD","MDLZ","C","PLD","REGN","ADI","VRTX","ISRG","SYK","MO",
    "ZTS","GE","CB","CI","BKNG","BDX","MMM","AON","SO","DUK","PGR","TJX",
    "BSX","LRCX","CME","EMR","ITW","APD","EQIX","MCO","SLB","WM","FIS","ICE",
    "CL","EW","NOC","FCX","HUM","IDXX","WELL","WMB","VLO","MPC","NSC","PSA",
    "TSM","AVGO",
}

def screen_hidden_gems(limit: int = 40) -> list[str]:
    """Screen for hidden gem candidates via FMP API."""
    api_key = os.environ.get("FMP_API_KEY")
    url = "https://financialmodelingprep.com/api/v3/stock-screener"
    params = {
        "marketCapMoreThan": 300_000_000,
        "marketCapLowerThan": 15_000_000_000,
        "revenueGrowthMoreThan": 20,
        "exchange": "NASDAQ,NYSE",
        "limit": limit * 2,  # fetch extra to account for S&P 500 exclusions
        "apikey": api_key,
    }
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, dict) and "Error Message" in data:
            print(f"  ❌ FMP API error: {data['Error Message']}")
            sys.exit(1)
        tickers = [
            item["symbol"] for item in data
            if item.get("symbol") and item["symbol"] not in _SP500_SAMPLE
        ]
        return tickers[:limit]
    except requests.RequestException as e:
        print(f"  ❌ FMP screener request failed: {e}")
        sys.exit(1)
```

- [ ] **Step 2: Commit**

```bash
git add src/stock_advisor.py
git commit -m "feat: add screen_hidden_gems() via FMP API"
```

---

### Task 4: Add tier-aware system prompts and update `analyze_with_claude()`

**Files:**
- Modify: `src/stock_advisor.py` — replace `SYSTEM_PROMPT` constant and `analyze_with_claude()`

- [ ] **Step 1: Replace the single SYSTEM_PROMPT with two tier-specific prompts**

Remove:
```python
SYSTEM_PROMPT = """You are an expert equity research analyst..."""
```

Add:
```python
SYSTEM_PROMPT_HIDDEN = """You are a contrarian equity research analyst specializing in undiscovered opportunities. Your job is to analyze a set of small and mid-cap US stocks that are NOT widely followed by mainstream investors, and rank them by their likelihood of significant price appreciation.

You are specifically looking for:
- Companies with strong revenue growth that Wall Street hasn't fully priced in
- Businesses in emerging sectors with long runways
- Stocks with low analyst coverage but strong fundamentals
- Early-stage but profitable or near-profitable companies

You consider multiple time horizons:
- Short-term (1–4 weeks): momentum, upcoming catalysts, news sentiment
- Medium-term (1–3 months): earnings growth, analyst upgrades, sector trends
- Long-term (6–12 months): valuation vs growth, competitive positioning, macro tailwinds

For each recommended stock provide:
1. A conviction rating: STRONG BUY / BUY / SPECULATIVE BUY
2. Primary investment horizon
3. Key bull case (2–3 bullet points)
4. Key risks (1–2 bullet points)
5. A concise one-sentence thesis explaining WHY this is a hidden gem

At the end, provide a brief "Market Context" note about the emerging themes you observed.

Be direct, specific, and honest. If a stock's data is weak, skip it.
Do NOT recommend stocks just to fill a quota.

Format your response as valid JSON with this structure:
{
  "recommendations": [
    {
      "rank": 1,
      "ticker": "XXX",
      "name": "Company Name",
      "conviction": "STRONG BUY",
      "horizon": "Medium-term",
      "thesis": "One sentence.",
      "bull_case": ["point 1", "point 2", "point 3"],
      "risks": ["risk 1", "risk 2"],
      "analyst_upside_pct": 12.5
    }
  ],
  "market_context": "Brief paragraph about emerging themes observed.",
  "stocks_reviewed": 40,
  "generated_at": "ISO timestamp"
}"""

SYSTEM_PROMPT_BENCHMARK = """You are an expert equity research analyst. Your job is to analyze a set of large-cap blue chip US stocks and rank them by their likelihood of price appreciation.

You consider multiple time horizons:
- Short-term (1–4 weeks): momentum, upcoming catalysts, news sentiment
- Medium-term (1–3 months): earnings growth, analyst upgrades, sector trends
- Long-term (6–12 months): valuation vs growth, competitive positioning, macro tailwinds

For each recommended stock provide:
1. A conviction rating: STRONG BUY / BUY / SPECULATIVE BUY
2. Primary investment horizon
3. Key bull case (2–3 bullet points)
4. Key risks (1–2 bullet points)
5. A concise one-sentence thesis

At the end, provide a brief "Market Context" note about sector trends you observed.

Be direct, specific, and honest. If the data is weak for a stock, say so.
Do NOT recommend stocks just to fill a quota.

Format your response as valid JSON with this structure:
{
  "recommendations": [
    {
      "rank": 1,
      "ticker": "XXX",
      "name": "Company Name",
      "conviction": "STRONG BUY",
      "horizon": "Medium-term",
      "thesis": "One sentence.",
      "bull_case": ["point 1", "point 2", "point 3"],
      "risks": ["risk 1", "risk 2"],
      "analyst_upside_pct": 12.5
    }
  ],
  "market_context": "Brief paragraph about sector trends observed.",
  "stocks_reviewed": 10,
  "generated_at": "ISO timestamp"
}"""
```

- [ ] **Step 2: Update `analyze_with_claude()` to accept `tier` parameter**

Replace:
```python
def analyze_with_claude(stock_data: list[dict], top_n: int) -> dict:
    """Send all stock data to Claude and get ranked recommendations."""
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

    valid = [s for s in stock_data if not s.get("error")]
    failed = [s["ticker"] for s in stock_data if s.get("error")]
    if failed:
        print(f"  ⚠️  Skipped (data unavailable): {', '.join(failed)}")

    user_message = f"""Here is the latest fundamental and news data for {len(valid)} US stocks.
Please analyze all of them and return your top {top_n} recommendations ranked by highest conviction.

STOCK DATA:
{json.dumps(valid, indent=2)}

Return only valid JSON. No markdown, no preamble."""

    print("  🤖 Claude is analyzing all stocks...\n")
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    raw = response.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)
```

With:
```python
def analyze_with_claude(stock_data: list[dict], top_n: int, tier: str = "benchmark") -> dict:
    """Send all stock data to Claude and get ranked recommendations."""
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

    valid = [s for s in stock_data if not s.get("error")]
    failed = [s["ticker"] for s in stock_data if s.get("error")]
    if failed:
        print(f"  ⚠️  Skipped (data unavailable): {', '.join(failed)}")

    system_prompt = SYSTEM_PROMPT_HIDDEN if tier == "hidden" else SYSTEM_PROMPT_BENCHMARK
    label = "hidden gems" if tier == "hidden" else "blue chip benchmarks"

    user_message = f"""Here is the latest fundamental and news data for {len(valid)} US stocks ({label}).
Please analyze all of them and return your top {top_n} recommendations ranked by highest conviction.

STOCK DATA:
{json.dumps(valid, indent=2)}

Return only valid JSON. No markdown, no preamble."""

    print(f"  🤖 Claude is analyzing {label}...\n")
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )

    raw = response.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)
```

- [ ] **Step 3: Commit**

```bash
git add src/stock_advisor.py
git commit -m "feat: add tier-specific system prompts and tier param to analyze_with_claude()"
```

---

### Task 5: Update `print_report()` to show tier title

**Files:**
- Modify: `src/stock_advisor.py` — `print_report()` function

- [ ] **Step 1: Add `title` parameter to `print_report()`**

Replace:
```python
def print_report(result: dict):
    recs = result.get("recommendations", [])
    context = result.get("market_context", "")
    reviewed = result.get("stocks_reviewed", "?")

    print("\n" + "═" * 62)
    print("  📈  AI STOCK RECOMMENDATIONS")
    print(f"  Analyzed {reviewed} stocks  •  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("═" * 62)
```

With:
```python
def print_report(result: dict, title: str = "AI STOCK RECOMMENDATIONS"):
    recs = result.get("recommendations", [])
    context = result.get("market_context", "")
    reviewed = result.get("stocks_reviewed", "?")

    print("\n" + "═" * 62)
    print(f"  📈  {title}")
    print(f"  Analyzed {reviewed} stocks  •  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("═" * 62)
```

- [ ] **Step 2: Commit**

```bash
git add src/stock_advisor.py
git commit -m "feat: add title param to print_report()"
```

---

### Task 6: Update `main()` — add `--mode` flag and two-tier pipeline

**Files:**
- Modify: `src/stock_advisor.py` — `main()` function

- [ ] **Step 1: Replace `main()` entirely**

Replace:
```python
def main():
    parser = argparse.ArgumentParser(description="AI Stock Recommendation Tool")
    parser.add_argument("--tickers", nargs="+", help="Custom list of tickers to analyze")
    parser.add_argument("--top", type=int, default=5, help="Number of top picks to return (default: 5)")
    parser.add_argument("--save", type=str, default=None, help="Save JSON output to file path")
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("❌ Error: ANTHROPIC_API_KEY environment variable not set.")
        print("   Run: export ANTHROPIC_API_KEY='sk-ant-...'")
        sys.exit(1)

    tickers = args.tickers or DEFAULT_WATCHLIST
    print(f"\n🔍 Fetching data for {len(tickers)} stocks...")

    stock_data = fetch_all(tickers)
    result = analyze_with_claude(stock_data, top_n=args.top)
    result["generated_at"] = datetime.now().isoformat()

    print_report(result)

    if args.save:
        save_json(result, args.save)
```

With:
```python
def main():
    parser = argparse.ArgumentParser(description="AI Stock Recommendation Tool")
    parser.add_argument("--tickers", nargs="+", help="Custom tickers (bypasses both tiers)")
    parser.add_argument("--top", type=int, default=5, help="Number of top picks per tier (default: 5)")
    parser.add_argument("--save", type=str, default=None, help="Save JSON output to file path")
    parser.add_argument(
        "--mode",
        choices=["hidden", "benchmark", "both"],
        default="both",
        help="Which tier to run (default: both)",
    )
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("❌ Error: ANTHROPIC_API_KEY environment variable not set.")
        print("   Run: export ANTHROPIC_API_KEY='sk-ant-...'")
        sys.exit(1)

    # ── Custom tickers mode (bypasses tiers) ──────────────────
    if args.tickers:
        print(f"\n🔍 Fetching data for {len(args.tickers)} custom stocks...")
        stock_data = fetch_all(args.tickers)
        result = analyze_with_claude(stock_data, top_n=args.top, tier="benchmark")
        result["generated_at"] = datetime.now().isoformat()
        print_report(result)
        if args.save:
            save_json(result, args.save)
        return

    # ── Hidden gems pipeline ───────────────────────────────────
    if args.mode in ("hidden", "both"):
        if not os.environ.get("FMP_API_KEY"):
            print("❌ Error: FMP_API_KEY is not set (required for hidden gems).")
            print("   Get a free key at: https://financialmodelingprep.com/developer/docs")
            print("   Run: export FMP_API_KEY='your-key'")
            sys.exit(1)
        print("\n🔎 Screening for hidden gems via FMP...")
        hidden_tickers = screen_hidden_gems(limit=40)
        print(f"  Found {len(hidden_tickers)} candidates. Fetching data...\n")
        hidden_data = fetch_all(hidden_tickers)
        hidden_result = analyze_with_claude(hidden_data, top_n=args.top, tier="hidden")
        hidden_result["generated_at"] = datetime.now().isoformat()
        print_report(hidden_result, title="HIDDEN GEMS — UNDISCOVERED PICKS")
        if args.save:
            save_json(hidden_result, args.save.replace(".json", "_hidden.json"))

    # ── Benchmark pipeline ────────────────────────────────────
    if args.mode in ("benchmark", "both"):
        print(f"\n🔍 Fetching data for {len(BENCHMARK)} benchmark stocks...")
        bench_data = fetch_all(BENCHMARK)
        bench_result = analyze_with_claude(bench_data, top_n=args.top, tier="benchmark")
        bench_result["generated_at"] = datetime.now().isoformat()
        print_report(bench_result, title="BENCHMARK — BEST OF MAINSTREAM")
        if args.save:
            save_json(bench_result, args.save.replace(".json", "_benchmark.json"))
```

- [ ] **Step 2: Verify no reference to `DEFAULT_WATCHLIST` remains**

```bash
grep -n "DEFAULT_WATCHLIST" src/stock_advisor.py
```
Expected: no output.

- [ ] **Step 3: Commit**

```bash
git add src/stock_advisor.py
git commit -m "feat: add --mode flag and two-tier pipeline to main()"
```

---

### Task 7: End-to-end smoke test

- [ ] **Step 1: Test benchmark mode (no FMP key needed)**

```bash
export ANTHROPIC_API_KEY="your-key"
python src/stock_advisor.py --mode benchmark --top 3
```
Expected: prints `BENCHMARK — BEST OF MAINSTREAM` report with 3 picks from NVDA/MSFT/GOOGL/etc.

- [ ] **Step 2: Test custom tickers still works**

```bash
python src/stock_advisor.py --tickers NVDA AAPL --top 2
```
Expected: prints `AI STOCK RECOMMENDATIONS` report with 2 picks.

- [ ] **Step 3: Test hidden gems mode (needs FMP key)**

```bash
export FMP_API_KEY="your-fmp-key"
python src/stock_advisor.py --mode hidden --top 5
```
Expected: prints `HIDDEN GEMS — UNDISCOVERED PICKS` report with 5 picks from screened small/mid-caps.

- [ ] **Step 4: Test both mode**

```bash
python src/stock_advisor.py --mode both --top 3
```
Expected: prints hidden gems report first, then benchmark report.

- [ ] **Step 5: Final commit and push**

```bash
git add -A
git commit -m "feat: two-tier watchlist — hidden gems via FMP + benchmark"
git push origin main
```
