from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from cli_anything.erpnext.core.api import ApiClient
from cli_anything.erpnext.core.document import list_docs


def _message(result: Any) -> Any:
    if isinstance(result, dict) and "message" in result:
        return result["message"]
    return result


def list_reports(client: ApiClient, ref_doctype: str | None = None) -> list[dict[str, Any]]:
    return list_docs(
        client,
        "Report",
        fields=["name", "report_type", "ref_doctype", "disabled"],
        filters={"ref_doctype": ref_doctype} if ref_doctype else None,
        limit=200,
        order_by="name asc",
    )


def run_report(client: ApiClient, report_name: str, filters: dict[str, Any] | None = None) -> Any:
    return _message(
        client.method(
            "frappe.desk.query_report.run",
            {"report_name": report_name, "filters": filters or {}},
        )
    )


def _rows(data: Any) -> list[Any]:
    if isinstance(data, dict):
        rows = data.get("result", data.get("data", []))
    else:
        rows = data
    return list(rows or [])


def _column_fieldnames(data: Any) -> list[str]:
    if not isinstance(data, dict):
        return []
    fieldnames: list[str] = []
    for column in data.get("columns") or []:
        fieldname = None
        if isinstance(column, dict):
            fieldname = column.get("fieldname")
        elif isinstance(column, str):
            fieldname = column.split(":", 1)[0]
        if fieldname and fieldname not in fieldnames:
            fieldnames.append(fieldname)
    return fieldnames


def _union_fieldnames(rows: list[Any]) -> list[str]:
    fieldnames: list[str] = []
    for row in rows:
        if isinstance(row, dict):
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
    return fieldnames


def _csv_row(row: Any, fieldnames: list[str]) -> dict[str, Any]:
    if isinstance(row, dict):
        return row
    if isinstance(row, (list, tuple)):
        return {fieldname: row[index] for index, fieldname in enumerate(fieldnames) if index < len(row)}
    return {}


def export_report_csv(data: Any, path: str | Path) -> str:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = _rows(data)
    fieldnames = _column_fieldnames(data) or _union_fieldnames(rows)

    with output.open("w", newline="", encoding="utf-8") as handle:
        if fieldnames:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(_csv_row(row, fieldnames))
        else:
            writer = csv.writer(handle)
            writer.writerows(rows)

    return str(output)
