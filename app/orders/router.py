# This file turns each service function into a web address
# # A route receives the request - hands it to the service - returns the answer
# It never decides anything and never catches errors

# Only the routes for which the function in service.py reads the database get the parameter 'db' 
# Each prefix is created later in main.py


from fastapi import Depends, APIRouter
from app.orders.schemas import OpenOrder
from sqlalchemy.orm import Session
from app.database import get_db
import logging
from app.orders import service


# Get a logger instance
logger = logging.getLogger("app.orders.router")

# Instanciate a router
router = APIRouter(tags=['Orders'])



# Create route to list all open orders
@router.get("/open", response_model= list[OpenOrder])
def open_orders(db: Session = Depends(get_db)):
    return service.open_orders(db)

