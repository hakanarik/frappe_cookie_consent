"""Read-only public configuration. Consent recording is not part of v0.1."""

import frappe

from frappe_cookie_consent.config import public_config


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_public_config():
    settings = frappe.get_single("Frappe Cookie Consent Settings")
    try:
        return public_config(settings)
    except ValueError:
        # Invalid configuration never enables consent UI or optional scripts.
        return {"enabled": False}
