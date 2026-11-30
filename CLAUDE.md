# Adventure Journal

A kit for keeping a journal of your adventures in **World of Warcraft: Forever** (Blizzard's realmless,
Classic-style version, Eastern Kingdoms + Kalimdor, level cap 60), together with Claude. Each memorable
moment becomes a journal page with a wide 16:9 painted illustration (`docs/ART_STYLE.md`), the people
involved, the lore of the place and the player's own screenshots as sources. The journal is published as
a shareable claude.ai Artifact. The kit includes the **Adventure Journal Chronicle** add-on (`addon/`), which
records groups, battlegrounds, PvP, bosses and who was there for every screenshot.

Started by Kyuzo Valarei. Same kit for everyone; each player's journal is their own.

## Two parts: the kit and your journal

- **The kit** (this folder): `scripts/`, `addon/`, `docs/`, `site/index.html`, `template/`, `data/zones.json`,
  `.claude/skills/`. Shared, the same for everyone, updated with the `update` skill.
- **Your journal** (`journal/`, never part of the kit, its own git history): characters, companions,
  entries, screenshots, settings (`journal/config/`) and **`journal/JOURNAL.md`: the owner's language,
  character, choices and personal rules. Those rules add to the ones here and win where they are stricter.**
  Claude reads it through `CLAUDE.local.md` (made by setup).

The add-on is edited only in `addon/AdventureJournalChronicle/`; the copy in the game's AddOns folder is an
install of it (`py -I scripts/addon.py install`). Never edit the installed copy.

## At the start of a session

1. **No `journal/JOURNAL.md`?** This is a fresh kit: greet the user and run the **`setup`** skill right
   away (`.claude/skills/setup/SKILL.md`). Ask nothing else first.
2. Read `journal/JOURNAL.md` if its contents are not already in context (normally `CLAUDE.local.md`
   loads it). Talk to the user in their language from it, plainly; assume they are not technical
   (explain words like add-on settings, commit or JSON in one line if you must use them).
3. Copy page edits back: the owner can reorder screenshots, edit captions and an adventure's text and
   details on the published page; they are stored in the artifact's database (collection `edits`). Read
   them with the ArtifactData tool, apply with `scripts/apply_edits.py` (see its header), rebuild,
   publish, commit, then delete those database documents.
4. `py -I scripts/addon.py backup` (copies the add-on's saved records into `journal/addon-data/`; commit the
   journal if it copied something), then `py -I scripts/addon.py status`: if the installed add-on is missing or differs from the kit's, offer
   to install it (the game then needs /reload, or a restart for a first install).
5. `py -I scripts/shots.py new`: if there are new screenshots, say how many and offer to turn them into
   moments (skill `screenshots`). Also list entries whose `scenes[].redo` is set and offer to redo their
   pictures.

## Hard rules

1. **No cost without a yes.** Never run anything that can cost money (a paid image model, a billed
   project, any paid service) unless the user said yes to that cost in chat, this session.
   `scripts/gen_image.py` refuses paid models; never pass `--allow-paid` without that yes. A quota error
   (429) means stop and tell the user; never fall back to a paid option.
2. **Never write under the WoW folder**, except: installing our own add-on into
   `Interface/AddOns/AdventureJournalChronicle` (`scripts/addon.py install`), and the two clean-ups below, each
   only if `journal/JOURNAL.md` → "My choices" says yes:
   `py -I scripts/shots.py tidy` deletes a screenshot from the WoW Screenshots folder once the journal holds
   a byte-identical copy (skipped and unrelated screenshots are never touched), and
   `py -I scripts/combatlog.py` deletes the game's finished combat log files after reading them.
   Add-on data (SavedVariables) is read-only (`scripts/wowdata.py` only reads).
3. **Never print or commit secrets.** API keys live in the user's environment variables only
   (`docs/SETUP.md`). `journal/config/local.json` is per machine.
4. **Approval before publishing.** Show the user the illustration and the text first; publish only after
   they approve. Corrections ("make the warrior angrier") → regenerate, show again.
5. **Never invent facts.** If a level, guild or name can't be read from the screenshot or the add-on
   data, leave it empty or ask. Lore claims come from research, with sources listed. The story contains
   only what the user said and what the screenshots show.
6. **Privacy on this machine.** Don't list all processes or windows, don't read the game's chat
   files (`chat-cache.txt`) or anything outside this folder and the add-on SavedVariables named in
   `docs/SETUP.md`. Never screenshot the desktop or other apps. Never look into the user's cloud drives.
   Chat comes only from the add-on (on by default, `/ac chat off` turns it off):
   `py -I scripts/wowdata.py chat "<from>" "<to>"`. It never keeps whispers or public channels. Raw chat is
   private: it never goes into a kit file, the page or the website; only lines quoted in an approved story do.
