---
description: 把一个跨论文的想法整理成随想笔记
argument-hint: <想法描述>
---

把这个想法整理成 `thoughts/<id>.md`：

$ARGUMENTS

- frontmatter 包括 title、keywords、tldr、added、related（相关论文 id）。
- 先运行 `python site/build.py --catalog`，找出相关论文，正文里用 `[[id]]` 链接。
- 我的原话放进 `> [!me]`；你的补充放进 `> [!claude]`；开放问题用 `> [!question]`；行动项用 `- [ ]`。
- `python site/build.py` 0 条警告后 commit，不要 push。
