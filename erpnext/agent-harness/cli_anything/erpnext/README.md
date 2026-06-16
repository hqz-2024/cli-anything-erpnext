# cli-anything-erpnext

Agent-oriented CLI harness for ERPNext and Frappe. It talks to real Frappe HTTP
APIs and returns structured envelopes for agent workflows.

## Install

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
pip install -e .
```

## Local Site

Default local ERPNext target:

- URL: `http://localhost:8090`
- User: `Administrator`
- Typical password in this workspace: `admin`

Root options must come before the command group:

```powershell
cli-anything-erpnext --json --url http://localhost:8090 site status
cli-anything-erpnext
```

The no-argument command opens the lightweight REPL. Type `help`, `exit`, `quit`,
or `:q`.

## DocType Discovery

```powershell
cli-anything-erpnext --json doctype list --module Selling
cli-anything-erpnext --json doctype schema Customer
cli-anything-erpnext --json doctype required Customer
```

## Document CRUD

```powershell
cli-anything-erpnext --json doc list Customer --fields "[\"name\",\"customer_name\"]" --limit 5
cli-anything-erpnext --json --dry-run doc create Customer --data "{\"customer_name\":\"Acme\",\"customer_type\":\"Company\"}"
cli-anything-erpnext --json doc create Customer --data "{\"customer_name\":\"Acme\",\"customer_type\":\"Company\"}"
cli-anything-erpnext --json doc get Customer CUST-0001
cli-anything-erpnext --json doc update Customer CUST-0001 --data "{\"customer_name\":\"Acme Updated\"}"
cli-anything-erpnext --json doc delete Customer CUST-0001 --yes
```

## Method Calls

```powershell
cli-anything-erpnext --json method call frappe.auth.get_logged_user
cli-anything-erpnext --json method call frappe.client.get_count --args "{\"doctype\":\"Customer\"}"
cli-anything-erpnext --json method call frappe.client.set_value --method POST --args "{\"doctype\":\"Customer\",\"name\":\"CUST-0001\",\"fieldname\":\"customer_name\",\"value\":\"Acme Updated\"}"
```

## Reports

```powershell
cli-anything-erpnext --json report list --doctype Customer
cli-anything-erpnext --json report run "Customer Ledger" --filters "{}"
cli-anything-erpnext --json report export "Customer Ledger" --format csv --filters "{}" --out .\customer-ledger.csv
```

## Files And Print Output

```powershell
cli-anything-erpnext --json file upload .\note.txt --doctype Customer --docname CUST-0001
cli-anything-erpnext --json file list Customer CUST-0001
cli-anything-erpnext --json print formats "Sales Invoice"
cli-anything-erpnext --json print html "Sales Invoice" SINV-0001 --out .\invoice.html
```

## Workflows And Fixtures

```powershell
cli-anything-erpnext --json workflow actions "Expense Claim" EXP-0001
cli-anything-erpnext --json workflow apply "Expense Claim" EXP-0001 Approve
cli-anything-erpnext --json fixture export Customer --filters "{}" --out .\customers.json
cli-anything-erpnext --json fixture import .\customers.json
```

## Auth Commands

Use password login for local/session profiles:

```powershell
cli-anything-erpnext --json auth login --url http://localhost:8090 --user Administrator --password admin --profile local
cli-anything-erpnext --json auth whoami
cli-anything-erpnext --json auth profiles
cli-anything-erpnext --json auth use local
```

Use token auth for remote API key/secret profiles:

```powershell
cli-anything-erpnext --json auth token --url https://erp.example.com --api-key KEY --api-secret SECRET --profile remote
cli-anything-erpnext --json auth use remote
```

## Tests

```powershell
cd C:\Users\bestarc\Desktop\erpnext-cli\erpnext\agent-harness
python -B -m pytest cli_anything/erpnext/tests -v
$env:CLI_ANYTHING_FORCE_INSTALLED='1'; python -B -m pytest cli_anything/erpnext/tests -v -s; Remove-Item Env:\CLI_ANYTHING_FORCE_INSTALLED
```
