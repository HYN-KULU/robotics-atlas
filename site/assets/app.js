// Robotics Atlas — search, list filters, tabs
(function () {
  const ROOT = document.body.dataset.root || "";
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const escH = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ---------------- global search
  const overlay = $("#search-overlay");
  const input = $("#search-input");
  const results = $("#search-results");
  let sel = 0;
  const INDEX = (window.SEARCH_INDEX || []).map((d) => ({
    ...d,
    _t: (d.t + " " + (d.s || "")).toLowerCase(),
    _k: (d.k || []).join(" ").toLowerCase(),
    _d: (d.d || "").toLowerCase(),
    _b: (d.b || "").toLowerCase(),
  }));

  function openSearch() {
    overlay.hidden = false;
    input.value = "";
    render("");
    setTimeout(() => input.focus(), 0);
  }
  function closeSearch() { overlay.hidden = true; }
  function highlight(text, terms) {
    let out = escH(text);
    terms.forEach((t) => {
      if (!t) return;
      const re = new RegExp("(" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "ig");
      out = out.replace(re, "<mark>$1</mark>");
    });
    return out;
  }
  function snippet(body, terms) {
    const lb = body.toLowerCase();
    for (const t of terms) {
      const i = lb.indexOf(t);
      if (i >= 0) {
        const s = Math.max(0, i - 40);
        return (s > 0 ? "…" : "") + body.slice(s, i + 90) + "…";
      }
    }
    return "";
  }
  function render(q) {
    const terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    let items;
    if (!terms.length) {
      items = INDEX.slice(0, 10).map((d) => ({ d, s: 0 }));
    } else {
      items = INDEX.map((d) => {
        let s = 0;
        for (const t of terms) {
          let hit = 0;
          if (d._t.includes(t)) hit += 10;
          if (d._k.includes(t)) hit += 6;
          if (d._d.includes(t)) hit += 3;
          if (d._b.includes(t)) hit += 1;
          if (!hit) return { d, s: 0 };
          s += hit;
        }
        return { d, s };
      }).filter((x) => x.s > 0).sort((a, b) => b.s - a.s).slice(0, 15);
    }
    sel = 0;
    results.innerHTML = items.length
      ? items.map(({ d }, i) => {
          const sn = terms.length && !d._d.includes(terms[0]) ? snippet(d.b || "", terms) : d.d;
          return `<a class="sr${i === 0 ? " sel" : ""}" href="${ROOT}${d.u}"><b>${highlight(d.s ? d.s + " · " + d.t : d.t, terms)}</b>` +
            `<span class="sr-meta">${d.y === "thought" ? "Thought" : d.y === "follow" ? "Following" : escH(d.c || "")}</span><p>${highlight(sn || "", terms)}</p></a>`;
        }).join("")
      : `<div class="sr"><p>No results for “${escH(q)}”</p></div>`;
  }
  if (overlay) {
    $("#search-open").addEventListener("click", openSearch);
    overlay.addEventListener("click", (e) => { if (e.target === overlay) closeSearch(); });
    input.addEventListener("input", () => render(input.value));
    input.addEventListener("keydown", (e) => {
      const rs = $$(".sr[href]", results);
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (!rs.length) return;
        rs[sel] && rs[sel].classList.remove("sel");
        sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + rs.length) % rs.length;
        rs[sel].classList.add("sel");
        rs[sel].scrollIntoView({ block: "nearest" });
      } else if (e.key === "Enter" && rs[sel]) {
        location.href = rs[sel].href;
      }
    });
    document.addEventListener("keydown", (e) => {
      const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
      if ((e.key === "/" && !typing) || ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k")) {
        e.preventDefault();
        openSearch();
      } else if (e.key === "Escape" && !overlay.hidden) closeSearch();
    });
  }

  // ---------------- list filters
  const lib = $("#library");
  if (lib) {
    const cards = $$("#cards .card");
    const fText = $("#f-text"), fStatus = $("#f-status"), fSort = $("#f-sort"), fCat = $("#f-cat"), fType = $("#f-type"), fTier = $("#f-tier"), fCount = $("#f-count");
    const active = new Set();
    const params = new URLSearchParams(location.search);
    if (params.get("kw")) active.add(params.get("kw"));
    if (params.get("type") && fType) fType.value = params.get("type");
    if (params.get("status")) fStatus.value = params.get("status");
    if (params.get("tier") && fTier) fTier.value = params.get("tier");
    if (params.get("q")) fText.value = params.get("q");
    $$(".kw-toggle").forEach((b) => {
      if (active.has(b.dataset.kw)) b.classList.add("on");
      b.addEventListener("click", () => {
        b.classList.toggle("on");
        b.classList.contains("on") ? active.add(b.dataset.kw) : active.delete(b.dataset.kw);
        apply();
      });
    });
    // show a chip for a keyword from the URL even if it is not in the top 30
    active.forEach((k) => {
      if (!$$(".kw-toggle").some((b) => b.dataset.kw === k)) {
        const b = document.createElement("button");
        b.className = "chip kw-toggle on"; b.type = "button"; b.dataset.kw = k; b.textContent = k;
        b.addEventListener("click", () => { active.delete(k); b.remove(); apply(); });
        $(".kw-row").prepend(b);
      }
    });
    function apply() {
      const q = fText.value.toLowerCase().trim();
      let n = 0;
      cards.forEach((c) => {
        const kws = c.dataset.kw.split("|");
        const ok =
          (!q || c.dataset.title.includes(q) || c.dataset.kw.toLowerCase().includes(q)) &&
          (!fStatus.value || c.dataset.status === fStatus.value) &&
          (!fType || !fType.value || c.dataset.type === fType.value) &&
          (!fTier || !fTier.value || (fTier.value === "-" ? !c.dataset.tier : c.dataset.tier === fTier.value)) &&
          (!fCat || !fCat.value || c.dataset.cats.split("|").includes(fCat.value)) &&
          [...active].every((k) => kws.includes(k));
        c.hidden = !ok;
        if (ok) n++;
      });
      fCount.textContent = `${n} / ${cards.length} items`;
      const key = fSort.value;
      const grid = $("#cards");
      cards.slice().sort((a, b) => {
        if (key === "title") return a.dataset.title.localeCompare(b.dataset.title);
        if (key === "year") return (+b.dataset.year) - (+a.dataset.year);
        return b.dataset.added.localeCompare(a.dataset.added);
      }).forEach((c) => grid.appendChild(c));
    }
    [fText, fStatus, fSort, fCat, fType, fTier].forEach((el) => el && el.addEventListener("input", apply));
    apply();
  }

  // ---------------- tabs (TODOs & Thoughts)
  const tabs = $$(".tab");
  if (tabs.length) {
    function show(name) {
      tabs.forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
      $$(".tab-panel").forEach((p) => (p.hidden = p.id !== "tab-" + name));
    }
    tabs.forEach((t) => t.addEventListener("click", () => { show(t.dataset.tab); history.replaceState(null, "", "#" + t.dataset.tab); }));
    const h = location.hash.slice(1);
    if (h && $("#tab-" + h)) show(h);
    const tf = $("#todo-filter");
    if (tf) tf.addEventListener("input", () => {
      const q = tf.value.toLowerCase();
      $$("#tab-todos .todo-group").forEach((g) => {
        let any = false;
        $$(".todo-item", g).forEach((li) => { const ok = li.dataset.text.includes(q); li.hidden = !ok; any = any || ok; });
        g.hidden = !any;
      });
    });
  }
})();
