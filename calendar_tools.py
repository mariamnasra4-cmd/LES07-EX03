"""Work with the primary Google Calendar in Asia/Jerusalem."""

from datetime import UTC, date as calendar_date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from google_access import CALENDAR_FREE, CALENDAR_READ, CALENDAR_WRITE, google_service

JERUSALEM = ZoneInfo("Asia/Jerusalem")
PRIMARY = "primary"


def parse_local_datetime(value):
    if "T" not in value:
        raise ValueError("Use an ISO 8601 date and time, such as 2026-11-25T14:30:00.")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is not None:
        return parsed.astimezone(JERUSALEM)
    first = parsed.replace(tzinfo=JERUSALEM)
    second = parsed.replace(tzinfo=JERUSALEM, fold=1)
    if first.utcoffset() != second.utcoffset():
        raise ValueError("Use an explicit UTC offset near a daylight saving transition.")
    return first


def list_events(days_ahead: int) -> list[dict]:
    """List upcoming primary calendar events for the next given number of days."""
    if days_ahead < 1:
        raise ValueError("days_ahead must be positive.")
    now = datetime.now(JERUSALEM)
    end = now + timedelta(days=days_ahead)
    results = []
    page_token = None
    with google_service("calendar", "list_events", CALENDAR_READ) as calendar:
        events = calendar.events()
        while True:
            page = events.list(
                calendarId=PRIMARY, timeMin=now.isoformat(), timeMax=end.isoformat(),
                timeZone=JERUSALEM.key, singleEvents=True, orderBy="startTime",
                pageToken=page_token,
            ).execute()
            results.extend(page.get("items", []))
            page_token = page.get("nextPageToken")
            if not page_token:
                return results


def find_free_slots(date: str, duration_minutes: int) -> list[dict]:
    """Find free windows on a YYYY-MM-DD date that fit the requested duration."""
    if duration_minutes < 1:
        raise ValueError("duration_minutes must be positive.")
    day = calendar_date.fromisoformat(date)
    if date != day.isoformat():
        raise ValueError("Use a YYYY-MM-DD date.")
    start = datetime.combine(day, time.min, JERUSALEM)
    end = datetime.combine(day + timedelta(days=1), time.min, JERUSALEM)
    with google_service("calendar", "find_free_slots", CALENDAR_FREE) as calendar:
        result = calendar.freebusy().query(body={
            "timeMin": start.isoformat(), "timeMax": end.isoformat(),
            "timeZone": JERUSALEM.key, "items": [{"id": PRIMARY}],
        }).execute()
    availability = result.get("calendars", {}).get(PRIMARY, {})
    if "busy" not in availability or availability.get("errors"):
        raise RuntimeError("Google did not return primary calendar availability.")

    # Compare instants in UTC so slot lengths stay correct on clock-change days.
    cursor, limit = start.astimezone(UTC), end.astimezone(UTC)
    busy = sorted(
        (datetime.fromisoformat(block["start"]).astimezone(UTC),
         datetime.fromisoformat(block["end"]).astimezone(UTC))
        for block in availability["busy"]
    )
    slots = []
    for busy_start, busy_end in [*busy, (limit, limit)]:
        gap_end = min(busy_start, limit)
        if (gap_end - cursor).total_seconds() >= duration_minutes * 60:
            slots.append({
                "start": cursor.astimezone(JERUSALEM).isoformat(),
                "end": gap_end.astimezone(JERUSALEM).isoformat(),
            })
        cursor = max(cursor, busy_end)
    return slots


def create_event(title: str, start: str, end: str, description: str) -> dict:
    """Create a primary calendar event using ISO 8601 start and end times."""
    begins, finishes = parse_local_datetime(start), parse_local_datetime(end)
    if finishes.astimezone(UTC) <= begins.astimezone(UTC):
        raise ValueError("end must be after start.")
    event = {
        "summary": title, "description": description,
        "start": {"dateTime": begins.isoformat(), "timeZone": JERUSALEM.key},
        "end": {"dateTime": finishes.isoformat(), "timeZone": JERUSALEM.key},
    }
    with google_service("calendar", "create_event", CALENDAR_WRITE) as calendar:
        return calendar.events().insert(calendarId=PRIMARY, body=event).execute()
