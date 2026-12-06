---
description: Turn a cross-item idea into a thought note
argument-hint: <idea description>
---

Write up this idea as `thoughts/<id>.md`:

$ARGUMENTS

- frontmatter includes title, keywords, tldr, added, related (ids of related items: papers, blogs, news, tweets, videos).
- First run `python site/build.py --catalog` to find related items, and link them in the body with `[[id]]`.
- Put my own words in `> [!me]`; your additions in `> [!claude]`; open questions in `> [!question]`; action items as `- [ ]`.
- Once `python site/build.py --strict` has 0 warnings, commit; don't push.
