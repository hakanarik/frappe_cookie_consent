"""Public presentation configuration and anonymous, append-only consent events."""

import json

import frappe
from frappe.rate_limiter import rate_limit

from frappe_cookie_consent.config import public_config
from frappe_cookie_consent.events import event_id, normalize_event, utc_now, validate_current_policy

SETTINGS = "Frappe Cookie Consent Settings"
EVENT = "Frappe Cookie Consent Log"


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_public_config():
    settings = frappe.get_single(SETTINGS)
    try:
        return public_config(settings)
    except ValueError:
        return {"enabled": False}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=60, seconds=60, methods=["POST"], ip_based=True)
def save_consent():
    """Record a browser choice without associating the visitor's Frappe account."""
    if frappe.session.user != "Guest":
        frappe.throw("Consent events must be sent without account credentials.", frappe.PermissionError)
    # Browser cross-site requests are not part of this API. Non-browser callers
    # can still submit anonymous requests; rate limiting remains necessary.
    request = frappe.local.request
    if request.headers.get("Sec-Fetch-Site") not in (None, "same-origin"):
        frappe.throw("Cross-origin consent requests are not allowed.", frappe.PermissionError)

    config = get_public_config()
    if not config.get("logging_enabled"):
        return {"saved": False, "reason": "logging_disabled"}
    if not request.is_json or (request.content_length is not None and request.content_length > 4096):
        frappe.throw("Expected a small JSON consent event.", frappe.ValidationError)
    payload = request.get_json(silent=True)
    return record_consent(payload, config)


def record_consent(payload, config):
    """Internal service. The public endpoint owns auth, rate limit and HTTP validation."""
    if frappe.session.user != "Guest":
        frappe.throw("Consent events must be anonymous.", frappe.PermissionError)
    if not config.get("enabled") or not config.get("logging_enabled"):
        return {"saved": False, "reason": "logging_disabled"}
    try:
        event = normalize_event(payload)
        key = event_id(event)
        # The original event can be acknowledged even after a policy revision.
        if frappe.db.exists(EVENT, key):
            return {"saved": True, "event_id": key}
        validate_current_policy(event, config)
    except ValueError as exc:
        frappe.throw(str(exc), frappe.ValidationError)

    doc = frappe.get_doc({
        "doctype": EVENT,
        "consent_id": event["consent_id"],
        "revision": event["revision"],
        "categories_json": json.dumps(event["categories"], separators=(",", ":")),
        "language": event["language"],
        "client_timestamp": event["client_timestamp"],
        "recorded_at_utc": utc_now(),
    })
    try:
        doc.insert(ignore_permissions=True, set_name=key)
    except frappe.DuplicateEntryError:
        # Database primary key closes the race between simultaneous retries.
        # This DocType has no other unique constraints.
        pass
    return {"saved": True, "event_id": key}
