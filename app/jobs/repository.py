# Read the tracking tables, each function answers one small question :
# "How many boxes were received for this PO line?" and returns an answer
# Only CRUD operations here

# .scalar_one_or_none() returns one object or None
# .scalar_one() returns exaclty one value or object
# .scalars().all() returns a list of objects


import logging 
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import func, select
from app.jobs.model import Delivery, Inspection, Schedule, WarrantyClaim


logger = logging.getLogger("app.jobs.repository")

# Create a function to find the schedule for one job
# look up a job's row in the schedule by job name
def get_schedule(db : Session, job_name : str) -> Schedule | None:
    # here we select the entire Schedule table and look for a job_name
    schedule = db.execute(select(Schedule).where(Schedule.job_name == job_name)).scalar_one_or_none()

    if schedule is None:
        logger.info(f"No schedule was found for job {job_name}.")
        return None
    else:
        logger.info(f"Schedule was foud for job {job_name}.")
    return schedule





# Counts how many items from one PO were delivered to one job name 
def get_delivered(db : Session, job_name : str, po_number : str, item_name : str) -> int:
    items_delivered = db.execute(select(func.coalesce(func.sum(Delivery.qty), 0)).where(Delivery.job_name==job_name, Delivery.po_number == po_number, Delivery.item_name == item_name)).scalar_one()
    
    return items_delivered



# Counts how many units from an item were found on site in the most recent inspection, None if no items found
# item_name, job_name
def get_found_on_site(db : Session, item_name : str, job_name : str) -> int | None:
    item_found_on_site = db.execute(select(Inspection.qty_found).where(Inspection.item_name == item_name, Inspection.job_name == job_name).order_by(Inspection.inspected_date.desc()).limit(1)).scalar_one_or_none()

    return item_found_on_site



# Lists all warranty claims for one job, from oldest to newest - here we are reurning a list of claims
def get_warranty_claims(db : Session, job_name : str) -> list[WarrantyClaim]:
    warranty_claims_list = db.execute(select(WarrantyClaim).where(WarrantyClaim.job_name == job_name).order_by(WarrantyClaim.opened_date)).scalars().all()

    return warranty_claims_list