#!/usr/bin/env python3
"""
MemorySync Model Context Protocol (MCP) Server
Standard stdio JSON-RPC 2.0 server implementation for Cursor, Claude Desktop, and AI agents.

Specification: Model Context Protocol (MCP) 2024-11-05
"""

import sys
import json
import os
import urllib.error
import urllib.parse
import urllib.request

SERVER_NAME = "memorysync-cursor-starter"
SERVER_VERSION = "1.1.1"
PROTOCOL_VERSION = "2024-11-05"

DEFAULT_DOCS_ENDPOINT = os.environ.get("MEMORYSYNC_DOCS_MCP_URL", "https://docs.memorysync.io/mcp")
DEFAULT_API_ENDPOINT = os.environ.get("MEMORYSYNC_API_URL", "https://api.memorysync.io")

# Tool definitions are what an LLM reads before deciding which tool to call, and
# what Glama's Tool Definition Quality Score grades. Two rules apply here:
#
#   1. Every description states when to use the tool AND when not to. The failure
#      mode these definitions guard against is a model confusing
#      `memorysync_search` (the user's own saved project facts) with
#      `memorysync_read_docs` (MemorySync's public product documentation). Both
#      "retrieve information", so each one names the other as the alternative.
#   2. Descriptions describe behaviour, not marketing. Latency figures do not
#      help a model choose a tool, so they belong in the docs, not here.
TOOLS = [
    {
        "name": "memorysync_search",
        "title": "Search saved project memories",
        "description": (
            "Retrieve facts previously saved about THIS project and user: architectural "
            "decisions, naming conventions, pinned dependency versions, and stated "
            "preferences. Call this before answering questions about how the project is "
            "built, and before re-asking the user something they may have already told "
            "you. Returns ranked matches with an id and a relevance score. "
            "This searches the user's own stored memories only - to look up how "
            "MemorySync itself works, use memorysync_read_docs instead."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "Natural language description of the fact you are looking for, for "
                        "example 'which ORM does this project use' or 'deployment target'. "
                        "Phrase it as the topic you need, not as a question to the user. "
                        "Matching is semantic, so exact wording from the original memory is "
                        "not required. An empty or single-word query returns weak matches; "
                        "prefer a short phrase."
                    ),
                    "minLength": 1,
                    "examples": ["which ORM does this project use", "API error handling convention"]
                },
                "k": {
                    "type": "integer",
                    "description": (
                        "Maximum number of memories to return. Defaults to 5 if omitted. "
                        "Ranked results degrade after the top few, so raise this only when "
                        "surveying everything known about an area rather than answering one "
                        "question."
                    ),
                    "default": 5,
                    "minimum": 1,
                    "maximum": 50
                }
            },
            "required": ["query"],
            "additionalProperties": False
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "count": {"type": "integer", "description": "Number of memories returned."},
                "results": {
                    "type": "array",
                    "description": "Matching memories, most relevant first.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string", "description": "Memory id, usable with memorysync_get and memorysync_forget."},
                            "text": {"type": "string", "description": "The stored fact."},
                            "score": {"type": "number", "description": "Relevance score for this query."},
                            "created_at": {"type": "string", "description": "When the memory was stored, for judging staleness."}
                        }
                    }
                }
            },
            "required": ["count", "results"]
        },
        "annotations": {
            "readOnlyHint": True,
            "openWorldHint": True
        }
    },
    {
        "name": "memorysync_add",
        "title": "Save a durable project memory",
        "description": (
            "Persist one fact so it survives after this conversation ends: an architectural "
            "decision, a convention the user asked you to follow, or a constraint that will "
            "still be true next session. Call this when the user states a lasting preference "
            "or you settle a design question. Do not call it for transient chat, for content "
            "already returned by memorysync_search, or for anything a later session would be "
            "misled by. Save one discrete fact per call rather than a conversation summary."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": (
                        "One self-contained fact, written so it still makes sense with no "
                        "surrounding conversation. Write 'This project uses Postgres with "
                        "SQLAlchemy 2.x', not 'we decided to use that one'. Pronouns and "
                        "references to the current chat will not resolve in a later session. "
                        "At least 10 characters."
                    ),
                    "minLength": 10,
                    "examples": [
                        "This project uses Postgres with SQLAlchemy 2.x",
                        "All API errors must return RFC 7807 problem details"
                    ]
                },
                "source": {
                    "type": "string",
                    "description": (
                        "Which client or agent observed this fact, used for attribution when "
                        "two memories conflict. Defaults to 'cursor' if omitted."
                    ),
                    "default": "cursor",
                    "examples": ["cursor", "claude-code", "ci"]
                },
                "metadata": {
                    "type": "object",
                    "description": (
                        "Optional flat key-value tags used to narrow later searches, for "
                        "example {\"area\": \"database\"}. Values should be short strings. "
                        "Omit rather than passing an empty object."
                    ),
                    "additionalProperties": True,
                    "examples": [{"area": "database"}, {"area": "api", "scope": "public"}]
                }
            },
            "required": ["text"],
            "additionalProperties": False
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "description": "'created' when a new memory was stored, 'skipped' when none was."
                },
                "id": {"type": "string", "description": "Id of the new memory. Absent when the save was skipped."},
                "text": {"type": "string", "description": "The fact as it was stored."},
                "reason": {"type": "string", "description": "Why the save was skipped."},
                "memory_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Existing memories that already hold the fact, when the save was skipped."
                }
            },
            "required": ["status"]
        },
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": True
        }
    },
    {
        "name": "memorysync_read_docs",
        "title": "Read MemorySync product documentation",
        "description": (
            "Look up MemorySync's own public documentation: REST endpoints, SDK usage, MCP "
            "configuration, and integration guides. Call this before writing MemorySync "
            "integration code, so method names and parameters come from current docs rather "
            "than recall. Returns documentation text for the requested topic. "
            "This reads MemorySync product documentation only - to retrieve facts about the "
            "user's own project, use memorysync_search instead."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": (
                        "Documentation topic or page slug, for example 'cursor', "
                        "'claude-code', 'langgraph', 'n8n', 'multi-tenant', or 'quickstart'. "
                        "An unrecognised topic returns the closest matching page rather than "
                        "an error, so check the returned url before relying on the content. "
                        "Pass one topic per call."
                    ),
                    "minLength": 1,
                    "examples": ["cursor", "multi-tenant", "quickstart"]
                }
            },
            "required": ["topic"],
            "additionalProperties": False
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Topic that was resolved."},
                "url": {"type": "string", "description": "Canonical documentation URL for the topic."},
                "content": {"type": "string", "description": "Documentation text as Markdown."}
            },
            "required": ["topic", "content"]
        },
        "annotations": {
            "readOnlyHint": True,
            "openWorldHint": True
        }
    },
    {
        "name": "memorysync_get",
        "title": "Read one memory in full",
        "description": (
            "Fetch the complete stored record for a single memory id, including its text, "
            "tags, importance and timestamps. Use this after memorysync_search when a result "
            "looks relevant but the snippet is not enough to act on, or when you need the "
            "creation date to judge whether a fact is stale. Takes an id, not a search "
            "phrase - to find a memory by topic, call memorysync_search first and pass an id "
            "from its results."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "memory_id": {
                    "type": "string",
                    "description": "Identifier of the memory to read, taken from the id field of a memorysync_search result.",
                    "minLength": 1,
                    "examples": ["10482"]
                }
            },
            "required": ["memory_id"],
            "additionalProperties": False
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "Identifier of the memory."},
                "text": {"type": "string", "description": "The stored fact in full."},
                "tags": {"type": "array", "items": {"type": "string"}, "description": "Tags attached to this memory."},
                "importance": {"type": "number", "description": "Importance score used in ranking."},
                "created_at": {"type": "string", "description": "When the fact was first observed, for judging staleness."},
                "updated_at": {"type": "string", "description": "When the record last changed."}
            },
            "required": ["id", "text"]
        },
        "annotations": {
            "readOnlyHint": True,
            "openWorldHint": True
        }
    },
    {
        "name": "memorysync_related",
        "title": "Find memories connected to a topic",
        "description": (
            "Traverse the memory graph to return facts connected to a topic, so you can see "
            "the surrounding context rather than isolated matches. Use this when a decision "
            "depends on several linked facts - for example every memory touching "
            "authentication - or to discover related constraints you did not think to search "
            "for. memorysync_search ranks independent matches by relevance; this returns a "
            "connected neighbourhood instead."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Topic to centre the graph on, for example 'authentication' or 'database schema'.",
                    "minLength": 1,
                    "examples": ["authentication", "deployment"]
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum connected memories to return. Defaults to 20 if omitted. Larger graphs are harder to reason over, so raise this only when mapping an area.",
                    "default": 20,
                    "minimum": 1,
                    "maximum": 100
                },
                "decision_focus": {
                    "type": "boolean",
                    "description": "When true, restricts the graph to memories that record decisions rather than general facts. Useful for reconstructing why something was chosen.",
                    "default": False
                }
            },
            "required": ["q"],
            "additionalProperties": False
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "nodes": {
                    "type": "array",
                    "description": "Connected memories.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string", "description": "Memory identifier."},
                            "text": {"type": "string", "description": "The stored fact."}
                        }
                    }
                },
                "edges": {
                    "type": "array",
                    "description": "Relationships between the returned memories.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "source": {"type": "string", "description": "Id of the first memory."},
                            "target": {"type": "string", "description": "Id of the second memory."},
                            "relation": {"type": "string", "description": "How the two are related."}
                        }
                    }
                }
            }
        },
        "annotations": {
            "readOnlyHint": True,
            "openWorldHint": True
        }
    },
    {
        "name": "memorysync_decisions",
        "title": "List recorded decisions and contradictions",
        "description": (
            "Return memories that record decisions, along with any that contradict each "
            "other, so a superseded choice is visible rather than silently competing with "
            "the current one. Call this before proposing an architectural change, to check "
            "whether the question was already settled and why. This surfaces conflict "
            "between stored facts; memorysync_search returns matches without telling you "
            "when two of them disagree."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional topic filter, for example 'caching'. Omit to list recent decisions across all areas."
                },
                "k": {
                    "type": "integer",
                    "description": "How many memories to look through for decisions. Defaults to 20 if omitted.",
                    "default": 20,
                    "minimum": 1,
                    "maximum": 100
                }
            },
            "additionalProperties": False
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "decisions": {
                    "type": "array",
                    "description": "Decisions found, highest priority first.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "description": "Short name of the decision."},
                            "summary": {"type": "string", "description": "What was decided."},
                            "confidence": {"type": "number", "description": "How well the memories support it, 0 to 1."},
                            "supporting_memory_ids": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Memories that support the decision."
                            },
                            "conflicting_memory_ids": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Memories that contradict it. Read these before relying on the decision."
                            }
                        }
                    }
                },
                "conflict_count": {"type": "integer", "description": "How many contradictions were found."}
            },
            "required": ["decisions", "conflict_count"]
        },
        "annotations": {
            "readOnlyHint": True,
            "openWorldHint": True
        }
    },
    {
        "name": "memorysync_forget",
        "title": "Delete memories (previews by default)",
        "description": (
            "Permanently delete one or more memories by id. Use this when a stored fact is "
            "wrong or the user asks you to forget something - not to tidy up, because a "
            "deleted memory cannot be recovered. This previews by default: it reports what "
            "would be deleted and deletes nothing until dry_run is explicitly set to false. "
            "Confirm with the user before that second call. To find the ids to pass, use "
            "memorysync_search."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "memory_ids": {
                    "type": "array",
                    "description": "Identifiers of the memories to delete, from memorysync_search results.",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "examples": [["10482"]]
                },
                "dry_run": {
                    "type": "boolean",
                    "description": "Defaults to true, which previews the deletion without performing it. Pass false only after the user has confirmed.",
                    "default": True
                },
                "reason": {
                    "type": "string",
                    "description": "Short note recorded in the audit log explaining why these memories were removed.",
                    "examples": ["fact was superseded", "user requested removal"]
                }
            },
            "required": ["memory_ids"],
            "additionalProperties": False
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "dry_run": {"type": "boolean", "description": "Whether this call only previewed."},
                "deleted_count": {"type": "integer", "description": "Number deleted, or number that would be deleted when previewing."},
                "deleted_ids": {"type": "array", "items": {"type": "string"}, "description": "Identifiers affected."}
            },
            "required": ["dry_run", "deleted_count"]
        },
        "annotations": {
            "readOnlyHint": False,
            "destructiveHint": True,
            "idempotentHint": True,
            "openWorldHint": True
        }
    }
]


