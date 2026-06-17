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
- `core.flows`: role-scoped ERPNext workflow helpers for BOM cost refresh, purchase, receipt,
  manufacturing, sales, delivery, verification, and graph output. Each helper covers exactly one
  business step and never fills business data randomly.

## E2E Test Plan

- Verify installed command discovery with `_resolve_cli("cli-anything-erpnext")`.
- Verify `--help` and `--json site status`.
- Verify login, whoami, DocType schema, Customer create/read/update/delete against the local Docker ERPNext.
- Verify safe attachment flow with a small text file.
- Verify auth login writes an isolated profile, token auth saves redacted secrets, profile switching works, and auth dry-run does not create a client or write config.
- Verify the new `flow` command group is discoverable by help and dry-run JSON without contacting ERPNext.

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

## Test Results

```text
============================= test session starts =============================
platform win32 -- Python 3.13.13, pytest-9.1.0, pluggy-1.6.0 -- C:\Users\bestarc\AppData\Local\Programs\Python\Python313\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\bestarc\Desktop\erpnext-cli\.worktrees\erpnext-cli-implementation\erpnext\agent-harness
plugins: anyio-4.13.0
collecting ... collected 109 items

cli_anything/erpnext/tests/test_cli.py::test_site_status_json_uses_service PASSED [  0%]
cli_anything/erpnext/tests/test_cli.py::test_doctype_required_json PASSED [  1%]
cli_anything/erpnext/tests/test_cli.py::test_doc_create_parses_json PASSED [  2%]
cli_anything/erpnext/tests/test_cli.py::test_url_override_updates_client_and_envelope PASSED [  3%]
cli_anything/erpnext/tests/test_cli.py::test_doc_delete_requires_yes PASSED [  4%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_doc_delete_does_not_call_service_or_create_client PASSED [  5%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_doc_create_validates_json_without_client_or_service PASSED [  6%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_doc_update_validates_json_without_client_or_service PASSED [  7%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_doc_set_validates_json_value_without_client_or_service PASSED [  8%]
cli_anything/erpnext/tests/test_cli.py::test_doc_delete_without_yes_is_local_error_without_client PASSED [  9%]
cli_anything/erpnext/tests/test_cli.py::test_frappe_error_uses_error_envelope PASSED [ 10%]
cli_anything/erpnext/tests/test_cli.py::test_doc_set_parses_json_string_values_only_when_prefixed PASSED [ 11%]
cli_anything/erpnext/tests/test_cli.py::test_method_call_json PASSED     [ 11%]
cli_anything/erpnext/tests/test_cli.py::test_report_run_json PASSED      [ 12%]
cli_anything/erpnext/tests/test_cli.py::test_file_upload_json PASSED     [ 13%]
cli_anything/erpnext/tests/test_cli.py::test_file_delete_without_yes_is_local_error_without_client PASSED [ 14%]
cli_anything/erpnext/tests/test_cli.py::test_print_formats_json PASSED   [ 15%]
cli_anything/erpnext/tests/test_cli.py::test_print_html_writes_output PASSED [ 16%]
cli_anything/erpnext/tests/test_cli.py::test_workflow_actions_json PASSED [ 17%]
cli_anything/erpnext/tests/test_cli.py::test_fixture_export_writes_json PASSED [ 18%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_method_call_validates_args_without_client_or_service PASSED [ 19%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_method_call_get_does_not_call_service_or_create_client PASSED [ 20%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_report_export_does_not_write_or_create_client PASSED [ 21%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_print_html_out_does_not_write_or_create_client PASSED [ 22%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_fixture_export_does_not_write_or_create_client PASSED [ 22%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_fixture_import_validates_list_without_client_or_service PASSED [ 23%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_fixture_import_validates_each_doc_without_client_or_service PASSED [ 24%]
cli_anything/erpnext/tests/test_cli.py::test_default_command_enters_repl_and_exits PASSED [ 25%]
cli_anything/erpnext/tests/test_cli.py::test_packaged_skill_exists PASSED [ 26%]
cli_anything/erpnext/tests/test_cli.py::test_auth_login_saves_profile PASSED [ 27%]
cli_anything/erpnext/tests/test_cli.py::test_auth_token_profiles_and_use_manage_profiles PASSED [ 28%]
cli_anything/erpnext/tests/test_cli.py::test_dry_run_auth_login_does_not_create_client_or_save PASSED [ 29%]
cli_anything/erpnext/tests/test_core.py::test_success_envelope_contains_agent_fields PASSED [ 30%]
cli_anything/erpnext/tests/test_core.py::test_error_envelope_contains_suggestion PASSED [ 31%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_reads_inline_json PASSED [ 32%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_reads_file PASSED [ 33%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_reads_inline_json_values[[1, 2]-expected0] PASSED [ 33%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_reads_inline_json_values["Customer"-Customer] PASSED [ 34%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_reads_inline_json_values[42-42] PASSED [ 35%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_reads_inline_json_values[true-True] PASSED [ 36%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_reads_inline_json_values[null-None] PASSED [ 37%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_raises_clear_error_for_directory PASSED [ 38%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_reports_missing_json_file PASSED [ 39%]
cli_anything/erpnext/tests/test_core.py::test_load_json_arg_raises_clear_error_for_invalid_json PASSED [ 40%]
cli_anything/erpnext/tests/test_core.py::test_normalize_frappe_error_extracts_exception_type_and_message PASSED [ 41%]
cli_anything/erpnext/tests/test_core.py::test_error_suggestions_use_root_json_option_and_implemented_commands PASSED [ 42%]
cli_anything/erpnext/tests/test_core.py::test_normalize_frappe_error_handles_string_server_message PASSED [ 43%]
cli_anything/erpnext/tests/test_core.py::test_normalize_frappe_error_handles_raw_dict_server_message PASSED [ 44%]
cli_anything/erpnext/tests/test_core.py::test_normalize_frappe_error_handles_raw_list_server_message PASSED [ 44%]
cli_anything/erpnext/tests/test_core.py::test_normalize_frappe_error_handles_raw_plain_string_server_message PASSED [ 45%]
cli_anything/erpnext/tests/test_core.py::test_normalize_frappe_error_handles_unknown_server_message_shape PASSED [ 46%]
cli_anything/erpnext/tests/test_core.py::test_normalize_frappe_error_strips_colon_exception_type_without_module PASSED [ 47%]
cli_anything/erpnext/tests/test_core.py::test_lock_conflict_suggestion_does_not_promise_retry_yet PASSED [ 48%]
cli_anything/erpnext/tests/test_core.py::test_config_store_creates_default_local_profile PASSED [ 49%]
cli_anything/erpnext/tests/test_core.py::test_config_store_saves_and_loads_token_profile PASSED [ 50%]
cli_anything/erpnext/tests/test_core.py::test_redact_profile_hides_secrets PASSED [ 51%]
cli_anything/erpnext/tests/test_core.py::test_repl_state_round_trip PASSED [ 52%]
cli_anything/erpnext/tests/test_core.py::test_config_store_resets_missing_active_profile_to_local PASSED [ 53%]
cli_anything/erpnext/tests/test_core.py::test_config_store_treats_empty_or_malformed_config_as_default PASSED [ 54%]
cli_anything/erpnext/tests/test_core.py::test_repl_state_treats_empty_or_malformed_session_as_default PASSED [ 55%]
cli_anything/erpnext/tests/test_core.py::test_redact_profile_redacts_all_cookie_values PASSED [ 55%]
cli_anything/erpnext/tests/test_core.py::test_locked_save_json_uses_atomic_replace PASSED [ 56%]
cli_anything/erpnext/tests/test_core.py::test_api_client_gets_resource_with_json_query PASSED [ 57%]
cli_anything/erpnext/tests/test_core.py::test_api_client_raises_structured_error PASSED [ 58%]
cli_anything/erpnext/tests/test_core.py::test_api_client_retries_transient_lock_error PASSED [ 59%]
cli_anything/erpnext/tests/test_core.py::test_login_updates_profile_with_cookies PASSED [ 60%]
cli_anything/erpnext/tests/test_core.py::test_whoami_returns_logged_user PASSED [ 61%]
cli_anything/erpnext/tests/test_core.py::test_site_status_uses_ping_and_whoami PASSED [ 62%]
cli_anything/erpnext/tests/test_core.py::test_api_client_wraps_request_exception_and_retries PASSED [ 63%]
cli_anything/erpnext/tests/test_core.py::test_api_client_sends_default_timeout PASSED [ 64%]
cli_anything/erpnext/tests/test_core.py::test_api_client_preserves_explicit_timeout PASSED [ 65%]
cli_anything/erpnext/tests/test_core.py::test_api_method_post_sends_nested_args_as_json_body PASSED [ 66%]
cli_anything/erpnext/tests/test_core.py::test_get_resource_quotes_doctype_and_name_path_segments PASSED [ 66%]
cli_anything/erpnext/tests/test_core.py::test_api_client_preserves_base_url_path_prefix PASSED [ 67%]
cli_anything/erpnext/tests/test_core.py::test_api_client_retries_transient_lock_errors_by_message[payload0] PASSED [ 68%]
cli_anything/erpnext/tests/test_core.py::test_api_client_retries_transient_lock_errors_by_message[payload1] PASSED [ 69%]
cli_anything/erpnext/tests/test_core.py::test_api_client_raises_protocol_error_for_non_json_2xx_response PASSED [ 70%]
cli_anything/erpnext/tests/test_core.py::test_whoami_raises_structured_error_without_message PASSED [ 71%]
cli_anything/erpnext/tests/test_core.py::test_call_method_delegates_to_client PASSED [ 72%]
cli_anything/erpnext/tests/test_core.py::test_describe_method_returns_agent_call_hint PASSED [ 73%]
cli_anything/erpnext/tests/test_core.py::test_list_reports_filters_ref_doctype PASSED [ 74%]
cli_anything/erpnext/tests/test_core.py::test_run_report_uses_query_report_endpoint PASSED [ 75%]
cli_anything/erpnext/tests/test_core.py::test_export_report_csv_uses_report_columns PASSED [ 76%]
cli_anything/erpnext/tests/test_core.py::test_export_report_csv_maps_positional_rows_to_columns PASSED [ 77%]
cli_anything/erpnext/tests/test_core.py::test_list_attachments_filters_file_doctype PASSED [ 77%]
cli_anything/erpnext/tests/test_core.py::test_upload_file_sends_multipart_request PASSED [ 78%]
cli_anything/erpnext/tests/test_core.py::test_delete_file_delegates_to_file_doc_delete PASSED [ 79%]
cli_anything/erpnext/tests/test_core.py::test_print_formats_lists_enabled_formats_for_doctype PASSED [ 80%]
cli_anything/erpnext/tests/test_core.py::test_print_html_calls_printview_endpoint PASSED [ 81%]
cli_anything/erpnext/tests/test_core.py::test_print_html_combines_printview_html_and_style_message PASSED [ 82%]
cli_anything/erpnext/tests/test_core.py::test_write_output_writes_text_and_bytes PASSED [ 83%]
cli_anything/erpnext/tests/test_core.py::test_workflow_actions_get_transitions_for_document PASSED [ 84%]
cli_anything/erpnext/tests/test_core.py::test_apply_workflow_calls_workflow_method PASSED [ 85%]
cli_anything/erpnext/tests/test_core.py::test_export_fixture_uses_document_list PASSED [ 86%]
cli_anything/erpnext/tests/test_core.py::test_export_fixture_paginates_before_fetching_documents PASSED [ 87%]
cli_anything/erpnext/tests/test_core.py::test_import_fixture_creates_and_optionally_submits_docs PASSED [ 88%]
cli_anything/erpnext/tests/test_core.py::test_import_fixture_validates_all_docs_before_creating_anything PASSED [ 88%]
cli_anything/erpnext/tests/test_core.py::test_schema_extracts_first_doc PASSED [ 89%]
cli_anything/erpnext/tests/test_core.py::test_required_fields_filters_visible_required_fields PASSED [ 90%]
cli_anything/erpnext/tests/test_core.py::test_list_docs_uses_frappe_client_get_list PASSED [ 91%]
cli_anything/erpnext/tests/test_core.py::test_create_get_update_delete_doc_call_frappe_client_methods PASSED [ 92%]
cli_anything/erpnext/tests/test_core.py::test_update_doc_fetches_existing_doc_before_save_when_not_cached PASSED [ 93%]
cli_anything/erpnext/tests/test_core.py::test_update_doc_fetches_fresh_doc_even_after_get_doc PASSED [ 94%]
cli_anything/erpnext/tests/test_core.py::test_create_doc_command_doctype_overrides_payload_doctype PASSED [ 95%]
cli_anything/erpnext/tests/test_core.py::test_update_doc_protects_fresh_identity_and_concurrency_fields PASSED [ 96%]
cli_anything/erpnext/tests/test_core.py::test_count_set_rename_submit_cancel_doc_wrapper_shapes PASSED [ 97%]
cli_anything/erpnext/tests/test_core.py::test_list_doctypes_wrapper_shape_and_data_unwrapping PASSED [ 98%]
cli_anything/erpnext/tests/test_full_e2e.py::TestCLISubprocess::test_help_displays_command_groups PASSED [ 99%]
cli_anything/erpnext/tests/test_full_e2e.py::TestLocalERPNextE2E::test_local_site_status_and_customer_crud PASSED [100%]

============================= 109 passed in 3.86s =============================

```

