"""api/league.py `read_league`: the 60 s memo must never hand one visitor's league to another.
Nothing here touches the network; `fetch` is replaced."""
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


def _calls(monkeypatch, lg):
    seen = []

    def fake(lid, views, swid, s2, agent=None):
        seen.append((lid, swid, s2))
        return {"n": len(seen)}

    monkeypatch.setattr(lg, "fetch", fake)
    return seen


def test_a_different_cookie_for_the_same_league_is_fetched_again(monkeypatch):
    lg = _load()
    seen = _calls(monkeypatch, lg)
    mine = {"lid": 1534545, "swid": "{A}", "s2": "good"}
    lg.read_league(mine)
    other = lg.read_league({"lid": 1534545, "swid": "{B}", "s2": "anything"})
    assert len(seen) == 2 and other == {"n": 2}


def test_a_different_swid_with_the_same_s2_is_fetched_again(monkeypatch):
    lg = _load()
    seen = _calls(monkeypatch, lg)
    lg.read_league({"lid": 7, "swid": "{A}", "s2": "x"})
    lg.read_league({"lid": 7, "swid": "{B}", "s2": "x"})
    assert len(seen) == 2


def test_the_same_credentials_still_share_the_memo(monkeypatch):
    lg = _load()
    seen = _calls(monkeypatch, lg)
    e = {"lid": 7, "swid": "{A}", "s2": "x"}
    assert lg.read_league(dict(e)) == lg.read_league(dict(e)) == {"n": 1}
    assert len(seen) == 1


def test_a_public_league_is_still_shared_between_visitors(monkeypatch):
    lg = _load()
    seen = _calls(monkeypatch, lg)
    lg.read_league({"lid": 7})
    lg.read_league({"lid": 7, "swid": None, "s2": None})
    assert len(seen) == 1


def test_the_memo_keeps_no_cookie_in_the_clear(monkeypatch):
    lg = _load()
    _calls(monkeypatch, lg)
    lg.read_league({"lid": 7, "swid": "{A}", "s2": "SECRET-S2"})
    assert "SECRET-S2" not in repr(list(lg._memo))
