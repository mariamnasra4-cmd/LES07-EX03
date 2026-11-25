"""Authorize a separate OAuth grant for Lesson 07 calendar availability."""

import json
import os
import re
import tomllib
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

from google_access import AVAILABILITY_SCOPE, availability_token_path

PROJECT = Path(__file__).resolve().parent
SCOPES = [AVAILABILITY_SCOPE]


def existing_oauth_folder():
    with (PROJECT / ".codex" / "config.toml").open("rb") as config_file:
        config = tomllib.load(config_file)
    args = config["mcp_servers"]["gmail-calendar"]["args"]
    launcher = Path(args[-1])
    setting = re.search(
        r'^\s*@?set\s+"?GOOGLE_PRIVATE_DIR=([^"\r\n]+)',
        launcher.read_text(encoding="utf-8-sig"),
        flags=re.IGNORECASE | re.MULTILINE,
    )
    if not setting:
        raise RuntimeError
    value = re.sub(
        r"%~dp0", lambda _: str(launcher.parent) + os.sep, setting[1].strip(),
        flags=re.IGNORECASE,
    )
    return Path(os.path.expandvars(value)).resolve()


def main():
    source = existing_oauth_folder()
    destination = availability_token_path()
    if destination.exists() or destination == (source / "token.json").resolve():
        raise SystemExit("The destination token already exists.")

    original = json.loads((source / "token.json").read_text(encoding="utf-8-sig"))
    for client_file in sorted(source.glob("client_secret*.json")):
        client = json.loads(client_file.read_text(encoding="utf-8-sig"))
        if client.get("installed", {}).get("client_id") == original["client_id"]:
            break
    else:
        raise SystemExit("The original token has no matching desktop OAuth client.")

    flow = InstalledAppFlow.from_client_config(client, SCOPES, autogenerate_code_verifier=True)
    credentials = flow.run_local_server(
        host="127.0.0.1",
        port=0,
        prompt="consent",
        include_granted_scopes="false",
        authorization_prompt_message=None,
        timeout_seconds=300,
    )
    granted = set(credentials.granted_scopes or credentials.scopes or [])
    if not credentials.refresh_token or granted != set(SCOPES):
        raise SystemExit("The requested permissions and offline access were not granted.")

    token = json.loads(credentials.to_json())
    token.pop("client_secret", None)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as token_file:
        json.dump(token, token_file)
    print(r"Saved the availability grant in %LOCALAPPDATA%\Lesson07\GoogleOAuth\availability-token.json.")


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt):
        raise SystemExit("OAuth setup did not finish. Check the client setup and consent.") from None
