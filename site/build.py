#!/usr/bin/env python3
"""Robotics Atlas static site generator.

Usage:
  python site/build.py              # build into _site/
  python site/build.py --serve      # build and preview at http://localhost:8000
  python site/build.py --catalog    # print id/type/title/keywords/TLDR of all items (for Claude to find links)
  python site/build.py --strict     # exit non-zero on warnings (for CI)

Requires: PyYAML, Markdown  (pip install pyyaml markdown)
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import hashlib
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent.parent
SITE_SRC = Path(__file__).resolve().parent
OUT = Path(os.environ["ATLAS_OUT"]).resolve() if os.environ.get("ATLAS_OUT") else ROOT / "_site"
WARNINGS: list[str] = []


def warn(msg: str) -> None:
    WARNINGS.append(msg)
    print(f"  ! {msg}", file=sys.stderr)


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


# --------------------------------------------------------------------------- loading

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.S)


def read_doc(path: Path):
    text = path.read_text(encoding="utf-8")
    m = FM_RE.match(text)
    if not m:
        return {}, text
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as e:
        warn(f"{path.relative_to(ROOT)}: failed to parse frontmatter YAML: {e}")
        fm = {}
    return fm, m.group(2)


def as_list(v):
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        return list(v)
    return [v]


def to_date(v):
    if isinstance(v, dt.date):
        return v
    if isinstance(v, str):
        try:
            return dt.date.fromisoformat(v.strip())
        except ValueError:
            return None
    return None


class Doc:
    """A library item (paper, blog post, news, tweet, video...) or a Following page."""

    def __init__(self, kind, id, src, rel_dir, fm, body):
        self.kind = kind  # "item" | "follow"
        self.group = str(fm.get("group") or "researcher") if kind == "follow" else ""
        self.works = []  # follow pages: [(item Doc, note)]
        self.models = []  # company follow pages: [(item Doc, note)] items that use their models
        self.followed = []  # items: [(follow Doc, role)]
        self.id = id
        self.src = src  # source .md path
        self.rel_dir = rel_dir  # output dir (relative to site root)
        self.fm = fm
        self.body = body
        self.title = str(fm.get("title") or id)
        self.short = str(fm.get("short") or "")
        self.keywords = [str(k) for k in as_list(fm.get("keywords"))]
        self.tldr = str(fm.get("tldr") or "").strip()
        self.categories = [str(c) for c in as_list(fm.get("categories") or fm.get("category"))]
        self.type = str(fm.get("type") or "paper").lower() if kind == "item" else ""
        self.status = str(fm.get("status") or ("to-read" if kind == "item" else ""))
        self.added = to_date(fm.get("added"))
        self.reviewed = to_date(fm.get("reviewed"))
        self.date = to_date(fm.get("date"))  # publication date (blogs, news, tweets)
        self.year = fm.get("year") or (self.date.year if self.date else None)
        self.related = []  # [(id, note)]
        for r in as_list(fm.get("related")):
            if isinstance(r, dict):
                self.related.append((str(r.get("id")), str(r.get("note") or "")))
            else:
                self.related.append((str(r), ""))
        self.html = ""
        self.toc = ""
        self.todos = []  # dict(text, done, section)
        self.callouts = []  # dict(type, title, html, section)
        self.margin_notes = []  # [!me] callouts shown in the right column (items only)
        self.my_notes_html = ""  # content of the "## My Notes" section (items only)
        self.links_out = set()  # wikilink targets

    @property
    def label(self):
        return self.short or self.title

    def url(self, root=""):
        return f"{root}{self.rel_dir}/index.html"

    @property
    def depth(self):
        return len(Path(self.rel_dir).parts)


def load_all(cfg):
    docs: dict[str, Doc] = {}
    cat_slugs = {c["slug"] for c in cfg["categories"]}
    types = cfg.get("types", {})
    for md in sorted((ROOT / "items").glob("**/index.md")):
        fm, body = read_doc(md)
        pid = str(fm.get("id") or md.parent.name)
        rel = md.parent.relative_to(ROOT).as_posix()
        d = Doc("item", pid, md, rel, fm, body)
        if not d.categories:
            # default category: the top-level folder it lives in
            parts = md.parent.relative_to(ROOT / "items").parts
            d.categories = [parts[0]] if len(parts) > 1 else []
        for c in d.categories:
            if c not in cat_slugs:
                warn(f"{pid}: unknown category '{c}' (add it to atlas.yml)")
        if types and d.type not in types:
            warn(f"{pid}: unknown type '{d.type}' (add it to atlas.yml)")
        tiers = cfg.get("tiers") or {}
        if fm.get("tier") and tiers and str(fm["tier"]).strip().upper() not in tiers:
            warn(f"{pid}: tier must be one of {list(tiers)}")
        ideas = {i["slug"] for i in cfg.get("ideas") or []}
        if fm.get("idea") and fm["idea"] not in ideas:
            warn(f"{pid}: unknown idea '{fm['idea']}' (add it to atlas.yml ideas)")
        for f in ("title", "tldr", "keywords"):
            if not fm.get(f):
                warn(f"{pid}: missing field '{f}'")
        if pid in docs:
            warn(f"duplicate id: {pid}")
        docs[pid] = d
    fdir = ROOT / "following"
    for md in sorted(fdir.glob("*.md")) if fdir.exists() else []:
        fm, body = read_doc(md)
        fid = str(fm.get("id") or md.stem)
        d = Doc("follow", fid, md, f"following/{fid}", fm, body)
        if d.group not in ("researcher", "company"):
            warn(f"{fid}: group must be researcher or company")
        sectors = {s["slug"] for s in cfg.get("company_sectors") or []}
        if d.group == "company" and sectors and fm.get("sector") not in sectors:
            warn(f"{fid}: sector must be one of {sorted(sectors)}")
        if fid in docs:
            warn(f"duplicate id: {fid}")
        docs[fid] = d
    for i in cfg.get("ideas") or []:
        if i.get("rep") not in docs:
            warn(f"idea {i['slug']}: rep '{i.get('rep')}' does not exist")
    return docs


def norm_name(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def attach_following(docs):
    """Link each followed person/org to library items: by author-name match, plus hand-listed works/models."""
    items = [d for d in docs.values() if d.kind == "item"]
    for f in [d for d in docs.values() if d.kind == "follow"]:
        aliases = {norm_name(a) for a in as_list(f.fm.get("aliases"))} | {norm_name(f.title)}
        works = {}
        # not_works: items whose author-name match is a different person with the same name
        excluded = {str(x) for x in as_list(f.fm.get("not_works"))}
        for it in items:
            auths = it.fm.get("authors") or []
            auths = [auths] if isinstance(auths, str) else auths
            if it.id not in excluded and any(norm_name(a) in aliases for a in auths):
                works[it.id] = "Author"
        for key, target in (("works", works), ("models_in", None)):
            entries = {}
            for e in as_list(f.fm.get(key)):
                rid, note = (str(e.get("id")), str(e.get("note") or "")) if isinstance(e, dict) else (str(e), "")
                if rid not in docs or docs[rid].kind != "item":
                    warn(f"{f.id}: '{rid}' in {key} is not a library item")
                    continue
                entries[rid] = note
            if target is not None:
                for rid, note in entries.items():
                    target[rid] = note or target.get(rid, "")
            else:
                f.models = [(docs[r], n) for r, n in entries.items()]
        f.works = [(docs[r], n) for r, n in works.items()]
        key = lambda x: (str(x[0].year or ""), str(x[0].date or x[0].added or ""))
        f.works.sort(key=key, reverse=True)
        f.models.sort(key=key, reverse=True)
        for it, n in f.works:
            it.followed.append((f, "work"))
        for it, n in f.models:
            it.followed.append((f, "model"))


# --------------------------------------------------------------------------- Markdown

MATH_BLOCK = re.compile(r"\$\$(.+?)\$\$", re.S)
MATH_INLINE = re.compile(r"(?<![\\$\w])\$(?!\s)([^$\n]+?)(?<!\s)\$(?![\w$])")
FENCE = re.compile(r"(^```.*?^```[^\n]*$|^~~~.*?^~~~[^\n]*$)", re.S | re.M)
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|([^\]]+))?\]\]")
SHORTCODE = re.compile(r"^\{\{\s*(viz|video|embed)\s*:\s*(\S+)([^}]*)\}\}\s*$", re.M)
TODO_LINE = re.compile(r"^\s*[-*]\s+\[([ xX])\]\s+(.+)$")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def parse_attrs(s):
    return {k: (a if a else b) for k, a, b in re.findall(r'(\w+)\s*=\s*(?:"([^"]*)"|(\S+))', s)}


def youtube_id(url):
    m = re.match(r"https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?v=|embed/|shorts/|live/)|youtu\.be/)([\w-]{11})", url)
    return m.group(1) if m else None


def render_shortcode(m):
    kind, target, attrs = m.group(1), m.group(2), parse_attrs(m.group(3))
    caption = attrs.get("caption", "").replace("_", " ")
    if kind == "viz" or kind == "embed":
        h = attrs.get("height", "460")
        out = (
            f'<figure class="viz-frame"><iframe src="{esc(target)}" loading="lazy" '
            f'style="height:{esc(h)}px" title="{esc(caption or target)}"></iframe>'
            f'<figcaption><span>{esc(caption)}</span>'
            f'<a href="{esc(target)}" target="_blank" rel="noopener">Open in new tab ↗</a></figcaption></figure>'
        )
    elif (yt := youtube_id(target)):  # YouTube links need the embed player, not <video>
        out = (
            f'<figure class="video-frame"><iframe src="https://www.youtube-nocookie.com/embed/{esc(yt)}" '
            f'loading="lazy" allowfullscreen style="width:100%;aspect-ratio:16/9;border:0" '
            f'allow="accelerometer; encrypted-media; gyroscope; picture-in-picture" title="{esc(caption or "Video")}"></iframe>'
            + (f"<figcaption>{esc(caption)}</figcaption>" if caption else "")
            + "</figure>"
        )
    else:  # video
        out = (
            f'<figure class="video-frame"><video src="{esc(target)}" controls muted loop playsinline '
            f'preload="metadata"></video>'
            + (f"<figcaption>{esc(caption)}</figcaption>" if caption else "")
            + "</figure>"
        )
    return "\n" + out + "\n"


def protect(text, store):
    """Replace code blocks and math with placeholders so Markdown leaves them alone."""

    def keep(kind):
        def f(m):
            store.append((kind, m.group(0)))
            return f"\x00PH{len(store) - 1}\x00"

        return f

    text = FENCE.sub(keep("code"), text)
    text = MATH_BLOCK.sub(keep("mathblock"), text)
    text = MATH_INLINE.sub(keep("math"), text)
    return text


def restore(htmltext, store):
    def f(m):
        kind, raw = store[int(m.group(1))]
        if kind == "html":
            return restore(raw, store)
        if kind == "code":
            return markdown.markdown(raw, extensions=["fenced_code"])
        if kind == "mathblock":
            return f'<div class="math">{esc(raw)}</div>'
        return f'<span class="math">{esc(raw)}</span>'

    # placeholders may end up wrapped in <p>
    htmltext = re.sub(r"<p>\x00PH(\d+)\x00</p>", f, htmltext)
    return re.sub(r"\x00PH(\d+)\x00", f, htmltext)


CALLOUT_NAMES = {
    "me": ("My note", "✎"),
    "idea": ("Idea", "💡"),
    "question": ("Question", "?"),
    "claude": ("Claude", "✳"),
    "todo": ("TODO", "☐"),
    "note": ("Note", "i"),
    "warning": ("Warning", "!"),
    "quote": ("Quote", "❝"),
}

MY_NOTES = "My Notes"  # item section shown in the right column instead of the body

CALLOUT_START = re.compile(r"^>\s*\[!(\w+)\]\s*(.*)$")


def tasks_html(out):
    out = re.sub(r"<li>(\s*<p>)?\[ \]\s*", lambda m: f'<li class="task">{m.group(1) or ""}<input type="checkbox" disabled> ', out)
    return re.sub(r"<li>(\s*<p>)?\[[xX]\]\s*", lambda m: f'<li class="task done">{m.group(1) or ""}<input type="checkbox" checked disabled> ', out)


def extract_callouts(text, doc, store):
    """Render blockquotes starting with `> [!type] Title` as callouts (each block is separate; a blank line ends it)."""
    lines = text.split("\n")
    out, i, section, in_fence = [], 0, "", False
    while i < len(lines):
        line = lines[i]
        hm = HEADING.match(line)
        if hm:
            section = hm.group(2)
        m = CALLOUT_START.match(line)
        if not m:
            out.append(line)
            i += 1
            continue
        typ, title = m.group(1).lower(), m.group(2).strip()
        body = []
        i += 1
        while i < len(lines) and lines[i].startswith(">"):
            body.append(re.sub(r"^>\s?", "", lines[i]))
            i += 1
        inner = tasks_html(markdown.markdown("\n".join(body), extensions=["extra", "sane_lists"]))
        name, icon = CALLOUT_NAMES.get(typ, (typ, "•"))
        h = (
            f'<div class="callout callout-{esc(typ)}"><div class="callout-title">'
            f'<span class="callout-icon">{esc(icon)}</span>{esc(title or name)}</div>'
            f'<div class="callout-body">{inner}</div></div>'
        )
        if typ in ("me", "idea", "question"):
            doc.callouts.append({"type": typ, "title": title or name, "html": inner, "section": section})
        if typ == "me" and doc.kind == "item" and section != MY_NOTES:
            # a margin note: shown in the right column, leaving a small marker in the text
            n = len(doc.margin_notes) + 1
            doc.margin_notes.append({"n": n, "title": title, "html": inner, "section": section})
            h = f'<div class="note-mark" id="note-{n}"><a href="#side-note-{n}" title="My note {n}">✎ {n}</a></div>'
        store.append(("html", h))
        out.extend(["", f"\x00PH{len(store) - 1}\x00", ""])
    return "\n".join(out)


def render_markdown(doc: Doc, docs: dict[str, Doc], root: str):
    text = doc.body

    # 1) collect TODOs (with their section)
    section = ""
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        hm = HEADING.match(line)
        if hm:
            section = hm.group(2)
            continue
        tm = TODO_LINE.match(line)
        if tm:
            t = WIKILINK.sub(lambda m: m.group(3) or (docs[m.group(1).strip()].label if m.group(1).strip() in docs else m.group(1)), tm.group(2).strip())
            t = re.sub(r"\*\*|__|`", "", t)
            doc.todos.append({"text": t, "done": tm.group(1) != " ", "section": section})

    store: list = []
    text = protect(text, store)
    text = SHORTCODE.sub(render_shortcode, text)

    def wl(m):
        target, anchor, label = m.group(1).strip(), m.group(2), m.group(3)
        d = docs.get(target)
        if not d:
            warn(f"{doc.id}: links to missing document [[{target}]]")
            return f'<span class="broken-link" title="Missing">{esc(label or target)}</span>'
        doc.links_out.add(target)
        href = d.url(root) + (f"#{anchor}" if anchor else "")
        return f'<a class="wikilink" href="{esc(href)}">{esc(label or d.label)}</a>'

    text = WIKILINK.sub(wl, text)

    text = extract_callouts(text, doc, store)

    md = markdown.Markdown(
        extensions=["extra", "toc", "sane_lists"],
        extension_configs={"toc": {"permalink": "#", "toc_depth": "2-3"}},
    )
    out = md.convert(text)
    doc.toc = md.toc if "<li>" in md.toc else ""
    out = tasks_html(out)
    out = restore(out, store)
    for c in doc.callouts + doc.margin_notes:
        c["html"] = restore(c["html"], store)
    if doc.kind == "item":
        # move the "## My Notes" section out of the body and the contents list
        m = re.search(r'<h2 id="([^"]*)">' + re.escape(MY_NOTES) + r'.*?</h2>(.*?)(?=<h2 |\Z)', out, flags=re.S)
        if m:
            doc.my_notes_html = m.group(2).strip()
            out = out[: m.start()] + out[m.end():]
            doc.toc = re.sub(r'<li><a[^>]*href="#' + re.escape(m.group(1)) + r'"[^>]*>.*?</a>\s*(<ul>.*?</ul>\s*)?</li>\s*', "", doc.toc, flags=re.S)
    doc.html = out


def plain_text(htmltext: str) -> str:
    t = re.sub(r"<(script|style|iframe)[^>]*>.*?</\1>", " ", htmltext, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


# --------------------------------------------------------------------------- templates

def page(cfg, root, title, body, active="", extra_head="", math=False):
    s = cfg["site"]
    nav = [
        ("index.html", "Home", "home"),
        ("library/index.html", "Library", "library"),
        ("reading/index.html", "Reading", "reading"),
        ("graph/index.html", "Graph", "graph"),
        ("following/index.html", "Following", "following"),
        ("tags/index.html", "Keywords", "tags"),
    ]
    navh = "".join(
        f'<a href="{root}{h}" class="{"active" if a == active else ""}">{t}</a>' for h, t, a in nav
    )
    mathjs = (
        '<script>window.MathJax={tex:{inlineMath:[["$","$"]],displayMath:[["$$","$$"]]},'
        'options:{processHtmlClass:"math",ignoreHtmlClass:".*"}};</script>'
        '<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-chtml.js"></script>'
        if math
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · {esc(s["title"])}</title>
<link rel="stylesheet" href="{root}assets/style.css?v={asset_v('style.css')}">
{extra_head}{mathjs}
</head><body data-root="{root}">
<header class="topbar"><div class="topbar-inner">
<a class="brand" href="{root}index.html"><span class="brand-mark">◆</span>{esc(s["title"])}</a>
<nav>{navh}</nav>
<button class="search-btn" id="search-open" type="button">Search <kbd>/</kbd></button>
</div></header>
<main>{body}</main>
<div class="search-overlay" id="search-overlay" hidden>
  <div class="search-box"><input id="search-input" type="search" placeholder="Search titles, keywords, TLDRs, full notes…" autocomplete="off">
  <div id="search-results"></div><div class="search-hint">↑↓ select · Enter open · Esc close</div></div>
</div>
<script src="{root}assets/search-index.js?v={asset_v('search-index.js')}"></script>
<script src="{root}assets/app.js?v={asset_v('app.js')}"></script>
</body></html>"""


