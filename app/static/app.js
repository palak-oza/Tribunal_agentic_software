// The Tribunal front end: a courtroom view of one run (SPEC §6).
// Verdicts are shown side by side, one per judge, never combined.
const $ = (id) => document.getElementById(id);
let caseInfo = null;
let current = null;      // the run on screen
let playToken = 0;       // cancels an animation in progress
const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// speaking order: alternate the sides so the exchange reads like a hearing
const ADVOCATE_ORDER = ["jon_snow", "daenerys_targaryen", "tyrion_lannister", "grey_worm"];

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = text;
  return e;
}

function short(text, max = 200) {
  const s = String(text || "").replace(/\s+/g, " ").trim();
  if (s.length <= max) return s;
  const cut = s.slice(0, max);
  const stop = Math.max(cut.lastIndexOf(". "), cut.lastIndexOf("; "));
  return (stop > max * 0.5 ? cut.slice(0, stop + 1) : cut.replace(/\s+\S*$/, "")) + " …";
}

function initials(name) {
  const m = name.match(/^Judge\s+(\w)/);
  if (m) return m[1];
  return name.split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();
}

const sleep = (ms) => new Promise((r) => setTimeout(r, reduceMotion ? 0 : ms));

function show(section) {
  for (const id of ["progress", "failure", "protocol"]) $(id).hidden = id !== section;
}

function people() {
  return [
    ...caseInfo.advocates.map((a) => ({ ...a, kind: a.side })),
    ...caseInfo.judges.map((j) => ({ ...j, kind: "bench", side: "bench" })),
  ];
}

function participantName(id) {
  const p = people().find((x) => x.id === id);
  return p ? p.name : id;
}

// ---------- case, versions, seats ----------

async function loadCase() {
  const res = await fetch("/api/case");
  caseInfo = await res.json();
  $("case-id").textContent = `Case ${caseInfo.case_id}`;
  $("question").textContent = caseInfo.question;
  $("sheet").value = caseInfo.charge_sheet;
  renderVersions();
  renderSeats(null);
  loadPastRuns();
}

function renderVersions() {
  const box = $("versions");
  for (const v of caseInfo.versions) {
    const label = el("label", "version");
    const input = el("input");
    input.type = "radio";
    input.name = "version";
    input.value = String(v.version);
    input.checked = v.version === 1;
    input.disabled = !!v.error;
    input.addEventListener("change", () => renderSeats(modelsOf(chosenVersion())));
    label.append(input, el("strong", "", ` Version ${v.version}: `), el("span", "", v.label));
    const detail = el("p", "version-models");
    if (v.error) {
      detail.textContent = `Not available: ${v.error}`;
      detail.classList.add("errors");
    } else {
      const distinct = [...new Set(Object.values(v.models))];
      detail.textContent = distinct.length === 1
        ? `Model: ${distinct[0]}`
        : Object.entries(v.models).map(([id, m]) => `${participantName(id)}: ${m}`).join(" · ");
    }
    label.append(detail);
    box.append(label);
  }
}

function chosenVersion() {
  const checked = document.querySelector('input[name="version"]:checked');
  return checked ? Number(checked.value) : 1;
}

function modelsOf(version) {
  const v = caseInfo.versions.find((x) => x.version === version);
  return v && v.models ? v.models : null;
}

function renderSeats(models) {
  models = models || modelsOf(chosenVersion());
  Court.build($("court"), caseInfo, models);
}

function markSeats(ids, cls, on = true) {
  Court.state(ids, on ? cls : null);
}

function clearSeatStates() {
  Court.quiet();
  Court.state([...caseInfo.advocates.map((a) => a.id), ...caseInfo.judges.map((j) => j.id)], null);
}

function sceneLine(line, run) {
  if (line.kind === "clerk") return short(line.text, 150);
  if (line.kind === "bench") {
    const v = run.verdicts[line.id];
    return `${v.verdict}. ${short(v.main_principle, 120)}`;
  }
  return short(run.arguments[line.id].position, 150);
}

// ---------- running ----------

