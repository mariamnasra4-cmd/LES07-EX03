"""Run the Gmail and Calendar MCP tools over stdio."""

from mcp.server.fastmcp import FastMCP

from calendar_tools import create_event, find_free_slots, list_events
from gmail_tools import create_draft, read_email, search_emails

mcp = FastMCP("gmail-calendar")
for tool in (search_emails, read_email, create_draft, list_events, find_free_slots, create_event):
    mcp.add_tool(tool)

if __name__ == "__main__":
    mcp.run(transport="stdio")
