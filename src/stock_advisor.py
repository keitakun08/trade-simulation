"""
stock_advisor.py
────────────────
AI-powered stock recommendation tool using Claude + Yahoo Finance.

Usage:
    python stock_advisor.py                  # Scan default watchlist
    python stock_advisor.py --tickers AAPL MSFT NVDA  # Custom tickers
    python stock_advisor.py --top 5          # Show top N picks (default: 5)

Requirements:
    pip install yfinance anthropic

Set your API key:
    export ANTHROPIC_API_KEY="sk-ant-..."
"""

import argparse
import os
import json
import sys
from datetime import datetime
import yfinance as yf
import anthropic

# ─────────────────────────────────────────────
# BENCHMARK  (best-of-mainstream blue chips)
# ─────────────────────────────────────────────
BENCHMARK = [
    "NVDA", "MSFT", "GOOGL", "META", "AMZN",
    "AVGO", "TSM", "LLY", "JPM", "COST",
]


# ─────────────────────────────────────────────
# DATA FETCHING
# ─────────────────────────────────────────────

def fetch_stock_data(ticker: str) -> dict:
    """Fetch key fundamentals and recent news for a single ticker."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        # Price & valuation
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        target_price  = info.get("targetMeanPrice")
        upside = None
        if current_price and target_price:
            upside = round((target_price - current_price) / current_price * 100, 1)

        # Earnings
        eps_trailing = info.get("trailingEps")
        eps_forward  = info.get("forwardEps")
        earnings_growth = info.get("earningsGrowth")
        revenue_growth  = info.get("revenueGrowth")

        # Analyst sentiment
        recommendation = info.get("recommendationKey", "n/a").upper()
        num_analysts   = info.get("numberOfAnalystOpinions", 0)

        # Momentum
        week52_high = info.get("fiftyTwoWeekHigh")
        week52_low  = info.get("fiftyTwoWeekLow")
        price_vs_52high = None
        if current_price and week52_high:
            price_vs_52high = round((current_price - week52_high) / week52_high * 100, 1)

        # Recent news headlines (up to 5)
        news_items = stock.news or []
        headlines = []
        for n in news_items[:5]:
            content = n.get("content", {})
            title = content.get("title") if isinstance(content, dict) else n.get("title", "")
            if title:
                headlines.append(title)

        # Upcoming earnings date
        try:
            cal = stock.calendar
            next_earnings = None
            if cal is not None and not cal.empty:
                if "Earnings Date" in cal.index:
                    val = cal.loc["Earnings Date"]
                    next_earnings = str(val.iloc[0]) if hasattr(val, "iloc") else str(val)
        except Exception:
            next_earnings = None

        return {
            "ticker": ticker,
            "name": info.get("shortName", ticker),
            "sector": info.get("sector", "Unknown"),
            "current_price": current_price,
            "analyst_target": target_price,
            "analyst_upside_pct": upside,
            "analyst_recommendation": recommendation,
            "num_analysts": num_analysts,
            "eps_trailing": eps_trailing,
            "eps_forward": eps_forward,
            "earnings_growth_yoy": earnings_growth,
            "revenue_growth_yoy": revenue_growth,
            "pe_forward": info.get("forwardPE"),
            "pe_trailing": info.get("trailingPE"),
            "market_cap_b": round(info.get("marketCap", 0) / 1e9, 1) if info.get("marketCap") else None,
            "pct_from_52w_high": price_vs_52high,
            "week52_low": week52_low,
            "week52_high": week52_high,
            "next_earnings_date": next_earnings,
            "recent_headlines": headlines,
            "error": None,
        }

    except Exception as e:
        return {"ticker": ticker, "error": str(e)}


def fetch_all(tickers: list[str]) -> list[dict]:
    results = []
    total = len(tickers)
    for i, t in enumerate(tickers, 1):
        print(f"  [{i}/{total}] Fetching {t}...", end="\r")
        results.append(fetch_stock_data(t))
    print(" " * 60, end="\r")  # clear line
    return results


# ─────────────────────────────────────────────
# FMP SCREENER
# ─────────────────────────────────────────────

# Broad universe of non-mainstream candidates across emerging sectors
_CANDIDATE_UNIVERSE = [
    # AI infrastructure (picks-and-shovels)
    "ALAB", "CRDO", "SMCI", "NTAP", "VRT", "WDFC",
    # Space & defense tech
    "RKLB", "LUNR", "ASTS", "ACHR", "JOBY", "LILM",
    # Nuclear & next-gen energy
    "OKLO", "SMR", "BWXT", "UUUU", "LEU", "NNE",
    # Quantum computing
    "IONQ", "RGTI", "QUBT", "QBTS",
    # AI drug discovery & biotech
    "RXRX", "SDGR", "EXAI", "ABSI", "TMDX", "NTRA",
    # Cancer / specialty biotech
    "SMMT", "LEGN", "JANX", "KYMR", "RVMD", "AGEN",
    # Fintech & payments infrastructure
    "AFRM", "UPST", "DAVE", "NRDS", "OPEN", "HOOD",
    # Cybersecurity (non-mainstream)
    "ZTNA", "AMPX", "MNDT", "SAIC", "CACI", "KTOS",
    # Climate tech & grid
    "STEM", "FLUX", "AMPX", "SPWR", "ENVX", "AEYE",
    # Consumer & retail disruptors
    "HIMS", "DOCN", "RDFN", "BIRD", "RENT", "LOVE",
    # Industrial & robotics
    "NNDM", "VELO", "ROBO", "ACMR", "IPGP", "MKFG",
    # Emerging markets / unique biz models
    "DUOL", "APP", "CELH", "SOUN", "BBAI", "ARQQ",
    # Healthcare services
    "DOCS", "ALHC", "ACCD", "GDRX", "ONEM", "TALK",
    # Semiconductors (non-S&P500)
    "WOLF", "FORM", "PLAB", "ONTO", "COHU", "AEHR",
]

def screen_hidden_gems(limit: int = 40) -> list[str]:
    """Screen candidate universe via yfinance — filter by market cap and revenue growth."""
    print("  Screening candidate universe with yfinance filters...")
    qualified = []
    total = len(_CANDIDATE_UNIVERSE)
    for i, ticker in enumerate(_CANDIDATE_UNIVERSE, 1):
        print(f"  [{i}/{total}] Screening {ticker}...", end="\r")
        try:
            info = yf.Ticker(ticker).info
            market_cap = info.get("marketCap") or 0
            rev_growth = info.get("revenueGrowth") or 0
            # Filter: $300M–$15B market cap, any positive revenue growth
            if 300_000_000 <= market_cap <= 15_000_000_000 and rev_growth > 0:
                qualified.append(ticker)
            if len(qualified) >= limit:
                break
        except Exception:
            continue
    print(" " * 60, end="\r")
    return qualified[:limit]


# ─────────────────────────────────────────────
# CLAUDE ANALYSIS
# ─────────────────────────────────────────────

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
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)


# ─────────────────────────────────────────────
# DISPLAY
# ─────────────────────────────────────────────

CONVICTION_EMOJI = {
    "STRONG BUY": "🔥",
    "BUY": "✅",
    "SPECULATIVE BUY": "⚡",
}

def print_report(result: dict, title: str = "AI STOCK RECOMMENDATIONS"):
    recs = result.get("recommendations", [])
    context = result.get("market_context", "")
    reviewed = result.get("stocks_reviewed", "?")

    print("\n" + "═" * 62)
    print(f"  📈  {title}")
    print(f"  Analyzed {reviewed} stocks  •  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("═" * 62)

    for r in recs:
        emoji = CONVICTION_EMOJI.get(r.get("conviction", ""), "📌")
        upside = r.get("analyst_upside_pct")
        upside_str = f"  |  Analyst upside: +{upside}%" if upside else ""
        print(f"\n#{r['rank']}  {emoji}  {r['ticker']} — {r['name']}")
        print(f"    {r['conviction']}  •  {r['horizon']}{upside_str}")
        print(f"\n    💡 {r['thesis']}")
        print("\n    Bull case:")
        for b in r.get("bull_case", []):
            print(f"      • {b}")
        print("\n    Risks:")
        for risk in r.get("risks", []):
            print(f"      ⚠ {risk}")
        print()

    if context:
        print("─" * 62)
        print("📊 Market Context:")
        # Word-wrap the context
        words = context.split()
        line = "  "
        for w in words:
            if len(line) + len(w) > 60:
                print(line)
                line = "  " + w + " "
            else:
                line += w + " "
        if line.strip():
            print(line)

    print("\n" + "═" * 62)
    print("⚠️  For informational purposes only. Not financial advice.")
    print("   Always do your own research before investing.")
    print("═" * 62 + "\n")


def save_json(result: dict, path: str):
    with open(path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"  💾 Full analysis saved to: {path}")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="AI Stock Recommendation Tool")
    parser.add_argument("--tickers", nargs="+", help="Custom tickers (bypasses both tiers)")
    parser.add_argument("--top", type=int, default=5, help="Number of top picks per tier (default: 5)")
    parser.add_argument("--save", type=str, default=None, help="Save JSON output to file path")
    parser.add_argument(
        "--mode",
        choices=["hidden", "benchmark", "both"],
        default="both",
        help="Which tier to run: hidden, benchmark, or both (default: both)",
    )
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("❌ Error: ANTHROPIC_API_KEY environment variable not set.")
        print("   Run: export ANTHROPIC_API_KEY='sk-ant-...'")
        sys.exit(1)

    # ── Custom tickers mode (bypasses tiers) ──────────────────────────────
    if args.tickers:
        print(f"\n🔍 Fetching data for {len(args.tickers)} custom stocks...")
        stock_data = fetch_all(args.tickers)
        result = analyze_with_claude(stock_data, top_n=args.top, tier="benchmark")
        result["generated_at"] = datetime.now().isoformat()
        print_report(result)
        if args.save:
            save_json(result, args.save)
        return

    # ── Hidden gems pipeline ───────────────────────────────────────────────
    if args.mode in ("hidden", "both"):
        print("\n🔎 Screening for hidden gems...")
        hidden_tickers = screen_hidden_gems(limit=40)
        print(f"  Found {len(hidden_tickers)} candidates. Fetching data...\n")
        hidden_data = fetch_all(hidden_tickers)
        hidden_result = analyze_with_claude(hidden_data, top_n=args.top, tier="hidden")
        hidden_result["generated_at"] = datetime.now().isoformat()
        print_report(hidden_result, title="HIDDEN GEMS — UNDISCOVERED PICKS")
        if args.save:
            save_json(hidden_result, args.save.replace(".json", "_hidden.json"))

    # ── Benchmark pipeline ─────────────────────────────────────────────────
    if args.mode in ("benchmark", "both"):
        print(f"\n🔍 Fetching data for {len(BENCHMARK)} benchmark stocks...")
        bench_data = fetch_all(BENCHMARK)
        bench_result = analyze_with_claude(bench_data, top_n=args.top, tier="benchmark")
        bench_result["generated_at"] = datetime.now().isoformat()
        print_report(bench_result, title="BENCHMARK — BEST OF MAINSTREAM")
        if args.save:
            save_json(bench_result, args.save.replace(".json", "_benchmark.json"))


if __name__ == "__main__":
    main()
