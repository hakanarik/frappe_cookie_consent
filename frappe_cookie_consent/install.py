"""Initialize only absent defaults; never enable the banner automatically."""

import frappe


def after_install():
    settings = frappe.get_single("Frappe Cookie Consent Settings")
    if not settings.get("translations"):
        settings.translations = settings.meta.get_field("translations").default
        settings.save(ignore_permissions=True)
