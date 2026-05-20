import os
import requests
from typing import Any, Dict, Optional

GRAPH_VERSION = os.getenv("FB_GRAPH_VERSION", "v20.0")
BASE_URL = f"https://graph.facebook.com/{GRAPH_VERSION}"
PAGE_ACCESS_TOKEN = os.getenv("FB_PAGE_ACCESS_TOKEN", "")
APP_ACCESS_TOKEN = os.getenv("FB_APP_ACCESS_TOKEN", "")


class GraphAPIError(Exception):
    pass


def _request(method: str, path: str, access_token: Optional[str] = None, **kwargs) -> Dict[str, Any]:
    token = access_token or PAGE_ACCESS_TOKEN
    if not token or token.startswith("replace_"):
        raise GraphAPIError("Missing access token. Set FB_PAGE_ACCESS_TOKEN or FB_APP_ACCESS_TOKEN in .env")

    params = kwargs.pop("params", {}) or {}
    params["access_token"] = token

    response = requests.request(method, f"{BASE_URL}{path}", params=params, timeout=20, **kwargs)
    try:
        data = response.json()
    except Exception:
        data = {"raw_response": response.text}

    if response.status_code >= 400:
        raise GraphAPIError(str(data))

    return data


def get_me_accounts() -> Dict[str, Any]:
    return _request("GET", "/me/accounts", params={"fields": "id,name,access_token,category,tasks"})


def get_page_details(page_id: str) -> Dict[str, Any]:
    fields = ",".join([
        "id", "name", "category", "fan_count", "followers_count", "link", "picture", "about",
        "emails", "phone", "website", "location", "access_token"
    ])
    return _request("GET", f"/{page_id}", params={"fields": fields})


def subscribe_page_to_app(page_id: str, subscribed_fields: str) -> Dict[str, Any]:
    # Requires a Page access token and suitable permissions.
    return _request(
        "POST",
        f"/{page_id}/subscribed_apps",
        data={"subscribed_fields": subscribed_fields},
    )


def get_page_subscriptions(page_id: str) -> Dict[str, Any]:
    return _request("GET", f"/{page_id}/subscribed_apps")


def get_page_feed(page_id: str, limit: int = 10) -> Dict[str, Any]:
    fields = "id,message,created_time,permalink_url,from,comments.summary(true),reactions.summary(true)"
    return _request("GET", f"/{page_id}/feed", params={"fields": fields, "limit": limit})


def send_page_message(recipient_psid: str, text: str) -> Dict[str, Any]:
    body = {
        "recipient": {"id": recipient_psid},
        "message": {"text": text},
    }
    return _request("POST", "/me/messages", json=body)
