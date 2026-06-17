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

CLI coverage:

- `site status` checks reachability and the active Frappe user.
- `doctype list/schema/required` gives agents schema-first introspection.
- `doc list/count/get/create/update/set/delete/rename/submit/cancel` controls any DocType through resource and `frappe.client.*` APIs.
- `method call/describe` exposes whitelisted dotted-path methods.
- `report list/run/export`, `file upload/list/delete`, `print formats/html`, `workflow actions/apply`, and `fixture export/import` cover common ERPNext agent workflows.

Agent-facing surfaces:

- Run `cli-anything-erpnext` with no subcommand to open the lightweight REPL.
- Run `cli-anything-erpnext --json ...` for all automation workflows.
- The canonical skill file is `skills/cli-anything-erpnext/SKILL.md`.
- The packaged skill copy is `cli_anything/erpnext/skills/SKILL.md`.

Known next implementation step:

- Wire live `auth login`, `auth whoami`, `auth profiles`, `auth use`, and `auth token` commands to the existing config and auth service code.
