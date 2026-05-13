"""
====================================================================
  AI-Powered News Intelligence Pipeline
  Author  : Saiteja Chedadeepu
  GitHub  : https://github.com/Chedadeepu
====================================================================
  MOCK MODE  (default — zero setup, runs in ~5 seconds)
    python pipeline.py

  REAL MODE  (add API keys to .env)
    python pipeline.py --real

  RE-ANALYSE existing DB data
    python pipeline.py --analyze
====================================================================
"""

import sys, os, logging, argparse
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.join("outputs","pipeline.log"), mode="a"),
    ]
)
logger = logging.getLogger(__name__)
os.makedirs(os.path.join("outputs","charts"), exist_ok=True)


def run_pipeline(force_real=False, analyze_only=False):
    from etl.config   import (MOCK_MODE, USE_REAL_NEWS, USE_REAL_LLM,
                               NEWS_API_KEY, OPENAI_KEY,
                               NEWS_CATEGORIES, ARTICLES_PER_RUN, LLM_MODEL)
    from etl.db       import init_db, upsert_articles, log_run, fetch_all
    from etl.extract  import extract
    from etl.enrich   import enrich_batch
    from analysis.analyze import run_analysis

    use_real = force_real or (not MOCK_MODE)
    mode_tag = "REAL" if use_real else "MOCK"

    print("\n" + "="*64)
    print(f"  AI News Intelligence Pipeline  [{mode_tag} MODE]")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*64)

    if not use_real:
        print("""
  Running in MOCK MODE — no API keys required.
  Generates realistic news articles with LLM-style enrichment.
  To use real data: add keys to .env then run --real
""")

    print("  [1/4] Initialising database…")
    init_db()

    if analyze_only:
        print("  [2-3/4] Skipped — re-running analysis on existing data")
        articles = fetch_all()
    else:
        print(f"\n  [2/4] Extracting articles…")
        raw = extract(
            categories=NEWS_CATEGORIES,
            api_key=NEWS_API_KEY,
            articles_per_run=ARTICLES_PER_RUN,
            use_real=(use_real and USE_REAL_NEWS),
        )
        print(f"  Fetched: {len(raw)} articles")

        print(f"\n  [3/4] Enriching with LLM…")
        enriched = enrich_batch(
            articles=raw,
            api_key=OPENAI_KEY,
            use_real=(use_real and USE_REAL_LLM),
            model=LLM_MODEL,
        )
        print(f"  Enriched: {len(enriched)} articles")

        loaded = upsert_articles(enriched)
        log_run(fetched=len(raw), loaded=loaded, mode=mode_tag)
        articles = fetch_all()

    print(f"\n  [4/4] Analysing {len(articles)} articles…")
    summary = run_analysis(articles)

    print("\n" + "="*64)
    print("  PIPELINE COMPLETE — Results")
    print("="*64)
    print(f"""
  Total articles         : {summary.get('total_articles',0)}
  Avg sentiment score    : {summary.get('avg_sentiment',0.0):.3f}
  Positive               : {summary.get('pct_positive',0):.1f}%
  Negative               : {summary.get('pct_negative',0):.1f}%
  Top entity             : {summary.get('top_entity','—')}
  Top topic              : {summary.get('top_topic','—')}
""")
    print("  Articles by category:")
    for cat, cnt in sorted(summary.get("categories",{}).items(), key=lambda x: -x[1]):
        print(f"    {cat:<14}: {cnt:>3}  {'█'*(cnt//2)}")

    if summary.get("anova_p") is not None:
        p = summary["anova_p"]
        print(f"\n  ANOVA p-value : {p:.4f}  "
              f"({'Significant ✓' if p<0.05 else 'Not significant'})")

    print(f"""
  Outputs
  ─────────────────────────────────────────────────────────
  outputs/charts/           ← 8 PNG charts (auto-generated)
  outputs/dashboard.html    ← Interactive Plotly dashboard
  outputs/pipeline.log      ← Run log
  outputs/news_pipeline.db  ← SQLite database
""")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--real",    action="store_true",
                    help="Use real NewsAPI + OpenAI (keys in .env)")
    ap.add_argument("--analyze", action="store_true",
                    help="Re-run analysis on existing data only")
    args = ap.parse_args()
    run_pipeline(force_real=args.real, analyze_only=args.analyze)
