"""Keyword regex sweep over local gamelists -> candidates CSV for hand-pruning.
Runs ON the box (reads roms_dir directly). Stdlib only."""
from __future__ import annotations

import csv
import re
from pathlib import Path

from . import engine
from .config import Season

_GAME = re.compile(r"<game\b[^>]*>(.*?)</game>", re.S)
_NAME = re.compile(r"<name>([^<]+)</name>")
_PATH = re.compile(r"<path>([^<]+)</path>")
_HIDDEN = re.compile(r"<hidden>true</hidden>")
_FIELDS = ["system", "name", "hidden", "rom_path", "keywords_matched"]


def scan_text(system: str, gamelist_text: str, keywords: list[str]) -> list[dict]:
    pats = [(k, re.compile(re.escape(k), re.I)) for k in keywords]
    rows: list[dict] = []
    for m in _GAME.finditer(gamelist_text):
        block = m.group(1)
        nm = _NAME.search(block)
        pm = _PATH.search(block)
        if not nm or not pm:
            continue
        name = nm.group(1).strip()
        hits = [k for k, rx in pats if rx.search(name)]
        if not hits:
            continue
        rows.append({
            "system": system,
            "name": name,
            "hidden": "true" if _HIDDEN.search(block) else "false",
            "rom_path": engine.normalize_path(system, pm.group(1)),
            "keywords_matched": "|".join(hits),
        })
    return rows


def discover(season: Season, roms: Path, out_dir: Path) -> Path:
    rows: list[dict] = []
    for gl in sorted(Path(roms).glob("*/gamelist.xml")):
        system = gl.parent.name
        text = gl.read_text(encoding="utf-8", errors="surrogateescape")
        rows.extend(scan_text(system, text, list(season.keywords)))
    rows.sort(key=lambda r: (r["hidden"] != "true", r["system"], r["name"].lower()))
    out = Path(out_dir) / f"{season.name}-candidates.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=_FIELDS)
        w.writeheader()
        w.writerows(rows)
    return out
