"""Retention validation, log pruning, and System Manager export/erasure controls."""

from datetime import datetime, timedelta, timezone
import json
import re

SETTINGS_DOCTYPE = "Frappe Cookie Consent Settings"
LOG_DOCTYPE = "Frappe Cookie Consent Log"
SNAPSHOT_DOCTYPE = "Frappe Cookie Consent Policy Snapshot"
UUID4 = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-4[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}\Z"
)
DATE_ONLY = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
MAX_RETENTION_DAYS = 3650
MAX_EXPORT_LIMIT = 5000


def _utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _parse_flag(value):
    if value is True or (type(value) is int and value == 1) or value == "1":
        return True
    if value is False or (type(value) is int and value == 0) or value in ("0", None, ""):
        return False
    raise ValueError("Retention flags must be boolean.")


def _parse_retention_days(value):
    if value in (None, ""):
        return 0
    if type(value) is int:
        days = value
    elif isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
        days = int(value)
    else:
        raise ValueError("Log retention days must be an integer between 0 and 3650.")
    if not 0 <= days <= MAX_RETENTION_DAYS:
        raise ValueError("Log retention days must be between 0 and 3650.")
    return days


def validate_retention(settings):
    """Validate optional retention fields. Never projected into public guest config."""
    days = _parse_retention_days(settings.get("log_retention_days"))
    auto_prune = _parse_flag(settings.get("auto_prune_expired_logs"))
    if auto_prune and days < 1:
        raise ValueError("Configure Log Retention (Days) >= 1 before enabling automatic pruning.")
    return {"log_retention_days": days, "auto_prune_expired_logs": auto_prune}


def cutoff_utc(retention_days, now=None):
    """Return ISO-8601 UTC threshold matching recorded_at_utc lexicographic format."""
    days = _parse_retention_days(retention_days)
    if days < 1:
        raise ValueError("Retention days must be at least 1 to compute a pruning cutoff.")
    base = now if now is not None else datetime.now(timezone.utc)
    if base.tzinfo is None:
        base = base.replace(tzinfo=timezone.utc)
    threshold = base.astimezone(timezone.utc) - timedelta(days=days)
    return threshold.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def normalize_consent_id(consent_id):
    if not isinstance(consent_id, str) or not UUID4.fullmatch(consent_id.strip()):
        raise ValueError("Consent ID must be a valid UUIDv4.")
    return consent_id.strip().lower()


def validate_export_filters(consent_id=None, from_date=None, to_date=None, limit=1000):
    clean_id = normalize_consent_id(consent_id) if consent_id else None
    clean_from = None
    clean_to = None
    if from_date:
        if not isinstance(from_date, str) or not DATE_ONLY.fullmatch(from_date.strip()):
            raise ValueError("from_date must use YYYY-MM-DD format.")
        datetime.strptime(from_date.strip(), "%Y-%m-%d")
        clean_from = f"{from_date.strip()}T00:00:00.000Z"
    if to_date:
        if not isinstance(to_date, str) or not DATE_ONLY.fullmatch(to_date.strip()):
            raise ValueError("to_date must use YYYY-MM-DD format.")
        datetime.strptime(to_date.strip(), "%Y-%m-%d")
        clean_to = f"{to_date.strip()}T23:59:59.999Z"
    if clean_from and clean_to and clean_from > clean_to:
        raise ValueError("from_date cannot be after to_date.")
    try:
        clean_limit = int(limit)
    except (TypeError, ValueError) as exc:
        raise ValueError("Export limit must be an integer.") from exc
    if not 1 <= clean_limit <= MAX_EXPORT_LIMIT:
        raise ValueError(f"Export limit must be between 1 and {MAX_EXPORT_LIMIT}.")
    return {
        "consent_id": clean_id,
        "from_utc": clean_from,
        "to_utc": clean_to,
        "limit": clean_limit,
    }


def build_export_bundle(logs, snapshots, exported_at_utc=None):
    """Build a structured JSON-serializable export pairing logs with policy snapshots."""
    revisions = {int(row["revision"]) for row in logs if row.get("revision") is not None}
    formatted_logs = []
    for row in logs:
        cats = row.get("categories_json")
        if isinstance(cats, str):
            try:
                cats = json.loads(cats)
            except json.JSONDecodeError:
                pass
        formatted_logs.append({
            "event_id": row["name"],
            "consent_id": row["consent_id"],
            "revision": int(row["revision"]),
            "categories": cats,
            "language": row["language"],
            "client_timestamp": row["client_timestamp"],
            "recorded_at_utc": row["recorded_at_utc"],
        })
    formatted_snapshots = []
    for snap in snapshots:
        if revisions and int(snap["revision"]) not in revisions:
            continue
        formatted_snapshots.append({
            "snapshot_id": snap["name"],
            "revision": int(snap["revision"]),
            "content_hash": snap["content_hash"],
            "default_language": snap["default_language"],
            "expiry_days": int(snap["expiry_days"]),
            "analytics_enabled": bool(snap["analytics_enabled"]),
            "marketing_enabled": bool(snap["marketing_enabled"]),
            "logging_enabled": bool(snap["logging_enabled"]),
            "gtm_enabled": bool(snap["gtm_enabled"]),
            "gtm_container_id": snap.get("gtm_container_id") or "",
            "manage_optional_scripts": bool(snap["manage_optional_scripts"]),
            "captured_at_utc": snap["captured_at_utc"],
            "translations": json.loads(snap["translations_json"]) if isinstance(snap.get("translations_json"), str) else snap.get("translations_json"),
            "cookie_cleanup_rules": json.loads(snap["cookie_cleanup_rules_json"]) if isinstance(snap.get("cookie_cleanup_rules_json"), str) else snap.get("cookie_cleanup_rules_json"),
        })
    return {
        "schema_version": "1.0",
        "exported_at_utc": exported_at_utc or _utc_now(),
        "note": (
            "Pseudonymous browser consent receipts recorded by Frappe Cookie Consent. "
            "Server timestamps reflect receipt time; this export is operational evidence, not legal certification."
        ),
        "log_count": len(formatted_logs),
        "logs": formatted_logs,
        "policy_snapshots": formatted_snapshots,
    }