def chip(kw, root):
    return f'<a class="chip" href="{root}library/index.html?kw={esc(kw)}">{esc(kw)}</a>'


def tier_pill(cfg, d):
    t = str(d.fm.get("tier") or "").strip().upper()
    if not t:
        return ""
    desc = (cfg.get("tiers") or {}).get(t, "")
    why = str(d.fm.get("tier_why") or "")
    tip = f"Tier {t}: {desc}" + (f" — {why}" if why else "")
    return f'<span class="tier tier-{esc(t.lower())}" title="{esc(tip)}">{esc(t)}</span>'


def idea_of(cfg, d):
    slug = d.fm.get("idea")
    return next((i for i in cfg.get("ideas") or [] if i["slug"] == slug), None) if slug else None


def tier_box(cfg, d, docs, root):
    t = str(d.fm.get("tier") or "").strip().upper()
    if not t:
        return ""
    desc = (cfg.get("tiers") or {}).get(t, "")
    why = d.fm.get("tier_why") or ""
    idea = idea_of(cfg, d)
    idea_h = ""
    if idea:
        r = docs.get(idea.get("rep"))
        rep_h = "" if not r or r.id == d.id else f' · read <a href="{r.url(root)}">{esc(r.label)}</a> for this idea'
        role = " (representative)" if r and r.id == d.id else ""
        idea_h = (f'<div class="tier-idea">Idea{role}: <a href="{root}reading/index.html#idea-{esc(idea["slug"])}">'
                  f'{esc(idea["name"])}</a>{rep_h}</div>')
    return (f'<div class="tier-box">{tier_pill(cfg, d)}<span class="tier-desc">{esc(desc)}</span>'
            f'{f"<div class=tier-why>{esc(why)}</div>" if why else ""}{idea_h}</div>')


