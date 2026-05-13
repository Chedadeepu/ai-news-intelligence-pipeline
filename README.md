# AI-Powered News Intelligence Pipeline

**Author:** Saiteja Chedadeepu | [GitHub](https://github.com/Chedadeepu) | [LinkedIn](https://linkedin.com/in/saitejachedadeepu)

An end-to-end data engineering pipeline that fetches news articles, enriches them with LLM-powered sentiment analysis and named entity extraction, stores results in SQLite/PostgreSQL, and generates a live analytics dashboard.

> **Runs instantly in MOCK MODE — zero API keys required.**  
> Add keys to `.env` to switch to live NewsAPI + OpenAI enrichment.

---

## Pipeline Architecture

```
NewsAPI (or Mock)          OpenAI GPT-4o-mini (or Mock)
      │                              │
      ▼                              ▼
  extract.py  ──────────────►  enrich.py
  (fetch raw articles)        (sentiment, topics, entities)
      │
      ▼
   db.py  (SQLite / PostgreSQL)
      │
      ▼
 analyze.py  →  8 PNG charts  +  interactive dashboard.html
```

---

## Run Results (Mock Mode)

| Metric | Value |
|--------|-------|
| Articles processed | 50 |
| Avg sentiment score | 0.61 (slightly positive) |
| Positive articles | 60.0% |
| Negative articles | 24.0% |
| Top entity | ChatGPT |
| Top topic | cloud computing |

---

## Tech Stack

| Layer | Tools |
|-------|-------|
| Extraction | Python, requests, NewsAPI |
| Enrichment | OpenAI GPT-4o-mini (JSON structured output) |
| Storage | SQLite (default) / PostgreSQL (optional) |
| Analysis | Pandas, Matplotlib, Seaborn, SciPy |
| Dashboard | Plotly (interactive HTML) |
| Config | python-dotenv |

---

## Project Structure

```
ai-news-intelligence-pipeline/
├── pipeline.py                   ← Main entry point (run this)
├── requirements.txt
├── README.md
├── .env.example                  ← Copy to .env and add your keys
├── .gitignore
├── etl/
│   ├── config.py                 ← All settings + env var loading
│   ├── mock_data.py              ← Realistic article generator (no API)
│   ├── extract.py                ← NewsAPI extraction + mock fallback
│   ├── enrich.py                 ← OpenAI enrichment + mock fallback
│   └── db.py                     ← SQLite / PostgreSQL abstraction
├── analysis/
│   └── analyze.py                ← Charts + Plotly dashboard
└── outputs/
    ├── charts/                   ← 8 PNG charts (auto-generated)
    ├── dashboard.html            ← Interactive Plotly dashboard
    ├── news_pipeline.db          ← SQLite database
    └── pipeline.log              ← Run log
```

---

## How to Run

```bash
# 1. Clone
git clone https://github.com/Chedadeepu/ai-news-intelligence-pipeline.git
cd ai-news-intelligence-pipeline

# 2. Install
pip install -r requirements.txt

# 3a. Run instantly — MOCK MODE (no keys needed)
python pipeline.py

# 3b. Re-run analysis on existing data
python pipeline.py --analyze

# 3c. REAL MODE (add keys to .env first)
cp .env.example .env
# Edit .env → add NEWS_API_KEY and OPENAI_API_KEY
pip install openai
python pipeline.py --real

# 4. Open the dashboard
open outputs/dashboard.html
```

---

## Switching to Real Mode

| Step | Action |
|------|--------|
| 1 | Get a **free** NewsAPI key at [newsapi.org](https://newsapi.org) |
| 2 | Get an OpenAI key at [platform.openai.com](https://platform.openai.com) |
| 3 | `cp .env.example .env` → paste both keys |
| 4 | `pip install openai` |
| 5 | `python pipeline.py --real` |

**Cost:** GPT-4o-mini costs ~$0.002 per 100 articles → daily runs cost **< $0.10/month**.

---

## Charts Generated

| File | Description |
|------|-------------|
| `01_articles_by_category.png` | Volume breakdown by news category |
| `02_sentiment_distribution.png` | Sentiment labels + score histogram |
| `03_sentiment_by_category.png` | Box plot — sentiment per category |
| `04_top_sources.png` | Top 10 news sources by article count |
| `05_top_entities.png` | Most-mentioned companies, people, places |
| `06_top_topics.png` | Top topics extracted by LLM |
| `07_sentiment_trend.png` | Daily sentiment + volume time series |
| `08_read_time.png` | Read time distribution and by category |

---

## Scheduling with Cron (daily runs)

```bash
# Run pipeline every day at 8 AM
crontab -e
# Add:
0 8 * * * cd /path/to/ai-news-pipeline && python pipeline.py --real
```

---

## PostgreSQL Setup (optional)

```bash
# Create database
createdb news_pipeline

# Update .env:
DB_TYPE=postgres
DB_HOST=localhost
DB_PORT=5432
DB_NAME=news_pipeline
DB_USER=postgres
DB_PASSWORD=your_password

pip install psycopg2-binary
python pipeline.py
```

---

## Key Engineering Concepts Demonstrated

| Concept | Implementation |
|---------|---------------|
| **ETL pipeline** | Modular extract → enrich → load → analyse |
| **LLM integration** | OpenAI structured JSON output for entity/sentiment extraction |
| **Incremental loading** | Deduplication via `article_id` — never re-loads seen articles |
| **Mock/Real mode** | Same schema, same code path, switchable via config |
| **Database abstraction** | Single `db.py` supports SQLite and PostgreSQL |
| **Graceful fallback** | API failures fall back to mock — pipeline never crashes |
| **Run logging** | Every run logged to `pipeline_runs` table and `.log` file |
| **Cloud-ready** | PostgreSQL + .env design maps directly to AWS RDS / Cloud SQL |
