# Changing the kit

The kit is meant to be changed. You don't need to be a developer: open the kit folder in the Claude
desktop app (Code tab) and say what you want ("add a tab for professions", "the add-on should also note
rare spawns"). Claude knows this file (skill `contribute`).

## Your own version (fork)

1. On GitHub, press **Fork** on this repository: you get your own copy under your account.
2. Use your fork as your kit folder (Claude can `git clone` it for you), or point an existing kit
   folder's `origin` at it. Your journal (`journal/`) is never part of the kit, so nothing personal goes
   into your fork.
3. Change whatever you like, commit, push to your fork. `update` then follows your fork (`kit.json` →
   `repo`).

## Sending a change back (pull request)

Good changes help everyone: send them as a pull request to this repository.
- One idea per pull request, with a short plain description (what it does, how you tried it).
- Keep it generic: no names, screenshots, paths, links or account details of anyone real. Examples use
  made-up characters. (`CLAUDE.md` → hard rule 7.)
- Rules for Claude go where everyone gets them: `CLAUDE.md` (short, always loaded), `docs/*.md`
  (details, read when needed) or `.claude/skills/*` (procedures, loaded on request). Personal taste goes
  in your own `journal/JOURNAL.md`, not in the kit.
- The add-on is edited only in `addon/AdventureJournalChronicle/`; bump its version in the `.toc`.
- Scripts use Python's standard library only and run as `py -I scripts/<name>.py`.
- Try it before sending: a scratch copy of the kit with an empty journal (`WOWJ_DATA` pointing to a
  test folder) must still pass `setup`, `build.py` and, for page changes, show the page in a browser.

## Ideas welcome

Open an issue on GitHub for bugs or wishes, or just describe it to Claude and ask it to draft the issue
for you.