def reading_page(cfg, docs, root):
    items = [d for d in docs.values() if d.kind == "item"]
    order = {k: i for i, k in enumerate(cfg.get("tiers") or {})}
    tkey = lambda d: (order.get(str(d.fm.get("tier") or "").upper(), 9), d.label.lower())

    def row(d, show_idea=False):
        idea = idea_of(cfg, d) if show_idea else None
        extra = f' <span class="muted">· {esc(idea["name"])}</span>' if idea else ""
        return (f'<li>{tier_pill(cfg, d)} <a href="{d.url(root)}">{esc(d.label)}</a>{extra}'
                f'<div class="muted reading-why">{esc(d.fm.get("tier_why") or "")}</div></li>')

    s_items = sorted([d for d in items if str(d.fm.get("tier") or "").upper() == "S"], key=tkey)
    blocks = []
    for idea in cfg.get("ideas") or []:
        mem = sorted([d for d in items if d.fm.get("idea") == idea["slug"]], key=lambda d: (d.id != idea.get("rep"), tkey(d)))
        if not mem:
            continue
        blocks.append(f'<section class="idea-block" id="idea-{esc(idea["slug"])}"><h3>{esc(idea["name"])} '
                      f'<span class="muted">({len(mem)})</span></h3><p class="idea-inc">{esc(idea.get("increment", ""))}</p>'
                      f'<ul class="reading-list">{"".join(row(d) for d in mem)}</ul></section>')
    loose = sorted([d for d in items if not d.fm.get("idea")], key=tkey)
    untiered = [d for d in items if not d.fm.get("tier")]
    tiers = "".join(f"<li><b>{esc(k)}</b> · {esc(v)}</li>" for k, v in (cfg.get("tiers") or {}).items())
    counts = Counter(str(d.fm.get("tier") or "-").upper() for d in items)
    body = f"""<section class="page-head"><h1>Reading</h1>
<p class="muted">Track idea increments, not paper increments. Claude assigns each item a tier; recalibrate by editing <code>tier:</code> / <code>tier_why:</code> in its frontmatter.
{' · '.join(f'{k}: {counts.get(k, 0)}' for k in (cfg.get("tiers") or {}))}{f' · untiered: {len(untiered)}' if untiered else ''}</p>
<ul class="tier-legend">{tiers}</ul></section>
<section><h2 class="sec-title">Read closely (S)</h2><ul class="reading-list">{"".join(row(d, True) for d in s_items) or '<li class="muted">None</li>'}</ul></section>
<section><h2 class="sec-title">Ideas <span class="muted">({len(blocks)})</span></h2>
<p class="muted">Each idea lists its representative first; the rest of a cluster is usually enough at title-and-abstract level.</p>{"".join(blocks)}</section>
<section><h2 class="sec-title">Standalone <span class="muted">({len(loose)})</span></h2><ul class="reading-list">{"".join(row(d) for d in loose)}</ul></section>"""
    return page(cfg, root, "Reading", body, "reading")


