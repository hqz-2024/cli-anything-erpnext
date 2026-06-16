from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import click

from cli_anything.erpnext import __version__
from cli_anything.erpnext.core import auth as auth_core
from cli_anything.erpnext.core import document as document_core
from cli_anything.erpnext.core import doctype as doctype_core
from cli_anything.erpnext.core import files as files_core
from cli_anything.erpnext.core import fixtures as fixtures_core
from cli_anything.erpnext.core import methods as methods_core
from cli_anything.erpnext.core import printing as printing_core
from cli_anything.erpnext.core import reports as reports_core
from cli_anything.erpnext.core import site as site_core
from cli_anything.erpnext.core import workflow as workflow_core
from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.config import ConfigStore, Profile, redact_profile
from cli_anything.erpnext.core.errors import FrappeError
from cli_anything.erpnext.core.input import load_json_arg
from cli_anything.erpnext.core.output import error_envelope, success_envelope


def _root_obj(ctx: click.Context) -> dict[str, Any]:
    return ctx.find_root().obj or {}


def _echo(ctx: click.Context, payload: dict[str, Any]) -> None:
    if _root_obj(ctx).get("use_json"):
        click.echo(json.dumps(payload, indent=2, sort_keys=True, default=str))
        return

    if payload.get("ok"):
        data = payload.get("data")
        if data is None:
            return
        if isinstance(data, str):
            click.echo(data)
        else:
            click.echo(json.dumps(data, indent=2, sort_keys=True, default=str))
        return

    error = payload.get("error") or {}
    click.echo(error.get("message") or "Command failed", err=True)
    if error.get("suggestion"):
        click.echo(error["suggestion"], err=True)


def _store() -> ConfigStore:
    return ConfigStore()


def _profile(ctx: click.Context) -> Profile:
    obj = _root_obj(ctx)
    cached = obj.get("_profile")
    if cached:
        return cached

    config = _store().load()
    profile_name = obj.get("profile") or config.active_profile
    if profile_name not in config.profiles:
        raise FrappeError(
            f"Profile not found: {profile_name}",
            error_type="ConfigError",
            suggestion="Run: cli-anything-erpnext auth use <profile> after creating the profile.",
        )

    profile = config.profiles[profile_name]
    url_override = obj.get("url")
    if url_override:
        profile = Profile(
            name=profile.name,
            url=url_override,
            auth_type=profile.auth_type,
            user=profile.user,
            cookies=dict(profile.cookies),
            api_key=profile.api_key,
            api_secret=profile.api_secret,
        )

    obj["_profile"] = profile
    return profile


def _client(ctx: click.Context) -> ApiClient:
    profile = _profile(ctx)
    return ApiClient(profile.url, profile=profile)


def _input_error(message: str) -> FrappeError:
    return FrappeError(message, error_type="InputError")


def _local_error(ctx: click.Context, command: str, error: FrappeError) -> None:
    _echo(ctx, error_envelope(command, error))
    raise click.exceptions.Exit(1)


def _dry_run_result(ctx: click.Context, command: str, meta: dict[str, Any] | None = None) -> dict[str, Any]:
    result = {"dry_run": True, "would_run": command}
    _echo(
        ctx,
        success_envelope(
            command,
            result,
            meta={**(meta or {}), "dry_run": True},
        ),
    )
    return result


def _run(
    ctx: click.Context,
    command: str,
    fn: Any,
    meta: dict[str, Any] | None = None,
    mutation: bool = False,
    preflight: Any | None = None,
) -> Any:
    profile: Profile | None = None
    try:
        preflight_result = preflight() if preflight else None
        profile = _profile(ctx)
        if mutation and _root_obj(ctx).get("dry_run"):
            dry_run_meta = {**(meta or {}), "dry_run": True, "would_run": command}
            result = {"dry_run": True, "would_run": command}
            payload = success_envelope(
                command,
                result,
                profile=profile.name,
                url=profile.url,
                meta=dry_run_meta,
            )
            _echo(ctx, payload)
            return result
        if preflight:
            result = fn(_client(ctx), preflight_result)
        else:
            result = fn(_client(ctx))
        payload = success_envelope(command, result, profile=profile.name, url=profile.url, meta=meta)
        _echo(ctx, payload)
        return result
    except ValueError as exc:
        error = _input_error(str(exc))
    except FrappeError as exc:
        error = exc

    payload = error_envelope(
        command,
        error,
        profile=profile.name if profile else None,
        url=profile.url if profile else None,
    )
    _echo(ctx, payload)
    raise click.exceptions.Exit(1)


