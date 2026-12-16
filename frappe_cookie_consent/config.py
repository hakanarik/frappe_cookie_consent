"""Validate and project the public configuration; independent of the Frappe runtime."""

import json
import re
from urllib.parse import urlsplit

from frappe_cookie_consent.retention import validate_retention
from frappe_cookie_consent.tracking_config import tracking_config

LANGUAGE_CODE = re.compile(r"[a-z]{2,8}(?:-[a-z0-9]{1,8})*\Z")
TEXT_FIELDS = (
    "consent_title", "consent_description", "accept_all", "reject_all",
    "manage_preferences", "preferences_title", "save_preferences", "close_preferences",
    "necessary_title", "necessary_description", "analytics_title", "analytics_description",
    "marketing_title", "marketing_description", "privacy_label", "cookie_label",
)
URL_FIELDS = ("privacy_url", "cookie_url")
MAX_TRANSLATIONS_SIZE = 256_000


def _flag(value):
    if value is True or type(value) is int and value == 1 or value == "1":
        return True
    if value is False or type(value) is int and value == 0 or value == "0":
        return False
    raise ValueError("Invalid checkbox value.")


def _integer(value, field, low, high):
    if type(value) is int:
        number = value
    elif isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
        number = int(value)
    else:
        raise ValueError(f"{field} must be an integer.")
    if not low <= number <= high:
        raise ValueError(f"{field} must be between {low} and {high}.")
    return number


def _url(value):
    if not isinstance(value, str) or len(value) > 2048:
        raise ValueError("Invalid policy URL.")
    if not value:
        return ""
    if any(char.isspace() or ord(char) < 32 for char in value) or "\\" in value:
        raise ValueError("Policy URLs must not contain whitespace or backslashes.")
    try:
        parts = urlsplit(value)
        if value.startswith("/") and not value.startswith("//") and not parts.netloc:
            return value
        if parts.scheme == "https" and parts.hostname and not parts.username and not parts.password:
            return value
    except ValueError:
        pass
    raise ValueError("Use a site-relative URL or an HTTPS policy URL.")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key in translations.")
        result[key] = value
    return result


def parse_translations(raw):
    if not isinstance(raw, str) or len(raw) > MAX_TRANSLATIONS_SIZE:
        raise ValueError("Translations must be a JSON object within the supported size.")
    try:
        translations = json.loads(raw, object_pairs_hook=_unique_object)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Translations must be valid JSON.") from exc
    if not isinstance(translations, dict) or not translations:
        raise ValueError("Configure at least one language.")
    public = {}
    for language, profile in translations.items():
        if len(language) > 100 or not LANGUAGE_CODE.fullmatch(language) or not isinstance(profile, dict):
            raise ValueError("Use lowercase language codes such as en, tr, pt-br or zh-hant.")
        if set(profile) - set(TEXT_FIELDS) - set(URL_FIELDS) - {"rtl"}:
            raise ValueError("Unknown translation field.")
        clean = {}
        for field in TEXT_FIELDS:
            value = profile.get(field)
            if not isinstance(value, str) or not value.strip() or len(value) > 4000:
                raise ValueError(f"Language {language}: {field} requires nonempty plain text.")
            clean[field] = value
        for field in URL_FIELDS:
            clean[field] = _url(profile.get(field, ""))
        rtl = profile.get("rtl", False)
        if type(rtl) is not bool:
            raise ValueError(f"Language {language}: rtl must be true or false.")
        clean["rtl"] = rtl
        public[language] = clean
    return public


def public_config(settings):
    """Only explicit public fields leave this function."""
    if not _flag(settings.get("enabled", 0)):
        return {"enabled": False}
    return validate_settings(settings)


def validate_settings(settings):
    enabled = _flag(settings.get("enabled", 0))
    analytics = _flag(settings.get("analytics_enabled", 0))
    marketing = _flag(settings.get("marketing_enabled", 0))
    logging = _flag(settings.get("logging_enabled", 0))
    translations = parse_translations(settings.get("translations"))
    default_language = settings.get("default_language")
    if not isinstance(default_language, str) or default_language not in translations:
        raise ValueError("Default language must exist in translations.")
    revision = _integer(settings.get("revision"), "Revision", 1, 2147483647)
    expiry = _integer(settings.get("expiry_days"), "Expiry days", 1, 365)
    if enabled and not (analytics or marketing):
        raise ValueError("Enable at least one optional category before enabling the banner.")
    # Validate admin-only retention fields without exposing them in public config.
    validate_retention(settings)
    return {
        "enabled": enabled,
        "revision": revision,
        "expiry_days": expiry,
        "default_language": default_language,
        "analytics_enabled": analytics,
        "marketing_enabled": marketing,
        "logging_enabled": logging,
        **tracking_config(settings, _flag),
        "translations": translations,
    }
