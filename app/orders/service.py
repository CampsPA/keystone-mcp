# Business rules for purchase orders: combines QuickBooks' orders
# with what the warehouse received
import logging 
from datetime import date
from sqlalchemy.orm import Session
from app.core import quickbooks_client
from app.orders import repository
from app.orders.schemas import OpenOrder


logger = logging.getLogger("app.orders.service")


# Create a function to turn QuickBooks purchase orders into a simple list, 
# one entry per item that belongs to a job containing the PO, supplier, item, and quantity
# returns the list with dictionaries -> list[dict]
def get_po_lines() -> list[dict]:
    # Create an empty listr to store each line
    lines = []
    # loop over the po's with quickbooks.client.query() to select all the item in PurchaseOrder
    for po in quickbooks_client.query("SELECT * FROM PurchaseOrder MAXRESULTS 1000"):
        # loop over the PO lines
        for line in po.get("Line", []):
            detail = line.get("ItemBasedExpenseLineDetail")
            if not detail or "CustomerRef" not in detail:
                continue

            lines.append({
                "po_number" : po.get("DocNumber", ""),
                "vendor" : po["VendorRef"]["name"],
                "ordered_date" : po["TxnDate"],
                "job_id" : detail["CustomerRef"]["value"],
                "job_name" : detail["CustomerRef"]["name"],
                "item_name" : detail["ItemRef"]["name"],
                "ordered" : int(detail["Qty"])
            })

    return lines


# Create a function to track orders - answer question related to which materials have arrived or ar late
def open_orders(db: Session) -> list[OpenOrder]: # returns a list of open orders
    # Loop over the po and check which materials were received, stores any missig materials in results
    results = []

    for line in get_po_lines():
        received = repository.get_received(db, line["po_number"], line["item_name"])
        if received >= line["ordered"]:
            continue

        # check the expected date for the order to determine if its late or not
        expected_date = repository.get_expected_date(db, line["po_number"])

        results.append(OpenOrder(
            po_number = line["po_number"], 
            vendor = line["vendor"], 
            job = line["job_name"],
            item = line["item_name"],
            ordered = line["ordered"], 
            received = received, 
            expected_date = expected_date, 
            late = bool(expected_date and expected_date < date.today())
        ))

    return results