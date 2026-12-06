#!/usr/bin/env python3
"""Paper Atlas 静态站点生成器。

用法:
  python site/build.py              # 生成到 _site/
  python site/build.py --serve      # 生成并在 http://localhost:8000 预览
  python site/build.py --catalog    # 打印所有论文的 id/标题/关键词/TLDR（给 Claude 找关联用）
  python site/build.py --strict     # 有警告就返回非 0（CI 用）

依赖: PyYAML, Markdown  (pip install pyyaml markdown)
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent.parent
SITE_SRC = Path(__file__).resolve().parent
OUT = ROOT / "_site"
WARNINGS: list[str] = []


def warn(msg: str) -> None:
    WARNINGS.append(msg)
    print(f"  ! {msg}", file=sys.stderr)


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


# --------------------------------------------------------------------------- 读取

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.S)


def read_doc(path: Path):
    text = path.read_text(encoding="utf-8")
    m = FM_RE.match(text)
    if not m:
        return {}, text
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as e:
        warn(f"{path.relative_to(ROOT)}: frontmatter YAML 解析失败: {e}")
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
    """一篇论文或一条思考。"""

    def __init__(self, kind, id, src, rel_dir, fm, body):
        self.kind = kind  # "paper" | "thought"
        self.id = id
        self.src = src  # 源 .md 路径
        self.rel_dir = rel_dir  # 输出目录（相对站点根）
        self.fm = fm
        self.body = body
        self.title = str(fm.get("title") or id)
        self.short = str(fm.get("short") or "")
        self.keywords = [str(k) for k in as_list(fm.get("keywords"))]
        self.tldr = str(fm.get("tldr") or "").strip()
        self.categories = [str(c) for c in as_list(fm.get("categories") or fm.get("category"))]
        self.status = str(fm.get("status") or ("to-read" if kind == "paper" else ""))
        self.added = to_date(fm.get("added"))
        self.reviewed = to_date(fm.get("reviewed"))
        self.year = fm.get("year")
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
        self.links_out = set()  # wikilink 目标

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
    for md in sorted((ROOT / "papers").glob("**/index.md")):
        fm, body = read_doc(md)
        pid = str(fm.get("id") or md.parent.name)
        rel = md.parent.relative_to(ROOT).as_posix()
        d = Doc("paper", pid, md, rel, fm, body)
        if not d.categories:
            # 默认用所在的第一层文件夹作为分类
            parts = md.parent.relative_to(ROOT / "papers").parts
            d.categories = [parts[0]] if len(parts) > 1 else []
        for c in d.categories:
            if c not in cat_slugs:
                warn(f"{pid}: 未知分类 '{c}'（请在 atlas.yml 中添加）")
        for f in ("title", "tldr", "keywords"):
            if not fm.get(f):
                warn(f"{pid}: 缺少字段 '{f}'")
        if pid in docs:
            warn(f"重复的 id: {pid}")
        docs[pid] = d
    for md in sorted((ROOT / "thoughts").glob("*.md")):
        fm, body = read_doc(md)
        tid = str(fm.get("id") or md.stem)
        d = Doc("thought", tid, md, f"thoughts/{tid}", fm, body)
        if tid in docs:
            warn(f"重复的 id: {tid}")
        docs[tid] = d
    return docs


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


def render_shortcode(m):
    kind, target, attrs = m.group(1), m.group(2), parse_attrs(m.group(3))
    caption = attrs.get("caption", "").replace("_", " ")
    if kind == "viz" or kind == "embed":
        h = attrs.get("height", "460")
        out = (
            f'<figure class="viz-frame"><iframe src="{esc(target)}" loading="lazy" '
            f'style="height:{esc(h)}px" title="{esc(caption or target)}"></iframe>'
            f'<figcaption><span>{esc(caption)}</span>'
            f'<a href="{esc(target)}" target="_blank" rel="noopener">新窗口打开 ↗</a></figcaption></figure>'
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
    """把代码块和数学公式替换成占位符，避免被 Markdown 改写。"""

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

    # 占位符可能被包在 <p> 里
    htmltext = re.sub(r"<p>\x00PH(\d+)\x00</p>", f, htmltext)
    return re.sub(r"\x00PH(\d+)\x00", f, htmltext)


CALLOUT_NAMES = {
    "me": ("我的批注", "✎"),
    "idea": ("想法", "💡"),
    "question": ("疑问", "?"),
    "claude": ("Claude", "✳"),
    "todo": ("TODO", "☐"),
    "note": ("注", "i"),
    "warning": ("注意", "!"),
    "quote": ("原文", "❝"),
}

CALLOUT_START = re.compile(r"^>\s*\[!(\w+)\]\s*(.*)$")


def tasks_html(out):
    out = re.sub(r"<li>(\s*<p>)?\[ \]\s*", lambda m: f'<li class="task">{m.group(1) or ""}<input type="checkbox" disabled> ', out)
    return re.sub(r"<li>(\s*<p>)?\[[xX]\]\s*", lambda m: f'<li class="task done">{m.group(1) or ""}<input type="checkbox" checked disabled> ', out)


def extract_callouts(text, doc, store):
    """把 `> [!type] 标题` 开头的引用块渲染成 callout（每个块独立，空行即结束）。"""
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
        store.append(("html", h))
        out.extend(["", f"\x00PH{len(store) - 1}\x00", ""])
    return "\n".join(out)


def render_markdown(doc: Doc, docs: dict[str, Doc], root: str):
    text = doc.body

    # 1) 收集 TODO（带所在小节）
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
            warn(f"{doc.id}: 链接到不存在的文档 [[{target}]]")
            return f'<span class="broken-link" title="不存在">{esc(label or target)}</span>'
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
    for c in doc.callouts:
        c["html"] = restore(c["html"], store)
    doc.html = out


def plain_text(htmltext: str) -> str:
    t = re.sub(r"<(script|style|iframe)[^>]*>.*?</\1>", " ", htmltext, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


# --------------------------------------------------------------------------- 模板

def page(cfg, root, title, body, active="", extra_head="", math=False):
    s = cfg["site"]
    nav = [
        ("index.html", "首页", "home"),
        ("library/index.html", "全部论文", "library"),
        ("graph/index.html", "关系图谱", "graph"),
        ("notes/index.html", "TODO 与思考", "notes"),
        ("thoughts/index.html", "随想", "thoughts"),
        ("tags/index.html", "关键词", "tags"),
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
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · {esc(s["title"])}</title>
<link rel="stylesheet" href="{root}assets/style.css">
{extra_head}{mathjs}
</head><body data-root="{root}">
<header class="topbar"><div class="topbar-inner">
<a class="brand" href="{root}index.html"><span class="brand-mark">◆</span>{esc(s["title"])}</a>
<nav>{navh}</nav>
<button class="search-btn" id="search-open" type="button">搜索 <kbd>/</kbd></button>
</div></header>
<main>{body}</main>
<div class="search-overlay" id="search-overlay" hidden>
  <div class="search-box"><input id="search-input" type="search" placeholder="搜索标题、关键词、TLDR、笔记全文…" autocomplete="off">
  <div id="search-results"></div><div class="search-hint">↑↓ 选择 · Enter 打开 · Esc 关闭</div></div>
</div>
<script src="{root}assets/search-index.js"></script>
<script src="{root}assets/app.js"></script>
</body></html>"""