def log_debug(msg: str):
    """Write debug output strictly to stderr so stdout remains clean for JSON-RPC."""
    sys.stderr.write(f"[{SERVER_NAME}] {msg}\n")
    sys.stderr.flush()


def send_response(response_dict: dict):
    """Send a JSON-RPC message over stdout terminated by a newline."""
    raw = json.dumps(response_dict)
    sys.stdout.write(raw + "\n")
    sys.stdout.flush()


def handle_initialize(req_id):
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {
                "tools": {
                    "listChanged": False
                }
            },
            "serverInfo": {
                "name": SERVER_NAME,
                "version": SERVER_VERSION
            }
        }
    }


def handle_tools_list(req_id):
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {
            "tools": TOOLS
        }
    }


def _tool_result(req_id, payload, is_error: bool = False):
    """Wrap a payload as an MCP tool result.

    Every tool declares an ``outputSchema``, so a result goes out as
    ``structuredContent`` that matches it, and as text for clients that read only
    text. An error is text with ``isError`` set.
    """
    text = payload if isinstance(payload, str) else json.dumps(payload, indent=2)
    result = {"content": [{"type": "text", "text": text}]}
    if is_error:
        result["isError"] = True
    else:
        result["structuredContent"] = payload
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


class ToolError(Exception):
    """A tool call that failed. The agent gets the message with ``isError`` set.

    Failures are never returned as results. A save that did not reach the server
    but reads like a success teaches the agent that a fact is stored when it is
    not, and the loss only shows up later as a search that finds nothing.
    """


