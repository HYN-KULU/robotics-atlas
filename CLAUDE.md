# Paper Atlas: Instructions for Claude

This is my personal paper library. All content is plain text in this repo; `site/build.py` turns it into a static site, which is auto-deployed to GitHub Pages after a push to GitHub.
**The repo is the single source of truth**; the site can be regenerated at any time.

Write all notes, visualizations and replies in English. Keep paper titles, terms and keywords in their original form.

## Directory layout

```
atlas.yml                         Site config + top-level categories (slug / name / desc)
papers/<category-slug>/<paper-id>/
    index.md                      Note (frontmatter + body)
    figs/                         Figures cropped from the PDF / website (png/webp/svg)
    viz/                          Interactive visualizations drawn by Claude (single-file HTML)
thoughts/<id>.md                  Cross-paper thoughts, research questions, surveys
templates/paper.md                Template for new paper notes
scripts/pdf_tools.py              Render PDF pages / crop figures
pdfs/                             Local PDFs (gitignored, never committed)
site/                             Generator code; usually leave alone
```

## Adding a paper (when I say "add this paper" or use /add-paper)

I usually give you a PDF path or arXiv link, plus the project page link. Do the following in order:

1. **Get the paper**
   - arXiv link: download the PDF to `pdfs/<id>.pdf` (`curl -L https://arxiv.org/pdf/<arxiv-number> -o pdfs/<id>.pdf`).
   - Local PDF: read it directly.
   - Extract the full text with `python scripts/pdf_tools.py text pdfs/<id>.pdf` and **read all of it**, including key experiments in the appendix.
   - Read the project page with WebFetch; note video and image URLs and any interactive demos.

2. **Pick the id and category**
   - id: short lowercase name, e.g. `play2perfect`, `pi0`, `rt-2`. On a name clash, add the year: `diffusion-policy-2023`.
   - Category: pick **one primary category** from `atlas.yml` (it determines the folder); secondary categories can be added in `categories`. If none truly fits, ask me first whether to add a category; **do not add it to atlas.yml yourself**.

3. **Find connections**: run `python site/build.py --catalog` to list existing papers' ids, keywords and TLDRs. Put the genuinely related ones in `related`, with a one-line note on the relationship (e.g. "Also uses play pretraining, but for grasping"). When the body mentions another paper, link it with `[[id]]`.

4. **Write the note**: copy `templates/paper.md` to `papers/<category>/<id>/index.md` and fill it in following the template (format below).

5. **Prepare figures**:
   - **Paper figures**: render pages with `python scripts/pdf_tools.py pages pdfs/<id>.pdf --out /tmp/<id>-pages`, view them with Read, determine the bbox, then crop into `figs/` with `python scripts/pdf_tools.py crop ...`. Pick only the 2–5 truly key figures (teaser, method diagram, main results) and give them descriptive filenames: `figs/fig1-overview.png`. Caption each one with "Paper Fig. N".
   - **Website media**: **reference videos and GIFs by their original URL**; do not download them into the repo (too large): `{{video: https://... caption="..."}}`. Images can be referenced by URL or downloaded into `figs/`.
   - Compress any single image over 500 KB (`python scripts/pdf_tools.py crop` outputs webp by default).

6. **Build visualizations** (the priority; at least 1 per paper, 2–3 for complex papers):
   - The goal is to **help me understand**, not to redraw the paper's figures. Good topics include:
     - The method pipeline, with each component clickable for details;
     - Numbers scattered across the text and tables, redrawn as comparable charts with a table view;
     - Illustrative animations or interactive experiments for a key mechanism, e.g. tweak a hyperparameter and see how the behavior changes;
     - Comparisons with other papers in the library.
   - Follow "Visualization guidelines" below. Put them in `viz/xxx.html` and embed in the body with `{{viz: viz/xxx.html height=500 caption="..."}}`.

7. **Check**: `python site/build.py` **must produce 0 warnings**. Then open the page with `python site/build.py --serve` and look it over (or check via screenshots).

8. **Discuss with me**: when done, tell me in a few sentences: the paper's core idea, the 2–3 points you think are most worth discussing, and which papers in the library / parts of my research it relates to. Then wait for my response.

