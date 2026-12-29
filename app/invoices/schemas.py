from datetime import date
from pydantic import BaseModel, ConfigDict


# An invoice with money owed
class UnpaidInvoice(BaseModel):
    invoice_number : str
    job : str
    total : float
    balance : float
    due_date : date
    days_overdue : int