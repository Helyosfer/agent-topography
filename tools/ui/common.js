"use strict";
const TEXT = {
  en: {
    waiting: "Waiting for you", clear: "Nothing waits for you. New results appear here.", lanes: "Lanes", log: "Log",
    stop: "Stop all agents", resume: "Resume", stopped: "All agents are stopped: {x}", newRequest: "New request",
    silent: "{a} has been silent for {t}", silentWork: n => n === 1 ? "1 request is waiting" : `${n} requests are waiting`, takeBack: "Take the work back",
    read: "Read", queued: "Waiting", working: "In progress", review: "To review", 
    idle: "Idle", notStarted: "Not started", at: "Working", ago: "{t} ago", seen: "last sign {t} ago", urgent: "Urgent", after: "after {x}",
    budget: "${s} of ${c} spent", taken: n => `${n} taken back, with the coordinator`, lock: "{r}: in use by {h}", lockFree: "{r}: free",
    min: "min", hour: "h", day: "d", close: "Close", request: "Request", result: "Result", noRequest: "The request file is gone.",
    note: "Your note", noteHint: "Required for a fix: say what is wrong.", accept: "Accept", fix: "Ask for a fix",
    accepted: "Accepted", fixSent: "Fix requested", reviewed: "This result has been reviewed.",
    lane: "Lane", title: "Title", goal: "Goal", goalHint: "What should be true when this is done, and why", acceptance: "Acceptance criteria",
    acceptanceHint: "One per line; the agent checks each one", isUrgent: "Urgent: goes ahead of the queue", send: "Send request", sent: "Request sent",
    reason: "Reason", reasonHint: "Optional; every agent sees it", stopExplain: "Every agent finishes its current step and takes nothing new until you resume.",
    didStop: "Agents stopped", didResume: "Agents resumed", didTake: "Work moved to the coordinator",
    advanced: "Advanced panel", simple: "Simple panel", chats: "Conversations", newChat: "New conversation", startTitle: "What should be done?",
    agent: "Agent", model: "Model", modelDefault: "Default", message: "Message", messageHint: "Describe the work, or ask something",
    effort: "Thinking effort", efforts: { low: "Low", medium: "Medium", high: "High", xhigh: "Very high", max: "Highest" }, slower: "Slower, and uses up your quota faster.",
    sendMessage: "Send", stopAnswer: "Stop", you: "You", thinking: "Working…", runs: "Running: {x}", didCommands: n => n === 1 ? "Ran 1 command" : `Ran ${n} commands`,
    didFiles: n => n === 1 ? "Changed 1 file" : `Changed ${n} files`, answerStopped: "Stopped", answerFailed: "{a} couldn't finish: {x}", signedOut: "nobody is signed in. Run this on the computer the panel runs on: agy login --no-browser", notInstalled: "not installed",
    onlyFolder: "Changes files only in this project's folder and doesn't commit.", noCommands: { missing: "On this computer Claude can edit files but not run commands or tests. To allow it, install the sandbox (sudo apt install bubblewrap socat) and restart the panel.",
      blocked: "On this computer Claude can edit files but not run commands or tests: a security rule of the system (AppArmor) stops its sandbox. Codex can run them.",
      unsupported: "On this system Claude can edit files but not run commands or tests.",
      policy: "Antigravity only edits files here, it runs no commands or tests: its sandbox switches itself off without a warning where it can't run." },
    atWork: "{x} is working in the same folder from its own window. Their changes may collide.", laneEffort: "Effort in conversations", laneEffortHint: "The agent in its own window keeps its own setting",
    key: "Key", keyHint: "It is in the link topo ui printed, and in ~/.config/agent-topography/ui-key on the computer it runs on.", open: "Open",
    status: { DONE: "Done", PARTIAL: "Partly done", STOPPED: "Stopped" },
    errors: {
      offline: "The panel's server isn't answering. Start it again with topo ui.", no_channel: "This channel has no folders yet. Run topo setup.",
      bad_config: "topography.toml has a problem: {detail}", unknown_id: "This request no longer exists.", unknown_lane: "This lane no longer exists.",
      queue_full: "This lane already has {limit} waiting requests. Wait until it takes one.", stopped: "Agents are stopped. Resume them first.",
      note_required: "Say what is wrong, so the agent knows what to fix.", missing_field: "Fill in every field.",
      not_stalled: "The lane is active again, so its work stays there.", busy: "“{title}” is still being worked on. Wait for it or stop it first.", empty_message: "Write a message first.", unknown_chat: "This conversation no longer exists.",
      not_installed: "{tool} isn't installed on this computer.", no_repo: "The project folder is missing: {path}", bad_request: "This choice isn't available any more. Reload the page.",
      need_key: "This key isn't right.", wrong_address: "Open the panel at the address topo ui printed.",
      failed: "That didn't work: {detail}",
    },
  },
  tr: {
    waiting: "Seni bekleyenler", clear: "Seni bekleyen bir şey yok. Yeni sonuçlar burada görünür.", lanes: "Şeritler", log: "Günlük",
    stop: "Tüm ajanları durdur", resume: "Sürdür", stopped: "Tüm ajanlar durduruldu: {x}", newRequest: "Yeni istek",
    silent: "{a} {t} süredir sessiz", silentWork: n => `${n} istek bekliyor`, takeBack: "İşi geri al",
    read: "Oku", queued: "Bekliyor", working: "Yapılıyor", review: "Denetlenecek", 
    idle: "Boşta", notStarted: "Başlamadı", at: "Çalışıyor", ago: "{t} önce", seen: "son işaret {t} önce", urgent: "Acil", after: "önce {x}",
    budget: "{c} $ bütçenin {s} $'ı harcandı", taken: n => `${n} iş geri alındı, koordinatörde`, lock: "{r}: {h} kullanıyor", lockFree: "{r}: boşta",
    min: "dk", hour: "sa", day: "gün", close: "Kapat", request: "İstek", result: "Sonuç", noRequest: "İstek dosyası artık yok.",
    note: "Notun", noteHint: "Düzeltme istiyorsan zorunlu: neyin yanlış olduğunu yaz.", accept: "Kabul et", fix: "Düzeltme iste",
    accepted: "Kabul edildi", fixSent: "Düzeltme istendi", reviewed: "Bu sonuç denetlendi.",
    lane: "Şerit", title: "Başlık", goal: "Amaç", goalHint: "Bitince ne sağlanmış olmalı ve neden", acceptance: "Kabul ölçütleri",
    acceptanceHint: "Her satıra bir ölçüt; ajan her birini denetler", isUrgent: "Acil: sıranın önüne geçer", send: "İsteği gönder", sent: "İstek gönderildi",
    reason: "Neden", reasonHint: "İsteğe bağlı; bütün ajanlar görür", stopExplain: "Her ajan o anki adımını bitirir ve sen sürdürene kadar yeni iş almaz.",
    didStop: "Ajanlar durduruldu", didResume: "Ajanlar sürdürüldü", didTake: "İş koordinatöre taşındı",
    advanced: "Gelişmiş panel", simple: "Normal panel", chats: "Sohbetler", newChat: "Yeni sohbet", startTitle: "Ne yapılsın?",
    agent: "Ajan", model: "Model", modelDefault: "Varsayılan", message: "Mesaj", messageHint: "İşi anlat ya da bir şey sor",
    effort: "Düşünce gücü", efforts: { low: "Düşük", medium: "Orta", high: "Yüksek", xhigh: "Çok yüksek", max: "En yüksek" }, slower: "Daha yavaştır, kotanı daha hızlı bitirir.",
    sendMessage: "Gönder", stopAnswer: "Durdur", you: "Sen", thinking: "Çalışıyor…", runs: "Çalıştırıyor: {x}", didCommands: n => `${n} komut çalıştırdı`,
    didFiles: n => `${n} dosya değiştirdi`, answerStopped: "Durduruldu", answerFailed: "{a} bitiremedi: {x}", signedOut: "giriş yapılmamış. Panelin çalıştığı bilgisayarda şunu çalıştır: agy login --no-browser", notInstalled: "kurulu değil",
    onlyFolder: "Yalnız bu projenin klasöründe değişiklik yapar, commit atmaz.", noCommands: { missing: "Claude bu bilgisayarda dosya düzenleyebilir ama komut ya da test çalıştıramaz. İzin vermek için yalıtımı kur (sudo apt install bubblewrap socat), sonra paneli yeniden başlat.",
      blocked: "Claude bu bilgisayarda dosya düzenleyebilir ama komut ya da test çalıştıramaz: sistemin güvenlik kuralı (AppArmor) yalıtımını engelliyor. Codex çalıştırabilir.",
      unsupported: "Claude bu sistemde dosya düzenleyebilir ama komut ya da test çalıştıramaz.",
      policy: "Antigravity buradan yalnız dosya düzenler, komut ya da test çalıştırmaz: yalıtımı çalışamadığı yerde uyarmadan kapanıyor." },
    atWork: "{x} kendi penceresinden aynı klasörde çalışıyor. Değişiklikleriniz çakışabilir.", laneEffort: "Sohbette düşünce gücü", laneEffortHint: "Kendi penceresindeki ajan kendi ayarıyla çalışır",
    key: "Anahtar", keyHint: "topo ui'nin yazdığı bağlantıda ve çalıştığı bilgisayarda ~/.config/agent-topography/ui-key dosyasında.", open: "Aç",
    status: { DONE: "Bitti", PARTIAL: "Kısmen bitti", STOPPED: "Durdu" },
    errors: {
      offline: "Panelin sunucusu yanıt vermiyor. topo ui ile yeniden başlat.", no_channel: "Bu kanalın klasörleri henüz yok. topo setup çalıştır.",
      bad_config: "topography.toml dosyasında sorun var: {detail}", unknown_id: "Bu istek artık yok.", unknown_lane: "Bu şerit artık yok.",
      queue_full: "Bu şeritte zaten {limit} istek bekliyor. Birini almasını bekle.", stopped: "Ajanlar durdurulmuş. Önce sürdür.",
      note_required: "Ajanın neyi düzelteceğini bilmesi için sorunu yaz.", missing_field: "Bütün alanları doldur.",
      not_stalled: "Şerit yeniden çalışıyor, işi onda kalıyor.", busy: "“{title}” üzerinde hâlâ çalışılıyor. Bitmesini bekle ya da önce onu durdur.", empty_message: "Önce bir mesaj yaz.", unknown_chat: "Bu sohbet artık yok.",
      not_installed: "{tool} bu bilgisayarda kurulu değil.", no_repo: "Proje klasörü yok: {path}", bad_request: "Bu seçenek artık yok. Sayfayı yenile.",
      need_key: "Bu anahtar doğru değil.", wrong_address: "Paneli topo ui'nin yazdığı adresten aç.",
      failed: "Olmadı: {detail}",
    },
  },
};
const EFFORTS = ["low", "medium", "high", "xhigh", "max"];
const STATUS = { DONE: "DONE", PARTIAL: "PARTIAL", STOPPED: "STOPPED", "BİTTİ": "DONE", KISMEN: "PARTIAL", DURDU: "STOPPED" };
const $ = id => document.getElementById(id);
let T = TEXT[(navigator.language || "en").startsWith("tr") ? "tr" : "en"];

