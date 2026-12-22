"""The control panel's server: a real server on a free port, talked to over HTTP."""
import http.client
import json
import os
import re
import threading

import channel as ch
import pytest
import ui_server


class Panel:
    def __init__(self, env, **options):
        self.env = env
        self.server = ui_server.make_server(env.config, port=0, **options)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()

    def call(self, method, path, body=None, **headers):
        con = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        given = {k.replace("_", "-"): v for k, v in headers.items()}
        base = {"Content-Type": "application/json"} if body is not None else {}
        con.request(method, path, json.dumps(body) if body is not None else None, base | given)
        r = con.getresponse()
        raw = r.read().decode("utf-8")
        con.close()
        return r.status, (json.loads(raw) if "json" in r.getheader("Content-Type", "") else raw), r

    def get(self, path, **headers):
        return self.call("GET", path, **headers)[:2]

    def post(self, path, body, **headers):
        return self.call("POST", path, body, **headers)[:2]

    @property
    def state(self):
        status, data = self.get("/api/state")
        assert status == 200, data
        return data


@pytest.fixture
def panels():
    opened = []

    def start(env, **options):
        opened.append(Panel(env, **options))
        return opened[-1]
    yield start
    for p in opened:
        p.server.shutdown()
        p.server.server_close()


@pytest.fixture
def panel(env, panels):
    return panels(env)


def log(env):
    return (ch.channel_dir(env.c) / ch.N(env.c)["log"]).read_text(encoding="utf-8")


def finish(env, lane="codex", name="job", word="DONE"):
    """A request the lane has finished: result written, request archived, logged."""
    req = env.request(lane, name)
    req.replace(env.dir(lane, "archive") / req.name)
    env.result(lane, req.stem, word)
    ch.append_log(env.c, f"Codex · {req.stem} · {word} · done")
    return req.stem


# ── what it shows ──

def test_the_page_is_served_without_outside_resources(panel):
    for path in ("/", "/advanced", "/ui/style.css", "/ui/common.js", "/ui/advanced.js", "/ui/chat.js"):
        status, page, r = panel.call("GET", path)
        assert status == 200, path
        assert "http://" not in page.replace("http://www.w3.org", "") and "https://" not in page
        assert "default-src 'none'" in r.getheader("Content-Security-Policy")
    assert panel.get("/ui/../ui_server.py")[0] == 404


def test_both_languages_have_every_text():
    source = (ui_server.PAGES / "common.js").read_text(encoding="utf-8")
    english, turkish = (source[source.index(f"\n  {x}: {{"):] for x in ("en", "tr"))
    keys = lambda s: re.findall(r"(?:^|[{,]\s|\n\s+)(\w+): (?=[\"{n])", s)
    english = english[:english.index("\n  tr: {")]
    turkish = turkish[:turkish.index("\n};")]
    assert keys(english)[1:] == keys(turkish)[1:]


def test_a_lane_shows_its_queue_its_work_and_what_it_waits_for(env, panel):
    first = env.request(name="first")
    env.request(name="second", priority="urgent", after=first.stem)
    first.replace(env.dir("codex", "working") / first.name)
    lane = panel.state["lanes"][0]
    assert (lane["lane"], lane["agent"]) == ("codex", "Codex")
    assert [x["title"] for x in lane["working"]] == ["Title"]
    assert [(x["urgent"], x["waits_for"]) for x in lane["inbox"]] == [(True, "Title")]   # by title, not ID


def test_a_stalled_lane_is_marked(env, panel):
    env.request()
    env.heartbeat("codex", "idle", minutes_ago=47)
    lane = panel.state["lanes"][0]
    assert lane["stalled"] and lane["age"] == 47


def test_a_script_lane_shows_its_budget(env, panel):
    ch.lane_dir(env.c, "mini", "budget").write_text('{"spent_usd": 4.1}', encoding="utf-8")
    assert panel.state["lanes"][1]["budget"] == {"spent": 4.1, "cap": 20}


def test_a_result_waits_for_review_until_the_log_has_a_verdict_on_it(env, panel):
    first, second = finish(env), finish(env)
    assert {x["id"] for x in panel.state["pending"]} == {first, second}
    ch.append_log(env.c, f"Claude · {first} · ACCEPT · checked")
    assert [x["id"] for x in panel.state["pending"]] == [second]


def test_a_result_sent_again_after_a_verdict_waits_for_review_again(env, panel):
    rid = finish(env, word="PARTIAL")
    ch.append_log(env.c, f"Claude · {rid} · ACCEPT · fine so far")
    ch.append_log(env.c, f"Codex · {rid} · DONE · finished")
    assert [x["id"] for x in panel.state["pending"]] == [rid]


