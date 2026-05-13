"""
config.py — All configuration loaded from .env
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── API Keys (optional — leave blank to use MOCK MODE) ────────────
NEWS_API_KEY  = os.getenv("NEWS_API_KEY",  "")
OPENAI_KEY    = os.getenv("OPENAI_API_KEY","")

# ── Database ─────────────────────────────────────────────────────
# Default: SQLite (zero setup). Set DB_TYPE=postgres for PostgreSQL.
DB_TYPE    = os.getenv("DB_TYPE", "sqlite")          # "sqlite" or "postgres"
SQLITE_PATH= os.getenv("SQLITE_PATH", "outputs/news_pipeline.db")
DB_HOST    = os.getenv("DB_HOST",    "localhost")
DB_PORT    = os.getenv("DB_PORT",    "5432")
DB_NAME    = os.getenv("DB_NAME",    "news_pipeline")
DB_USER    = os.getenv("DB_USER",    "postgres")
DB_PASS    = os.getenv("DB_PASSWORD","")

# ── Pipeline settings ─────────────────────────────────────────────
ARTICLES_PER_RUN = int(os.getenv("ARTICLES_PER_RUN", "50"))
NEWS_CATEGORIES  = ["technology","business","science","health","general"]
LLM_MODEL        = "gpt-4o-mini"
MAX_RETRIES      = 3

# ── Mode detection ────────────────────────────────────────────────
USE_REAL_NEWS = bool(NEWS_API_KEY  and NEWS_API_KEY  != "YOUR_NEWSAPI_KEY")
USE_REAL_LLM  = bool(OPENAI_KEY   and OPENAI_KEY    != "YOUR_OPENAI_KEY")
MOCK_MODE     = not (USE_REAL_NEWS and USE_REAL_LLM)
