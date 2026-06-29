"""CLI for batocera-holidays. Stdlib only.

Commands: status [--json] | preview <season> | force <season> [--no-restart]
          | auto [--no-restart] | apply [--no-restart] | discover <season>
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import config, discover, engine, es, schedule

VALID_EXTRA = ("off",)


def _today() -> tuple[int, int]:
    t = date.today()
    return t.month, t.day


def read_state() -> str:
    try:
        return config.state_file().read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def write_state(name: str) -> None:
    f = config.state_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(name + "\n", encoding="utf-8")


def read_override() -> str:
    try:
        return config.override_file().read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def set_override(name: str | None) -> None:
    f = config.override_file()
    if name is not None:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(name + "\n", encoding="utf-8")
    else:
        try:
            f.unlink()
        except OSError:
            pass


def effective_state(seasons, mm, dd) -> str:
    return read_override() or schedule.active_season(seasons, mm, dd)


def status_dict(seasons, mm, dd) -> dict:
    ovr = read_override()
    cal = schedule.active_season(seasons, mm, dd)
    nm, nd, ns = schedule.next_transition(seasons, mm, dd)
    return {
        "applied": read_state(),
        "calendar": cal,
        "override": ovr,
        "effective": ovr or cal,
        "next": {"date": f"{nm:02d}-{nd:02d}", "season": ns},
    }


def _log(msg: str) -> None:
    print(msg)
    try:
        lf = config.log_file()
        lf.parent.mkdir(parents=True, exist_ok=True)
        with lf.open("a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except OSError:
        pass


def _valid_names(seasons) -> set[str]:
    return {s.name for s in seasons} | set(VALID_EXTRA)


def _apply(target: str, seasons, no_restart: bool) -> int:
    base = config.seasons_toml().resolve().parent
    res = engine.apply_edits(target, seasons, config.roms_dir(), base)
    write_state(target)
    _log(f"applied {target}: shown={res['shown']} hidden={res['hidden']} "
         f"changed={res['changed_files'] or 'none'}")
    if res["changed_files"] and not no_restart:
        es.sigkill_es(_log)
    elif res["changed_files"]:
        _log("gamelists changed; ES restart deferred (--no-restart).")
    return 0


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    p = argparse.ArgumentParser(prog="holiday")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status").add_argument("--json", action="store_true")
    sub.add_parser("preview").add_argument("season")
    for name in ("force",):
        sp = sub.add_parser(name)
        sp.add_argument("season")
        sp.add_argument("--no-restart", action="store_true")
    for name in ("auto", "apply"):
        sub.add_parser(name).add_argument("--no-restart", action="store_true")
    sub.add_parser("discover").add_argument("season")

    args = p.parse_args(argv)

    try:
        seasons = config.load_seasons(config.seasons_toml())
    except config.ConfigError as e:
        print(f"config error: {e}", file=sys.stderr)
        return 2

    mm, dd = _today()

    if args.cmd == "status":
        st = status_dict(seasons, mm, dd)
        if args.json:
            print(json.dumps(st))
        else:
            print(f"applied:   {st['applied'] or '(none)'}")
            print(f"calendar:  {st['calendar']}")
            print(f"override:  {st['override'] or '(none)'}")
            print(f"effective: {st['effective']}")
            print(f"next:      {st['next']['season']} on {st['next']['date']}")
        return 0

    if args.cmd == "preview":
        if args.season not in {s.name for s in seasons}:
            print(f"unknown season: {args.season}", file=sys.stderr)
            return 2
        season = next(s for s in seasons if s.name == args.season)
        base = config.seasons_toml().resolve().parent
        pool = sorted(engine.load_pool(config.pool_path(season, base)))
        print(f"{season.name}: {len(pool)} pool entries")
        for entry in pool:
            system = entry.split("/", 1)[0]
            gl = config.roms_dir() / system / "gamelist.xml"
            mark = "" if gl.is_file() and entry in _gl_paths(gl, system) else "  [MISSING in gamelist]"
            print(f"  {entry}{mark}")
        return 0

    if args.cmd == "force":
        if args.season not in _valid_names(seasons):
            print(f"unknown season: {args.season}", file=sys.stderr)
            return 2
        set_override(args.season)
        return _apply(args.season, seasons, args.no_restart)

    if args.cmd == "auto":
        set_override(None)
        return _apply(schedule.active_season(seasons, mm, dd), seasons, args.no_restart)

    if args.cmd == "apply":
        return _apply(effective_state(seasons, mm, dd), seasons, args.no_restart)

    if args.cmd == "discover":
        if args.season not in {s.name for s in seasons}:
            print(f"unknown season: {args.season}", file=sys.stderr)
            return 2
        season = next(s for s in seasons if s.name == args.season)
        out = discover.discover(season, config.roms_dir(), config.seasons_toml().resolve().parent)
        print(f"wrote {out}")
        return 0

    return 2


def _gl_paths(gl: Path, system: str) -> set[str]:
    text = gl.read_text(encoding="utf-8", errors="surrogateescape")
    return {engine.normalize_path(system, m.group(1)) for m in engine.PATH_RE.finditer(text)}