def chip(kw, root):
    return f'<a class="chip" href="{root}library/index.html?kw={esc(kw)}">{esc(kw)}</a>'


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


def card(cfg, d: Doc, root, show_cat=True):
    open_todos = sum(1 for t in d.todos if not t["done"])
    cover = d.fm.get("cover")
    cover_src = ""
    if cover:
        cover_src = cover if re.match(r"https?://", str(cover)) else f"{root}{d.rel_dir}/{cover}"
    venue = " · ".join(str(x) for x in [d.fm.get("venue"), d.year] if x)
    cats = (
        "".join(f'<span class="cat-dot c{cat_index(cfg, c)}"></span>{esc(cat_name(cfg, c))} ' for c in d.categories[:2])
        if show_cat
        else ""
    )
    kws = "".join(chip(k, root) for k in d.keywords[:6])
    rating = d.fm.get("rating")
    stars = f'<span class="rating" title="评分">{"★" * int(rating)}</span>' if rating else ""
    return f"""<article class="card" data-title="{esc((d.title + ' ' + d.short + ' ' + d.tldr).lower())}"
 data-kw="{esc('|'.join(d.keywords))}" data-status="{esc(d.status)}" data-year="{esc(d.year or 0)}"
 data-added="{esc(d.added or '')}" data-cats="{esc('|'.join(d.categories))}">
<a class="card-link" href="{d.url(root)}" aria-label="{esc(d.title)}"></a>
{f'<div class="card-cover"><img src="{esc(cover_src)}" alt="" loading="lazy" onerror="this.parentElement.remove()"></div>' if cover_src else ''}
<div class="card-body">
<div class="card-meta">{cats}<span class="muted">{esc(venue)}</span></div>
<h3>{f'<span class="short">{esc(d.short)}</span>' if d.short else ''}<span class="full">{esc(d.title)}</span></h3>
<p class="tldr">{esc(d.tldr)}</p>
<div class="chips">{kws}</div>
<div class="card-foot">{status_pill(cfg, d.status)}{stars}{f'<span class="todo-badge">☐ {open_todos}</span>' if open_todos else ''}</div>
</div></article>"""


