"""api/league.py `read_league` memo: a private league is served only to the credentials that read it.

The memo used to key on (league id, bool(s2)), so for MEMO_S seconds anyone sending any non-empty
espn_s2 for that league id was handed the owner's cached body (TODO, security, 2026-11-10).
Nothing here touches the network; `fetch` is replaced."""
import importlib.util
import pathlib

REPO = pathlib.Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("league_memo_fn", REPO / "api" / "league.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _stub(lg, monkeypatch):
    calls = []

    def fake(lid, views, swid, s2, agent=None):
        calls.append((lid, swid, s2))
        return {"for": (swid, s2)}

    monkeypatch.setattr(lg, "fetch", fake)
    lg._memo.clear()
    return calls


def test_a_different_s2_does_not_get_another_visitors_cached_body(monkeypatch):
    lg = _load()
    calls = _stub(lg, monkeypatch)
    owner = lg.read_league({"lid": "1", "swid": "{A}", "s2": "owner-secret"})
    other = lg.read_league({"lid": "1", "swid": "{B}", "s2": "guess"})
    assert len(calls) == 2
    assert other != owner and other == {"for": ("{B}", "guess")}


def test_a_different_swid_with_the_same_s2_is_not_served_the_cache(monkeypatch):
    lg = _load()
    calls = _stub(lg, monkeypatch)
    lg.read_league({"lid": "1", "swid": "{A}", "s2": "s"})
    lg.read_league({"lid": "1", "swid": "{B}", "s2": "s"})
    assert len(calls) == 2


def test_the_same_credentials_still_hit_the_memo(monkeypatch):
    lg = _load()
    calls = _stub(lg, monkeypatch)
    e = {"lid": "1", "swid": "{A}", "s2": "s"}
    assert lg.read_league(e) == lg.read_league(dict(e))
    assert len(calls) == 1


def test_a_public_league_is_still_shared_across_visitors(monkeypatch):
    lg = _load()
    calls = _stub(lg, monkeypatch)
    lg.read_league({"lid": "9", "swid": None, "s2": None})
    lg.read_league({"lid": "9", "swid": "{X}", "s2": None})
    assert len(calls) == 1


def test_the_memo_key_holds_no_raw_credential(monkeypatch):
    lg = _load()
    _stub(lg, monkeypatch)
    lg.read_league({"lid": "1", "swid": "{A}", "s2": "owner-secret"})
    assert "owner-secret" not in repr(list(lg._memo))