def _json_object(value: str | None) -> dict[str, Any]:
    data = load_json_arg(value)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object.")
    return data


def _optional_json_object(value: str | None) -> dict[str, Any]:
    if value is None:
        return {}
    return _json_object(value)


def _optional_json_filters(value: str | None) -> dict[str, Any] | list[Any] | None:
    if value is None:
        return None
    data = load_json_arg(value)
    if not isinstance(data, (dict, list)):
        raise ValueError("Expected JSON filters object or list.")
    return data


def _json_list_from_file(path: str) -> list[Any]:
    data = load_json_arg(path)
    return fixtures_core.validate_fixture_docs(data)


def _existing_file_path(path: str) -> Path:
    candidate = Path(path)
    if not candidate.exists():
        raise ValueError(f"File not found: {candidate}")
    if not candidate.is_file():
        raise ValueError(f"Path is not a file: {candidate}")
    return candidate


def _write_json_output(path: str | Path, data: Any) -> str:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2, sort_keys=True, default=str), encoding="utf-8")
    return str(output)


def _content_for_output(content: Any) -> str | bytes:
    if isinstance(content, (str, bytes)):
        return content
    return json.dumps(content, indent=2, sort_keys=True, default=str)


def _parse_doc_set_value(value: str) -> Any:
    if value.lstrip().startswith(("[", "{", '"')):
        return load_json_arg(value)
    return value


@click.group(invoke_without_command=True, help="cli-anything-erpnext: agent CLI for ERPNext")
@click.option("--json", "use_json", is_flag=True, help="Output machine-readable JSON.")
@click.option("--profile", "profile_name", help="Use a named ERPNext profile.")
@click.option("--url", help="Override the ERPNext site URL for this command.")
@click.option("--verbose", is_flag=True, help="Enable verbose diagnostics.")
@click.option("--dry-run", is_flag=True, help="Plan the action without applying changes.")
@click.pass_context
def cli(
    ctx: click.Context,
    use_json: bool,
    profile_name: str | None,
    url: str | None,
    verbose: bool,
    dry_run: bool,
) -> None:
    ctx.ensure_object(dict)
    ctx.obj["use_json"] = use_json
    ctx.obj["profile"] = profile_name
    ctx.obj["url"] = url
    ctx.obj["verbose"] = verbose
    ctx.obj["dry_run"] = dry_run
    if ctx.invoked_subcommand is None:
        ctx.invoke(repl)


@cli.group()
def auth() -> None:
    """Authenticate and manage ERPNext profiles."""


@auth.command(name="login")
@click.option("--url", required=True, help="ERPNext site URL.")
@click.option("--user", "username", required=True, help="ERPNext user name.")
@click.option("--password", required=True, help="ERPNext password.")
@click.option("--profile", "profile_name", default="local", show_default=True, help="Profile name to save.")
@click.pass_context
def auth_login(ctx: click.Context, url: str, username: str, password: str, profile_name: str) -> None:
    """Login with a password and save a session-cookie profile."""
    command = "auth.login"
    if _root_obj(ctx).get("dry_run"):
        _dry_run_result(ctx, command, meta={"profile": profile_name, "url": url})
        return

    profile = Profile(name=profile_name, url=url)
    try:
        client = ApiClient(url)
        updated = auth_core.login(client, profile, username, password)
        store = _store()
        config = store.load()
        config.profiles[profile_name] = updated
        config.active_profile = profile_name
        store.save(config)
        _echo(
            ctx,
            success_envelope(
                command,
                {"active_profile": profile_name, "profile": redact_profile(updated)},
                profile=profile_name,
                url=updated.url,
                meta={"profile": profile_name},
            ),
        )
    except FrappeError as exc:
        _echo(ctx, error_envelope(command, exc, profile=profile_name, url=url))
        raise click.exceptions.Exit(1)


