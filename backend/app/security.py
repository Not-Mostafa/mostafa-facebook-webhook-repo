import hmac
import hashlib
from typing import Optional


def verify_meta_signature(raw_body: bytes, signature_header: Optional[str], app_secret: str) -> bool:
    """Verify Meta X-Hub-Signature-256 header using the raw request body."""
    if not app_secret or app_secret.startswith("replace_"):
        # Development mode only. Set FB_APP_SECRET in production.
        return True

    if not signature_header:
        return False

    expected_hash = hmac.new(
        app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    expected_header = f"sha256={expected_hash}"
    return hmac.compare_digest(expected_header, signature_header)
