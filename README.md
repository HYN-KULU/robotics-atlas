# Paper Atlas

My personal paper library: reading, organizing, visualizing, thinking.

- **Content**: `papers/` (one folder per paper) and `thoughts/` (thoughts), all Markdown, managed with git.
- **Site**: `site/build.py` generates a static site; after a push to `main`, GitHub Actions deploys it to GitHub Pages automatically.
- **Claude**: open this repo with Claude Code in VS Code; it reads `CLAUDE.md` for the rules.

## First-time setup

```bash
# 1. Create an empty repo paper-atlas on GitHub (Public; free GitHub Pages requires a public repo)
# 2. In this folder (already git init'ed with a first commit):
git remote add origin git@github.com:<your-username>/paper-atlas.git
git push -u origin main
```

3. Open the GitHub repo → **Settings → Pages → Build and deployment → Source** and choose **GitHub Actions**.
4. Set `repo: <your-username>/paper-atlas` in `atlas.yml` so pages show an "Edit" button.
5. Wait for Actions to finish (about 1 minute); the site is at `https://<your-username>.github.io/paper-atlas/`.

> Note: the repo and the site are both public; don't put anything in the notes you don't want public.

## Daily use

**Add a paper**: in Claude Code in VS Code, type
```
/add-paper https://arxiv.org/abs/xxxx.xxxxx https://project-page
```
or just say "read this paper and add it to the library" and attach the PDF.

**Other commands**:
- `/review [id]`: review a paper (with no id, it picks the one least recently reviewed)
- `/add-thought <idea>`: turn a cross-paper idea into a thought note

**Add your own notes**: edit `index.md` directly. Write under `## My Notes`, or insert anywhere. On paper pages both show in the right-hand column (a `[!me]` block leaves a small ✎ marker in the text that links to it):
```markdown
> [!me] Title
> My thoughts...

> [!question] A question        ← collected on the site under "TODOs & Thoughts → Questions"

- [ ] A todo                     ← collected on the TODO page
```
On a phone or another computer: click the "✎ Edit" button on a paper page and edit directly on GitHub.

**Local preview**:
```bash
pip install -r requirements.txt
python site/build.py --serve      # http://localhost:8000
```

## Site pages

| Page | Content |
|---|---|
| Home | Stats, entry points for the six categories, Recently Added, Due for Review |
| Library / category pages | Cards (short name, TLDR, keywords, status), filterable and sortable by text, keyword and status |
| Paper page | TLDR, body, embedded interactive visualizations, table of contents, related papers, backlinks, open TODOs |
| Graph | Network of papers and thoughts, colored by category; drag, zoom, click |
| TODOs & Thoughts | All TODOs, questions, ideas and notes in one place |
| Keywords | Keyword cloud |
| Search | Press `/` or `Ctrl/⌘+K` for full-text search |

## Backup

The GitHub repo is the backup: on a new machine, `git clone` restores everything. PDFs aren't committed (they live in `pdfs/`, which is gitignored); notes keep the arXiv link so they can be re-downloaded when needed.
