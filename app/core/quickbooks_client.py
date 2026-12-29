# This is the only file that talks with Quickbooks
# Keeps login current, turns failures into ExternalServiceError


import logging
import time
import httpx
from app.config import settings
from app.core.exceptions import ExternalServiceError
from app.core.model import QbToken
from app.database import SessionLocal


logger = logging.getLogger("app.core.quickbooks_client")

MINOR_VERSION = "75" # intuit's API version

# This is a dictionary that stores the access token and the time  it lasts
_token_cache = {"access_token" : "" , "expires_at": 0.0} # The _ marks this a private to this file


# Create a funtion thet calls intuit - establishes a means of communication between the user and Intuit
# This functions call nothing, the other function in the file are reponsible to make a specifi request, either GET or POST
# method here allows any function tha calls send() to pass any string  - ex: "GET", "POST","PUT"
# kwargs allows the functions that call send() to send any argument it needs, if a function needs to send "params" it can
# without it having to be explicitly defined in send()
def _send(method: str, url: str, **kwargs) -> httpx.Response:
    try:
        response = httpx.request(method, url, timeout=30, **kwargs) # this sends the request along with the arguments
    except httpx.HTTPError as error:
        logger.error(f"QuickBooks could not be reached: {error}")
        raise ExternalServiceError("QuickBooks", "connection failure")
    if response.is_error:
        logger.error(f"Quickbooks error {response.status_code}: {response.text}")
        raise ExternalServiceError("QuickBooks", f"HTTP status {response.status_code}")
    return response # the response here returs an answer with the method, url and any other argument sent by the caller


# Create a function to find the refresh token the app should use and returns it as text
# reads row 1 of  qb_tokens, the newest token. If it does not find it , it reads from .env
def _load_refresh_token() -> str:
    db = SessionLocal()
    try:
        saved = db.get(QbToken, 1)
        if saved:
            return saved.refresh_token
        return settings.qb_refresh_token
    finally:
        db.close()
    

# Create a function to save the refresh token
def _save_refresh_token(refresh_token: str) -> None: # The None here indicates this function does not return anything
    db = SessionLocal()
    try:
        db.merge(QbToken(id = 1, refresh_token = refresh_token))
        db.commit()
    finally:
        db.close()

# Create a function that hands out the access token to every funtion that requests it,
# if the current still valid it uses from memory, otherwize it request from Intuit and saves it
# this access token only lasts one hour
def get_access_token() -> str:
    if time.time() < _token_cache["expires_at"]: 
        return _token_cache["access_token"]


    # Response takes the argumens from send() while data and headers are required by Intuit (see docummentation)
    response = _send("POST", settings.qb_token_url, auth=(settings.qb_client_id, settings.qb_client_secret), 
                 data={"grant_type":"refresh_token", "refresh_token":_load_refresh_token()}, 
                 headers={"Accept" : "application/json"})

    # turn Intuit's response into a dictionary
    tokens = response.json()
    # Save the new refresh token by calling _save_refresh_token()
    _save_refresh_token(tokens["refresh_token"])
    # Put the new access token into the notepad -> the variable holding the access code (_token_cache)
    _token_cache["access_token"] = tokens["access_token"]
    # Put the new expiry time into the notepad
    _token_cache["expires_at"] = time.time() + tokens["expires_in"] - 60

    logger.info("QuickBooks access token refreshed.")

    return _token_cache["access_token"]


# Create a helper function to build the full address of the company in QuickBooks
def _company_url(path : str) -> str:
    return f"{settings.qb_base_url}/v3/company/{settings.qb_realm_id}/{path}"


# Create a helper function to add the access token to every request, return it as a dictionary
def _headers() -> dict:
    return {"Authorization": f"Bearer {get_access_token()}",  "Accept": "application/json"}


# Create a function that sends a question to QuickBooks , like a query and returns the record it found
# QuickBooks answers it with a dictionary, the records are the only value that is a list
# here question is a variable that holds the question or query you are sending to QuickBooks
def query(question: str) -> list[dict]:
    response = _send("GET", _company_url("query"), params={"query": question, "minorversion": MINOR_VERSION}, headers=_headers())

    # to obtain "QueryResponse" which is the format QB responds print this nad return the empty dict,
    # the after you see QN's response you can call response.json() with get(), pass the "QueryResponse" to it and store it 
    # in and epmty dictionary and save all that as results.
    #print(response.json())

    results = response.json().get("QueryResponse", {})

    for value in results.values():
        if isinstance(value, list):
            return value

    return []


# Create a function to add a new record to QuickBooks and returs the record that was created as a dictionary
def create(entity : str, body : dict) -> dict:
    response = _send("POST", _company_url(entity.lower()), params={"minorversion": MINOR_VERSION}, headers=_headers(), json=body)
    return response.json()[entity]









