import frappe
from frappe.model.document import Document


class FrappeCookieConsentPolicySnapshot(Document):
    def validate(self):
        if not self.is_new():
            frappe.throw("Policy snapshots are immutable.", frappe.PermissionError)
