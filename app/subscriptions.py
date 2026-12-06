from datetime import datetime, timedelta, timezone
from math import ceil

TRIAL_DURATION_DAYS = 30
MONTHLY_PRICE_XOF = 1000


def subscription_for(created_at: datetime | None) -> dict[str, datetime | int | str]:
    started_at = created_at or datetime.now(timezone.utc)
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    else:
        started_at = started_at.astimezone(timezone.utc)

    ends_at = started_at + timedelta(days=TRIAL_DURATION_DAYS)
    now = datetime.now(timezone.utc)
    seconds_left = max(0, (ends_at - now).total_seconds())

    return {
        "status": "trialing" if now < ends_at else "trial_expired",
        "trial_started_at": started_at,
        "trial_ends_at": ends_at,
        "days_remaining": ceil(seconds_left / 86400),
        "monthly_price": MONTHLY_PRICE_XOF,
        "currency": "XOF",
    }
