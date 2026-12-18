# Connect a remote MCP server

How to add a remote MCP server, such as MemorySync, to Claude Desktop and Cursor.

## Claude Desktop

`claude_desktop_config.json` only starts local programs (`command` and `args`). A `"url"` entry in it doesn't work. Use [`mcp-remote`](https://www.npmjs.com/package/mcp-remote), a local program that forwards to the remote server.

The file is at:

- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "memorysync": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://mcp.memorysync.io/mcp"]
    }
  }
}
```

Quit Claude Desktop completely and open it again. Your browser opens once so you can sign in to MemorySync.

For a server that takes a token instead of a sign-in, add a header:

```json
"args": ["-y", "mcp-remote", "https://api.example.com/mcp", "--header", "Authorization: Bearer YOUR_API_TOKEN"]
```

## Cursor

Cursor connects to remote servers directly. Put this in `.cursor/mcp.json` for one project, or in `~/.cursor/mcp.json` for all of them:

```json
{
  "mcpServers": {
    "memorysync": {
      "url": "https://mcp.memorysync.io/mcp"
    },
    "your-server": {
      "url": "https://api.example.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_API_TOKEN" }
    }
  }
}
```

If Cursor can't connect to a server this way, the `mcp-remote` entry above works in Cursor too.

For other clients, see [Connect another client](https://docs.memorysync.io/mcp/install).
