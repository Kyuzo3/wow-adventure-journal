# Publishing the journal

The journal page is a claude.ai Artifact: `site/index.html` + `site/data/journal.json` (published as
the file `data/journal.json`). Images are uploaded to the artifact's own image store (assets) and the
page refers to them by URL. The artifact URL is in `journal/config/journal.json` → `artifact_url`.
If it is empty, this is the journal's first publish: see "First publish" below.

## Every publish

0. World PvP first: `py -I scripts/pvplog.py` (reads the add-on's saved file), then
   `py -I scripts/combatlog.py` (per-ability totals from the game's combat log files; it deletes the
   finished files, so run it only if the user said yes to that in `journal/JOURNAL.md`; on a new client
   format check `--probe` first), upload each `to_upload` web copy as an asset (one `file_path` per
   call) and `py -I scripts/pvplog.py record <file> <url>`.
1. `py -I scripts/build.py` → makes web-sized JPEG copies (`<folder>/web/*.jpg`), writes
   `site/data/journal.json`, and prints `to_upload`: images that have no URL yet.
2. For each item in `to_upload`, upload the `upload` file with the Artifact tool:
   `publish` with `url` = the artifact URL, `asset: true`, `file_paths` = the files (up to 25 per call).
   If it refuses files as "hard links" (some sync tools make them), upload each one with `file_path`,
   one per call. The result gives each file's `url`. Record it:
   `py -I scripts/build.py record <owner> <key> <url>` (owner and key exactly as `to_upload` printed them;
   the URL looks like `/_blob/<id>`. Git Bash mangles it, the script repairs that, PowerShell doesn't).
3. `py -I scripts/build.py` again → `to_upload` must be empty.
4. Publish the page: Artifact `publish` with `file_path` = `site/index.html`,
   `files` = `{"data/journal.json": "site/data/journal.json", "img/azeroth-classic.jpg": "site/img/azeroth-classic.jpg"}`, and `url` = the artifact URL
   (from a session that didn't publish it before, `read` the artifact first). Don't pass `icon`
   or `capabilities` on updates (the page keeps them).
5. Tidy the WoW Screenshots folder, only if the user said yes to it (recorded in `journal/JOURNAL.md`):
   `py -I scripts/shots.py tidy` deletes the originals of screenshots the journal now holds identical
   copies of (they live in one place, the journal). Never other files.
6. The website, if the player has one (`docs/WEBSITE.md`): `py -I scripts/site.py publish`. Without a
   website it prints `{"website": "not set up"}`: skip silently. It uploads the same page with the same
   pictures to GitHub Pages; if it fails, the artifact is still published: tell the user in one line.
7. Commit the journal's own history:
   `git -C journal add -A && git -C journal commit -m "Publish: <what changed>"`.
   Changes to the kit itself (scripts, docs, page, add-on) are committed in the kit folder.

## World PvP tab

The page has two views per character: Adventures and **World PvP** (`#pvp-<slug>`). Its data is
`journal/data/worldpvp.json` (committed, kept forever), made from the Adventure Journal Chronicle add-on's
saved file by `py -I scripts/pvplog.py` (after the user /reloads or logs out); `build.py` copies it
into journal.json as `worldpvp`. To refresh only the PvP tab while unfinished adventure drafts sit in
`journal/entries/` (another session may be writing them): read the live `data/journal.json` from the
artifact, replace just its `worldpvp` key (`py -I scripts/pvp_publish_data.py <live json> <out json>`),
and publish that file with the page. Fight screenshots: `pvplog.py` copies them into
`journal/pvp/shots/` and prints `to_upload`; upload each web copy as an asset (one `file_path` per
call), then `py -I scripts/pvplog.py record <file> <url>`.
Never publish draft adventures the user has not approved. Entries with `"draft": true` (still being
played) are skipped by `build.py` automatically; never remove that flag to publish unless the player
says the adventure is finished.

## Page capabilities and page edits

The page is published with `capabilities: {"assets": {}, "db": {"rules": [{"path": "edits", "read": "view", "write": "admin"}]}, "user": {}}`.
Omit `capabilities` on ordinary republishes (they carry forward). Editors and the owner see an
"Edit order and captions" button under an adventure's sources; saves go to the database collection
`edits` and are shown to every viewer at once. Copy them into the journal with `scripts/apply_edits.py`
(see CLAUDE.md, start of a session) so the journal folder stays the source of truth.

## The map

`site/img/azeroth-classic.jpg` is the official classic world map (game files, patch 1.1.0; copy from
https://warcraft.wiki.gg/wiki/File:WorldMap-World-old.jpg, copyright Blizzard Entertainment, used for
this personal non-commercial fan journal). Pins use `data/zones.json` x/y in its 1002x668 pixels.

## Sharing

New artifacts are private. The user shares the link from the page's **Share** menu on claude.ai
(choose a public link so friends without access can open it). Claude can't change sharing.
Each entry has its own link: `<artifact URL>#<entry-id>`; a character tab: `#c-<slug>`.

## First publish, another Claude account or a lost artifact

The artifact belongs to the claude.ai account that created it. From another account:
- **Best:** the original account gives the new one edit access from the Share menu; then keep
  publishing to the same URL (same link for friends).
- **Otherwise (and for a new journal's first publish):** run `py -I scripts/build.py reset-published`,
  publish `site/index.html` without `url` (new artifact; pass the capabilities above and
  `icon: "book"`), upload all images (steps 1 to 3), publish the page to the new URL, and write the
  new URL into `journal/config/journal.json` → `artifact_url`. For a replaced artifact the old link
  stops updating; tell the user.

Everything needed for this lives in the kit and the journal folder, so nothing is lost when the
artifact is.
