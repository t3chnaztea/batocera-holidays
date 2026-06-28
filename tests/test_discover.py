import csv
import tempfile
from pathlib import Path

from holiday import discover
from holiday.config import Season

GL = """<?xml version="1.0"?>
<gameList>
\t<game><path>./Zombie Town (USA).zip</path><name>Zombie Town</name><hidden>true</hidden></game>
\t<game><path>./Soccer (USA).zip</path><name>Soccer</name></game>
</gameList>
"""


def test_scan_text_matches_keyword():
    rows = discover.scan_text("nes", GL, ["zombie", "ghost"])
    assert len(rows) == 1
    r = rows[0]
    assert r["system"] == "nes"
    assert r["name"] == "Zombie Town"
    assert r["hidden"] == "true"
    assert r["rom_path"] == "nes/Zombie Town (USA).zip"
    assert "zombie" in r["keywords_matched"]


def test_discover_writes_csv():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "roms" / "nes").mkdir(parents=True)
        (tmp / "roms" / "nes" / "gamelist.xml").write_text(GL, encoding="utf-8")
        season = Season("halloween", "09-15", "10-31", "pools/h.txt", ("zombie",))
        out = discover.discover(season, tmp / "roms", tmp)
        assert out.name == "halloween-candidates.csv"
        with out.open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 1
        assert rows[0]["name"] == "Zombie Town"


def register(suite):
    suite.check("discover.scan_text_matches_keyword", test_scan_text_matches_keyword)
    suite.check("discover.writes_csv", test_discover_writes_csv)
