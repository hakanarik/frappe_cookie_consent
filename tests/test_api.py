import importlib
import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch

from test_events import event


class PermissionDenied(Exception):
    pass


class InvalidEvent(Exception):
    pass


class DuplicateEntry(Exception):
    pass


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.frappe = ModuleType("frappe")
        self.frappe.whitelist = lambda **kwargs: lambda f: f
        self.frappe.PermissionError = PermissionDenied
        self.frappe.ValidationError = InvalidEvent
        self.frappe.DuplicateEntryError = DuplicateEntry
        self.frappe.session = SimpleNamespace(user="Guest")
        self.frappe.db = SimpleNamespace(exists=Mock(return_value=False))
        self.frappe.get_doc = Mock()
        self.frappe.throw = lambda message, exc: (_ for _ in ()).throw(exc(message))
        limiter = ModuleType("frappe.rate_limiter")
        limiter.rate_limit = lambda **kwargs: lambda f: f
        self.modules = patch.dict(sys.modules, {"frappe": self.frappe, "frappe.rate_limiter": limiter})
        self.modules.start()
        self.addCleanup(self.modules.stop)
        self.api = importlib.import_module("frappe_cookie_consent.api")
        self.addCleanup(sys.modules.pop, "frappe_cookie_consent.api", None)
        self.config = {"enabled": True, "logging_enabled": True, "revision": 1, "translations": {"en": {}},
                       "analytics_enabled": True, "marketing_enabled": True}

    def test_record(self):
        result = self.api.record_consent(event(), self.config)
        self.assertTrue(result["saved"])
        fields = self.frappe.get_doc.call_args.args[0]
        self.assertEqual(set(fields), {"doctype", "consent_id", "revision", "categories_json", "language",
                                      "client_timestamp", "recorded_at_utc"})
        self.frappe.get_doc.return_value.insert.assert_called_once_with(ignore_permissions=True, set_name=result["event_id"])

    def test_existing_and_race(self):
        self.frappe.db.exists.return_value = True
        self.assertTrue(self.api.record_consent(event(), {**self.config, "revision": 2})["saved"])
        self.frappe.get_doc.assert_not_called()
        self.frappe.db.exists.return_value = False
        self.frappe.get_doc.return_value.insert.side_effect = DuplicateEntry
        self.assertTrue(self.api.record_consent(event(), self.config)["saved"])

    def test_disabled_and_invalid(self):
        self.assertFalse(self.api.record_consent(event(), {**self.config, "logging_enabled": False})["saved"])
        with self.assertRaises(InvalidEvent):
            self.api.record_consent(event(), {**self.config, "revision": 2})
        self.frappe.get_doc.assert_not_called()

    def test_authenticated_and_cross_origin(self):
        self.frappe.session.user = "Administrator"
        with self.assertRaises(PermissionDenied):
            self.api.save_consent()
        self.frappe.session.user = "Guest"
        self.frappe.local = SimpleNamespace(request=SimpleNamespace(headers={"Sec-Fetch-Site": "cross-site"}))
        with self.assertRaises(PermissionDenied):
            self.api.save_consent()
        self.frappe.get_doc.assert_not_called()
