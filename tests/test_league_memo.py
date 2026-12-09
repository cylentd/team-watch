"""The 60 s league memo must never hand one visitor's private league to another (TODO: SECURITY).

It was keyed on (league id, "has any espn_s2"), so any non-empty cookie got the owner's cached body.
"""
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


lg = _load()


def _counting_fetch(monkeypatch):
    calls = []

    def fake(lid, views, swid, s2, agent=None):
        calls.append((lid, swid, s2))
        return {"for": s2}
    monkeypatch.setattr(lg, "fetch", fake)
    lg._memo.clear()
    return calls


def test_a_different_s2_never_gets_anothers_cached_body(monkeypatch):
    calls = _counting_fetch(monkeypatch)
    owner = lg.read_league({"lid": 1, "swid": "{A}", "s2": "owner-cookie"})
    other = lg.read_league({"lid": 1, "swid": "{B}", "s2": "guess"})
    assert owner == {"for": "owner-cookie"}
    assert other == {"for": "guess"}
    assert len(calls) == 2


def test_the_same_credentials_still_share_the_memo(monkeypatch):
    calls = _counting_fetch(monkeypatch)
    e = {"lid": 1, "swid": "{A}", "s2": "owner-cookie"}
    lg.read_league(e)
    lg.read_league(dict(e))
    assert len(calls) == 1


def test_a_public_league_is_still_shared_across_visitors(monkeypatch):
    calls = _counting_fetch(monkeypatch)
    lg.read_league({"lid": 7, "swid": None, "s2": None})
    lg.read_league({"lid": 7, "swid": None, "s2": None})
    assert len(calls) == 1


def test_the_memo_key_holds_no_raw_cookie(monkeypatch):
    _counting_fetch(monkeypatch)
    lg.read_league({"lid": 1, "swid": "{A}", "s2": "owner-cookie"})
    assert "owner-cookie" not in repr(list(lg._memo))
