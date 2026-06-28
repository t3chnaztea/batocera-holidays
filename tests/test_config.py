import tempfile
from pathlib import Path

from holiday import config


def _write(tmp: Path, body: str) -> Path:
    p = tmp / "seasons.toml"
    p.write_text(body, encoding="utf-8")
    return p


def test_parse_mmdd_ok():
    assert config.parse_mmdd("09-15") == (9, 15)
    assert config.parse_mmdd("01-01") == (1, 1)


def test_parse_mmdd_rejects_bad():
    for bad in ("9-15", "13-01", "02-30", "ab-cd", "0915", ""):
        try:
            config.parse_mmdd(bad)
            raise AssertionError(f"expected ValueError for {bad!r}")
        except ValueError:
            pass


def test_load_seasons_ok():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "pools").mkdir()
        (tmp / "pools" / "h.txt").write_text("nes/Spooky (USA).zip\n")
        p = _write(tmp, '''
[[season]]
name = "halloween"
start = "09-15"
end = "10-31"
pool = "pools/h.txt"
keywords = ["spook", "zombie"]
''')
        seasons = config.load_seasons(p)
        assert len(seasons) == 1
        s = seasons[0]
        assert s.name == "halloween"
        assert s.start == "09-15"
        assert s.keywords == ("spook", "zombie")


def test_load_seasons_rejects_duplicate_name():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "pools").mkdir()
        (tmp / "pools" / "h.txt").write_text("x\n")
        p = _write(tmp, '''
[[season]]
name = "x"
start = "01-01"
end = "01-02"
pool = "pools/h.txt"
[[season]]
name = "x"
start = "02-01"
end = "02-02"
pool = "pools/h.txt"
''')
        try:
            config.load_seasons(p)
            raise AssertionError("expected ConfigError")
        except config.ConfigError:
            pass


def test_load_seasons_rejects_missing_pool():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        p = _write(tmp, '''
[[season]]
name = "x"
start = "01-01"
end = "01-02"
pool = "pools/nope.txt"
''')
        try:
            config.load_seasons(p)
            raise AssertionError("expected ConfigError")
        except config.ConfigError:
            pass


def register(suite):
    suite.check("config.parse_mmdd_ok", test_parse_mmdd_ok)
    suite.check("config.parse_mmdd_rejects_bad", test_parse_mmdd_rejects_bad)
    suite.check("config.load_seasons_ok", test_load_seasons_ok)
    suite.check("config.load_seasons_rejects_duplicate_name", test_load_seasons_rejects_duplicate_name)
    suite.check("config.load_seasons_rejects_missing_pool", test_load_seasons_rejects_missing_pool)
