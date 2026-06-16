from __future__ import annotations

import json
from typing import Any

import click

from cli_anything.erpnext import __version__
from cli_anything.erpnext.core import document as document_core
from cli_anything.erpnext.core import doctype as doctype_core
from cli_anything.erpnext.core import site as site_core
from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.config import ConfigStore, Profile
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


@cli.group()
def report() -> None:
    """Run and export ERPNext reports."""


@cli.group(name="file")
def file_group() -> None:
    """Upload, attach, list, download, and delete files."""


@cli.group(name="print")
def print_group() -> None:
    """Render ERPNext print formats."""


@cli.group()
def workflow() -> None:
    """Inspect and apply workflow actions."""


@cli.group()
def fixture() -> None:
    """Import and export JSON fixtures."""


@cli.command()
def repl() -> None:
    """Start the ERPNext REPL."""
    click.echo(f"cli-anything-erpnext {__version__}")


def main() -> None:
    cli(obj={})