def status_pill(cfg, st):
    if not st:
        return ""
    name = cfg.get("statuses", {}).get(st, st)
    return f'<span class="status status-{esc(st)}">{esc(name)}</span>'


def cat_name(cfg, slug):
    for c in cfg["categories"]:
        if c["slug"] == slug:
            return c["name"]
    return slug


def cat_index(cfg, slug):
    for i, c in enumerate(cfg["categories"]):
        if c["slug"] == slug:
            return i
    return 99


def type_name(cfg, t):
    return cfg.get("types", {}).get(t, t.capitalize())


def type_badge(cfg, d):
    return f'<span class="type-badge t-{esc(d.type)}">{esc(type_name(cfg, d.type))}</span>' if d.type else ""


def source_line(d):
    """venue/source and year (or date for non-papers)."""
    when = d.date.isoformat() if (d.date and d.type != "paper") else d.year
    return " · ".join(str(x) for x in [d.fm.get("venue") or d.fm.get("source"), when] if x)


def card(cfg, d: Doc, root, show_cat=True):
    open_todos = sum(1 for t in d.todos if not t["done"])
    cover = d.fm.get("cover")
    cover_src = ""
    if cover:
        cover_src = cover if re.match(r"https?://", str(cover)) else f"{root}{d.rel_dir}/{cover}"
    venue = source_line(d)
    cats = (
        "".join(f'<span class="cat-dot c{cat_index(cfg, c)}"></span>{esc(cat_name(cfg, c))} ' for c in d.categories[:2])
        if show_cat
        else ""
    )
    kws = "".join(chip(k, root) for k in d.keywords[:6])
    rating = d.fm.get("rating")
    stars = f'<span class="rating" title="Rating">{"★" * int(rating)}</span>' if rating else ""
    return f"""<article class="card" data-title="{esc((d.title + ' ' + d.short + ' ' + d.tldr).lower())}"
 data-kw="{esc('|'.join(d.keywords))}" data-status="{esc(d.status)}" data-year="{esc(d.year or 0)}"
 data-added="{esc(d.added or '')}" data-tier="{esc(str(d.fm.get('tier') or '').strip().upper())}" data-type="{esc(d.type)}" data-cats="{esc('|'.join(d.categories))}">
<a class="card-link" href="{d.url(root)}" aria-label="{esc(d.title)}"></a>
{f'<div class="card-cover"><img src="{esc(cover_src)}" alt="" loading="lazy" onerror="this.parentElement.remove()"></div>' if cover_src else ''}
<div class="card-body">
<div class="card-meta">{type_badge(cfg, d)}{cats}<span class="muted">{esc(venue)}</span></div>
<h3>{f'<span class="short">{esc(d.short)}</span>' if d.short else ''}<span class="full">{esc(d.title)}</span></h3>
<p class="tldr">{esc(d.tldr)}</p>
<div class="chips">{kws}</div>
<div class="card-foot">{tier_pill(cfg, d)}{status_pill(cfg, d.status)}{stars}{f'<span class="todo-badge">☐ {open_todos}</span>' if open_todos else ''}</div>
</div></article>"""


