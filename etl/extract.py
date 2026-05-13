"""
extract.py — Fetch articles from NewsAPI (or mock data if no key).
"""
import logging, hashlib
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

def _article_id(url: str) -> str:
    return "ART-" + hashlib.md5(url.encode()).hexdigest()[:10].upper()

def fetch_real(category: str, api_key: str, page_size: int = 10) -> list[dict]:
    """Pull articles from NewsAPI for one category."""
    try:
        import requests
    except ImportError:
        logger.error("requests not installed — pip install requests")
        return []

    url      = "https://newsapi.org/v2/top-headlines"
    from_dt  = (datetime.utcnow() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    params   = {
        "category": category,
        "language": "en",
        "pageSize": page_size,
        "from":     from_dt,
        "apiKey":   api_key,
    }

    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data     = resp.json()
    articles = data.get("articles", [])

    cleaned = []
    for a in articles:
        if not a.get("title") or a["title"] == "[Removed]":
            continue
        cleaned.append({
            "article_id":   _article_id(a.get("url", "")),
            "title":        (a.get("title") or "")[:500],
            "description":  (a.get("description") or "")[:1000],
            "source_name":  (a.get("source", {}).get("name") or "Unknown")[:200],
            "category":     category,
            "published_at": (a.get("publishedAt") or
                             datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")),
            "url":          (a.get("url") or "")[:500],
            "enriched":     False,
        })
    logger.info(f"  NewsAPI [{category}] → {len(cleaned)} articles")
    return cleaned


def fetch_mock(n_per_category: int = 10) -> list[dict]:
    """Return mock articles — identical schema to real articles."""
    from etl.mock_data import generate_articles
    articles = generate_articles(n_per_category * 5)
    logger.info(f"  Mock mode → {len(articles)} articles generated")
    return articles


def extract(categories: list[str], api_key: str = "",
            articles_per_run: int = 50,
            use_real: bool = False) -> list[dict]:
    """
    Main extract function.
    Returns a deduplicated list of article dicts ready for enrichment.
    """
    if use_real and api_key:
        all_articles = []
        per_cat = max(1, articles_per_run // len(categories))
        for cat in categories:
            try:
                all_articles.extend(fetch_real(cat, api_key, per_cat))
            except Exception as e:
                logger.warning(f"  NewsAPI [{cat}] failed: {e}")
        return all_articles
    else:
        return fetch_mock(articles_per_run // 5)
