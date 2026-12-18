<#
.SYNOPSIS
    Look at your MemorySync memories from PowerShell.
.DESCRIPTION
    ping       Check that the MemorySync API answers (no key needed).
    query      Search the memories by meaning.
    decisions  List the decisions found in the memories.
    stats      Count the workspace's memories and other knowledge sources.

    Set MEMORYSYNC_API_KEY first. MEMORYSYNC_USER_ID, MEMORYSYNC_PROJECT_ID and
    MEMORYSYNC_API_URL are read as well.
.EXAMPLE
    .\tools\inspect_memory.ps1 ping
.EXAMPLE
    .\tools\inspect_memory.ps1 query "database setup"
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet("ping", "query", "decisions", "stats")]
    [string]$Command,

    [Parameter(Position = 1)]
    [string]$Query = "",

    [string]$UserId = $(if ($env:MEMORYSYNC_USER_ID) { $env:MEMORYSYNC_USER_ID } else { "default-user" }),
    [string]$ProjectId = $env:MEMORYSYNC_PROJECT_ID,
    [string]$ApiUrl = $(if ($env:MEMORYSYNC_API_URL) { $env:MEMORYSYNC_API_URL } else { "https://api.memorysync.io" }),
    [int]$Limit = 10
)

$ErrorActionPreference = "Stop"

function Stop-WithError([string]$Message) {
    Write-Host "Error: $Message" -ForegroundColor Red
    exit 1
}

function Invoke-MemorySync([string]$Method, [string]$Path, $Body) {
    if (-not $env:MEMORYSYNC_API_KEY) { Stop-WithError "set MEMORYSYNC_API_KEY first." }
    $request = @{
        Method     = $Method
        Uri        = "$ApiUrl$Path"
        TimeoutSec = 15
        Headers    = @{ "X-API-Key" = $env:MEMORYSYNC_API_KEY; "X-End-User-ID" = $UserId }
    }
    if ($ProjectId) { $request.Headers["X-Project-ID"] = $ProjectId }
    if ($Body) {
        $request.ContentType = "application/json; charset=utf-8"
        $request.Body = [Text.Encoding]::UTF8.GetBytes(($Body | ConvertTo-Json))
    }
    try {
        Invoke-RestMethod @request | ConvertTo-Json -Depth 8
    } catch {
        Stop-WithError "$Method $Path failed: $($_.Exception.Message) $($_.ErrorDetails.Message)"
    }
}

switch ($Command) {
    "ping" {
        try {
            Invoke-WebRequest -Uri "$ApiUrl/health" -TimeoutSec 10 -UseBasicParsing | Out-Null
            Write-Host "OK: $ApiUrl is up." -ForegroundColor Green
        } catch {
            Stop-WithError "no healthy answer from ${ApiUrl}: $($_.Exception.Message)"
        }
    }
    "query" {
        if (-not $Query) { Stop-WithError 'say what to look for: .\tools\inspect_memory.ps1 query "database setup"' }
        Invoke-MemorySync "POST" "/memory/query" @{ query = $Query; k = $Limit }
    }
    "decisions" { Invoke-MemorySync "GET" "/memory/decisions?k=$Limit" }
    "stats" { Invoke-MemorySync "GET" "/memory/knowledge/stats" }
}