def _require_system_manager():
    import frappe

    frappe.only_for("System Manager")


def _parse_bool_arg(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes")
    return False


def _prune_before(cutoff, dry_run=False):
    import frappe

    matched = frappe.db.count(LOG_DOCTYPE, filters={"recorded_at_utc": ["<", cutoff]})
    deleted = 0
    if not dry_run and matched > 0:
        frappe.db.sql(
            f"DELETE FROM `tab{LOG_DOCTYPE}` WHERE `recorded_at_utc` < %s",
            (cutoff,),
        )
        frappe.db.commit()
        deleted = matched
    return matched, deleted


def run_scheduled_prune():
    """Daily scheduler entrypoint. No-op unless automatic pruning is explicitly enabled."""
    import frappe

    settings = frappe.get_single(SETTINGS_DOCTYPE)
    try:
        retention = validate_retention(settings)
    except ValueError:
        return {"ran": False, "reason": "invalid_retention_config"}
    if not retention["auto_prune_expired_logs"] or retention["log_retention_days"] < 1:
        return {"ran": False, "reason": "auto_prune_disabled"}
    threshold = cutoff_utc(retention["log_retention_days"])
    matched, deleted = _prune_before(threshold, dry_run=False)
    return {
        "ran": True,
        "retention_days": retention["log_retention_days"],
        "cutoff_utc": threshold,
        "matched": matched,
        "deleted": deleted,
    }


def prune_expired_logs_impl(dry_run=False):
    import frappe

    _require_system_manager()
    settings = frappe.get_single(SETTINGS_DOCTYPE)
    try:
        retention = validate_retention(settings)
        if retention["log_retention_days"] < 1:
            raise ValueError("Set Log Retention (Days) >= 1 in Frappe Cookie Consent Settings first.")
        threshold = cutoff_utc(retention["log_retention_days"])
    except ValueError as exc:
        frappe.throw(str(exc), frappe.ValidationError)

    is_dry = _parse_bool_arg(dry_run)
    matched, deleted = _prune_before(threshold, dry_run=is_dry)
    return {
        "dry_run": is_dry,
        "retention_days": retention["log_retention_days"],
        "cutoff_utc": threshold,
        "matched": matched,
        "deleted": deleted,
    }


def export_consent_records_impl(consent_id=None, from_date=None, to_date=None, limit=1000):
    import frappe

    _require_system_manager()
    try:
        flt = validate_export_filters(consent_id=consent_id, from_date=from_date, to_date=to_date, limit=limit)
    except ValueError as exc:
        frappe.throw(str(exc), frappe.ValidationError)

    filters = []
    if flt["consent_id"]:
        filters.append(["consent_id", "=", flt["consent_id"]])
    if flt["from_utc"]:
        filters.append(["recorded_at_utc", ">=", flt["from_utc"]])
    if flt["to_utc"]:
        filters.append(["recorded_at_utc", "<=", flt["to_utc"]])

    logs = frappe.get_all(
        LOG_DOCTYPE,
        filters=filters,
        fields=["name", "consent_id", "revision", "categories_json", "language", "client_timestamp", "recorded_at_utc"],
        order_by="recorded_at_utc desc",
        limit_page_length=flt["limit"],
    )
    revisions = sorted({int(r["revision"]) for r in logs})
    snapshots = []
    if revisions:
        snapshots = frappe.get_all(
            SNAPSHOT_DOCTYPE,
            filters={"revision": ["in", revisions]},
            fields=[
                "name", "revision", "content_hash", "default_language", "expiry_days",
                "analytics_enabled", "marketing_enabled", "logging_enabled",
                "gtm_enabled", "gtm_container_id", "manage_optional_scripts",
                "captured_at_utc", "translations_json", "cookie_cleanup_rules_json",
            ],
            order_by="captured_at_utc desc",
        )
    return build_export_bundle(logs, snapshots)


def delete_consent_records_impl(consent_id):
    import frappe

    _require_system_manager()
    try:
        clean_id = normalize_consent_id(consent_id)
    except ValueError as exc:
        frappe.throw(str(exc), frappe.ValidationError)

    matched = frappe.db.count(LOG_DOCTYPE, filters={"consent_id": clean_id})
    if matched > 0:
        frappe.db.sql(f"DELETE FROM `tab{LOG_DOCTYPE}` WHERE `consent_id` = %s", (clean_id,))
        frappe.db.commit()
    return {"consent_id": clean_id, "deleted": matched}
