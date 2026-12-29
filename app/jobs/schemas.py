# This file defines the shape of an answer the app gives, which fields and what type each field is
# REST routes and MCP both return these so a person on the browser and Claude gets the same structure
# It also convert values so Quickbook's text dates become real dates

from datetime import date
from pydantic import BaseModel, ConfigDict

# Data coming in to the API (provided by the user)
# For each item in the schema, items that must exist : define the datatype, for items that 
# can be missing : datatype | None
# The None datatype idicates that the fierld is empty


# One ordered material for a job, traced from order to jobsite
class MaterialLine(BaseModel):
    po_number : str
    vendor : str
    item : str
    ordered : int
    ordered_date : date
    expected_date : date | None # an expected date may or may not exist
    received_at_warehouse : int
    delivered_to_site : int
    found_on_site : int | None # an inspection may or may not have been conducted so there coud be no material count
    status : str








# A warranty claim, read straight from a WarrantyClaim database object
class WarrantyClaimResponse(BaseModel):
    opened_date : date
    issue : str
    cause : str | None # a cause or reason for the claim may or may not heve been recorder yet
    status : str

    model_config = ConfigDict(from_attributes=True) 
        # lets a schema read an object's attributes, ex:
        # read an issue from a claim -> claim.issue


class JobSummary(BaseModel):
    job : str
    customer : str
    address : str
    status : str | None
    crew : str | None
    install_start : date | None
    install_complete : date | None
    products : list[str]
    warranty_until : date | None
    under_warranty : bool | None
    warranty_claims : list[WarrantyClaimResponse]


    



