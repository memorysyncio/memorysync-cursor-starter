"""The smallest MCP client: one JSON-RPC call over HTTP, standard library only.

    python examples/minimal_mcp_client.py "add a memory in Python"

It searches the public MemorySync docs server, which needs no account. The memory
server at https://mcp.memorysync.io/mcp answers the same kind of call when you add
an X-API-Key header.
"""

import json
import sys
import urllib.request

ENDPOINT = "https://docs.memorysync.io/mcp"


def call_tool(name: str, arguments: dict) -> dict:
    request = urllib.request.Request(
        ENDPOINT,
        data=json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "memorysync-cursor-starter",
        },
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        message = json.load(response)
    return json.loads(message["result"]["content"][0]["text"])


query = " ".join(sys.argv[1:]) or "add a memory in Python"
for page in call_tool("search_docs", {"query": query, "limit": 3})["results"]:
    print(f"{page['title']}\n  {page['url']}")
