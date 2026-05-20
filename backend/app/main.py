import json
import os
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, JSONResponse

from .database import init_db, get_db_connection
from .security import verify_meta_signature
from .webhook import save_event, forward_event
from . import graph_api

load_dotenv()

FB_VERIFY_TOKEN = os.getenv("FB_VERIFY_TOKEN", "mostafa_verify_token_123")
FB_APP_SECRET = os.getenv("FB_APP_SECRET", "")
CORS_ORIGINS = [x.strip() for x in os.getenv("BACKEND_CORS_ORIGINS", "http://localhost:3000").split(",")]

app = FastAPI(title="Mostafa Facebook Webhook + Graph API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def home():
    return {
        "name": "Mostafa Facebook Webhook Repository",
        "status": "running",
        "webhook_callback": "/facebook/webhook",
        "events_api": "/api/events",
        "graph_api_tools": "/api/graph/*",
    }


@app.get("/facebook/webhook")
async def verify_webhook(
    hub_mode: Optional[str] = Query(None, alias="hub.mode"),
    hub_verify_token: Optional[str] = Query(None, alias="hub.verify_token"),
    hub_challenge: Optional[str] = Query(None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_verify_token == FB_VERIFY_TOKEN:
        return PlainTextResponse(content=hub_challenge or "")
    raise HTTPException(status_code=403, detail="Webhook verification failed")


@app.post("/facebook/webhook")
async def receive_webhook(request: Request):
    raw_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")

    if not verify_meta_signature(raw_body, signature, FB_APP_SECRET):
        raise HTTPException(status_code=403, detail="Invalid Meta signature")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    event_id = save_event(payload)
    forward_result = forward_event(event_id, payload)

    return JSONResponse({"status": "received", "event_id": event_id, "forwarded": forward_result})


@app.get("/api/events")
def list_events(limit: int = 50):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, received_at, object_type, entry_id, field_name, event_type,
               sender_id, recipient_id, forwarded, forward_status_code
        FROM webhook_events
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    )
    rows = [dict(row) for row in cur.fetchall()]
    conn.close()
    return rows


@app.get("/api/events/{event_id}")
def get_event(event_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM webhook_events WHERE id = ?", (event_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Event not found")
    data = dict(row)
    data["raw_json"] = json.loads(data["raw_json"])
    return data


@app.post("/api/events/{event_id}/forward-again")
def forward_again(event_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT raw_json FROM webhook_events WHERE id = ?", (event_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Event not found")
    payload = json.loads(row["raw_json"])
    return forward_event(event_id, payload)


@app.post("/api/test-webhook")
def create_test_webhook_event():
    sample_payload = {
        "object": "page",
        "entry": [
            {
                "id": "TEST_PAGE_ID",
                "time": 1710000000,
                "changes": [
                    {
                        "field": "feed",
                        "value": {
                            "item": "comment",
                            "verb": "add",
                            "post_id": "TEST_POST_ID",
                            "comment_id": "TEST_COMMENT_ID",
                            "message": "Local test comment",
                        },
                    }
                ],
            }
        ],
    }
    event_id = save_event(sample_payload)
    forward_result = forward_event(event_id, sample_payload)
    return {"status": "test_event_saved", "event_id": event_id, "forwarded": forward_result}


@app.get("/api/graph/me/accounts")
def api_me_accounts():
    try:
        return graph_api.get_me_accounts()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/graph/pages/{page_id}")
def api_page_details(page_id: str):
    try:
        return graph_api.get_page_details(page_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/graph/pages/{page_id}/feed")
def api_page_feed(page_id: str, limit: int = 10):
    try:
        return graph_api.get_page_feed(page_id, limit=limit)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/graph/pages/{page_id}/subscribe")
def api_subscribe_page(page_id: str, subscribed_fields: str = "feed,messages,messaging_postbacks,leadgen,mention"):
    try:
        return graph_api.subscribe_page_to_app(page_id, subscribed_fields=subscribed_fields)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/graph/pages/{page_id}/subscriptions")
def api_get_subscriptions(page_id: str):
    try:
        return graph_api.get_page_subscriptions(page_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/graph/messages/send")
def api_send_message(recipient_psid: str, text: str):
    try:
        return graph_api.send_page_message(recipient_psid, text)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
