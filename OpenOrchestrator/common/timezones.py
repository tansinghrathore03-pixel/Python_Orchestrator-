"""Common scheduler timezone names and IANA mappings."""

from zoneinfo import ZoneInfo


TIMEZONE_OPTIONS = {
    "UTC": "UTC",
    "IST": "Asia/Kolkata",
    "GMT": "Etc/GMT",
    "PST": "America/Los_Angeles",
    "MST": "America/Denver",
    "CST": "America/Chicago",
    "EST": "America/New_York",
}


def is_supported_timezone(name: str | None) -> bool:
    if not name:
        return False
    iana_name = TIMEZONE_OPTIONS.get(name, name)
    try:
        ZoneInfo(iana_name)
        return True
    except Exception:
        return False


def get_zone(name: str | None):
    timezone_name = name or "UTC"
    iana_name = TIMEZONE_OPTIONS.get(timezone_name, timezone_name)
    return ZoneInfo(iana_name)


def normalize_timezone(name: str | None) -> str:
    timezone_name = name or "UTC"
    if timezone_name in TIMEZONE_OPTIONS:
        return timezone_name
    for abbreviation, iana_name in TIMEZONE_OPTIONS.items():
        if timezone_name == iana_name:
            return abbreviation
    return timezone_name
