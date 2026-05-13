"""
enrich.py — Enrich articles with sentiment, topics, entities.
Uses OpenAI GPT-4o-mini (real mode) or fast mock enrichment.
"""
import json, logging, time, random

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a news analysis assistant.
Given a news article title and description, return a JSON object with:
{
  "sentiment_score": <float 0.0-1.0, where 1.0 = very positive>,
  "sentiment_label": <"positive"|"negative"|"neutral">,
  "topics": [<up to 3 topic keywords>],
  "entities": [<up to 4 named entities: companies, people, places>],
  "read_time_min": <estimated reading time in minutes, integer>
}
Return ONLY valid JSON. No markdown. No explanation."""


def enrich_real(article: dict, client, model: str = "gpt-4o-mini") -> dict:
    """Call OpenAI API to enrich one article."""
    prompt = (f"Title: {article['title']}\n"
              f"Description: {article.get('description','')}")
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt}
            ],
            max_tokens=200,
            temperature=0.2,
        )
        raw  = response.choices[0].message.content.strip()
        data = json.loads(raw)

        article["sentiment_score"] = float(data.get("sentiment_score", 0.5))
        article["sentiment_label"] = str(data.get("sentiment_label", "neutral"))
        article["topics"]          = data.get("topics",   [])[:3]
        article["entities"]        = data.get("entities", [])[:4]
        article["read_time_min"]   = int(data.get("read_time_min", 3))
        article["enriched"]        = True

    except Exception as e:
        logger.warning(f"  LLM enrichment failed for '{article['title'][:40]}': {e}")
        article = _mock_enrich_one(article)

    return article


def _mock_enrich_one(article: dict) -> dict:
    """Fast deterministic mock enrichment — used in mock mode."""
    title = article.get("title", "").lower()

    if any(w in title for w in ["surge","launch","record","break","new","first","win"]):
        score, label = 0.78, "positive"
    elif any(w in title for w in ["fall","drop","loss","crisis","fail","cut","decline"]):
        score, label = 0.22, "negative"
    else:
        score, label = 0.52, "neutral"

    # Add small random noise
    score = round(max(0.05, min(0.95, score + random.uniform(-0.08, 0.08))), 3)

    cat_topics = {
        "technology": ["AI","cloud computing","cybersecurity"],
        "business":   ["economy","markets","startups"],
        "science":    ["research","climate","biotech"],
        "health":     ["public health","pharma","mental health"],
        "general":    ["technology","society","environment"],
    }
    cat_entities = {
        "technology": ["OpenAI","Google","Microsoft","Nvidia"],
        "business":   ["Federal Reserve","Amazon","S&P 500","Wall Street"],
        "science":    ["NASA","WHO","CRISPR","MIT"],
        "health":     ["FDA","WHO","CDC","Moderna"],
        "general":    ["United Nations","IEA","Reuters","Bloomberg"],
    }

    cat = article.get("category","general")
    article["sentiment_score"] = score
    article["sentiment_label"] = label
    article["topics"]          = cat_topics.get(cat,  ["news","global","trends"])
    article["entities"]        = cat_entities.get(cat,["Reuters","Bloomberg"])
    article["read_time_min"]   = random.randint(2, 8)
    article["enriched"]        = True
    return article


def enrich_batch(articles: list[dict],
                 api_key: str = "",
                 use_real: bool = False,
                 model:  str = "gpt-4o-mini",
                 batch_size: int = 10) -> list[dict]:
    """
    Enrich all articles.
    In mock mode: instant local enrichment.
    In real mode: calls OpenAI in batches with rate-limit handling.
    """
    if use_real and api_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
        except ImportError:
            logger.warning("openai package not installed — falling back to mock enrichment")
            return [_mock_enrich_one(a) for a in articles]

        enriched = []
        for i, art in enumerate(articles):
            if art.get("enriched"):
                enriched.append(art)
                continue
            enriched.append(enrich_real(art, client, model))
            if (i + 1) % batch_size == 0:
                logger.info(f"  Enriched {i+1}/{len(articles)} articles…")
                time.sleep(0.5)   # gentle rate-limit buffer
        return enriched
    else:
        logger.info(f"  Mock enrichment — {len(articles)} articles")
        return [
            a if a.get("enriched") else _mock_enrich_one(a)
            for a in articles
        ]
