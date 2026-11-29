---
name: website
description: Put the player's journal on a free public website (GitHub Pages) with a plain link, besides the claude.ai artifact, and keep it updated. Use when the user says "website", "web sitesi", "site linki", "GitHub Pages", "a link people can open without Claude", "artifact yerine link", or asks how to share the journal as a site.
---

# Journal website (GitHub Pages)

Reference: `docs/WEBSITE.md`. Speak plainly; the player may not know GitHub.

1. `py -I scripts/site.py status`. Already set up → say the link, offer to publish now, stop.
2. Tell the player in two or three lines: it's free; the site is **public** (anyone with the link, and the
   files are visible on GitHub); only what the journal page already shows goes online; every publish
   updates it from then on. Ask if they want it.
3. **GitHub account.** Ask if they have one; if not, they make one themselves at github.com (Claude
   never creates accounts or types passwords).
4. **GitHub CLI.** `gh --version`. Missing → ask before downloading, then
   `winget install --id GitHub.cli -e` (official; read https://cli.github.com first) and open a new shell.
5. **Sign in.** `gh auth status`. If their account is not listed: run
   `gh auth login --hostname github.com --git-protocol https --web --skip-ssh-key` in the background,
   read the one-time code and the link it prints, open https://github.com/login/device in the browser
   pane (show the pane) and tell them: sign in there yourself, enter this code, press Authorize. The code
   only links this computer to their account; it isn't a password.
   If another account was already the default, switch back afterwards
   (`gh auth switch --hostname github.com --user <previous>`): that one may be their work account.
6. **Name.** Propose `wow-adventure-journal-<character>`; they can pick another. The link will be
   `https://<login>.github.io/<name>/`.
7. `py -I scripts/build.py` must show an empty `to_upload` (the website carries what the artifact shows).
   Then `py -I scripts/site.py create <name> --user <login>`.
8. Check: `py -I scripts/site.py export` has 0 `not_on_website`; after a minute or two open the link and
   read the page text (no screenshots of other sites). Give them the link.
9. Commit the journal (`journal/config/journal.json` now has `website`).

From then on every publish runs `py -I scripts/site.py publish` (`docs/PUBLISHING.md`).
