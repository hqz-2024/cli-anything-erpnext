import pytest

from cli_anything.erpnext.core import flows


class RecordingClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def method(self, dotted_path, args=None, http_method="GET"):
        self.calls.append(("method", dotted_path, args, http_method))
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        return response


def test_purchase_order_from_bom_requires_user_rates_for_each_bom_item():
    bom = {
        "doctype": "BOM",
        "name": "BOM-1",
        "item": "BATTERY-PACK",
        "quantity": 1,
        "items": [
            {"item_code": "CELL-001", "qty": 8, "uom": "Nos"},
            {"item_code": "BMS-001", "qty": 1, "uom": "Nos"},
        ],
    }
    client = RecordingClient([{"message": bom}])

    with pytest.raises(ValueError, match="BMS-001"):
        flows.create_purchase_order_from_bom(
            client,
            "BOM-1",
            supplier="Battery Supplier",
            company="Demo Company",
            schedule_date="2026-06-30",
            qty=1,
            warehouse="Stores - DC",
            item_rates={"CELL-001": 12.5},
            submit=False,
        )

    assert len(client.calls) == 1
    assert client.calls[0] == (
        "method",
        "frappe.client.get",
        {"doctype": "BOM", "name": "BOM-1"},
        "GET",
    )


def test_purchase_order_from_bom_builds_items_and_submits_when_requested():
    bom = {
        "doctype": "BOM",
        "name": "BOM-1",
        "item": "BATTERY-PACK",
        "quantity": 2,
        "items": [
            {"item_code": "CELL-001", "qty": 8, "uom": "Nos"},
            {"item_code": "BMS-001", "qty": 1, "uom": "Nos"},
        ],
    }
    inserted = {"doctype": "Purchase Order", "name": "PO-1", "docstatus": 0, "status": "Draft"}
    fetched = {"doctype": "Purchase Order", "name": "PO-1", "docstatus": 0}
    submitted = {"doctype": "Purchase Order", "name": "PO-1", "docstatus": 1, "status": "To Receive and Bill"}
    client = RecordingClient([
        {"message": bom},
        {"message": inserted},
        {"message": fetched},
        {"message": submitted},
    ])

    result = flows.create_purchase_order_from_bom(
        client,
        "BOM-1",
        supplier="Battery Supplier",
        company="Demo Company",
        schedule_date="2026-06-30",
        qty=3,
        warehouse="Stores - DC",
        item_rates={"CELL-001": 12.5, "BMS-001": {"rate": 80}},
        submit=True,
    )

    insert_args = client.calls[1][2]["doc"]
    assert insert_args["doctype"] == "Purchase Order"
    assert insert_args["supplier"] == "Battery Supplier"
    assert insert_args["items"] == [
        {
            "item_code": "CELL-001",
            "qty": 12.0,
            "uom": "Nos",
            "schedule_date": "2026-06-30",
            "warehouse": "Stores - DC",
            "rate": 12.5,
        },
        {
            "item_code": "BMS-001",
            "qty": 1.5,
            "uom": "Nos",
            "schedule_date": "2026-06-30",
            "warehouse": "Stores - DC",
            "rate": 80.0,
        },
    ]
    assert client.calls[3] == ("method", "frappe.client.submit", {"doc": fetched}, "POST")
    assert result["document"] == {
        "doctype": "Purchase Order",
        "name": "PO-1",
        "docstatus": 1,
        "status": "To Receive and Bill",
    }
    assert "purchase-receipt receive-from-po" in result["next"]["command_template"]


