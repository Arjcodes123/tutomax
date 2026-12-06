"""Academy time zone (S2-23): "today" follows the academy's clock, not the server's.

A server in another zone (or UTC, as hosting usually is) would otherwise call 1 a.m. Karachi time still "yesterday",
and invoices would fall due, sessions would count as past and the dashboard would roll over at the wrong hour.
"""
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_TIMEZONE = "Asia/Karachi"


def valid_timezone(name: str) -> bool:
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return False
    return bool(name) and "/" in name or name == "UTC"


def zone_for(name: str | None) -> ZoneInfo:
    """The named zone; the default one if the name is empty or unknown (a bad value must never break a page)."""
    try:
        return ZoneInfo(name or DEFAULT_TIMEZONE)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return ZoneInfo(DEFAULT_TIMEZONE)


def academy_today(academy, now: datetime | None = None) -> date:
    """The calendar date at this academy right now (`now` is for tests). `academy` may be None: default zone."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(zone_for(getattr(academy, "timezone", None))).date()


def local_day_start_utc(day: date, tz_name: str | None) -> datetime:
    """Midnight of `day` in the zone, as an aware UTC time (for date filters on stored UTC times)."""
    return datetime(day.year, day.month, day.day, tzinfo=zone_for(tz_name)).astimezone(timezone.utc)


def today_for(db, user) -> date:
    """"Today" for a signed-in person: the calendar date at their academy (the Platform Admin has none: default zone)."""
    from app.models import Academy
    academy = db.get(Academy, user.academy_id) if getattr(user, "academy_id", None) else None
    return academy_today(academy)
