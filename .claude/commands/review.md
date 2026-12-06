---
description: 复习一篇论文（或自动挑最久没复习的）
argument-hint: [论文 id，留空则自动挑选]
---

复习：$ARGUMENTS

1. 如果没有指定 id，运行 `python site/build.py --catalog`，再查看各篇 frontmatter 里的 `reviewed`，挑出 status 为 revisit 或最久没复习的一篇。
2. 读这篇笔记（不要先把内容讲给我），给我 3–5 个回忆型问题：核心思路、关键数字、和其他论文的区别、它的局限。
3. 等我回答。然后对照笔记指出我漏掉或记错的地方。
4. 把这次复习中的新结论追加到"讨论记录"，更新 `reviewed` 为今天，必要时调整 status。
