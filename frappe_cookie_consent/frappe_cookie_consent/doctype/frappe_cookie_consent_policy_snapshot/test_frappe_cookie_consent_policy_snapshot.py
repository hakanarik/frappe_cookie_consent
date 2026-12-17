"""Native Frappe integration tests for Frappe Cookie Consent Policy Snapshot."""

import frappe
from frappe.tests import IntegrationTestCase

SETTINGS = "Frappe Cookie Consent Settings"
SNAP_DT = "Frappe Cookie Consent Policy Snapshot"


class TestFrappeCookieConsentPolicySnapshot(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()
        super().tearDown()

    def test_snapshot_captured_on_enable_and_immutable(self):
        frappe.set_user("Administrator")
        doc = frappe.get_single(SETTINGS)
        doc.enabled = 1
        doc.revision = 1
        doc.analytics_enabled = 1
        doc.save(ignore_permissions=True)

        snaps = frappe.get_all(SNAP_DT, filters={"revision": 1}, pluck="name")
        self.assertTrue(len(snaps) >= 1)

        snap = frappe.get_doc(SNAP_DT, snaps[0])
        snap.default_language = "tr"
        with self.assertRaises(frappe.PermissionError):
            snap.save(ignore_permissions=True)
        self.assertFalse(frappe.has_permission(SNAP_DT, "read", user="Guest"))
