# Robotics Atlas: Instructions for Claude

This is my personal robotics library: papers, blog posts, news, tweets/threads and videos. All content is plain text in this repo; `site/build.py` turns it into a static site, which is auto-deployed to GitHub Pages (https://hyn-kulu.github.io/robotics-atlas/) after a push to GitHub (repo `HYN-KULU/robotics-atlas`).
**The repo is the single source of truth**; the site can be regenerated at any time.

Write all notes, visualizations and replies in English. Keep titles, terms and keywords in their original form.

## Directory layout

```
atlas.yml                         Site config + top-level categories (slug / name / desc) + item types
items/<category-slug>/<item-id>/
    index.md                      Note (frontmatter + body)
    figs/                         Figures cropped from the PDF / website (png/webp/svg)
    viz/                          Interactive visualizations drawn by Claude (single-file HTML)
following/<id>.md                 People and companies I follow (Following page); group: researcher | company; companies also need sector: (list in atlas.yml company_sectors)
templates/paper.md                Template for papers
templates/blog.md                 Template for blog posts, long-form articles and videos
templates/short.md                Template for news and tweets/threads
scripts/pdf_tools.py              Render PDF pages / crop figures
pdfs/                             Local PDFs (gitignored, never committed)
site/                             Generator code; usually leave alone
```

## Adding an item (when I say "add this" or use /add)

I usually give you a link (arXiv, blog, X/Twitter, YouTube, news site) or a PDF path, sometimes with extra links or pasted text. Depth scales with the type: papers get the full treatment, blogs/videos a medium note, news and tweets a short card.

### Shared steps

1. **Detect the type** (`type:` in frontmatter; types are listed in `atlas.yml`):
   - arxiv.org, openreview.net, a `.pdf` link or local PDF → `paper`
   - x.com / twitter.com → `tweet`
   - youtube.com / youtu.be → `video`
   - known news sites (The Verge, TechCrunch, Reuters, IEEE Spectrum, etc.) → `news`
   - anything else (company/lab/personal blogs, Substack, Medium) → `blog`
   - explainers I ask you to write yourself (e.g. a topic primer) → `primer`: they go in the library like any item (with a category), not anywhere else; body sections are free-form, ending with `## My Notes` and `## TODO`
   - If unsure, ask me.

2. **Get the content**. If it can't be fetched (X/Twitter usually needs login; some sites block bots), **ask me to paste the text or a screenshot** rather than guessing. Never invent quotes or numbers.

3. **Pick the id and category**
   - id: short lowercase kebab-case slug. Papers: `play2perfect`, `pi0`, `rt-2`; on a name clash add the year: `diffusion-policy-2023`. Blogs/news/videos: a slug of the topic, e.g. `pi-hi-robot-blog`. Tweets: `<handle>-<topic>`, e.g. `karpathy-robot-data`.
   - Category: pick **one primary category** from `atlas.yml` (it determines the folder); secondary categories can be added in `categories`. If none truly fits, ask me first whether to add a category; **do not add it to atlas.yml yourself**.

4. **Find connections**: run `python site/build.py --catalog` to list existing items (`[type] id | ...`), keywords and TLDRs. Check for duplicates first (the same work may already be in the library as a paper, blog or tweet; if so, tell me and suggest linking rather than duplicating). Put the genuinely related items in `related`, with a one-line note on the relationship (e.g. "Blog post announcing this paper"). When the body mentions another item, link it with `[[id]]`.

   - **Following**: papers link to followed researchers automatically by author name (add name variants to `aliases:` in `following/<id>.md` if a match is missed). If the item is *by* a followed company, add it to that company's `works:`; if it uses a followed company's model or hardware (e.g. GPT-6 Astra, Claude, Qwen, π0.5), add it to `models_in:` with a one-line note.

4b. **Assign a reading tier** (see "Reading tiers" below): set `tier`, `tier_why` and, if it fits one, `idea`.

5. **Write the note**: copy the template for the type (`templates/paper.md`, `templates/blog.md` or `templates/short.md`) to `items/<category>/<id>/index.md` and fill it in following the type-specific steps below and the format further down.

6. **Check**: `python site/build.py --strict` **must produce 0 warnings**. For papers and anything with visualizations, open the page with `python site/build.py --serve` and look it over (or check via screenshots).

7. **Discuss with me**: tell me briefly what it is, what's worth discussing, and what it connects to (details per type below). Then wait for my response.

8. **Commit**: `git add -A && git commit -m "add: <short> — <one-liner>"`. Ask me before pushing (unless I've said to push directly).

### Paper (`type: paper`): full workflow

1. **Get the paper**
   - arXiv link: download the PDF to `pdfs/<id>.pdf` (`curl -L https://arxiv.org/pdf/<arxiv-number> -o pdfs/<id>.pdf`).
   - Local PDF: read it directly.
   - Extract the full text with `python scripts/pdf_tools.py text pdfs/<id>.pdf` and **read all of it**, including key experiments in the appendix.
   - Read the project page with WebFetch; note video and image URLs and any interactive demos.

2. **Write the note** from `templates/paper.md` (all body sections, see "Body sections" below).

3. **Prepare figures**:
   - **Paper figures**: render pages with `python scripts/pdf_tools.py pages pdfs/<id>.pdf --out /tmp/<id>-pages`, view them with Read, determine the bbox, then crop into `figs/` with `python scripts/pdf_tools.py crop ...`. Pick only the 2–5 truly key figures (teaser, method diagram, main results) and give them descriptive filenames: `figs/fig1-overview.png`. Caption each one with "Paper Fig. N".
   - **Website media**: **reference videos and GIFs by their original URL**; do not download them into the repo (too large): `{{video: https://... caption="..."}}`. Images can be referenced by URL or downloaded into `figs/`.
   - Compress any single image over 500 KB (`python scripts/pdf_tools.py crop` outputs webp by default).

4. **Build visualizations** (the priority; at least 1 per paper, 2–3 for complex papers):
   - The goal is to **help me understand**, not to redraw the paper's figures. Good topics include:
     - The method pipeline, with each component clickable for details;
     - Numbers scattered across the text and tables, redrawn as comparable charts with a table view;
     - Illustrative animations or interactive experiments for a key mechanism, e.g. tweak a hyperparameter and see how the behavior changes;
     - Comparisons with other papers in the library.
   - Follow "Visualization guidelines" below. Put them in `viz/xxx.html` and embed in the body with `{{viz: viz/xxx.html height=500 caption="..."}}`.

5. **Discuss**: the paper's core idea, the 2–3 points you think are most worth discussing, and which items in the library it relates to.

### Blog post / video (`type: blog` / `type: video`): medium note

- Read the whole post (WebFetch). For videos, use the description, transcript or chapters if available; if you can't get the content, ask me for a transcript or my notes rather than summarizing from the title.
- Fill in `templates/blog.md`: Summary, Key Points, Claude's Take. Set `url`, `source` (e.g. "Physical Intelligence blog", "Two Minute Papers on YouTube") and `date`.
- If it describes a paper, link it via `related` / `[[id]]` (and mention if the paper itself isn't in the library yet).
- A visualization or a figure only if it genuinely helps (e.g. the post has numbers worth comparing with other items). Embed videos with `{{video: URL}}` where useful.
- **Discuss**: the main claim, 1–2 points worth discussing, and connections.

### News / tweet (`type: news` / `type: tweet`): short card

- Fill in `templates/short.md`: Gist (2–5 sentences) and Why It Matters. Set `url`, `source` (e.g. "The Verge", "@handle on X") and `date`.
- For threads, cover the whole thread, not just the first post. Quote only text you actually have.
- Link related items via `related` / `[[wikilinks]]`. **No visualizations, no figures.**
- **Discuss**: one or two sentences on why it matters and what it connects to.

## Note format

### frontmatter (required: title, keywords, tldr; fill in the rest where possible)

All types:

```yaml
type: paper                 # paper | blog | news | tweet | video (default paper)
title: "Full title"
short: Short name (shown on cards and in the graph)
categories: [dexterous-manipulation]    # The first one is the primary category and must match the folder
keywords: [5–10 English keywords, using standard field terminology; reuse existing keywords where possible]
tldr: 2–3 sentences in English: what was done, how, and the most important number or conclusion
status: to-read             # to-read | skimmed | reading | read | revisit. New items are always to-read; only I change it after reading
tier: B                     # S | A | B reading depth, assigned by Claude (see "Reading tiers"); I recalibrate
tier_why: "One line: what idea this adds, or which item already covers it"
idea: harness-design        # Optional idea cluster from atlas.yml `ideas`
added: 2026-12-05
reviewed: 2026-12-05        # Update after each review
cover: figs/fig1-overview.png   # Card cover; can be a URL
related:
  - id: other-item
    note: How they relate
```

Papers add:

```yaml
authors: [A, B, C]
year: 2026
venue: CoRL                 # Conference/journal; use arXiv for preprints
arxiv: https://arxiv.org/abs/xxxx
website: https://...
code: https://github.com/...
```

Blogs, news, tweets and videos add:

```yaml
url: https://...            # The original link ("Original ↗" button)
source: Physical Intelligence blog   # Or "@handle on X", "The Verge"; shown where papers show venue
date: 2026-11-30            # Publication date; the year is derived from it
authors: [A]                # Optional
```

**Reuse keywords**: check the `--catalog` output before writing; if a term already exists (e.g. `sim-to-real`), don't invent a synonym (`sim2real`).

### Body sections (fixed order)

**Paper** (`templates/paper.md`):

1. `## Summary`: what the problem is, the core idea, the main contribution
2. `## Method`: key design choices, with a pipeline visualization
3. `## Key Results`: table of numbers + results visualization
4. Paper-specific sections (e.g. `## What matters: Ablations`)
5. `## Limitations (per the authors)`
6. `## Claude's Take`: use `> [!claude] Title` callouts, one point each. Take a position: flag numbers that are easy to misread, where the real contribution lies, and possible problems
7. `## Discussion Log`: after each discussion, append `- **date**: conclusion`
8. `## My Notes`: **my territory** (rendered in the right-hand column of the item page, not in the body; leave it empty when creating a note)
9. `## Related Work to Read`
10. `## TODO`: a `- [ ]` list (at most 2–3 concrete items)

**Don't relate items to my own research** (no "connection to my research" sections, no questions about how a paper applies to my work), and don't pad notes with open-ended discussion questions. Use `[!question]` only for genuine uncertainties about the item itself (e.g. an unclear number or protocol).

**Blog / video** (`templates/blog.md`): `## Summary`, `## Key Points`, `## Claude's Take`, `## Discussion Log`, `## My Notes`, `## TODO`. Same rules as for papers for each section.

**News / tweet** (`templates/short.md`): `## Gist`, `## Why It Matters`, `## My Notes`, `## TODO`.

`## My Notes` and `> [!me]` blocks render in the right-hand column for every item type.

### Callout syntax

```markdown
> [!claude] Title
> Content; can span multiple lines, supports **markdown** and [[links]]

> [!question] Question  ← a genuine open question about the item
> [!idea] Idea          ← auto-collected
> [!me] My note         ← auto-collected; on item pages shown as a margin note in the right column
> [!note] / [!warning] / [!quote]
```

Leave a blank line between callouts.

### Other syntax
- `[[id]]` or `[[id|display text]]`: link to another item or a Following page
- `- [ ] todo` / `- [x] done`: auto-collected on the TODO page
- `$...$`, `$$...$$`: math (MathJax)
- `{{viz: path height=500 caption="..."}}`, `{{video: URL caption="..."}}` (YouTube URLs render as an embedded player)

## Hard rules

- **Never modify any text in `> [!me]` blocks or the "My Notes" section**; I wrote it. If you think I got something wrong, tell me in the discussion.
- **Every number must come from the source** (paper, post, article, thread) and be traceable to it. Schematics and simulated animations must say "Illustrative · not paper data" in the title.
- **Never invent quotes**; quote only text you actually fetched or I pasted. If you couldn't read the content, ask me for it.
- Visualize only the data you actually have; if data points are sparse, plot just those points; don't interpolate a curve that looks complete.
- Put anything uncertain in a `[!question]`; never make things up.
- Never commit PDFs (`pdfs/` is gitignored).

## Reading tiers

I don't have time to read everything; I track **idea increments, not paper increments**. Claude assigns every item a tier; I read S closely, and recalibrate the rest by editing the frontmatter. The Reading page lists S items, then idea clusters (representative first), then standalone items.

- **S**: could change my technical direction (close read, derive, reproduce). Rare: a handful across the whole library, usually the representative of an important idea.
- **A**: a technique worth borrowing, or the representative of an idea cluster (abstract, method, core experiments).
- **B**: trend awareness (title, abstract, conclusion). The default for a paper whose idea is already covered by an item in the library, and for announcement tweets, blogs and companions of a paper note.
- Judge by what the item adds to the field's ideas, not by venue, hype or how much work went into it. If ten papers say the same thing, one is A/S and the other nine are B.
- `idea:` puts the item into a cluster from `atlas.yml` `ideas` (slug / name / increment / rep). Add a new cluster when a new idea has 2+ items, and change `rep` when a clearly better representative arrives (then demote the old one if needed).
- `tier_why`: one line, saying what idea it adds, or which item already covers it. No `[[links]]` in it.
- When I change a tier, don't change it back; note what my change implies for similar items, and apply it to future calibration.

## During discussion

- When I ask a question, answer first, then consider whether it belongs in the note: append important conclusions to "Discussion Log" and new action items as TODOs.
- When I say "review" an item: first give me 3–5 recall questions (1–2 for news/tweets), wait for my answers, then fill in gaps against the note, and finally update the `reviewed` date.
- When I raise a cross-item idea, add it to the most relevant item's page (Discussion Log or a `[!idea]` callout) and link the other items with `[[ ]]`. There is no separate thoughts section.

## Visualization guidelines (viz/*.html)

- **Single-file HTML**, no build step; load libraries (d3, plotly, etc.) only from `cdn.jsdelivr.net`, and avoid libraries when you can.
- Support light/dark: use CSS variables + `@media (prefers-color-scheme: dark)`; see the existing `items/dexterous-manipulation/play2perfect/viz/*.html` for reference.
- Fixed color order (light / dark):
  1. Blue `#257de0` / `#338ced`
  2. Orange `#f47230` / `#e76624`
  3. Teal `#00b894` / `#00a888`
  4. Yellow `#f2a600` / `#d28e05`
  5. Pink `#ee7fac` / `#e24d8b`
  6. Green `#008a17` / `#0aac23`
  7. Purple `#6a4ce2` / `#9887ef`
  8. Red `#ec4647` / `#eb6263`
  - Within a chart, "this paper's method" (or the item's subject) is always blue.
  - Use shades of a single hue for ordered data.
  - Color must never be the only distinguishing cue: include a legend and direct labels.
- Charts must have: a title, a one-sentence takeaway, hover tooltips, a `<details>` table view, and a data source note ("Paper Table 2", "Blog post, results chart").
- Thin bars with 4px rounded tops; faint gridlines; a single y-axis only (no dual y-axes).
- Size for the iframe: set `height=` in the body so the content shows no scrollbar.
- After writing, open it and check for overlapping or overflowing text.
