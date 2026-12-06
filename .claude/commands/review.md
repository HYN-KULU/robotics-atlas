---
description: Review a paper (or auto-pick the one least recently reviewed)
argument-hint: [paper id; leave empty to auto-pick]
---

Review: $ARGUMENTS

1. If no id is given, run `python site/build.py --catalog`, check `reviewed` in each paper's frontmatter, and pick one with status revisit or the one least recently reviewed.
2. Read the note (don't tell me its contents first) and give me 3–5 recall questions: the core idea, key numbers, how it differs from other papers, its limitations.
3. Wait for my answers. Then, against the note, point out what I missed or got wrong.
4. Append new conclusions from this review to "Discussion Log", set `reviewed` to today, and adjust status if needed.
