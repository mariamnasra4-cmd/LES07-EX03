"""Search Gmail, read messages, and create drafts."""

from base64 import urlsafe_b64decode, urlsafe_b64encode
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser

from google_access import GMAIL_DRAFT, GMAIL_READ, google_service


def search_emails(query: str, max_results: int) -> list[dict]:
    """Search Gmail using a Gmail query and return matching message IDs."""
    if max_results < 1:
        raise ValueError("max_results must be positive.")
    results = []
    page_token = None
    with google_service("gmail", "search_emails", GMAIL_READ) as gmail:
        messages = gmail.users().messages()
        while len(results) < max_results:
            page = messages.list(
                userId="me", q=query, maxResults=min(500, max_results - len(results)),
                pageToken=page_token,
            ).execute()
            results.extend(page.get("messages", []))
            page_token = page.get("nextPageToken")
            if not page_token:
                break
    return results[:max_results]


def read_email(message_id: str) -> dict:
    """Read a Gmail message's headers and body by message ID."""
    with google_service("gmail", "read_email", GMAIL_READ) as gmail:
        result = gmail.users().messages().get(
            userId="me", id=message_id, format="raw",
        ).execute()
    raw = result["raw"]
    message = BytesParser(policy=policy.default).parsebytes(
        urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
    )
    body = message.get_body(preferencelist=("plain", "html"))
    return {
        "id": result["id"],
        "thread_id": result.get("threadId"),
        "headers": {
            name: [str(value) for value in message.get_all(name, [])]
            for name in ("From", "To", "Cc", "Subject", "Date")
        },
        "body": body.get_content() if body else "",
        "content_type": body.get_content_type() if body else None,
    }


def create_draft(to: str, subject: str, body: str) -> dict:
    """Save an email draft addressed to the given recipient."""
    message = EmailMessage(policy=policy.SMTP)
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    raw = urlsafe_b64encode(message.as_bytes()).decode("ascii")
    with google_service("gmail", "create_draft", GMAIL_DRAFT) as gmail:
        return gmail.users().drafts().create(
            userId="me", body={"message": {"raw": raw}},
        ).execute()
