# Defines the shape of the purchase-order answers
from datetime import date
from pydantic import BaseModel


# A PO line not fully received
class OpenOrder(BaseModel):
    po_number: str
    vendor: str
    job: str
    item: str
    ordered: int
    received: int
    expected_date: date | None
    late: bool