import re as _re
import tempfile
from pathlib import Path

from holiday import engine
from holiday.config import Season

GAMELIST = """<?xml version="1.0"?>
<gameList>
\t<game>
\t\t<path>./Spooky Game (USA).zip</path>
\t\t<name>Spooky Game</name>
\t\t<hidden>true</hidden>
\t</game>
\t<game>
\t\t<path>./Santa Game (USA).zip</path>
\t\t<name>Santa Game</name>
\t\t<hidden>true</hidden>
\t</game>
\t<game>
\t\t<path>./Normal Game (USA).zip</path>
\t\t<name>Normal Game</name>
\t</game>
</gameList>
"""


def _setup(tmp: Path):
    (tmp / "pools").mkdir()
    (tmp / "pools" / "h.txt").write_text("nes/Spooky Game (USA).zip\n")
    (tmp / "pools" / "c.txt").write_text("nes/Santa Game (USA).zip\n")
    roms = tmp / "roms"
    (roms / "nes").mkdir(parents=True)
    (roms / "nes" / "gamelist.xml").write_text(GAMELIST, encoding="utf-8")
    seasons = [
        Season("halloween", "09-15", "10-31", "pools/h.txt", ()),
        Season("christmas", "11-01", "01-01", "pools/c.txt", ()),
    ]
    return roms, seasons


def test_normalize_path():
    assert engine.normalize_path("nes", "./Spooky Game (USA).zip") == "nes/Spooky Game (USA).zip"
    assert engine.normalize_path("nes", "Spooky Game (USA).zip") == "nes/Spooky Game (USA).zip"


def test_apply_shows_target_hides_others():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        roms, seasons = _setup(tmp)
        res = engine.apply_edits("halloween", seasons, roms, tmp)
        out = (roms / "nes" / "gamelist.xml").read_text()
        assert "<path>./Spooky Game (USA).zip</path>" in out
        # Spooky shown (hidden->false), Santa hidden (already true, no change)
        assert res["shown"] == 1
        # Verify Spooky block now contains <hidden>false</hidden>
        spooky_block = _re.search(r"<game>.*?Spooky Game.*?</game>", out, _re.S).group(0)
        assert "<hidden>false</hidden>" in spooky_block


def test_untouched_block_byte_identical():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        roms, seasons = _setup(tmp)
        engine.apply_edits("halloween", seasons, roms, tmp)
        out = (roms / "nes" / "gamelist.xml").read_text()
        # The "Normal Game" block had no <hidden> and is on no pool: unchanged.
        assert "<name>Normal Game</name>\n\t</game>" in out
        assert "Normal Game (USA).zip</path>\n\t\t<name>Normal Game</name>\n\t</game>" in out


def test_idempotent_reapply():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        roms, seasons = _setup(tmp)
        engine.apply_edits("halloween", seasons, roms, tmp)
        first = (roms / "nes" / "gamelist.xml").read_text()
        res2 = engine.apply_edits("halloween", seasons, roms, tmp)
        second = (roms / "nes" / "gamelist.xml").read_text()
        assert first == second
        assert res2["changed_files"] == []


def test_backup_written_once():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        roms, seasons = _setup(tmp)
        engine.apply_edits("halloween", seasons, roms, tmp)
        baks = list((roms / "nes").glob("gamelist.xml.bak-holidays-*"))
        assert len(baks) == 1


def test_backup_once_across_switch():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        roms, seasons = _setup(tmp)
        # Two real, distinct edits: halloween shows Spooky, then christmas
        # re-hides Spooky and shows Santa. Both mutate the file, but only ONE
        # .bak may ever exist.
        r1 = engine.apply_edits("halloween", seasons, roms, tmp)
        r2 = engine.apply_edits("christmas", seasons, roms, tmp)
        assert "nes" in r1["changed_files"]
        assert "nes" in r2["changed_files"]
        baks = list((roms / "nes").glob("gamelist.xml.bak-holidays-*"))
        assert len(baks) == 1


def test_injects_hidden_when_absent():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        roms, seasons = _setup(tmp)
        # Put "Normal Game" on the christmas pool; applying halloween must hide it
        # by INJECTING <hidden>true</hidden> (it has none).
        (tmp / "pools" / "c.txt").write_text(
            "nes/Santa Game (USA).zip\nnes/Normal Game (USA).zip\n")
        engine.apply_edits("halloween", seasons, roms, tmp)
        out = (roms / "nes" / "gamelist.xml").read_text()
        normal_block = [b for b in out.split("<game>") if "Normal Game" in b][0]
        assert "<hidden>true</hidden>" in normal_block


def register(suite):
    suite.check("engine.normalize_path", test_normalize_path)
    suite.check("engine.apply_shows_target_hides_others", test_apply_shows_target_hides_others)
    suite.check("engine.untouched_block_byte_identical", test_untouched_block_byte_identical)
    suite.check("engine.idempotent_reapply", test_idempotent_reapply)
    suite.check("engine.backup_written_once", test_backup_written_once)
    suite.check("engine.backup_once_across_switch", test_backup_once_across_switch)
    suite.check("engine.injects_hidden_when_absent", test_injects_hidden_when_absent)
