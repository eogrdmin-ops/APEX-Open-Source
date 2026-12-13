"""Integration test against the official MCP Python SDK (no model or API key)."""
import asyncio
import json
import sys
import tempfile
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def smoke():
    root=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        server=StdioServerParameters(command=sys.executable,args=[str(root/"mcp_server.py"),"--db",str(Path(tmp)/"ledger.db")])
        async with stdio_client(server) as (read,write):
            async with ClientSession(read,write) as client:
                await client.initialize()
                tools=await client.list_tools()
                assert {t.name for t in tools.tools}=={"propose_task","get_receipt"}
                result=await client.call_tool("propose_task",{"task_id":"smoke","description":"Synthetic interoperability check"})
                assert not result.isError
                assert json.loads(result.content[0].text)["status"]=="pending"
                result=await client.call_tool("get_receipt",{"task_id":"smoke"})
                assert not result.isError
                assert json.loads(result.content[0].text)["state"]=="pending"
                print("PASS: SDK initialization, tool discovery, proposal, receipt; no approval or execution tool")

if __name__=="__main__":
    asyncio.run(asyncio.wait_for(smoke(),timeout=30))
