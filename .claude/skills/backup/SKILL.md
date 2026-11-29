---
name: backup
description: Help the player back up their journal - a cloud folder (Google Drive, OneDrive, Dropbox), the local git history, a private GitHub copy - or move it to a new PC. Use when the user says "backup", "yedek", "yedekle", "Google Drive", "OneDrive", "kaybolmasın", "new computer", "yeni bilgisayar", "GitHub'a yedekle".
---

# Journal backups

Reference: `docs/SETUP.md` → Backup. Explain in plain words, one way at a time; the player picks.

**Never** open the player's cloud drive (website, app, settings or local cache) and never move their
files into it yourself; give them the steps. Respect any stricter rule in `journal/JOURNAL.md`.

## Cloud folder (simplest)
Tell them: install the provider's desktop app (e.g. Google Drive for desktop), then move the whole kit
folder into the synced folder (close this Claude session first, reopen the folder from its new place).
Everything, including the journal's history, is then copied online. Mention that sync can make "hard
links", which only changes how pictures upload (handled).

## Local git (already on)
`git -C journal log --oneline -5`: show them the last checkpoints. It undoes mistakes; it doesn't
survive a lost disk, so pair it with one of the others.

## Private GitHub copy
1. GitHub account and `gh` signed in: as in the `website` skill steps 3 to 5 (their account, they sign
   in themselves; keep any other default account as default).
2. Name: `wow-adventure-journal-<character>-backup`. Always `--private`.
   `GH_TOKEN=$(gh auth token --user <login>) gh repo create <login>/<name> --private`
   (never print the token).
3. In the journal: `git -C journal remote add backup https://github.com/<login>/<name>.git`,
   `git -C journal config credential.helper ""`, then
   `git -C journal config --add credential.helper '!f(){ GH_TOKEN=$(gh auth token --user <login>) gh auth git-credential "$@"; }; f'`
   (uploads use only that account; gh's default account stays as it is),
   then `git -C journal push -u backup HEAD:main`. A few hundred MB takes a while: run it in the background.
4. From now on every journal checkpoint also pushes (CLAUDE.md → Checkpoints).
5. Check size first (`du -sh journal`): GitHub warns past 1 GB a repo, blocks files over 100 MB.

## New PC
Copy or sync the kit folder there, open it in Claude, say `setup`: it keeps the existing `journal/` and
only asks for this machine's WoW folder (`journal/config/local.json`). From a GitHub copy: download the
kit, then `git clone https://github.com/<login>/<name>.git journal` inside it, then `setup`.
