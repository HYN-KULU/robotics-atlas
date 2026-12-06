---
description: Review an item (or auto-pick the one least recently reviewed)
argument-hint: [item id; leave empty to auto-pick]
---

Review: $ARGUMENTS

1. If no id is given, run `python site/build.py --catalog`, check `reviewed` in each item's frontmatter, and pick one with status revisit or the one least recently reviewed (prefer papers and blogs/videos over news and tweets).
2. Read the note (don't tell me its contents first) and give me recall questions: 3–5 for papers and blogs/videos (the core idea, key numbers, how it differs from other items, its limitations), 1–2 for news and tweets.
3. Wait for my answers. Then, against the note, point out what I missed or got wrong.
4. Append new conclusions from this review to "Discussion Log" (if the note has none, add them as a `> [!claude]` point or TODO instead; never touch My Notes), set `reviewed` to today, and adjust status if needed.
