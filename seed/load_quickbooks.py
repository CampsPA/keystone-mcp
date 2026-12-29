"""Load the fake flooring company (data/company.json) into your QuickBooks sandbox.

Run from the project folder:  uv run python -m seed.load_quickbooks

Safe to run again: anything that already exists (same name or number) is skipped.
"""

import json
from datetime import date, timedelta

from app.core import quickbooks_client

COMPANY_FILE = "data/company.json"
PO_NUMBERS_FILE = "data/po_numbers.json"


def day(offset: int) -> str:
    return (date.today() + timedelta(days=offset)).isoformat()


def find_account(accounts: list[dict], account_type: str) -> dict:
    for account in accounts:
        if account.get("AccountType") == account_type and account.get("Active", True):
            return account
    raise RuntimeError(f"No '{account_type}' account found in the sandbox company.")


def existing(entity: str, field: str) -> dict:
    records = quickbooks_client.query(f"SELECT * FROM {entity} MAXRESULTS 1000")
    return {record[field]: record for record in records if field in record}


def split_address(address: str) -> dict:
    line1, city, state_zip = [part.strip() for part in address.split(",")]
    state, postal = state_zip.split()
    return {"Line1": line1, "City": city, "CountrySubDivisionCode": state, "PostalCode": postal}


def main() -> None:
    with open(COMPANY_FILE) as file:
        company = json.load(file)

    accounts = quickbooks_client.query("SELECT * FROM Account MAXRESULTS 1000")
    income = find_account(accounts, "Income")
    cost = find_account(accounts, "Cost of Goods Sold")
    payable = find_account(accounts, "Accounts Payable")

    # Vendors (suppliers)
    vendors = existing("Vendor", "DisplayName")
    for vendor in company["vendors"]:
        if vendor["name"] in vendors:
            continue
        vendors[vendor["name"]] = quickbooks_client.create("Vendor", {
            "DisplayName": vendor["name"],
            "CompanyName": vendor["name"],
            "PrimaryPhone": {"FreeFormNumber": vendor["phone"]},
            "PrimaryEmailAddr": {"Address": vendor["email"]},
            "Notes": f"Sales rep: {vendor['rep']}",
        })
        print("Vendor:", vendor["name"])

    # Products
    items = existing("Item", "Name")
    for item in company["items"]:
        if item["name"] in items:
            continue
        items[item["name"]] = quickbooks_client.create("Item", {
            "Name": item["name"],
            "Type": "NonInventory",
            "Description": f"Sold per {item['unit']}",
            "UnitPrice": item["price"],
            "PurchaseCost": item["cost"],
            "IncomeAccountRef": {"value": income["Id"]},
            "ExpenseAccountRef": {"value": cost["Id"]},
        })
        print("Item:", item["name"])
    item_info = {item["name"]: item for item in company["items"]}

    # Customers, and jobs as sub-customers
    customers = existing("Customer", "DisplayName")
    for customer in company["customers"]:
        if customer["name"] in customers:
            continue
        customers[customer["name"]] = quickbooks_client.create("Customer", {
            "DisplayName": customer["name"],
            "CompanyName": customer["name"],
            "PrimaryPhone": {"FreeFormNumber": customer["phone"]},
            "Notes": f"Customer type: {customer['type']}",
        })
        print("Customer:", customer["name"])
    for job in company["jobs"]:
        if job["name"] in customers:
            continue
        address = split_address(job["address"])
        customers[job["name"]] = quickbooks_client.create("Customer", {
            "DisplayName": job["name"],
            "Job": True,
            "ParentRef": {"value": customers[job["customer"]]["Id"]},
            "BillWithParent": True,
            "ShipAddr": address,
            "BillAddr": address,
        })
        print("Job:", job["name"])

    # Purchase orders, each line tagged with its job
    purchase_orders = existing("PurchaseOrder", "DocNumber")
    po_numbers = {}
    for po in company["purchase_orders"]:
        if po["ref"] in purchase_orders:
            po_numbers[po["ref"]] = po["ref"]
            continue
        lines = []
        for line in po["lines"]:
            unit_cost = item_info[line["item"]]["cost"]
            lines.append({
                "DetailType": "ItemBasedExpenseLineDetail",
                "Amount": round(unit_cost * line["qty"], 2),
                "ItemBasedExpenseLineDetail": {
                    "ItemRef": {"value": items[line["item"]]["Id"]},
                    "Qty": line["qty"],
                    "UnitPrice": unit_cost,
                    "CustomerRef": {"value": customers[po["job"]]["Id"]},
                },
            })
        created = quickbooks_client.create("PurchaseOrder", {
            "DocNumber": po["ref"],
            "TxnDate": day(po["ordered_day"]),
            "VendorRef": {"value": vendors[po["vendor"]]["Id"]},
            "APAccountRef": {"value": payable["Id"]},
            "Line": lines,
            "PrivateNote": f"Job: {po['job']}",
        })
        po_numbers[po["ref"]] = created.get("DocNumber", po["ref"])
        print("Purchase order:", po_numbers[po["ref"]], "for", po["job"])

    with open(PO_NUMBERS_FILE, "w") as file:
        json.dump(po_numbers, file, indent=2)

    # Invoices, and payments for the paid ones
    invoices = existing("Invoice", "DocNumber")
    for invoice in company["invoices"]:
        if invoice["ref"] in invoices:
            continue
        lines = []
        for line in invoice["lines"]:
            unit_price = item_info[line["item"]]["price"]
            lines.append({
                "DetailType": "SalesItemLineDetail",
                "Amount": round(unit_price * line["qty"], 2),
                "SalesItemLineDetail": {
                    "ItemRef": {"value": items[line["item"]]["Id"]},
                    "Qty": line["qty"],
                    "UnitPrice": unit_price,
                },
            })
        created = quickbooks_client.create("Invoice", {
            "DocNumber": invoice["ref"],
            "TxnDate": day(invoice["issued_day"]),
            "DueDate": day(invoice["due_day"]),
            "CustomerRef": {"value": customers[invoice["job"]]["Id"]},
            "Line": lines,
        })
        print("Invoice:", invoice["ref"], "for", invoice["job"])

        if invoice["paid"] == "none":
            continue
        total = float(created["TotalAmt"])
        amount = total if invoice["paid"] == "full" else round(total / 2, 2)
        quickbooks_client.create("Payment", {
            "CustomerRef": {"value": customers[invoice["job"]]["Id"]},
            "TotalAmt": amount,
            "TxnDate": day(invoice["issued_day"] + 7),
            "Line": [{"Amount": amount, "LinkedTxn": [{"TxnId": created["Id"], "TxnType": "Invoice"}]}],
        })
        print("  Payment:", amount)

    print("\nDone. QuickBooks now holds the Keystone Floor Works data.")


if __name__ == "__main__":
    main()
