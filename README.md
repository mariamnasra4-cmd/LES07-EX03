# gmail-calendar

A Python MCP server for Gmail drafts and the primary Google Calendar. It uses the [official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk/tree/v1.x) and communicates over stdio.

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
