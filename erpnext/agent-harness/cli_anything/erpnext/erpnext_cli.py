import click

from cli_anything.erpnext import __version__


@click.group(invoke_without_command=True, help="cli-anything-erpnext: agent CLI for ERPNext")
@click.option("--json", "use_json", is_flag=True, help="Output machine-readable JSON.")
@click.pass_context
def cli(ctx: click.Context, use_json: bool) -> None:
    ctx.ensure_object(dict)
    ctx.obj["use_json"] = use_json
    if ctx.invoked_subcommand is None:
        click.echo("ERPNext REPL is not initialized yet. Run --help for commands.")


@cli.group()
def auth() -> None:
    """Authenticate and manage ERPNext profiles."""


@cli.group()
def site() -> None:
    """Inspect ERPNext site status."""


@cli.group()
def doctype() -> None:
    """Inspect ERPNext DocTypes and schemas."""


@cli.group()
def doc() -> None:
    """Create, read, update, and control ERPNext documents."""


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