def library_body(cfg, papers, root, title, desc="", show_cat=True, cats_filter=False):
    kw_counts = Counter(k for p in papers for k in p.keywords)
    top_kw = [k for k, _ in kw_counts.most_common(30)]
    statuses = cfg.get("statuses", {})
    status_opts = "".join(f'<option value="{esc(k)}">{esc(v)}</option>' for k, v in statuses.items())
    cat_opts = ""
    if cats_filter:
        cat_opts = '<select id="f-cat"><option value="">全部分类</option>' + "".join(
            f'<option value="{esc(c["slug"])}">{esc(c["name"])}</option>' for c in cfg["categories"]
        ) + "</select>"
    papers = sorted(papers, key=lambda p: (str(p.added or ""), str(p.year or "")), reverse=True)
    cards = "\n".join(card(cfg, p, root, show_cat) for p in papers) or '<p class="empty">这里还没有论文。</p>'
    kwh = "".join(f'<button type="button" class="chip kw-toggle" data-kw="{esc(k)}">{esc(k)} <span>{kw_counts[k]}</span></button>' for k in top_kw)
    return f"""<section class="page-head"><h1>{esc(title)}</h1>{f'<p class="muted">{esc(desc)}</p>' if desc else ''}</section>
<section class="filters" id="library">
<div class="filter-row">
<input id="f-text" type="search" placeholder="在此列表中筛选…">
{cat_opts}
<select id="f-status"><option value="">全部状态</option>{status_opts}</select>
<select id="f-sort"><option value="added">最近添加</option><option value="year">年份</option><option value="title">标题</option></select>
<span class="muted" id="f-count"></span>
</div>
<div class="kw-row">{kwh}</div>
</section>
<section class="grid" id="cards">{cards}</section>"""