/* The key arrives once in the link's #key=…; keep it on this device and take it out of the address bar. */
const store = { get: () => { try { return localStorage.getItem("key") || ""; } catch { return ""; } }, set: v => { try { localStorage.setItem("key", v); } catch { /* private mode: ask each time */ } } };
let key = store.get();
function keyFromLink() {
  const given = location.hash.match(/^#key=(\w+)$/);
  if (!given) return;
  key = given[1]; store.set(key);
  history.replaceState(null, "", location.pathname);
}
keyFromLink();

const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, k) => values[k] ?? "");
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (k === "class") node.className = v;
    else if (k in node && k !== "list") node[k] = v;
    else node.setAttribute(k, v);
  }
  node.append(...children.flat().filter(x => x !== null && x !== undefined && x !== ""));
  return node;
}
const span = minutes => minutes < 60 ? `${minutes} ${T.min}` : minutes < 2880 ? `${Math.floor(minutes / 60)} ${T.hour}` : `${Math.floor(minutes / 1440)} ${T.day}`;
const money = x => x.toLocaleString(document.documentElement.lang, { minimumFractionDigits: 0, maximumFractionDigits: 2 });

async function call(path, body) {
  let response;
  try {
    const headers = key ? { Authorization: `Bearer ${key}` } : {};
    response = await fetch(path, body ? { method: "POST", headers: { ...headers, "Content-Type": "application/json" }, body: JSON.stringify(body) } : { headers });
  } catch { throw { error: "offline" }; }
  const data = await response.json().catch(() => ({ error: "failed", detail: response.status }));
  if (!response.ok) throw data;
  return data;
}
const explain = e => fill(T.errors[e.error] || T.errors.failed, { detail: e.error || e.message, ...e });

