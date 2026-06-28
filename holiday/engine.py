"""Regex, byte-preserving <hidden> engine for gamelist.xml. Stdlib only.

Generalizes holiday-rotation/flip.py to N config-driven seasons. Only the
<hidden> tag on pool-matched <game> blocks is ever touched; all other bytes are
preserved. Atomic write; one .bak per file before its first edit.
"""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

from .config import Season, pool_path

GAME_BLOCK_RE = re.compile(r"(<game\b[^>]*>)(.*?)(</game>)", re.S)
PATH_RE = re.compile(r"<path>([^<]+)</path>")
HIDDEN_RE = re.compile(r"<hidden>(true|false)</hidden>")


def normalize_path(system: str, raw: str) -> str:
    p = raw.strip()
    if p.startswith("./"):
        p = p[2:]
    if p.startswith("/userdata/roms/"):
        p = p[len("/userdata/roms/"):]
    if not p.startswith(f"{system}/"):
        p = f"{system}/{p}"
    return p


def load_pool(path: Path) -> set[str]:
    if not Path(path).is_file():
        return set()
    out: set[str] = set()
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            out.add(line)
    return out


def patch_block(inner: str, want_hidden: bool) -> tuple[str, bool]:
    target = "true" if want_hidden else "false"
    m = HIDDEN_RE.search(inner)
    if m:
        if m.group(1) == target:
            return inner, False
        return inner[: m.start()] + f"<hidden>{target}</hidden>" + inner[m.end():], True
    if not want_hidden:
        return inner, False  # absent == visible already
    stripped = inner.rstrip()
    trailer = inner[len(stripped):]
    return stripped + f"\n\t\t<hidden>{target}</hidden>" + trailer, True


def _systems(active: set[str], inactive: set[str]) -> set[str]:
    out: set[str] = set()
    for p in active | inactive:
        if "/" in p:
            out.add(p.split("/", 1)[0])
    return out


def _process(gl: Path, system: str, active: set[str], inactive: set[str]) -> tuple[int, int]:
    if not gl.is_file():
        return (0, 0)
    text = gl.read_text(encoding="utf-8", errors="surrogateescape")
    shown = hidden = 0
    parts: list[str] = []
    last = 0
    for m in GAME_BLOCK_RE.finditer(text):
        parts.append(text[last:m.start()])
        open_t, inner, close_t = m.group(1), m.group(2), m.group(3)
        pm = PATH_RE.search(inner)
        if pm:
            rom = normalize_path(system, pm.group(1))
            if rom in active:
                inner, ch = patch_block(inner, False)
                shown += 1 if ch else 0
            elif rom in inactive:
                inner, ch = patch_block(inner, True)
                hidden += 1 if ch else 0
        parts.append(open_t + inner + close_t)
        last = m.end()
    parts.append(text[last:])
    new_text = "".join(parts)
    if new_text == text:
        return (0, 0)
    # One-time backup, then atomic write.
    bak = gl.with_name(gl.name + f".bak-holidays-{time.strftime('%Y%m%d-%H%M%S')}")
    if not any(gl.parent.glob(gl.name + ".bak-holidays-*")):
        bak.write_text(text, encoding="utf-8", errors="surrogateescape")
    tmp = gl.with_suffix(gl.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8", errors="surrogateescape") as f:
        f.write(new_text)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(gl)
    return (shown, hidden)


def apply_edits(target: str, seasons: list[Season], roms: Path, config_base: Path) -> dict:
    active: set[str] = set()
    inactive: set[str] = set()
    for s in seasons:
        pool = load_pool(pool_path(s, config_base))
        if s.name == target:
            active |= pool
        else:
            inactive |= pool
    shown = hidden = 0
    changed: list[str] = []
    for system in sorted(_systems(active, inactive)):
        gl = Path(roms) / system / "gamelist.xml"
        v, h = _process(gl, system, active, inactive)
        if v or h:
            changed.append(system)
            shown += v
            hidden += h
    return {"shown": shown, "hidden": hidden, "changed_files": changed}
