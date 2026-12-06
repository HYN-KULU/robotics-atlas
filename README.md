# Paper Atlas

我的个人文献库：阅读、整理、可视化、思考。

- **内容**：`papers/`（每篇论文一个文件夹）和 `thoughts/`（随想），全部是 Markdown，用 git 管理。
- **网站**：`site/build.py` 生成静态站点；push 到 `main` 后，GitHub Actions 会自动部署到 GitHub Pages。
- **Claude**：在 VS Code 里用 Claude Code 打开这个仓库，它会读 `CLAUDE.md` 了解规则。

## 首次设置

```bash
# 1. 在 GitHub 新建一个空仓库 paper-atlas（Public，GitHub Pages 免费版需要公开仓库）
# 2. 在本文件夹里（已经 git init 并提交过第一个 commit）：
git remote add origin git@github.com:<你的用户名>/paper-atlas.git
git push -u origin main
```

3. 打开 GitHub 仓库 → **Settings → Pages → Build and deployment → Source** 选 **GitHub Actions**。
4. 修改 `atlas.yml` 里的 `repo: <你的用户名>/paper-atlas`，这样页面上会出现"编辑"按钮。
5. 等 Actions 跑完（约 1 分钟），网站地址是 `https://<你的用户名>.github.io/paper-atlas/`。

> 注意：仓库和网站都是公开的，笔记里不要写不想公开的内容。

## 日常使用

**加论文**：在 VS Code 的 Claude Code 里输入
```
/add-paper https://arxiv.org/abs/xxxx.xxxxx https://项目主页
```
或者直接说"读一下这篇论文，加到库里"，并附上 PDF。

**其他命令**：
- `/review [id]`：复习一篇论文（不填 id 就自动挑最久没复习的）
- `/add-thought <想法>`：把跨论文的想法整理成随想

**自己加批注**：直接编辑 `index.md`。写在 `## 我的批注` 下，或者在任意位置插入：
```markdown
> [!me] 标题
> 我的想法……

> [!question] 一个疑问          ← 会汇总到网站"TODO 与思考 → 疑问"

- [ ] 一个待办                   ← 会汇总到 TODO 页
```
在手机或别的电脑上：点论文页面上的"✎ 编辑"按钮，直接在 GitHub 网页上修改。

**本地预览**：
```bash
pip install -r requirements.txt
python site/build.py --serve      # http://localhost:8000
```

## 网站页面

| 页面 | 内容 |
|---|---|
| 首页 | 统计数字、六个分类入口、最近添加、该复习的论文 |
| 全部论文 / 分类页 | 卡片（简称、TLDR、关键词、状态），可以按文字、关键词、状态筛选和排序 |
| 论文页 | TLDR、正文、内嵌交互可视化、目录、相关论文、反向链接、未完成 TODO |
| 关系图谱 | 论文和随想的关系网，按分类着色，可拖动、缩放、点击 |
| TODO 与思考 | 汇总所有 TODO、疑问、想法和批注 |
| 关键词 | 关键词云 |
| 搜索 | 按 `/` 或 `Ctrl/⌘+K`，全文搜索 |

## 备份

GitHub 仓库就是备份：换电脑后 `git clone` 就能恢复全部内容。PDF 不提交（在 `pdfs/`，已 gitignore），笔记里保留 arXiv 链接，需要时可以重新下载。
