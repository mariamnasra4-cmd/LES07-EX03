"""Load the existing OAuth grant and authorize each Google operation."""

import json
import os
from contextlib import contextmanager
from pathlib import Path

from google.auth.exceptions import GoogleAuthError
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from httplib2 import HttpLib2Error

AUTH = "https://www.googleapis.com/auth/"
GMAIL_READ = ("gmail.readonly", "gmail.modify", "https://mail.google.com/")
GMAIL_DRAFT = ("gmail.compose", "gmail.modify", "https://mail.google.com/")
CALENDAR_READ = (
    "calendar.events.readonly", "calendar.events", "calendar.readonly",
    "calendar", "calendar.events.owned", "calendar.events.owned.readonly",
)
CALENDAR_FREE = (
    "calendar.freebusy", "calendar.events.freebusy", "calendar.readonly", "calendar",
)
CALENDAR_WRITE = ("calendar.events.owned", "calendar.events", "calendar")
AVAILABILITY_SCOPE = AUTH + CALENDAR_FREE[0]


def availability_token_path():
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data or not Path(local_app_data).is_absolute():
        raise RuntimeError("Set LOCALAPPDATA to an absolute local directory.")
    path = (Path(local_app_data) / "Lesson07" / "GoogleOAuth" / "availability-token.json").resolve()
    if path.is_relative_to(Path(__file__).resolve().parent) or any(
        part.casefold().startswith("onedrive") for part in path.parts
    ):
        raise RuntimeError("The availability token must be outside OneDrive and the project.")
    return path


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    raise RuntimeError("Unable to read the OAuth files in GOOGLE_PRIVATE_DIR.")


def missing_permission(tool, accepted):
    return RuntimeError(f"{tool} requires one of these OAuth scopes: {', '.join(accepted)}")


def credentials_for(tool, scopes):
    directory = os.environ.get("GOOGLE_PRIVATE_DIR")
    if not directory or not Path(directory).is_absolute():
        raise RuntimeError("Set GOOGLE_PRIVATE_DIR to the absolute path of your private OAuth folder.")
    folder = Path(directory)
    if folder.resolve().is_relative_to(Path(__file__).resolve().parent):
        raise RuntimeError("GOOGLE_PRIVATE_DIR must be outside the project.")
    token_path = folder / "token.json"
    if tool == "find_free_slots":
        token_path = availability_token_path()
        if not token_path.is_file():
            raise RuntimeError("Run setup_lesson07_oauth.py to authorize calendar availability.")
    token = read_json(token_path)
    granted = token.get("scopes") or token.get("scope") or []
    if isinstance(granted, str):
        granted = granted.split()
    if not isinstance(granted, list) or not all(isinstance(scope, str) for scope in granted):
        raise RuntimeError("The saved OAuth scope list is invalid.")
    accepted = tuple(scope if scope.startswith("https://") else AUTH + scope for scope in scopes)
    if not set(granted).intersection(accepted):
        raise missing_permission(tool, accepted)

    for path in sorted(folder.glob("client_secret*.json")):
        client_file = read_json(path)
        client = client_file.get("installed") or client_file.get("web")
        if isinstance(client, dict) and client.get("client_id") == token.get("client_id"):
            break
    else:
        raise RuntimeError("No OAuth client file matches the selected token.")

    token["client_secret"] = client.get("client_secret")
    token["token_uri"] = "https://oauth2.googleapis.com/token"
    try:
        return Credentials.from_authorized_user_info(token, scopes=granted), accepted
    except (TypeError, ValueError):
        raise RuntimeError("The saved OAuth credentials are invalid.") from None


@contextmanager
def google_service(api, tool, scopes):
    credentials, accepted = credentials_for(tool, scopes)
    version = "v1" if api == "gmail" else "v3"
    try:
        with build(api, version, credentials=credentials, static_discovery=True) as service:
            yield service
    except HttpError as error:
        if any(reason in error.content for reason in (
            b"ACCESS_TOKEN_SCOPE_INSUFFICIENT", b"insufficientPermissions",
        )):
            raise missing_permission(tool, accepted) from None
        raise RuntimeError(f"Google rejected {tool} with HTTP {error.resp.status}.") from None
    except GoogleAuthError:
        raise RuntimeError("Google could not authorize the saved OAuth grant.") from None
    except (OSError, HttpLib2Error):
        raise RuntimeError(f"Could not reach Google for {tool}.") from None