function toast(text) {
  $("toast").textContent = text; $("toast").hidden = false;
  clearTimeout(toast.timer); toast.timer = setTimeout(() => { $("toast").hidden = true; }, 4000);
}

/* Run an action from a button: block double presses, show a problem next to it, refresh after. */
async function act(button, problem, work) {
  button.disabled = true;
  if (problem) problem.textContent = "";
  try { await work(); await refresh(); }
  catch (e) { if (problem) problem.textContent = explain(e); else toast(explain(e)); }
  finally { button.disabled = false; }
}

/* Agents write this: build it from text nodes only, never as HTML. */
function markup(lines) {
  const out = document.createDocumentFragment();
  let list = null, code = null, open = null;   // open: a heading nothing has followed yet; an empty section is left out
  const marks = s => s.split(/(✔|✘|\*\*[^*]+\*\*|`[^`]+`)/).map(x =>
    x === "✔" ? el("span", { class: "pass" }, x) : x === "✘" ? el("span", { class: "miss" }, x)
      : /^\*\*.+\*\*$/.test(x) ? el("strong", {}, x.slice(2, -2)) : /^`.+`$/.test(x) ? el("code", {}, x.slice(1, -1)) : x);
  const add = node => { if (open) out.append(open); open = null; out.append(node); };
  for (const line of lines) {
    if (/^\s*```/.test(line)) { if (code) code = null; else { code = el("pre"); add(code); } list = null; continue; }
    if (code) { code.append(line + "\n"); continue; }
    const heading = line.match(/^#{1,6}\s+(.*)/), bullet = line.match(/^\s*[-*]\s+(.*)/);
    if (/^\s*([-*]|1\.)?\s*$/.test(line)) continue;
    if (bullet) { if (!list) { list = el("ul"); add(list); } list.append(el("li", {}, marks(bullet[1]))); continue; }
    list = null;
    if (heading) open = el("h3", {}, marks(heading[1])); else add(el("p", {}, marks(line)));
  }
  return out;
}
const paper = (text, kind) => el("div", { class: `paper ${kind}` }, el("h3", {}, T[kind]), markup(text.split("\n").slice(1)));

