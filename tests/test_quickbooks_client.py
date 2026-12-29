# this file tests the client's three promisses without calling Intuit
# No answer becomes ExternalServiceError
# An error answer becomes ExternalServiceError
# query returns the list inside QuickBooks answer
# We use a fake QuickBooks account since as test fails if the network is down or the token is expeired, 
# which has nothing to do with code
# A fake answer allows for the code to be tested

import httpx
import pytest
from app.core import quickbooks_client
from app.core.exceptions import ExternalServiceError

# Create a test for connection failure
def test_send_connection_failure_raises(monkeypatch):
    def fake_request(*args, **kwargs):
        raise httpx.ConnectError("network down")

    monkeypatch.setattr(httpx, "request", fake_request)
    with pytest.raises(ExternalServiceError):
        quickbooks_client._send("GET", "http://test")


# Create a test for status error
def test_send_error_status_raises(monkeypatch):
    def fake_request(method, url, **kwargs):
        return httpx.Response(500, text = "staus error", request = httpx.Request(method, url))

    monkeypatch.setattr(httpx, "request", fake_request)
    with pytest.raises(ExternalServiceError):
            quickbooks_client._send("GET", "http://test")


# Create a test that checks query unwraps QuickBooks' answer and returns only the list of records
def test_query_returns_the_list(monkeypatch):
     def fake_send(method, url, **kwargs):
        return httpx.Response(200, json={"QueryResponse": {"Vendor": [{"Id": "1"}], "startPosition": 1}})

     monkeypatch.setattr(quickbooks_client,"_send", fake_send)
     monkeypatch.setattr(quickbooks_client,"_headers", lambda: {})
     assert quickbooks_client.query("SELECT * FROM Vendor") == [{"Id": "1"}]
     
            

