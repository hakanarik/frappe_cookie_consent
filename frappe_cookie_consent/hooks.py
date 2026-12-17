app_name = "frappe_cookie_consent"
app_title = "Frappe Cookie Consent"
app_publisher = "Hakan Arik"
app_description = "Self-hosted cookie consent powered by Orestbida CookieConsent."
app_email = "arikhakan@gmail.com"
app_license = "MIT"
app_logo_url = "/assets/frappe_cookie_consent/images/cookie-consent-logo.svg"
app_home = "/desk/frappe-cookie-consent"

add_to_apps_screen = [
    {
        "name": app_name,
        "logo": app_logo_url,
        "title": "Cookie Consent",
        "route": app_home,
        "has_permission": "frappe_cookie_consent.permissions.has_app_permission",
    }
]

after_install = "frappe_cookie_consent.install.after_install"

scheduler_events = {
    "daily": [
        "frappe_cookie_consent.retention.run_scheduled_prune",
    ],
}

# Intentionally no app_include_js, web_include_js or web_include_css.
# The site owner selects the public templates that include the frontend.