9. **Commit**: `git add -A && git commit -m "add: <short> — <one-liner>"`. Ask me before pushing (unless I've said to push directly).

## Note format

### frontmatter (required: title, keywords, tldr; fill in the rest where possible)

```yaml
title: "Full title"
short: Short name (shown on cards and in the graph)
authors: [A, B, C]
year: 2026
venue: CoRL                 # Conference/journal; use arXiv for preprints
arxiv: https://arxiv.org/abs/xxxx
website: https://...
code: https://github.com/...
categories: [dexterous-manipulation]    # The first one is the primary category and must match the folder
keywords: [5–10 English keywords, using standard field terminology; reuse existing keywords where possible]
tldr: 2–3 sentences in English: what was done, how, and the most important number or conclusion
status: read                # to-read | skimmed | reading | read | revisit
rating: 4                   # 1–5, I decide; suggest a value first
added: 2026-12-05
reviewed: 2026-12-05        # Update after each review
cover: figs/fig1-overview.png   # Card cover; can be a URL
related:
  - id: other-paper
    note: How they relate
```

**Reuse keywords**: check the `--catalog` output before writing; if a term already exists (e.g. `sim-to-real`), don't invent a synonym (`sim2real`).

### Body sections (fixed order)

1. `## Summary`: what the problem is, the core idea, the main contribution
2. `## Method`: key design choices, with a pipeline visualization
3. `## Key Results`: table of numbers + results visualization
4. Paper-specific sections (e.g. `## What matters: Ablations`)
5. `## Limitations (per the authors)`
6. `## Claude's Take`: use `> [!claude] Title` callouts, one point each. Take a position: flag numbers that are easy to misread, where the real contribution lies, and possible problems
7. `## Connection to My Research`: pose concrete questions with `> [!question]`. I am working on a general framework for precise 6-DoF insertion
8. `## Discussion Log`: after each discussion, append `- **date**: conclusion`
9. `## My Notes`: **my territory** (rendered in the right-hand column of the paper page, not in the body; leave it empty when creating a note)
10. `## Related Work to Read`
11. `## TODO`: a `- [ ]` list

### Callout syntax

```markdown
> [!claude] Title
> Content; can span multiple lines, supports **markdown** and [[links]]

> [!question] Question  ← auto-collected under "TODOs & Thoughts → Questions"
> [!idea] Idea          ← auto-collected
> [!me] My note         ← auto-collected; on paper pages shown as a margin note in the right column
> [!note] / [!warning] / [!quote]
```

Leave a blank line between callouts.

### Other syntax
- `[[id]]` or `[[id|display text]]`: link to another paper or thought
- `- [ ] todo` / `- [x] done`: auto-collected on the TODO page
- `$...$`, `$$...$$`: math (MathJax)
- `{{viz: path height=500 caption="..."}}`, `{{video: URL caption="..."}}`

## Hard rules

- **Never modify any text in `> [!me]` blocks or the "My Notes" section**; I wrote it. If you think I got something wrong, tell me in the discussion.
- **Every number must come from the paper** and be traceable to it. Schematics and simulated animations must say "Illustrative · not paper data" in the title.
- Visualize only the data you actually have; if data points are sparse, plot just those points; don't interpolate a curve that looks complete.
- Put anything uncertain in a `[!question]`; never make things up.
- Never commit PDFs (`pdfs/` is gitignored).

## During discussion

- When I ask a question, answer first, then consider whether it belongs in the note: append important conclusions to "Discussion Log", write new questions as `[!question]`, and new action items as TODOs.
- When I say "review" a paper: first give me 3–5 recall questions, wait for my answers, then fill in gaps against the note, and finally update the `reviewed` date.
- When I raise a cross-paper idea, suggest writing it up as `thoughts/<id>.md`, connected to the relevant papers via `related` and `[[ ]]`.

## Visualization guidelines (viz/*.html)

- **Single-file HTML**, no build step; load libraries (d3, plotly, etc.) only from `cdn.jsdelivr.net`, and avoid libraries when you can.
- Support light/dark: use CSS variables + `@media (prefers-color-scheme: dark)`; see the existing `papers/dexterous-manipulation/play2perfect/viz/*.html` for reference.
- Fixed color order (light / dark):
  1. Blue `#257de0` / `#338ced`
  2. Orange `#f47230` / `#e76624`
  3. Teal `#00b894` / `#00a888`
  4. Yellow `#f2a600` / `#d28e05`
  5. Pink `#ee7fac` / `#e24d8b`
  6. Green `#008a17` / `#0aac23`
  7. Purple `#6a4ce2` / `#9887ef`
  8. Red `#ec4647` / `#eb6263`
  - Within a chart, "this paper's method" is always blue.
  - Use shades of a single hue for ordered data.
  - Color must never be the only distinguishing cue: include a legend and direct labels.
- Charts must have: a title, a one-sentence takeaway, hover tooltips, a `<details>` table view, and a data source note ("Paper Table 2").
- Thin bars with 4px rounded tops; faint gridlines; a single y-axis only (no dual y-axes).
- Size for the iframe: set `height=` in the body so the content shows no scrollbar.
- After writing, open it and check for overlapping or overflowing text.
