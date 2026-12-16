import copy
import unittest

from frappe_cookie_consent.events import normalize_event, event_id, validate_current_policy, utc_now


def event():
    return {"consent_id": "70c75b8b-6a3e-4a65-9e66-dcdfbb71e32a", "revision": 1,
            "categories": {"necessary": True, "analytics": False, "marketing": False},
            "language": "en", "client_timestamp": "2026-12-17T00:00:00.123Z"}


class TestEvents(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(normalize_event(event()), event())

    def test_invalid(self):
        for field, value in [("consent_id", "bad"), ("revision", True), ("revision", 0),
                             ("language", "EN"), ("client_timestamp", "2026-02-31T00:00:00.000Z"),
                             ("categories", {"necessary": False, "analytics": True, "marketing": False}),
                             ("categories", {"necessary": True, "analytics": 1, "marketing": False})]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                normalize_event({**event(), field: value})

    def test_no_additional_fields(self):
        with self.assertRaises(ValueError):
            normalize_event({**event(), "ip": "127.0.0.1"})

    def test_dedup_language(self):
        self.assertEqual(event_id(event()), event_id({**event(), "language": "tr"}))

    def test_new_action(self):
        initial = event()
        for change in [{"revision": 2}, {"client_timestamp": "2026-12-17T00:00:01.000Z"},
                       {"categories": {"necessary": True, "analytics": True, "marketing": False}}]:
            self.assertNotEqual(event_id(initial), event_id({**initial, **change}))

    def test_policy(self):
        config = {"enabled": True, "logging_enabled": True, "revision": 1,
                  "translations": {"en": {}}, "analytics_enabled": False, "marketing_enabled": True}
        validate_current_policy(event(), config)
        for change in [{"enabled": False}, {"logging_enabled": False}, {"revision": 2}, {"translations": {}}]:
            with self.assertRaises(ValueError):
                validate_current_policy(event(), {**config, **change})
        modified = copy.deepcopy(event())
        modified["categories"]["analytics"] = True
        with self.assertRaises(ValueError):
            validate_current_policy(modified, config)

    def test_server_timestamp(self):
        self.assertEqual(normalize_event({**event(), "client_timestamp": utc_now()})["revision"], 1)