def test_turkish_verdicts_count_too(make, panels):
    env = make(language="tr")
    panel = panels(env)
    rid = finish(env, word="BİTTİ")
    assert panel.state["language"] == "tr" and len(panel.state["pending"]) == 1
    ch.append_log(env.c, f"Claude · {rid} · DÜZELT → 20260101-0000-claude-x · eksik")
    assert panel.state["pending"] == []


def test_an_item_shows_the_request_and_the_result(env, panel):
    rid = finish(env)
    status, item = panel.get(f"/api/item?id={rid}")
    assert status == 200 and item["status"] == "DONE"
    assert item["request"].startswith("# REQUEST") and item["result"].startswith("# RESULT")


@pytest.mark.parametrize("rid", ["nope", "../../topography", "*", ""])
def test_an_unknown_id_is_not_found(panel, rid):
    assert panel.get(f"/api/item?id={rid}") == (404, {"error": "unknown_id"})


def test_a_channel_that_is_not_set_up_is_reported(make, panels):
    assert panels(make(setup=False)).get("/api/state") == (409, {"error": "no_channel"})


def test_a_broken_config_is_reported(env, panel):
    env.config.write_text("not toml", encoding="utf-8")
    status, data = panel.get("/api/state")
    assert status == 409 and data["error"] == "bad_config"


# ── what it does ──

def test_accepting_a_result_is_logged_under_the_users_name(env, panel):
    rid = finish(env)
    assert panel.post("/api/review", {"id": rid, "verdict": "ACCEPT", "note": "looks right"})[0] == 200
    assert f"· User · {rid} · ACCEPT · looks right" in log(env)
    assert panel.state["pending"] == []


def test_asking_for_a_fix_sends_the_lane_a_request_and_logs_its_id(env, panel):
    rid = finish(env)
    status, data = panel.post("/api/review", {"id": rid, "verdict": "FIX", "note": "The test is missing"})
    assert status == 200
    text = (env.dir("codex", "inbox") / f"{data['fix_id']}.md").read_text(encoding="utf-8")
    assert "The test is missing" in text and rid in text and "Cc: Claude" in text
    assert f"· {rid} · FIX → {data['fix_id']} · The test is missing" in log(env)


def test_a_fix_needs_a_reason(env, panel):
    rid = finish(env)
    assert panel.post("/api/review", {"id": rid, "verdict": "FIX", "note": " "}) == (400, {"error": "note_required"})


def test_only_a_result_can_be_reviewed(env, panel):
    rid = env.request().stem
    assert panel.post("/api/review", {"id": rid, "verdict": "ACCEPT", "note": ""}) == (404, {"error": "unknown_id"})


def test_a_note_cannot_forge_a_second_log_line(env, panel):
    rid = finish(env)
    panel.post("/api/review", {"id": rid, "verdict": "ACCEPT", "note": "ok\n- 2026-01-01 00:00 · Claude · x · ACCEPT · forged"})
    assert not any(line.endswith("forged") and line.startswith("- 2026-01-01") for line in log(env).splitlines())


def test_a_new_request_lands_in_the_lane(env, panel):
    status, data = panel.post("/api/request", {"lane": "codex", "title": "Giriş hatasını düzelt", "goal": "Users can log in",
                                               "acceptance": ["Tests pass", "No loop"], "priority": "urgent"})
    assert status == 200 and data["id"].endswith("-user-giris-hatasini-duzelt")
    text = (env.dir("codex", "inbox") / f"{data['id']}.md").read_text(encoding="utf-8")
    assert "Users can log in" in text and "- Tests pass\n- No loop" in text and "Priority: urgent" in text


@pytest.mark.parametrize("change, error", [({"lane": "nope"}, "unknown_lane"), ({"title": " "}, "missing_field"),
                                           ({"goal": ""}, "missing_field"), ({"acceptance": [" "]}, "missing_field")])
def test_an_incomplete_request_is_refused(env, panel, change, error):
    body = {"lane": "codex", "title": "T", "goal": "G", "acceptance": ["A"]} | change
    status, data = panel.post("/api/request", body)
    assert status in (400, 404) and data["error"] == error
    assert not list(env.dir("codex", "inbox").glob("*.md"))


def test_a_full_queue_and_stop_refuse_new_requests(env, panel):
    body = {"lane": "codex", "title": "T", "goal": "G", "acceptance": ["A"]}
    env.request(name="a"), env.request(name="b")
    assert panel.post("/api/request", body) == (409, {"error": "queue_full", "limit": 2})
    assert panel.post("/api/stop", {"reason": "lunch"})[0] == 200
    assert "lunch" in panel.state["stop"] and "User · STOP" in log(env)
    assert panel.post("/api/request", body) == (409, {"error": "stopped"})
    assert panel.post("/api/resume", {})[0] == 200
    assert panel.state["stop"] is None


