"""api/league.py's 60 s memo must never hand one visitor's private league to another.

Before: the memo key was (league id, bool(s2)), so any non-empty s2 read the owner's cached body."""
import importlib.util
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "api"))


def _load():
    spec = importlib.util.spec_from_file_location("league_memo_fn", REPO / "api" / "league.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _counting(lg, monkeypatch):
    calls = []

    def fake(lid, views, swid, s2, agent=None):
        calls.append((lid, swid, s2))
        return {"for": s2}

    monkeypatch.setattr(lg, "fetch", fake)
    return calls


def test_a_second_visitor_with_another_s2_reads_espn_again(monkeypatch):
    lg = _load()
    calls = _counting(lg, monkeypatch)
    owner = lg.read_league({"lid": 7, "swid": "{A}", "s2": "owner-s2"})
    other = lg.read_league({"lid": 7, "swid": "{B}", "s2": "guess"})
    assert len(calls) == 2
    assert owner == {"for": "owner-s2"} and other == {"for": "guess"}


def test_the_same_credentials_still_share_the_memo(monkeypatch):
    lg = _load()
    calls = _counting(lg, monkeypatch)
    lg.read_league({"lid": 7, "swid": "{A}", "s2": "owner-s2"})
    lg.read_league({"lid": 7, "swid": "{A}", "s2": "owner-s2"})
    assert len(calls) == 1


def test_the_same_s2_with_another_swid_is_another_visitor(monkeypatch):
    lg = _load()
    calls = _counting(lg, monkeypatch)
    lg.read_league({"lid": 7, "swid": "{A}", "s2": "s"})
    lg.read_league({"lid": 7, "swid": "{B}", "s2": "s"})
    assert len(calls) == 2


def test_a_public_league_is_still_memoised_for_everyone(monkeypatch):
    lg = _load()
    calls = _counting(lg, monkeypatch)
    lg.read_league({"lid": 9, "swid": None, "s2": None})
    lg.read_league({"lid": 9, "swid": None, "s2": None})
    assert len(calls) == 1


def test_the_memo_key_holds_no_raw_cookie(monkeypatch):
    lg = _load()
    _counting(lg, monkeypatch)
    lg.read_league({"lid": 7, "swid": "{A}", "s2": "owner-s2-secret"})
    assert "owner-s2-secret" not in repr(list(lg._memo))
