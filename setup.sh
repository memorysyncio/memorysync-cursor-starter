#!/usr/bin/env bash
# Connect this project to MemorySync: write .cursor/mcp.json if it is missing,
# then check that the MemorySync docs server answers.

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

if [[ -f .cursor/mcp.json ]]; then
    echo "Found .cursor/mcp.json, leaving it as it is."
else
    mkdir -p .cursor
    cat << 'EOF' > .cursor/mcp.json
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
EOF
    echo "Created .cursor/mcp.json."
fi

status=$(curl -s -o /dev/null -w '%{http_code}' -X POST https://docs.memorysync.io/mcp \
    -H "Content-Type: application/json" \
    -H "Accept: application/json, text/event-stream" \
    -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}') || true
if [[ "$status" == 200 ]]; then
    echo "The MemorySync docs server answers."
else
    echo "Warning: no answer from docs.memorysync.io (HTTP ${status:-none}). Check your internet connection." >&2
fi

cat << 'EOF'

Next:
  1. Open this folder in Cursor.
  2. Sign in to the memorysync server when Cursor asks.
  3. In the agent chat, ask: "Search the MemorySync docs and show me how to add a memory in Python."
EOF
