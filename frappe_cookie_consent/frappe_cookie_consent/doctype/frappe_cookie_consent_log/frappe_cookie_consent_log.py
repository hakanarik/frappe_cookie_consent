import frappe
from frappe.model.document import Document


class FrappeCookieConsentLog(Document):
    def validate(self):
        if not self.is_new():
            frappe.throw("Consent events cannot be edited.", frappe.PermissionError)
