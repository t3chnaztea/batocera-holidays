#!/usr/bin/env python3
"""Headless self-test for batocera-holidays. No network, no third-party deps.

Run: python3 tests/selftest.py   (from repo root)
Exits 0 if all checks pass, 1 otherwise.
"""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

# Make the repo root importable so `import holiday.*` works from anywhere.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class Suite:
    def __init__(self) -> None:
        self.passed = 0
        self.failed = 0

    def check(self, name: str, fn) -> None:
        try:
            fn()
            self.passed += 1
        except Exception as e:  # noqa: BLE001
            self.failed += 1
            print(f"FAIL  {name}: {e}")
            traceback.print_exc()


def main() -> int:
    suite = Suite()
    # Each test module exposes register(suite). Imported lazily so a syntax
    # error in one module doesn't hide the others' results.
    import tests.test_config as t_config
    import tests.test_schedule as t_schedule
    import tests.test_engine as t_engine
    import tests.test_discover as t_discover
    import tests.test_cli as t_cli

    for mod in (t_config, t_schedule, t_engine, t_discover, t_cli):
        mod.register(suite)

    print(f"\n{suite.passed} passed, {suite.failed} failed")
    return 1 if suite.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
