import json
import unittest

from frappe_cookie_consent.config import parse_translations, public_config, validate_settings
from pathlib import Path

SETTINGS = Path(__file__).resolve().parents[1] / "frappe_cookie_consent/frappe_cookie_consent/doctype/frappe_cookie_consent_settings/frappe_cookie_consent_settings.json"
DEFAULT_TRANSLATIONS = next(field["default"] for field in json.loads(SETTINGS.read_text())["fields"] if field["fieldname"] == "translations")


class PublicConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.settings = {
            "enabled": 1, "analytics_enabled": 1, "marketing_enabled": 1,
            "default_language": "en", "revision": 1, "expiry_days": 182,
            "translations": DEFAULT_TRANSLATIONS, "secret": "not public",
        }

    def profiles(self):
        return json.loads(self.settings["translations"])

    def test_disabled_returns_only_enabled(self):
        self.assertEqual(public_config({"enabled": 0, "secret": "x"}), {"enabled": False})

    def test_projection(self):
        result = public_config(self.settings)
        self.assertTrue(result["enabled"])
        self.assertEqual(result["revision"], 1)
        self.assertNotIn("secret", result)
        self.assertEqual(set(result["translations"]), {"en", "tr"})

    def test_unrestricted_language_and_rtl(self):
        profiles = self.profiles()
        profiles["ar-eg"] = dict(profiles["en"], rtl=True)
        profiles["zh-hant"] = profiles["en"]
        self.settings["translations"] = json.dumps(profiles)
        self.settings["default_language"] = "ar-eg"
        config = validate_settings(self.settings)
        self.assertTrue(config["translations"]["ar-eg"]["rtl"])
        self.assertIn("zh-hant", config["translations"])

    def test_invalid_type_and_fallback(self):
        for key, value in [("revision", True), ("expiry_days", 0),
                           ("default_language", "fr"), ("enabled", "false")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_settings(dict(self.settings, **{key: value}))

    def test_optional_category_required_for_enabled_banner(self):
        with self.assertRaises(ValueError):
            validate_settings(dict(self.settings, analytics_enabled=0, marketing_enabled=0))

    def test_policy_url_validation(self):
        for url in ("javascript:alert(1)", "//example.org", "https://user@example.org", "/\\evil",
                    "/p\nq", "http://example.org"):
            profile = self.profiles()
            profile["en"]["privacy_url"] = url
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_translations(json.dumps(profile))
        profile = self.profiles()
        profile["en"]["privacy_url"] = "/privacy"
        profile["en"]["cookie_url"] = "https://example.org/cookies"
        self.assertEqual(parse_translations(json.dumps(profile))["en"]["privacy_url"], "/privacy")

    def test_partial_and_duplicate_translation_rejected(self):
        for raw in ('{"en": {}}', '{"en": {}, "en": {}}', '[]', '{'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_translations(raw)

    def test_unknown_field_rejected(self):
        profiles = self.profiles()
        profiles["en"]["unknown"] = "x"
        with self.assertRaises(ValueError):
            parse_translations(json.dumps(profiles))

    def test_text_is_preserved_for_frontend_escaping(self):
        profiles = self.profiles()
        profiles["en"]["consent_title"] = "<b>Untrusted text</b>"
        self.assertEqual(parse_translations(json.dumps(profiles))["en"]["consent_title"],
                         "<b>Untrusted text</b>")


if __name__ == "__main__":
    unittest.main()
