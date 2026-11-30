---
name: screenshots
description: Turn the user's batch of WoW Forever screenshots (taken while playing, maybe over several days) into journal moments. Use when the user says things like "I have new adventures, let's update the journal", "look at my screenshots", "I played this weekend", "there are new screenshots", "process the screenshots" (or the same in their language, e.g. "yeni maceralarım var, günlüğü güncelleyelim", "ekran görüntülerine bak", "hafta sonu oynadım"), or asks what is new in the Screenshots folder. Also offer it at the start of a session if `py -I scripts/shots.py new` lists new groups.
---

# Screenshots → moments

The user plays first and talks later. They press Print Screen in game; files land in
`<wow_dir>/Screenshots` as `WoWScrnShot_MMDDYY_HHMMSS.jpg` (local time in the name). Later they ask you
to turn them into journal moments. Talk in the user's language (`journal/JOURNAL.md` → language),
plainly, short. The WoW folder is read-only: `shots.py` only copies from it.

## 1. Find what's new

```
py -I scripts/shots.py new            # groups of new screenshots; a gap of 30+ min starts a new group
```
`journal/data/screenshots.json` remembers every file already used or skipped, so old ones never come
back. If nothing is new, say so in one line and stop.

## 2. Look at every group

For each group: `py -I scripts/shots.py sheet <n>` makes a contact sheet PNG (numbered, with times);
Read it. Then Read the single screenshots that matter at full size (names, guild tags, chat bubbles,
zone, party frames are small). Note per screenshot: time, zone/place, who is visible (names, guilds,
classes, red = Horde), what is happening. Time gaps are only a hint: one play session can hold
several moments, and one moment (a long war, a raid night) can span several groups or days.

**Who took each picture.** The game names every file `WoWScrnShot_<date>_<time>` and add-ons can't
change that, so `shots.py new` matches each file to the add-on's `shot` records: every file shows
`"by": "you"` (taken by hand: adventure material) or `"by": "addon"` with `why` (kill, death, boss,
bg-end, duel, loot) and `target`. Open-world PvP pictures the add-on took (kill, honor-kill, death
outside instances) are left out of the groups and listed under `world_pvp_auto`: they belong to the
World PvP tab (`scripts/pvplog.py` copies them into `journal/pvp/shots/` as
`<date>_<time>_world-pvp_<why>_<who>.jpg`), never to an adventure. Add-on boss / battleground / duel /
loot pictures stay in the groups: they are adventure material.

**Big battles:** run `py -I scripts/combatlog.py --keep` first (reads the game's combat log files while they
still exist), then `py -I scripts/combatlog.py notable "<from>" "<to>"` for the enemy players who stood out
and rivals seen on many nights. They are drawn as themselves (Armory) in the battle's pictures.

**Adventure Journal Chronicle add-on log** (if installed): `py -I scripts/wowdata.py chronicle "<first shot time>"
"<last shot time>"` lists what the game recorded then: group joins/leaves, dungeons, boss kills,
battlegrounds with the scoreboard, PvP fights, kills, duels, epic loot, and a `shot` record for every
screenshot (same clock as the file name) with the target, the group and the players around. Use it to
spell names exactly (`whois "Name"`), to see who was in the group, and to tell moments that have no
screenshot (e.g. a PvP fight with no picture). Never invent facts: `party_kill` is proof of a fight;
`you_targeted` / `targeting_you` are hints (it may have been a mob fight with that player targeted),
so confirm with the user unless the same record has `kills`, `hk` or `died`; `honor_message` and
`nearby` only mean the player was close. Data is saved on /reload or logout.

## 3. Propose moments, ask once

Show the user ONE short list in their language, a proposal, for example:

> 1. **Jan 10, 21:35 – 22:20 · Westfall** (shots 1–4): looks like a Deadmines run.
> 2. **Jan 11, 20:10 · Stormwind** (shot 5): a big Alliance group in the Trade District.
> 3. Shot 6: just scenery, skip it?

Send the contact sheet(s) with SendUserFile so they can see what you mean. Then ask in one message:
which ones to merge/split/skip, and **what happened** in each (one line each is enough). Never invent
the story: write only what they tell you and what the screenshots show (docs/STANDARD.md).
If a screenshot already belongs to an existing entry (same time and place), say so and offer to add
it to that entry instead of making a new one.

## 4. Build each moment

For each confirmed moment, follow `docs/WORKFLOW.md` A from step 3 onward:
- `py -I scripts/shots.py import <entry-id> <file> ...` copies the screenshots into
  `journal/entries/<id>/sources/` (01, 02, … in time order) and marks them used. The entry date/time
  is the first screenshot's time (a screenshot after midnight from the same session belongs to the
  evening before; ask if unsure).
- Several pictures in one moment → `scenes` (docs/STANDARD.md), each with its own `sources`.
- Images: ChatGPT Images in the app's browser pane (picture bridge; Chrome where there is no pane), one at a time (docs/ART_STYLE.md); stop at the daily
  limit and continue the rest another day (mark `scenes[].redo` or leave the moment without a picture).
- Show text + images, get approval, publish (docs/PUBLISHING.md), commit.

`py -I scripts/shots.py skip <file> ... --why "scenery"` for what the user doesn't want.

## 5. Finish

One line per moment created (title, date, link `<artifact>#<entry-id>`), plus anything left for later
(e.g. images to make after the daily image limit resets). Commit `journal/data/screenshots.json` with
the entries: `git -C journal add -A && git -C journal commit -m "..."`.