@auth.command(name="token")
@click.option("--url", required=True, help="ERPNext site URL.")
@click.option("--api-key", required=True, help="ERPNext API key.")
@click.option("--api-secret", required=True, help="ERPNext API secret.")
@click.option("--profile", "profile_name", default="local", show_default=True, help="Profile name to save.")
@click.pass_context
def auth_token(ctx: click.Context, url: str, api_key: str, api_secret: str, profile_name: str) -> None:
    """Save a token-auth profile."""
    command = "auth.token"
    if _root_obj(ctx).get("dry_run"):
        _dry_run_result(ctx, command, meta={"profile": profile_name, "url": url})
        return

    profile = Profile(
        name=profile_name,
        url=url,
        auth_type="token",
        api_key=api_key,
        api_secret=api_secret,
    )
    store = _store()
    config = store.load()
    config.profiles[profile_name] = profile
    config.active_profile = profile_name
    store.save(config)
    _echo(
        ctx,
        success_envelope(
            command,
            {"active_profile": profile_name, "profile": redact_profile(profile)},
            profile=profile_name,
            url=profile.url,
            meta={"profile": profile_name},
        ),
    )


@auth.command(name="profiles")
@click.pass_context
def auth_profiles(ctx: click.Context) -> None:
    """List saved ERPNext profiles."""
    config = _store().load()
    _echo(
        ctx,
        success_envelope(
            "auth.profiles",
            {
                "active_profile": config.active_profile,
                "profiles": {
                    name: redact_profile(profile)
                    for name, profile in sorted(config.profiles.items())
                },
            },
            profile=config.active_profile,
        ),
    )


@auth.command(name="use")
@click.argument("profile_name")
@click.pass_context
def auth_use(ctx: click.Context, profile_name: str) -> None:
    """Set the active ERPNext profile."""
    command = "auth.use"
    store = _store()
    config = store.load()
    if profile_name not in config.profiles:
        _local_error(
            ctx,
            command,
            FrappeError(
                f"Profile not found: {profile_name}",
                error_type="ConfigError",
                suggestion="Run: cli-anything-erpnext --json auth profiles",
            ),
        )
        return
    if _root_obj(ctx).get("dry_run"):
        _dry_run_result(ctx, command, meta={"profile": profile_name})
        return

    config.active_profile = profile_name
    store.save(config)
    profile = config.profiles[profile_name]
    _echo(
        ctx,
        success_envelope(
            command,
            {"active_profile": profile_name, "profile": redact_profile(profile)},
            profile=profile_name,
            url=profile.url,
            meta={"profile": profile_name},
        ),
    )


@auth.command(name="whoami")
@click.pass_context
def auth_whoami(ctx: click.Context) -> None:
    """Show the current ERPNext user for the active profile."""
    _run(ctx, "auth.whoami", lambda client: auth_core.whoami(client))


@cli.group()
def site() -> None:
    """Inspect ERPNext site status."""


@site.command()
@click.pass_context
def status(ctx: click.Context) -> None:
    """Show ERPNext site reachability and current user."""
    _run(ctx, "site.status", lambda client: site_core.site_status(client))


@cli.group()
def doctype() -> None:
    """Inspect ERPNext DocTypes and schemas."""


@doctype.command(name="list")
@click.option("--module", "module_name", help="Filter by module.")
@click.option("--custom", is_flag=True, default=None, help="Show only custom DocTypes.")
@click.option("--table", is_flag=True, default=None, help="Show only child table DocTypes.")
@click.option("--single", is_flag=True, default=None, help="Show only single DocTypes.")
@click.pass_context
def list_doctypes(
    ctx: click.Context,
    module_name: str | None,
    custom: bool | None,
    table: bool | None,
    single: bool | None,
) -> None:
    """List DocTypes."""
    _run(
        ctx,
        "doctype.list",
        lambda client: doctype_core.list_doctypes(
            client,
            module=module_name,
            custom=custom,
            table=table,
            single=single,
        ),
    )