const closeButton = dialog => el("button", { onclick: () => dialog.close() }, T.close);

const field = (label, hint, input) => el("label", {}, label, " ", hint ? el("span", { class: "soft small" }, hint) : null, input);

/* Two panels, one page: "/" is the simple one (conversations), "/advanced" the lanes. */
const ADVANCED = location.pathname === "/advanced";

function askKey() {
  if ($("key")) return;   // already asking: don't wipe what is being typed
  $("simple").hidden = $("advanced").hidden = true; $("gate").hidden = false;
  const input = el("input", { id: "key", autocomplete: "off", autocapitalize: "off", spellcheck: false }), problem = el("p", { class: "problem", role: "alert" });
  const go = el("button", { class: "main" }, T.open);
  const send = () => act(go, problem, async () => {
    const before = key;
    key = input.value.trim();
    try { await call("/api/state"); } catch (e) { key = before; throw e; }
    store.set(key);
  });
  go.addEventListener("click", send);
  input.addEventListener("keydown", e => { if (e.key === "Enter") send(); });
  $("gate").replaceChildren(el("h1", {}, "Agent Topography"), el("div", { class: "clear ask" }, field(T.key, T.keyHint, input), problem, el("div", { class: "actions" }, go)));
}

/* Load and draw the panel that is open. A problem that affects all of it goes on top; what was shown stays. */
async function refresh() {
  try {
    await (ADVANCED ? refreshAdvanced() : refreshSimple());
    $("gate").hidden = true; $("gate").replaceChildren();
    $(ADVANCED ? "advanced" : "simple").hidden = false;
  } catch (e) {
    if (!e.error) throw e;
    if (e.error === "need_key") { askKey(); return; }
    $("gate").hidden = false;
    $("gate").replaceChildren(el("div", { class: "band" }, explain(e)));
  }
}
function setLanguage(language) { document.documentElement.lang = language; T = TEXT[language]; }
