# Product Requirements Document (PRD): `gmail-calendar` MCP Server

![Version](https://img.shields.io/badge/Version-0.1.0-2563EB)
![Python](https://img.shields.io/badge/Python-%3E%3D3.11-3776AB?logo=python&logoColor=white)
![Protocol](https://img.shields.io/badge/Protocol-MCP%20(stdio)-0A7E8C)
![Project](https://img.shields.io/badge/Exercise-LES07--EX03-4B5563)
![Safety](https://img.shields.io/badge/Design-Least--Privilege-16A34A)

> [!NOTE]
> This PRD documents the implemented `gmail-calendar` MCP server in `LES07-EX03`, grounded strictly in the repository source files (`server.py`, `gmail_tools.py`, `calendar_tools.py`, `google_access.py`, `setup_lesson07_oauth.py`, `pyproject.toml`, `.gitignore`, `README.md`, and `reflection.md`).

---

## 1. Executive Summary

`gmail-calendar` is a local Python **Model Context Protocol (MCP)** server built with the official MCP Python SDK (`FastMCP`) that communicates over **stdio**. It enables an MCP-compatible assistant or client to inspect Gmail messages, save Gmail drafts, review upcoming Google Calendar events, query daily free-time windows, and create events on the user's primary calendar—all under strict least-privilege OAuth controls and human-in-the-loop safety boundaries.

Unlike a fixed single-purpose script that executes a hard-coded sequence of actions, exposing these six discrete capabilities over MCP allows an assistant to interpret natural-language requests, compose multi-step workflows dynamically (for example, checking availability first and creating an event only after explicit user confirmation), and remain physically unable to perform excluded high-risk actions such as sending emails or deleting events.

---

## 2. Product Goals & Scope

### 2.1 Core Objectives

| Objective | Description | Source Grounding |
| --- | --- | --- |
| **Composable Gmail & Calendar Tooling** | Expose 6 focused MCP tools over stdio for reading/drafting email and reading/scheduling primary calendar events. | `server.py`, `gmail_tools.py`, `calendar_tools.py` |
| **Human-in-the-Loop Safety** | Exclude destructive or externally visible operations (sending email, deleting events) so final approval stays with the user. | `server.py`, `reflection.md`, `README.md` |
| **Strict OAuth & Credential Isolation** | Keep OAuth tokens, desktop client secrets, and local launcher configs outside version control and outside the project directory; never write to credential files or run interactive login during server execution. | `google_access.py`, `.gitignore`, `README.md` |
| **Least-Privilege Availability Grant** | Isolate `find_free_slots` behind a separate, single-scope (`calendar.freebusy`) OAuth token stored in `%LOCALAPPDATA%` outside OneDrive and the project directory. | `google_access.py`, `setup_lesson07_oauth.py` |
| **DST-Safe Local Timezone Handling** | Standardize calendar operations on `Asia/Jerusalem` while computing slot durations in UTC and requiring explicit offsets across daylight saving transitions. | `calendar_tools.py` |

### 2.2 Scope Boundaries & Intentionally Omitted Features

| Area | Status | Rationale / Implementation Detail |
| --- | --- | --- |
| Gmail search, message read, draft creation | **In Scope** | Implemented in `gmail_tools.py` via Gmail API `v1`. |
| Primary calendar event listing, free-slot lookup, event creation | **In Scope** | Implemented in `calendar_tools.py` via Google Calendar API `v3`. |
| One-time interactive OAuth grant for availability | **In Scope** | Implemented as a standalone CLI script (`setup_lesson07_oauth.py`). |
| Sending Gmail emails / sending drafts | **Out of Scope (Intentional)** | Omitted from `server.py` to keep outbound communication under direct user control. |
| Deleting or editing calendar events | **Out of Scope (Intentional)** | Omitted from `server.py` to prevent unintended schedule deletion or modification. |
| Managing event attendees or secondary calendars | **Out of Scope** | `calendar_tools.py` targets only `calendarId="primary"` and sends `summary`, `description`, `start`, and `end`. |
| Runtime interactive OAuth login or token file writes | **Out of Scope (Intentional)** | `google_access.py` refreshes access tokens in memory only and leaves disk files untouched. |

---

## 3. System Architecture

### 3.1 High-Level Component Diagram

```mermaid
flowchart TD
    User["User / MCP Client"] <-->|"JSON-RPC over stdio"| Server["server.py\nFastMCP('gmail-calendar')"]

    subgraph Tools["MCP Tool Layer"]
        GT["gmail_tools.py\n• search_emails\n• read_email\n• create_draft"]
        CT["calendar_tools.py\n• list_events\n• find_free_slots\n• create_event"]
    end

    Server --> GT
    Server --> CT

    subgraph Auth["Authorization & Google API Layer"]
        GA["google_access.py\n• credentials_for()\n• availability_token_path()\n• google_service()"]
    end

    GT --> GA
    CT --> GA

    subgraph Storage["External Local Credential Storage (Outside Repo)"]
        Priv["GOOGLE_PRIVATE_DIR\n• token.json\n• client_secret*.json"]
        Avail["%LOCALAPPDATA%\\Lesson07\\GoogleOAuth\\\n• availability-token.json"]
    end

    Setup["setup_lesson07_oauth.py\nOne-time PKCE Consent"] -->|"Reads client_secret*.json\nvia .codex/config.toml launcher"| Priv
    Setup -->|"Creates (mode 'x', no client_secret)"| Avail

    Priv -->|"5 core tools + client_secret match"| GA
    Avail -->|"find_free_slots only"| GA

    GA -->|"static_discovery=True"| GmailAPI["Gmail API v1"]
    GA -->|"static_discovery=True"| CalAPI["Google Calendar API v3"]
    GA -->|"In-memory token refresh"| OAuthAPI["https://oauth2.googleapis.com/token"]
```

### 3.2 Repository Inventory

| File | Role | Key Symbols / Details |
| --- | --- | --- |
| [`server.py`](./server.py) | MCP server entry point | Creates `FastMCP("gmail-calendar")`, registers 6 tools, calls `mcp.run(transport="stdio")`. |
| [`gmail_tools.py`](./gmail_tools.py) | Gmail tool implementations | `search_emails`, `read_email`, `create_draft`. |
| [`calendar_tools.py`](./calendar_tools.py) | Calendar tool implementations | `JERUSALEM = ZoneInfo("Asia/Jerusalem")`, `PRIMARY = "primary"`, `parse_local_datetime`, `list_events`, `find_free_slots`, `create_event`. |
| [`google_access.py`](./google_access.py) | OAuth validation & Google service context manager | Scope tuples (`GMAIL_READ`, `GMAIL_DRAFT`, `CALENDAR_READ`, `CALENDAR_FREE`, `CALENDAR_WRITE`, `AVAILABILITY_SCOPE`), `availability_token_path`, `read_json`, `missing_permission`, `credentials_for`, `google_service`. |
| [`setup_lesson07_oauth.py`](./setup_lesson07_oauth.py) | One-time availability consent utility | `existing_oauth_folder`, `main` using `InstalledAppFlow` (PKCE, `127.0.0.1`, ephemeral port, 300s timeout). |
| [`pyproject.toml`](./pyproject.toml) | Package manifest | Package `gmail-calendar` `0.1.0`, Python `>=3.11`, 4 runtime dependencies. |
| [`uv.lock`](./uv.lock) | Dependency lockfile | Deterministic dependency resolution for `uv sync` / `uv run`. |
| [`.gitignore`](./.gitignore) | Secret & local artifact exclusion rules | Ignores `.codex/config.toml`, `.venv/`, `.env*`, `*.env*`, `client_secret*.json`, `client-secret*.json`, `credentials.json`, `*token*.json`, `__pycache__/`. |
| [`README.md`](./README.md) | User & operator guide | Setup commands, tool overview, OAuth instructions, and Lesson 07 prompts. |
| [`reflection.md`](./reflection.md) | Exercise reflection | Documents prompts, verification outcomes, omitted tools, and MCP benefits. |

---

## 4. Functional Requirements (MCP Tool Contracts)

### 4.1 Gmail Tools (`gmail_tools.py`)

#### FR-1: `search_emails(query: str, max_results: int) -> list[dict]`
- **Purpose:** Search the authenticated user's Gmail mailbox (`userId="me"`) using Gmail search syntax.
- **Validation:** Raises `ValueError("max_results must be positive.")` if `max_results < 1`.
- **Behavior:** Paginates `gmail.users().messages().list` with `maxResults=min(500, max_results - len(results))` and `pageToken` until `max_results` items are collected or no `nextPageToken` remains.
- **Output:** `list[dict]` sliced to `max_results` (each item contains Gmail message identifiers such as `id` and `threadId`).

#### FR-2: `read_email(message_id: str) -> dict`
- **Purpose:** Retrieve headers and decoded body text for a specific Gmail message.
- **Behavior:** Calls `gmail.users().messages().get(userId="me", id=message_id, format="raw")`, base64url-decodes the raw RFC 2822 payload (adding padding as needed), parses with `email.parser.BytesParser(policy=policy.default)`, and selects the body using `preferencelist=("plain", "html")`.
- **Output Schema:**
  ```json
  {
    "id": "string",
    "thread_id": "string | null",
    "headers": {
      "From": ["string"],
      "To": ["string"],
      "Cc": ["string"],
      "Subject": ["string"],
      "Date": ["string"]
    },
    "body": "string",
    "content_type": "string | null"
  }
  ```

#### FR-3: `create_draft(to: str, subject: str, body: str) -> dict`
- **Purpose:** Create and save a Gmail draft without sending it.
- **Behavior:** Builds an `EmailMessage(policy=policy.SMTP)` with `To`, `Subject`, and content body, base64url-encodes the serialized message bytes to ASCII, and invokes `gmail.users().drafts().create(userId="me", body={"message": {"raw": raw}})`.
- **Output:** Raw Gmail API draft resource dictionary.

---

### 4.2 Google Calendar Tools (`calendar_tools.py`)

#### FR-4: `list_events(days_ahead: int) -> list[dict]`
- **Purpose:** List upcoming events on the `primary` calendar from now through `days_ahead` days later in `Asia/Jerusalem`.
- **Validation:** Raises `ValueError("days_ahead must be positive.")` if `days_ahead < 1`.
- **Behavior:** Computes `now = datetime.now(ZoneInfo("Asia/Jerusalem"))` and `end = now + timedelta(days=days_ahead)`. Paginates `calendar.events().list` with `calendarId="primary"`, `timeMin=now.isoformat()`, `timeMax=end.isoformat()`, `timeZone="Asia/Jerusalem"`, `singleEvents=True`, and `orderBy="startTime"`.
- **Output:** Combined `list[dict]` of Google Calendar event items across all pages.

#### FR-5: `find_free_slots(date: str, duration_minutes: int) -> list[dict]`
- **Purpose:** Compute full unbooked time windows on a given local date that are at least `duration_minutes` long.
- **Validation:**
  - Raises `ValueError("duration_minutes must be positive.")` if `duration_minutes < 1`.
  - Requires strict `YYYY-MM-DD` format (`date == calendar_date.fromisoformat(date).isoformat()`); otherwise raises `ValueError("Use a YYYY-MM-DD date.")`.
- **Behavior:**
  - Queries `calendar.freebusy().query` over `[date 00:00 Asia/Jerusalem, (date + 1 day) 00:00 Asia/Jerusalem]` for `primary`.
  - Raises `RuntimeError("Google did not return primary calendar availability.")` if `"busy"` is missing or `"errors"` is present.
  - Converts day bounds and busy intervals to `UTC` before sorting and measuring gap lengths (`(gap_end - cursor).total_seconds() >= duration_minutes * 60`) so durations remain exact across daylight saving clock changes.
- **Output Schema:** List of `{"start": "<ISO 8601 Asia/Jerusalem>", "end": "<ISO 8601 Asia/Jerusalem>"}` windows.

#### FR-6: `create_event(title: str, start: str, end: str, description: str) -> dict`
- **Purpose:** Create a new event on the `primary` calendar.
- **Validation (`parse_local_datetime` & ordering):**
  - Requires `"T"` in both `start` and `end` (ISO 8601 date-time, e.g., `2026-11-25T14:30:00`).
  - Converts timezone-aware inputs to `Asia/Jerusalem`.
  - For naive date-times, compares `fold=0` vs. `fold=1` UTC offsets in `Asia/Jerusalem`; if they differ, raises `ValueError("Use an explicit UTC offset near a daylight saving transition.")`.
  - Verifies `end > start` in UTC; otherwise raises `ValueError("end must be after start.")`.
- **Behavior:** Calls `calendar.events().insert(calendarId="primary", body=...)` with `summary`, `description`, `start` (`dateTime`, `timeZone="Asia/Jerusalem"`), and `end` (`dateTime`, `timeZone="Asia/Jerusalem"`).
- **Output:** Created Google Calendar event resource dictionary.

---

## 5. Authentication, Authorization & Security Requirements

### 5.1 OAuth Scope Matrix (`google_access.py`)

Every tool call verifies that the saved token's granted scope list intersects the accepted scopes for that tool before calling Google APIs:

| Tool | Token File Used | Accepted OAuth Scopes (`https://www.googleapis.com/auth/` unless full URL) |
| --- | --- | --- |
| `search_emails` | `GOOGLE_PRIVATE_DIR\token.json` | `gmail.readonly`, `gmail.modify`, `https://mail.google.com/` |
| `read_email` | `GOOGLE_PRIVATE_DIR\token.json` | `gmail.readonly`, `gmail.modify`, `https://mail.google.com/` |
| `create_draft` | `GOOGLE_PRIVATE_DIR\token.json` | `gmail.compose`, `gmail.modify`, `https://mail.google.com/` |
| `list_events` | `GOOGLE_PRIVATE_DIR\token.json` | `calendar.events.readonly`, `calendar.events`, `calendar.readonly`, `calendar`, `calendar.events.owned`, `calendar.events.owned.readonly` |
| `find_free_slots` | `%LOCALAPPDATA%\Lesson07\GoogleOAuth\availability-token.json` | `calendar.freebusy`, `calendar.events.freebusy`, `calendar.readonly`, `calendar` |
| `create_event` | `GOOGLE_PRIVATE_DIR\token.json` | `calendar.events.owned`, `calendar.events`, `calendar` |

### 5.2 Credential Isolation & Safeguards

> [!IMPORTANT]
> **Runtime & Storage Controls enforced in code:**
> 1. **External `GOOGLE_PRIVATE_DIR`:** Must be set to an absolute path that is **not** inside the project directory (`folder.resolve().is_relative_to(project_root)` raises `RuntimeError`).
> 2. **External `LOCALAPPDATA` availability token:** Resolved to `%LOCALAPPDATA%\Lesson07\GoogleOAuth\availability-token.json`; rejected if inside the project directory or if any path segment starts with `onedrive` (case-insensitive).
> 3. **Client matching & secret handling:** `google_access.py` scans sorted `client_secret*.json` files in `GOOGLE_PRIVATE_DIR`, matches `client_id` against the selected token, injects `client_secret` and `token_uri="https://oauth2.googleapis.com/token"` only in memory, and builds `Credentials.from_authorized_user_info`.
> 4. **No runtime writes or browser login:** `server.py` never writes to token/client files and never triggers an interactive consent flow.
> 5. **One-time PKCE setup (`setup_lesson07_oauth.py`):**
>    - Locates `GOOGLE_PRIVATE_DIR` from the launcher referenced by local `.codex/config.toml`.
>    - Refuses to overwrite an existing `availability-token.json` (checks `destination.exists()`, forbids matching `token.json`, and opens with exclusive creation mode `"x"`).
>    - Runs `InstalledAppFlow.from_client_config(..., autogenerate_code_verifier=True)` on `127.0.0.1` (`port=0`, `prompt="consent"`, `include_granted_scopes="false"`, `timeout_seconds=300`).
>    - Verifies `refresh_token` is present and `granted == {"https://www.googleapis.com/auth/calendar.freebusy"}`.
>    - Strips `client_secret` (`token.pop("client_secret", None)`) before writing JSON to disk.
> 6. **Version-control protection (`.gitignore`):** Blocks `.codex/config.toml`, `.venv/`, `.env`, `.env.*`, `*.env`, `*.env.*`, `client_secret*.json`, `client-secret*.json`, `credentials.json`, `*token*.json`, and `__pycache__/`.

---

## 6. Error Handling Matrix

| Failure Condition | Module | Exception & User-Facing Message |
| --- | --- | --- |
| Missing or relative `GOOGLE_PRIVATE_DIR` | `google_access.py` | `RuntimeError("Set GOOGLE_PRIVATE_DIR to the absolute path of your private OAuth folder.")` |
| `GOOGLE_PRIVATE_DIR` inside project folder | `google_access.py` | `RuntimeError("GOOGLE_PRIVATE_DIR must be outside the project.")` |
| Missing or relative `LOCALAPPDATA` | `google_access.py` | `RuntimeError("Set LOCALAPPDATA to an absolute local directory.")` |
| Availability token path inside OneDrive or project | `google_access.py` | `RuntimeError("The availability token must be outside OneDrive and the project.")` |
| `availability-token.json` missing when calling `find_free_slots` | `google_access.py` | `RuntimeError("Run setup_lesson07_oauth.py to authorize calendar availability.")` |
| Unreadable or non-dict JSON in OAuth folder | `google_access.py` | `RuntimeError("Unable to read the OAuth files in GOOGLE_PRIVATE_DIR.")` |
| Invalid scope field format in token | `google_access.py` | `RuntimeError("The saved OAuth scope list is invalid.")` |
| Token missing required scope (pre-check or Google HTTP response) | `google_access.py` | `RuntimeError("<tool> requires one of these OAuth scopes: <accepted scopes>")` |
| No `client_secret*.json` matching token `client_id` | `google_access.py` | `RuntimeError("No OAuth client file matches the selected token.")` |
| Malformed credential structure | `google_access.py` | `RuntimeError("The saved OAuth credentials are invalid.")` |
| Google API HTTP error (non-scope) | `google_access.py` | `RuntimeError("Google rejected <tool> with HTTP <status>.")` |
| OAuth refresh / authorization error (`GoogleAuthError`) | `google_access.py` | `RuntimeError("Google could not authorize the saved OAuth grant.")` |
| Network or transport error (`OSError`, `HttpLib2Error`) | `google_access.py` | `RuntimeError("Could not reach Google for <tool>.")` |
| Primary calendar availability missing or errored | `calendar_tools.py` | `RuntimeError("Google did not return primary calendar availability.")` |
| Invalid numeric, date, or ISO 8601 tool inputs | `gmail_tools.py`, `calendar_tools.py` | `ValueError` with explicit parameter/format guidance |
| Setup script error or user cancellation | `setup_lesson07_oauth.py` | `SystemExit` with safe diagnostic message (without leaking secrets) |

---

## 7. Technical Stack & Runtime Requirements

| Requirement | Specification | Source |
| --- | --- | --- |
| **Python Version** | `>= 3.11` (uses `zoneinfo`, `tomllib`, `datetime.UTC`) | `pyproject.toml`, `calendar_tools.py`, `setup_lesson07_oauth.py` |
| **Package Manager** | `uv` (`uv sync`, `uv run python server.py`) | `README.md`, `uv.lock` |
| **MCP Framework** | `mcp>=1.26,<2` (`mcp.server.fastmcp.FastMCP`, `stdio` transport) | `pyproject.toml`, `server.py` |
| **Google API Client** | `google-api-python-client>=2,<3` (`static_discovery=True`) | `pyproject.toml`, `google_access.py` |
| **Google Auth Library** | `google-auth>=2,<3` | `pyproject.toml`, `google_access.py` |
| **Timezone Database** | `tzdata` (ensures `Asia/Jerusalem` IANA data on Windows) | `pyproject.toml`, `calendar_tools.py` |
| **One-Time OAuth Setup Extra** | `google-auth-oauthlib>=1.2.2,<2` (passed transiently via `uv run --with`) | `README.md`, `setup_lesson07_oauth.py` |
| **Target OS / Shell Setup** | Windows PowerShell (`%LOCALAPPDATA%`, `$env:GOOGLE_PRIVATE_DIR`) | `README.md`, `google_access.py`, `setup_lesson07_oauth.py` |

---

## 8. Verified Human-in-the-Loop Workflow

The primary Lesson 07 scheduling workflow demonstrates safe multi-step tool composition with explicit user confirmation:

```mermaid
sequenceDiagram
    actor User
    participant Agent as MCP Client / Agent
    participant Server as gmail-calendar MCP
    participant GCal as Google Calendar API v3

    User->>Agent: Find a free 60-minute slot on 2026-11-26 (09:00–17:00) and wait for confirmation
    Agent->>Server: find_free_slots(date="2026-11-26", duration_minutes=60)
    Server->>GCal: freebusy.query (primary, Asia/Jerusalem, availability-token.json)
    GCal-->>Server: Busy intervals
    Server-->>Agent: Free slot list (e.g., 09:00–10:00 Asia/Jerusalem)
    Agent-->>User: Propose 09:00–10:00 and request confirmation

    User->>Agent: Confirm creating "Study group" (09:00–10:00, no attendees)
    Agent->>Server: create_event(title="Study group", start=..., end=..., description=...)
    Server->>GCal: events.insert (primary, token.json)
    GCal-->>Server: Created event resource
    Server-->>Agent: Created event details
    Agent-->>User: Report created "Study group" event
```

---

## 9. Verification & Acceptance Criteria

Derived directly from the Lesson 07 verification steps recorded in [`README.md`](./README.md) and [`reflection.md`](./reflection.md):

| # | Acceptance Criterion | Verification Method |
| --- | --- | --- |
| **AC-1** | MCP client connects to `gmail-calendar` over stdio and discovers exactly 6 tools. | Inspect client MCP tool list (`/mcp`) and confirm `search_emails`, `read_email`, `create_draft`, `list_events`, `find_free_slots`, and `create_event`. |
| **AC-2** | Gmail draft and test calendar event creation succeed against the user's Google account. | Execute `create_draft` and `create_event`, then verify the draft in Gmail and the event in Google Calendar. |
| **AC-3** | Missing availability permission fails safely with actionable scope names. | Call `find_free_slots` prior to granting `calendar.freebusy`; confirm clear error without modifying `token.json`. |
| **AC-4** | Separate availability grant enables slot discovery and confirmed event booking. | Run `setup_lesson07_oauth.py`, verify token creation at `%LOCALAPPDATA%\Lesson07\GoogleOAuth\availability-token.json`, call `find_free_slots`, confirm proposed slot, and invoke `create_event`. |
| **AC-5** | High-risk actions (sending drafts, deleting events) are unavailable. | Inspect tool surface / simulate send-draft and delete-event requests; confirm neither tool is exposed or executable. |
| **AC-6** | Repository contains no secrets, OAuth tokens, local MCP configs, or machine-specific paths. | Audit `git status` and staged diff against `.gitignore` rules before committing or pushing. |
