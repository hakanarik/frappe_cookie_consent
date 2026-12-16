"""Strict projection of public tracking configuration. No executable code accepted."""

import json
import re

GTM_ID = re.compile(r"GTM-[A-Z0-9]{4,32}\Z")
COOKIE_NAME = re.compile(r"[A-Za-z0-9_.-]{1,128}\Z")
DOMAIN = re.compile(r"\.?[a-zA-Z0-9](?:[a-zA-Z0-9.-]{0,251}[a-zA-Z0-9])?\Z")
PROTECTED = {
    "sid", "user_id", "full_name", "system_user", "user_image", "csrf_token",
    "preferred_language", "language", "session", "session_id", "fcc_consent",
    "last_active", "io", "logged_in",
}
CATEGORIES = ("analytics", "marketing")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate cookie cleanup rule key.")
        result[key] = value
    return result


def parse_cleanup_rules(raw):
    if raw is None or raw == "":
        raw = "{}"
    if not isinstance(raw, str) or len(raw) > 32000:
        raise ValueError("Cookie cleanup rules must be a bounded JSON object.")
    try:
        data = json.loads(raw, object_pairs_hook=_unique)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Invalid cookie cleanup JSON.") from exc
    if not isinstance(data, dict) or set(data) - set(CATEGORIES):
        raise ValueError("Cleanup rules must be keyed by analytics or marketing.")
    result = {category: [] for category in CATEGORIES}
    for category, rules in data.items():
        if not isinstance(rules, list) or len(rules) > 64:
            raise ValueError("Provide at most 64 cookie rules per category.")
        for rule in rules:
            if not isinstance(rule, dict) or set(rule) - {"name", "prefix", "path", "domain"}:
                raise ValueError("Invalid cookie cleanup rule.")
            if ("name" in rule) == ("prefix" in rule):
                raise ValueError("Use exactly one cookie name or prefix.")
            kind = "prefix" if "prefix" in rule else "name"
            token = rule[kind]
            if not isinstance(token, str) or not COOKIE_NAME.fullmatch(token):
                raise ValueError("Invalid cookie name or prefix.")
            if kind == "prefix" and len(token) < 3:
                raise ValueError("Cookie cleanup prefixes require at least 3 characters.")
            lowered = token.lower()
            if lowered in PROTECTED or (kind == "prefix" and any(p.startswith(lowered) for p in PROTECTED)):
                raise ValueError("Essential, session and consent cookies cannot be cleanup targets.")
            path = rule.get("path", "/")
            domain = rule.get("domain", "")
            if (not isinstance(path, str) or not path.startswith("/") or len(path) > 256
                    or any(ord(c) < 33 or ord(c) > 126 or c in ";,\\" for c in path)):
                raise ValueError("Invalid cookie path.")
            if not isinstance(domain, str) or (domain and not DOMAIN.fullmatch(domain)):
                raise ValueError("Invalid cookie domain.")
            if domain and (".." in domain or any(not part or part.startswith("-") or part.endswith("-")
                                                  for part in domain.lstrip(".").split("."))):
                raise ValueError("Invalid cookie domain.")
            clean = {kind: token, "path": path}
            if domain:
                clean["domain"] = domain.lower()
            if clean in result[category]:
                raise ValueError("Duplicate cookie cleanup rule.")
            result[category].append(clean)
    # A cookie cannot be unambiguously removed with category-specific consent if
    # both categories claim it. Treat names conservatively regardless of scope.
    for a in result["analytics"]:
        for b in result["marketing"]:
            av, bv = a.get("name", a.get("prefix")), b.get("name", b.get("prefix"))
            if av == bv or ("prefix" in a and bv.startswith(av)) or ("prefix" in b and av.startswith(bv)):
                raise ValueError("Do not assign overlapping cookie names to two categories.")
    return result


def tracking_config(settings, flag):
    def optional_flag(key):
        value = settings.get(key)
        return flag(0 if value is None else value)

    gtm = optional_flag("gtm_enabled")
    scripts = optional_flag("manage_optional_scripts")
    container = settings.get("gtm_container_id")
    if container is None:
        container = ""
    if not isinstance(container, str) or (container and not GTM_ID.fullmatch(container)):
        raise ValueError("Use a valid GTM container ID (GTM-...).")
    if gtm and not container:
        raise ValueError("Configure the GTM container ID before enabling GTM.")
    return {
        "gtm_enabled": gtm,
        "gtm_container_id": container if gtm else "",
        "manage_optional_scripts": scripts,
        "cookie_cleanup_rules": parse_cleanup_rules(settings.get("cookie_cleanup_rules")),
    }