def library_body(cfg, papers, root, title, desc="", show_cat=True, cats_filter=False):
    used_types = [t for t in cfg.get("types", {}) if any(p.type == t for p in papers)]
    type_opts = ('<select id="f-type"><option value="">All types</option>' + "".join(f'<option value="{esc(t)}">{esc(type_name(cfg, t))}</option>' for t in used_types) + "</select>") if len(used_types) > 1 or cats_filter else ""
    kw_counts = Counter(k for p in papers for k in p.keywords)
    top_kw = [k for k, _ in kw_counts.most_common(30)]
    statuses = cfg.get("statuses", {})
    tier_opts = "".join(f'<option value="{esc(k)}" title="{esc(v)}">Tier {esc(k)}</option>' for k, v in (cfg.get("tiers") or {}).items())
    status_opts = "".join(f'<option value="{esc(k)}">{esc(v)}</option>' for k, v in statuses.items())
    cat_opts = ""
    if cats_filter:
        cat_opts = '<select id="f-cat"><option value="">All categories</option>' + "".join(
            f'<option value="{esc(c["slug"])}">{esc(c["name"])}</option>' for c in cfg["categories"]
        ) + "</select>"
    papers = sorted(papers, key=lambda p: (str(p.added or ""), str(p.year or "")), reverse=True)
    cards = "\n".join(card(cfg, p, root, show_cat) for p in papers) or '<p class="empty">Nothing here yet.</p>'
    kwh = "".join(f'<button type="button" class="chip kw-toggle" data-kw="{esc(k)}">{esc(k)} <span>{kw_counts[k]}</span></button>' for k in top_kw)
    return f"""<section class="page-head"><h1>{esc(title)}</h1>{f'<p class="muted">{esc(desc)}</p>' if desc else ''}</section>
<section class="filters" id="library">
<div class="filter-row">
<input id="f-text" type="search" placeholder="Filter this list…">
{type_opts}{cat_opts}
<select id="f-status"><option value="">All statuses</option>{status_opts}</select>
<select id="f-tier"><option value="">All tiers</option>{tier_opts}<option value="-">Untiered</option></select>
<select id="f-sort"><option value="added">Recently added</option><option value="year">Year</option><option value="title">Title</option></select>
<span class="muted" id="f-count"></span>
</div>
<div class="kw-row">{kwh}</div>
</section>
<section class="grid" id="cards">{cards}</section>"""


_ASSET_V = {}


def asset_v(name):
    """Short content hash for cache-busting, so browsers never mix new HTML with stale CSS/JS."""
    if name not in _ASSET_V:
        _ASSET_V[name] = hashlib.sha1((ROOT / "site" / "assets" / name).read_bytes()).hexdigest()[:8]
    return _ASSET_V[name]