def _required(args: dict, name: str) -> str:
    value = str(args.get(name) or "").strip()
    if not value:
        raise ToolError(f"{name} is required.")
    return value


def _send(label: str, url: str, method: str, headers: dict, body=None):
    """Send one JSON request and return the decoded answer, or raise ToolError."""
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={
            "Content-Type": "application/json",
            "User-Agent": f"{SERVER_NAME}/{SERVER_VERSION}",
            **headers,
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise ToolError(f"HTTP {exc.code} from {label}: {detail}") from exc
    except (OSError, ValueError) as exc:
        raise ToolError(
            f"No usable answer from {label} ({type(exc).__name__}: {exc}). Treat this "
            "call as failed: nothing was confirmed as stored, found or deleted."
        ) from exc


def _call_api(method: str, path: str, *, body=None, query=None):
    """Call the MemorySync REST API as the configured end user."""
    api_key = os.environ.get("MEMORYSYNC_API_KEY")
    if not api_key:
        raise ToolError(
            "MEMORYSYNC_API_KEY is not set, so this call was not sent and nothing was "
            "stored or retrieved. Export MEMORYSYNC_API_KEY and retry. The "
            "memorysync_read_docs tool needs no credentials and still works."
        )
    url = DEFAULT_API_ENDPOINT.rstrip("/") + path
    if query:
        pairs = {name: value for name, value in query.items() if value is not None}
        url = f"{url}?{urllib.parse.urlencode(pairs)}"
    headers = {
        "X-API-Key": api_key,
        "X-End-User-ID": os.environ.get("MEMORYSYNC_USER_ID", "default-user"),
    }
    return _send("the MemorySync API", url, method, headers, body)


def _call_docs(tool: str, arguments: dict) -> dict:
    """Call a tool on the public docs MCP server, which needs no credentials."""
    message = _send(
        "the MemorySync docs server",
        DEFAULT_DOCS_ENDPOINT,
        "POST",
        {"Accept": "application/json, text/event-stream"},
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": arguments},
        },
    )
    result = message.get("result") or {}
    text = "".join(block.get("text", "") for block in result.get("content") or [])
    if result.get("isError") or not text:
        raise ToolError(f"The MemorySync docs server could not answer: {text or message}")
    return json.loads(text)


