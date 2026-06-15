import sqlite3
import os

DB_PATH = os.environ.get("DB_PATH", "job_hunt.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            external_id TEXT UNIQUE,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT,
            job_type TEXT,
            description TEXT,
            apply_url TEXT,
            source TEXT,
            search_mode TEXT DEFAULT 'cap_exempt',
            match_score INTEGER DEFAULT 0,
            match_reasons TEXT,
            sponsors_visa INTEGER DEFAULT 0,
            is_cap_exempt INTEGER DEFAULT 0,
            status TEXT DEFAULT 'new',
            tailored_resume TEXT,
            resume_version TEXT,
            notes TEXT,
            posted_at TEXT,
            found_at TEXT DEFAULT (datetime('now')),
            applied_at TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS search_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT UNIQUE NOT NULL,
            value TEXT NOT NULL,
            updated_at TEXT DEFAULT (datetime('now'))
        )
    """)

    # Default config
    defaults = [
        ("search_mode", "cap_exempt"),
        ("job_titles", '["Data Engineer", "Senior Data Engineer", "Data Platform Engineer", "Pipeline Engineer", "Analytics Engineer"]'),
        ("skills", '["Python", "Spark", "Kafka", "dbt", "Airflow", "SQL", "Hadoop", "Scala", "AWS", "GCP"]'),
        ("locations", '["Remote", "San Jose CA", "San Francisco CA", "Bay Area CA", "Fremont CA"]'),
        ("min_match_score", "60"),
        ("search_interval_minutes", "30"),
    ]
    for key, value in defaults:
        c.execute("INSERT OR IGNORE INTO search_config (key, value) VALUES (?, ?)", (key, value))

    conn.commit()
    conn.close()

def get_config(key: str, default=None):
    conn = get_conn()
    row = conn.execute("SELECT value FROM search_config WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default

def set_config(key: str, value: str):
    conn = get_conn()
    conn.execute("""
        INSERT INTO search_config (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')
    """, (key, value))
    conn.commit()
    conn.close()
