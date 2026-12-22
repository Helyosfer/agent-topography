"use strict";
/* The advanced panel: every lane, reviews, the log. */
let state = null, shown = "";

function statusWord(raw) {
  const key = STATUS[raw];
  return el("span", { class: `status ${key || ""}` }, key ? T.status[key] : raw || "?");
}

function laneMood(lane) {
  const beat = lane.heartbeat;
  if (lane.stalled) return el("div", { class: "alarm" }, fill(T.seen, { t: span(lane.age) }));
  let text = beat;
  if (lane.working.length) text = T.at;
  else if (/^(idle|bos)$/.test(beat)) text = T.idle;
  if (/^(not started|henuz baslamadi)/.test(beat) || lane.age === null) return el("div", { class: "soft small" }, T.notStarted);
  if (/limit|stopped|durdu/i.test(beat.replace(/\d{8}-\d{4}-\S+/g, ""))) text = beat;
  return el("div", { class: "soft small" }, `${text}, ${fill(T.ago, { t: span(lane.age) })}`);
}

function laneEffort(lane) {
  const pick = el("select", { "aria-label": `${T.laneEffort}: ${lane.agent}`, title: T.laneEffortHint }, EFFORTS.map(e => el("option", { value: e }, T.efforts[e])));
  pick.value = lane.effort;
  pick.addEventListener("change", () => act(pick, null, () => call("/api/effort", { lane: lane.lane, effort: pick.value })));
  return el("label", { class: "lane-effort small" }, `${T.laneEffort} `, pick);
}

function chip(x) {
  return el("button", { class: "chip", onclick: () => openItem(x.id) },
    x.urgent ? el("span", { class: "urgent" }, `${T.urgent} `) : null, x.title,
    x.waits_for ? el("span", { class: "note" }, fill(T.after, { x: x.waits_for })) : null);
}

function render() {
  const s = state;
  setLanguage(s.language);
  $("to-simple").textContent = T.simple;
  const stalled = s.lanes.filter(l => l.stalled);
  const n = stalled.length + s.pending.length;
  document.title = (n ? `(${n}) ` : "") + s.project;
  $("project").textContent = s.project;
  $("stop").textContent = T.stop; $("stop").hidden = Boolean(s.stop);
  $("new").textContent = T.newRequest; $("new").disabled = Boolean(s.stop);
  $("t-waiting").textContent = T.waiting; $("t-lanes").textContent = T.lanes; $("t-log").textContent = T.log;
  $("bands").replaceChildren(...(s.stop ? [el("div", { class: "band" }, el("span", {}, fill(T.stopped, { x: s.stop.replace(/^[\d-]+ [\d:]+ · /, "") })),
    el("button", { class: "main", onclick: e => act(e.target, null, async () => { await call("/api/resume", {}); toast(T.didResume); }) }, T.resume))] : []));

  $("waiting").replaceChildren(n ? el("ul", { class: "waiting" },
    stalled.map(l => el("li", { class: "stalled" },
      el("div", { class: "what" }, el("strong", {}, fill(T.silent, { a: l.agent, t: span(l.age) })),
        el("div", { class: "small" }, T.silentWork(l.inbox.length + l.working.length))),
      el("button", { class: "danger", onclick: e => act(e.target, null, async () => { await call("/api/reclaim", { lane: l.lane }); toast(T.didTake); }) }, T.takeBack))),
    s.pending.map(p => el("li", {},
      el("div", { class: "what" }, el("strong", {}, p.title), el("div", { class: "small" }, statusWord(p.status), el("span", { class: "soft" }, `, ${p.agent}`))),
      el("button", { onclick: () => openItem(p.id), "aria-label": `${T.read}: ${p.title}` }, T.read))))
    : el("p", { class: "clear" }, T.clear));

  $("lanes").replaceChildren(
    el("div", { class: "stops", "aria-hidden": "true" }, el("span"), el("span", {}, T.queued), el("span", {}, T.working), el("span", {}, T.review)),
    ...s.lanes.map(l => {
      const review = s.pending.filter(p => p.lane === l.lane).length;
      return el("div", { class: `lane${l.stalled ? " stalled" : ""}` },
        el("div", { class: "who" }, el("strong", {}, l.agent), laneMood(l),
          l.budget ? el("div", { class: "soft small" }, fill(T.budget, { s: money(l.budget.spent), c: money(l.budget.cap) })) : null,
          l.effort ? laneEffort(l) : null),
        el("div", { class: "stop", "data-label": T.queued, role: "group", "aria-label": T.queued }, l.inbox.map(chip)),
        el("div", { class: `stop${l.working.length ? " busy" : ""}`, "data-label": T.working, role: "group", "aria-label": T.working }, l.working.map(chip)),
        el("div", { class: `stop${review ? "" : " none"}` }, el("span", { class: `count${review ? "" : " soft"}`, "data-label": T.review, "aria-label": `${T.review}: ${review}` }, String(review))));
    }),
    ...(s.taken ? [el("p", { class: "soft small" }, T.taken(s.taken))] : []),
    ...(s.lock ? [el("p", { class: "soft small" }, fill(s.lock.holder ? T.lock : T.lockFree, { r: s.lock.resource || "LOCK", h: s.lock.holder }))] : []));

  $("log").replaceChildren(...s.log.map(e => el("li", {}, el("time", {}, e.time.slice(5)), el("span", {}, e.who),
    el("span", { class: "text" }, e.id ? el("button", { class: "link", onclick: () => openItem(e.id) }, e.id.replace(/^\d{8}-\d{4}-/, "")) : null, e.id ? " " : null, e.text))));
}

