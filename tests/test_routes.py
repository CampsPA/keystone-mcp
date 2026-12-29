# This file basically pretends to be a browser, it checks the status codes and the answer that comes back
# QuickBooks here is fake
# The database is real but every test changes get cancelled at the end using the rollbacl session

from datetime import date, timedelta
from app.core import quickbooks_client
from app.jobs.model import Delivery, Inspection, Schedule
from app.orders.model import PoTracking, Receipt

# Quickbooks is asked 3 different questions (customers, purchase orders, invoices), the fake answer these\
# quations by looking at the question text

JOB = {"Id": "9", "DisplayName": "Test Job", "Job": True, "ParentRef": {"name": "Test BUilder"}}

PO = {
    "DocNumber" : "PO-TEST",
    "VendorRef": {"name": "Test Suplier"},
    "TxnDate": "2030-01-01",
    "Line": [{"ItemBasedExpenseLineDetail" : {"CustomerRef": {"value": "9", "name":"Test Job"},
                                              "ItemRef": {"name": "Tile"},"Qty": 40}}]
}

def fake_quickbooks(monkeypatch, invoices=None):
    def fake_query(statement):
        if "FROM Customer" in statement:
            return [JOB, {"Id": "1", "DisplayName": "Test Builder"}]

        if "FROM PurchaseOrder" in statement:
            return [PO]

        if "FROM Invoice" in statement:
            return invoices or []
        return []

    monkeypatch.setattr(quickbooks_client, "query", fake_query)


# Create a test that checks the home route answers with the app's name
async def test_home(client):
    response = await client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Keystone Floor Works MCP"}


# Create a test that checks /jobs/ lists only jobs, not plain customers
async def test_list_jobs_only_jobs(client, monkeypatch):
    fake_quickbooks(monkeypatch)
    response = await client.get("/jobs/")
    assert response.status_code == 200
    assert response.json() == ["Test Job"]


# Create a test that checks an unknown job answers 404 with the not-found message
async def test_unknown_job_is_404(client, monkeypatch):
    fake_quickbooks(monkeypatch)
    response = await client.get("/jobs/Nobody/materials")
    assert response.status_code == 404
    assert response.json() == {"detail": "Resource Job with Nobody not found"}



# Create a test that checks unpaid invoives leaves out paid ones and put the most overdue first
async def test_unpaid_invoices_most_overdue(client, monkeypatch):
    today = date.today()
    invoices = [{
        # Paid invoice
        "DocNumber" : "INV-PAID",
        "CustomerRef": {"name": "Test Job"},
        "TotalAmt": 50,
        "Balance": 0, 
        "DueDate": (today - timedelta(days=40)).isoformat()
    },
    {
    # Unpaid invoice 5vdays overdue
        "DocNumber" : "INV-5",
        "CustomerRef": {"name": "Test Job"},
        "TotalAmt": 50,
        "Balance": 50, 
        "DueDate": (today - timedelta(days=5)).isoformat()
    },
    {
    # Unpaid invoice 20 days overdue 
        "DocNumber" : "INV-20",
        "CustomerRef": {"name": "Test Job"},
        "TotalAmt": 50,
        "Balance": 20, 
        "DueDate": (today - timedelta(days=20)).isoformat()
    }]
        
    fake_quickbooks(monkeypatch, invoices)
    response = await client.get("/invoices/unpaid")
    assert response.status_code == 200
    assert [invoice["invoice_number"] for invoice in response.json()] == ["INV-20", 'INV-5']


# Create a test that checks the materials route combines QuickBooks's PO with the tracking rows
async def test_material_status_route(client, db_session, monkeypatch):
    fake_quickbooks(monkeypatch)
    db_session.add_all([Schedule(job_name="Test Job", status="installing"), PoTracking(po_number="PO-TEST", expected_date=date(2030, 1, 5))])
    db_session.flush()
    db_session.add_all([Receipt(po_number="PO-TEST", item_name="Tile", qty=40, received_date=date(2030, 1,2)), 
                        Delivery(job_name="Test Job", po_number="PO-TEST", item_name="Tile", qty=40, delivered_date=date(2030, 1,3)),
                        Inspection(job_name="Test Job", item_name="Tile", qty_found=38, inspected_date=date(2030, 1,4))])
    db_session.flush()

    response = await client.get("/jobs/Test Job/materials")
    assert response.status_code == 200
    assert response.json()[0]["status"] == "2 missing on site: delivered 40, found 38"