def paper_page(cfg, d: Doc, docs, backlinks, root):
    fm = d.fm
    links = []
    for key, label in (("arxiv", "arXiv"), ("pdf", "PDF"), ("website", "项目主页"), ("code", "代码"), ("video", "视频")):
        v = fm.get(key)
        if v:
            href = v if re.match(r"https?://", str(v)) else f"{root}{d.rel_dir}/{v}"
            links.append(f'<a class="btn" href="{esc(href)}" target="_blank" rel="noopener">{label} ↗</a>')
    repo = cfg["site"].get("repo", "")
    if repo and "YOUR_" not in repo:
        rel = d.src.relative_to(ROOT).as_posix()
        links.append(f'<a class="btn ghost" href="https://github.com/{repo}/edit/{cfg["site"].get("branch", "main")}/{rel}" target="_blank" rel="noopener">✎ 编辑</a>')
    authors = fm.get("authors")
    if isinstance(authors, list):
        authors = ", ".join(authors)
    venue = " · ".join(str(x) for x in [fm.get("venue"), d.year] if x)
    crumbs = " / ".join(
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

    side = ""
    if d.toc:
        side += f'<div class="side-block"><h4>目录</h4>{d.toc}</div>'
    if rel_items:
        side += f'<div class="side-block"><h4>相关论文</h4><ul>{"".join(rel_items)}</ul></div>'
    if bl_items:
        side += f'<div class="side-block"><h4>被这些笔记提到</h4><ul>{"".join(bl_items)}</ul></div>'
    if todo_items:
        side += f'<div class="side-block"><h4>未完成 TODO</h4><ul class="side-todos">{"".join(todo_items)}</ul></div>'

    meta_bits = [status_pill(cfg, d.status)]
    if fm.get("rating"):
        meta_bits.append(f'<span class="rating">{"★" * int(fm["rating"])}</span>')
    if d.added:
        meta_bits.append(f'<span class="muted">添加于 {d.added}</span>')
    if d.reviewed:
        meta_bits.append(f'<span class="muted">上次复习 {d.reviewed}</span>')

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
</header>
<div class="paper-layout">
<div class="prose">{d.html}</div>
<aside class="paper-side">{side}</aside>
</div>
</article>"""
    has_math = 'class="math"' in d.html
    return page(cfg, root, d.label, body, "library", math=has_math)


def thought_page(cfg, d: Doc, docs, backlinks, root):
    rel_items = [f'<li><a href="{docs[r].url(root)}">{esc(docs[r].label)}</a></li>' for r, _ in d.related if r in docs]
    bl = [f'<li><a href="{docs[b].url(root)}">{esc(docs[b].label)}</a></li>' for b in sorted(backlinks.get(d.id, [])) if b in docs]
    side = ""
    if d.toc:
        side += f'<div class="side-block"><h4>目录</h4>{d.toc}</div>'
    if rel_items:
        side += f'<div class="side-block"><h4>相关</h4><ul>{"".join(rel_items)}</ul></div>'
    if bl:
        side += f'<div class="side-block"><h4>被这些笔记提到</h4><ul>{"".join(bl)}</ul></div>'
    body = f"""<article class="paper"><header class="paper-head">
<div class="crumbs"><a href="{root}thoughts/index.html">随想</a></div>
<h1>{esc(d.title)}</h1>
<div class="chips">{''.join(chip(k, root) for k in d.keywords)}</div>
<div class="paper-meta">{f'<span class="muted">{d.added}</span>' if d.added else ''}</div>
{f'<div class="tldr-box"><span class="tldr-label">要点</span>{esc(d.tldr)}</div>' if d.tldr else ''}
</header><div class="paper-layout"><div class="prose">{d.html}</div><aside class="paper-side">{side}</aside></div></article>"""
    return page(cfg, root, d.title, body, "thoughts", math='class="math"' in d.html)


def home_page(cfg, docs, root):
    papers = [d for d in docs.values() if d.kind == "paper"]
    thoughts = [d for d in docs.values() if d.kind == "thought"]
    open_todos = sum(1 for d in docs.values() for t in d.todos if not t["done"])
    questions = sum(1 for d in docs.values() for c in d.callouts if c["type"] == "question")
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
<ul>{items or '<li class="muted">暂无</li>'}</ul></div>"""
        )
    recent = sorted(papers, key=lambda p: str(p.added or ""), reverse=True)[:6]
    today = dt.date.today()
    review = sorted(
        [p for p in papers if p.status in ("read", "revisit", "reading", "skimmed")],
        key=lambda p: (p.status != "revisit", p.reviewed or p.added or dt.date(1970, 1, 1)),
    )[:6]

    def mini(p):
        last = p.reviewed or p.added
        ago = f"{(today - last).days} 天前" if last else ""
        return f'<li><a href="{p.url(root)}">{esc(p.label)}</a> <span class="muted">{esc(p.tldr[:60])}{"…" if len(p.tldr) > 60 else ""}</span> <span class="ago">{ago}</span></li>'

    body = f"""<section class="hero"><h1>{esc(cfg['site']['title'])}</h1><p class="muted">{esc(cfg['site'].get('subtitle', ''))}</p>
<div class="stats">
<a href="{root}library/index.html"><b>{len(papers)}</b><span>篇论文</span></a>
<a href="{root}thoughts/index.html"><b>{len(thoughts)}</b><span>条随想</span></a>
<a href="{root}notes/index.html"><b>{open_todos}</b><span>个未完成 TODO</span></a>
<a href="{root}notes/index.html#questions"><b>{questions}</b><span>个开放疑问</span></a>
</div></section>
<section><h2 class="sec-title">分类</h2><div class="cat-grid">{''.join(tiles)}</div></section>
<section class="two-col">
<div><h2 class="sec-title">最近添加</h2><ul class="mini-list">{''.join(mini(p) for p in recent) or '<li class="muted">暂无</li>'}</ul></div>
<div><h2 class="sec-title">该复习了</h2><ul class="mini-list">{''.join(mini(p) for p in review) or '<li class="muted">读完的论文会出现在这里</li>'}</ul></div>
</section>"""
    return page(cfg, root, "首页", body, "home")


