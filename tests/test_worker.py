"""The script worker, with the API call replaced: everything else (files, budget, log) is real."""
import json
import sys
import types

import channel as ch
import pytest


class Reply:
    def __init__(self, text, stop_reason="end_turn", **usage):
        self.content = [types.SimpleNamespace(type="text", text=text)]
        self.stop_reason = stop_reason
        self.usage = types.SimpleNamespace(**{"input_tokens": 1000, "output_tokens": 1000, "cache_read_input_tokens": 0,
                                              "cache_creation_input_tokens": 0} | usage)


@pytest.fixture
def run(worker, monkeypatch):
    """run(env, reply, *flags): one pass of the worker (--once); returns the API calls it made."""
    def go(env, reply=None, *flags):
        calls = []

        class Stream:
            def __init__(self, **kw):
                calls.append(kw)

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def get_final_message(self):
                return reply

        error = lambda name: type(name, (Exception,), {})
        fake = types.SimpleNamespace(
            Anthropic=lambda api_key: types.SimpleNamespace(messages=types.SimpleNamespace(stream=Stream)),
            **{n: error(n) for n in ("AuthenticationError", "RateLimitError", "APIConnectionError",
                                     "InternalServerError", "APIStatusError")})
        monkeypatch.setitem(sys.modules, "anthropic", fake)
        monkeypatch.setenv(worker.KEY_VAR, "test")
        monkeypatch.setattr(sys, "argv", ["api-worker.py", "--config", str(env.config), "--once", *flags])
        worker.main()
        return calls
    return go


def header(env, rid):
    p = env.dir("mini", "results") / f"{rid}{ch.N(env.c)['result_suffix']}"
    return p.read_text(encoding="utf-8").splitlines()[0]


@pytest.mark.parametrize("text, stop_reason, word", [
    ("## Status\nDONE — all fine\n## Result\nx", "end_turn", "DONE"),
    ("## Status\n**DONE** — all fine\n## Result\nx", "end_turn", "DONE"),
    ("## Status: DONE\n## Result\nx", "end_turn", "DONE"),
    ("## Status\nPARTIAL — half\n## Result\nx", "end_turn", "PARTIAL"),
    ("## Status\nDONE — all\n## Result\ncut o", "max_tokens", "PARTIAL"),
    ("an answer in no format, DONE or not", "end_turn", "PARTIAL"),
    ("", "refusal", "STOPPED"),
])
def test_the_results_first_line_carries_the_status(env, run, text, stop_reason, word):
    rid = env.request("mini").stem
    run(env, Reply(text, stop_reason))
    assert header(env, rid) == f"# RESULT {rid} · {word}"


def test_a_done_script_result_satisfies_a_prerequisite(make, run):
    env = make(language="tr")
    rid = env.request("mini").stem
    run(env, Reply("## Durum\nBİTTİ — tamam\n## Sonuç\nx"))
    assert header(env, rid) == f"# SONUÇ {rid} · BİTTİ"
    assert ch.prerequisite_holds(ch.channel_dir(env.c), "tr", f"- Ön koşul: {rid} BİTTİ\n")[0]


def test_the_worker_waits_for_a_prerequisite(env, run):
    waiting = env.request("mini", after="20260101-0000-claude-never")
    assert run(env) == []
    assert waiting.exists()
    assert "waiting 20260101-0000-claude-never" in ch.lane_dir(env.c, "mini", "heartbeat").read_text(encoding="utf-8")


def test_the_worker_takes_urgent_requests_first(env, run):
    env.request("mini", "a-normal")
    urgent = env.request("mini", "b-urgent", priority="urgent").stem
    run(env, Reply("## Status\nDONE"))
    assert header(env, urgent)


def test_the_worker_uses_the_agents_own_name(env, run):
    env.request("mini")
    calls = run(env, Reply("## Status\nDONE"))
    assert "Mini" in calls[0]["system"][0]["text"]
    log = (ch.channel_dir(env.c) / "LOG.md").read_text(encoding="utf-8")
    assert "· Mini ·" in log and "Haiku" not in log


def spent(env):
    return json.loads(ch.lane_dir(env.c, "mini", "budget").read_text(encoding="utf-8"))["spent_usd"]


@pytest.mark.parametrize("model, tokens, usd", [
    ("claude-haiku-5-5", 100_000, 0.0105), ("claude-haiku-5-5", 200_000, 0.1025),
    ("claude-sonnet-5-5", 100_000, 0.21), ("claude-opus-5-5", 200_000, 0.82),
])
def test_spending_uses_the_models_own_price(make, run, model, tokens, usd):
    env = make(model=model)
    env.request("mini")
    run(env, Reply("## Status\nDONE", input_tokens=tokens))
    assert spent(env) == pytest.approx(usd)


def test_a_model_without_a_known_price_is_refused_because_the_cap_would_be_meaningless(make, run):
    env = make(model="some-new-model")
    waiting = env.request("mini")
    with pytest.raises(SystemExit) as stop:
        run(env, Reply("## Status\nDONE"))
    assert "price_usd" in str(stop.value)
    assert waiting.exists()


def test_a_price_in_the_config_makes_any_model_usable(make, run):
    env = make(model="some-new-model")
    env.config.write_text(env.config.read_text(encoding="utf-8") + "price_usd = [3.0, 15.0]\n", encoding="utf-8")
    env.request("mini")
    run(env, Reply("## Status\nDONE", input_tokens=100_000))
    assert spent(env) == pytest.approx(0.315)


def test_at_the_cap_nothing_is_sent(env, run):
    waiting = env.request("mini")
    ch.lane_dir(env.c, "mini", "budget").write_text(json.dumps({"spent_usd": 20.0, "requests": 1, "log": []}), encoding="utf-8")
    assert run(env) == []
    assert waiting.exists()


def test_stop_keeps_the_worker_from_taking_work(env, run):
    waiting = env.request("mini")
    env.topo("stop")
    assert run(env) == []
    assert waiting.exists()


def test_attachments_outside_the_allowed_roots_are_not_sent(env, run):
    secret = env.base / "secret.txt"
    secret.write_text("TOP SECRET", encoding="utf-8")
    req = env.request("mini")
    req.write_text(req.read_text(encoding="utf-8") + f"\n- Attach: {env.repo / 'free.txt'}\n- Attach: {secret}\n", encoding="utf-8")
    sent = run(env, Reply("## Status\nDONE"))[0]["messages"][0]["content"]
    assert "original" in sent and "TOP SECRET" not in sent
