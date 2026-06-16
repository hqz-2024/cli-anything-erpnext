# cli-anything-erpnext Test Plan

## Test Inventory Plan

- `test_core.py`: unit tests for output, input parsing, errors, config, session, API client, and domain services.
- `test_cli.py`: Click runner tests for JSON command behavior, auth/profile configuration, dry-run safety, and command group wiring.
- `test_full_e2e.py`: subprocess tests and real ERPNext tests against `http://localhost:8090`.

## Unit Test Plan

- `core.output`: success and error envelopes.
- `core.input`: inline JSON and file-based JSON parsing.
- `core.errors`: Frappe exception normalization and suggestions.
- `core.config`: default local profile, active profile, token redaction, locked JSON save.
- `core.session`: REPL state persistence.
- `core.api`: login, token auth, GET/POST routing, retry on transient lock errors.
- Domain modules: verify they call the expected Frappe methods and return normalized data.

## E2E Test Plan

- Verify installed command discovery with `_resolve_cli("cli-anything-erpnext")`.
- Verify `--help` and `--json site status`.
- Verify login, whoami, DocType schema, Customer create/read/update/delete against the local Docker ERPNext.
- Verify safe attachment flow with a small text file.
- Verify auth login writes an isolated profile, token auth saves redacted secrets, profile switching works, and auth dry-run does not create a client or write config.

## Realistic Workflow Scenarios

### Customer Maintenance

Simulates an agent inspecting the Customer DocType, creating a test customer, updating it, attaching a note, and cleaning it up.

Operations chained:

1. Login as Administrator.
2. Run site status.
3. Fetch Customer schema.
4. Create a uniquely named Customer.
5. Read and update the Customer.
6. Attach a text file.
7. Delete the attachment and Customer.

Verified:

- CLI returns JSON envelopes.
- ERPNext returns the created document.
- The updated field is visible after read.
- Cleanup leaves no test document behind.