def item_page(cfg, d: Doc, docs, backlinks, root):
    fm = d.fm
    links = []
    for key, label in (("url", "Original"), ("arxiv", "arXiv"), ("pdf", "PDF"), ("website", "Project page"), ("code", "Code"), ("video", "Video")):
        v = fm.get(key)
        if v:
            href = v if re.match(r"https?://", str(v)) else f"{root}{d.rel_dir}/{v}"
            links.append(f'<a class="btn" href="{esc(href)}" target="_blank" rel="noopener">{label} ↗</a>')
    repo = cfg["site"].get("repo", "")
    if repo and "YOUR_" not in repo:
        rel = d.src.relative_to(ROOT).as_posix()
        links.append(f'<a class="btn ghost" href="https://github.com/{repo}/edit/{cfg["site"].get("branch", "main")}/{rel}" target="_blank" rel="noopener">✎ Edit</a>')
    authors = fm.get("authors")
    if isinstance(authors, list):
        authors = ", ".join(authors)
    venue = source_line(d)
    crumbs = type_badge(cfg, d) + " " + " / ".join(
        f'<a href="{root}c/{esc(c)}/index.html">{esc(cat_name(cfg, c))}</a>' for c in d.categories
    )

    rel_items = []
    for rid, note in d.related:
        r = docs.get(rid)
        if r:
            rel_items.append(f'<li><a href="{r.url(root)}">{esc(r.label)}</a>{f"<span class=muted> — {esc(note)}</span>" if note else ""}</li>')
        else:
            rel_items.append(f'<li><span class="broken-link">{esc(rid)}</span>{f"<span class=muted> — {esc(note)}</span>" if note else ""}</li>')
    bl = [docs[b] for b in sorted(backlinks.get(d.id, [])) if b in docs and b not in dict(d.related)]
    bl_items = [f'<li><a href="{b.url(root)}">{esc(b.label)}</a></li>' for b in bl]
    todo_items = [f"<li>{esc(t['text'])}</li>" for t in d.todos if not t["done"]]

    notes = ""
    for n in d.margin_notes:
        where = f'<div class="note-where">{esc(n["section"])}</div>' if n["section"] else ""
        notes += (
            f'<div class="callout callout-me side-note" id="side-note-{n["n"]}"><div class="callout-title">'
            f'<a class="note-num" href="#note-{n["n"]}" title="Jump to this spot in the text">✎ {n["n"]}</a>'
            f'<span>{esc(n["title"])}</span></div>{where}'
            f'<div class="callout-body">{n["html"]}</div></div>'
        )
    if d.my_notes_html:
        notes += f'<div class="side-notes-free">{d.my_notes_html}</div>'
    if not notes:
        notes = (f'<p class="muted side-empty">Nothing yet. Add <code>&gt; [!me] …</code> anywhere in the note, '
                 f'or write under <code>## {MY_NOTES}</code>.</p>')
    side = f'<div class="side-block side-mynotes"><h4>{MY_NOTES}</h4>{notes}</div>'
    if rel_items:
        side += f'<div class="side-block"><h4>Related</h4><ul>{"".join(rel_items)}</ul></div>'
    if bl_items:
        side += f'<div class="side-block"><h4>Mentioned in</h4><ul>{"".join(bl_items)}</ul></div>'
    if d.followed:
        fl = [f'<li><a href="{f.url(root)}">{esc(f.label)}</a>{"<span class=muted> — their model</span>" if role == "model" else ""}</li>' for f, role in d.followed]
        side += f'<div class="side-block"><h4>Following</h4><ul>{"".join(fl)}</ul></div>'
    if todo_items:
        side += f'<div class="side-block"><h4>Open TODOs</h4><ul class="side-todos">{"".join(todo_items)}</ul></div>'

    meta_bits = [tier_pill(cfg, d), status_pill(cfg, d.status)]
    if fm.get("rating"):
        meta_bits.append(f'<span class="rating">{"★" * int(fm["rating"])}</span>')
    if d.added:
        meta_bits.append(f'<span class="muted">Added {d.added}</span>')
    if d.reviewed:
        meta_bits.append(f'<span class="muted">Last reviewed {d.reviewed}</span>')

    body = f"""<article class="paper">
<header class="paper-head">
<div class="crumbs">{crumbs}</div>
<h1>{f'<span class="short">{esc(d.short)}</span>' if d.short else ''}{esc(d.title)}</h1>
<div class="authors">{esc(authors or '')}</div>
<div class="venue">{esc(venue)}</div>
<div class="paper-links">{''.join(links)}</div>
<div class="chips">{''.join(chip(k, root) for k in d.keywords)}</div>
<div class="paper-meta">{' '.join(meta_bits)}</div>
{f'<div class="tldr-box"><span class="tldr-label">TL;DR</span>{esc(d.tldr)}</div>' if d.tldr else ''}
{tier_box(cfg, d, docs, root)}
</header>
<div class="paper-layout three">
<nav class="paper-toc">{f'<div class="side-block"><h4>Contents</h4>{d.toc}</div>' if d.toc else ''}</nav>
<div class="prose">{d.html}</div>
<aside class="paper-side">{side}</aside>
</div>
</article>"""
    has_math = 'class="math"' in d.html
    return page(cfg, root, d.label, body, "library", math=has_math)


def follow_table(cfg, rows, root, note_head):
    if not rows:
        return '<p class="muted">Nothing in the library yet.</p>'
    tr = "".join(
        f'<tr><td>{esc(it.year or "")}</td><td>{type_badge(cfg, it)} <a href="{it.url(root)}">{esc(it.label)}</a>'
        f'<div class="muted" style="font-size:13px">{esc(it.title if it.short else "")}</div></td>'
        f'<td>{esc(n)}</td><td>{status_pill(cfg, it.status)}</td></tr>'
        for it, n in rows
    )
    return f'<table class="follow-table"><thead><tr><th>Year</th><th>Item</th><th>{note_head}</th><th>Status</th></tr></thead><tbody>{tr}</tbody></table>'


def follow_page(cfg, d: Doc, docs, backlinks, root):
    grp = "Companies & labs" if d.group == "company" else "Researchers"
    aff = d.fm.get("affiliation")
    links = []
    for key, label in (("homepage", "Homepage"), ("scholar", "Google Scholar"), ("x", "X"), ("github", "GitHub")):
        v = d.fm.get(key)
        if v:
            links.append(f'<a class="btn" href="{esc(v)}" target="_blank" rel="noopener">{label} ↗</a>')
    works_h = f'<h2 id="in-the-library">In the library <span class="muted">({len(d.works)})</span></h2>' + follow_table(cfg, d.works, root, "Role / note")
    models_h = ""
    if d.group == "company":
        models_h = (f'<h2 id="their-models">Their models or hardware in the library <span class="muted">({len(d.models)})</span></h2>'
                    + follow_table(cfg, d.models, root, "How it is used"))
    bl = [f'<li><a href="{docs[b].url(root)}">{esc(docs[b].label)}</a></li>' for b in sorted(backlinks.get(d.id, [])) if b in docs]
    side = f'<div class="side-block"><h4>At a glance</h4><ul><li>{len(d.works)} items {"by them" if d.group == "company" else "as author"}</li>' + (f"<li>{len(d.models)} items use their models</li>" if d.group == "company" else "") + "</ul></div>"
    if d.toc:
        side += f'<div class="side-block"><h4>Contents</h4>{d.toc}</div>'
    if bl:
        side += f'<div class="side-block"><h4>Mentioned in</h4><ul>{"".join(bl)}</ul></div>'
    body = f"""<article class="paper"><header class="paper-head">
<div class="crumbs"><a href="{root}following/index.html">Following</a> / {grp}</div>
<h1>{esc(d.title)}</h1>
{f'<div class="authors">{esc(aff)}</div>' if aff else ''}
{f'<div class="paper-links">{"".join(links)}</div>' if links else ''}
{f'<div class="tldr-box"><span class="tldr-label">Gist</span>{esc(d.tldr)}</div>' if d.tldr else ''}
</header><div class="paper-layout"><div class="prose">{works_h}{models_h}{d.html}</div><aside class="paper-side">{side}</aside></div></article>"""
    return page(cfg, root, d.title, body, "following", math='class="math"' in d.html)


