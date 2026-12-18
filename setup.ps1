# Connect this project to MemorySync: write .cursor\mcp.json if it is missing,
# then check that the MemorySync docs server answers.

$ErrorActionPreference = "Stop"

$config = Join-Path $PSScriptRoot ".cursor\mcp.json"
if (Test-Path $config) {
    Write-Host "Found .cursor\mcp.json, leaving it as it is."
} else {
    New-Item -ItemType Directory -Force (Split-Path $config) | Out-Null
    $json = @"
{
  "mcpServers": {
    "memorysync": {
      "url": "https://mcp.memorysync.io/mcp"
    },
    "memorysync-docs": {
      "url": "https://docs.memorysync.io/mcp"
    }
  }
}
"@
    # WriteAllText leaves out the byte order mark that Windows PowerShell's
    # Set-Content adds and some JSON parsers refuse.
    [IO.File]::WriteAllText($config, $json)
    Write-Host "Created .cursor\mcp.json."
}

$request = @{
    Uri             = "https://docs.memorysync.io/mcp"
    Method          = "Post"
    ContentType     = "application/json"
    Headers         = @{ Accept = "application/json, text/event-stream" }
    Body            = '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
    TimeoutSec      = 15
    UseBasicParsing = $true
}
try {
    Invoke-WebRequest @request | Out-Null
    Write-Host "The MemorySync docs server answers."
} catch {
    Write-Warning "No answer from docs.memorysync.io: $($_.Exception.Message)"
}

Write-Host @"

Next:
  1. Open this folder in Cursor.
  2. Sign in to the memorysync server when Cursor asks.
  3. In the agent chat, ask: "Search the MemorySync docs and show me how to add a memory in Python."
"@