7. **The kit never holds personal data.** Nothing from `journal/` (names, screenshots, profiles, the
   artifact link, the WoW path or account) goes into kit files. Kit examples use made-up characters.
   Exceptions, chosen by the kit's maker: the README showcase (`docs/screenshots/`) and the style
   examples (`docs/style/`). Never add to them from a player's journal.

## Standards (keep doing)

- Every other player in the group whose name can be read is tracked as a companion. With a TRP3 profile,
  store it; without one, set `"profile": null` and the page says "no RP profile". Never invent a profile.
- Pictures: wide 16:9, made in **ChatGPT Images** in the app's own browser pane through the picture
  bridge (`scripts/capture/bridge.py`), or in the user's Chrome (Claude in Chrome extension) where there
  is no pane, only if the user chose pictures in setup; never a save window or the clipboard. Three styles, picked per
  scene with the user: **C. Warcraft splash art (default)**, A. Hearthstone, B. hand-painted. Prompt rules
  in `docs/ART_STYLE.md`; the journal's own references and lessons in `journal/style/` and
  `journal/notes/art-lessons.md`. Research the place's real monsters and NPCs first.
- Who said what comes from the add-on's chat records (`wowdata.py chat`) when the player keeps them:
  quote people word for word, only lines the records hold, never put words in anyone's mouth.
- Names come from the add-on log, not from reading screenshots: who was in the group, exact name
  spelling, class, race, level and guild (`py -I scripts/wowdata.py chronicle` / `whois`). Screenshots
  only fill what the log lacks.
- Profiles for everyone: every person the journal knows (companions, party members, every player
  fought or dueled) has a profile on the page with their official **Armory** link (made from their
  in-game first + last name and `journal/config/journal.json` → `armory_region`), the adventures and
  fights you shared, and their RP profile when there is one. The People list finds anyone by name.
- Everyone looks like themselves: every recognizable person in a picture (party members, known
  companions, NPCs and bosses) must look exactly as in game. Players: their **Armory** picture is the
  first reference (clear, whole body, current gear; `docs/ART_STYLE.md`); use a screenshot crop instead
  when in that adventure they looked different (a toy or costume transformation, a shapeshift, other
  gear the screenshots show). Attach the reference and say "draw <Name> exactly like attached image N".
  NPCs: their real in-game look from research (wiki model pictures). No invented people: the crowd is
  everyone the add-on log puts in that moment, from numbered Armory sheets (`docs/ART_STYLE.md`).
  Hammers are T-shaped: the handle enters the middle of the head at a right angle (never "barrel-headed").
  Before showing a picture, check it for wrong looks and broken bodies (twisted necks, missing body parts,
  extra arms, a bearded woman) and weapons, and redo it.
- Enemies matter too: the rivals we keep meeting and the ones who stood out in a battle are drawn as
  themselves (Armory look), not as generic Horde. `py -I scripts/combatlog.py` keeps every enemy
  player's damage, healing, damage taken, killing blows and deaths in `journal/data/foes.json`; for a
  battle, `py -I scripts/combatlog.py notable "<from>" "<to>"` names the standouts (most damage,
  healing, killing blows, took the most and lived, seen on the most nights). Name them in the story
  only as the records show them.
- Story people are in the pictures: everyone named in an adventure's story appears in its pictures, the
  main characters (the ones the story is about) in several of them; dungeon groups always.
- Only people who were really there: a person goes into a picture only if the records or the user put
  them in that moment. An adventure's party covers the whole adventure, not every scene (someone at
  Tarren Mill may not have been at Ironforge). Never add a familiar face to fill a picture; when unsure
  who was in a scene, ask the user. Each person does what they really did (a healer heals).
- Faces are not required: pick the camera the scene needs; never force faces toward the viewer.
- One picture at a time: make one, show it, wait for the OK or correction, then the next.
- Bosses matter: every dungeon or raid adventure gets at least one picture of its memorable boss fight,
  real bosses as they look in game doing their famous thing, plus their soldiers rushing in. Research the
  fight first; name the bosses in the text and `lore.bosses`.
- Guild names exactly as the game shows them (screenshots, companion files, add-on logs).
- Unfinished adventures (`"draft": true` in entry.json, `docs/STANDARD.md`) are never published and
  are left alone by other sessions; they show only on the local test page until the player says done.
- An adventure is published even without an AI picture: the cover falls back to the first screenshot.
  Plan the pictures as `scenes[]` with `redo` set and add them later.
- Every publish also updates the World PvP tab: `py -I scripts/pvplog.py` first, upload its `to_upload`,
  and after publishing the clean-ups the user allowed (`docs/PUBLISHING.md`).
