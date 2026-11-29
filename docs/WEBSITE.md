# The journal as a website (optional)

The journal's home is its claude.ai Artifact. A player can also put the same page on **GitHub Pages**,
a free website with a plain link anyone can open (`https://<login>.github.io/<repo>/`), without a
claude.ai account. The procedure is the `website` skill; this page is the reference.

## What goes online

`scripts/site.py export` writes `<kit>/.website/` (ignored by git in the kit, outside `journal/`):
- `index.html`: `site/index.html` with a normal page header;
- `data/journal.json`: the same data as the artifact, with every picture link pointing to a local copy;
- `img/`: the web copies (`<folder>/web/*.jpg`) of the pictures the artifact shows, and the map.

Nothing else: no settings, WoW path, account, add-on records, drafts, hidden pictures or
out-of-character notes. Only adventures already on the artifact are on the website. Page edits
(captions, order) are made on the artifact; the website shows them after the next publish.

The website is **public**: anyone with the link can open it, and the repository's files can be seen
on GitHub. Free GitHub accounts only serve Pages from public repositories. Tell the player this before
creating it.

## Accounts

`site.py` uses the GitHub CLI (`gh`) signed in as the login in `journal/config/local.json` →
`github_user`. It passes that account's token only to its own commands (`GH_TOKEN`), so the account gh
uses by default for other work is never changed. The website folder's git settings send only through
`gh auth git-credential` with that login's token.

## Size

GitHub Pages: about 1 GB per site and about 100 GB of views a month. Pictures are about 9 MB per
adventure today, so roughly 110 adventures fit. `site.py publish` warns above 900 MB. Then, with the
player's choice: smaller website copies (for example 1600 px, quality 82: about half the size), or move
the website to another free host (Cloudflare Pages: no total size limit). The journal's own pictures
never change. The website repository keeps no history (each publish replaces the last), so a size change
takes effect at the next publish and nothing old piles up.

## Commands

| Command | What |
|---|---|
| `py -I scripts/site.py status` | is a website set up |
| `py -I scripts/site.py create <repo> --user <login>` | first time: public repo, Pages on, settings saved, first upload |
| `py -I scripts/site.py export` | build `.website/` only (to check it locally) |
| `py -I scripts/site.py preview` | build `.preview/` with pictures not uploaded yet, for the local test page (`.claude/launch.json` → `journal-test`): try page changes and new adventures before publishing |
| `py -I scripts/site.py publish` | build and upload; part of every publish (`docs/PUBLISHING.md`) |

Repo name: something that says what it is, e.g. `wow-adventure-journal-<character>`.
