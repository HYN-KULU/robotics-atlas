# Robotics Atlas

My personal robotics library of papers, blog posts, news, tweets/threads and videos: reading, organizing, visualizing, thinking.

Site: https://hyn-kulu.github.io/robotics-atlas/

- **Content**: `items/` (one folder per item: `items/<category>/<item-id>/index.md`) and `thoughts/` (thoughts), all Markdown, managed with git.
- **Site**: `site/build.py` generates a static site; after a push to `main`, GitHub Actions deploys it to GitHub Pages automatically.
- **Claude**: open this repo with Claude Code in VS Code; it reads `CLAUDE.md` for the rules.

## First-time setup

```bash
# 1. Create an empty repo robotics-atlas on GitHub (Public; free GitHub Pages requires a public repo)
# 2. In this folder (already git init'ed with a first commit):
git remote add origin git@github.com:HYN-KULU/robotics-atlas.git
git push -u origin main
```

3. Open the GitHub repo → **Settings → Pages → Build and deployment → Source** and choose **GitHub Actions**.
4. Set `repo: HYN-KULU/robotics-atlas` in `atlas.yml` (already done) so pages show an "Edit" button.
5. Wait for Actions to finish (about 1 minute); the site is at `https://hyn-kulu.github.io/robotics-atlas/`.

> Note: the repo and the site are both public; don't put anything in the notes you don't want public.

## Daily use

**Add an item**: in Claude Code in VS Code, type
```
/add <url> [extra links or pasted text]
```
Claude detects the type from the link (arXiv/OpenReview/PDF → paper, x.com/twitter.com → tweet, YouTube → video, news sites → news, otherwise blog) and scales the depth accordingly:

| Type | Template | What you get |
|---|---|---|
| `paper` | `templates/paper.md` | Full note: method, results, figures, interactive visualizations, Claude's take |
| `blog`, `video` | `templates/blog.md` | Summary, key points, Claude's take, connection to my research |
| `news`, `tweet` | `templates/short.md` | Short card: gist, why it matters, links to related items |

The type is stored in the `type:` frontmatter field (default `paper`) and shown as a badge and a library filter. Non-papers also carry `url` (the original link), `source` (e.g. "@handle on X", "The Verge") and `date`. X/Twitter usually needs login, so for tweets Claude may ask you to paste the text or a screenshot. You can also just say "add this to the library" and attach a PDF or link.

**Other commands**:
- `/add-paper <arXiv link or PDF> [project page]`: alias of `/add` for papers
- `/review [id]`: review an item (with no id, it picks the one least recently reviewed)
- `/add-thought <idea>`: turn a cross-item idea into a thought note

**Add your own notes**: edit `index.md` directly. Write under `## My Notes`, or insert anywhere. On item pages both show in the right-hand column (a `[!me]` block leaves a small ✎ marker in the text that links to it):
```markdown
> [!me] Title
> My thoughts...

> [!question] A question        ← collected on the site under "TODOs & Thoughts → Questions"

- [ ] A todo                     ← collected on the TODO page
```
On a phone or another computer: click the "✎ Edit" button on an item page and edit directly on GitHub.

**Local preview**:
```bash
pip install -r requirements.txt
python site/build.py --serve      # http://localhost:8000
```

## Site pages

| Page | Content |
|---|---|
| Home | Stats, entry points for the six categories, Recently Added, Due for Review |
| Library / category pages | Cards (short name, type badge, TLDR, keywords, status), filterable and sortable by text, type, keyword and status |
| Item page | TLDR, body, embedded interactive visualizations, table of contents, related items, backlinks, open TODOs; non-papers get an "Original ↗" button |
| Graph | Network of items and thoughts, colored by category; drag, zoom, click |
| TODOs & Thoughts | All TODOs, questions, ideas and notes in one place |
| Keywords | Keyword cloud |
| Search | Press `/` or `Ctrl/⌘+K` for full-text search |

## Backup

The GitHub repo is the backup: on a new machine, `git clone` restores everything. PDFs aren't committed (they live in `pdfs/`, which is gitignored); paper notes keep the arXiv link so they can be re-downloaded when needed.
