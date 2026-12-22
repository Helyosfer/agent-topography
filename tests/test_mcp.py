import asyncio
import json

import channel as ch
import pytest

pytest.importorskip("mcp")
import mcp_server  # noqa: E402


@pytest.fixture
def call(env, monkeypatch):
    monkeypatch.setattr(mcp_server, "CONFIG", env.config)
    server = mcp_server.build()

    def go(tool, **args):
        out = asyncio.run(server.call_tool(tool, args))
        content = out[0] if isinstance(out, tuple) else out.content if hasattr(out, "content") else out  # mcp 1.x / 2.x
        return json.loads(content[0].text)
    return go


def test_a_request_goes_from_the_coordinator_through_a_lane_to_acceptance(env, call):
    rid = call("channel_request", lane="codex", name="job", title="T", goal="G", acceptance=["A"])["id"]
    took = call("channel_take", lane="codex")
    assert took["status"] == "took" and took["id"] == rid
    call("channel_submit_result", lane="codex", id=rid, status="DONE", report="## Done\nx", summary="ok")
    assert "· DONE" in call("channel_read", id=rid)["text"]
    assert "ACCEPT" in call("channel_review", id=rid, verdict="ACCEPT", note="checked")["logged"]


def test_the_exact_id_wins_over_its_numbered_sibling(env, call):
    first, second = env.request().stem, env.request().stem
    env.result("codex", first), env.result("codex", second)
    assert call("channel_read", id=first)["path"].endswith(f"{first}.RESULT.md")


def test_a_review_needs_a_result_of_that_very_request(env, call):
    first, second = env.request().stem, env.request().stem
    env.result("codex", second)
    with pytest.raises(Exception, match="No result"):
        call("channel_review", id=first, verdict="ACCEPT", note="x")


def test_work_kept_for_after_the_quota_reset_does_not_look_idle_or_stalled(env, call):
    env.request()
    rid = call("channel_take", lane="codex")["id"]
    call("channel_submit_result", lane="codex", id=rid, status="PARTIAL", report="half", summary="limit", keep_in_working=True)
    beat = ch.lane_dir(env.c, "codex", "heartbeat").read_text(encoding="utf-8")
    assert "limit" in beat.replace(rid, "")
    env.heartbeat("codex", beat.split(" ", 2)[2].strip(), minutes_ago=90)
    assert not call("channel_status")["lanes"][0]["stalled"]


def test_stop_before_setup_is_a_readable_error(env, call):
    env.config.write_text(env.config.read_text(encoding="utf-8").replace("/chan\"", "/none\""), encoding="utf-8")
    with pytest.raises(Exception, match="setup"):
        call("channel_stop")