def following_index(cfg, docs, root):
    fs = [d for d in docs.values() if d.kind == "follow"]
    def tile(d):
        rows = d.works[:4] if d.works else d.models[:4]
        lis = "".join(f'<li><a href="{it.url(root)}">{esc(it.label)}</a></li>' for it, _ in rows)
        if d.group == "company":
            parts = [f"{len(d.works)} by them" if d.works else "", f"{len(d.models)} use their models" if d.models else ""]
            stats = " · ".join(p for p in parts if p)
            aff = esc(d.fm.get("affiliation") or "")
            sub = " · ".join(x for x in (aff, stats) if x)
            count = len(d.works) + len(d.models)
        else:
            sub, count = esc(d.fm.get("affiliation") or ""), len(d.works)
        return (f'<div class="cat-tile"><a class="card-link" href="{d.url(root)}" aria-label="{esc(d.title)}"></a>'
                f'<div class="cat-tile-head"><h3>{esc(d.title)}</h3><span class="count">{count}</span></div>'
                f'<p class="muted">{sub}</p>'
                f'<ul>{lis or "<li class=muted>Nothing in the library yet</li>"}</ul></div>')
    rank = lambda d: (-len(d.works) - len(d.models), d.title.lower())
    def grid(ds):
        return f'<div class="cat-grid">{"".join(tile(d) for d in sorted(ds, key=rank))}</div>'
    researchers = [d for d in fs if d.group == "researcher"]
    companies = [d for d in fs if d.group == "company"]
    sectors = cfg.get("company_sectors") or []
    comp_html = ""
    for s in sectors:
        ds = [d for d in companies if d.fm.get("sector") == s["slug"]]
        if ds:
            comp_html += f'<h3 class="sub-sec">{esc(s["name"])} <span class="muted">({len(ds)})</span></h3>{grid(ds)}'
    rest = [d for d in companies if d.fm.get("sector") not in {s["slug"] for s in sectors}]
    if rest:
        comp_html += (f'<h3 class="sub-sec">Other <span class="muted">({len(rest)})</span></h3>' if sectors else "") + grid(rest)
    body = (f'<section class="page-head"><h1>Following</h1><p class="muted">People and companies I follow, linked to their work in the library. '
            f'Papers are matched by author name automatically. A researcher\'s count is items they authored; a company\'s count is items by them plus items that use their models. '
            f'Affiliations are last known and may be out of date. Files live in <code>following/</code>.</p></section>'
            f'<section><h2 class="sec-title">Researchers <span class="muted">({len(researchers)})</span></h2>{grid(researchers)}</section>'
            f'<section><h2 class="sec-title">Companies &amp; labs <span class="muted">({len(companies)})</span></h2>{comp_html}</section>')
    return page(cfg, root, "Following", body, "following")


def home_page(cfg, docs, root):
    papers = [d for d in docs.values() if d.kind == "item"]
    by_cat = defaultdict(list)
    for p in papers:
        for c in p.categories:
            by_cat[c].append(p)
    tiles = []
    for i, c in enumerate(cfg["categories"]):
        ps = sorted(by_cat.get(c["slug"], []), key=lambda p: str(p.added or ""), reverse=True)
        items = "".join(f'<li><a href="{p.url(root)}">{esc(p.label)}</a></li>' for p in ps[:4])
        tiles.append(
            f"""<div class="cat-tile"><a class="card-link" href="{root}c/{esc(c['slug'])}/index.html" aria-label="{esc(c['name'])}"></a><div class="cat-tile-head"><span class="cat-dot c{i}"></span>
<h3>{esc(c['name'])}</h3><span class="count">{len(ps)}</span></div><p class="muted">{esc(c.get('desc', ''))}</p>
<ul>{items or '<li class="muted">None yet</li>'}</ul></div>"""
        )
    recent = sorted(papers, key=lambda p: str(p.added or ""), reverse=True)[:6]
    today = dt.date.today()
    review = sorted(
        [p for p in papers if p.status in ("read", "revisit", "reading", "skimmed")],
        key=lambda p: (p.status != "revisit", p.reviewed or p.added or dt.date(1970, 1, 1)),
    )[:6]

    def mini(p):
        last = p.reviewed or p.added
        ago = f"{(today - last).days} days ago" if last else ""
        return f'<li><a href="{p.url(root)}">{esc(p.label)}</a> <span class="muted">{esc(p.tldr[:60])}{"…" if len(p.tldr) > 60 else ""}</span> <span class="ago">{ago}</span></li>'

    body = f"""<section class="hero"><h1>{esc(cfg['site']['title'])}</h1><p class="muted">{esc(cfg['site'].get('subtitle', ''))}</p>
<div class="stats">
<a href="{root}library/index.html"><b>{len(papers)}</b><span>items</span></a>
<a href="{root}following/index.html"><b>{sum(d.kind == "follow" for d in docs.values())}</b><span>following</span></a>
</div></section>
<section><h2 class="sec-title">Categories</h2><div class="cat-grid">{''.join(tiles)}</div></section>
<section class="two-col">
<div><h2 class="sec-title">Recently Added</h2><ul class="mini-list">{''.join(mini(p) for p in recent) or '<li class="muted">None yet</li>'}</ul></div>
<div><h2 class="sec-title">Due for Review</h2><ul class="mini-list">{''.join(mini(p) for p in review) or '<li class="muted">Papers you finish will show up here</li>'}</ul></div>
</section>"""
    return page(cfg, root, "Home", body, "home")