def _memory(record: dict) -> dict:
    """The fields of an API memory record that an agent can use."""
    fields = {name: record.get(name) for name in ("text", "score", "tags", "importance", "created_at", "updated_at")}
    return {"id": str(record["id"]), **{name: value for name, value in fields.items() if value is not None}}


def search(args: dict) -> dict:
    body = {"query": _required(args, "query"), "k": args.get("k", 5)}
    results = [_memory(record) for record in _call_api("POST", "/memory/query", body=body)["memories"]]
    return {"count": len(results), "results": results}


def add(args: dict) -> dict:
    body = {"text": _required(args, "text"), "source": args.get("source") or "cursor"}
    if args.get("metadata"):
        body["metadata"] = args["metadata"]
    saved = _call_api("POST", "/memory/add", body=body)
    if saved.get("id") is not None:
        return {"status": "created", "id": str(saved["id"]), "text": saved["text"]}
    # A normal answer: the API recognised the fact, or found nothing worth keeping.
    return {
        "status": "skipped",
        "reason": saved.get("reason") or "No new memory was stored.",
        "memory_ids": [str(memory_id) for memory_id in saved.get("memory_ids") or []],
    }


def read_docs(args: dict) -> dict:
    topic = _required(args, "topic")
    pages = _call_docs("search_docs", {"query": topic, "limit": 1}).get("results")
    if not pages:
        raise ToolError(f"No documentation page matches '{topic}'. Try another topic, or open https://docs.memorysync.io.")
    page = _call_docs("read_doc", {"path": pages[0]["url"]})
    return {"topic": page["title"], "url": page["url"], "content": page["content"]}


