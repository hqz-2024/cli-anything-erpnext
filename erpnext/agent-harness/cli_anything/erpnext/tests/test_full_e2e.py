import json
import os
import shutil
import subprocess
import sys
import uuid


def _json_out(result: subprocess.CompletedProcess[str]) -> dict:
    return json.loads(result.stdout)


def _resolve_cli(name: str) -> list[str]:
    force = os.environ.get("CLI_ANYTHING_FORCE_INSTALLED", "").strip() == "1"
    path = shutil.which(name)
    if path:
        print(f"[_resolve_cli] Using installed command: {path}")
        return [path]
    if force:
        raise RuntimeError(f"{name} not found in PATH. Install with: pip install -e .")
    module = name.replace("cli-anything-", "cli_anything.") + "." + name.split("-")[-1] + "_cli"
    print(f"[_resolve_cli] Falling back to: {sys.executable} -m {module}")
    return [sys.executable, "-m", module]


class TestCLISubprocess:
    CLI_BASE = _resolve_cli("cli-anything-erpnext")

    def run_cli(self, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            self.CLI_BASE + args,
            capture_output=True,
            text=True,
            check=check,
        )

    def test_help_displays_command_groups(self):
        result = self.run_cli(["--help"])

        assert result.returncode == 0
        assert "cli-anything-erpnext" in result.stdout
        assert "auth" in result.stdout
        assert "doctype" in result.stdout
        assert "doc" in result.stdout


class TestLocalERPNextE2E:
    CLI_BASE = _resolve_cli("cli-anything-erpnext")

    def run_cli(
        self,
        args: list[str],
        check: bool = True,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            self.CLI_BASE + args,
            capture_output=True,
            text=True,
            check=check,
            env=env,
        )

    def test_local_site_status_and_customer_crud(self, tmp_path):
        env = os.environ.copy()
        env["ERPNEXT_CLI_HOME"] = str(tmp_path / "erpnext-cli-home")
        unique = f"CLI Test {uuid.uuid4().hex[:10]}"
        url = env.get("ERPNEXT_CLI_E2E_URL", "http://localhost:8090")
        user = env.get("ERPNEXT_CLI_E2E_USER", "Administrator")
        password = env.get("ERPNEXT_CLI_E2E_PASSWORD", "admin")

        login = self.run_cli(
            [
                "--json",
                "auth",
                "login",
                "--url",
                url,
                "--user",
                user,
                "--password",
                password,
                "--profile",
                "local",
            ],
            env=env,
        )
        assert _json_out(login)["ok"] is True

        status = self.run_cli(["--json", "site", "status"], env=env)
        assert _json_out(status)["ok"] is True

        schema = self.run_cli(["--json", "doctype", "schema", "Customer"], env=env)
        assert _json_out(schema)["data"]["name"] == "Customer"

        create = self.run_cli(
            [
                "--json",
                "doc",
                "create",
                "Customer",
                "--data",
                json.dumps({"customer_name": unique, "customer_type": "Company"}),
            ],
            env=env,
        )
        created = _json_out(create)["data"]
        name = created["name"]

        try:
            fetched = _json_out(self.run_cli(["--json", "doc", "get", "Customer", name], env=env))["data"]
            assert fetched["customer_name"] == unique

            updated = _json_out(
                self.run_cli(
                    [
                        "--json",
                        "doc",
                        "update",
                        "Customer",
                        name,
                        "--data",
                        json.dumps({"customer_name": unique + " Updated"}),
                    ],
                    env=env,
                )
            )["data"]
            assert updated["customer_name"].endswith("Updated")
        finally:
            self.run_cli(["--json", "doc", "delete", "Customer", name, "--yes"], check=False, env=env)
