import logging 
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import func, select
from app.orders.model import  PoTracking, Receipt

logger = logging.getLogger("app.orders.repository")

# Create a function to find the expected date the suplier promissed to deliver, one date per PO number
def get_expected_date(db : Session, po_number : str) -> date | None:
    # here select only the column expected_date in PoTracking - not the entire table
    expected_date = db.execute(select(PoTracking.expected_date).where(PoTracking.po_number == po_number)).scalar_one_or_none()

    if expected_date is None:
        logger.info(f"No expected date found for purchase order number {po_number}.")
    else:
        logger.info(f"Expected date found for purchase order {po_number}")
    return expected_date



# Counts the number of units for a given item the warehouse received for a given  PO
def get_received(db : Session, po_number : str, item_name : str) -> int: 
    received_units = db.execute(select(func.coalesce(func.sum(Receipt.qty), 0)).where(Receipt.po_number == po_number , Receipt.item_name == item_name)).scalar_one()

    return received_units
