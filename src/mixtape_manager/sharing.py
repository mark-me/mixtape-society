"""
Whether a mixtape is shared: listeners with its link can play it, until the owner withdraws it
or the time it was shared for is over.

A mixtape keeps this in its field "sharing":

- no field: shared, without an end. Every mixtape saved before sharing could end has none, so
  the links given away for it keep working
- {"until": "2026-12-17T21:30:00"}: shared until then, in the server's local time, as the
  mixtape's other times are
- {"withdrawn": true}: not shared
"""

from datetime import datetime, timedelta

# How long the owner can share a mixtape for, in days; None is without an end
TERMS: dict[str, int | None] = {"forever": None, "day": 1, "week": 7, "month": 30}


def share_state(mixtape: dict, now: datetime | None = None) -> dict:
    """
    Tells whether a mixtape is shared now, and until when.

    Args:
        mixtape: The mixtape, as it is saved.
        now: The time to judge it at; the current time if not given.

    Returns:
        dict: "shared" (bool), "until" (an ISO time, or None for no end) and, when it is not
        shared, "reason": "withdrawn" or "expired".
    """
    sharing = mixtape.get("sharing")
    if not isinstance(sharing, dict):
        return {"shared": True, "until": None}
    if sharing.get("withdrawn"):
        return {"shared": False, "until": None, "reason": "withdrawn"}
    until = _parse_time(sharing.get("until"))
    if until is None:
        return {"shared": True, "until": None}
    if until <= (now or datetime.now()):
        return {"shared": False, "until": until.isoformat(), "reason": "expired"}
    return {"shared": True, "until": until.isoformat()}


def is_shared(mixtape: dict, now: datetime | None = None) -> bool:
    """
    Tells whether listeners can play a mixtape now.

    Args:
        mixtape: The mixtape, as it is saved.
        now: The time to judge it at; the current time if not given.

    Returns:
        bool: True if it is shared.
    """
    return share_state(mixtape, now)["shared"]


def sharing_for(term: str | None, now: datetime | None = None) -> dict | None:
    """
    Makes the "sharing" field for what the owner picked.

    Args:
        term: A key of TERMS to share the mixtape for that long, or None to withdraw it.
        now: The time the term starts; the current time if not given.

    Returns:
        dict | None: The field to save, or None when the mixtape is shared without an end
        and has no field.

    Raises:
        ValueError: If the term is not one of TERMS.
    """
    if term is None:
        return {"withdrawn": True}
    if term not in TERMS:
        raise ValueError(f"Unknown term to share for: {term!r}")
    days = TERMS[term]
    if days is None:
        return None
    until = (now or datetime.now()) + timedelta(days=days)
    return {"until": until.isoformat(timespec="seconds")}


def _parse_time(value) -> datetime | None:
    """Reads a saved time, or None for anything that isn't one."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    # A time with a zone is compared in the server's local time, as the others are
    return parsed.astimezone().replace(tzinfo=None) if parsed.tzinfo else parsed
