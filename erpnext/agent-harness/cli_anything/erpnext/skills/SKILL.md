---
name: cli-anything-erpnext
description: Use when controlling ERPNext or Frappe through the cli-anything ERPNext CLI, including DocType CRUD, metadata introspection, reports, files, print output, workflows, fixtures, and whitelisted method calls.
---

# cli-anything-erpnext

Use `cli-anything-erpnext` to control ERPNext through real Frappe APIs. Prefer
one-shot commands with `--json`; the default REPL is a discovery shell that points
agents back to structured commands.

## Local ERPNext

Default local site:

- URL: `http://localhost:8090`
- User: `Administrator`
- Typical password in this workspace: `admin`

Current profile data lives under `ERPNEXT_CLI_HOME` when set, otherwise under
`~/.erpnext-cli/config.json`. Live `auth login`, `auth token`, `auth use`, and
`auth whoami` commands are planned for the next implementation phase; until then,
use the default local profile, `--profile`, and `--url` overrides.

## Agent Flow

1. `cli-anything-erpnext --json site status`
2. `cli-anything-erpnext --json doctype schema Customer`
3. `cli-anything-erpnext --json doctype required Customer`
4. `cli-anything-erpnext --json doc list Customer --fields "[\"name\",\"customer_name\"]" --limit 5`
5. `cli-anything-erpnext --json --dry-run doc create Customer --data "{\"customer_name\":\"Acme\",\"customer_type\":\"Company\"}"`
6. `cli-anything-erpnext --json doc create Customer --data "{\"customer_name\":\"Acme\",\"customer_type\":\"Company\"}"`
7. `cli-anything-erpnext --json doc get Customer CUST-0001`

## Command Groups

| Group | Use |
| --- | --- |
| `site` | Check ERPNext reachability and current user. |
| `doctype` | List DocTypes and inspect schemas or required fields. |
| `doc` | List, count, get, create, update, set, delete, rename, submit, and cancel documents. |
| `method` | Call whitelisted Frappe dotted-path methods. |
| `report` | List, run, and export reports to JSON or CSV. |
| `file` | Upload, list, and delete File documents and attachments. |
| `print` | List print formats and render document HTML. |
| `workflow` | List and apply workflow actions. |
| `fixture` | Import and export JSON document fixtures. |
| `auth` | Reserved for live login/profile commands in the next phase. |

## Practical Examples

```powershell
cli-anything-erpnext --json --url http://localhost:8090 site status
cli-anything-erpnext --json doctype list --module Selling
cli-anything-erpnext --json doctype schema Customer
cli-anything-erpnext --json doc count Customer --filters "{}"
cli-anything-erpnext --json method call frappe.client.get_count --args "{\"doctype\":\"Customer\"}"
cli-anything-erpnext --json report export "Customer Ledger" --format csv --filters "{}" --out .\customer-ledger.csv
```

## Rules For Agents

- Always put root options before the command group: `cli-anything-erpnext --json doc list Customer`.
- Inspect DocType schema and required fields before creating or updating documents.
- Use `--dry-run` before mutations when you are not certain about payload shape.
- Treat successful non-dry-run ERPNext mutations as committed server-side operations.
- Use `method call` only for whitelisted methods and prefer explicit `--method POST` for mutations.
- Read JSON error envelopes and follow their `error.suggestion` field when present.
- Do not scrape human output when `--json` is available.
