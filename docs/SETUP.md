# Setup (new machine, new session, new account)

This is the reference for what setting up the kit involves. Windows only.

## What lives where

| Thing | Where | Backed up by |
|---|---|---|
| The kit (scripts, add-on, docs, page) | the kit folder | re-download it any time |
| The user's own journal (characters, companions, entries, screenshots, settings) | `journal/` inside the kit folder (its own git history) | local git + any backup the user likes |
| API keys | Windows user environment variables | the user (recreate from the provider's site) |
| This machine's WoW path and account | `journal/config/local.json` (per machine) | recreate, 2 lines |
| The published page | claude.ai Artifact (see `docs/PUBLISHING.md`) | rebuildable from the kit + journal |

## What is needed

- **Windows**, with the **Python 3** `py` launcher (`py --version`). Scripts use the standard library
  only (`py -I scripts/...`). Image resizing uses Windows' built-in .NET via `scripts/webimg.ps1`.
- **git** (`git --version`) for checkpoints.
- **The Claude desktop app**, Code tab, opened in the kit folder.
- **World of Warcraft: Forever**: its folder is `_forever_` under the WoW install
  (`<WoW install>/_forever_`).
- Optional: **Total RP 3** in game (RP profiles of the user and everyone met).
- Optional, for pictures: a **ChatGPT** account, signed in once in the Claude app's own browser pane
  (or, outside the desktop app, the **Claude in Chrome** extension with ChatGPT signed in in Chrome; see `docs/ART_STYLE.md`). Without them, adventures use the first screenshot as the picture.

## Local git (checkpoints)

The journal folder is a git repository with no remote: `git -C journal ...`. Commit after each
approved change. Large drafts are ignored (`.gitignore`), approved images are kept. The kit folder
has its own history; the journal is ignored by it.

## Backup (optional)

Three ways, any mix (the `backup` skill walks the player through them):
- **A cloud folder** (Google Drive for desktop, OneDrive, Dropbox): keep the whole kit folder, or just
  `journal/`, inside the synced folder. Claude explains the steps; the player does them. Claude never
  opens cloud drives, their web pages or local caches; checking backups is the player's job. Sync tools
  can turn files into "hard links"; the artifact upload then needs one file per call (`docs/PUBLISHING.md`).
- **Local git**: always on (above). It protects against mistakes, not against a lost disk.
- **An online git copy**: a **private** GitHub repository as the journal's remote `backup`
  (`git -C journal remote get-url backup`). Every journal checkpoint then also pushes there. Never a
  public repository: the journal holds settings, profiles and drafts. A journal is a few hundred MB and
  grows with screenshots; GitHub warns at 1 GB per repo and blocks single files over 100 MB.
- **New PC**: copy or sync the kit folder, re-run `setup` (it keeps an existing `journal/`), or download
  the kit and `git clone` the backup into `journal/`; then write `journal/config/local.json`.

## WoW add-on data (optional, per machine)

`journal/config/local.json`:
```json
{ "wow_dir": "C:/Program Files (x86)/World of Warcraft/_forever_", "account": "12345678#1" }
```
`account` is the folder name under `<wow_dir>/WTF/Account/`. Without this file (or without WoW on
the machine) `scripts/wowdata.py` reports `available: false` and the workflow uses screenshots only.
Files read: `totalRP3.lua`, `totalRP3_Data.lua`, `GnomeLevelUp.lua`, `AdventureJournalChronicle.lua` in that
account's `SavedVariables`. Nothing else under WTF is read. The WoW folder is read-only for Claude,
with the few exceptions the user says yes to (recorded in `journal/JOURNAL.md`).

**Combat logging:** the game's combat log files `<wow_dir>/Logs/WoWCombatLog*.txt` are read by
`scripts/combatlog.py` for per-ability totals in the World PvP tab. Deleting the finished files once
read (they grow fast; the journal keeps the totals) needs the user's yes. Adventure Journal Chronicle turns
combat logging on at every login.

**Adventure Journal Chronicle** is the kit's own add-on (source in `addon/AdventureJournalChronicle/`). It records
group members, battlegrounds, PvP fights, kills, duels, boss kills, epic loot and who was around each
screenshot, and takes a screenshot at big moments (boss kill, BG end, killing blow, duel end, epic loot).
- Install or update: `py -I scripts/addon.py install` (copies the kit's copy into
  `<wow_dir>/Interface/AddOns/AdventureJournalChronicle`, only with the user's yes); `py -I scripts/addon.py status`
  checks whether the game's copy matches. The kit's copy is the only one ever edited; the game's copy
  is an install. Restart the game once for a new add-on folder; changed files need only `/reload`.
- Settings: Esc > Options > AddOns > Adventure Journal Chronicle (screenshot switches per moment, status,
  recent records, test button), and a **History** page under it (everything recorded, newest first,
  with filters); `/ac` opens the settings, `/ac history` the history.
- The game's combat log is closed to add-ons on this client, so the add-on never reads it.
- **Chat (on by default, `/ac chat off` or the settings checkbox turns it off):** it keeps the say, yell,
  emote, party, raid, instance, guild and officer lines the player sees, with sender and time, up to 20,000
  lines per character (the oldest go first; the journal's backups keep older copies). Never whispers or
  public channels. `py -I scripts/wowdata.py chat "<from>" "<to>"` reads them for a story. The game's own
  chat file (`chat-cache.txt`) is never read. Raw chat is private: it is never built into the page or the
  website (`build.py` / `site.py` don't read it); only lines quoted in an approved story appear there.

Other add-ons the scripts can read: Total RP 3 (RP profiles), GnomeLevelUp (level timeline).

## Image provider

Illustrations are made in ChatGPT Images in the app's browser pane (or the user's Chrome; see `docs/ART_STYLE.md`).
`scripts/gen_image.py` is an API route, unused while no API is free.

**Cost rule:** nothing that costs money without the user's yes in chat.

- **Main: ChatGPT Images in the app's browser pane** (picture bridge), or in the user's Chrome. The account's daily image allowance applies.
- **Alternative: Gemini web app in the user's Chrome** (older method, see `docs/ART_STYLE.md`).
- **Gemini API** (`GEMINI_API_KEY`): the free tier gives **0** images; only with billing (about
  $0.04 per image). `gen_image.py` refuses paid models without `--allow-paid`, which needs the user's yes.

Without a picture, entries use the best screenshot (`build.py` does this automatically when there's
no `art.image`).

## Secrets

Keys live in the user's environment variables only. Never print them, paste them into chat, or
commit them. Setting a key (the user runs this in PowerShell):
```powershell
$k = Read-Host "Paste the key"; [Environment]::SetEnvironmentVariable("NAME_HERE", $k.Trim(), "User")
```
Then restart the Claude app. Scripts also read user variables directly from the registry.
