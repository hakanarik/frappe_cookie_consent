"""Pure consent event validation and deterministic idempotency key."""

import hashlib
import json
import re
from datetime import datetime, timezone
from uuid import UUID

from frappe_cookie_consent.config import LANGUAGE_CODE

CATEGORY_KEYS = ("necessary", "analytics", "marketing")
EVENT_FIELDS = {"consent_id", "revision", "categories", "language", "client_timestamp"}
ISO_MS = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z\Z")


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def normalize_event(payload):
    """Accept only the explicitly supported anonymous event shape."""
    if not isinstance(payload, dict) or set(payload) != EVENT_FIELDS:
        raise ValueError("Invalid consent event fields.")
    cid = payload["consent_id"]
    if not isinstance(cid, str) or len(cid) != 36:
        raise ValueError("Invalid consent ID.")
    try:
        identity = UUID(cid)
        if identity.version != 4 or str(identity) != cid.lower():
            raise ValueError
    except (ValueError, AttributeError) as exc:
        raise ValueError("Invalid consent ID.") from exc

    revision = payload["revision"]
    if type(revision) is not int or not 1 <= revision <= 2147483647:
        raise ValueError("Invalid consent revision.")
    categories = payload["categories"]
    if not isinstance(categories, dict) or set(categories) != set(CATEGORY_KEYS):
        raise ValueError("Invalid categories.")
    if any(type(categories[key]) is not bool for key in CATEGORY_KEYS) or not categories["necessary"]:
        raise ValueError("Invalid category values.")

    language = payload["language"]
    if not isinstance(language, str) or len(language) > 100 or not LANGUAGE_CODE.fullmatch(language):
        raise ValueError("Invalid language.")
    stamp = payload["client_timestamp"]
    if not isinstance(stamp, str) or not ISO_MS.fullmatch(stamp):
        raise ValueError("Invalid client timestamp.")
    try:
        datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Invalid client timestamp.") from exc

    return {
        "consent_id": str(identity),
        "revision": revision,
        "categories": {key: categories[key] for key in CATEGORY_KEYS},
        "language": language,
        "client_timestamp": stamp,
    }


def event_id(event):
    """Browser action identity: locale changes alone are not new consent events."""
    identity_fields = {key: event[key] for key in ("consent_id", "revision", "categories", "client_timestamp")}
    packed = json.dumps(identity_fields, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(packed.encode("utf-8")).hexdigest()


def validate_current_policy(event, config):
    if not config.get("enabled") or not config.get("logging_enabled"):
        raise ValueError("Consent logging is disabled.")
    if event["revision"] != config["revision"]:
        raise ValueError("Consent revision is not current.")
    if event["language"] not in config["translations"]:
        raise ValueError("Unknown consent language.")
    for key in ("analytics", "marketing"):
        if event["categories"][key] and not config[f"{key}_enabled"]:
            raise ValueError("Consent category is unavailable.")
