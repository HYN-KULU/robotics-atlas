# Paper Atlas：给 Claude 的工作说明

这是我的个人文献库。所有内容都是纯文本，放在这个仓库里；`site/build.py` 把它们生成静态网站，push 到 GitHub 后会自动部署到 GitHub Pages。
**仓库是唯一的数据源**，网站随时可以重新生成。

和我交流用中文；论文标题、术语、关键词保留英文原文。

## 目录结构

```
atlas.yml                         站点配置 + 第一层分类（slug / name / desc）
papers/<分类slug>/<论文id>/
    index.md                      笔记（frontmatter + 正文）
    figs/                         从 PDF / 网站截取的图（png/webp/svg）
    viz/                          Claude 自己画的交互可视化（单文件 HTML）
thoughts/<id>.md                  跨论文的随想、研究问题、综述
templates/paper.md                新论文笔记模板
scripts/pdf_tools.py              PDF 渲染页面 / 裁剪图片
pdfs/                             本地 PDF（已 gitignore，不提交）
site/                             生成器代码，一般不用动
```

## 添加一篇论文（我说"加这篇论文"或用 /add-paper 时）

我通常会给：PDF 路径或 arXiv 链接，加上项目主页链接。按下面的顺序做：

1. **获取原文**
   - arXiv 链接：下载 PDF 到 `pdfs/<id>.pdf`（`curl -L https://arxiv.org/pdf/<编号> -o pdfs/<id>.pdf`）。
   - 本地 PDF：直接读。
   - 用 `python scripts/pdf_tools.py text pdfs/<id>.pdf` 提取全文，**完整读一遍**，包括附录里的关键实验。
   - 用 WebFetch 读项目主页，记下其中的视频、图片 URL 和交互 demo。

2. **确定 id 和分类**
   - id：小写短名，例如 `play2perfect`、`pi0`、`rt-2`。同名冲突时加年份：`diffusion-policy-2023`。
   - 分类：从 `atlas.yml` 里选**一个主分类**（决定文件夹），可在 `categories` 里再加次分类。确实都不合适时，先问我是否新增分类，**不要自己往 atlas.yml 里加**。

3. **找关联**：运行 `python site/build.py --catalog`，列出已有论文的 id、关键词和 TLDR。真正相关的写进 `related`，附一句关系说明（例如"同样用 play 预训练，但用于抓取"）。正文提到其他论文时用 `[[id]]` 链接。

4. **写笔记**：复制 `templates/paper.md` 到 `papers/<分类>/<id>/index.md`，按模板填写（格式见下文）。

5. **整理图**：
   - **论文图**：`python scripts/pdf_tools.py pages pdfs/<id>.pdf --out /tmp/<id>-pages` 渲染页面，用 Read 看图，确定 bbox 后用 `python scripts/pdf_tools.py crop ...` 裁到 `figs/`。只挑 2–5 张真正关键的图（teaser、方法图、主结果），文件名写清楚：`figs/fig1-overview.png`。每张图下面注明"原文 Fig. N"。
   - **网站媒体**：视频和动图**直接引用原 URL**，不要下载进仓库（太大）：`{{video: https://... caption="..."}}`；图片可以引用 URL，也可以下载进 `figs/`。
   - 单张图片超过 500 KB 时先压缩（`python scripts/pdf_tools.py crop` 默认输出 webp）。

6. **画可视化**（重点，每篇至少 1 个，复杂论文 2–3 个）：
   - 目的是**帮我理解**，而不是复述原文的图。好的选题包括：
     - 方法流程，可点击查看每个组件的细节；
     - 把论文里分散在正文和表格中的数字重新画成可对比的图表，附表格视图；
     - 关键机制的示意动画或交互实验，例如调一个超参看现象怎么变；
     - 与库里其他论文的对比图。
   - 规范见下文"可视化规范"。放在 `viz/xxx.html`，正文用 `{{viz: viz/xxx.html height=500 caption="..."}}` 嵌入。

7. **检查**：`python site/build.py`，**必须 0 条警告**。然后用 `python site/build.py --serve` 打开页面看一遍（或截图检查）。

8. **和我讨论**：完成后用几句话告诉我：这篇论文的核心、你认为最值得讨论的 2–3 个点、它和库里哪些论文/我的研究有关。然后等我回应。

9. **提交**：`git add -A && git commit -m "add: <short> — <一句话>"`。push 前先问我（除非我说了直接 push）。

## 笔记格式

### frontmatter（必填：title, keywords, tldr；其余尽量填）