def notes_page(cfg, docs, root):
    groups_open, groups_done = [], []
    n_open = n_done = 0
    order = sorted(docs.values(), key=lambda d: (d.kind != "paper", str(d.added or "")), reverse=False)
    order = sorted(order, key=lambda d: str(d.added or ""), reverse=True)
    for d in order:
        op = [t for t in d.todos if not t["done"]]
        dn = [t for t in d.todos if t["done"]]
        n_open += len(op)
        n_done += len(dn)
        if op:
            items = "".join(
                '<li class="todo-item" data-text="' + esc(t["text"].lower()) + '"><input type="checkbox" disabled> '
                + esc(t["text"]) + (('<span class="section">§ ' + esc(t["section"]) + "</span>") if t["section"] else "") + "</li>"
                for t in op
            )
            groups_open.append(f'<div class="todo-group"><h3><a href="{d.url(root)}">{esc(d.label)}</a></h3><ul>{items}</ul></div>')
        if dn:
            items = "".join(f'<li class="todo-item done" data-text="{esc(t["text"].lower())}"><input type="checkbox" checked disabled> {esc(t["text"])}</li>' for t in dn)
            groups_done.append(f'<div class="todo-group"><h3><a href="{d.url(root)}">{esc(d.label)}</a></h3><ul>{items}</ul></div>')

    def callout_list(types):
        out = []
        for d in order:
            for c in d.callouts:
                if c["type"] in types:
                    name, icon = CALLOUT_NAMES.get(c["type"], (c["type"], ""))
                    sec = (" § " + esc(c["section"])) if c["section"] else ""
                    out.append(
                        f'<div class="callout callout-{c["type"]} collected"><div class="callout-title"><span class="callout-icon">{esc(icon)}</span>'
                        f'{esc(c["title"])}<a class="from" href="{d.url(root)}">— {esc(d.label)}{sec}</a></div>'
                        f'<div class="callout-body">{c["html"]}</div></div>'
                    )
        return "".join(out) or '<p class="muted">暂无。在笔记里写 <code>&gt; [!question] …</code> 或 <code>&gt; [!idea] …</code> 就会出现在这里。</p>'

    body = f"""<section class="page-head"><h1>TODO 与思考</h1>
<p class="muted">自动汇总所有笔记中的 <code>- [ ]</code> 待办、<code>[!question]</code> 疑问、<code>[!idea]</code> 想法和 <code>[!me]</code> 批注。</p></section>
<div class="tabs" role="tablist">
<button class="tab active" data-tab="todos">TODO <span>{n_open}</span></button>
<button class="tab" data-tab="questions">疑问 <span>{sum(1 for d in docs.values() for c in d.callouts if c['type']=='question')}</span></button>
<button class="tab" data-tab="ideas">想法与批注 <span>{sum(1 for d in docs.values() for c in d.callouts if c['type'] in ('idea','me'))}</span></button>
<button class="tab" data-tab="done">已完成 <span>{n_done}</span></button>
</div>
<div class="tab-panel" id="tab-todos"><input id="todo-filter" type="search" placeholder="筛选 TODO…">{''.join(groups_open) or '<p class="muted">没有未完成的 TODO 🎉</p>'}</div>
<div class="tab-panel" id="tab-questions" hidden>{callout_list(('question',))}</div>
<div class="tab-panel" id="tab-ideas" hidden>{callout_list(('idea', 'me'))}</div>
<div class="tab-panel" id="tab-done" hidden>{''.join(groups_done) or '<p class="muted">暂无</p>'}</div>"""
    return page(cfg, root, "TODO 与思考", body, "notes", math=True)


def thoughts_index(cfg, docs, root):
    ts = sorted([d for d in docs.values() if d.kind == "thought"], key=lambda d: str(d.added or ""), reverse=True)
    items = "".join(
        f'<li><a href="{d.url(root)}"><b>{esc(d.title)}</b></a> <span class="muted">{d.added or ""}</span><p>{esc(d.tldr)}</p>'
        f'<div class="chips">{"".join(chip(k, root) for k in d.keywords)}</div></li>'
        for d in ts
    )
    body = f"""<section class="page-head"><h1>随想</h1><p class="muted">跨论文的想法、综述、研究问题。文件放在 <code>thoughts/</code>。</p></section>
<ul class="thought-list">{items or '<li class="muted">暂无</li>'}</ul>"""
    return page(cfg, root, "随想", body, "thoughts")


def tags_page(cfg, docs, root):
    cnt = Counter(k for d in docs.values() if d.kind == "paper" for k in d.keywords)
    if not cnt:
        cloud = '<p class="muted">暂无</p>'
    else:
        mx = max(cnt.values())
        cloud = "".join(
            f'<a class="tag" style="font-size:{0.85 + 0.9 * (n / mx):.2f}rem" href="{root}library/index.html?kw={esc(k)}">{esc(k)} <span>{n}</span></a>'
            for k, n in sorted(cnt.items(), key=lambda x: (-x[1], x[0].lower()))
        )
    body = f'<section class="page-head"><h1>关键词</h1></section><div class="tag-cloud">{cloud}</div>'
    return page(cfg, root, "关键词", body, "tags")


