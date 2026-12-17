"""Native Frappe Desk app permission helpers."""

import frappe


def has_app_permission():
    """Show the Cookie Consent app tile only to System Managers."""
    user = getattr(frappe.session, "user", None)
    if not user or user == "Guest":
        return False
    if user == "Administrator":
        return True
    return "System Manager" in frappe.get_roles(user)
