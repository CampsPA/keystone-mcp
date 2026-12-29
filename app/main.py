# This is the app itself, it joins all the pieces together
# sets up logging
# starts the MCP server when the app starts
# turns exceptions into HTTP answers
# adds each feature's routes under its own prefix
# matches the MCP server at /mcp
# this is the file uvicorn runs

# Run app: uvicorn app.main:app --reload 

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from starlette.responses import JSONResponse
from app.core.exceptions import ExternalServiceError, ResourceNotFound
from app.core.logging import setup_logging
from app.jobs.router import router as jobs_router
from app.orders.router import router as orders_router
from app.invoices.router import router as invoices_router
from app.mcp_server import mcp

# Import all models for relationships
from app.jobs.model import Schedule, Delivery, Inspection, WarrantyClaim
from app.orders.model import PoTracking, Receipt


# Call the logging setup function *before* initializing the FastAPI app or getting other loggers
setup_logging()

# Get logger instance 
# app.main is a child of app so it inherits everything automatically
logger = logging.getLogger("app.main")

# Initialize the MCP server as a web app
mcp_app = mcp.streamable_http_app()


# Create the lifespan function - an asynchronous context manager used to run startup logic before the application begins accepting requests
# and shutdown logic after it finishes hadling them 
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Keystone starting up")
    async with mcp.session_manager.run():
        yield
    logger.info("Keystone shutting down.")



# Initialize the App
app = FastAPI(
    title="Keystone Floor Works",
    description="Allow the LLM to connect to QuickBooks to answer project specific questions ",
    version="0.1.0",
    lifespan=lifespan
)


# Create a home route - this is the page that shows when someone opens the http address
@app.get("/")
def root():
    return {"message" : "Keystone Floor Works MCP"}


# Register custom exception handlers - FastAPI calls these two functions whenever an exception scapes any route
# each turns the doamin ecexeptins into an HTTP answer with status code and the exception's message.

# Create an exception handler for a resouce that was not found
@app.exception_handler(ResourceNotFound)
async def resource_not_found(request: Request, exc: ResourceNotFound):
    return JSONResponse(status_code= 404, content= {"detail" : exc.message })

# Create an exception handler for an external service error
@app.exception_handler(ExternalServiceError)
async def external_service_error(request: Request, exc: ExternalServiceError):
    return JSONResponse(status_code= 502, content= {"detail" : exc.message })


# Register routes
app.include_router(jobs_router, prefix="/jobs")
logger.info("Jobs router successfully registered")

app.include_router(orders_router, prefix="/orders")
logger.info("Orders router successfully registered")

app.include_router(invoices_router, prefix="/invoices")
logger.info("Invoices router successfully registered")


app.mount("/mcp", mcp_app)


