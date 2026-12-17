"""Tests for v0.4 policy snapshots, retention, export/erasure validation, and Desk app metadata."""

from datetime import datetime, timezone
import json
from pathlib import Path
import unittest

from frappe_cookie_consent.config import public_config, validate_settings
from frappe_cookie_consent import hooks
from frappe_cookie_consent.retention import (
    build_export_bundle,
    cutoff_utc,
    normalize_consent_id,
    validate_export_filters,
    validate_retention,
)
from frappe_cookie_consent.snapshots import build_policy_snapshot

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_JSON = (
    ROOT
    / "frappe_cookie_consent"
    / "frappe_cookie_consent"
    / "doctype"
    / "frappe_cookie_consent_settings"
    / "frappe_cookie_consent_settings.json"
)


def _default_translations():
    meta = json.loads(SETTINGS_JSON.read_text())
    for field in meta["fields"]:
        if field["fieldname"] == "translations":
            return field["default"]
    raise AssertionError("translations default missing")


def _sample_settings(**overrides):
    base = {
        "enabled": 1,
        "revision": 1,
        "expiry_days": 182,
        "default_language": "en",
        "analytics_enabled": 1,
        "marketing_enabled": 0,
        "logging_enabled": 1,
        "gtm_enabled": 0,
        "gtm_container_id": "",
        "manage_optional_scripts": 0,
        "cookie_cleanup_rules": "{}",
        "log_retention_days": 0,
        "auto_prune_expired_logs": 0,
        "translations": _default_translations(),
    }
    base.update(overrides)
    return base


class PolicySnapshotTests(unittest.TestCase):
    def test_disabled_settings_produce_no_snapshot(self):
        self.assertIsNone(build_policy_snapshot(_sample_settings(enabled=0)))

    def test_snapshot_is_deterministic_and_changes_on_disclosure_or_revision(self):
        s1 = build_policy_snapshot(_sample_settings())
        s2 = build_policy_snapshot(_sample_settings())
        self.assertEqual(s1["name"], s2["name"])
        self.assertEqual(s1["content_hash"], s2["content_hash"])
        self.assertTrue(s1["name"].startswith("rev-1-"))

        # Key order change in translations JSON must not change hash
        tr = json.loads(_default_translations())
        reordered = json.dumps({"tr": tr["tr"], "en": tr["en"]})
        s3 = build_policy_snapshot(_sample_settings(translations=reordered))
        self.assertEqual(s1["content_hash"], s3["content_hash"])

        # Disclosure text change produces distinct hash
        tr_mod = json.loads(_default_translations())
        tr_mod["en"]["consent_description"] = "Updated disclosure text for analytics."
        s4 = build_policy_snapshot(_sample_settings(translations=json.dumps(tr_mod)))
        self.assertNotEqual(s1["content_hash"], s4["content_hash"])

        # Revision bump produces distinct name & hash
        s5 = build_policy_snapshot(_sample_settings(revision=2))
        self.assertTrue(s5["name"].startswith("rev-2-"))
        self.assertNotEqual(s1["content_hash"], s5["content_hash"])


