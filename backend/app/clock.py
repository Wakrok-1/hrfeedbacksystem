"""The server runs in UTC, the plants are in Malaysia. Days and shifts are read on the plant's clock."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

PLANT_ZONE = ZoneInfo("Asia/Kuala_Lumpur")


def utcnow() -> datetime:
    """Now, with its time zone. The database columns have one too, and Python refuses to compare them without."""
    return datetime.now(timezone.utc)


def at_plant(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(PLANT_ZONE)
