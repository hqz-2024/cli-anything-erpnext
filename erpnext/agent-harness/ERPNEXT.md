# ERPNext Harness Notes

This harness controls ERPNext through Frappe HTTP APIs instead of browser automation.

Local development site:

- URL: `http://localhost:8090`
- Compose project: `erpnext_cli`
- ERPNext image: `frappe/erpnext:v16.22.0`

Primary API surfaces:

- `/api/method/login`
- `/api/resource/<DocType>`
- `/api/method/frappe.client.*`
- `/api/method/frappe.desk.form.load.getdoctype`
- `/api/method/<dotted.path>`
