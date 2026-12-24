<p align="center">
  <a href="https://memorysync.io">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/memorysyncio/.github/main/assets/logo-mark-white.png">
      <img src="https://raw.githubusercontent.com/memorysyncio/.github/main/assets/logo-mark-black.png" alt="MemorySync" height="44">
    </picture>
  </a>
</p>

<h1 align="center">MemorySync starter for Cursor</h1>

<p align="center"><b>A Cursor template with long-term project memory and live docs over MCP.</b></p>

<p align="center">
  <a href="https://github.com/memorysyncio/memorysync-cursor-starter/tags"><img src="https://img.shields.io/github/v/tag/memorysyncio/memorysync-cursor-starter?label=version&color=black" alt="Version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/memorysyncio/memorysync-cursor-starter?color=black" alt="License"></a>
  <a href="https://glama.ai/mcp/servers/memorysyncio/memorysync-cursor-starter"><img src="https://glama.ai/mcp/servers/memorysyncio/memorysync-cursor-starter/badges/score.svg" alt="memorysyncio/memorysync-cursor-starter MCP server"></a>
</p>

<p align="center">
  <a href="https://docs.memorysync.io/guides/cursor">Documentation</a> ·
  <a href="https://memorysync.io">Website</a> ·
  <a href="https://x.com/memorysyncio">X</a>
</p>

Open this template in Cursor and your agent keeps the project's decisions, conventions and fixes from one chat to the next. It connects Cursor to two MCP servers: MemorySync for memory, and the MemorySync docs for current API reference.

MemorySync's memory engine runs as a managed service. This repository is the open-source Cursor starter for it.

## Install

```bash
git clone https://github.com/memorysyncio/memorysync-cursor-starter.git my-project
```

Open `my-project` in Cursor. The two servers from [`.cursor/mcp.json`](.cursor/mcp.json) appear under **Customize** in the sidebar:

| Server | Sign-in | What your agent gets |
| --- | --- | --- |
| `memorysync` | Your MemorySync account ([create one free](https://app.memorysync.io/register)) | [15 tools](https://docs.memorysync.io/mcp/tools) to save, search and manage memories |
| `memorysync-docs` | None | Tools to search and read the MemorySync docs |

Already have a project? Copy the `.cursor` folder into its root instead.

## Try it

Send these in the agent chat, and approve the tool calls when Cursor asks:

1. `Search the MemorySync docs and show me how to add a memory in Python.` This one works without an account.
2. `Save to MemorySync: this project uses PostgreSQL 16, and every API date is ISO 8601 in UTC.`
3. Then open a new chat: `Check MemorySync: which database does this project use, and how do we format dates?`

The new chat never saw your earlier message. It answers from memory.

## One memory per project

Signing in saves to your workspace's default project. To give a codebase its own memory, create an API key in the [dashboard](https://app.memorysync.io/dashboard) with that project selected, set it as `MEMORYSYNC_API_KEY` in your environment, and add it to `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "memorysync": {
      "url": "https://mcp.memorysync.io/mcp",
      "headers": { "X-API-Key": "${env:MEMORYSYNC_API_KEY}" }
    },
    "memorysync-docs": {
      "url": "https://docs.memorysync.io/mcp"
    }
  }
}
```

Want every prompt captured without asking? The [MemorySync plugin for Cursor](https://github.com/memorysyncio/memorysync-plugins#cursor) adds hooks for automatic capture and recall at session start.

## What's included

| File | What it does |
| --- | --- |
| [`.cursor/mcp.json`](.cursor/mcp.json) | Connects Cursor to the two servers above. |
| [`.cursor/rules/memorysync.mdc`](.cursor/rules/memorysync.mdc) | Agent instructions: recall past decisions before a task, ask before saving, keep secrets out of memory. [`.cursorrules`](.cursorrules) has the same text for older versions of Cursor. |
| [`setup.sh`](setup.sh), [`setup.ps1`](setup.ps1) | Write `.cursor/mcp.json` again if it is missing, and check the connection. |
| [`examples/`](examples) | Short scripts for the Python SDK, LangChain, LlamaIndex, TypeScript and a bare MCP call over HTTP. |
| [`tools/`](tools) | `inspect_memory` for macOS, Linux and Windows. Search your memories from the terminal. |
| [`server.py`](server.py) | A local MCP server over stdio, for clients that can't connect to a URL. |
| [`Dockerfile`](Dockerfile) | The same local server in a container. |
| [`docs/REMOTE_MCP_GUIDE.md`](docs/REMOTE_MCP_GUIDE.md) | How to connect remote MCP servers from Claude Desktop and Cursor. |

## Local server

`server.py` needs Python 3.10 or newer and no packages. Point your MCP client at it:

```json
{
  "mcpServers": {
    "memorysync": {
      "command": "python3",
      "args": ["/path/to/memorysync-cursor-starter/server.py"],
      "env": {
        "MEMORYSYNC_API_KEY": "ms_...",
        "MEMORYSYNC_USER_ID": "your-user-id"
      }
    }
  }
}
```

| Variable | Default | Description |
| --- | --- | --- |
| `MEMORYSYNC_API_KEY` | none | Required for the memory tools. Create it with a project selected in the dashboard, or get an evaluation key without an account at [memorysync.io/try](https://memorysync.io/try). |
| `MEMORYSYNC_USER_ID` | `default-user` | The end user whose memories are saved and searched. Give each person their own ID. |
| `MEMORYSYNC_API_URL` | `https://api.memorysync.io` | API base URL. |

It has seven tools: `memorysync_search`, `memorysync_add`, `memorysync_get`, `memorysync_related`, `memorysync_decisions`, `memorysync_forget` and `memorysync_read_docs`. `memorysync_forget` shows what it would delete first, and deletes only when `dry_run` is `false`.

## Documentation and support

- Docs: [Cursor guide](https://docs.memorysync.io/guides/cursor), [hosted MCP tools](https://docs.memorysync.io/mcp/tools), [connect another client](https://docs.memorysync.io/mcp/install)
- Bugs and requests: [GitHub issues](https://github.com/memorysyncio/memorysync-cursor-starter/issues)
- Email: [rafay@memorysync.io](mailto:rafay@memorysync.io)

## Contributing

Issues and pull requests are welcome. See the [contributing guide](https://github.com/memorysyncio/.github/blob/main/CONTRIBUTING.md).

## License

[MIT](LICENSE)
