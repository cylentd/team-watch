"""chatSend after a network failure (audit 2026-11-10, item (a)): a thrown fetch must not leave the unanswered
question in the log, or the next send posts two user turns in a row and the server drops the history.

chatSend is async and `node_js` is synchronous only, so this runs the real surface/chat/chat.js in a Node vm
of its own with a stub page: no browser, no network."""
import json
import pathlib
import shutil
import subprocess

import pytest

SRC = pathlib.Path(__file__).resolve().parents[1] / "design" / "src" / "js" / "surface" / "chat" / "chat.js"

RUNNER = r"""
const vm = require("vm"), fs = require("fs");
const mode = process.argv[2];
const el = () => new Proxy(function(){}, {get: (_, k) => k === "classList" ? {toggle(){}} : el(),
  set(){ return true; }, apply(){ return undefined; }});
const store = {"tw-chat-pass": "pw"};
const sandbox = {
  console, JSON, Date, Math, parseInt, String, Promise, Error,
  t: k => k, esc: s => String(s),
  chatContext: () => [], wireChat(){},
  document: {getElementById: () => el(), querySelector: () => null},
  localStorage: {getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = v; }, removeItem: k => { delete store[k]; }},
  fetch: async () => { if (mode === "throw") throw new TypeError("offline");
                       return {ok: true, json: async () => ({answer: "A"})}; },
};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(process.argv[3], "utf8") + "\nthis.__s = {chatSend, log: () => CHAT_LOG, err: () => CHAT_ERR};", sandbox);
(async () => {
  await sandbox.__s.chatSend("first");
  console.log(JSON.stringify({log: sandbox.__s.log(), err: sandbox.__s.err()}));
})();
"""


def run(mode, tmp_path):
    node = shutil.which("node")
    assert node, "node is not on PATH"
    runner = tmp_path / "run.js"
    runner.write_text(RUNNER, encoding="utf-8")
    out = subprocess.run([node, str(runner), mode, str(SRC)], capture_output=True, text=True, timeout=20)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_a_network_failure_leaves_no_unanswered_question_behind(tmp_path):
    r = run("throw", tmp_path)
    assert r["err"] == "chat.error.network"
    assert r["log"] == []


def test_an_answer_keeps_both_turns(tmp_path):
    r = run("ok", tmp_path)
    assert r["err"] == ""
    assert [m["role"] for m in r["log"]] == ["user", "assistant"]
