import os
import sqlite3
from pathlib import Path

DATABASE_PATH = os.getenv("DATABASE_PATH", "facebook_webhook.db")


def get_db_connection():
    db_path = Path(DATABASE_PATH)
    if db_path.parent and str(db_path.parent) != ".":
        db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS webhook_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            received_at TEXT NOT NULL,
            object_type TEXT,
            entry_id TEXT,
            field_name TEXT,
            event_type TEXT,
            sender_id TEXT,
            recipient_id TEXT,
            raw_json TEXT NOT NULL,
            forwarded INTEGER DEFAULT 0,
            forward_status_code INTEGER,
            forward_response TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS forward_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id INTEGER,
            forwarded_at TEXT NOT NULL,
            url TEXT NOT NULL,
            status_code INTEGER,
            response_text TEXT,
            success INTEGER,
            FOREIGN KEY(event_id) REFERENCES webhook_events(id)
        )
    """)

    conn.commit()
    conn.close()
