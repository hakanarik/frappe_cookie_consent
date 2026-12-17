frappe.ui.form.on("Frappe Cookie Consent Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Consent Logs"), () => {
			frappe.set_route("List", "Frappe Cookie Consent Log");
		}, __("Governance"));

		frm.add_custom_button(__("Policy Snapshots"), () => {
			frappe.set_route("List", "Frappe Cookie Consent Policy Snapshot");
		}, __("Governance"));

		frm.add_custom_button(__("Export Consent Records (JSON)"), () => {
			const dialog = new frappe.ui.Dialog({
				title: __("Export Consent Records"),
				fields: [
					{
						fieldname: "consent_id",
						label: __("Consent ID (optional UUIDv4)"),
						fieldtype: "Data",
						description: __("Leave blank to export by date range."),
					},
					{
						fieldname: "from_date",
						label: __("From Date (UTC, optional)"),
						fieldtype: "Date",
					},
					{
						fieldname: "to_date",
						label: __("To Date (UTC, optional)"),
						fieldtype: "Date",
					},
					{
						fieldname: "limit",
						label: __("Max Records"),
						fieldtype: "Int",
						default: 1000,
					},
				],
				primary_action_label: __("Export JSON"),
				primary_action(values) {
					frappe.call({
						method: "frappe_cookie_consent.api.export_consent_records",
						args: {
							consent_id: values.consent_id || null,
							from_date: values.from_date || null,
							to_date: values.to_date || null,
							limit: values.limit || 1000,
						},
						callback(r) {
							if (!r.message) return;
							const blob = new Blob([JSON.stringify(r.message, null, 2)], {
								type: "application/json",
							});
							const url = URL.createObjectURL(blob);
							const a = document.createElement("a");
							a.href = url;
							a.download = `consent-export-${frappe.datetime.now_date()}.json`;
							document.body.appendChild(a);
							a.click();
							a.remove();
							URL.revokeObjectURL(url);
							frappe.show_alert({
								message: __("Exported {0} consent log record(s).", [r.message.log_count]),
								indicator: "green",
							});
							dialog.hide();
						},
					});
				},
			});
			dialog.show();
		}, __("Governance"));

		frm.add_custom_button(__("Delete by Consent ID"), () => {
			const dialog = new frappe.ui.Dialog({
				title: __("Delete Consent Records by Consent ID"),
				fields: [
					{
						fieldname: "consent_id",
						label: __("Consent ID (UUIDv4)"),
						fieldtype: "Data",
						reqd: 1,
						description: __("Permanently removes matching Frappe Cookie Consent Log rows."),
					},
				],
				primary_action_label: __("Delete Records"),
				primary_action(values) {
					frappe.confirm(
						__("Permanently delete all consent log entries for Consent ID {0}?", [
							frappe.utils.escape_html(values.consent_id),
						]),
						() => {
							frappe.call({
								method: "frappe_cookie_consent.api.delete_consent_records",
								args: { consent_id: values.consent_id },
								callback(r) {
									if (!r.message) return;
									frappe.show_alert({
										message: __("Deleted {0} consent log record(s).", [r.message.deleted]),
										indicator: "orange",
									});
									dialog.hide();
								},
							});
						}
					);
				},
			});
			dialog.show();
		}, __("Governance"));

		frm.add_custom_button(__("Prune Expired Logs"), () => {
			frappe.call({
				method: "frappe_cookie_consent.api.prune_expired_logs",
				args: { dry_run: 1 },
				callback(r) {
					if (!r.message) return;
					const { matched, retention_days, cutoff_utc } = r.message;
					if (!matched) {
						frappe.msgprint(
							__("No consent log rows are older than {0} day(s) (cutoff {1}).", [
								retention_days,
								cutoff_utc,
							])
						);
						return;
					}
					frappe.confirm(
						__("Permanently delete {0} consent log row(s) recorded before {1} ({2} days)?", [
							matched,
							cutoff_utc,
							retention_days,
						]),
						() => {
							frappe.call({
								method: "frappe_cookie_consent.api.prune_expired_logs",
								args: { dry_run: 0 },
								callback(res) {
									if (!res.message) return;
									frappe.show_alert({
										message: __("Pruned {0} expired consent log row(s).", [res.message.deleted]),
										indicator: "green",
									});
								},
							});
						}
					);
				},
			});
		}, __("Governance"));
	},
});