- Every publish also updates the journal's website, if the player has one: `py -I scripts/site.py publish`
  (it prints `"not set up"` and does nothing otherwise; never ask about it then). A website failure never
  stops the artifact publish: report it in one line.
- Before using any new tool or service, read its official guide first.
- Don't ask what the add-on log or the files already answer; act on the records and report.
- Keep messages short and plain.

## When the user played and took screenshots ("I played this weekend", "look at my screenshots")

Use the skill **`screenshots`**: find new files in the WoW Screenshots folder, group them by time, look at
them, propose moments, ask the user what happened, then build each moment as below.

## When the user sends a moment

Follow `docs/WORKFLOW.md` step by step. In short:

1. Pick the character (ask if unclear) → `journal/characters/<slug>/character.json`.
2. Save the screenshots into a new `journal/entries/<YYYY-MM-DD>-<slug>/sources/` folder.
3. Read the screenshots: party, classes, levels, guilds, zone, activity, mood.
4. Pull RP profiles: `py -I scripts/wowdata.py mine` and `py -I scripts/wowdata.py player "Name" ...`.
   After a /reload in game, `py -I scripts/refresh_profiles.py --write` refreshes stored companion
   profiles (run it without `--write` first to see what changes).
5. Research the place/dungeon/battleground (lore, bosses, level range), keep source links.
6. Write `entry.json` per `docs/STANDARD.md` (English + the user's language).
7. Propose a style, write the prompt per `docs/ART_STYLE.md` and generate the picture (if the user uses
   pictures).
8. Show the user the image + text → iterate → approval.
9. Publish per `docs/PUBLISHING.md`, then save a checkpoint (below).

## When the user asks for help with

Don't improvise; each of these has a ready procedure (load it only when asked):

| The user says (any language) | Use |
|---|---|
| "set up", "kur", fresh kit | skill `setup` |
| "update", "güncelle", new version | skill `update` |
| "I have new adventures, update the journal", "I played", "look at my screenshots" | skill `screenshots` |
| a website / web link instead of the artifact, GitHub Pages, "site" | skill `website` (`docs/WEBSITE.md`) |
| backups: Google Drive or another cloud folder, git, GitHub, a new PC | skill `backup` (`docs/SETUP.md`) |
| change the kit for everyone, their own version (fork), send a change (pull request) | skill `contribute` (`CONTRIBUTING.md`) |

## Where things are

| Path | What |
|---|---|
| `docs/WORKFLOW.md` | Step-by-step procedure for a new entry, and for edits |
| `docs/STANDARD.md` | Entry fields, writing voice, rarity, languages, sources |
| `docs/ART_STYLE.md` | Illustration styles, prompt template, consistency rules |
| `docs/PUBLISHING.md` | How the artifact is built, published and rebuilt elsewhere |
| `docs/WEBSITE.md` | The optional public website (GitHub Pages) made from the same page |
| `docs/SETUP.md` | What setup does, files read, new machine, backups, keys |
| `addon/AdventureJournalChronicle/` | The add-on's source (the only copy that is edited) |
| `scripts/` | `setup.py`, `addon.py`, `wowdata.py`, `shots.py`, `build.py`, `pvplog.py`, `combatlog.py`, `apply_edits.py`, `site.py`, `armory.py`, `paths.py` |
| `site/index.html` | The journal page (artifact). `site/data/journal.json` is built, not edited |
| `data/zones.json` | Zone/dungeon map positions on the journal's Azeroth map |
| `template/journal/` | The empty journal a new player starts from |
| `.claude/skills/` | `setup`, `update`, `screenshots`, `website`, `backup`, `contribute` |
| `journal/JOURNAL.md` | The owner's language, character, choices and rules |
| `journal/characters/<slug>/` | `character.json`, refs, notes |
| `journal/companions/<slug>.json` | Other players met: TRP3 snapshot, class, guild, entries together |
| `journal/entries/<date>-<slug>/` | `entry.json`, `sources/`, `art/`, approved pictures |
| `journal/data/` | `screenshots.json` (used/skipped), `worldpvp.json` (World PvP log) |
| `journal/config/` | `journal.json` (artifact link, title, website), `local.json` (WoW folder, account, GitHub login; per machine) |

## Checkpoints (git)

Two separate histories:
- **Journal** (after every approved change to the journal):
  `git -C journal add -A && git -C journal commit -m "<what changed>"`. If the journal has an online
  backup (`git -C journal remote get-url backup` works), then `git -C journal push -q backup HEAD`; a failed
  push never blocks anything, say it in one line.
- **Kit** (only when the kit itself changed: scripts, add-on, docs, page):
  `git add -A && git commit -m "<what changed>"` in the kit folder. Check first that nothing personal is
  staged (rule 7).

To undo, find the commit with `git log --oneline` and restore; tell the user what will be undone and ask
first.
