# trade-simulation — AI Stock Advisor CLI

An AI-powered stock recommendation tool that combines Yahoo Finance fundamentals with Claude's analysis to rank stocks by conviction.

---

## Setup

### 1. Clone and enter the project

```bash
git clone https://github.com/YOUR_USERNAME/trade-simulation.git
cd trade-simulation
```

### 2. Add your Anthropic API key

```bash
cp .env.example .env
# Edit .env and replace the placeholder with your real key
export ANTHROPIC_API_KEY="sk-ant-..."
```

Get a key at https://console.anthropic.com

### 3. Install dependencies (handled automatically by run.sh)

```bash
pip install -r requirements.txt
```

---

## Usage

### Using the helper script (recommended)

```bash
bash run.sh                          # Scan default 20-stock watchlist
bash run.sh --tickers NVDA AAPL MSFT # Analyze specific tickers
bash run.sh --top 3                  # Return only top 3 picks
bash run.sh --save output.json       # Save full analysis to JSON
```

### Running directly

```bash
python src/stock_advisor.py --tickers NVDA AAPL MSFT --top 3
```

---

## Sample Output

```
══════════════════════════════════════════════════════════════
  📈  AI STOCK RECOMMENDATIONS
  Analyzed 3 stocks  •  2025-05-27 14:32
══════════════════════════════════════════════════════════════

#1  🔥  NVDA — NVIDIA Corporation
    STRONG BUY  •  Medium-term  |  Analyst upside: +18.5%

    💡 NVIDIA's data center dominance and AI chip demand cycle
       show no signs of slowing, with forward earnings growth
       well above sector peers.

    Bull case:
      • Data center revenue growing 200%+ YoY driven by AI training demand
      • H100/H200 supply constrained — pricing power intact
      • Software moat via CUDA ecosystem locks in enterprise customers

    Risks:
      ⚠ Valuation stretched at 35x forward earnings
      ⚠ Export restrictions could limit China revenue

...

──────────────────────────────────────────────────────────────
📊 Market Context:
  AI infrastructure spending remains the dominant theme...
══════════════════════════════════════════════════════════════
⚠️  For informational purposes only. Not financial advice.
   Always do your own research before investing.
══════════════════════════════════════════════════════════════
```

---

## Default Watchlist

The tool scans 20 diversified US stocks across sectors:

| Sector | Tickers |
|---|---|
| Tech & AI | NVDA, MSFT, GOOGL, META, AAPL |
| Semiconductors | AMD, TSM, AVGO |
| Finance | JPM, V, BRK-B |
| Healthcare | LLY, UNH, JNJ |
| Energy | XOM, NEE |
| Consumer | AMZN, COST, WMT |
| Industrial | CAT |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ANTHROPIC_API_KEY not set` | Run `export ANTHROPIC_API_KEY=sk-ant-...` |
| `ModuleNotFoundError: yfinance` | Run `pip install yfinance anthropic` |
| `No data for ticker` | Ticker may be delisted or invalid |
| Rate limit error | Wait 60s and retry, or reduce `--top` to 3 |

---

**Disclaimer:** This tool is for informational and educational purposes only. It does NOT constitute financial advice, investment recommendations, or an offer to buy or sell any security. Always conduct your own due diligence and consult a qualified financial advisor before making any investment decisions. Past performance is not indicative of future results.