def graph_page(cfg, docs, backlinks, root):
    nodes, edges, seen = [], [], set()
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
    body = f"""<section class="page-head"><h1>关系图谱</h1>
<p class="muted">节点 = 论文（彩色）与随想（灰色）。连线来自 frontmatter 的 <code>related</code> 和正文中的 <code>[[链接]]</code>。拖动节点、滚轮缩放、点击打开。</p></section>
<div class="graph-legend" id="graph-legend"></div>
<div class="graph-wrap"><svg id="graph" role="img" aria-label="论文关系图"></svg><div class="graph-tip" id="graph-tip" hidden></div></div>
<script>window.GRAPH={data};</script>
<script src="{root}assets/graph.js"></script>"""
    return page(cfg, root, "关系图谱", body, "graph")


# --------------------------------------------------------------------------- 主流程

def build(strict=False):
    cfg = yaml.safe_load((ROOT / "atlas.yml").read_text(encoding="utf-8"))
    docs = load_all(cfg)
    print(f"读取 {sum(d.kind == 'paper' for d in docs.values())} 篇论文, {sum(d.kind == 'thought' for d in docs.values())} 条随想")

    for d in docs.values():
        render_markdown(d, docs, "../" * d.depth)
        for rid, _ in d.related:
            if rid not in docs:
                warn(f"{d.id}: related 中的 '{rid}' 不存在")

    backlinks = defaultdict(set)
    for d in docs.values():
        for t in d.links_out:
            backlinks[t].add(d.id)
        for r, _ in d.related:
            backlinks[r].add(d.id)

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(SITE_SRC / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")

    def write(rel, content):
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    # 文档页 + 复制附件（figs/、viz/ 等）
    for d in docs.values():
        root = "../" * d.depth
        if d.kind == "paper":
            write(f"{d.rel_dir}/index.html", paper_page(cfg, d, docs, backlinks, root))
            for f in d.src.parent.rglob("*"):
                if f.is_file() and f.name != "index.md" and f.suffix.lower() != ".pdf":
                    dest = OUT / d.rel_dir / f.relative_to(d.src.parent)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, dest)
        else:
            write(f"{d.rel_dir}/index.html", thought_page(cfg, d, docs, backlinks, root))
    assets_dir = ROOT / "thoughts" / "assets"
    if assets_dir.exists():
        shutil.copytree(assets_dir, OUT / "thoughts" / "assets", dirs_exist_ok=True)

    papers = [d for d in docs.values() if d.kind == "paper"]
    write("index.html", home_page(cfg, docs, ""))
    write("library/index.html", page(cfg, "../", "全部论文", library_body(cfg, papers, "../", "全部论文", cats_filter=True), "library"))
    for c in cfg["categories"]:
        ps = [p for p in papers if c["slug"] in p.categories]
        write(
            f"c/{c['slug']}/index.html",
            page(cfg, "../../", c["name"], library_body(cfg, ps, "../../", c["name"], c.get("desc", ""), show_cat=False), "library"),
        )
    write("notes/index.html", notes_page(cfg, docs, "../"))
    write("thoughts/index.html", thoughts_index(cfg, docs, "../"))
    write("tags/index.html", tags_page(cfg, docs, "../"))
    write("graph/index.html", graph_page(cfg, docs, backlinks, "../"))

    # 搜索索引（JS 文件，file:// 下也能用）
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
    write("assets/search-index.js", "window.SEARCH_INDEX=" + json.dumps(index, ensure_ascii=False) + ";")

    print(f"完成 → {OUT.relative_to(ROOT)}/   ({len(WARNINGS)} 条警告)")
    if strict and WARNINGS:
        sys.exit(1)


def catalog():
    cfg = yaml.safe_load((ROOT / "atlas.yml").read_text(encoding="utf-8"))
    docs = load_all(cfg)
    for d in sorted(docs.values(), key=lambda x: (x.kind, x.categories, x.id)):
        print(f"[{d.kind}] {d.id} | {d.label} | {','.join(d.categories)} | {', '.join(d.keywords)}")
        if d.tldr:
            print(f"    {d.tldr}")


def serve(port=8000):
    import functools
    import http.server

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(OUT))
    print(f"预览: http://localhost:{port}/  (Ctrl+C 退出)")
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
