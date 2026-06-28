"""SIGKILL EmulationStation so its save-on-exit can't clobber our gamelist edits.
The ES wrapper auto-respawns. Stdlib only."""
from __future__ import annotations

import subprocess


def sigkill_es(log=print) -> int:
    try:
        proc = subprocess.run(
            ["pgrep", "-f", "^emulationstation "],
            capture_output=True, text=True, check=False,
        )
        pids = [p for p in proc.stdout.split() if p.strip().isdigit()]
        if not pids:
            log("ES not running; no SIGKILL needed (wrapper picks up changes on next start).")
            return 0
        for pid in pids:
            subprocess.run(["kill", "-9", pid], check=False)
        log(f"SIGKILL'd ES pid(s): {' '.join(pids)} (wrapper will respawn).")
        return len(pids)
    except Exception as e:  # noqa: BLE001
        log(f"SIGKILL failed: {e}")
        return 0
