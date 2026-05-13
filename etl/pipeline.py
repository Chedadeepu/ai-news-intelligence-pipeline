"""
pipeline.py — main pipeline orchestrator.
Runs the full Extract → Enrich → Load cycle.

Usage:
    python pipeline.py              # run once
    python pipeline.py --dry-run    # extract only, no DB writes
"""
import argparse
import logging
import time
from datetime import datetime

from config import config
from db import (
    get_unenriched_articles,
    log_pipeline_run,
    start_pipeline_run,
    upsert_articles,
    upsert_enriched,
)
from enrich import enrich_batch
from extract import extract_all

# ── Logging setup ─────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def run_pipeline(dry_run: bool = False) -> dict:
    """
    Full pipeline run:
      1. EXTRACT  — fetch articles from NewsAPI
      2. LOAD RAW — upsert into raw_articles
      3. ENRICH   — call OpenAI on unenriched articles
      4. LOAD LLM — upsert into raw_llm_enriched
      5. LOG      — write audit row to pipeline_runs

    Returns summary dict.
    """
    start = time.time()
    run_id = None if dry_run else start_pipeline_run()

    logger.info("=" * 60)
    logger.info(f"PIPELINE START  {'(DRY RUN)' if dry_run else f'run_id={run_id}'}")
    logger.info(f"Keywords:  {len(config.search_keywords)}")
    logger.info(f"Lookback:  {config.lookback_hours} hours")
    logger.info("=" * 60)

    total_fetched = 0
    total_enriched = 0
    total_skipped = 0
    total_errors = 0

    try:
        # ── STEP 1: EXTRACT ───────────────────────────────────
        logger.info("STEP 1 — Extracting articles from NewsAPI...")
        articles = extract_all()
        total_fetched = len(articles)
        logger.info(f"  Fetched {total_fetched} unique articles")

        if dry_run:
            logger.info("DRY RUN — skipping DB writes")
            for a in articles[:3]:
                logger.info(f"  Sample: [{a['source_name']}] {a['title'][:80]}")
            return {"status": "dry_run", "articles": total_fetched}

        # ── STEP 2: LOAD RAW ──────────────────────────────────
        logger.info("STEP 2 — Loading raw articles to PostgreSQL...")
        inserted = upsert_articles(articles)
        total_skipped = total_fetched - inserted
        logger.info(f"  Inserted: {inserted}  Skipped (duplicate): {total_skipped}")

        # ── STEP 3: ENRICH ────────────────────────────────────
        logger.info("STEP 3 — Fetching unenriched articles for LLM...")
        to_enrich = get_unenriched_articles(limit=config.articles_per_keyword * len(config.search_keywords))
        logger.info(f"  {len(to_enrich)} articles need enrichment")

        if to_enrich:
            logger.info(f"STEP 3 — Enriching {len(to_enrich)} articles with {config.openai_model}...")

            # Process in batches
            all_enriched = []
            for i in range(0, len(to_enrich), config.batch_size):
                batch = to_enrich[i:i + config.batch_size]
                batch_num = i // config.batch_size + 1
                total_batches = (len(to_enrich) + config.batch_size - 1) // config.batch_size
                logger.info(f"  Batch {batch_num}/{total_batches} ({len(batch)} articles)...")

                enriched, errors = enrich_batch(batch)
                all_enriched.extend(enriched)
                total_errors += errors

            # ── STEP 4: LOAD LLM ──────────────────────────────
            logger.info("STEP 4 — Loading enriched data to PostgreSQL...")
            total_enriched = upsert_enriched(all_enriched)
        else:
            logger.info("  No new articles to enrich — all up to date")

        # ── STEP 5: LOG ───────────────────────────────────────
        duration = round(time.time() - start, 2)
        log_pipeline_run(
            run_id=run_id,
            articles_fetched=total_fetched,
            articles_enriched=total_enriched,
            articles_skipped=total_skipped,
            errors=total_errors,
            duration_seconds=duration,
            status="success",
        )

        logger.info("=" * 60)
        logger.info("PIPELINE COMPLETE")
        logger.info(f"  Articles fetched:   {total_fetched}")
        logger.info(f"  Articles enriched:  {total_enriched}")
        logger.info(f"  Duplicates skipped: {total_skipped}")
        logger.info(f"  Errors:             {total_errors}")
        logger.info(f"  Duration:           {duration}s")
        logger.info("=" * 60)

        return {
            "status":   "success",
            "run_id":   run_id,
            "fetched":  total_fetched,
            "enriched": total_enriched,
            "skipped":  total_skipped,
            "errors":   total_errors,
            "duration": duration,
        }

    except Exception as e:
        duration = round(time.time() - start, 2)
        logger.error(f"PIPELINE FAILED: {e}", exc_info=True)

        if run_id:
            log_pipeline_run(
                run_id=run_id,
                articles_fetched=total_fetched,
                articles_enriched=total_enriched,
                articles_skipped=total_skipped,
                errors=total_errors + 1,
                duration_seconds=duration,
                status="failed",
                error_message=str(e),
            )

        return {"status": "failed", "error": str(e)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI News Intelligence Pipeline")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch articles but skip DB writes and LLM calls",
    )
    args = parser.parse_args()

    config.validate()
    result = run_pipeline(dry_run=args.dry_run)

    if result["status"] == "failed":
        exit(1)