```yaml
title: "完整标题"
short: 简称（卡片和图谱上显示）
authors: [A, B, C]
year: 2026
venue: CoRL                 # 会议/期刊；arXiv 预印本写 arXiv
arxiv: https://arxiv.org/abs/xxxx
website: https://...
code: https://github.com/...
categories: [dexterous-manipulation]    # 第一个是主分类，要和文件夹一致
keywords: [5–10 个英文关键词，用领域通用说法，尽量复用已有关键词]
tldr: 2–3 句中文：做了什么、怎么做、最重要的数字或结论
status: read                # to-read | skimmed | reading | read | revisit
rating: 4                   # 1–5，我来定；你先给建议值
added: 2026-12-05
reviewed: 2026-12-05        # 每次复习后更新
cover: figs/fig1-overview.png   # 卡片封面，可以是 URL
related:
  - id: other-paper
    note: 关系说明
```

**关键词要复用**：写之前先看 `--catalog` 输出，已有的说法（如 `sim-to-real`）就不要另造同义词（`sim2real`）。

### 正文小节（顺序固定）

1. `## 一句话`：问题是什么，核心思路是什么，主要贡献在哪
2. `## 方法`：关键设计，配流程可视化
3. `## 关键结果`：数字表格 + 结果可视化
4. 论文特有的小节（例如 `## What matters：消融`）
5. `## 局限（作者自述）`
6. `## Claude 的解读`：用 `> [!claude] 标题` callout，每条一个观点。要有判断：指出容易误读的数字、真正的贡献在哪、可能的问题
7. `## 与我研究的联系`：用 `> [!question]` 提出具体的问题。我在做精密 6-DoF 插入的通用框架
8. `## 讨论记录`：每次讨论后追加 `- **日期**：结论`
9. `## 我的批注`：**我的地盘**
10. `## 待读的相关工作`
11. `## TODO`：`- [ ]` 列表

### Callout 语法

```markdown
> [!claude] 标题
> 内容，可以多行，支持 **markdown** 和 [[链接]]

> [!question] 疑问      ← 自动汇总到"TODO 与思考 → 疑问"
> [!idea] 想法          ← 自动汇总
> [!me] 我的批注        ← 自动汇总
> [!note] / [!warning] / [!quote]
```

每个 callout 之间要空一行。

### 其他语法
- `[[id]]` 或 `[[id|显示文字]]`：链接到其他论文或随想
- `- [ ] 待办` / `- [x] 已完成`：自动汇总到 TODO 页
- `$...$`、`$$...$$`：数学公式（MathJax）
- `{{viz: 路径 height=500 caption="..."}}`、`{{video: URL caption="..."}}`

## 铁律

- **不要修改 `> [!me]` 区块和"我的批注"小节里的任何文字**，那是我写的。如果你认为我写错了，在讨论里告诉我。
- **数字必须来自原文**，并且可以在原文里找到。示意图、模拟动画要在标题里明确写"示意 · 非论文数据"。
- 可视化只画手头有的数据；数据点稀疏时就只画这些点，不要插值出看起来完整的曲线。
- 不确定的地方写进 `[!question]`，不要编造。
- PDF 不要提交（`pdfs/` 已 gitignore）。

## 讨论时

- 我问问题时，先回答，再看是否值得写回笔记：重要结论追加到"讨论记录"，新疑问写成 `[!question]`，新的行动项写成 TODO。
- 我说"复习"某篇时：先给我 3–5 个回忆型问题，等我回答后再对照笔记补充，最后更新 `reviewed` 日期。
- 我提出跨论文的想法时，建议写成 `thoughts/<id>.md`，并用 `related` 和 `[[ ]]` 连接相关论文。

## 可视化规范（viz/*.html）

- **单文件 HTML**，不依赖构建；只能从 `cdn.jsdelivr.net` 加载库（d3、plotly 等），能不用库就不用。
- 支持浅色/深色：用 CSS 变量 + `@media (prefers-color-scheme: dark)`，参考已有的 `papers/dexterous-manipulation/play2perfect/viz/*.html`。
- 颜色固定顺序（浅色 / 深色）：
  1. 蓝 `#257de0` / `#338ced`
  2. 橙 `#f47230` / `#e76624`
  3. 青绿 `#00b894` / `#00a888`
  4. 黄 `#f2a600` / `#d28e05`
  5. 粉 `#ee7fac` / `#e24d8b`
  6. 绿 `#008a17` / `#0aac23`
  7. 紫 `#6a4ce2` / `#9887ef`
  8. 红 `#ec4647` / `#eb6263`
  - 同一张图里"本文方法"永远是蓝色。
  - 有大小顺序的数据用单色深浅。
  - 颜色不能是唯一的区分方式：要有图例和直接标注。
- 图表要有：标题、一句话说明结论、悬停提示（tooltip）、`<details>` 表格视图、数据来源注释（"原文 Table 2"）。
- 柱子要细、顶端 4px 圆角；网格线要淡；只用一个 y 轴（不要双 y 轴）。
- 高度要适合 iframe：在正文里设置 `height=`，让内容不出现滚动条。
- 写完后打开看一遍，检查文字有没有重叠、溢出。
