from __future__ import annotations

from typing import Any

from cli_anything.erpnext.core import document as document_core
from cli_anything.erpnext.core.api import ApiClient


PURCHASE_RECEIPT_METHOD = "erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt"
WORK_ORDER_STOCK_ENTRY_METHOD = "erpnext.manufacturing.doctype.work_order.work_order.make_stock_entry"
DELIVERY_NOTE_METHOD = "erpnext.selling.doctype.sales_order.sales_order.make_delivery_note"

TRANSIENT_DOC_KEYS = {
    "owner",
    "creation",
    "modified",
    "modified_by",
    "idx",
    "parent",
    "parentfield",
    "parenttype",
    "_user_tags",
    "_comments",
    "_assign",
    "_liked_by",
}


def _message(result: Any) -> Any:
    if isinstance(result, dict) and "message" in result:
        return result["message"]
    return result


def _positive_float(value: float | int | str, field: str) -> float:
    number = float(value)
    if number <= 0:
        raise ValueError(f"{field} must be greater than zero.")
    return number


def _local_name(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    lowered = value.lower()
    return lowered.startswith("new-") or lowered.startswith("new ")


def clean_mapped_doc(value: Any) -> Any:
    if isinstance(value, list):
        return [clean_mapped_doc(item) for item in value]
    if not isinstance(value, dict):
        return value

    cleaned: dict[str, Any] = {}
    for key, item in value.items():
        if key.startswith("__") or key in TRANSIENT_DOC_KEYS:
            continue
        if key == "name" and _local_name(item):
            continue
        if item is None:
            continue
        cleaned[key] = clean_mapped_doc(item)
    return cleaned


def _document_summary(doc: dict[str, Any]) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    for key in ("doctype", "name", "docstatus", "status"):
        if key in doc:
            summary[key] = doc[key]
    return summary


def _next(label: str, command_template: str) -> dict[str, str]:
    return {"label": label, "command_template": command_template}


def _flow_result(
    action: str,
    source: dict[str, str] | None,
    document: dict[str, Any],
    next_step: dict[str, str],
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "action": action,
        "document": _document_summary(document),
        "next": next_step,
    }
    if source:
        result["source"] = source
    return result


def plan_flow_step(
    command: str,
    validated_input: dict[str, Any],
    next_step: dict[str, str],
    would_call: str | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "dry_run": True,
        "would_run": command,
        "validated_input": validated_input,
        "next": next_step,
    }
    if would_call:
        result["would_call"] = would_call
    return result


def _insert_and_optionally_submit(client: ApiClient, doc: dict[str, Any], submit: bool) -> dict[str, Any]:
    doctype = doc.get("doctype")
    if not doctype:
        raise ValueError("Mapped document did not include a doctype.")
    inserted = document_core.create_doc(client, doctype, doc)
    if submit:
        name = inserted.get("name")
        if not name:
            raise ValueError(f"Created {doctype} did not include a name.")
        return document_core.submit_doc(client, doctype, name)
    return inserted


def _rate_for_item(item_rates: dict[str, Any], item_code: str) -> float:
    if item_code not in item_rates:
        raise ValueError(f"Missing user-provided rate for BOM item {item_code}.")
    value = item_rates[item_code]
    if isinstance(value, dict):
        if "rate" not in value:
            raise ValueError(f"Missing rate for BOM item {item_code}.")
        value = value["rate"]
    rate = float(value)
    if rate < 0:
        raise ValueError(f"Rate for item {item_code} cannot be negative.")
    return rate


def _validate_child_items(items: list[dict[str, Any]], required_rate: bool) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Item row {index} must be a JSON object.")
        item_code = item.get("item_code")
        if not item_code:
            raise ValueError(f"Item row {index} is missing item_code.")
        if "qty" not in item:
            raise ValueError(f"Item row {index} is missing qty.")
        if required_rate and "rate" not in item:
            raise ValueError(f"Item row {index} is missing rate.")
        row = dict(item)
        row["qty"] = _positive_float(row["qty"], f"qty for item {item_code}")
        if "rate" in row:
            rate = float(row["rate"])
            if rate < 0:
                raise ValueError(f"Rate for item {item_code} cannot be negative.")
            row["rate"] = rate
        normalized.append(row)
    return normalized


def _apply_item_updates(
    doc: dict[str, Any],
    updates: list[dict[str, Any]],
    *,
    set_warehouse: str | None = None,
) -> None:
    rows = doc.get("items")
    if not isinstance(rows, list):
        raise ValueError(f"{doc.get('doctype', 'Mapped document')} does not include items.")
    normalized_updates = _validate_child_items(updates, required_rate=False)
    by_item: dict[str, dict[str, Any]] = {}
    for update in normalized_updates:
        item_code = update["item_code"]
        if item_code in by_item:
            raise ValueError(f"Duplicate item update for {item_code}.")
        by_item[item_code] = update

    selected_rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        item_code = row.get("item_code")
        if item_code not in by_item:
            continue
        update = by_item[item_code]
        merged = dict(row)
        for key, value in update.items():
            if key == "item_code":
                continue
            merged[key] = value
        if set_warehouse and "warehouse" not in update:
            merged["warehouse"] = set_warehouse
        selected_rows.append(merged)
        seen.add(item_code)

    missing = sorted(set(by_item) - seen)
    if missing:
        raise ValueError(f"Mapped document did not include item(s): {', '.join(missing)}.")
    doc["items"] = selected_rows


def _apply_stock_entry_warehouses(
    doc: dict[str, Any],
    *,
    source_warehouse: str | None,
    target_warehouse: str | None,
) -> None:
    for row in doc.get("items", []) or []:
        if source_warehouse and not row.get("s_warehouse"):
            row["s_warehouse"] = source_warehouse
        if target_warehouse and not row.get("t_warehouse"):
            row["t_warehouse"] = target_warehouse


def refresh_bom_cost(client: ApiClient, bom: str) -> dict[str, Any]:
    bom_doc = document_core.get_doc(client, "BOM", bom)
    client.method("run_doc_method", {"docs": bom_doc, "method": "update_cost"}, http_method="POST")
    updated = document_core.get_doc(client, "BOM", bom)
    return _flow_result(
        "bom.refresh_cost",
        {"doctype": "BOM", "name": bom},
        updated,
        _next(
            "Create a Purchase Order from the refreshed BOM",
            "cli-anything-erpnext --json flow purchase-order create-from-bom <BOM> --supplier <Supplier> --company <Company> --schedule-date <YYYY-MM-DD> --qty <Qty> --item-rates <rates.json>",
        ),
    )


def create_purchase_order_from_bom(
    client: ApiClient,
    bom: str,
    supplier: str,
    company: str,
    schedule_date: str,
    qty: float,
    warehouse: str | None,
    item_rates: dict[str, Any],
    submit: bool = False,
) -> dict[str, Any]:
    production_qty = _positive_float(qty, "qty")
    bom_doc = document_core.get_doc(client, "BOM", bom)
    bom_qty = _positive_float(bom_doc.get("quantity") or 1, "BOM quantity")
    bom_items = bom_doc.get("items") or []
    if not bom_items:
        raise ValueError(f"BOM {bom} has no child items.")

    po_items: list[dict[str, Any]] = []
    for row in bom_items:
        item_code = row.get("item_code")
        if not item_code:
            raise ValueError(f"BOM {bom} contains an item row without item_code.")
        child_qty = _positive_float(row.get("qty") or 0, f"qty for BOM item {item_code}")
        item: dict[str, Any] = {
            "item_code": item_code,
            "qty": child_qty * production_qty / bom_qty,
            "schedule_date": schedule_date,
            "rate": _rate_for_item(item_rates, item_code),
        }
        if row.get("uom"):
            item["uom"] = row["uom"]
        if warehouse:
            item["warehouse"] = warehouse
        po_items.append(item)

    doc: dict[str, Any] = {
        "doctype": "Purchase Order",
        "supplier": supplier,
        "company": company,
        "schedule_date": schedule_date,
        "items": po_items,
    }
    created = _insert_and_optionally_submit(client, doc, submit)
    return _flow_result(
        "purchase_order.create_from_bom",
        {"doctype": "BOM", "name": bom},
        created,
        _next(
            "Receive purchased items against this Purchase Order",
            "cli-anything-erpnext --json flow purchase-receipt receive-from-po <Purchase Order> --received-items <received-items.json> --submit",
        ),
    )


def receive_purchase_order(
    client: ApiClient,
    purchase_order: str,
    received_items: list[dict[str, Any]],
    posting_date: str | None = None,
    set_warehouse: str | None = None,
    submit: bool = False,
) -> dict[str, Any]:
    if not received_items:
        raise ValueError("received_items must be provided; do not infer receipt quantities.")
    mapped = _message(
        client.method(
            PURCHASE_RECEIPT_METHOD,
            {"source_name": purchase_order},
            http_method="POST",
        )
    )
    doc = clean_mapped_doc(mapped)
    if posting_date:
        doc["posting_date"] = posting_date
    _apply_item_updates(doc, received_items, set_warehouse=set_warehouse)
    created = _insert_and_optionally_submit(client, doc, submit)
    return _flow_result(
        "purchase_receipt.receive_from_po",
        {"doctype": "Purchase Order", "name": purchase_order},
        created,
        _next(
            "Create or submit a Work Order for production",
            "cli-anything-erpnext --json flow work-order create-from-bom <BOM> --company <Company> --qty <Qty> --wip-warehouse <WIP Warehouse> --fg-warehouse <Finished Goods Warehouse> --submit",
        ),
    )


def create_work_order_from_bom(
    client: ApiClient,
    bom: str,
    company: str,
    qty: float,
    wip_warehouse: str,
    fg_warehouse: str,
    planned_start_date: str | None = None,
    submit: bool = False,
) -> dict[str, Any]:
    bom_doc = document_core.get_doc(client, "BOM", bom)
    production_item = bom_doc.get("item")
    if not production_item:
        raise ValueError(f"BOM {bom} does not include a production item.")
    doc: dict[str, Any] = {
        "doctype": "Work Order",
        "company": company,
        "production_item": production_item,
        "bom_no": bom,
        "qty": _positive_float(qty, "qty"),
        "wip_warehouse": wip_warehouse,
        "fg_warehouse": fg_warehouse,
    }
    if planned_start_date:
        doc["planned_start_date"] = planned_start_date
    created = _insert_and_optionally_submit(client, doc, submit)
    return _flow_result(
        "work_order.create_from_bom",
        {"doctype": "BOM", "name": bom},
        created,
        _next(
            "Transfer raw materials to WIP for this Work Order",
            "cli-anything-erpnext --json flow stock-entry transfer-for-manufacture <Work Order> --qty <Qty> --source-warehouse <Stores> --target-warehouse <WIP> --submit",
        ),
    )


def _work_order_stock_entry(
    client: ApiClient,
    work_order: str,
    qty: float,
    purpose: str,
    source_warehouse: str | None,
    target_warehouse: str | None,
    submit: bool,
) -> dict[str, Any]:
    args: dict[str, Any] = {
        "work_order_id": work_order,
        "purpose": purpose,
        "qty": _positive_float(qty, "qty"),
    }
    if target_warehouse:
        args["target_warehouse"] = target_warehouse
    mapped = _message(client.method(WORK_ORDER_STOCK_ENTRY_METHOD, args, http_method="POST"))
    doc = clean_mapped_doc(mapped)
    _apply_stock_entry_warehouses(doc, source_warehouse=source_warehouse, target_warehouse=target_warehouse)
    created = _insert_and_optionally_submit(client, doc, submit)
    next_step = _next(
        "Complete manufacturing for this Work Order",
        "cli-anything-erpnext --json flow stock-entry manufacture-complete <Work Order> --qty <Qty> --source-warehouse <WIP> --target-warehouse <Finished Goods> --submit",
    )
    if purpose == "Manufacture":
        next_step = _next(
            "Create a Sales Order for the finished goods",
            "cli-anything-erpnext --json flow sales-order create --customer <Customer> --company <Company> --delivery-date <YYYY-MM-DD> --items <items.json> --submit",
        )
    return _flow_result(
        "stock_entry.transfer_for_manufacture" if purpose != "Manufacture" else "stock_entry.manufacture_complete",
        {"doctype": "Work Order", "name": work_order},
        created,
        next_step,
    )


def transfer_for_manufacture(
    client: ApiClient,
    work_order: str,
    qty: float,
    source_warehouse: str | None = None,
    target_warehouse: str | None = None,
    submit: bool = False,
) -> dict[str, Any]:
    return _work_order_stock_entry(
        client,
        work_order,
        qty,
        "Material Transfer for Manufacture",
        source_warehouse,
        target_warehouse,
        submit,
    )


def complete_manufacture(
    client: ApiClient,
    work_order: str,
    qty: float,
    source_warehouse: str | None = None,
    target_warehouse: str | None = None,
    submit: bool = False,
) -> dict[str, Any]:
    return _work_order_stock_entry(
        client,
        work_order,
        qty,
        "Manufacture",
        source_warehouse,
        target_warehouse,
        submit,
    )


def create_sales_order(
    client: ApiClient,
    customer: str,
    company: str,
    delivery_date: str,
    items: list[dict[str, Any]],
    transaction_date: str | None = None,
    currency: str | None = None,
    submit: bool = False,
) -> dict[str, Any]:
    normalized_items = _validate_child_items(items, required_rate=True)
    so_items: list[dict[str, Any]] = []
    for item in normalized_items:
        row = dict(item)
        row.setdefault("delivery_date", delivery_date)
        so_items.append(row)

    doc: dict[str, Any] = {
        "doctype": "Sales Order",
        "customer": customer,
        "company": company,
        "delivery_date": delivery_date,
        "items": so_items,
    }
    if transaction_date:
        doc["transaction_date"] = transaction_date
    if currency:
        doc["currency"] = currency

    created = _insert_and_optionally_submit(client, doc, submit)
    return _flow_result(
        "sales_order.create",
        None,
        created,
        _next(
            "Deliver against this Sales Order",
            "cli-anything-erpnext --json flow delivery-note deliver-from-so <Sales Order> --delivery-items <delivery-items.json> --submit",
        ),
    )


def deliver_sales_order(
    client: ApiClient,
    sales_order: str,
    delivery_items: list[dict[str, Any]] | None = None,
    deliver_all: bool = False,
    posting_date: str | None = None,
    set_warehouse: str | None = None,
    submit: bool = False,
) -> dict[str, Any]:
    if not deliver_all and not delivery_items:
        raise ValueError("Provide delivery_items or pass deliver_all=True; do not infer delivery quantities.")
    mapped = _message(
        client.method(
            DELIVERY_NOTE_METHOD,
            {"source_name": sales_order},
            http_method="POST",
        )
    )
    doc = clean_mapped_doc(mapped)
    if posting_date:
        doc["posting_date"] = posting_date
    if delivery_items:
        _apply_item_updates(doc, delivery_items, set_warehouse=set_warehouse)
    elif set_warehouse:
        for row in doc.get("items", []) or []:
            row["warehouse"] = set_warehouse
    created = _insert_and_optionally_submit(client, doc, submit)
    return _flow_result(
        "delivery_note.deliver_from_so",
        {"doctype": "Sales Order", "name": sales_order},
        created,
        _next(
            "Process complete or invoice from Delivery Note",
            "cli-anything-erpnext --json doc get Delivery Note <Delivery Note>",
        ),
    )


def verify_document_chain(client: ApiClient, documents: list[dict[str, str]]) -> dict[str, Any]:
    summaries: list[dict[str, Any]] = []
    for index, ref in enumerate(documents, start=1):
        doctype = ref.get("doctype")
        name = ref.get("name")
        if not doctype or not name:
            raise ValueError(f"Document reference {index} must include doctype and name.")
        summaries.append(_document_summary(document_core.get_doc(client, doctype, name)))
    return {
        "documents": summaries,
        "edges": [
            {"from": summaries[index - 1]["name"], "to": summaries[index]["name"]}
            for index in range(1, len(summaries))
        ],
    }


def graph_document_chain(documents: list[dict[str, Any]]) -> dict[str, Any]:
    lines = ["flowchart LR"]
    for doc in documents:
        node_id = str(doc.get("name") or doc.get("doctype"))
        label_parts = [
            str(doc.get("doctype") or ""),
            str(doc.get("name") or ""),
            str(doc.get("status") if doc.get("status") is not None else doc.get("docstatus", "")),
        ]
        label = "\\n".join(part for part in label_parts if part)
        lines.append(f'  {node_id}["{label}"]')
    for index in range(1, len(documents)):
        left = documents[index - 1].get("name") or documents[index - 1].get("doctype")
        right = documents[index].get("name") or documents[index].get("doctype")
        lines.append(f"  {left} --> {right}")
    return {"format": "mermaid", "mermaid": "\n".join(lines)}