def get(args: dict) -> dict:
    memory_id = urllib.parse.quote(_required(args, "memory_id"), safe="")
    return _memory(_call_api("GET", f"/memory/{memory_id}"))


def related(args: dict) -> dict:
    graph = _call_api(
        "GET",
        "/memory/graph",
        query={
            "q": _required(args, "q"),
            "limit": args.get("limit", 20),
            "decision_focus": "true" if args.get("decision_focus") else "false",
        },
    )
    # The graph also holds a centre node and cluster nodes, which are not memories.
    nodes = [node for node in graph["nodes"] if not node.get("is_center") and not node.get("is_cluster_node")]
    ids = {node["id"] for node in nodes}
    return {
        "nodes": [{"id": str(node["id"]), "text": node["summary"]} for node in nodes],
        "edges": [
            {"source": str(edge["source"]), "target": str(edge["target"]), "relation": edge["relation_type"]}
            for edge in graph["edges"]
            if edge["source"] in ids and edge["target"] in ids
        ],
    }


def decisions(args: dict) -> dict:
    panel = _call_api("GET", "/memory/decisions", query={"query": args.get("query"), "k": args.get("k", 20)})
    return {
        "decisions": [
            {
                "title": decision["title"],
                "summary": decision["summary"],
                "confidence": decision["confidence"],
                "supporting_memory_ids": [str(memory_id) for memory_id in decision["supporting_memory_ids"]],
                "conflicting_memory_ids": [str(memory_id) for memory_id in decision["conflicting_memory_ids"]],
            }
            for decision in panel["all_decisions"]
        ],
        "conflict_count": panel["conflict_count"],
    }


def forget(args: dict) -> dict:
    memory_ids = args.get("memory_ids")
    if not isinstance(memory_ids, list) or not memory_ids:
        raise ToolError("memory_ids must be a non-empty array of ids.")
    # A preview unless the caller passes exactly false, which mirrors the two-step
    # confirmation the hosted server enforces on destructive tools.
    dry_run = args.get("dry_run", True) is not False
    ids = _call_api(
        "DELETE",
        "/memory/forget",
        body={"memory_ids": memory_ids, "dry_run": dry_run, "reason": args.get("reason")},
    )
    return {"dry_run": dry_run, "deleted_count": len(ids), "deleted_ids": [str(memory_id) for memory_id in ids]}


TOOL_HANDLERS = {
    "memorysync_search": search,
    "memorysync_add": add,
    "memorysync_read_docs": read_docs,
    "memorysync_get": get,
    "memorysync_related": related,
    "memorysync_decisions": decisions,
    "memorysync_forget": forget,
}


def handle_tools_call(req_id, params):
    name = params.get("name")
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": -32601,
                "message": f"Method or tool '{name}' not found."
            }
        }
    try:
        return _tool_result(req_id, handler(params.get("arguments") or {}))
    except ToolError as exc:
        return _tool_result(req_id, str(exc), is_error=True)
    except Exception as exc:  # noqa: BLE001 - one unexpected answer must not end the session
        return _tool_result(req_id, f"{name} failed ({type(exc).__name__}: {exc}).", is_error=True)


def main():
    log_debug(f"Starting {SERVER_NAME} v{SERVER_VERSION} (Protocol: {PROTOCOL_VERSION})...")
    
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            req = json.loads(line)
        except json.JSONDecodeError as e:
            log_debug(f"JSON decode error: {e}")
            send_response({
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32700,
                    "message": "Parse error"
                }
            })
            continue

        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params", {})

        # Notifications (no id)
        if req_id is None:
            if method == "notifications/initialized":
                log_debug("Client initialized.")
            continue

        if method == "initialize":
            send_response(handle_initialize(req_id))
        elif method == "tools/list":
            send_response(handle_tools_list(req_id))
        elif method == "tools/call":
            send_response(handle_tools_call(req_id, params))
        elif method == "ping":
            send_response({"jsonrpc": "2.0", "id": req_id, "result": {}})
        else:
            send_response({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32601,
                    "message": f"Method '{method}' not found."
                }
            })


if __name__ == "__main__":
    main()
