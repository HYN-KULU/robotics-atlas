---
description: Read a paper (PDF/arXiv + project page), write notes, build visualizations, link related papers
argument-hint: <PDF path or arXiv link> [project page link] [extra notes]
---

Process this paper following the full "Adding a paper" workflow in CLAUDE.md:

$ARGUMENTS

Requirements:
- Read the full paper (including key experiments in the appendix) and the project page.
- First run `python site/build.py --catalog` to see the papers and keywords already in the library.
- Build at least 1 interactive visualization that genuinely aids understanding.
- `python site/build.py` must produce 0 warnings; then check the page in a browser or via screenshots.
- When done, tell me: the core contribution, the 2–3 points most worth discussing, and which papers in the library / parts of my research it relates to. Don't push yet.