async function openItem(id) {
  let x;
  try { x = await call(`/api/item?id=${encodeURIComponent(id)}`); } catch (e) { toast(explain(e)); return; }
  const dialog = $("item"), problem = el("p", { class: "problem", role: "alert" }), note = el("textarea", { id: "note" });
  const send = verdict => e => act(e.target, problem, async () => {
    await call("/api/review", { id, verdict, note: note.value });
    dialog.close(); toast(verdict === "ACCEPT" ? T.accepted : T.fixSent);
  });
  dialog.replaceChildren(el("div", { class: "box" },
    el("div", { class: "box-head" }, el("div", {}, el("h2", { id: "item-title" }, x.title), el("div", { class: "small" }, x.result ? statusWord(x.status) : null, el("span", { class: "soft" }, ` ${id}`))), closeButton(dialog)),
    el("div", { class: `papers${x.result ? "" : " single"}` }, x.request ? paper(x.request, "request") : el("p", { class: "soft" }, T.noRequest), x.result ? paper(x.result, "result") : null),
    x.result && !x.reviewed ? el("div", { class: "verdict" }, el("label", { htmlFor: "note" }, T.note, " ", el("span", { class: "soft small" }, T.noteHint)), note, problem,
      el("div", { class: "actions" }, el("button", { class: "main", onclick: send("ACCEPT") }, T.accept), el("button", { onclick: send("FIX") }, T.fix)))
      : x.result ? el("p", { class: "soft verdict" }, T.reviewed) : null));
  dialog.showModal(); dialog.scrollTop = 0;
}

function openForm(title, fields, button, work) {
  const dialog = $("form"), problem = el("p", { class: "problem", role: "alert" });
  const go = el("button", { class: button.class }, button.text);
  go.addEventListener("click", () => act(go, problem, async () => { await work(); dialog.close(); toast(button.done); }));
  dialog.replaceChildren(el("div", { class: "box" }, el("div", { class: "box-head" }, el("h2", { id: "form-title" }, title), closeButton(dialog)), fields, problem, el("div", { class: "actions" }, go)));
  dialog.showModal();
}

$("new").addEventListener("click", () => {
  const lane = el("select", {}, state.lanes.map(l => el("option", { value: l.lane, disabled: l.inbox.length >= state.queue_limit }, `${l.agent} (${l.inbox.length}/${state.queue_limit})`)));
  lane.value = (state.lanes.find(l => l.inbox.length < state.queue_limit) || state.lanes[0]).lane;
  const title = el("input", { maxLength: 120 }), goal = el("textarea"), acceptance = el("textarea"), urgent = el("input", { type: "checkbox" });
  openForm(T.newRequest, [field(T.lane, "", lane), field(T.title, "", title), field(T.goal, T.goalHint, goal), field(T.acceptance, T.acceptanceHint, acceptance),
    el("label", { class: "check" }, urgent, T.isUrgent)], { class: "main", text: T.send, done: T.sent },
  () => call("/api/request", { lane: lane.value, title: title.value, goal: goal.value, acceptance: acceptance.value.split("\n"), priority: urgent.checked ? "urgent" : "normal" }));
});
$("stop").addEventListener("click", () => {
  const reason = el("input", { maxLength: 200 });
  openForm(T.stop, [el("p", {}, T.stopExplain), field(T.reason, T.reasonHint, reason)], { class: "danger main", text: T.stop, done: T.didStop },
    () => call("/api/stop", { reason: reason.value }));
});

async function refreshAdvanced() {
  const next = await call("/api/state"), text = JSON.stringify(next);
  if (text === shown) return;   // nothing changed: keep focus and scroll where they are
  state = next; shown = text;
  render();
}
