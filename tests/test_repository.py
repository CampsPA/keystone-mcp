# This file checks if the repository adds up quantities correctly, using rows the test creates itself

from datetime import date
from app.jobs import repository as jobs_repository
from app.orders import repository as orders_repository
from app.jobs.model import Delivery,  Schedule
from app.orders.model import PoTracking, Receipt

def test_received_and_delivered_add_up(db_session):
    db_session.add_all([Schedule(job_name = "Test Job",status = "scheduled"), PoTracking(po_number = "PO-TEST", expected_date = date(2030,1,1))])
    db_session.flush() # this ensures the parent rows exist before the children point to them

    db_session.add_all([
        Receipt(po_number = "PO-TEST", item_name = "Tile", qty = 30, received_date =  date(2030,1,2)),
        Receipt(po_number = "PO-TEST", item_name = "Tile", qty = 10, received_date =  date(2030,1,3)),
        Delivery(job_name = "Test Job", po_number = "PO-TEST", item_name = "Tile", qty =25, delivered_date = date(2030,1,4))
        ])

    db_session.flush()

    assert orders_repository.get_received(db_session, "PO-TEST", "Tile") == 40
    assert orders_repository.get_expected_date(db_session, "PO-TEST") == date(2030,1,1)

    assert jobs_repository.get_delivered(db_session, "Test Job", "PO-TEST", "Tile") == 25
    assert jobs_repository.get_found_on_site(db_session, "Tile", "Test Job") is None