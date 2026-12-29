"""Load the tracking database (PostgreSQL) with the warehouse, delivery,
inspection, schedule, and warranty records that QuickBooks doesn't hold.

Run from the project folder, AFTER load_quickbooks, with PostgreSQL running:
    uv run python -m seed.load_tracking_db

The tables must exist first: run `alembic upgrade head` once.
Running it again deletes the old rows and loads them again.
"""

import json
import os
from datetime import date, timedelta

from sqlalchemy import delete, func, select

from app.database import SessionLocal
from app.jobs.model import Delivery, Inspection, Schedule, WarrantyClaim
from app.orders.model import PoTracking, Receipt

COMPANY_FILE = "data/company.json"
PO_NUMBERS_FILE = "data/po_numbers.json"
MODELS = [Schedule, PoTracking, Receipt, Delivery, Inspection, WarrantyClaim]


def day(offset: int | None) -> date | None:
    if offset is None:
        return None
    return date.today() + timedelta(days=offset)


def main() -> None:
    with open(COMPANY_FILE) as file:
        company = json.load(file)
    po_numbers = {}
    if os.path.exists(PO_NUMBERS_FILE):
        with open(PO_NUMBERS_FILE) as file:
            po_numbers = json.load(file)

    def po(ref: str) -> str:
        return po_numbers.get(ref, ref)

    tracking = company["tracking"]


    rows = []
    rows += [Schedule(job_name=s["job"], status=s["status"], install_start=day(s["install_start_day"]),
                      install_complete=day(s["install_complete_day"]), crew=s["crew"])
             for s in tracking["schedule"]]
    rows += [PoTracking(po_number=po(p["ref"]), expected_date=day(p["expected_day"]))
             for p in company["purchase_orders"]]
    rows += [Receipt(po_number=po(r["po"]), item_name=r["item"], qty=r["qty"],
                     received_date=day(r["day"]), received_by=r["received_by"])
             for r in tracking["receipts"]]
    rows += [Delivery(job_name=d["job"], po_number=po(d["po"]), item_name=d["item"], qty=d["qty"],
                      delivered_date=day(d["day"]), ticket=d["ticket"])
             for d in tracking["deliveries"]]
    rows += [Inspection(job_name=i["job"], item_name=i["item"], qty_found=i["qty_found"],
                        inspected_date=day(i["day"]), notes=i["notes"])
             for i in tracking["inspections"]]
    rows += [WarrantyClaim(job_name=w["job"], opened_date=day(w["opened_day"]), issue=w["issue"],
                           cause=w["cause"], status=w["status"])
             for w in tracking["warranty_claims"]]

    with SessionLocal() as session:
        # Children first, so no row is left pointing to a deleted parent
        for model in reversed(MODELS):
            session.execute(delete(model))
        session.add_all(rows)
        session.commit()
        for model in MODELS:
            count = session.scalar(select(func.count()).select_from(model))
            print(f"{model.__tablename__}: {count} rows")

    print("\nDone. The tracking tables are loaded in PostgreSQL.")


if __name__ == "__main__":
    main()
