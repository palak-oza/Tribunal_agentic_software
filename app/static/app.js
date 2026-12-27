// The Tribunal front end. Shows verdicts side by side, never combined (SPEC §6).
const $ = (id) => document.getElementById(id);
let caseInfo = null;

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function show(section) {
  for (const id of ["progress", "failure", "protocol"]) $(id).hidden = id !== section;
}

async function loadCase() {
  const res = await fetch("/api/case");
  caseInfo = await res.json();
  $("case-id").textContent = `Case ${caseInfo.case_id}`;
  $("question").textContent = caseInfo.question;
  $("sheet").value = caseInfo.charge_sheet;
  renderVersions();
}

function participantName(id) {
  const p = [...caseInfo.advocates, ...caseInfo.judges].find((x) => x.id === id);
  return p ? p.name : id;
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

async function convene() {
  const errors = $("sheet-errors");
  errors.hidden = true;
  errors.replaceChildren();
  $("convene").disabled = true;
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
  poll(id);
}

function progressText(run) {
  if (run.stage === "advocates") return `Advocates arguing (${run.done} of ${run.total || 4})…`;
  if (run.stage === "judges") return `Judges deliberating separately (${run.done} of ${run.total || 3})…`;
  return "Convening the tribunal…";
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
  if (run.status === "running") {
    $("progress-text").textContent = progressText(run);
    setTimeout(() => poll(id), 1500);
  } else if (run.status === "complete" && run.verdicts) {
    showProtocol(run);
  } else {
    showFailure(run.failure || { stage: "unknown", agent: "-", reason: "The run ended without verdicts." });
  }
}

function showFailure(f) {
  const where = f.stage === "advocates" ? "while the advocates argued"
    : f.stage === "judges" ? "while the judges ruled" : `at stage "${f.stage}"`;
  $("failure-text").textContent = `${f.agent !== "-" ? f.agent + " failed " : "Failed "}${where}: ${f.reason}`;
  show("failure");
  $("failure").scrollIntoView({ behavior: "smooth", block: "start" });
  $("convene").disabled = false;
}

function pair(label, obj, a, b) {
  const box = el("div", "pair");
  box.append(el("h4", "", label), el("p", "", obj[a]), el("p", "answer", "Answer: " + obj[b]));
  return box;
}

function list(items, a, b) {
  const ol = el("ol");
  for (const it of items) {
    const li = el("li");
    li.append(el("span", "", it[a]), el("span", "facts", " — " + it[b]));
    ol.append(li);
  }
  return ol;
}

function showProtocol(run) {
  const vbox = $("verdicts");
  vbox.replaceChildren();
  for (const j of caseInfo.judges) {
    const v = run.verdicts[j.id];
    const col = el("article", "verdict");
    col.append(el("h3", "", `${j.name}`), el("p", "lens", j.lens), el("p", "played-by", `played by ${run.models[j.id]}`));
    col.append(el("p", "verdict-word", v.verdict));
    if (v.copy_warning) col.append(el("p", "copy-warning", "⚠ " + v.copy_warning + " (it was asked once to rewrite in its own words)."));
    col.append(el("h4", "", "Main principle"), el("p", "", v.main_principle));
    col.append(el("h4", "", "Reasons"), list(v.reasons, "reason", "facts"));
    col.append(pair("Strongest objection", v.strongest_objection, "objection", "answer"));
    col.append(el("h4", "", "Doubt that could flip it"), el("p", "", v.doubt));
    vbox.append(col);
  }
  const abox = $("arguments");
  abox.replaceChildren();
  for (const side of ["defence", "prosecution"]) {
    const group = el("div", "side");
    group.append(el("h3", "", side === "defence" ? "Defence" : "Prosecution"));
    for (const a of caseInfo.advocates.filter((x) => x.side === side)) {
      const arg = run.arguments[a.id];
      const card = el("article", "argument");
      card.append(el("h4", "", a.name), el("p", "played-by", `played by ${run.models[a.id]}`));
      card.append(el("p", "position", arg.position), list(arg.points, "claim", "facts"));
      card.append(pair("Strongest point against", arg.strongest_point_against, "point", "answer"));
      card.append(el("h4", "", "Doubt"), el("p", "", arg.doubt), el("h4", "", "Closing"), el("p", "closing", arg.closing));
      group.append(card);
    }
    abox.append(group);
  }
  const tokens = run.usage && run.usage.total_tokens ? ` · ${run.usage.total_tokens} tokens` : "";
  $("run-meta").textContent = `Run ${run.id} · version ${run.version} · ${run.model} · ${run.seconds}s${tokens}`;
  show("protocol");
  $("protocol").scrollIntoView({ behavior: "smooth", block: "start" });
  $("convene").disabled = false;
}

$("convene").addEventListener("click", convene);
$("retry").addEventListener("click", convene);
loadCase();
