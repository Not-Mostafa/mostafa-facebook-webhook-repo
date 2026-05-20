import json
import os
import sqlite3
from datetime import datetime, timezone

from fastapi import FastAPI, Request, HTTPException

DATABASE_PATH = os.getenv("RECEIVER_DATABASE_PATH", "/data/remote_server_database.db")
EXPECTED_API_KEY = os.getenv("FORWARD_API_KEY", "mostafa_forward_secret")

app = FastAPI(title="Remote Receiver Server")


def get_conn():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS received_facebook_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            received_at TEXT NOT NULL,
            source TEXT,
            local_event_id INTEGER,
            raw_json TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def home():
    return {"status": "receiver_running", "events": "/api/facebook-events"}


@app.post("/api/facebook-events")
async def receive_forwarded_event(request: Request):
    auth_header = request.headers.get("Authorization", "")
    if EXPECTED_API_KEY and auth_header != f"Bearer {EXPECTED_API_KEY}":
        raise HTTPException(status_code=401, detail="Unauthorized")

    payload = await request.json()
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO received_facebook_events (received_at, source, local_event_id, raw_json)
        VALUES (?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(),
            payload.get("source"),
            payload.get("local_event_id"),
            json.dumps(payload, ensure_ascii=False),
        ),
    )
    conn.commit()
    conn.close()
    return {"status": "saved_on_receiver"}


@app.get("/api/facebook-events")
def list_events(limit: int = 50):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, received_at, source, local_event_id
        FROM received_facebook_events
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    )
    rows = [dict(row) for row in cur.fetchall()]
    conn.close()
    return rows