def test_receive_purchase_order_uses_mapper_and_user_received_items():
    mapped = {
        "doctype": "Purchase Receipt",
        "name": "new-purchase-receipt-1",
        "__islocal": 1,
        "items": [
            {"item_code": "CELL-001", "qty": 12, "rate": 0, "warehouse": None, "__islocal": 1},
            {"item_code": "BMS-001", "qty": 1.5, "rate": 0, "warehouse": None, "__islocal": 1},
        ],
    }
    inserted = {"doctype": "Purchase Receipt", "name": "PR-1", "docstatus": 0, "status": "Draft"}
    client = RecordingClient([{"message": mapped}, {"message": inserted}])

    result = flows.receive_purchase_order(
        client,
        "PO-1",
        received_items=[
            {"item_code": "CELL-001", "qty": 12, "rate": 12.5, "warehouse": "Stores - DC"},
            {"item_code": "BMS-001", "qty": 1.5, "rate": 80, "warehouse": "Stores - DC"},
        ],
        posting_date="2026-06-30",
        set_warehouse=None,
        submit=False,
    )

    assert client.calls[0] == (
        "method",
        "erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt",
        {"source_name": "PO-1"},
        "POST",
    )
    insert_doc = client.calls[1][2]["doc"]
    assert insert_doc["doctype"] == "Purchase Receipt"
    assert "name" not in insert_doc
    assert insert_doc["posting_date"] == "2026-06-30"
    assert insert_doc["items"][0]["rate"] == 12.5
    assert insert_doc["items"][0]["warehouse"] == "Stores - DC"
    assert result["document"]["name"] == "PR-1"
    assert "work-order create-from-bom" in result["next"]["command_template"]


def test_work_order_from_bom_uses_bom_item_and_required_warehouses():
    bom = {"doctype": "BOM", "name": "BOM-1", "item": "BATTERY-PACK", "quantity": 1}
    inserted = {"doctype": "Work Order", "name": "WO-1", "docstatus": 0, "status": "Draft"}
    client = RecordingClient([{"message": bom}, {"message": inserted}])

    result = flows.create_work_order_from_bom(
        client,
        "BOM-1",
        company="Demo Company",
        qty=5,
        wip_warehouse="WIP - DC",
        fg_warehouse="Finished Goods - DC",
        planned_start_date="2026-07-01",
        submit=False,
    )

    insert_doc = client.calls[1][2]["doc"]
    assert insert_doc == {
        "doctype": "Work Order",
        "company": "Demo Company",
        "production_item": "BATTERY-PACK",
        "bom_no": "BOM-1",
        "qty": 5.0,
        "wip_warehouse": "WIP - DC",
        "fg_warehouse": "Finished Goods - DC",
        "planned_start_date": "2026-07-01",
    }
    assert result["document"]["name"] == "WO-1"
    assert "stock-entry transfer-for-manufacture" in result["next"]["command_template"]


def test_stock_entry_helpers_use_work_order_mapper_with_distinct_purposes():
    transfer = {"doctype": "Stock Entry", "name": "new-stock-entry-transfer", "items": []}
    transfer_inserted = {"doctype": "Stock Entry", "name": "STE-TRANSFER", "docstatus": 0, "status": "Draft"}
    manufacture = {"doctype": "Stock Entry", "name": "new-stock-entry-manufacture", "items": []}
    manufacture_inserted = {"doctype": "Stock Entry", "name": "STE-MFG", "docstatus": 0, "status": "Draft"}
    client = RecordingClient([
        {"message": transfer},
        {"message": transfer_inserted},
        {"message": manufacture},
        {"message": manufacture_inserted},
    ])

    transfer_result = flows.transfer_for_manufacture(
        client,
        "WO-1",
        qty=5,
        source_warehouse="Stores - DC",
        target_warehouse="WIP - DC",
        submit=False,
    )
    manufacture_result = flows.complete_manufacture(
        client,
        "WO-1",
        qty=5,
        source_warehouse="WIP - DC",
        target_warehouse="Finished Goods - DC",
        submit=False,
    )

    assert client.calls[0][2] == {
        "work_order_id": "WO-1",
        "purpose": "Material Transfer for Manufacture",
        "qty": 5.0,
        "target_warehouse": "WIP - DC",
    }
    assert client.calls[2][2] == {
        "work_order_id": "WO-1",
        "purpose": "Manufacture",
        "qty": 5.0,
        "target_warehouse": "Finished Goods - DC",
    }
    assert transfer_result["document"]["name"] == "STE-TRANSFER"
    assert manufacture_result["document"]["name"] == "STE-MFG"
    assert "sales-order create" in manufacture_result["next"]["command_template"]


