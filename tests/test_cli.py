import os
import tempfile
from pathlib import Path

from holiday import cli
from holiday.config import Season

SEASONS = [
    Season("halloween", "09-15", "10-31", "pools/h.txt", ()),
    Season("christmas", "11-01", "01-01", "pools/c.txt", ()),
]


def test_effective_state_override_wins():
    with tempfile.TemporaryDirectory() as d:
        os.environ["HOLIDAY_DIR"] = d
        try:
            cli.set_override("christmas")
            assert cli.effective_state(SEASONS, 7, 4) == "christmas"
            cli.set_override(None)
            assert cli.effective_state(SEASONS, 7, 4) == "off"
        finally:
            del os.environ["HOLIDAY_DIR"]


def test_override_round_trip():
    # set_override writes verbatim and clears on None. Validation against the
    # configured season set is the `force` command's job, not set_override's.
    with tempfile.TemporaryDirectory() as d:
        os.environ["HOLIDAY_DIR"] = d
        try:
            cli.set_override("christmas")
            assert cli.read_override() == "christmas"
            cli.set_override(None)
            assert cli.read_override() == ""
        finally:
            del os.environ["HOLIDAY_DIR"]


def test_status_dict_shape():
    with tempfile.TemporaryDirectory() as d:
        os.environ["HOLIDAY_DIR"] = d
        try:
            st = cli.status_dict(SEASONS, 12, 25)
            assert st["calendar"] == "christmas"
            assert st["effective"] == "christmas"
            assert st["next"]["season"] == "off"
            assert st["next"]["date"] == "01-02"
        finally:
            del os.environ["HOLIDAY_DIR"]


def register(suite):
    suite.check("cli.effective_state_override_wins", test_effective_state_override_wins)
    suite.check("cli.override_round_trip", test_override_round_trip)
    suite.check("cli.status_dict_shape", test_status_dict_shape)
