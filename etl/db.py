"""
db.py — Database layer.
SQLite by default (zero setup). Set DB_TYPE=postgres in .env for PostgreSQL.
"""
import sqlite3, json, logging, os
from etl.config import (DB_TYPE, SQLITE_PATH,
                        DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS)

logger = logging.getLogger(__name__)


# ── SQLite helpers ────────────────────────────────────────────────
def _sqlite_conn():
    os.makedirs(os.path.dirname(SQLITE_PATH) or ".", exist_ok=True)
    return sqlite3.connect(SQLITE_PATH)

def _create_sqlite():
    conn = _sqlite_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS raw_articles (
            article_id      TEXT PRIMARY KEY,
            title           TEXT,
            description     TEXT,
            source_name     TEXT,
            category        TEXT,
            published_at    TEXT,
            url             TEXT,
            sentiment_score REAL,
            sentiment_label TEXT,
            topics          TEXT,   -- JSON array
            entities        TEXT,   -- JSON array
            read_time_min   INTEGER,
            enriched        INTEGER DEFAULT 0,
            ingested_at     TEXT DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            run_id          INTEGER PRIMARY KEY AUTOINCREMENT,
            run_at          TEXT DEFAULT (datetime('now')),
            articles_fetched INTEGER,
            articles_loaded  INTEGER,
            mode            TEXT
        );
    """)
    conn.commit()
    conn.close()
    logger.info("  SQLite schema ready")


# ── PostgreSQL helpers ────────────────────────────────────────────
def _pg_conn():
    import psycopg2
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
        user=DB_USER, password=DB_PASS)

def _create_pg():
    conn = _pg_conn()
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS raw_articles (
                article_id      TEXT PRIMARY KEY,
                title           TEXT,
                description     TEXT,
                source_name     TEXT,
                category        TEXT,
                published_at    TIMESTAMPTZ,
                url             TEXT,
                sentiment_score FLOAT,
                sentiment_label TEXT,
                topics          JSONB,
                entities        JSONB,
                read_time_min   INTEGER,
                enriched        BOOLEAN DEFAULT FALSE,
                ingested_at     TIMESTAMPTZ DEFAULT NOW()
            );
            CREATE TABLE IF NOT EXISTS pipeline_runs (
                run_id           SERIAL PRIMARY KEY,
                run_at           TIMESTAMPTZ DEFAULT NOW(),
                articles_fetched INTEGER,
                articles_loaded  INTEGER,
                mode             TEXT
            );
        """)
    conn.commit()
    conn.close()
    logger.info("  PostgreSQL schema ready")


# ── Public API ────────────────────────────────────────────────────
def init_db():
    if DB_TYPE == "postgres":
        _create_pg()
    else:
        _create_sqlite()


def get_existing_ids() -> set:
    """Return article_ids already in the DB to skip duplicates."""
    if DB_TYPE == "postgres":
        conn = _pg_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT article_id FROM raw_articles")
            ids = {r[0] for r in cur.fetchall()}
        conn.close()
        return ids
    else:
        conn = _sqlite_conn()
        ids = {r[0] for r in conn.execute(
            "SELECT article_id FROM raw_articles").fetchall()}
        conn.close()
        return ids


def upsert_articles(articles: list[dict]) -> int:
    """Insert new articles; skip duplicates. Returns count inserted."""
    if not articles:
        return 0

    existing = get_existing_ids()
    new_arts  = [a for a in articles if a["article_id"] not in existing]
    if not new_arts:
        logger.info("  No new articles to load (all duplicates)")
        return 0

    if DB_TYPE == "postgres":
        conn = _pg_conn()
        with conn.cursor() as cur:
            for a in new_arts:
                cur.execute("""
                    INSERT INTO raw_articles
                    (article_id,title,description,source_name,category,
                     published_at,url,sentiment_score,sentiment_label,
                     topics,entities,read_time_min,enriched)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (article_id) DO NOTHING
                """, (
                    a["article_id"], a["title"], a.get("description",""),
                    a["source_name"], a["category"], a["published_at"],
                    a.get("url",""), a.get("sentiment_score"),
                    a.get("sentiment_label"), json.dumps(a.get("topics",[])),
                    json.dumps(a.get("entities",[])), a.get("read_time_min"),
                    a.get("enriched", False)
                ))
        conn.commit(); conn.close()
    else:
        conn = _sqlite_conn()
        conn.executemany("""
            INSERT OR IGNORE INTO raw_articles
            (article_id,title,description,source_name,category,
             published_at,url,sentiment_score,sentiment_label,
             topics,entities,read_time_min,enriched)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, [
            (a["article_id"], a["title"], a.get("description",""),
             a["source_name"], a["category"], a["published_at"],
             a.get("url",""), a.get("sentiment_score"),
             a.get("sentiment_label"), json.dumps(a.get("topics",[])),
             json.dumps(a.get("entities",[])), a.get("read_time_min"),
             int(a.get("enriched", False)))
            for a in new_arts
        ])
        conn.commit(); conn.close()

    logger.info(f"  Loaded {len(new_arts)} new articles")
    return len(new_arts)


def log_run(fetched: int, loaded: int, mode: str):
    if DB_TYPE == "postgres":
        conn = _pg_conn()
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO pipeline_runs (articles_fetched,articles_loaded,mode)"
                " VALUES (%s,%s,%s)", (fetched, loaded, mode))
        conn.commit(); conn.close()
    else:
        conn = _sqlite_conn()
        conn.execute(
            "INSERT INTO pipeline_runs (articles_fetched,articles_loaded,mode)"
            " VALUES (?,?,?)", (fetched, loaded, mode))
        conn.commit(); conn.close()


def fetch_all() -> list[dict]:
    """Return all articles as list of dicts for analysis."""
    if DB_TYPE == "postgres":
        conn = _pg_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM raw_articles ORDER BY published_at DESC")
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        conn.close()
    else:
        conn = _sqlite_conn()
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM raw_articles ORDER BY published_at DESC").fetchall()]
        conn.close()

    # Deserialise JSON columns
    for r in rows:
        for col in ("topics", "entities"):
            if isinstance(r.get(col), str):
                try:    r[col] = json.loads(r[col])
                except: r[col] = []
    return rows
