---
name: contribute
description: Help the player change the Adventure Journal kit itself - make their own version (fork), change the page, add-on, scripts or rules, and send the change to the original kit as a pull request. Use when the user says "change the kit", "kiti değiştir", "fork", "pull request", "PR at", "kendi versiyonum", "bunu herkes için yap", or wants a feature in the kit rather than in their own journal.
---

# Changing the kit

Reference: `CONTRIBUTING.md`. The player may not know git; explain each step in one line.

1. **Kit or journal?** A personal preference goes in `journal/JOURNAL.md`. Only a change that suits
   every player goes into the kit.
2. **Make the change** in kit files only (never `journal/`). Keep it generic: no real names, paths,
   links or screenshots (CLAUDE.md hard rule 7). Rules: `CLAUDE.md` only for short always-needed lines,
   details in `docs/`, procedures in `.claude/skills/`.
3. **Try it**: run what changed (`build.py`, the page in the browser pane, the add-on after `/reload`),
   and for setup changes a scratch copy with `WOWJ_DATA` set to an empty test folder.
4. **Commit** in the kit folder after checking nothing personal is staged (`git diff --cached`).
5. **Keep it for themselves**: done. **Their own fork**: GitHub account and `gh` signed in (as in the
   `website` skill, steps 3 to 5), `gh repo fork <kit.json repo> --remote` (asks nothing more of them),
   push, and set `kit.json` → `repo` to the fork only if they want updates from it.
6. **Send it back**: push to their fork on a new branch, then `gh pr create --repo <original repo>` with a
   plain title and a short body (what, why, how tested). Show them the title and body first and create
   it only after their yes (it's public). Give them the link.
