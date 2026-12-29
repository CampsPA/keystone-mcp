# This file is a small MCP Client, similar to Claude: 
# It connects to the server over HTTP, does the handshake (initiate the connection between
# server and client) 
# lists the tools the server provides, calls one tool and prints the answer
# prints any log line the server sends while the tool runs

import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.types import LoggingMessageNotificationParams

URL = "http://localhost:8000/mcp/"

# Create a callback function - this function is called whenever the server sends a log message
async def logging_callback(params: LoggingMessageNotificationParams):
    print("LOG", params.data)


# Create the main function - this function opens the connection, opens an MCP session on this connection and communicates with the server
async def main() -> None:
    async with streamable_http_client(URL) as (read, write, _):
        async with ClientSession(read, write, logging_callback=logging_callback) as session:
            # create the handshake
            await session.initialize()
            # list the available tools
            tools = await session.list_tools()
            print("Tools:", [tool.name for tool in tools.tools])
            # call the tool to get the material status specifically and store in a variable
            result = await session.call_tool("get_material_status", {"job_name": "Smith Residence"})
            # Print the first line 
            print("Result:", result.content[0].text)



if __name__ == "__main__":
    asyncio.run(main())