class RetentionAndExportTests(unittest.TestCase):
    def test_retention_defaults_and_validation(self):
        self.assertEqual(validate_retention({}), {"log_retention_days": 0, "auto_prune_expired_logs": False})
        self.assertEqual(
            validate_retention({"log_retention_days": "365", "auto_prune_expired_logs": "1"}),
            {"log_retention_days": 365, "auto_prune_expired_logs": True},
        )
        with self.assertRaises(ValueError):
            validate_retention({"log_retention_days": 0, "auto_prune_expired_logs": 1})
        with self.assertRaises(ValueError):
            validate_retention({"log_retention_days": -1, "auto_prune_expired_logs": 0})
        with self.assertRaises(ValueError):
            validate_retention({"log_retention_days": 3651, "auto_prune_expired_logs": 0})
        with self.assertRaises(ValueError):
            validate_retention({"log_retention_days": True, "auto_prune_expired_logs": 0})

    def test_public_config_never_exposes_retention_fields(self):
        cfg = public_config(_sample_settings(log_retention_days=365, auto_prune_expired_logs=1))
        self.assertNotIn("log_retention_days", cfg)
        self.assertNotIn("auto_prune_expired_logs", cfg)
        with self.assertRaises(ValueError):
            validate_settings(_sample_settings(log_retention_days=0, auto_prune_expired_logs=1))

    def test_cutoff_utc(self):
        now = datetime(2026, 12, 17, 12, 30, 0, 500000, tzinfo=timezone.utc)
        self.assertEqual(cutoff_utc(30, now=now), "2026-11-17T12:30:00.500Z")
        with self.assertRaises(ValueError):
            cutoff_utc(0, now=now)

    def test_export_filters_and_consent_id(self):
        cid = "70C75B8B-6A3E-4A65-9E66-DCDFBB71E32A"
        self.assertEqual(normalize_consent_id(cid), cid.lower())
        flt = validate_export_filters(consent_id=cid, from_date="2026-01-01", to_date="2026-12-31", limit=250)
        self.assertEqual(flt["consent_id"], cid.lower())
        self.assertEqual(flt["from_utc"], "2026-01-01T00:00:00.000Z")
        self.assertEqual(flt["to_utc"], "2026-12-31T23:59:59.999Z")
        self.assertEqual(flt["limit"], 250)

        with self.assertRaises(ValueError):
            normalize_consent_id("not-a-uuid")
        with self.assertRaises(ValueError):
            validate_export_filters(from_date="2026-12-31", to_date="2026-01-01")
        with self.assertRaises(ValueError):
            validate_export_filters(from_date="2026/01/01")
        with self.assertRaises(ValueError):
            validate_export_filters(limit=5001)

    def test_export_bundle_pairs_matching_snapshots(self):
        snap1 = build_policy_snapshot(_sample_settings(revision=1))
        snap2 = build_policy_snapshot(_sample_settings(revision=2))
        snap1["captured_at_utc"] = "2026-12-01T00:00:00.000Z"
        snap2["captured_at_utc"] = "2026-12-10T00:00:00.000Z"
        logs = [
            {
                "name": "abc123",
                "consent_id": "70c75b8b-6a3e-4a65-9e66-dcdfbb71e32a",
                "revision": 2,
                "categories_json": '{"necessary":true,"analytics":true,"marketing":false}',
                "language": "tr",
                "client_timestamp": "2026-12-15T10:00:00.000Z",
                "recorded_at_utc": "2026-12-15T10:00:01.000Z",
            }
        ]
        bundle = build_export_bundle(logs, [snap1, snap2], exported_at_utc="2026-12-17T00:00:00.000Z")
        self.assertEqual(bundle["schema_version"], "1.0")
        self.assertEqual(bundle["log_count"], 1)
        self.assertEqual(bundle["logs"][0]["categories"], {"necessary": True, "analytics": True, "marketing": False})
        self.assertEqual([s["revision"] for s in bundle["policy_snapshots"]], [2])


class DeskMetadataTests(unittest.TestCase):
    def test_apps_screen_and_no_global_includes(self):
        self.assertTrue(hasattr(hooks, "add_to_apps_screen"))
        self.assertEqual(len(hooks.add_to_apps_screen), 1)
        entry = hooks.add_to_apps_screen[0]
        self.assertEqual(entry["name"], "frappe_cookie_consent")
        self.assertEqual(entry["route"], "/desk/frappe-cookie-consent")
        self.assertEqual(entry["has_permission"], "frappe_cookie_consent.permissions.has_app_permission")
        self.assertFalse(hasattr(hooks, "app_include_js"))
        self.assertFalse(hasattr(hooks, "web_include_js"))
        self.assertFalse(hasattr(hooks, "web_include_css"))
        self.assertIn("frappe_cookie_consent.retention.run_scheduled_prune", hooks.scheduler_events["daily"])

    def test_workspace_desktop_icon_and_snapshot_doctype_json(self):
        ws = json.loads(
            (
                ROOT
                / "frappe_cookie_consent"
                / "frappe_cookie_consent"
                / "workspace"
                / "frappe_cookie_consent"
                / "frappe_cookie_consent.json"
            ).read_text()
        )
        self.assertEqual(ws["doctype"], "Workspace")
        self.assertEqual(ws["roles"], [{"role": "System Manager"}])

        di = json.loads(
            (ROOT / "frappe_cookie_consent" / "desktop_icon" / "cookie_consent.json").read_text()
        )
        self.assertEqual(di["doctype"], "Desktop Icon")
        self.assertEqual(di["icon_type"], "App")
        self.assertEqual(di["roles"], [{"role": "System Manager"}])

        snap_dt = json.loads(
            (
                ROOT
                / "frappe_cookie_consent"
                / "frappe_cookie_consent"
                / "doctype"
                / "frappe_cookie_consent_policy_snapshot"
                / "frappe_cookie_consent_policy_snapshot.json"
            ).read_text()
        )
        self.assertEqual(snap_dt["permissions"], [{"role": "System Manager", "read": 1, "report": 1}])


if __name__ == "__main__":
    unittest.main()
