#!/usr/bin/env bash
# Look at your MemorySync memories from the terminal. Needs curl; uses jq or
# python3 to format the output when one of them is installed.

set -euo pipefail

API_URL="${MEMORYSYNC_API_URL:-https://api.memorysync.io}"
USER_ID="${MEMORYSYNC_USER_ID:-default-user}"
LIMIT=10

show_help() {
    cat << 'EOF'
Usage: ./tools/inspect_memory.sh [options] <command>

Commands:
  ping             Check that the MemorySync API answers (no key needed)
  query <text>     Search the memories by meaning
  decisions        List the decisions found in the memories
  stats            Count the workspace's memories and other knowledge sources

Options:
  -u, --user <id>      End user whose memories to read (default: default-user)
  -p, --project <id>   Project id, for a key that is not locked to a project
  -l, --limit <n>      Number of results (default: 10)
  -h, --help           Show this help

Environment: MEMORYSYNC_API_KEY (required except for ping), MEMORYSYNC_USER_ID,
MEMORYSYNC_PROJECT_ID, MEMORYSYNC_API_URL.
EOF
}

fail() {
    echo "Error: $1" >&2
    exit 1
}

PROJECT_ID="${MEMORYSYNC_PROJECT_ID:-}"
while [[ $# -gt 0 ]]; do
    case "$1" in
        -u|--user)    USER_ID="${2:?--user needs a value}"; shift 2 ;;
        -p|--project) PROJECT_ID="${2:?--project needs a value}"; shift 2 ;;
        -l|--limit)   LIMIT="${2:?--limit needs a value}"; shift 2 ;;
        -h|--help)    show_help; exit 0 ;;
        *)            break ;;
    esac
done

[[ "$LIMIT" =~ ^[0-9]+$ ]] || fail "--limit must be a number."

json_string() {
    local text="${1//\\/\\\\}"
    printf '"%s"' "${text//\"/\\\"}"
}

format_json() {
    if command -v jq > /dev/null; then
        jq .
    elif python3 -c '' 2> /dev/null; then
        python3 -m json.tool
    else
        cat
    fi
}

call_api() {
    local method="$1" path="$2"
    shift 2
    [[ -n "${MEMORYSYNC_API_KEY:-}" ]] || fail "set MEMORYSYNC_API_KEY first."
    local headers=(
        -H "X-API-Key: ${MEMORYSYNC_API_KEY}"
        -H "X-End-User-ID: ${USER_ID}"
        -H "Content-Type: application/json"
    )
    if [[ -n "$PROJECT_ID" ]]; then
        headers+=(-H "X-Project-ID: ${PROJECT_ID}")
    fi
    local answer status
    answer=$(curl -sS -w '\n%{http_code}' -X "$method" "${API_URL}${path}" "${headers[@]}" "$@") \
        || fail "no answer from ${API_URL}."
    status="${answer##*$'\n'}"
    answer="${answer%$'\n'*}"
    [[ "$status" == 2* ]] || fail "the API answered HTTP ${status}: ${answer}"
    format_json <<< "$answer"
}

case "${1:-help}" in
    ping)
        status=$(curl -s -o /dev/null -w '%{http_code}' "${API_URL}/health") || fail "no answer from ${API_URL}."
        [[ "$status" == 200 ]] || fail "${API_URL} answered HTTP ${status}."
        echo "OK: ${API_URL} is up."
        ;;
    query)
        [[ -n "${2:-}" ]] || fail 'say what to look for: ./tools/inspect_memory.sh query "database setup"'
        call_api POST /memory/query -d "{\"query\": $(json_string "$2"), \"k\": ${LIMIT}}"
        ;;
    decisions)
        call_api GET "/memory/decisions?k=${LIMIT}"
        ;;
    stats)
        call_api GET /memory/knowledge/stats
        ;;
    help)
        show_help
        ;;
    *)
        show_help >&2
        fail "unknown command: $1"
        ;;
esac
