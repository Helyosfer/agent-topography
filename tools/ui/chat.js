"use strict";
/* The simple panel: talk to one agent or to several in the same conversation, and choose with every
   message which one answers and how hard it thinks. */
let desk = null, deskShown = "", talk = null, effort = "", choice = null, polling = 0;
const openId = () => (location.hash.match(/^#chat=([\w-]+)$/) || [])[1] || "";
const toolOf = id => desk.tools.find(t => t.id === id);

function drawEffort() {
  const at = EFFORTS.indexOf(effort);
  $("s-effort").replaceChildren(
    el("legend", {}, `${T.effort}: ${T.efforts[effort]} `, at > 2 ? el("span", { class: "soft small" }, T.slower) : null),
    el("div", { class: "path" }, EFFORTS.map((e, i) => {
      const input = el("input", { type: "radio", name: "effort", value: e, checked: i === at, "aria-label": T.efforts[e] });
      input.addEventListener("change", () => { effort = e; drawEffort(); $("s-effort").querySelector(":checked").focus(); });
      return el("label", { class: i <= at ? "upto" : "", title: T.efforts[e] }, input, el("i"));
    })));
}

/* Who gets the next message. Its model is chosen when it joins the conversation and stays. */
function drawStart() {
  const id = openId();
  document.querySelector(".talk").classList.toggle("fresh", !id);
  const usable = desk.tools.filter(t => t.installed);
  if (!choice || !toolOf(choice.tool)?.installed) choice = { tool: (usable[0] || desk.tools[0]).id, model: "" };
  const tool = toolOf(choice.tool), joined = Boolean(id && talk?.models && tool.id in talk.models);
  const agent = el("select", {}, desk.tools.map(t => el("option", { value: t.id, disabled: !t.installed }, t.installed ? t.name : `${t.name} (${T.notInstalled})`)));
  agent.value = tool.id;
  agent.addEventListener("change", () => { choice = { tool: agent.value, model: "" }; if (!id) effort = toolOf(agent.value).effort; drawStart(); drawEffort(); });
  const model = el("select", {}, el("option", { value: "" }, T.modelDefault), tool.models.map(m => el("option", { value: m }, m)));
  model.value = choice.model;
  model.addEventListener("change", () => { choice.model = model.value; });
  $("s-start").replaceChildren(field(T.agent, "", agent), ...(joined ? [] : [field(T.model, "", model),
    el("p", { class: "soft small" }, T.onlyFolder, tool.no_commands ? ` ${T.noCommands[tool.no_commands]}` : "")]));
}

function drawDesk() {
  setLanguage(desk.language);
  document.title = desk.project;
  $("s-project").textContent = desk.project; $("s-new").textContent = T.newChat; $("s-advanced").textContent = T.advanced;
  $("s-menu").textContent = T.chats; $("s-send").textContent = T.sendMessage; $("s-stop").textContent = T.stopAnswer;
  $("s-text").placeholder = T.messageHint; document.querySelector("label[for=s-text]").textContent = T.message;
  $("s-chats").replaceChildren(...desk.chats.map(x => el("li", {},
    el("button", { ...(x.id === openId() ? { "aria-current": "page" } : {}), onclick: () => go(x.id) }, el("span", {}, x.title),
      el("span", { class: `small ${x.state === "done" ? "soft" : x.state}` }, x.tools.map(t => toolOf(t).name).join(", "), x.state === "running" ? `, ${T.thinking}` : x.state === "failed" ? " !" : "")))));
  $("s-notice").replaceChildren(...(desk.stop ? [el("div", { class: "band" }, T.errors.stopped,
      el("button", { class: "main", onclick: e => act(e.target, null, () => call("/api/resume", {})) }, T.resume))]
    : desk.at_work.length ? [el("p", { class: "soft small" }, fill(T.atWork, { x: desk.at_work.join(", ") }))] : []));
}

function answer(m, i) {
  const name = toolOf(m.tool).name, running = m.state === "running", last = m.steps[m.steps.length - 1];
  const did = [m.steps.length ? T.didCommands(m.steps.length) : "", m.files.length ? T.didFiles(m.files.length) : ""].filter(Boolean)
    .map((x, n) => n ? x[0].toLowerCase() + x.slice(1) : x).join(", ");
  const wasOpen = $("s-messages").querySelector(`details[data-i="${i}"]`)?.open;
  return el("article", { class: "answer" },
    el("div", { class: "by" }, name, el("span", { class: "soft small" }, `  ${T.effort}: ${T.efforts[m.effort].toLocaleLowerCase(desk.language)}`)),
    markup(m.text.split("\n")),
    did ? el("details", { "data-i": String(i), open: Boolean(wasOpen) }, el("summary", {}, did),
      m.steps.length ? el("ul", {}, m.steps.map(s => el("li", {}, s.ok === null ? "" : el("span", { class: s.ok ? "pass" : "miss" }, s.ok ? "✔ " : "✘ "), el("code", {}, s.text)))) : null,
      m.files.length ? el("ul", {}, m.files.map(f => el("li", {}, el("code", {}, f)))) : null) : null,
    running ? el("p", { class: "now" }, last && last.ok === null ? fill(T.runs, { x: last.text.split("\n")[0].slice(0, 90) }) : T.thinking)
      : m.state === "stopped" ? el("p", { class: "soft" }, T.answerStopped)
        : m.state === "failed" ? el("p", { class: "problem" }, fill(T.answerFailed, { a: name, x: m.error === "signed_out" ? T.signedOut : m.error })) : null);
}

function drawTalk(jump) {
  const box = $("s-messages"), atEnd = jump || box.scrollHeight - box.scrollTop - box.clientHeight < 80;
  $("s-title").textContent = talk ? talk.title : T.startTitle;
  box.replaceChildren(...(talk ? talk.messages.map((m, i) => m.role === "user" ? el("div", { class: "mine" }, el("span", { class: "unseen" }, `${T.you}: `), m.text) : answer(m, i)) : []));
  const running = talk?.messages.at(-1).state === "running";
  $("s-stop").hidden = !running; $("s-send").hidden = running;
  if (atEnd) box.scrollTop = box.scrollHeight;
}

async function loadTalk(jump) {
  const id = openId();
  if (!id) { talk = null; drawTalk(); return; }
  const same = talk && talk.id === id;
  const next = await call(`/api/chat?id=${encodeURIComponent(id)}&version=${same ? talk.version : ""}`);
  if (id !== openId() || next.unchanged) return;   // another conversation was opened meanwhile
  const agents = same ? Object.keys(talk.models).length : 0;
  talk = next;
  if (!same) {
    effort = talk.messages.at(-1).effort || effort;
    choice = { tool: talk.messages.at(-1).tool, model: "" };
  }
  drawTalk(jump || !same);
  if (!same || Object.keys(next.models).length !== agents) drawStart();   // not on every change: it would close an open list
  if (!same) drawEffort();
}

function go(id) {
  $("side").classList.remove("open");
  if (id === openId()) return;
  if (id) location.hash = `chat=${id}`; else history.pushState(null, "", "/");
  opened();
}
async function opened() {
  talk = null; $("s-problem").textContent = "";
  if (!openId() && desk) effort = toolOf(choice?.tool || desk.tools.find(t => t.installed)?.id || "codex").effort;
  if (desk) { drawDesk(); drawStart(); drawEffort(); }
  await refresh();
  if (matchMedia("(min-width: 48.01rem)").matches) $("s-text").focus();
}

async function refreshSimple() {
  const next = await call("/api/chats"), text = JSON.stringify(next), first = !desk;
  if (text !== deskShown) {
    const tools = JSON.stringify(desk?.tools);
    desk = next; deskShown = text;
    drawDesk();
    if (first) effort = (desk.tools.find(t => t.installed) || desk.tools[0]).effort;
    if (tools !== JSON.stringify(desk.tools)) { drawStart(); drawEffort(); }
  }
  $("simple").hidden = false;   // before the conversation is drawn: a hidden one can't be scrolled to its end
  try { await loadTalk(); }
  catch (e) { if (e.error !== "unknown_chat") throw e; toast(explain(e)); history.replaceState(null, "", "/"); talk = null; drawDesk(); drawStart(); drawTalk(); }
  watch();
}

/* While an answer is being written, look more often than the page's usual five seconds. */
function watch() {
  clearTimeout(polling);
  if (talk?.messages.at(-1).state !== "running") return;
  polling = setTimeout(async () => {
    if (document.hidden) return;   // coming back to the tab refreshes everything
    await loadTalk().catch(() => {});
    if (talk?.messages.at(-1).state === "running") watch(); else refresh();
  }, 700);
}

$("s-form").addEventListener("submit", e => {
  e.preventDefault();
  if ($("s-send").disabled || $("s-send").hidden) return;
  act($("s-send"), $("s-problem"), async () => {
    const id = openId(), text = $("s-text").value;
    const sent = await call("/api/chat/send", { text, effort, ...choice, ...(id ? { id } : {}) });
    if ($("s-text").value === text) $("s-text").value = "";
    if (!id) { history.pushState(null, "", `/#chat=${sent.id}`); drawStart(); }
  });
});
$("s-text").addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing && matchMedia("(hover: hover)").matches) { e.preventDefault(); $("s-form").requestSubmit(); }
});
$("s-stop").addEventListener("click", () => act($("s-stop"), $("s-problem"), () => call("/api/chat/stop", { id: openId() })));
$("s-new").addEventListener("click", () => go(""));
$("s-menu").addEventListener("click", () => { $("side").classList.add("open"); $("s-new").focus(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") $("side").classList.remove("open"); });

addEventListener("popstate", () => { keyFromLink(); if (ADVANCED) refresh(); else opened(); });
document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });
setInterval(() => { if (!document.hidden) refresh(); }, 5000);
refresh();
