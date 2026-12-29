
from fastapi import  APIRouter
from app.invoices.schemas import UnpaidInvoice

import logging
from app.invoices import service


# Get a logger instance
logger = logging.getLogger("app.invoices.router")

# Instanciate a router
router = APIRouter(tags=['Invoices'])


# Create a route to list all unpaid invoices
@router.get("/unpaid", response_model=list[UnpaidInvoice])
def unpaid_invoices():
    return service.unpaid_invoices()