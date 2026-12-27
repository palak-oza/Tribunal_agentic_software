// An illustrated, animated courtroom (SVG). Original generic figures: robed judges on
// the bench, advocates at the defence and prosecution tables, a clerk. No likenesses.
// Court.build(container, caseInfo, models)  draws the room
// Court.speak(id, text)                     the person stands, gestures and speaks
// Court.state(ids, "waiting"|"done"|null)    thinking dots / finished
// Court.gavel(id)                           a judge strikes the gavel
// Court.quiet()                             everyone sits, bubbles go
(function () {
  const NS = "http://www.w3.org/2000/svg";
  const W = 1000, H = 560;
  const SKIN = ["#e8c4a0", "#c68e65", "#8d5a3b", "#f1d2b6", "#b07850", "#d9a77f", "#7a4a2e"];
  const HAIR = ["#2b2118", "#5a3b22", "#c9c2b8", "#1a1a1a", "#8a6a3a", "#3d2b1f", "#e8e4dc"];
  let root, overlay, places = {};

  function s(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }

  function figure(parent, p) {
    // p: {id, x, y (seat line), robe, trim, skin, hair, kind, name, sub}
    const g = s("g", { class: `fig ${p.kind}`, "data-id": p.id }, parent);
    const body = s("g", { class: "body" }, g);
    // robe
    s("path", { d: `M${p.x - 34},${p.y + 40} Q${p.x - 36},${p.y - 30} ${p.x},${p.y - 38} Q${p.x + 36},${p.y - 30} ${p.x + 34},${p.y + 40} Z`,
      fill: p.robe }, body);
    // collar / bands
    if (p.kind === "judge") {
      s("path", { d: `M${p.x - 12},${p.y - 34} L${p.x},${p.y - 14} L${p.x + 12},${p.y - 34} Z`, fill: p.trim }, body);
      s("rect", { x: p.x - 4, y: p.y - 22, width: 3, height: 14, fill: "#fff" }, body);
      s("rect", { x: p.x + 1, y: p.y - 22, width: 3, height: 14, fill: "#fff" }, body);
    } else if (p.kind === "clerk") {
      s("path", { d: `M${p.x - 9},${p.y - 34} L${p.x},${p.y - 22} L${p.x + 9},${p.y - 34} Z`, fill: "#fff" }, body);
    } else {
      s("path", { d: `M${p.x - 10},${p.y - 35} L${p.x},${p.y - 18} L${p.x + 10},${p.y - 35} Z`, fill: "#fff" }, body);
      s("path", { d: `M${p.x - 24},${p.y - 26} L${p.x - 8},${p.y + 38}`, stroke: p.trim, "stroke-width": 5, fill: "none" }, body);
    }
    // left arm (resting) and right arm (gestures when speaking)
    s("path", { d: `M${p.x - 28},${p.y - 22} Q${p.x - 40},${p.y + 5} ${p.x - 24},${p.y + 22}`, stroke: p.robe, "stroke-width": 13,
      "stroke-linecap": "round", fill: "none", class: "arm-l" }, body);
    const armR = s("g", { class: "arm-r", style: `transform-origin:${p.x + 26}px ${p.y - 22}px` }, body);
    s("path", { d: `M${p.x + 26},${p.y - 22} Q${p.x + 40},${p.y + 5} ${p.x + 24},${p.y + 22}`, stroke: p.robe, "stroke-width": 13,
      "stroke-linecap": "round", fill: "none" }, armR);
    s("circle", { cx: p.x + 24, cy: p.y + 24, r: 6, fill: p.skin }, armR);
    if (p.kind === "judge") {
      const gav = s("g", { class: "gavel", style: `transform-origin:${p.x + 24}px ${p.y + 24}px` }, armR);
      s("rect", { x: p.x + 22, y: p.y + 4, width: 4, height: 26, rx: 2, fill: "#6b4423" }, gav);
      s("rect", { x: p.x + 13, y: p.y - 2, width: 22, height: 10, rx: 3, fill: "#4a2e17" }, gav);
    }
    // head
    s("rect", { x: p.x - 6, y: p.y - 46, width: 12, height: 10, fill: p.skin }, body);
    s("circle", { cx: p.x, cy: p.y - 64, r: 21, fill: p.skin }, body);
    if (p.kind === "judge") {
      // a plain judicial wig
      s("path", { d: `M${p.x - 23},${p.y - 60} Q${p.x - 25},${p.y - 92} ${p.x},${p.y - 90} Q${p.x + 25},${p.y - 92} ${p.x + 23},${p.y - 60}
        L${p.x + 26},${p.y - 40} L${p.x + 16},${p.y - 44} L${p.x + 17},${p.y - 66} Q${p.x},${p.y - 80} ${p.x - 17},${p.y - 66}
        L${p.x - 16},${p.y - 44} L${p.x - 26},${p.y - 40} Z`, fill: "#ece8e0", stroke: "#cfc8bb", "stroke-width": 1 }, body);
    } else {
      s("path", { d: `M${p.x - 21},${p.y - 66} Q${p.x - 18},${p.y - 92} ${p.x},${p.y - 88} Q${p.x + 20},${p.y - 92} ${p.x + 21},${p.y - 66}
        Q${p.x + 10},${p.y - 80} ${p.x - 21},${p.y - 66} Z`, fill: p.hair }, body);
    }
    // face
    const eyes = s("g", { class: "eyes" }, body);
    s("circle", { cx: p.x - 7, cy: p.y - 64, r: 2.2, fill: "#2a2220" }, eyes);
    s("circle", { cx: p.x + 7, cy: p.y - 64, r: 2.2, fill: "#2a2220" }, eyes);
    s("path", { d: `M${p.x - 6},${p.y - 53} Q${p.x},${p.y - 50} ${p.x + 6},${p.y - 53}`, stroke: "#5a3a2a", "stroke-width": 2,
      fill: "none", class: "mouth" }, body);
    // thinking dots
    const dots = s("g", { class: "think" }, g);
    [-12, 0, 12].forEach((dx, i) => s("circle", { cx: p.x + dx, cy: p.y - 104, r: 4, fill: "#8a7f74", style: `animation-delay:${i * 0.2}s` }, dots));
    // check mark when done
    const done = s("g", { class: "tick" }, g);
    s("circle", { cx: p.x + 24, cy: p.y - 84, r: 9, fill: "#2e7d4f" }, done);
    s("path", { d: `M${p.x + 19},${p.y - 84} l4,4 l7,-8`, stroke: "#fff", "stroke-width": 2.5, fill: "none" }, done);
    return g;
  }

  function plate(parent, x, y, name, sub, color) {
    const g = s("g", { class: "plate" }, parent);
    s("rect", { x: x - 68, y: y, width: 136, height: sub ? 34 : 22, rx: 4, fill: "#fbf6ee", stroke: color, "stroke-width": 1.5 }, g);
    const t = s("text", { x, y: y + 15, "text-anchor": "middle", class: "plate-name" }, g);
    t.textContent = name;
    if (sub) {
      const m = s("text", { x, y: y + 28, "text-anchor": "middle", class: "plate-sub" }, g);
      const shortName = sub.replace(/^[^/]*\//, "").replace(/:free$/, "");  // "nvidia/x-y:free" -> "x-y"
      m.textContent = shortName.length > 24 ? shortName.slice(0, 23) + "…" : shortName;
      const tip = s("title", {}, m);
      tip.textContent = sub;
    }
  }

  function build(container, caseInfo, models) {
    container.replaceChildren();
    places = {};
    const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, class: "court-svg", role: "img", "aria-label": "The courtroom" });
    container.appendChild(svg);
    overlay = document.createElement("div");
    overlay.className = "court-overlay";
    container.appendChild(overlay);
    root = svg;
    // room
    s("rect", { x: 0, y: 0, width: W, height: H, fill: "#efe2cf" }, svg);
    for (let i = 0; i < 10; i++) s("rect", { x: i * 100 + 8, y: 20, width: 84, height: 200, rx: 6, fill: "#e6d5bd" }, svg);
    s("rect", { x: 0, y: 330, width: W, height: 230, fill: "#d8c2a3" }, svg);
    for (let i = 0; i < 20; i++) s("line", { x1: i * 50, y1: 330, x2: i * 50 - 60, y2: H, stroke: "#cdb593", "stroke-width": 2 }, svg);
    // emblem
    s("circle", { cx: W / 2, cy: 58, r: 30, fill: "#c9a96b", stroke: "#a3864e", "stroke-width": 3 }, svg);
    const em = s("text", { x: W / 2, y: 70, "text-anchor": "middle", "font-size": 32, fill: "#5b4320" }, svg);
    em.textContent = "⚖";

    const judges = caseInfo.judges;
    const adv = caseInfo.advocates;
    const trims = ["#6b5a9c", "#2f7f73", "#a5672c"];
    // judges behind the bench
    judges.forEach((j, i) => {
      const x = 340 + i * 160, y = 190;
      places[j.id] = { x, y: y - 100, kind: "judge" };
      figure(svg, { id: j.id, x, y, robe: "#24212b", trim: trims[i % 3], skin: SKIN[(i * 3 + 1) % SKIN.length], hair: HAIR[2], kind: "judge" });
    });
    // the bench
    s("rect", { x: 220, y: 200, width: 560, height: 92, rx: 6, fill: "#7a5230" }, svg);
    s("rect", { x: 220, y: 200, width: 560, height: 12, rx: 4, fill: "#93673f" }, svg);
    judges.forEach((j, i) => plate(svg, 340 + i * 160, 232, j.name, models ? models[j.id] : j.lens, trims[i % 3]));

    // advocates at their tables
    const sides = { defence: [], prosecution: [] };
    adv.forEach((a) => sides[a.side].push(a));
    const layout = { defence: [150, 290], prosecution: [710, 850] };
    let k = 0;
    for (const side of ["defence", "prosecution"]) {
      const color = side === "defence" ? "#2f5d8a" : "#8a3346";
      sides[side].forEach((a, i) => {
        const x = layout[side][i], y = 430;
        places[a.id] = { x, y: y - 105, kind: side };
        figure(svg, { id: a.id, x, y, robe: color, trim: side === "defence" ? "#9fb9d6" : "#d69aa7", skin: SKIN[(k + 2) % SKIN.length],
          hair: HAIR[(k * 2 + 1) % HAIR.length], kind: side });
        k++;
      });
      const x0 = layout[side][0] - 80, x1 = layout[side][1] + 80;
      s("rect", { x: x0, y: 450, width: x1 - x0, height: 58, rx: 6, fill: "#8b5e36" }, svg);
      s("rect", { x: x0, y: 450, width: x1 - x0, height: 9, rx: 4, fill: "#a2734a" }, svg);
      sides[side].forEach((a, i) => plate(svg, layout[side][i], 468, a.name, models ? models[a.id] : "", color));
      const lab = s("text", { x: (x0 + x1) / 2, y: 540, "text-anchor": "middle", class: "side-tag" }, svg);
      lab.textContent = side === "defence" ? "DEFENCE" : "PROSECUTION";
    }
    // clerk
    places.clerk = { x: 500, y: 305, kind: "clerk" };
    figure(svg, { id: "clerk", x: 500, y: 410, robe: "#5c4a3a", trim: "#fff", skin: SKIN[0], hair: HAIR[1], kind: "clerk" });
    s("rect", { x: 445, y: 430, width: 110, height: 50, rx: 5, fill: "#8b5e36" }, svg);
    plate(svg, 500, 486, "Clerk", "", "#8b5e36");
  }

  function fig(id) { return root ? root.querySelector(`.fig[data-id="${id}"]`) : null; }

  function quiet() {
    if (!root) return;
    root.querySelectorAll(".fig").forEach((f) => f.classList.remove("speaking"));
    overlay.replaceChildren();
  }

  function speak(id, text, tone) {
    quiet();
    const f = fig(id);
    if (f) f.classList.add("speaking");
    const p = places[id];
    if (!p || !text) return;
    const b = document.createElement("div");
    b.className = `court-bubble ${p.kind} ${tone || ""}`;
    b.textContent = text;
    // position: above the speaker (judges: under the bench, so the bubble stays in view)
    const left = Math.min(Math.max(p.x / W * 100, 16), 84);
    b.style.left = left + "%";
    if (p.kind === "judge") { b.style.top = (300 / H * 100) + "%"; b.classList.add("below"); }
    else b.style.bottom = (100 - p.y / H * 100) + "%";
    overlay.appendChild(b);
  }

  function state(ids, cls) {
    if (!root) return;
    for (const id of ids) {
      const f = fig(id);
      if (!f) continue;
      f.classList.remove("waiting", "done");
      if (cls) f.classList.add(cls);
    }
  }

  function gavel(id) {
    const f = fig(id);
    if (!f) return;
    f.classList.remove("strike");
    void f.getBoundingClientRect();
    f.classList.add("strike");
  }

  window.Court = { build, speak, state, gavel, quiet };
})();
