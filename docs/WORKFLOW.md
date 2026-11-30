# Workflow

## A. New moment

The user sends one or more screenshots and a few lines of context, for example:
"Back in Gnomeregan, the hunter's pet keeps pulling mobs, the warrior and the priest are furious, the mage can't keep up."

1. **Character.** Which of the user's characters is this? Read `journal/characters/*/character.json`.
   The screenshot's player frame usually shows it; if not certain, ask. A character with no folder yet →
   create one (see `docs/STANDARD.md` → Character file) and ask the user for what's missing.

2. **Entry folder.** `journal/entries/<YYYY-MM-DD>-<short-english-slug>/` with `sources/`.
   - Screenshots from the WoW Screenshots folder: `py -I scripts/shots.py import <entry-id> <file>...`
     (copies them, numbers them, marks them used). For a batch, see the `screenshots` skill.
   - Images pasted in chat may not exist as files. Ask the user to drop them into `journal/inbox/`, or
     take them from the WoW screenshot folder (`<wow_dir>/Screenshots`, newest first, match by time)
     if available.
   - Copy (don't move) from the WoW folder; move from `journal/inbox/`. Name them `01.png`, `02.png`, ...

3. **Read the screenshots.** Note per person: name, class (frame color/icon), level, guild (nameplate),
   role, visible gear, and where everyone is. Note zone (minimap text), time of day, what's happening.
   Write down only what you can see; mark guesses as guesses and ask about the important ones.

4. **Add-on data.** `py -I scripts/wowdata.py status` first.
   - If `available: false` (another machine), skip and rely on screenshots + the user.
   - If the files were last written well before the screenshot time, ask the user to `/reload` in game
     (add-on data is saved only on /reload or logout), then read again.
   - `py -I scripts/wowdata.py chronicle "<from>" "<to>"` → the Adventure Journal Chronicle add-on's log for the
     moment's time (group, BG scoreboard, PvP fights, bosses, who was around each screenshot);
     `whois "Name"` → exact spelling, class, level, guild. Only `party_kill` proves a fight;
     `you_targeted` / `targeting_you` are hints to confirm with the user.
   - `py -I scripts/wowdata.py chat "<from>" "<to>"` → what people said around the moment (unless the
     player turned it off: `/ac chat off`). Quote it word for word in the story; never invent lines.
   - `py -I scripts/wowdata.py mine` → the user's own RP profile (voice, appearance, history).
   - `py -I scripts/wowdata.py player "Name1" "Name2"` → party members' TRP3 profiles.
     Save each into `journal/companions/<slug>.json` (create or update, add this entry's id to `entries`).
   - Read **every** name plate in every screenshot (zoom in; crowds have many small names) and look
     each one up: `player "First"` matches first names, `search "Lastname"` finds the rest (e.g. a
     profile filed under a title or surname). Everyone found in TRP3 becomes a companion and joins
     `party` (no invented mood).
   - Players in the user's own group (party frames, damage meter, a group photo, or named by the user)
     become companions too even without a TRP3 profile: `"profile": null`, class / race / guild only
     from what is readable or what the user says. Strangers in a crowd without a profile are not added.

5. **Research.** For the dungeon/BG/zone: lore background, level range, notable bosses, location.
   Prefer warcraft.wiki.gg and wowhead.com (WoW Forever pages where they exist). Keep the links.
   Use the place's id from `data/zones.json` (add one if missing, with a map position).

6. **Write `entry.json`** following `docs/STANDARD.md`: facts (situation), the story in the character's
   voice, flavor quote, lore, party with moods, rarity, English plus the user's language.
   Captions of every picture: the words said in that moment when the story or chat records hold them,
   else what the moment means; never what the picture already shows (`docs/STANDARD.md` → Captions).

7. **Illustration(s).** One moment can need several scenes (different places or phases); ask the
   user which screenshots belong to which scene when it isn't obvious. The entry's `place` (its one
   map pin) is where the moment mainly happened. For each scene, follow `docs/ART_STYLE.md`: propose a
   style (default C, Warcraft splash art; A Hearthstone; B hand-painted) and let the user pick,
   research the place's real monsters and NPCs, write `art/prompt-<n>.txt`, generate a 16:9 scene in
   ChatGPT Images in the app's browser pane (picture bridge; the user's Chrome where there is no pane) with the character's in-game picture, the party screenshot and
   the style image, and bring it here to `art/chatgpt-<n>-<style>.png` (docs/ART_STYLE.md "Running it"; never a save window). If ChatGPT
   can't be used (not signed in, daily limit), publish without the picture (`scenes[].redo`) and tell the user.

8. **Show for approval.** Send the user the image (SendUserFile) and the text summary (title, flavor,
   party, story) in the user's language (`journal/JOURNAL.md` → language). Apply corrections,
   regenerate (`scene-v2.jpg`, ...). Keep drafts in `art/`.

9. **Publish.** On approval: copy each chosen draft to `scene-N.png` in the entry folder and list it in `scenes` (with its `prompt`), then follow `docs/PUBLISHING.md`.

10. **Checkpoint.** `git -C journal add -A && git -C journal commit -m "Entry: <title>"`. Tell the
    user the link is updated.

## B. Edit an existing entry

Edit `entry.json` (or regenerate art), show the user, publish, commit. Never delete an entry without
the user's explicit yes; prefer `"hidden": true`.

## C. New character

Create `journal/characters/<slug>/character.json`, fill from `wowdata.py mine` + the user's
screenshot, then make a canonical character sheet (`docs/ART_STYLE.md` → Character sheets) and get it
approved before the first entry for that character.
