import frappe
from frappe.model.document import Document

from frappe_cookie_consent.config import validate_settings
from frappe_cookie_consent.snapshots import capture_policy_snapshot


class FrappeCookieConsentSettings(Document):
    def validate(self):
        try:
            validate_settings(self)
        except ValueError as exc:
            frappe.throw(str(exc))

    def on_update(self):
        if int(self.enabled or 0):
            capture_policy_snapshot(self)
