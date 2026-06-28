"""Config + path resolution for batocera-holidays. Stdlib only."""
from __future__ import annotations

import os
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9_-]+$")
VALID_STATE_EXTRA = ("off",)


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Season:
    name: str
    start: str   # "MM-DD"
    end: str     # "MM-DD"
    pool: str    # path relative to the config-file dir
    keywords: tuple[str, ...]


def parse_mmdd(s: str) -> tuple[int, int]:
    """'MM-DD' -> (month, day). Raises ValueError on malformed/invalid dates."""
    if not isinstance(s, str) or not re.fullmatch(r"\d{2}-\d{2}", s):
        raise ValueError(f"date must be MM-DD, got {s!r}")
    mm, dd = int(s[:2]), int(s[3:])
    if not (1 <= mm <= 12):
        raise ValueError(f"month out of range in {s!r}")
    # Day upper bound per month (non-leap; Feb capped at 29 to allow leap windows).
    maxday = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mm - 1]
    if not (1 <= dd <= maxday):
        raise ValueError(f"day out of range in {s!r}")
    return mm, dd


def holiday_dir() -> Path:
    return Path(os.environ.get("HOLIDAY_DIR", "/userdata/system/holiday"))


def roms_dir() -> Path:
    return Path(os.environ.get("ROMS_DIR", "/userdata/roms"))


def seasons_toml() -> Path:
    env = os.environ.get("SEASONS_TOML")
    return Path(env) if env else holiday_dir() / "seasons.toml"


def state_file() -> Path:
    return holiday_dir() / "state"


def override_file() -> Path:
    return holiday_dir() / "override"


def log_file() -> Path:
    return holiday_dir() / "holiday.log"


def pool_path(season: Season, base: Path) -> Path:
    return (base / season.pool).resolve()


def load_seasons(toml_path: Path) -> list[Season]:
    try:
        data = tomllib.loads(Path(toml_path).read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise ConfigError(f"config not found: {toml_path}") from e
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"invalid TOML in {toml_path}: {e}") from e

    raw = data.get("season")
    if not isinstance(raw, list) or not raw:
        raise ConfigError(f"{toml_path}: needs at least one [[season]] table")

    base = Path(toml_path).resolve().parent
    seen: set[str] = set()
    out: list[Season] = []
    for i, entry in enumerate(raw):
        where = f"{toml_path} [[season]] #{i + 1}"
        name = entry.get("name")
        if not isinstance(name, str) or not NAME_RE.fullmatch(name):
            raise ConfigError(f"{where}: name must match [a-z0-9_-]+, got {name!r}")
        if name in VALID_STATE_EXTRA:
            raise ConfigError(f"{where}: name {name!r} is reserved")
        if name in seen:
            raise ConfigError(f"{where}: duplicate season name {name!r}")
        seen.add(name)
        for key in ("start", "end"):
            val = entry.get(key)
            try:
                parse_mmdd(val)
            except (ValueError, TypeError) as e:
                raise ConfigError(f"{where}: {key}: {e}") from e
        pool = entry.get("pool")
        if not isinstance(pool, str) or not pool:
            raise ConfigError(f"{where}: pool must be a non-empty path string")
        if not (base / pool).is_file():
            raise ConfigError(f"{where}: pool file not found: {base / pool}")
        kw = entry.get("keywords", [])
        if not isinstance(kw, list) or not all(isinstance(k, str) for k in kw):
            raise ConfigError(f"{where}: keywords must be a list of strings")
        out.append(Season(name=name, start=entry["start"], end=entry["end"],
                          pool=pool, keywords=tuple(kw)))
    return out