async function convene() {
  const errors = $("sheet-errors");
  errors.hidden = true;
  errors.replaceChildren();
  $("convene").disabled = true;
  playToken++;
  renderSeats(modelsOf(chosenVersion()));
  const res = await fetch("/api/runs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ charge_sheet: $("sheet").value, version: chosenVersion() }),
  });
  if (res.status === 422) {
    const body = await res.json();
    for (const msg of body.errors || ["The charge sheet is not in the agreed format."]) errors.append(el("li", "", msg));
    errors.hidden = false;
    $("convene").disabled = false;
    return;
  }
  if (!res.ok) {
    showFailure({ stage: "submit", agent: "-", reason: `The server returned HTTP ${res.status}.` });
    return;
  }
  const { id } = await res.json();
  $("setup").open = false;
  poll(id);
}

function progressText(run) {
  if (run.stage === "advocates") return `The advocates prepare their arguments (${run.done} of ${run.total || 4} ready)…`;
  if (run.stage === "judges") return `The judges deliberate, each alone (${run.done} of ${run.total || 3} ready)…`;
  return "The tribunal is convening…";
}

async function poll(id) {
  show("progress");
  let run;
  try {
    const res = await fetch(`/api/runs/${id}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    run = await res.json();
  } catch (e) {
    showFailure({ stage: "status", agent: "-", reason: `Could not read the run's status (${e.message}).` });
    return;
  }
  clearSeatStates();
  if (run.stage === "advocates") markSeats(caseInfo.advocates.map((a) => a.id), "waiting");
  if (run.stage === "judges") {
    markSeats(caseInfo.advocates.map((a) => a.id), "done");
    markSeats(caseInfo.judges.map((j) => j.id), "waiting");
  }
  if (run.status === "running") {
    $("progress-text").textContent = progressText(run);
    setTimeout(() => poll(id), 1500);
    return;
  }
  clearSeatStates();
  await openRun(run);
  loadPastRuns(id);
}

async function openRun(run) {
  current = run;
  if (run.models) renderSeats(run.models);
  loadRecord(run.id);
  if (run.status === "complete" && run.verdicts) {
    await showProtocol(run, true);
  } else {
    showFailure(run.failure || { stage: "unknown", agent: "-", reason: "The run ended without verdicts." });
  }
}

function showFailure(f) {
  const where = f.stage === "advocates" ? "while the advocates argued"
    : f.stage === "judges" ? "while the judges ruled" : `at stage "${f.stage}"`;
  $("failure-text").textContent = `${f.agent !== "-" ? f.agent + " failed " : "Failed "}${where}: ${f.reason}`;
  show("failure");
  $("convene").disabled = false;
  $("failure").scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
}

// ---------- the proceedings ----------

function advocateBubble(arg) {
  const box = el("div");
  box.append(el("p", "lead", short(arg.position, 220)));
  const ul = el("ul");
  for (const p of arg.points || []) ul.append(el("li", "", short(p.claim, 140)));
  box.append(ul);
  if (arg.strongest_point_against) {
    box.append(el("p", "concede", "Against me: " + short(arg.strongest_point_against.point, 150)));
  }
  return box;
}

function judgeBubble(v) {
  const box = el("div");
  box.append(el("p", "lead", `My verdict: ${v.verdict}.`));
  box.append(el("p", "", "Principle: " + short(v.main_principle, 170)));
  const ul = el("ul");
  for (const r of (v.reasons || []).slice(0, 2)) ul.append(el("li", "", short(r.reason, 150)));
  box.append(ul);
  box.append(el("p", "concede", "What could change my mind: " + short(v.doubt, 150)));
  return box;
}

function script(run) {
  const opening = `Case ${caseInfo.case_id}. ${caseInfo.question}`;
  const lines = [{ id: "clerk", kind: "clerk", name: "Clerk", text: opening, body: el("p", "", opening) }];
  const advocates = ADVOCATE_ORDER.map((id) => caseInfo.advocates.find((a) => a.id === id)).filter(Boolean);
  for (const a of advocates) {
    if (!run.arguments[a.id]) continue;
    lines.push({ id: a.id, kind: a.side, name: a.name, role: a.side === "defence" ? "Defence" : "Prosecution", body: advocateBubble(run.arguments[a.id]) });
  }
  const toJudges = "The judges now rule, each one alone. No judge has seen another judge's ruling.";
  lines.push({ id: "clerk", kind: "clerk", name: "Clerk", text: toJudges, body: el("p", "", toJudges) });
  for (const j of caseInfo.judges) {
    lines.push({ id: j.id, kind: "bench", name: j.name, role: j.lens, body: judgeBubble(run.verdicts[j.id]) });
  }
  const closing = "The tribunal does not combine these verdicts. The judgment is yours.";
  lines.push({ id: "clerk", kind: "clerk", name: "Clerk", text: closing, body: el("p", "", closing) });
  return lines;
}

function message(line, models) {
  const m = el("div", `msg ${line.kind}`);
  m.append(el("div", `avatar ${line.kind}`, line.kind === "clerk" ? "⚖" : initials(line.name)));
  const b = el("div", "bubble");
  const who = el("div", "who", line.name + " ");
  if (line.role) who.append(el("small", "", line.role));
  if (models && models[line.id]) who.append(el("small", "", ` · played by ${models[line.id]}`));
  b.append(who, line.body);
  m.append(b);
  return m;
}

function typing(line) {
  const m = el("div", `msg ${line.kind} typing`);
  m.append(el("div", `avatar ${line.kind}`, line.kind === "clerk" ? "⚖" : initials(line.name)));
  const b = el("div", "bubble");
  const d = el("span", "dots");
  d.append(el("i"), el("i"), el("i"));
  b.append(d);
  m.append(b);
  return m;
}

function verdictCards(run) {
  const vbox = $("verdicts");
  vbox.replaceChildren();
  for (const j of caseInfo.judges) {
    const v = run.verdicts[j.id];
    const col = el("article", "verdict");
    col.append(el("h3", "", j.name), el("p", "lens", j.lens));
    if (run.models && run.models[j.id]) col.append(el("p", "played-by", `played by ${run.models[j.id]}`));
    col.append(el("div", "stamp", v.verdict));
    if (v.copy_warning) col.append(el("p", "copy-warning", "⚠ " + v.copy_warning + " (it was asked once to rewrite in its own words)."));
    col.append(el("h4", "", "Main principle"), el("p", "", v.main_principle));
    const ol = el("ol");
    for (const r of v.reasons || []) {
      const li = el("li", "", r.reason);
      if (r.facts) li.append(el("span", "lens", " — " + r.facts));
      ol.append(li);
    }
    col.append(el("h4", "", "Reasons"), ol);
    col.append(el("h4", "", "Strongest objection"), el("p", "", v.strongest_objection.objection),
      el("p", "lens", "Answer: " + v.strongest_objection.answer));
    col.append(el("h4", "", "Doubt that could flip it"), el("p", "", v.doubt));
    vbox.append(col);
  }
}

async function showProtocol(run, animate) {
  const token = ++playToken;
  show("protocol");
  $("convene").disabled = false;
  const transcript = $("transcript");
  transcript.replaceChildren();
  $("verdict-wrap").hidden = true;
  verdictCards(run);
  const tokens = run.usage && run.usage.total_tokens ? ` · ${run.usage.total_tokens} tokens` : "";
  $("run-meta").textContent = `Run ${run.id} · version ${run.version} · ${run.model} · ${run.seconds}s${tokens}`;
  if (animate) $("court").scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
  const lines = script(run);
  for (const line of lines) {
    if (token !== playToken) return;
    if (animate && !reduceMotion) {
      Court.speak(line.id, null);
      const t = typing(line);
      transcript.append(t);
      await sleep(650);
      if (token !== playToken) return;
      Court.speak(line.id, sceneLine(line, run), line.kind === "bench" ? "verdict" : "");
      if (line.kind === "bench") Court.gavel(line.id);
      t.replaceWith(message(line, run.models));
      await sleep(line.kind === "clerk" ? 2600 : 3600);
    } else {
      transcript.append(message(line, run.models));
    }
  }
  if (token !== playToken) return;
  Court.quiet();
  $("verdict-wrap").hidden = false;
  if (animate) $("verdict-wrap").scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
}

// ---------- full record panel ----------

function pre(text) {
  return el("pre", "", typeof text === "string" ? text : JSON.stringify(text, null, 2));
}

function detail(title, content) {
  const d = el("details");
  d.append(el("summary", "", title), content);
  return d;
}

async function loadRecord(id) {
  const body = $("record-body");
  body.replaceChildren(el("p", "hint", "Loading the record…"));
  let rec;
  try {
    const res = await fetch(`/api/runs/${id}/record`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    rec = await res.json();
  } catch (e) {
    body.replaceChildren(el("p", "errors", `Could not load the record (${e.message}).`));
    return;
  }
  $("record-hint").hidden = true;
  const result = rec.result || {};
  const usage = result.usage || {};
  const head = el("div", "rec");
  head.append(el("div", "rec-meta", `run ${rec.id} · version ${rec.version} · ${rec.status} · ${result.seconds ?? "?"} s · ${usage.total_tokens ?? 0} tokens · ${rec.created_at}`));
  const link = el("a", "rec-link", "Open the complete record (JSON)");
  link.href = `/api/runs/${id}/record`;
  link.target = "_blank";
  head.append(link);
  if (result.failure) head.append(el("p", "bad", `Failed at ${result.failure.stage}: ${result.failure.agent} — ${result.failure.reason}`));
  head.append(detail("Charge sheet", pre(rec.charge_sheet)));
  const parts = [head];
  for (const call of result.calls || []) {
    const box = el("div", "rec");
    const h = el("div", "rec-head");
    h.append(el("b", "", call.agent_name), el("span", "lens", call.role));
    const tok = (call.attempts || []).reduce((n, a) => n + ((a.usage || {}).total_tokens || 0), 0);
    box.append(h, el("div", "rec-meta", `${call.model || ""} · ${call.seconds}s · ${(call.attempts || []).length} attempt(s) · ${tok} tokens`));
    if (call.error) box.append(el("p", "bad", call.error));
    if (call.output) box.append(detail("Full answer", pre(call.output)));
    (call.attempts || []).forEach((a) => {
      const label = `Raw model output, attempt ${a.n}${a.error ? " — rejected: " + short(a.error, 90) : ""}`;
      box.append(detail(label, pre(a.raw === null ? "(no answer: " + (a.error || "error") + ")" : a.raw)));
    });
    box.append(detail("Prompt: system", pre(call.system)), detail("Prompt: user", pre(call.user)));
    parts.push(box);
  }
  body.replaceChildren(...parts);
}

// ---------- past runs ----------

async function loadPastRuns(selected) {
  try {
    const runs = await (await fetch("/api/runs?limit=50")).json();
    const sel = $("past-runs");
    sel.replaceChildren(el("option", "", "Choose a run to replay…"));
    sel.firstChild.value = "";
    for (const r of runs) {
      const o = el("option", "", `${r.created_at.replace("T", " ").slice(0, 16)} · v${r.version} · ${r.status} · ${r.id}`);
      o.value = r.id;
      if (r.id === selected) o.selected = true;
      sel.append(o);
    }
  } catch (e) { /* the list is a convenience; the page works without it */ }
}

async function replayPast(id) {
  if (!id) return;
  playToken++;
  const res = await fetch(`/api/runs/${id}`);
  if (!res.ok) return;
  const run = await res.json();
  if (run.status === "running") { poll(id); return; }
  await openRun(run);
}

// ---------- wiring ----------

$("convene").addEventListener("click", convene);
$("retry").addEventListener("click", convene);
$("past-runs").addEventListener("change", (e) => replayPast(e.target.value));
$("skip").addEventListener("click", () => { if (current) showProtocol(current, false); });
$("replay").addEventListener("click", () => { if (current) showProtocol(current, true); });
$("toggle-record").addEventListener("click", (e) => {
  const layout = document.querySelector(".layout");
  layout.classList.toggle("no-record");
  e.target.setAttribute("aria-expanded", String(!layout.classList.contains("no-record")));
});
loadCase();
