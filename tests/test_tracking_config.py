import json
import unittest

from frappe_cookie_consent.tracking_config import parse_cleanup_rules, tracking_config
from frappe_cookie_consent.config import _flag


class TrackingConfigTests(unittest.TestCase):
    def test_defaults_and_legacy_missing_values(self):
        for settings in ({}, {"gtm_enabled": None, "manage_optional_scripts": None}):
            self.assertEqual(tracking_config(settings, _flag), {
                "gtm_enabled": False, "gtm_container_id": "", "manage_optional_scripts": False,
                "cookie_cleanup_rules": {"analytics": [], "marketing": []}
            })

    def test_gtm_opt_in(self):
        self.assertTrue(tracking_config({"gtm_enabled": 1, "gtm_container_id": "GTM-ABC123"}, _flag)["gtm_enabled"])
        self.assertEqual(tracking_config({"gtm_container_id": "GTM-ABC123"}, _flag)["gtm_container_id"], "")

    def test_invalid_gtm(self):
        for value in ("", "G-ABC123", "https://example.com", "GTM-ABC123?x=y", "GTM-abc123", 123):
            with self.subTest(value=value), self.assertRaises(ValueError):
                tracking_config({"gtm_enabled": 1, "gtm_container_id": value}, _flag)

    def test_valid_cleanup(self):
        rules = {"analytics": [{"name": "_gid"}, {"prefix": "_ga_", "domain": ".example.org", "path": "/"}],
                 "marketing": [{"name": "_gcl_au"}]}
        result = parse_cleanup_rules(json.dumps(rules))
        self.assertEqual(result["analytics"][0], {"name": "_gid", "path": "/"})
        self.assertEqual(result["analytics"][1]["prefix"], "_ga_")
        self.assertEqual(result["marketing"][0]["name"], "_gcl_au")

    def test_reject_unsafe_rules(self):
        for rule in (
            {"name": "sid"}, {"name": "fcc_consent"}, {"prefix": "fcc"}, {"prefix": "ses"},
            {"prefix": "_"}, {"name": ".*"}, {"name": "_ga", "prefix": "_ga"},
            {"name": "_ga", "path": "/; Secure"}, {"name": "_ga", "domain": "https://example.org"},
            {"name": "_ga", "domain": "bad..org"}, {"name": "_ga", "regex": ".*"},
        ):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                parse_cleanup_rules(json.dumps({"analytics": [rule]}))

    def test_reject_overlapping_categories_and_unknown_keys(self):
        for data in ({"necessary": [{"name": "_ga"}]},
                     {"analytics": [{"prefix": "_ga"}], "marketing": [{"name": "_ga_123"}]},
                     {"analytics": [{"name": "_gid"}, {"name": "_gid"}]},
                     {"analytics": {"name": "_ga"}}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_cleanup_rules(json.dumps(data))
        with self.assertRaises(ValueError):
            parse_cleanup_rules('{"analytics":[],"analytics":[]}')
