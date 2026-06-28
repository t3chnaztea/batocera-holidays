"""Data-driven date -> season scheduling. Stdlib only."""
from __future__ import annotations

from datetime import date, timedelta

from .config import Season, parse_mmdd


def _key(mm: int, dd: int) -> int:
    return mm * 100 + dd


def in_window(start: str, end: str, mm: int, dd: int) -> bool:
    """Inclusive membership. When end < start the window wraps the year."""
    s = _key(*parse_mmdd(start))
    e = _key(*parse_mmdd(end))
    k = _key(mm, dd)
    if s <= e:
        return s <= k <= e
    return k >= s or k <= e


def active_season(seasons: list[Season], mm: int, dd: int) -> str:
    """Name of the first season whose window contains (mm, dd), else 'off'."""
    for s in seasons:
        if in_window(s.start, s.end, mm, dd):
            return s.name
    return "off"


def _day_after(mm: int, dd: int) -> tuple[int, int]:
    """Calendar day after (mm, dd) using a non-leap reference year, Dec 31 -> Jan 1."""
    d = date(2001, mm, dd) + timedelta(days=1)
    return d.month, d.day


def next_transition(seasons: list[Season], mm: int, dd: int) -> tuple[int, int, str]:
    """The next (month, day, season-beginning) strictly after today, wrapping."""
    # Boundaries are season starts and the day after each season end.
    boundaries: set[tuple[int, int]] = set()
    for s in seasons:
        boundaries.add(parse_mmdd(s.start))
        boundaries.add(_day_after(*parse_mmdd(s.end)))
    ordered = sorted(boundaries, key=lambda md: _key(*md))
    today = _key(mm, dd)
    after = [md for md in ordered if _key(*md) > today]
    nxt = after[0] if after else ordered[0]  # wrap to earliest
    return nxt[0], nxt[1], active_season(seasons, nxt[0], nxt[1])
