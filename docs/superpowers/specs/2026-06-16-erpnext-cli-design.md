# ERPNext CLI-Anything Harness Design

Date: 2026-06-16
Workspace: `C:\Users\bestarc\Desktop\erpnext-cli`
Target package: `cli-anything-erpnext`
Target command: `cli-anything-erpnext`

## Goal

Build an agent-usable CLI harness for ERPNext that can control the full reachable ERPNext/Frappe feature surface through real backend APIs. The CLI should work against the local Docker ERPNext instance at `http://localhost:8090` by default, while supporting arbitrary ERPNext server URLs and credentials from day one.

The harness must follow the `cli-anything` package pattern:

- Python package name: `cli-anything-erpnext`
- Python namespace: `cli_anything.erpnext`
- Console script: `cli-anything-erpnext`
- Click-based command groups
- Default REPL mode when no subcommand is provided
- `--json` machine-readable output on every command
- README, TEST.md, tests, and generated agent skill at `skills/cli-anything-erpnext/SKILL.md`
- Installable with `pip install -e .`

## Context

ERPNext is already installed in this workspace through Docker Compose.

- Local URL: `http://localhost:8090`
- Login verified: `Administrator` / `admin`
- Compose project: `erpnext_cli`
- Image: `frappe/erpnext:v16.22.0`
- Verified versions: `erpnext 16.22.0`, `frappe 16.20.0`

ERPNext exposes a broad dynamic backend through Frappe:

- `/api/resource/<DocType>` for REST-style DocType access
- `/api/method/frappe.client.*` for generic document operations
- `/api/method/frappe.desk.form.load.getdoctype` for metadata/schema discovery
- `/api/method/<dotted.path>` for whitelisted server methods
- Frappe report, file, print, workflow, and desk endpoints for higher-level operations

The design should use these real APIs directly. It should not scrape the web UI or reimplement ERPNext business logic in Python.

## Recommended Approach

Use a hybrid CLI:

1. A dynamic metadata-driven core that can operate on any DocType, including custom DocTypes and future ERPNext modules.
2. A generic whitelisted method caller for feature coverage beyond standard document CRUD.
3. Thin convenience commands for common ERPNext surfaces such as reports, files, print output, workflow actions, and fixtures.

This avoids hand-writing every ERPNext module command. ERPNext's functional breadth comes from DocTypes and whitelisted methods, so the CLI should expose those primitives cleanly for agents.

## Architecture

The harness will live under:

```text
erpnext/
  agent-harness/
    ERPNEXT.md
    setup.py
    cli_anything/
      erpnext/
        __init__.py
        __main__.py
        README.md
        erpnext_cli.py
        core/
          __init__.py
          api.py
          auth.py
          config.py
          doctype.py
          document.py
          errors.py
          files.py
          output.py
          reports.py
          session.py
        utils/
          __init__.py
          repl_skin.py
        skills/
          SKILL.md
        tests/
          TEST.md
          test_core.py
          test_full_e2e.py
skills/
  cli-anything-erpnext/
    SKILL.md
```

Important packaging rule: `agent-harness/cli_anything/` must be a PEP 420 namespace package and must not contain `__init__.py`.

### Core Modules

`core/api.py`

- Owns HTTP calls to ERPNext.
- Wraps `requests.Session`.
- Supports cookie sessions and API token headers.
- Encodes JSON parameters safely instead of asking agents to hand-build query strings.
- Normalizes success and error responses.
- Retries transient network errors and Frappe/MariaDB lock errors such as optimistic lock/deadlock failures.

`core/auth.py`

- Implements login/logout/whoami.
- Stores session cookies or token references in profiles.
- Supports local default profile pointing at `http://localhost:8090`.

`core/config.py`

- Loads and saves CLI configuration.
- Supports multiple named profiles, active profile selection, default URL, and optional project-local override.
- Uses exclusive file locking for config writes.

`core/session.py`

- Maintains REPL state: active profile, default DocType, default document name, last result metadata, command history hints.
- Uses locked JSON persistence.
- Does not claim ERPNext mutations are undoable unless a command has a real inverse. For remote ERP systems, most mutations should be treated as committed server-side operations.

`core/doctype.py`

- Lists DocTypes.
- Fetches schema with field metadata, child tables, title field, autoname, permissions, and print formats where available.
- Extracts required fields and link fields for agent planning.

`core/document.py`

- Implements dynamic document operations using Frappe APIs:
  - list
  - count
  - get
  - get-value
  - create
  - update/save
  - set-value
  - delete
  - rename
  - submit
  - cancel
  - bulk-update
  - permissions
  - validate-link

`core/reports.py`

- Lists reports when permissions allow.
- Runs query/script/custom reports through `frappe.desk.query_report.run`.
- Exports JSON or CSV files from report results. XLSX can be added later if the target site exposes a stable export endpoint for it.

`core/files.py`