@doctype.command()
@click.argument("doctype")
@click.pass_context
def schema(ctx: click.Context, doctype: str) -> None:
    """Show a DocType schema."""
    _run(
        ctx,
        "doctype.schema",
        lambda client: doctype_core.schema(client, doctype),
        meta={"doctype": doctype},
    )


@doctype.command()
@click.argument("doctype")
@click.pass_context
def required(ctx: click.Context, doctype: str) -> None:
    """Show required fields for a DocType."""
    _run(
        ctx,
        "doctype.required",
        lambda client: doctype_core.required_fields(client, doctype),
        meta={"doctype": doctype},
    )


@cli.group()
def doc() -> None:
    """Create, read, update, and control ERPNext documents."""


@doc.command(name="list")
@click.argument("doctype")
@click.option("--fields", help="JSON list of fields.")
@click.option("--filters", help="JSON filters.")
@click.option("--limit", type=int, default=20, show_default=True, help="Maximum rows to return.")
@click.option("--order-by", help="Order by expression.")
@click.pass_context
def list_docs(
    ctx: click.Context,
    doctype: str,
    fields: str | None,
    filters: str | None,
    limit: int,
    order_by: str | None,
) -> None:
    """List documents."""
    _run(
        ctx,
        "doc.list",
        lambda client: document_core.list_docs(
            client,
            doctype,
            fields=load_json_arg(fields) if fields else None,
            filters=load_json_arg(filters) if filters else None,
            limit=limit,
            order_by=order_by,
        ),
        meta={"doctype": doctype},
    )


@doc.command()
@click.argument("doctype")
@click.argument("name")
@click.pass_context
def get(ctx: click.Context, doctype: str, name: str) -> None:
    """Get a document."""
    _run(
        ctx,
        "doc.get",
        lambda client: document_core.get_doc(client, doctype, name),
        meta={"doctype": doctype, "name": name},
    )


@doc.command()
@click.argument("doctype")
@click.option("--data", required=True, help="JSON document data.")
@click.pass_context
def create(ctx: click.Context, doctype: str, data: str) -> None:
    """Create a document."""
    _run(
        ctx,
        "doc.create",
        lambda client, parsed_data: document_core.create_doc(client, doctype, parsed_data),
        meta={"doctype": doctype},
        mutation=True,
        preflight=lambda: _json_object(data),
    )


@doc.command()
@click.argument("doctype")
@click.option("--filters", help="JSON filters.")
@click.pass_context
def count(ctx: click.Context, doctype: str, filters: str | None) -> None:
    """Count documents."""
    _run(
        ctx,
        "doc.count",
        lambda client: document_core.count_docs(
            client,
            doctype,
            filters=load_json_arg(filters) if filters else None,
        ),
        meta={"doctype": doctype},
    )


@doc.command()
@click.argument("doctype")
@click.argument("name")
@click.option("--data", required=True, help="JSON document data.")
@click.pass_context
def update(ctx: click.Context, doctype: str, name: str, data: str) -> None:
    """Update a document."""
    _run(
        ctx,
        "doc.update",
        lambda client, parsed_data: document_core.update_doc(client, doctype, name, parsed_data),
        meta={"doctype": doctype, "name": name},
        mutation=True,
        preflight=lambda: _json_object(data),
    )


@doc.command()
@click.argument("doctype")
@click.argument("name")
@click.argument("field")
@click.argument("value")
@click.pass_context
def set(ctx: click.Context, doctype: str, name: str, field: str, value: str) -> None:
    """Set one field on a document."""
    _run(
        ctx,
        "doc.set",
        lambda client, parsed_value: document_core.set_value(client, doctype, name, field, parsed_value),
        meta={"doctype": doctype, "name": name, "field": field},
        mutation=True,
        preflight=lambda: _parse_doc_set_value(value),
    )


