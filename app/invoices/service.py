# Business rules for customer invoices, read from QuickBooks
import logging
from datetime import date
from app.core import quickbooks_client
from app.invoices.schemas import UnpaidInvoice


logger = logging.getLogger("app.invoices.service")


# Create a function to track invoices - answers question related to unpaid invoices
def unpaid_invoices() -> list[UnpaidInvoice]: # returns a list of unpaid invoices
    results = []

    # Loop over the invoices using quickbooks_client.query()
    for invoice in quickbooks_client.query("SELECT * FROM Invoice MAXRESULTS 1000"):
        balance = float(invoice.get("Balance", 0))
        if balance <= 0:
            continue # invoice paid
        due_date = date.fromisoformat(invoice["DueDate"])
        results.append(UnpaidInvoice(
            invoice_number = invoice.get("DocNumber", ""),
            job = invoice["CustomerRef"]["name"],
            total = float(invoice["TotalAmt"]),
            balance = balance,
            due_date = due_date,
            days_overdue = max((date.today() - due_date).days, 0)
        ))

    return sorted(results, key=lambda invoice: invoice.days_overdue, reverse=True)
# key=lambda invoice: invoice.days_overdue takes the invoice and return days_overdue