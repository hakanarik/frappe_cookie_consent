"""Immutable policy/disclosure revision snapshot helpers."""

import hashlib
import json

from frappe_cookie_consent.config import public_config
from frappe_cookie_consent.events import utc_now

SNAPSHOT_DOCTYPE = "Frappe Cookie Consent Policy Snapshot"


def build_policy_snapshot(settings):
    """Build a canonical, deterministic snapshot payload from validated settings."""
    cfg = public_config(settings)
    if not cfg.get("enabled"):
        return None
    canonical = {
        "revision": cfg["revision"],
        "default_language": cfg["default_language"],
        "expiry_days": cfg["expiry_days"],
        "analytics_enabled": cfg["analytics_enabled"],
        "marketing_enabled": cfg["marketing_enabled"],
        "logging_enabled": cfg["logging_enabled"],
        "gtm_enabled": cfg["gtm_enabled"],
        "gtm_container_id": cfg["gtm_container_id"],
        "manage_optional_scripts": cfg["manage_optional_scripts"],
        "translations": cfg["translations"],
        "cookie_cleanup_rules": cfg["cookie_cleanup_rules"],
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    content_hash = hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    return {
        "name": f"rev-{cfg['revision']}-{content_hash[:12]}",
        "revision": cfg["revision"],
        "content_hash": content_hash,
        "default_language": cfg["default_language"],
        "expiry_days": cfg["expiry_days"],
        "analytics_enabled": 1 if cfg["analytics_enabled"] else 0,
        "marketing_enabled": 1 if cfg["marketing_enabled"] else 0,
        "logging_enabled": 1 if cfg["logging_enabled"] else 0,
        "gtm_enabled": 1 if cfg["gtm_enabled"] else 0,
        "gtm_container_id": cfg["gtm_container_id"],
        "manage_optional_scripts": 1 if cfg["manage_optional_scripts"] else 0,
        "translations_json": json.dumps(cfg["translations"], indent=2, sort_keys=True, ensure_ascii=False),
        "cookie_cleanup_rules_json": json.dumps(cfg["cookie_cleanup_rules"], indent=2, sort_keys=True, ensure_ascii=False),
    }


def capture_policy_snapshot(settings):
    """Persist an immutable snapshot when enabled settings introduce a new policy state."""
    import frappe

    snapshot = build_policy_snapshot(settings)
    if snapshot is None:
        return {"captured": False, "reason": "disabled"}

    name = snapshot["name"]
    if frappe.db.exists(SNAPSHOT_DOCTYPE, name):
        return {"captured": False, "snapshot": name, "reason": "unchanged"}

    other_for_revision = frappe.db.exists(
        SNAPSHOT_DOCTYPE,
        {"revision": snapshot["revision"], "content_hash": ["!=", snapshot["content_hash"]]},
    )

    doc = frappe.get_doc({
        "doctype": SNAPSHOT_DOCTYPE,
        **{k: v for k, v in snapshot.items() if k != "name"},
        "captured_at_utc": utc_now(),
        "captured_by": getattr(frappe.session, "user", None) or "Administrator",
    })
    try:
        doc.insert(ignore_permissions=True, set_name=name)
    except frappe.DuplicateEntryError:
        return {"captured": False, "snapshot": name, "reason": "unchanged"}

    if other_for_revision:
        frappe.msgprint(
            "Policy settings changed under an existing Consent Revision. "
            "An immutable snapshot was recorded; increment Consent Revision when material "
            "purposes or disclosures change so visitors are prompted again.",
            indicator="orange",
        )
    return {
        "captured": True,
        "snapshot": name,
        "revision_changed_content": bool(other_for_revision),
    }
