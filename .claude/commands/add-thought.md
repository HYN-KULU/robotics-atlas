---
description: Turn a cross-paper idea into a thought note
argument-hint: <idea description>
---

Write up this idea as `thoughts/<id>.md`:

$ARGUMENTS

- frontmatter includes title, keywords, tldr, added, related (ids of related papers).
- First run `python site/build.py --catalog` to find related papers, and link them in the body with `[[id]]`.
- Put my own words in `> [!me]`; your additions in `> [!claude]`; open questions in `> [!question]`; action items as `- [ ]`.
- Once `python site/build.py` has 0 warnings, commit; don't push.
