import json
import os
import requests
from datetime import datetime, timezone
from typing import Any, Dict

from .database import get_db_connection

FORWARD_URL = os.getenv("FORWARD_URL", "")
FORWARD_API_KEY = os.getenv("FORWARD_API_KEY", "")


def extract_basic_info(payload: Dict[str, Any]) -> Dict[str, Any]:
    object_type = payload.get("object")
    entry_id = field_name = event_type = sender_id = recipient_id = None

    entries = payload.get("entry", [])
    if entries and isinstance(entries, list):
        first_entry = entries[0]
        entry_id = first_entry.get("id")

        changes = first_entry.get("changes", [])
        if changes and isinstance(changes, list):
            first_change = changes[0]
            field_name = first_change.get("field")
            value = first_change.get("value", {})
            if isinstance(value, dict):
                event_type = value.get("item") or value.get("verb") or value.get("event") or value.get("type")

        messaging = first_entry.get("messaging", [])
        if messaging and isinstance(messaging, list):
            first_message = messaging[0]
            field_name = "messages"
            sender_id = first_message.get("sender", {}).get("id")
            recipient_id = first_message.get("recipient", {}).get("id")
            for possible_type in ["message", "postback", "delivery", "read", "optin", "referral"]:
                if possible_type in first_message:
                    event_type = possible_type
                    break
            event_type = event_type or "messaging_event"

    return {
        "object_type": object_type,
        "entry_id": entry_id,
        "field_name": field_name,
        "event_type": event_type,
        "sender_id": sender_id,
        "recipient_id": recipient_id,
    }


def save_event(payload: Dict[str, Any]) -> int:
    info = extract_basic_info(payload)
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO webhook_events (
            received_at, object_type, entry_id, field_name, event_type,
            sender_id, recipient_id, raw_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(),
            info["object_type"],
            info["entry_id"],
            info["field_name"],
            info["event_type"],
            info["sender_id"],
            info["recipient_id"],
            json.dumps(payload, ensure_ascii=False),
        ),
    )
    event_id = int(cur.lastrowid)
    conn.commit()
    conn.close()
    return event_id


def forward_event(event_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    if not FORWARD_URL:
        return {"success": False, "status_code": None, "response_text": "FORWARD_URL is not configured"}

    headers = {"Content-Type": "application/json", "X-Source": "facebook-webhook"}
    if FORWARD_API_KEY:
        headers["Authorization"] = f"Bearer {FORWARD_API_KEY}"

    body = {
        "source": "facebook",
        "local_event_id": event_id,
        "received_at": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
    }

    try:
        response = requests.post(FORWARD_URL, headers=headers, json=body, timeout=10)
        success = 200 <= response.status_code < 300
        status_code = response.status_code
        response_text = response.text[:2000]
    except Exception as exc:
        success = False
        status_code = None
        response_text = str(exc)

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE webhook_events
        SET forwarded = ?, forward_status_code = ?, forward_response = ?
        WHERE id = ?
        """,
        (1 if success else 0, status_code, response_text, event_id),
    )
    cur.execute(
        """
        INSERT INTO forward_logs (event_id, forwarded_at, url, status_code, response_text, success)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (event_id, datetime.now(timezone.utc).isoformat(), FORWARD_URL, status_code, response_text, 1 if success else 0),
    )
    conn.commit()
    conn.close()

    return {"success": success, "status_code": status_code, "response_text": response_text}
