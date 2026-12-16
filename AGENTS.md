# Engineering guidance

- Native Frappe configuration, permissions and DocTypes first. Do not modify Frappe core.
- Use upstream Orestbida CookieConsent as the only frontend consent engine. Preserve the upstream license and verify any asset update against a tagged release.
- Keep this application generic: no customer credentials, domains, analytics account IDs or production policies in source.
- Public tracking and consent UI must be explicit site/template opt-in, not global Desk or website includes.
- Keep optional data collection fail-closed; verify consent and withdrawal behavior in an actual Frappe site before release. Separate source/mock verification from real runtime evidence.
- Keep language profiles extensible and route/document-language driven. Never execute translation markup or arbitrary scripts from configuration.
- Scope changes, production releases and final acceptance require the maintainer's approval. Do not self-approve.
- Use English for code, docs, PRs, and technical evidence.