## Summary Statistics

- Passed: 109
- Failed: 0

## Coverage Notes

- Unit tests cover core helpers, API error handling, config/session persistence, auth profile commands, and domain wrappers.
- CLI tests cover JSON envelopes, root-option placement, dry-run safety, REPL startup, packaged/canonical skill files, and command wiring.
- E2E tests cover installed-command discovery plus local ERPNext login, status, Customer schema lookup, and Customer create/get/update/delete.
- Final installed-command verification passed with CLI_ANYTHING_FORCE_INSTALLED=1 and used cli-anything-erpnext.EXE.
- Manual smoke covered `--help`, `auth login`, `site status`, `doctype required Customer`, and `doc list Customer` with an isolated `ERPNEXT_CLI_HOME`.
- Destructive accounting, stock, and submitted transaction flows are intentionally not exercised.

## Latest Test Results - Flow Optimization

```text
python -B -m pytest cli_anything\erpnext\tests -v
120 passed in 5.41s

$env:CLI_ANYTHING_FORCE_INSTALLED='1'; python -B -m pytest cli_anything\erpnext\tests\test_full_e2e.py::TestCLISubprocess::test_help_displays_command_groups cli_anything\erpnext\tests\test_cli.py::test_flow_purchase_order_dry_run_validates_business_input_without_client -v -s
2 passed in 0.76s
```

Manual smoke:

```text
cli-anything-erpnext --json --dry-run flow purchase-order create-from-bom BOM-SMOKE --supplier "Battery Supplier" --company "Demo Company" --schedule-date 2026-06-30 --qty 1 --warehouse "Stores - DC" --item-rates .tmp-rates.json
ok: true
command: flow.purchase_order.create_from_bom
next: flow purchase-receipt receive-from-po

cli-anything-erpnext --json flow bom refresh-cost BOM-CLI-LBP-PACK-20260617101102-001
ok: true
command: flow.bom.refresh_cost
```

Flow coverage notes:

- Added unit coverage for role-scoped flow helpers and mapped ERPNext methods.
- Added CLI dry-run coverage proving flow commands validate local JSON without creating an API client.
- Added skill sync checks for canonical and packaged skill copies.
- Global skill copy at `C:\Users\bestarc\.agents\skills\cli-anything-erpnext\SKILL.md` was manually synced to the same content.