- Uploads files through `frappe.handler.upload_file`.
- Attaches files to documents.
- Lists file attachments.
- Downloads public or session-authorized files.

`core/errors.py`

- Converts Frappe exceptions into structured, self-correctable CLI errors.
- Preserves exception type, HTTP status, server message, and suggested next command.

`core/output.py`

- Provides a single output contract for both human text and `--json`.
- Ensures every command can emit JSON with a predictable envelope.

## Command Surface

Global options:

- `--profile <name>` selects a saved profile.
- `--url <url>` overrides profile URL for a single command.
- `--json` emits machine-readable JSON.
- `--verbose` includes request diagnostics.
- `--dry-run` is accepted globally. It prevents local profile/session writes and is available for commands where a preflight-only mode is possible. It cannot simulate all remote ERPNext mutations unless the underlying endpoint supports validation without commit.

### `auth`

- `auth login --url URL --user USER [--password PASSWORD] [--profile NAME]`
- `auth token --url URL --api-key KEY --api-secret SECRET [--profile NAME]`
- `auth logout`
- `auth whoami`
- `auth profiles`
- `auth use PROFILE`
- `auth delete-profile PROFILE`

### `site`

- `site ping`
- `site version`
- `site apps`
- `site status`
- `site boot`

`site status --json` should be a cheap readiness probe for agents before they perform work.

### `doctype`

- `doctype list [--module MODULE] [--custom] [--table] [--single]`
- `doctype schema DOCTYPE`
- `doctype fields DOCTYPE`
- `doctype required DOCTYPE`
- `doctype links DOCTYPE`
- `doctype permissions DOCTYPE [--docname NAME]`

These are the primary introspection commands agents should call before mutating data.

### `doc`

- `doc list DOCTYPE [--fields JSON] [--filters JSON] [--limit N] [--order-by FIELD]`
- `doc count DOCTYPE [--filters JSON]`
- `doc get DOCTYPE NAME`
- `doc get-value DOCTYPE NAME FIELD`
- `doc create DOCTYPE --data JSON`
- `doc update DOCTYPE NAME --data JSON`
- `doc set DOCTYPE NAME FIELD VALUE`
- `doc delete DOCTYPE NAME [--yes]`
- `doc rename DOCTYPE OLD_NAME NEW_NAME [--merge]`
- `doc submit DOCTYPE NAME`
- `doc cancel DOCTYPE NAME`
- `doc bulk-update --data JSON`
- `doc permissions DOCTYPE NAME`
- `doc validate-link DOCTYPE NAME [--fields JSON]`

For `create` and `update`, JSON may be supplied inline or through a file path.

### `method`

- `method call dotted.path [--args JSON] [--method GET|POST]`
- `method describe dotted.path`

This gives agents access to ERPNext/Frappe capabilities that are not naturally expressed as DocType CRUD. `method describe` is best-effort and may only report call history, configured examples, or unavailable metadata when the site cannot introspect a whitelisted method. The CLI will not bypass Frappe whitelisting or permissions.

### `report`

- `report list [--doctype DOCTYPE]`
- `report run REPORT_NAME [--filters JSON]`
- `report export REPORT_NAME --format json|csv [--filters JSON] --out PATH`

Report commands should surface permission errors clearly. Some reports may be unavailable until setup or role configuration is complete.

### `file`

- `file upload PATH [--doctype DOCTYPE --docname NAME] [--private]`
- `file attach PATH DOCTYPE NAME [--field FIELD] [--private]`
- `file list DOCTYPE NAME`
- `file download FILE_OR_URL --out PATH`
- `file delete FILE_NAME [--yes]`

### `print`

- `print formats DOCTYPE`
- `print html DOCTYPE NAME [--format FORMAT] [--out PATH]`
- `print pdf DOCTYPE NAME [--format FORMAT] --out PATH`

PDF support depends on the ERPNext site print stack. The CLI should verify the file exists and has a PDF signature when exporting to disk.

### `workflow`

- `workflow actions DOCTYPE NAME`
- `workflow apply DOCTYPE NAME ACTION`

The implementation should call the real Frappe workflow methods when available and otherwise return a clear unsupported-endpoint error.

### `fixture`

- `fixture export DOCTYPE [--filters JSON] --out PATH`
- `fixture import PATH [--submit]`

Fixtures are for agent workflows such as migration, test data, and replay. They should not be a replacement for ERPNext's official data import tool, but they provide a simple JSON document path for automation.

### `repl`

Running `cli-anything-erpnext` with no subcommand enters the REPL.

REPL state should remember:

- active profile
- default DocType
- default document name
- last list/get/report result summary
- last error

The REPL should use the copied `repl_skin.py` from the migrated `cli-anything` skill.

## Data Flow

Typical agent flow:

1. `site status --json`
2. `auth whoami --json`
3. `doctype schema "Customer" --json`
4. `doc create "Customer" --data ... --json`
5. `doc get "Customer" NAME --json`
6. Optional `file attach`, `report run`, `print pdf`, or `workflow apply`

Every command returns a JSON envelope in `--json` mode:

```json
{
  "ok": true,
  "command": "doc.get",
  "profile": "local",
  "url": "http://localhost:8090",
  "data": {},
  "meta": {
    "doctype": "Customer",
    "name": "CUST-2026-00001"
  }
}
```

Errors return the same envelope shape:

```json
{
  "ok": false,
  "command": "doc.create",
  "error": {
    "type": "ValidationError",
    "http_status": 417,
    "message": "Missing required field: Customer Name",
    "suggestion": "Run: cli-anything-erpnext doctype required Customer --json"
  }
}
```

## Authentication And Profiles

The CLI will support two authentication modes:

1. Password login through `/api/method/login`, storing session cookies in the profile.
2. API token auth using `Authorization: token <api_key>:<api_secret>`.

Profiles are named connection records. A default `local` profile should point to `http://localhost:8090` for the Docker instance in this workspace.

Sensitive values should not be echoed in human output. In JSON output, secrets should be redacted.

## Error Handling

Errors must be explicit and agent-recoverable.

Required handling:

- HTTP connection refused: suggest checking URL or Docker Compose status.
- HTTP 401/403: suggest `auth login` or role/permission inspection.
- missing DocType: suggest `doctype list`.
- missing required field: suggest `doctype required`.
- validation/link errors: preserve Frappe message and show link validation command.
- expired session: suggest re-login.
- transient lock/deadlock: retry a small bounded number of times before failing.
- unsupported endpoint: report the method attempted and explain that Frappe did not expose it on this site/version.

The previous API exploration saw a Frappe/MariaDB optimistic lock error under parallel login probing:

```text
frappe.exceptions.QueryDeadlockError: (1020, "Record has changed since last read in table 'tabUser'; try restarting transaction")
```

The CLI should reuse sessions and retry this class of transient server-side conflict.

## Testing Strategy

Implementation must follow TDD after this spec is approved and the implementation plan is written.

Before writing test code, create:

```text
erpnext/agent-harness/cli_anything/erpnext/tests/TEST.md
```

Planned test layers:

1. Unit tests for URL joining, JSON argument parsing, profile storage, locked saves, error normalization, and output envelopes.
2. HTTP-client tests with mocked Frappe responses for auth, DocType schema, document operations, reports, files, and errors.
3. CLI subprocess tests using `_resolve_cli("cli-anything-erpnext")`.
4. E2E tests against the local Docker ERPNext at `http://localhost:8090`.

Safe E2E scenarios:

- Login as `Administrator`.
- Read site/version/whoami.
- List DocTypes.
- Fetch `Customer` schema.
- Create a uniquely named test `Customer`.
- Read, update, and delete that test `Customer` where ERPNext permissions and constraints allow.
- Run a harmless list/report command.
- Upload and attach a small text file to the test document if the document lifecycle allows it.

E2E tests must avoid destructive business transactions and avoid submitting accounting or stock documents unless a dedicated isolated fixture makes that safe.

For installed-command verification:

```powershell
python -m pytest cli_anything/erpnext/tests -v
$env:CLI_ANYTHING_FORCE_INSTALLED='1'; python -m pytest cli_anything/erpnext/tests -v -s
```

After tests pass, append results to `TEST.md`.

## Documentation And Skill Output

The harness must include:

- `erpnext/agent-harness/cli_anything/erpnext/README.md`
- `erpnext/agent-harness/cli_anything/erpnext/tests/TEST.md`
- `erpnext/agent-harness/ERPNEXT.md`
- `skills/cli-anything-erpnext/SKILL.md`
- packaged copy at `erpnext/agent-harness/cli_anything/erpnext/skills/SKILL.md`

The generated skill must teach future agents:

- how to install the CLI
- how to login to local or remote ERPNext
- why `--json` should be used
- which introspection commands to run before mutation
- how to call arbitrary methods safely
- how to interpret structured errors

## Scope

Included in the first implementation:

- generic DocType and document control
- arbitrary ERPNext server profiles
- password and token auth
- metadata introspection
- method invocation
- reports, files, print, workflow, and fixture basics
- default REPL mode
- JSON output everywhere
- tests and generated skill

Not included in the first implementation:

- exhaustive hand-written ERPNext business shortcuts for every module
- bypassing permissions or calling non-whitelisted server functions
- replacing ERPNext's official data import/export tools
- guaranteed undo for committed ERP transactions
- browser UI automation

## Open Constraints

The workspace root `C:\Users\bestarc\Desktop\erpnext-cli` is not currently a git repository. The brainstorming workflow normally asks to commit the design document, but there is no repository to commit to unless the user explicitly asks to initialize one.

## Approval

This design was approved by the user on 2026-06-16 before being written to this spec.
