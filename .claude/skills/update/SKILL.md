---
name: update
description: Update the WoW Adventure Journal kit (scripts, add-on, page, rules) to the newest version without touching the player's own journal. Use when the user says "güncelle", "update", "update the journal", "is there a new version", or when a session finds the kit is outdated.
---

# Updating the kit

The kit is everything in this folder except `journal/`, `CLAUDE.local.md` and `site/data/`. An update
replaces kit files only; the player's journal is never touched.

1. Read `kit.json`: `repo` is the kit's GitHub address (`owner/name`). If it is null, say updates are not
   available yet and stop.
2. **Kit folder is a git clone** (`.git` exists and `git remote get-url origin` works):
   - `git status --porcelain`: if kit files were changed locally, tell the user which and ask before
     going on (an update would overwrite them; offer to keep a copy in the scratchpad).
   - `git pull --ff-only`. If it refuses, stop and explain; never force.
3. **Kit folder came from a ZIP** (no `.git`): tell the user you'll download the newest kit
   (`https://github.com/<repo>/archive/refs/heads/main.zip`, a few MB) and ask once. Download it into a
   new empty scratchpad folder, unzip it there, and copy its contents over the kit folder, **skipping**
   `journal/`, `CLAUDE.local.md` and `site/data/`. Don't run anything from the downloaded folder.
4. Compare the old and new `kit.json` → `version` and tell the user in one or two plain lines what is new
   (read the commit messages or a CHANGELOG if there is one).
5. `py -I scripts/addon.py status`: if the add-on differs, `py -I scripts/addon.py install` and tell them
   to type `/reload` in game (or restart the game if it was a first install).
6. If `template/journal/JOURNAL.md` gained a section the player's `journal/JOURNAL.md` lacks (for example
   a new choice), add that section to theirs with the default answer and ask them about it.
7. Republish their page only if `site/index.html` changed, and only after telling them (it shows the same
   adventures with the new look).
