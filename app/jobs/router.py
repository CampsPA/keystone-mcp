# This file turns each service function into a web address
# # A route receives the request - hands it to the service - returns the answer
# It never decides anything and never catches errors

# Only the routes for which the function in service.py reads the database get the parameter 'db' 
# Each prefix is created later in main.py


from fastapi import Depends, APIRouter
from app.jobs.schemas import JobSummary, MaterialLine
from sqlalchemy.orm import Session
from app.database import get_db
import logging
from app.jobs import service


# Get a logger instance
logger = logging.getLogger("app.jobs.router")

# Instanciate a router
router = APIRouter(tags=['Jobs'])


# Create a route to list all the jobs
@router.get("/", response_model=list[str])
def list_jobs():
    return service.list_job_names()


# Create a route to list the status of the materials for each job
@router.get("/{job_name}/materials", response_model=list[MaterialLine])
def material_status(job_name : str, db: Session = Depends(get_db)):
    return service.material_status(db, job_name)


# Create a route to lit the summary for ach job
@router.get("/{job_name}", response_model=JobSummary)
def job_summary(job_name: str, db: Session = Depends(get_db)):
    return service.job_summary(db, job_name)