def test_sales_order_create_requires_user_items_with_rates():
    client = RecordingClient([])

    with pytest.raises(ValueError, match="rate"):
        flows.create_sales_order(
            client,
            customer="Battery Customer",
            company="Demo Company",
            delivery_date="2026-07-05",
            items=[{"item_code": "BATTERY-PACK", "qty": 2}],
            transaction_date="2026-07-01",
            currency=None,
            submit=False,
        )

    assert client.calls == []


def test_sales_order_create_builds_document_from_user_items():
    inserted = {"doctype": "Sales Order", "name": "SO-1", "docstatus": 0, "status": "Draft"}
    client = RecordingClient([{"message": inserted}])

    result = flows.create_sales_order(
        client,
        customer="Battery Customer",
        company="Demo Company",
        delivery_date="2026-07-05",
        items=[
            {"item_code": "BATTERY-PACK", "qty": 2, "rate": 1800, "warehouse": "Finished Goods - DC"}
        ],
        transaction_date="2026-07-01",
        currency="CNY",
        submit=False,
    )

    insert_doc = client.calls[0][2]["doc"]
    assert insert_doc["doctype"] == "Sales Order"
    assert insert_doc["customer"] == "Battery Customer"
    assert insert_doc["currency"] == "CNY"
    assert insert_doc["items"][0]["rate"] == 1800.0
    assert result["document"]["name"] == "SO-1"
    assert "delivery-note deliver-from-so" in result["next"]["command_template"]


def test_deliver_sales_order_uses_mapper_and_user_delivery_items():
    mapped = {
        "doctype": "Delivery Note",
        "name": "new-delivery-note-1",
        "items": [{"item_code": "BATTERY-PACK", "qty": 2, "warehouse": None, "__islocal": 1}],
    }
    inserted = {"doctype": "Delivery Note", "name": "DN-1", "docstatus": 0, "status": "Draft"}
    client = RecordingClient([{"message": mapped}, {"message": inserted}])

    result = flows.deliver_sales_order(
        client,
        "SO-1",
        delivery_items=[{"item_code": "BATTERY-PACK", "qty": 2, "warehouse": "Finished Goods - DC"}],
        deliver_all=False,
        posting_date="2026-07-06",
        set_warehouse=None,
        submit=False,
    )

    assert client.calls[0] == (
        "method",
        "erpnext.selling.doctype.sales_order.sales_order.make_delivery_note",
        {"source_name": "SO-1"},
        "POST",
    )
    insert_doc = client.calls[1][2]["doc"]
    assert "name" not in insert_doc
    assert insert_doc["posting_date"] == "2026-07-06"
    assert insert_doc["items"][0]["warehouse"] == "Finished Goods - DC"
    assert result["document"]["name"] == "DN-1"
    assert result["next"]["label"] == "Process complete or invoice from Delivery Note"


def test_verify_and_graph_document_chain_are_machine_readable():
    client = RecordingClient([
        {"message": {"doctype": "BOM", "name": "BOM-1", "docstatus": 1, "status": "Active"}},
        {"message": {"doctype": "Work Order", "name": "WO-1", "docstatus": 1, "status": "Completed"}},
    ])

    result = flows.verify_document_chain(
        client,
        [{"doctype": "BOM", "name": "BOM-1"}, {"doctype": "Work Order", "name": "WO-1"}],
    )
    graph = flows.graph_document_chain(result["documents"])

    assert result["documents"] == [
        {"doctype": "BOM", "name": "BOM-1", "docstatus": 1, "status": "Active"},
        {"doctype": "Work Order", "name": "WO-1", "docstatus": 1, "status": "Completed"},
    ]
    assert "mermaid" in graph
    assert '"BOM\\nBOM-1\\nActive"' in graph["mermaid"]
    assert "BOM-1 --> WO-1" in graph["mermaid"]