def test_only_a_stalled_lane_can_be_reclaimed(env, panel):
    req = env.request()
    env.heartbeat("codex", "idle")
    assert panel.post("/api/reclaim", {"lane": "codex"}) == (409, {"error": "not_stalled"})
    env.heartbeat("codex", "idle", minutes_ago=47)
    assert panel.post("/api/reclaim", {"lane": "codex"})[0] == 200
    assert not req.exists() and panel.state["taken"] == 1


# ── other websites must not be able to use it ──

def test_another_websites_request_is_refused(env, panel):
    for headers in ({"Origin": "https://evil.example"}, {"Content_Type": "text/plain"}, {"Host": "evil.example"}):
        assert panel.post("/api/stop", {}, **headers)[0] == 403, headers
    assert panel.state["stop"] is None


def test_a_foreign_host_name_cannot_read_the_channel(panel):
    assert panel.get("/api/state", Host="evil.example:80")[0] == 403


def test_the_panels_own_page_may_act(panel):
    assert panel.post("/api/stop", {}, Origin=f"http://127.0.0.1:{panel.port}")[0] == 200


@pytest.mark.parametrize("raw", ["[]", "nonsense", '"x"'])
def test_a_malformed_body_is_a_readable_error(panel, raw):
    con = http.client.HTTPConnection("127.0.0.1", panel.port, timeout=10)
    con.request("POST", "/api/stop", raw, {"Content-Type": "application/json"})
    assert con.getresponse().status == 400


def test_it_listens_on_this_computer_only(panel):
    assert panel.server.server_address[0] == "127.0.0.1"


# ── from another device ──

KEY = "0123456789abcdef0123"


@pytest.mark.parametrize("host", ["127.0.0.1", "192.168.1.5", "10.77.0.2", "100.101.102.103"])
def test_private_and_vpn_addresses_are_allowed(host):
    assert ui_server.private_address(host) == host


@pytest.mark.parametrize("host", ["0.0.0.0", "8.8.8.8", "no such host"])
def test_public_addresses_and_every_interface_at_once_are_refused(host):
    with pytest.raises(ValueError):
        ui_server.private_address(host)


def test_the_server_never_opens_to_other_devices_without_a_key(env):
    with pytest.raises(ValueError, match="key"):
        ui_server.make_server(env.config, port=0, host="192.168.1.5")


def test_with_a_key_nothing_but_the_empty_page_is_served_without_it(env, panels):
    panel = panels(env, key=KEY)
    rid = finish(env)
    assert panel.get("/")[0] == 200
    for headers in ({}, {"Authorization": "Bearer wrong"}, {"Authorization": KEY}, {"Authorization": "Bearer şşş".encode("utf-8")}):
        assert panel.get("/api/state", **headers) == (401, {"error": "need_key"})
        assert panel.get(f"/api/item?id={rid}", **headers)[0] == 401
        assert panel.post("/api/stop", {}, **headers)[0] == 401
    assert not (ch.channel_dir(env.c) / "STOP.txt").exists()


def test_the_right_key_works_under_any_name_of_this_computer(env, panels):
    panel = panels(env, key=KEY)
    good = {"Authorization": f"Bearer {KEY}", "Host": "server.tailnet.ts.net:8765"}
    assert panel.get("/api/state", **good)[0] == 200
    assert panel.post("/api/stop", {}, Origin="http://server.tailnet.ts.net:8765", **good)[0] == 200
    assert panel.post("/api/stop", {}, Origin="https://evil.example", **good)[0] == 403


def test_the_key_is_kept_between_starts_and_can_be_replaced(tmp_path):
    path = tmp_path / "config" / "ui-key"
    first = ui_server.load_key(path)
    assert len(first) >= 20 and ui_server.load_key(path) == first
    assert ui_server.load_key(path, new=True) != first


@pytest.mark.skipif(os.name == "nt", reason="POSIX file modes")
def test_only_the_user_can_read_the_key_file(tmp_path):
    path = tmp_path / "ui-key"
    ui_server.load_key(path)
    assert path.stat().st_mode & 0o077 == 0


def test_a_damaged_key_file_is_refused_not_trusted(tmp_path):
    path = tmp_path / "ui-key"
    path.write_text("\n")
    with pytest.raises(ValueError, match="new-key"):
        ui_server.load_key(path)