@doc.command()
@click.argument("doctype")
@click.argument("name")
@click.option("--yes", is_flag=True, help="Confirm deletion.")
@click.pass_context
def delete(ctx: click.Context, doctype: str, name: str, yes: bool) -> None:
    """Delete a document."""
    if not yes:
        _local_error(
            ctx,
            "doc.delete",
            _input_error("Refusing to delete without --yes."),
        )
        return

    _run(
        ctx,
        "doc.delete",
        lambda client: document_core.delete_doc(client, doctype, name),
        meta={"doctype": doctype, "name": name},
        mutation=True,
    )


@doc.command()
@click.argument("doctype")
@click.argument("old_name")
@click.argument("new_name")
@click.option("--merge", is_flag=True, help="Merge into the new name if it exists.")
@click.pass_context
def rename(ctx: click.Context, doctype: str, old_name: str, new_name: str, merge: bool) -> None:
    """Rename a document."""
    _run(
        ctx,
        "doc.rename",
        lambda client: document_core.rename_doc(client, doctype, old_name, new_name, merge=merge),
        meta={"doctype": doctype, "old_name": old_name, "new_name": new_name},
        mutation=True,
    )


@doc.command()
@click.argument("doctype")
@click.argument("name")
@click.pass_context
def submit(ctx: click.Context, doctype: str, name: str) -> None:
    """Submit a document."""
    _run(
        ctx,
        "doc.submit",
        lambda client: document_core.submit_doc(client, doctype, name),
        meta={"doctype": doctype, "name": name},
        mutation=True,
    )


@doc.command()
@click.argument("doctype")
@click.argument("name")
@click.pass_context
def cancel(ctx: click.Context, doctype: str, name: str) -> None:
    """Cancel a document."""
    _run(
        ctx,
        "doc.cancel",
        lambda client: document_core.cancel_doc(client, doctype, name),
        meta={"doctype": doctype, "name": name},
        mutation=True,
    )


@cli.group()
def method() -> None:
    """Call whitelisted Frappe methods."""


@method.command(name="call")
@click.argument("dotted_path")
@click.option("--args", "args_json", default="{}", show_default=True, help="JSON method arguments.")
@click.option(
    "--method",
    "http_method",
    type=click.Choice(["GET", "POST"], case_sensitive=False),
    default="GET",
    show_default=True,
    help="HTTP method to use for the Frappe method call.",
)
@click.pass_context
def call_method(ctx: click.Context, dotted_path: str, args_json: str, http_method: str) -> None:
    """Call a Frappe dotted-path method."""
    normalized_method = http_method.upper()
    _run(
        ctx,
        "method.call",
        lambda client, args: methods_core.call_method(client, dotted_path, args, normalized_method),
        meta={"method": dotted_path, "http_method": normalized_method},
        mutation=True,
        preflight=lambda: _json_object(args_json),
    )


@method.command(name="describe")
@click.argument("dotted_path")
@click.pass_context
def describe_method(ctx: click.Context, dotted_path: str) -> None:
    """Describe how to call a Frappe dotted-path method."""
    _echo(
        ctx,
        success_envelope(
            "method.describe",
            methods_core.describe_method(dotted_path),
            meta={"method": dotted_path},
        ),
    )


@cli.group()
def report() -> None:
    """Run and export ERPNext reports."""


@report.command(name="list")
@click.option("--doctype", "ref_doctype", help="Filter by reference DocType.")
@click.pass_context
def list_reports(ctx: click.Context, ref_doctype: str | None) -> None:
    """List ERPNext reports."""
    _run(
        ctx,
        "report.list",
        lambda client: reports_core.list_reports(client, ref_doctype=ref_doctype),
        meta={"ref_doctype": ref_doctype} if ref_doctype else None,
    )


@report.command(name="run")
@click.argument("report_name")
@click.option("--filters", help="JSON report filters.")
@click.pass_context
def run_report(ctx: click.Context, report_name: str, filters: str | None) -> None:
    """Run a query report."""
    _run(
        ctx,
        "report.run",
        lambda client, parsed_filters: reports_core.run_report(client, report_name, parsed_filters),
        meta={"report": report_name},
        preflight=lambda: _optional_json_object(filters),
    )


