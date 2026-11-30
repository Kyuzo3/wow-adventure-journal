---
name: setup
description: First-time setup of the Adventure Journal for a new player - checks Python and git, finds the WoW Forever folder, makes the player's empty journal, installs the Adventure Journal Chronicle add-on, asks their choices, optionally connects pictures (ChatGPT, signed in in the app's browser pane), and publishes their empty journal page. Use automatically when journal/JOURNAL.md does not exist, or when the user says "kur", "setup", "install", "set up my journal", "başlat".
---

# Setting up a new journal

The user just downloaded the kit, unzipped it and opened a Claude session in the folder. They may not be
technical at all. Make this smooth: do every step yourself, ask only what only they can answer, one short
question at a time, in their language (the language of their first message; ask if unclear).

Never skip the hard rules in `CLAUDE.md` (no cost, no writes under the WoW folder except our add-on,
privacy). Every program launched here runs hidden; never take the mouse.

## 0. Greet

One or two sentences: what the journal is (each adventure becomes a page with a painting, the people you
met and the lore of the place, shared as a link), and that setup takes about five minutes.

## 1. Tools on this PC

Run `py -I scripts/setup.py check` (PowerShell or Bash).
- **`py` not found** → Python is missing. Ask: "Python (free) is needed for the journal's helpers. Shall I
  install it?" On yes: `winget install -e --id Python.Python.3.13 --accept-source-agreements --accept-package-agreements`
  (hidden, wait). If winget is missing or it fails, give them https://www.python.org/downloads/ and tell
  them to tick "Add python.exe to PATH". Then check again.
- **`git` is null** → same with `winget install -e --id Git.Git`. Git keeps the journal's history (undo).
  If they refuse, go on: the journal works without history; say undo won't be possible.
- **`journal_exists` true** → a journal is already here (never run `create`). If `wow_config` is false
  (a new PC, or a journal restored from a backup), do only step 2 (the WoW folder), write
  `journal/config/local.json` (`{"wow_dir": ..., "account": ...}`, keep any `github_user`) and the
  add-on step; otherwise say it's already set up and stop.

## 2. The WoW folder

Run `py -I scripts/setup.py find-wow`. It reads Battle.net's install path and common folders (read-only).
- Pick the entry with `"forever": true`. If there is none, ask where WoW is installed (a folder path), and
  check `<path>/_forever_` (or similar `_..._` folder they play) exists.
- **No accounts listed** → they never logged in to WoW Forever on this PC: ask them to log in once with
  their character, then exit the game, and run find-wow again.
- **Several accounts** → ask which one (the one they play Forever on; they may not know: pick the one whose
  `WTF/Account/<ACCOUNT>/` has a folder named after their character's realm/character, check with a
  directory listing of that account folder only).

## 3. Who they are

Ask in one message: their main character's name (as in game). Language is the one they write in.

## 4. Make the journal

`py -I scripts/setup.py create --wow "<wow_dir>" --account "<ACCOUNT>" --lang <code> --name "<Character>"`
(ISO code: tr, en, de, fr, es...; talk to them in that language either way, but the journal page itself
only has English and Turkish for now, so for any other language the page is English). It copies `template/journal/` into `journal/`, writes
`journal/config/local.json`, fills `journal/JOURNAL.md` and starts the journal's history.
Then write `CLAUDE.local.md` in the kit folder with the single line `@journal/JOURNAL.md` (so their
personal rules load every session).

## 5. The add-on

`py -I scripts/addon.py install` copies Adventure Journal Chronicle into the game's `Interface/AddOns`. Tell them:
- If the game is running, exit it and start it again (a new add-on needs a restart); at the character
  screen, the AddOns button should show "Adventure Journal Chronicle" ticked.
- In game it is at Esc > Options > AddOns > Adventure Journal Chronicle, or `/ac`. It takes screenshots at big
  moments by itself and remembers who was there.
- Optional: **Total RP 3** (free, from CurseForge) lets the journal show other players' RP profiles.
  Without it, people show as "no RP profile". Mention it once; don't push.

## 6. Their choices

Ask these three, one message, yes/no each, explain each in one line, and write the answers into
`journal/JOURNAL.md` → "My choices" (replace the `no` with `yes` where they agree, add today's date):
1. "Once a screenshot is in your journal, may I delete the copy in the WoW Screenshots folder?" (keeps
   the folder tidy; a used screenshot then lives in one place, the journal)
2. "May I read the game's combat log files for fight details and delete the finished ones?" (they grow
   very large; in-game the add-on turns combat logging on)
3. "Do you want paintings for your adventures?" Needs a **ChatGPT account** (free or paid; paid plans make
   more pictures per day), signed in once in the Claude app's browser pane. Without it every
   adventure still gets a page; its cover is the first screenshot, and pictures can be added later.

In the same message, tell them (not a question): the add-on also keeps the chat they see (say, yell,
emotes, party, raid, guild; never whispers or public channels) so stories can say who said what. It stays
on their computer and in their private journal; nobody else sees it, not on the shared page and not on a
website; only lines quoted in a story they approve appear there. `/ac chat off` in game turns it off.

If 3 is yes: open chatgpt.com in the app's browser pane (`preview_start` with that `url`), show the
pane, and ask them to sign in there themselves; never type their password. Check it by reading the page
(not a screenshot). Pictures then go through the picture bridge (docs/ART_STYLE.md, "Running it"), so
nothing else is installed. Only where there is no browser pane (Claude Code in a terminal): read the
official Claude in Chrome guide (support.claude.com, "Claude in Chrome"), walk them through installing
the extension, check `tabs_context_mcp`, and have them sign in to chatgpt.com in that Chrome. If it does
not work now, write "pictures: yes, ChatGPT not signed in yet" and move on.

## 7. Their journal page

Make their empty journal page (a private claude.ai Artifact in their own account):
1. `py -I scripts/build.py` (writes `site/data/journal.json`).
2. Publish `site/index.html` with the Artifact tool, no `url`, with
   `files` = `{"data/journal.json": "site/data/journal.json", "img/azeroth-classic.jpg": "site/img/azeroth-classic.jpg"}`,
   `icon: "book"`, and `capabilities: {"assets": {}, "db": {"rules": [{"path": "edits", "read": "view", "write": "admin"}]}, "user": {}}`.
3. Write the new link into `journal/config/journal.json` → `artifact_url`.
4. Commit: `git -C journal add -A && git -C journal commit -m "Setup done"`.
5. Tell them: the page is private; to share it, open it on claude.ai → **Share** → public link.

## 8. Done

Say, short: "Ready. Play, take screenshots (the add-on also takes some by itself), then come back and say
'I played, look at my screenshots' — we'll turn them into adventures together." If a step was skipped
(git, pictures, ChatGPT sign-in), name it in one line and that they can say "finish setup" later.
Add one line on extras they can ask for any time: a public website with a plain link ("make it a
website"), backups ("back up my journal"), and changing the kit themselves ("I want to change the kit").
