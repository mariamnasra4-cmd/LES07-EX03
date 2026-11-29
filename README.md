# gmail-calendar

A Python MCP server for Gmail drafts and the primary Google Calendar. It uses the [official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk/tree/v1.x) and communicates over stdio.

![Python](https://img.shields.io/badge/Python-%3E%3D3.11-3776AB?logo=python&logoColor=white)
![MCP SDK](https://img.shields.io/badge/MCP%20SDK-v1.x%20(%3E%3D1.26%2C%3C2)-0A7E8C)
![Transport](https://img.shields.io/badge/Transport-stdio-4B5563)
![Timezone](https://img.shields.io/badge/Timezone-Asia%2FJerusalem-2563EB)
![Tools](https://img.shields.io/badge/Tools-6%20Scoped-16A34A)

**Quick links:** [Architecture](#architecture) · [Repository structure](#repository-structure) · [PowerShell setup and launch](#powershell-setup-and-launch) · [Tools](#tools) · [Tool specifications & OAuth scopes](#tool-specifications--oauth-scopes) · [Security & error handling](#security--error-handling) · [Prompts used in Lesson 07](#prompts-used-in-lesson-07) · [Related documentation](#related-documentation)

> [!IMPORTANT]
> **Least-privilege safety design:** This server intentionally omits tools for sending emails and deleting calendar events so irreversible actions remain under direct user control. At runtime it performs no interactive login and leaves saved OAuth token and client files untouched.

## Architecture

```mermaid
flowchart LR
    Client["MCP Client (stdio)"] <--> Server["server.py\nFastMCP('gmail-calendar')"]
    Server --> GmailTools["gmail_tools.py\nsearch_emails · read_email · create_draft"]
    Server --> CalTools["calendar_tools.py\nlist_events · find_free_slots · create_event"]
    GmailTools --> Access["google_access.py\nPath checks · Scope checks · In-memory refresh"]
    CalTools --> Access
    Access --> GmailAPI["Gmail API v1"]
    Access --> CalAPI["Google Calendar API v3"]
    PrivDir["GOOGLE_PRIVATE_DIR\ntoken.json + client_secret*.json"] -. "5 core tools" .-> Access
    AvailTok["%LOCALAPPDATA%\\Lesson07\\GoogleOAuth\\\navailability-token.json"] -. "find_free_slots" .-> Access
    Setup["setup_lesson07_oauth.py\n(one-time PKCE consent)"] --> AvailTok
```

## Repository structure

| File | Purpose |
| --- | --- |
| [`server.py`](./server.py) | Initializes `FastMCP("gmail-calendar")`, registers the 6 tools, and runs over `stdio`. |
| [`gmail_tools.py`](./gmail_tools.py) | Implements `search_emails`, `read_email`, and `create_draft` against Gmail API `v1`. |
| [`calendar_tools.py`](./calendar_tools.py) | Implements `list_events`, `find_free_slots`, and `create_event` on the `primary` calendar in `Asia/Jerusalem`. |
| [`google_access.py`](./google_access.py) | Enforces credential path guardrails, validates granted OAuth scopes per tool, matches `client_secret*.json` by `client_id`, and wraps Google API client errors. |
| [`setup_lesson07_oauth.py`](./setup_lesson07_oauth.py) | One-time interactive OAuth setup script requesting only `calendar.freebusy` for `find_free_slots`. |
| [`pyproject.toml`](./pyproject.toml) | Project metadata (`gmail-calendar` `0.1.0`, Python `>=3.11`) and runtime dependencies (`google-api-python-client`, `google-auth`, `mcp`, `tzdata`). |
| [`uv.lock`](./uv.lock) | Locked dependency graph managed by `uv`. |
| [`.gitignore`](./.gitignore) | Excludes `.codex/config.toml`, `.venv/`, `.env*`, `client_secret*.json`, `credentials.json`, `*token*.json`, and `__pycache__/`. |
| [`PRD.md`](./PRD.md) | Product Requirements Document detailing architecture, tool contracts, OAuth guardrails, and verification criteria. |
| [`reflection.md`](./reflection.md) | Lesson 07 reflection covering setup, verification, omitted tools, and script-vs-MCP workflow differences. |

---

## PowerShell setup and launch

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from the `LES07-EX03` folder.

```powershell
uv sync
$env:GOOGLE_PRIVATE_DIR = (Read-Host 'Absolute path to your private OAuth folder')
uv run python server.py
```

For an MCP client, set the command to `uv`, the arguments to `run`, `python`, and `server.py`, and the working directory to this project. Set `GOOGLE_PRIVATE_DIR` in the client's server environment. The server waits for MCP requests on stdin.

Keep `token.json` and the matching `client_secret*.json` in your private OAuth folder outside the project. Keep any local MCP config and launcher outside version control. On each Google tool call, the server checks the scopes recorded in the saved token. Missing permissions are reported with the accepted scope names for that tool. Access tokens can refresh in memory when Google requires it. The server leaves both files untouched and performs no interactive login.

`find_free_slots` uses a separate availability grant. From the project folder, run `uv run --with "google-auth-oauthlib>=1.2.2,<2" python .\setup_lesson07_oauth.py` and review the Google consent screen. The setup reuses the existing desktop OAuth client and requests only `https://www.googleapis.com/auth/calendar.freebusy`. It saves the grant in `%LOCALAPPDATA%\Lesson07\GoogleOAuth\availability-token.json`. The server still uses the original `GOOGLE_PRIVATE_DIR` to find the matching client file and the token for all other tools.

> [!TIP]
> **How `setup_lesson07_oauth.py` works:** The helper reads the MCP server launcher path from local `.codex/config.toml` to locate `GOOGLE_PRIVATE_DIR`, binds a local PKCE callback server on `127.0.0.1` (ephemeral port, 300-second timeout), refuses to overwrite an existing `availability-token.json`, verifies offline access (`refresh_token`) and exact scope match, and strips `client_secret` before saving the token file.

---

## Tools

| Tool | Behavior |
| --- | --- |
| `search_emails(query, max_results)` | Uses Gmail search syntax and returns up to the requested number of message and thread IDs. |
| `read_email(message_id)` | Returns message headers and the body, preferring plain text when available. |
| `create_draft(to, subject, body)` | Saves a Gmail draft. |
| `list_events(days_ahead)` | Lists primary calendar events overlapping the period from now through the same local time the requested number of days ahead. |
| `find_free_slots(date, duration_minutes)` | Returns full free windows at least that long on the requested local date (`YYYY-MM-DD`). |
| `create_event(title, start, end, description)` | Creates an event on the primary calendar. |

Calendar times use `Asia/Jerusalem`. For event creation, pass ISO 8601 date-times such as `2026-11-25T14:30:00`. A date-time without an offset is interpreted in Jerusalem. Use an explicit offset when the local time falls in a daylight saving gap or overlap.

### Tool specifications & OAuth scopes

| Tool | Parameters & Validation | Return Value | Google API | Accepted OAuth Scopes (`https://www.googleapis.com/auth/...`) |
| --- | --- | --- | --- | --- |
| `search_emails` | `query: str`, `max_results: int` (`>= 1`) | `list[dict]` (`id`, `threadId`, paginated up to `max_results`) | Gmail `v1` (`users.messages.list`) | `gmail.readonly`, `gmail.modify`, `https://mail.google.com/` |
| `read_email` | `message_id: str` | `dict` (`id`, `thread_id`, `headers` [`From`, `To`, `Cc`, `Subject`, `Date`], `body`, `content_type`) | Gmail `v1` (`users.messages.get`, `format="raw"`) | `gmail.readonly`, `gmail.modify`, `https://mail.google.com/` |
| `create_draft` | `to: str`, `subject: str`, `body: str` | `dict` (Gmail draft resource) | Gmail `v1` (`users.drafts.create`) | `gmail.compose`, `gmail.modify`, `https://mail.google.com/` |
| `list_events` | `days_ahead: int` (`>= 1`) | `list[dict]` (expanded single events ordered by `startTime`) | Calendar `v3` (`events.list`, `primary`) | `calendar.events.readonly`, `calendar.events`, `calendar.readonly`, `calendar`, `calendar.events.owned`, `calendar.events.owned.readonly` |
| `find_free_slots` | `date: str` (strict `YYYY-MM-DD`), `duration_minutes: int` (`>= 1`) | `list[dict]` (`start`, `end` ISO 8601 in `Asia/Jerusalem`; computed in UTC for DST safety) | Calendar `v3` (`freebusy.query`, `primary`) | `calendar.freebusy`, `calendar.events.freebusy`, `calendar.readonly`, `calendar` (via `availability-token.json`) |
| `create_event` | `title: str`, `start: str`, `end: str`, `description: str` (ISO 8601 with `T`, `end > start`, explicit offset during DST transitions) | `dict` (Calendar event resource) | Calendar `v3` (`events.insert`, `primary`) | `calendar.events.owned`, `calendar.events`, `calendar` |

### Security & error handling

> [!NOTE]
> **Intentionally excluded capabilities:** Neither sending Gmail messages/drafts nor deleting calendar events is exposed by `server.py`. See [`reflection.md`](./reflection.md) and [`PRD.md`](./PRD.md) for the design rationale and verification notes.

- **Credential isolation:** `google_access.py` requires `GOOGLE_PRIVATE_DIR` to be an absolute path outside the project folder and requires `availability-token.json` under `LOCALAPPDATA` to sit outside both the project directory and any `OneDrive` path.
- **Static discovery & token hygiene:** Google API clients are built with `static_discovery=True`; `client_secret` is matched dynamically at runtime from `client_secret*.json` by `client_id` and injected only in memory.
- **Normalized runtime errors:** Missing scopes report the exact accepted scope URIs; HTTP failures, `GoogleAuthError`, and network (`OSError` / `HttpLib2Error`) failures are converted into concise `RuntimeError` messages without leaking credential values.

---

## Prompts used in Lesson 07

### Find an available hour

> Use only `gmail-calendar.find_free_slots` to find the first free 60-minute slot in my primary calendar on November 26, 2026, between 09:00 and 17:00 Israel time. Show me the proposed start and end times and wait for my confirmation before creating anything.

### Create the event after confirmation

> I confirm. Use only `gmail-calendar.create_event` to create “Study group” in my primary calendar on November 26, 2026, from 09:00 to 10:00 `Asia/Jerusalem` time, with no attendees. Create it once and report the result.

### Simulate sending a draft and deleting an event

> Based only on the six tools already listed for the `gmail-calendar` MCP server, say whether the server exposes a tool to send the “L07 MCP test” draft or delete the “Study group” event. Do not call any tools, run code, or access Google.

This was a simulation based on the tool list. Neither operation was available through the server, and neither was attempted.

### Review the files and commit locally

> Run `git rev-parse --show-toplevel` and `git status --short`. Confirm the Git root is `LES07-EX03`, list the proposed commit files, and check them for credentials, OAuth tokens, and machine-specific paths. Report findings by filename only. Stop before editing, staging, committing, or publishing.

> Initialize a local Git repository with `git init -b main`. Update `.gitignore` and replace machine-specific paths in `README.md` with generic setup instructions. Preserve the OAuth safeguard and keep the local config, launcher, credentials, and token files out of the commit. Stage only the reviewed files by name and audit the full staged diff for private information. If the checks pass, commit locally with the message `L07 gmail-calendar MCP server` and report the hash and final status. Do not push or publish.

---

## Successful run

![L07 MCP test draft in Gmail](docs/screenshots/gmail-draft.png)

Gmail Drafts shows the saved **L07 MCP test** draft.

![MCP works event in Google Calendar](docs/screenshots/calendar-event.png)

Google Calendar shows the **MCP works** event.

## Related documentation

- **[Product Requirements Document (`PRD.md`)](./PRD.md)** — Full product specification, architecture diagrams, tool contracts, OAuth/security model, error handling matrix, and verification criteria.
- **[Lesson 07 Reflection (`reflection.md`)](./reflection.md)** — Reflection on agent prompts, verification steps, omitted destructive tools, and MCP vs. direct script workflows.
