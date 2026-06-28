from holiday import schedule
from holiday.config import Season

SEASONS = [
    Season("halloween", "09-15", "10-31", "pools/h.txt", ()),
    Season("christmas", "11-01", "01-01", "pools/c.txt", ()),
]


def test_non_wrap_window():
    assert schedule.in_window("09-15", "10-31", 10, 1) is True
    assert schedule.in_window("09-15", "10-31", 9, 14) is False
    assert schedule.in_window("09-15", "10-31", 11, 1) is False


def test_wrap_window():
    assert schedule.in_window("11-01", "01-01", 12, 25) is True
    assert schedule.in_window("11-01", "01-01", 1, 1) is True
    assert schedule.in_window("11-01", "01-01", 1, 2) is False
    assert schedule.in_window("11-01", "01-01", 10, 31) is False


def test_boundary_days_inclusive():
    assert schedule.in_window("09-15", "10-31", 9, 15) is True
    assert schedule.in_window("09-15", "10-31", 10, 31) is True


def test_active_season():
    assert schedule.active_season(SEASONS, 10, 1) == "halloween"
    assert schedule.active_season(SEASONS, 12, 25) == "christmas"
    assert schedule.active_season(SEASONS, 1, 1) == "christmas"
    assert schedule.active_season(SEASONS, 7, 4) == "off"


def test_overlap_first_match_wins():
    overlapping = [
        Season("a", "01-01", "06-30", "pools/a.txt", ()),
        Season("b", "03-01", "03-31", "pools/b.txt", ()),
    ]
    assert schedule.active_season(overlapping, 3, 15) == "a"


def test_next_transition_wraps():
    # On Dec 25 (christmas), next boundary is Jan 2 -> off.
    mm, dd, state = schedule.next_transition(SEASONS, 12, 25)
    assert (mm, dd, state) == (1, 2, "off")
    # On Jul 4 (off), next boundary is Sep 15 -> halloween.
    assert schedule.next_transition(SEASONS, 7, 4) == (9, 15, "halloween")


def register(suite):
    suite.check("schedule.non_wrap_window", test_non_wrap_window)
    suite.check("schedule.wrap_window", test_wrap_window)
    suite.check("schedule.boundary_days_inclusive", test_boundary_days_inclusive)
    suite.check("schedule.active_season", test_active_season)
    suite.check("schedule.overlap_first_match_wins", test_overlap_first_match_wins)
    suite.check("schedule.next_transition_wraps", test_next_transition_wraps)
