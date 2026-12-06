---
description: 读一篇论文（PDF/arXiv + 项目主页），写笔记、画可视化、连接相关论文
argument-hint: <PDF 路径或 arXiv 链接> [项目主页链接] [补充说明]
---

按 CLAUDE.md 里"添加一篇论文"的完整流程处理这篇论文：

$ARGUMENTS

要求：
- 完整读原文（包括附录里的关键实验）和项目主页。
- 先运行 `python site/build.py --catalog` 了解库里已有的论文和关键词。
- 至少画 1 个真正帮助理解的交互可视化。
- `python site/build.py` 必须 0 条警告，再用浏览器或截图检查页面。
- 完成后告诉我：核心贡献、最值得讨论的 2–3 个点、和库里哪些论文/我的研究有关。先不要 push。
