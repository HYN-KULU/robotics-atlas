// Robotics Atlas — graph view (dependency-free force layout)
(function () {
  const G = window.GRAPH;
  const svg = document.getElementById("graph");
  const tip = document.getElementById("graph-tip");
  if (!G || !svg) return;
  const NS = "http://www.w3.org/2000/svg";
  const css = getComputedStyle(document.documentElement);
  const color = (n) => (n.kind === "thought" || n.ci < 0 ? css.getPropertyValue("--gray-node") : css.getPropertyValue("--c" + (n.ci % 10)));
  const W = () => svg.clientWidth, H = () => svg.clientHeight;

  const nodes = G.nodes.map((n, i) => {
    const a = (i / Math.max(1, G.nodes.length)) * Math.PI * 2;
    return { ...n, x: Math.cos(a) * 120, y: Math.sin(a) * 120, vx: 0, vy: 0, deg: 0 };
  });
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const edges = G.edges.filter((e) => byId[e.s] && byId[e.t]).map((e) => ({ ...e, a: byId[e.s], b: byId[e.t] }));
  edges.forEach((e) => { e.a.deg++; e.b.deg++; });
  const neighbors = {};
  edges.forEach((e) => {
    (neighbors[e.a.id] = neighbors[e.a.id] || new Set()).add(e.b.id);
    (neighbors[e.b.id] = neighbors[e.b.id] || new Set()).add(e.a.id);
  });
  const hiddenCats = new Set();

  // layers
  const view = document.createElementNS(NS, "g");
  svg.appendChild(view);
  const gE = document.createElementNS(NS, "g"), gN = document.createElementNS(NS, "g");
  view.append(gE, gN);
  edges.forEach((e) => {
    e.el = document.createElementNS(NS, "line");
    e.el.setAttribute("class", "edge " + e.kind);
    gE.appendChild(e.el);
  });
  nodes.forEach((n) => {
    const g = document.createElementNS(NS, "g");
    g.setAttribute("class", "node");
    const r = 7 + Math.min(8, n.deg * 1.6);
    n.r = r;
    const c = document.createElementNS(NS, "circle");
    c.setAttribute("r", r);
    c.setAttribute("fill", color(n));
    const hit = document.createElementNS(NS, "circle"); // larger hit area
    hit.setAttribute("r", r + 8);
    hit.setAttribute("fill", "transparent");
    const t = document.createElementNS(NS, "text");
    t.textContent = n.label.length > 28 ? n.label.slice(0, 27) + "…" : n.label;
    t.setAttribute("x", 0);
    t.setAttribute("y", r + 15);
    t.setAttribute("text-anchor", "middle");
    g.append(hit, c, t);
    gN.appendChild(g);
    n.el = g;
    g.addEventListener("mouseenter", (ev) => focus(n, ev));
    g.addEventListener("mousemove", (ev) => placeTip(ev));
    g.addEventListener("mouseleave", () => focus(null));
    g.addEventListener("pointerdown", (ev) => startDrag(ev, n));
  });

  // legend (click to hide a category)
  const legend = document.getElementById("graph-legend");
  const usedCats = new Set(nodes.map((n) => (n.kind === "thought" ? "__t" : n.cat)));
  G.cats.filter((c) => usedCats.has(c.slug)).concat(usedCats.has("__t") ? [{ slug: "__t", name: "Thoughts", ci: -1 }] : []).forEach((c) => {
    const l = document.createElement("label");
    const cb = document.createElement("input");
    cb.type = "checkbox"; cb.checked = true;
    cb.addEventListener("change", () => { cb.checked ? hiddenCats.delete(c.slug) : hiddenCats.add(c.slug); applyVisibility(); });
    const dot = document.createElement("span");
    dot.className = "cat-dot " + (c.ci < 0 ? "c99" : "c" + (c.ci % 10));
    l.append(cb, dot, document.createTextNode(c.name));
    legend.appendChild(l);
  });
  const catOf = (n) => (n.kind === "thought" ? "__t" : n.cat);
  function applyVisibility() {
    nodes.forEach((n) => (n.el.style.display = hiddenCats.has(catOf(n)) ? "none" : ""));
    edges.forEach((e) => (e.el.style.display = hiddenCats.has(catOf(e.a)) || hiddenCats.has(catOf(e.b)) ? "none" : ""));
  }

  // tooltip and highlight
  function focus(n, ev) {
    if (!n) {
      tip.hidden = true;
      nodes.forEach((m) => m.el.classList.remove("dim"));
      edges.forEach((e) => e.el.classList.remove("dim", "hl"));
      return;
    }
    const nb = neighbors[n.id] || new Set();
    nodes.forEach((m) => m.el.classList.toggle("dim", m !== n && !nb.has(m.id)));
    edges.forEach((e) => {
      const on = e.a === n || e.b === n;
      e.el.classList.toggle("hl", on);
      e.el.classList.toggle("dim", !on);
    });
    const notes = edges.filter((e) => (e.a === n || e.b === n) && e.note).map((e) => `<div class="muted">↔ ${esc((e.a === n ? e.b : e.a).label)}: ${esc(e.note)}</div>`).join("");
    tip.innerHTML = `<b>${esc(n.title)}</b><div>${esc(n.tldr || "")}</div>${notes}`;
    tip.hidden = false;
    placeTip(ev);
  }
  function placeTip(ev) {
    const r = svg.getBoundingClientRect();
    let x = ev.clientX - r.left + 14, y = ev.clientY - r.top + 14;
    if (x + 330 > r.width) x = ev.clientX - r.left - 334;
    tip.style.left = x + "px"; tip.style.top = y + "px";
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

  // zoom and pan
  let tx = 0, ty = 0, k = 1;
  function applyView() { view.setAttribute("transform", `translate(${W() / 2 + tx},${H() / 2 + ty}) scale(${k})`); }
  svg.addEventListener("wheel", (e) => {
    e.preventDefault();
    const r = svg.getBoundingClientRect();
    const mx = e.clientX - r.left - W() / 2 - tx, my = e.clientY - r.top - H() / 2 - ty;
    const f = Math.exp(-e.deltaY * 0.0015), nk = Math.min(4, Math.max(0.2, k * f));
    tx -= mx * (nk / k - 1); ty -= my * (nk / k - 1); k = nk;
    applyView();
  }, { passive: false });
  let pan = null, drag = null, moved = false;
  svg.addEventListener("pointerdown", (e) => { if (!drag) { pan = { x: e.clientX - tx, y: e.clientY - ty }; svg.style.cursor = "grabbing"; } });
  function startDrag(e, n) { e.stopPropagation(); drag = n; moved = false; n.fixed = true; heat(0.3); }
  window.addEventListener("pointermove", (e) => {
    if (drag) {
      const r = svg.getBoundingClientRect();
      drag.x = (e.clientX - r.left - W() / 2 - tx) / k;
      drag.y = (e.clientY - r.top - H() / 2 - ty) / k;
      moved = true; heat(0.3);
    } else if (pan) { tx = e.clientX - pan.x; ty = e.clientY - pan.y; applyView(); }
  });
  window.addEventListener("pointerup", () => {
    if (drag) {
      if (!moved) location.href = drag.url;
      drag.fixed = false; drag = null;
    }
    pan = null; svg.style.cursor = "";
  });

  // force layout
  let alpha = 1;
  function heat(a) { if (alpha < a) { alpha = a; if (!running) loop(); } }
  let running = false;
  function tick() {
    const rep = 6000, spring = 0.04, len = 190;
    for (let i = 0; i < nodes.length; i++) {
      const a = nodes[i];
      for (let j = i + 1; j < nodes.length; j++) {
        const b = nodes[j];
        let dx = a.x - b.x, dy = a.y - b.y, d2 = dx * dx + dy * dy + 0.01;
        if (d2 > 250000) continue;
        const f = rep / d2, d = Math.sqrt(d2);
        dx /= d; dy /= d;
        a.vx += dx * f; a.vy += dy * f; b.vx -= dx * f; b.vy -= dy * f;
      }
    }
    edges.forEach((e) => {
      const dx = e.b.x - e.a.x, dy = e.b.y - e.a.y, d = Math.sqrt(dx * dx + dy * dy) || 1;
      const f = (d - len) * spring;
      e.a.vx += (dx / d) * f; e.a.vy += (dy / d) * f; e.b.vx -= (dx / d) * f; e.b.vy -= (dy / d) * f;
    });
    // cluster by category + pull to center
    const cent = {};
    nodes.forEach((n) => { const c = catOf(n); (cent[c] = cent[c] || { x: 0, y: 0, n: 0 }); cent[c].x += n.x; cent[c].y += n.y; cent[c].n++; });
    nodes.forEach((n) => {
      const c = cent[catOf(n)];
      n.vx += (c.x / c.n - n.x) * 0.006 - n.x * 0.004;
      n.vy += (c.y / c.n - n.y) * 0.006 - n.y * 0.004;
      if (!n.fixed) { n.x += n.vx * alpha; n.y += n.vy * alpha; }
      n.vx *= 0.55; n.vy *= 0.55;
    });
  }
  function draw() {
    edges.forEach((e) => { e.el.setAttribute("x1", e.a.x); e.el.setAttribute("y1", e.a.y); e.el.setAttribute("x2", e.b.x); e.el.setAttribute("y2", e.b.y); });
    nodes.forEach((n) => n.el.setAttribute("transform", `translate(${n.x},${n.y})`));
  }
  function loop() {
    running = true;
    tick(); draw();
    alpha *= 0.985;
    if (alpha > 0.02) requestAnimationFrame(loop);
    else running = false;
  }
  for (let i = 0; i < 200; i++) { tick(); alpha *= 0.99; }
  alpha = 0.25;
  (function fit() {
    if (!nodes.length) return;
    const xs = nodes.map((n) => n.x), ys = nodes.map((n) => n.y);
    const x0 = Math.min(...xs) - 80, x1 = Math.max(...xs) + 80, y0 = Math.min(...ys) - 40, y1 = Math.max(...ys) + 50;
    k = Math.min(1.2, W() / (x1 - x0), H() / (y1 - y0));
    tx = -((x0 + x1) / 2) * k; ty = -((y0 + y1) / 2) * k;
  })();
  applyView(); draw(); loop();
  window.addEventListener("resize", applyView);
})();