@report.command(name="export")
@click.argument("report_name")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["json", "csv"], case_sensitive=False),
    default="json",
    show_default=True,
    help="Output file format.",
)
@click.option("--filters", help="JSON report filters.")
@click.option("--out", "out_path", required=True, help="Output path.")
@click.pass_context
def export_report(
    ctx: click.Context,
    report_name: str,
    output_format: str,
    filters: str | None,
    out_path: str,
) -> None:
    """Run a report and write it to a local file."""
    normalized_format = output_format.lower()

    def _export(client: ApiClient, parsed: tuple[dict[str, Any], Path]) -> dict[str, Any]:
        parsed_filters, output = parsed
        data = reports_core.run_report(client, report_name, parsed_filters)
        if normalized_format == "csv":
            written = reports_core.export_report_csv(data, output)
        else:
            written = _write_json_output(output, data)
        return {"output": written, "format": normalized_format}

    _run(
        ctx,
        "report.export",
        _export,
        meta={"report": report_name, "format": normalized_format, "out": out_path},
        mutation=True,
        preflight=lambda: (_optional_json_object(filters), Path(out_path)),
    )


@cli.group(name="file")
def file_group() -> None:
    """Upload, attach, list, download, and delete files."""


@file_group.command(name="upload")
@click.argument("path")
@click.option("--doctype", help="Attach to this DocType.")
@click.option("--docname", help="Attach to this document name.")
@click.option("--private", "is_private", is_flag=True, help="Upload as a private file.")
@click.pass_context
def upload_file(
    ctx: click.Context,
    path: str,
    doctype: str | None,
    docname: str | None,
    is_private: bool,
) -> None:
    """Upload a local file to ERPNext."""
    _run(
        ctx,
        "file.upload",
        lambda client, upload_path: files_core.upload_file(
            client,
            upload_path,
            doctype=doctype,
            docname=docname,
            is_private=is_private,
        ),
        meta={"path": path, "doctype": doctype, "docname": docname, "is_private": is_private},
        mutation=True,
        preflight=lambda: _existing_file_path(path),
    )


@file_group.command(name="list")
@click.argument("doctype_name")
@click.argument("docname")
@click.pass_context
def list_files(ctx: click.Context, doctype_name: str, docname: str) -> None:
    """List files attached to a document."""
    _run(
        ctx,
        "file.list",
        lambda client: files_core.list_attachments(client, doctype_name, docname),
        meta={"doctype": doctype_name, "name": docname},
    )


@file_group.command(name="delete")
@click.argument("file_name")
@click.option("--yes", is_flag=True, help="Confirm deletion.")
@click.pass_context
def delete_file(ctx: click.Context, file_name: str, yes: bool) -> None:
    """Delete a File document."""
    if not yes:
        _local_error(ctx, "file.delete", _input_error("Refusing to delete without --yes."))
        return
    _run(
        ctx,
        "file.delete",
        lambda client: files_core.delete_file(client, file_name),
        meta={"file": file_name},
        mutation=True,
    )


@cli.group(name="print")
def print_group() -> None:
    """Render ERPNext print formats."""


@print_group.command(name="formats")
@click.argument("doctype_name")
@click.pass_context
def print_formats(ctx: click.Context, doctype_name: str) -> None:
    """List print formats for a DocType."""
    _run(
        ctx,
        "print.formats",
        lambda client: printing_core.print_formats(client, doctype_name),
        meta={"doctype": doctype_name},
    )


@print_group.command(name="html")
@click.argument("doctype_name")
@click.argument("name")
@click.option("--format", "print_format", help="Print Format name.")
@click.option("--out", "out_path", help="Write HTML to this local path.")
@click.pass_context
def print_html(
    ctx: click.Context,
    doctype_name: str,
    name: str,
    print_format: str | None,
    out_path: str | None,
) -> None:
    """Render print HTML for a document."""

    def _render(client: ApiClient, output: Path | None) -> Any:
        content = printing_core.print_html(client, doctype_name, name, print_format)
        if output:
            return {"output": printing_core.write_output(output, _content_for_output(content))}
        return content

    _run(
        ctx,
        "print.html",
        _render,
        meta={"doctype": doctype_name, "name": name, "format": print_format, "out": out_path},
        mutation=out_path is not None,
        preflight=lambda: Path(out_path) if out_path else None,
    )


