# This file checks the MCP server as Claude sees it, with no HTTP:
# the four tools names are exactly right, and a tool returns the right answers
# a wrong tool name or two tools with the same name is invisible in Python but breaks Claude

from datetime import date, timedelta
from app.core import quickbooks_client
from app.mcp_server import mcp

# Test 1 - create a test that checks if the server offers exactly four tools, with their exact names
async def test_tool_names():
    tools = await mcp.list_tools()
    assert [tool.name for tool in tools] == ["get_material_status", "get_open_orders", "get_unpaid_invoices", "get_job_summary"]

# Test 2 - Create a test that checks that calling get_unpaid_invoices by name returns the invoice's answer
# This tests fakes QuickBooks so no database involved
async def test_unpaid_invoices_tool(monkeypatch):
    due = (date.today() - timedelta(days=10)).isoformat() # .isoformat() converts the dare into (year-month-day) format
    def fake_query(statement):
        return [{"DocNumber": "INV-1", "CustomerRef" : {"name": "Test Job"}, "TotalAmt": 100, "Balance": 40, "DueDate": due}] 

    monkeypatch.setattr(quickbooks_client, "query", fake_query)
    content, structure = await mcp.call_tool("get_unpaid_invoices", {})
    # here mcp.call_toll() gives back the answer as text for Claude (content), and the same answer as data (structure), so
    # this line testes both
    assert structure["result"][0]["invoice_number"] == "INV-1" # the result stores at tool's list abswer insid the key ["result"],[0]
    assert structure["result"][0]["days_overdue"] == 10. # asserts the invpice is 10 days late