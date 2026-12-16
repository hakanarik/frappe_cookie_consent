import frappe
from frappe.model.document import Document

from frappe_cookie_consent.config import validate_settings


class FrappeCookieConsentSettings(Document):
    def validate(self):
        try:
            validate_settings(self)
        except ValueError as exc:
            frappe.throw(str(exc))