@cli.group()
def workflow() -> None:
    """Inspect and apply workflow actions."""


@workflow.command(name="actions")
@click.argument("doctype_name")
@click.argument("name")
@click.pass_context
def workflow_actions(ctx: click.Context, doctype_name: str, name: str) -> None:
    """List available workflow transitions."""
    _run(
        ctx,
        "workflow.actions",
        lambda client: workflow_core.workflow_actions(client, doctype_name, name),
        meta={"doctype": doctype_name, "name": name},
    )


@workflow.command(name="apply")
@click.argument("doctype_name")
@click.argument("name")
@click.argument("action")
@click.pass_context
def apply_workflow(ctx: click.Context, doctype_name: str, name: str, action: str) -> None:
    """Apply a workflow action to a document."""
    _run(
        ctx,
        "workflow.apply",
        lambda client: workflow_core.apply_workflow(client, doctype_name, name, action),
        meta={"doctype": doctype_name, "name": name, "action": action},
        mutation=True,
    )


@cli.group()
def fixture() -> None:
    """Import and export JSON fixtures."""


@fixture.command(name="export")
@click.argument("doctype_name")
@click.option("--filters", help="JSON filters.")
@click.option("--out", "out_path", required=True, help="Output JSON path.")
@click.pass_context
def export_fixture(ctx: click.Context, doctype_name: str, filters: str | None, out_path: str) -> None:
    """Export documents as a JSON fixture."""

    def _export(client: ApiClient, parsed_filters: dict[str, Any] | list[Any] | None) -> dict[str, Any]:
        docs = fixtures_core.export_fixture(client, doctype_name, parsed_filters)
        written = _write_json_output(out_path, docs)
        return {"output": written, "count": len(docs)}

    _run(
        ctx,
        "fixture.export",
        _export,
        meta={"doctype": doctype_name, "out": out_path},
        mutation=True,
        preflight=lambda: _optional_json_filters(filters),
    )


@fixture.command(name="import")
@click.argument("path")
@click.option("--submit", is_flag=True, help="Submit imported documents after creation.")
@click.pass_context
def import_fixture(ctx: click.Context, path: str, submit: bool) -> None:
    """Import documents from a JSON fixture."""
    _run(
        ctx,
        "fixture.import",
        lambda client, docs: fixtures_core.import_fixture(client, docs, submit=submit),
        meta={"path": path, "submit": submit},
        mutation=True,
        preflight=lambda: _json_list_from_file(path),
    )


@cli.command()
def repl() -> None:
    """Start the ERPNext REPL."""
    from cli_anything.erpnext.utils.repl_skin import ReplSkin

    skin = ReplSkin("erpnext", version=__version__)
    skin.print_banner()
    commands = {
        "site status": "Check site reachability and current user.",
        "doctype list": "List ERPNext DocTypes.",
        "doctype schema <DocType>": "Inspect fields and metadata before mutation.",
        "doc list|get|create|update": "Work with any ERPNext document.",
        "method call <dotted.path>": "Call whitelisted Frappe methods.",
        "report list|run|export": "Run ERPNext reports and write JSON or CSV.",
        "file upload|list|delete": "Manage File documents and attachments.",
        "print formats|html": "Inspect print formats and render HTML.",
        "workflow actions|apply": "Inspect and apply workflow transitions.",
        "fixture export|import": "Move JSON fixtures in and out of ERPNext.",
        "exit | quit | :q": "Leave the REPL.",
    }

    while True:
        try:
            line = click.prompt("erpnext", default="", show_default=False)
        except (EOFError, KeyboardInterrupt, click.exceptions.Abort):
            click.echo()
            break

        command = line.strip()
        if command.lower() in {"exit", "quit", ":q"}:
            break
        if command.lower() in {"help", "?"}:
            skin.help(commands)
            continue
        if command:
            skin.info(
                "Run one-shot commands from your shell, for example: "
                "cli-anything-erpnext --json site status"
            )

    skin.print_goodbye()


def main() -> None:
    cli(obj={})
