"""Native Frappe integration tests for Frappe Cookie Consent Log."""

import frappe
from frappe.tests import IntegrationTestCase

from frappe_cookie_consent.api import (
    delete_consent_records,
    export_consent_records,
    get_public_config,
    prune_expired_logs,
    record_consent,
)

SETTINGS = "Frappe Cookie Consent Settings"
LOG_DT = "Frappe Cookie Consent Log"
CID = "70c75b8b-6a3e-4a65-9e66-dcdfbb71e32a"


class TestFrappeCookieConsentLog(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()
        super().tearDown()

    def test_record_idempotency_immutability_export_and_erasure(self):
        frappe.set_user("Administrator")
        doc = frappe.get_single(SETTINGS)
        doc.enabled = 1
        doc.revision = 1
        doc.analytics_enabled = 1
        doc.logging_enabled = 1
        doc.log_retention_days = 30
        doc.auto_prune_expired_logs = 0
        doc.save(ignore_permissions=True)

        frappe.set_user("Guest")
        cfg = get_public_config()
        payload = {
            "consent_id": CID,
            "revision": 1,
            "categories": {"necessary": True, "analytics": True, "marketing": False},
            "language": "en",
            "client_timestamp": "2026-12-16T00:00:00.000Z",
        }
        r1 = record_consent(payload, cfg)
        r2 = record_consent(payload, cfg)
        self.assertTrue(r1["saved"])
        self.assertEqual(r1["event_id"], r2["event_id"])
        self.assertFalse(frappe.has_permission(LOG_DT, "read", user="Guest"))

        frappe.set_user("Administrator")
        log_doc = frappe.get_doc(LOG_DT, r1["event_id"])
        log_doc.language = "tr"
        with self.assertRaises(frappe.PermissionError):
            log_doc.save(ignore_permissions=True)

        bundle = export_consent_records(consent_id=CID)
        self.assertEqual(bundle["log_count"], 1)
        self.assertEqual(bundle["logs"][0]["consent_id"], CID)

        dry = prune_expired_logs(dry_run=1)
        self.assertTrue(dry["dry_run"])

        erased = delete_consent_records(consent_id=CID)
        self.assertEqual(erased["deleted"], 1)
        self.assertEqual(frappe.db.count(LOG_DT, {"consent_id": CID}), 0)
