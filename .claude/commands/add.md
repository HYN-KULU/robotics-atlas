---
description: Add an item (paper, blog post, news, tweet/thread, video) to the library from a link
argument-hint: <url> [extra links or pasted text]
---

Add this to the library following the "Adding an item" workflow in CLAUDE.md:

$ARGUMENTS

Steps:
1. Detect the type from the URL: arxiv.org / openreview.net / `.pdf` (or a local PDF) → paper; x.com / twitter.com → tweet; youtube.com / youtu.be → video; known news sites → news; otherwise blog. If unsure, ask me.
2. Fetch the content. If it can't be fetched (X/Twitter usually needs login), ask me to paste the text or a screenshot rather than guessing. Never invent quotes or numbers.
3. Choose the id as a short kebab-case slug (tweets: `<handle>-<topic>`) and one primary category from `atlas.yml`.
4. Run `python site/build.py --catalog` to check for duplicates (tell me if it's already in the library) and to find related items and existing keywords.
5. Copy the matching template (`templates/paper.md`, `templates/blog.md` for blogs/videos, `templates/short.md` for news/tweets) to `items/<category>/<id>/index.md` and follow that type's workflow in CLAUDE.md:
   - paper: read the full paper (including key experiments in the appendix) and the project page; key figures; at least 1 interactive visualization that genuinely aids understanding.
   - blog / video: Summary, Key Points, Claude's Take, Connection to My Research; a visualization only if it genuinely helps.
   - news / tweet: a short card (Gist in 2–5 sentences, Why It Matters, `related` / `[[id]]` links); no visualizations.
6. `python site/build.py --strict` must produce 0 warnings; for papers (or anything with visualizations) check the page in a browser or via screenshots.
7. When done, tell me what it is, the points most worth discussing, and which items in the library / parts of my research it relates to. Commit, but don't push yet.
