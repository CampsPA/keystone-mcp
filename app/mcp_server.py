# Allows Claude to access the data i QuickBooks so that the user may ask specific questions without
# having to open QuickBooks and dig through.
# It gives Claude tools, a job list as a resource and a weekly report as a prompt

import logging
import anyio
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.prompts import base
#
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field
from app.config import settings
from app.database import SessionLocal
from app.jobs import service as jobs_service
from app.orders import service as orders_service
from app.invoices import service as invoices_service
from app.jobs.schemas import JobSummary, MaterialLine
from app.orders.schemas import OpenOrder
from app.invoices.schemas import UnpaidInvoice

logger = logging.getLogger("app.mcp_server")

security = TransportSecuritySettings(
    allowed_hosts=settings.mcp_allowed_hosts.split(","),
    allowed_origins=[
        "http://127.0.0.1:*",
        "http://localhost:*",
        "https://claude.ai"])

mcp = FastMCP(settings.app_name, 
              stateless_http=settings.mcp_stateless,
            json_response= settings.mcp_stateless, 
            streamable_http_path="/mcp", 
            transport_security=security)




# Create a session helper function to give any service function a fresh database session and close
# it afterwards

def _run_with_db(function, *args):
    db = SessionLocal()
    try:
        return function(db, *args)
    finally:
        db.close()


# Create a tool to get material status
@mcp.tool(
    name = "get_material_status",
    description = ("For one Keystone Floor Works job, trace every ordered material: purchase order,supplier, quantity ordered, received at the warehouse, "
    "delivered to the job site, found on site at inspection, and where any shortage happened."),
)
# Here context : Context is filled by FastMCP, context.info() sends a log line to the client while the tool runs (stateful mode only)
async def get_material_status(context: Context, job_name: str = Field(description="The job name, for example Smith Residence")) -> list[MaterialLine]:
    await context.info(f"Tracing materials for {job_name}")
    return _run_with_db(jobs_service.material_status, job_name) # this function reads the database


# Create a tool to check open orders
@mcp.tool(
    name = "get_open_orders",
    description  = "List Keystone Floor Works purchase order lines not fully received from the supplier, " 
    "with job, expected date, and whether they are late."
)

async def get_open_orders() -> list[OpenOrder]:
    return _run_with_db(orders_service.open_orders) # this function reads the database


# Create a tool to check status of invoices
@mcp.tool(
    name = "get_unpaid_invoices",
    description = "List Keystone Floor Works customer invoices with money still owed, with balance, " 
    "due date, and days overdue, most overdue first."
)

async def get_unpaid_invoices() -> list[UnpaidInvoice]:
    return invoices_service.unpaid_invoices() # this service funtion only reads quockbooks (not database accesss needed)


# Create a tool to get a summary for a specific job
@mcp.tool(
    name = "get_job_summary",
    description = "Summary of one Keystone Floor Works job: customer, address, status, crew, install dates, " 
    "products used, warranty end date, and warranty claims"
)

async def get_job_summary(job_name : str = Field(description="The job name, for example Rivera Condo")) -> JobSummary:
    return _run_with_db(jobs_service.job_summary, job_name)


# Create a resource the user can attach to the conversation (this is the job list)
@mcp.resource(
    "jobs://all",
    mime_type="application/json"
)

async def list_jobs() -> list[str]:
    return await anyio.to_thread.run_sync(jobs_service.list_job_names)

# Create a prompt -> a ready-made request the user picks from a menu
# it asks Claude to use the tools to write a weekly report
@mcp.prompt(
    name = "monday_report",
    description= "Weekly operations and finance report for Keystone Floor Works."
)

# Here base is the module that holds the message classes for MCP prompots
# base.Message is one message inn the conversation
# a request dent by the user is made in the form UserMessage
# a AssistantMessage is a message create by the user to dictate how Claude should sen a response (the format)
async def monday_report() -> list[base.Message]: 
    prompt = """
    Using the available tools, write this week's report for Keystone Floor Works:
    1- Lsate or short purchase orders, with supplier and job, in a table.
    2- For each job with an open order, any material shortage and where it happened.
    3- Unpaid invoices over 30 days, with balance and days overdue.
    4- Three actions for this week, in plain language.
    """

    return [base.UserMessage(prompt)]