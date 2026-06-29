import contextlib
import os
import tempfile
from pathlib import Path

from holiday import cli
from holiday.config import Season

SEASONS = [
    Season("halloween", "09-15", "10-31", "pools/h.txt", ()),
    Season("christmas", "11-01", "01-01", "pools/c.txt", ()),
]

_ENV_KEYS = ("SEASONS_TOML", "ROMS_DIR", "HOLIDAY_DIR")


@contextlib.contextmanager
def _env(**overrides):
    """Set env vars for the block, saving and restoring any prior values so a
    real-hardware environment is never clobbered."""
    saved = {k: os.environ.get(k) for k in _ENV_KEYS}
    try:
        for k, v in overrides.items():
            os.environ[k] = v
        yield
    finally:
        for k, prev in saved.items():
            if prev is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = prev


def _write_config(root: Path) -> Path:
    """Build a minimal valid config tree under root; return the seasons.toml path."""
    pools = root / "pools"
    pools.mkdir(parents=True, exist_ok=True)
    (pools / "h.txt").write_text("snes/spooky.zip\n", encoding="utf-8")
    (pools / "c.txt").write_text("snes/santa.zip\n", encoding="utf-8")
    toml = root / "seasons.toml"
    toml.write_text(
        '[[season]]\n'
        'name = "halloween"\n'
        'start = "09-15"\n'
        'end = "10-31"\n'
        'pool = "pools/h.txt"\n\n'
        '[[season]]\n'
        'name = "christmas"\n'
        'start = "11-01"\n'
        'end = "01-01"\n'
        'pool = "pools/c.txt"\n',
        encoding="utf-8",
    )
    return toml


def test_effective_state_override_wins():
    with tempfile.TemporaryDirectory() as d:
        with _env(HOLIDAY_DIR=d):
            cli.set_override("christmas")
            assert cli.effective_state(SEASONS, 7, 4) == "christmas"
            cli.set_override(None)
            assert cli.effective_state(SEASONS, 7, 4) == "off"


def test_override_round_trip():
    # set_override writes verbatim and clears on None. Validation against the
    # configured season set is the `force` command's job, not set_override's.
    with tempfile.TemporaryDirectory() as d:
        with _env(HOLIDAY_DIR=d):
            cli.set_override("christmas")
            assert cli.read_override() == "christmas"
            cli.set_override(None)
            assert cli.read_override() == ""


def test_status_dict_shape():
    with tempfile.TemporaryDirectory() as d:
        with _env(HOLIDAY_DIR=d):
            st = cli.status_dict(SEASONS, 12, 25)
            assert st["calendar"] == "christmas"
            assert st["effective"] == "christmas"
            assert st["next"]["season"] == "off"
            assert st["next"]["date"] == "01-02"


def test_main_force_accepts_off():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        toml = _write_config(root)
        roms = root / "roms"
        roms.mkdir()
        with _env(SEASONS_TOML=str(toml), ROMS_DIR=str(roms),
                  HOLIDAY_DIR=str(root / "h")):
            assert cli.main(["force", "off", "--no-restart"]) == 0


def test_main_preview_rejects_off():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        toml = _write_config(root)
        roms = root / "roms"
        roms.mkdir()
        with _env(SEASONS_TOML=str(toml), ROMS_DIR=str(roms),
                  HOLIDAY_DIR=str(root / "h")):
            assert cli.main(["preview", "off"]) == 2


def test_main_preview_rejects_unknown():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        toml = _write_config(root)
        roms = root / "roms"
        roms.mkdir()
        with _env(SEASONS_TOML=str(toml), ROMS_DIR=str(roms),
                  HOLIDAY_DIR=str(root / "h")):
            assert cli.main(["preview", "bogus"]) == 2


def test_main_discover_rejects_unknown():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        toml = _write_config(root)
        roms = root / "roms"
        roms.mkdir()
        with _env(SEASONS_TOML=str(toml), ROMS_DIR=str(roms),
                  HOLIDAY_DIR=str(root / "h")):
            assert cli.main(["discover", "bogus"]) == 2


def register(suite):
    suite.check("cli.effective_state_override_wins", test_effective_state_override_wins)
    suite.check("cli.override_round_trip", test_override_round_trip)
    suite.check("cli.status_dict_shape", test_status_dict_shape)
    suite.check("cli.main_force_accepts_off", test_main_force_accepts_off)
    suite.check("cli.main_preview_rejects_off", test_main_preview_rejects_off)
    suite.check("cli.main_preview_rejects_unknown", test_main_preview_rejects_unknown)
    suite.check("cli.main_discover_rejects_unknown", test_main_discover_rejects_unknown)