def tags_page(cfg, docs, root):
    cnt = Counter(k for d in docs.values() if d.kind == "item" for k in d.keywords)
    if not cnt:
        cloud = '<p class="muted">None yet</p>'
    else:
        mx = max(cnt.values())
        cloud = "".join(
            f'<a class="tag" style="font-size:{0.85 + 0.9 * (n / mx):.2f}rem" href="{root}library/index.html?kw={esc(k)}">{esc(k)} <span>{n}</span></a>'
            for k, n in sorted(cnt.items(), key=lambda x: (-x[1], x[0].lower()))
        )
    body = f'<section class="page-head"><h1>Keywords</h1></section><div class="tag-cloud">{cloud}</div>'
    return page(cfg, root, "Keywords", body, "tags")


def graph_page(cfg, docs, backlinks, root):
    nodes, edges, seen = [], [], set()
    docs = {k: v for k, v in docs.items() if v.kind != "follow"}
    for d in docs.values():
        nodes.append(
            {
                "id": d.id,
                "label": d.label,
                "title": d.title,
                "kind": d.kind,
                "cat": d.categories[0] if d.categories else "",
                "ci": cat_index(cfg, d.categories[0]) if d.categories else -1,
                "url": d.url(root),
                "tldr": d.tldr,
            }
        )
    targets_all = [(d, r, n, "related") for d in docs.values() for r, n in d.related]
    targets_all += [(d, t, "", "mention") for d in docs.values() for t in sorted(d.links_out)]
    for d, t, note, kind in targets_all:
        if True:
            if t not in docs or t == d.id:
                continue
            key = tuple(sorted((d.id, t)))
            if key in seen:
                continue
            seen.add(key)
            edges.append({"s": d.id, "t": t, "kind": kind, "note": note})
    cats = [{"slug": c["slug"], "name": c["name"], "ci": i} for i, c in enumerate(cfg["categories"])]
    data = json.dumps({"nodes": nodes, "edges": edges, "cats": cats}, ensure_ascii=False)
    body = f"""<section class="page-head"><h1>Graph</h1>
<p class="muted">Nodes are library items, colored by category. Edges come from <code>related</code> in frontmatter and <code>[[links]]</code> in the text. Drag nodes, scroll to zoom, click to open.</p></section>
<div class="graph-legend" id="graph-legend"></div>
<div class="graph-wrap"><svg id="graph" role="img" aria-label="Paper graph"></svg><div class="graph-tip" id="graph-tip" hidden></div></div>
<script>window.GRAPH={data};</script>
<script src="{root}assets/graph.js?v={asset_v('graph.js')}"></script>"""
    return page(cfg, root, "Graph", body, "graph")


# --------------------------------------------------------------------------- main

def build(strict=False):
    cfg = yaml.safe_load((ROOT / "atlas.yml").read_text(encoding="utf-8"))
    docs = load_all(cfg)
    print(f"Loaded {sum(d.kind == 'item' for d in docs.values())} items, {sum(d.kind == 'follow' for d in docs.values())} following")

    for d in docs.values():
        render_markdown(d, docs, "../" * d.depth)
        for rid, _ in d.related:
            if rid not in docs:
                warn(f"{d.id}: '{rid}' in related does not exist")

    attach_following(docs)
    backlinks = defaultdict(set)
    for d in docs.values():
        for t in d.links_out:
            backlinks[t].add(d.id)
        for r, _ in d.related:
            backlinks[r].add(d.id)

    # search index (a JS file, so it also works over file://)
    index = [
        {
            "t": d.title,
            "s": d.short,
            "u": d.url(""),
            "k": d.keywords,
            "d": d.tldr,
            "c": ", ".join(cat_name(cfg, c) for c in d.categories),
            "b": plain_text(d.html)[:6000],
            "y": d.kind,
        }
        for d in docs.values()
    ]
    search_js = "window.SEARCH_INDEX=" + json.dumps(index, ensure_ascii=False) + ";"
    # hash it now so every page links a versioned URL and browsers never search a stale index
    _ASSET_V["search-index.js"] = hashlib.sha1(search_js.encode("utf-8")).hexdigest()[:8]

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(SITE_SRC / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")

    def write(rel, content):
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    # document pages + copy attachments (figs/, viz/, ...)
    for d in docs.values():
        root = "../" * d.depth
        if d.kind == "item":
            write(f"{d.rel_dir}/index.html", item_page(cfg, d, docs, backlinks, root))
            for f in d.src.parent.rglob("*"):
                if f.is_file() and f.name != "index.md" and f.suffix.lower() != ".pdf":
                    dest = OUT / d.rel_dir / f.relative_to(d.src.parent)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, dest)
        elif d.kind == "follow":
            write(f"{d.rel_dir}/index.html", follow_page(cfg, d, docs, backlinks, root))

    papers = [d for d in docs.values() if d.kind == "item"]
    write("index.html", home_page(cfg, docs, ""))
    write("library/index.html", page(cfg, "../", "Library", library_body(cfg, papers, "../", "Library", cats_filter=True), "library"))
    for c in cfg["categories"]:
        ps = [p for p in papers if c["slug"] in p.categories]
        write(
            f"c/{c['slug']}/index.html",
            page(cfg, "../../", c["name"], library_body(cfg, ps, "../../", c["name"], c.get("desc", ""), show_cat=False), "library"),
        )
    write("following/index.html", following_index(cfg, docs, "../"))
    write("reading/index.html", reading_page(cfg, docs, "../"))
    write("tags/index.html", tags_page(cfg, docs, "../"))
    write("graph/index.html", graph_page(cfg, docs, backlinks, "../"))

    write("assets/search-index.js", search_js)

    print(f"Done → {OUT}/   ({len(WARNINGS)} warnings)")
    if strict and WARNINGS:
        sys.exit(1)


def catalog():
    cfg = yaml.safe_load((ROOT / "atlas.yml").read_text(encoding="utf-8"))
    docs = load_all(cfg)
    for d in sorted(docs.values(), key=lambda x: (x.kind, x.categories, x.id)):
        print(f"[{d.type or d.kind}] {d.id} | {d.label} | {','.join(d.categories)} | {', '.join(d.keywords)}")
        if d.tldr:
            print(f"    {d.tldr}")


def serve(port=8000):
    import functools
    import http.server

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    print(f"Preview: http://localhost:{port}/  (Ctrl+C to quit)")
    http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--serve", action="store_true")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--catalog", action="store_true")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    if a.catalog:
        catalog()
    else:
        build(a.strict)
        if a.serve:
            serve(a.port)
