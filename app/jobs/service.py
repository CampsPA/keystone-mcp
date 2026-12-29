# Business rules - combines what QuickBooks knows (what was ordered, invoices) with what the tracking tables know
# what (what was received, delivered, found), decides the status of each material, 
# raises ResourceNotFound when a job doesn't exist
# The routes and MCP tools both call these functions

from app.jobs import repository
from app.orders import repository as orders_repository
from app.orders import service as orders_service
from app.jobs.schemas import MaterialLine, WarrantyClaimResponse, JobSummary
import logging 
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.core import quickbooks_client
from app.core.exceptions import ResourceNotFound


logger = logging.getLogger("app.jobs.service")


# Define length of warranty for 2 years
WARRANTY_DAYS = 730


# Create a function to get every job from QuickBooks
# a job in quickbooks is a customer inside a customer
def _all_jobs() -> list[dict]:
    customers = quickbooks_client.query("SELECT * FROM Customer MAXRESULTS 1000")

    return [customer for customer in customers if customer.get("Job")]


# Create a function to return the names of all jobs, sorted
def list_job_names() -> list[str]:
    return sorted([job["DisplayName"] for job in _all_jobs()])



# Create a function to find one job by name, if no job found raise ResourceNotFound - 404
def find_job(job_name : str) -> dict:
    for job in _all_jobs():
        if job["DisplayName"].lower() == job_name.lower():
            return job
    logger.info(f"Job {job_name} not found.")
    raise ResourceNotFound("Job", job_name)


# Create a function to return the status of a material order
# four statuts options: not received, at the warehouse, missing on site, complete.
# all arguments are quantities
def material_status_text(ordered : int, received : int, delivered : int, found : int | None, expected_date : date | None) -> str:
    if received < ordered:
        text = f"{ordered - received} not received from supplier"
        if expected_date and expected_date < date.today(): 
            text += f" (expected {expected_date}, late)" 
        return text

    if delivered < received:
        return f"{received - delivered} still at warehouse, not delivered to site"

    if found is not None and found < delivered:
        return f"{delivered - found} missing on site: delivered {delivered}, found {found}"
    return "complete"

# when crearting functions to answer questions you must know where the data is coming from, database or quickbooks -
# if using data from the database use db: Session as a parameter

# database records data for material status, dates, schedule, claims and what happend in a job
# quickbooks holds data for orders, jobs = job name, customer, adddress and orders related to it, invoices no database link 

# Create a function that tracks materials - allows you to get an answer when inquiring about a material
def material_status(db: Session, job_name : str) -> list[MaterialLine]: # returns a list of material lines
    job = find_job(job_name)
    job_name = job["DisplayName"]
    results = []

    for line in orders_service.get_po_lines():
        if line["job_id"] != job["Id"]:
            continue

        # materials received must have a po and a lien describing the material
        received = orders_repository.get_received(db, line["po_number"], line["item_name"])

        # materials delivered also need a po and a description line
        delievered = repository.get_delivered(db, job_name, line["po_number"], line["item_name"])

        # materials found on site only need a material name and description - this was already received to the warehouse so po was already checked
        found = repository.get_found_on_site(db, line["item_name"], job_name)

        # expected date needs a po number to track the material -  warehouse tracks materials for a given project with its po
        expected_date = orders_repository.get_expected_date(db, line["po_number"])

        results.append(MaterialLine(
            po_number= line["po_number"],
            vendor= line["vendor"],
            item= line["item_name"],
            ordered= line["ordered"],
            ordered_date= line["ordered_date"],
            expected_date= expected_date,
            received_at_warehouse= received,
            delivered_to_site= delievered,
            found_on_site= found,
            status= material_status_text(line["ordered"], received, delievered, found, expected_date)
            ))

    return results


# Create a function to track a job - answers questions parteining to a specific job
def job_summary(db: Session, job_name : str) -> JobSummary: # returns one job summary
    # find a job
    job = find_job(job_name)

    # get info related to a job
    job_name = job["DisplayName"]
    address = job.get("ShipAddr", {}) # {} for jobs with no address
    schedule = repository.get_schedule(db, job_name)
    products = sorted({line["item_name"] for line in orders_service.get_po_lines() if line["job_id"] == job["Id"]})
    warranty_until = None
    under_warranty = None

    if schedule and schedule.install_complete:
        warranty_until = schedule.install_complete + timedelta(days=WARRANTY_DAYS)
        under_warranty = date.today() <= warranty_until

    claims = repository.get_warranty_claims(db, job_name)

    return JobSummary(
            job = job_name,
            customer = job.get("ParentRef", {}).get("name", ""),
            address = f"{address.get('Line1', '')}, {address.get('City', '')}, {address.get('CountrySubDivisionCode', '')} {address.get('PostalCode', '')}",  
            status = schedule.status if schedule else None,
            crew = schedule.crew if schedule else None,
            install_start = schedule.install_start if schedule else None,
            install_complete = schedule.install_complete if schedule else None,
            products = products,
            warranty_until = warranty_until,
            under_warranty = under_warranty,
            warranty_claims = [WarrantyClaimResponse.model_validate(claim) for claim in claims]
    )