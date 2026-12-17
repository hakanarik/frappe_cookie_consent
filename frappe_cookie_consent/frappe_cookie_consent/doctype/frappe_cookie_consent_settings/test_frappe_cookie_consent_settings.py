"""Native Frappe integration tests for Frappe Cookie Consent Settings."""

import json

import frappe
from frappe.tests import IntegrationTestCase

from frappe_cookie_consent.api import get_public_config
from frappe_cookie_consent.permissions import has_app_permission

SETTINGS = "Frappe Cookie Consent Settings"


class TestFrappeCookieConsentSettings(IntegrationTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()
        super().tearDown()

    def test_disabled_public_config_only_returns_enabled_false(self):
        frappe.set_user("Administrator")
        doc = frappe.get_single(SETTINGS)
        doc.enabled = 0
        doc.save(ignore_permissions=True)

        frappe.set_user("Guest")
        self.assertEqual(get_public_config(), {"enabled": False})

    def test_validation_rejects_invalid_gtm_protected_cookie_and_retention(self):
        frappe.set_user("Administrator")
        for overrides in (
            {"gtm_enabled": 1, "gtm_container_id": "BAD-ID"},
            {"gtm_enabled": 1, "gtm_container_id": ""},
            {"cookie_cleanup_rules": json.dumps({"analytics": [{"name": "sid"}]})},
            {"cookie_cleanup_rules": json.dumps({"analytics": [{"name": "fcc_consent"}]})},
            {"log_retention_days": 0, "auto_prune_expired_logs": 1},
        ):
            doc = frappe.get_single(SETTINGS)
            for key, value in overrides.items():
                setattr(doc, key, value)
            with self.assertRaises(frappe.ValidationError):
                doc.save(ignore_permissions=True)
            frappe.db.rollback()

    def test_app_permission_and_guest_denial(self):
        frappe.set_user("Administrator")
        self.assertTrue(has_app_permission())
        frappe.set_user("Guest")
        self.assertFalse(has_app_permission())
        self.assertFalse(frappe.has_permission(SETTINGS, "read", user="Guest"))
