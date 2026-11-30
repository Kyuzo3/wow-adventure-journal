# Content standard

## Languages

Every user-facing text is an object with an `en` key, always, plus a key for the user's language
(`journal/JOURNAL.md` → language) if it is not English: `{"en": "...", "<lang>": "..."}`. Existing
journals use `"tr"` (Turkish), and the page's language switch currently reads `en` and `tr`.
Proper names stay in English in both (zones, dungeons, bosses, items, NPCs, guilds, character names).
The second-language text is natural in that language, not a literal translation.

## Entry file: `journal/entries/<id>/entry.json`

The example below is made up (character "Aelwyn" does not exist); copy its shape, not its content.

```json
{
  "id": "2026-01-10-deadmines-first-run",
  "character": "aelwyn",
  "date": "2026-01-10",
  "level": 18,
  "rarity": "rare",
  "activity": "dungeon",
  "place": { "id": "deadmines", "zone": "Westfall", "name": "The Deadmines" },
  "title":     { "en": "Into the Dark Mines", "tr": "Karanlık Madenlere" },
  "flavor":    { "en": "One more pull, they said.", "tr": "Bir pull daha, dediler." },
  "situation": { "en": "Plain facts: what happened, out of character.", "tr": "..." },
  "story":     { "en": "First-person journal text in the character's voice.\n\nParagraphs split by blank lines.", "tr": "..." },
  "lore": {
    "en": "Background of the place.", "tr": "...",
    "level_range": "17-26", "bosses": ["Rhahk'Zor", "Mr. Smite", "Edwin VanCleef"]
  },
  "party": [
    { "name": "Aelwyn", "is_me": true, "class": "Hunter", "race": "Night Elf", "level": 18, "role": "dps" },
    { "name": "Exampla", "companion": "exampla-sample", "class": "Paladin", "race": "Human",
      "level": 19, "guild": "Example Guild", "role": "tank",
      "mood": { "en": "furious at the pet", "tr": "pete fena halde sinirli" } }
  ],
  "loot": [ { "name": "Cruel Barb", "quality": "rare", "url": "https://www.wowhead.com/..." } ],
  "sources": {
    "screenshots": [ { "file": "sources/01.png", "caption": { "en": "...", "tr": "..." } } ],
    "links": [ { "title": "Deadmines - Warcraft Wiki", "url": "https://warcraft.wiki.gg/wiki/Deadmines" } ]
  },
  "scenes": [
    { "image": "scenes/01.png", "place": { "id": "westfall", "zone": "Westfall", "name": "Westfall" },
      "caption": { "en": "...", "tr": "..." }, "sources": ["sources/01.png", "sources/02.png"],
      "prompt": "art/scene-01.txt" }
  ],
  "art": { "model": "ChatGPT Images (web, user's account)" },
  "published": { }
}
```

- `id`: date + short English slug, lowercase, hyphens. Same as the folder name.
- `date`: real-world date of the moment. Add `"time": "21:40"` if known.
- **An adventure can span days, levels and places** (a week of questing, a long war): add
  `"date_end": "2026-01-12"`, `"level_end": 21` and `"places": [{"id","zone","name"}, ...]` for the
  other zones. The page shows the date range, the level range and all place names. `date`/`level`/`place`
  stay the start values; the map pin stays at `place` (where it mainly happened). Group screenshots
  into `scenes` per place or day when that helps.
- `level`: the user's character level at that moment.
- `activity`: one of `dungeon`, `raid`, `battleground`, `quest`, `world-pvp`, `rp`, `exploration`,
  `milestone`, `profession`, `social`.
- `place.id`: key in `data/zones.json` (adds the map pin). Add the place there if missing.
- `party`: everyone who matters in the moment, the user's character first with `"is_me": true`.
  Empty fields are left out, never guessed. `companion` links to `journal/companions/<slug>.json`.
- `published`: filled by the publishing step (asset URLs). Don't edit by hand.
- `scenes`: one adventure can have **several generated pictures** (a long war across zones, a
  dungeon with several bosses). Each scene has its own picture, optional `place` (shown in the caption, not on the map),
  `caption`, and the list of `sources` (screenshot files from `sources.screenshots`) it was made
  from. The first scene is the cover. The page shows the scenes as a slideshow with thumbnails and
  each scene's own screenshots. Older entries with only `art.image` still work (one scene).
- **The map shows one pin per moment, at `place`**: for a moment that moved across zones, `place` is
  where it mainly happened (or started). Other places are only named in the text and in scene
  captions, never extra pins.
- Captions say what happens in the picture, never how it was made: no art style names (Warcraft splash art,
  Hearthstone, hand-painted), no tool names. The style lives only in the scene's `style` and `prompt`.
- Optional: `"hidden": true` hides an entry without deleting it.
- **Unfinished adventures**: `"draft": true` marks an adventure the player is still playing (a zone
  not finished yet). The player tells the story as it happens; Claude keeps adding screenshots, text and
  planned `scenes` to the same entry. A draft is never built, uploaded or published (`build.py` skips
  it); only the local test page (`site.py preview`) shows it, marked "Draft". Other sessions leave a
  draft alone unless the player asks for it by name. When the player says the adventure is finished,
  remove `draft`, show the whole thing for approval, then publish as usual.
- The page shows **all pictures of an adventure as one list**: the made pictures (`scenes`) and the
  screenshots together, in the top filmstrip and in the "Pictures" section, no split into "scenes"
  and "sources". Optional `pictures_order` (list of scene images and screenshot files) sets that
  order; without it, scenes come first. The owner's on-page reordering writes it.
- **Cover**: the first picture; or optional `cover` = one picture key (scene image or screenshot
  file): that picture is the cover; or a **split cover**: `cover` = 2 to 4 picture keys shown side by
  side, cut diagonally, in the picture order. Good for an
  adventure that moved through several places (one picture per place). The owner picks them on the
  page (★ in the picture editor); Claude sets it only when asked.
- **World PvP fights of an adventure**: `fights` = the fight ids (`journal/data/worldpvp.json`) the
  adventure was made of (match by time and place). Each fight card on the PvP tab then links to the
  adventure, and the adventure lists its fights. Its fight screenshots also go into `sources/`.
- `scenes[].redo` = `{reason, since}` marks a temporary picture to regenerate later. At the start of a
  session, list entries with `art.redo` and offer to redo them (uses the ChatGPT account's daily
  image allowance).

## Rarity (the colored accent on the entry)

| Rarity | Use for |
|---|---|
| `common` | Everyday questing, travel, small moments |
| `rare` | First clear of a dungeon, a fun group, a notable level (10, 20, ...), a good RP scene |
| `epic` | A hard-won boss, real drama, a raid night, a strong friendship moment |
| `legendary` | Once per journey: level 60, a first raid boss, an epic mount, a turning point in the character's story |

The user can override. Don't inflate: most entries are common or rare.

## Voice

- **Never invent events.** The story only tells what the user said and what the screenshots show.
  When the add-on keeps chat (`wowdata.py chat`), quote what people said word for word from it.
  No made-up actions, dialogue or details; if the user gave no story, keep it short and factual.
  Voice and wording may be in character, the facts may not be.
- **story**: first person, in the user's character's RP voice, from their TRP3 profile and
  `journal/characters/<slug>/notes.md`. 120 to 250 words. Turn the user's out-of-character drama into
  in-world narration with warmth and humor (a pet pulling extra mobs becomes a hungry beast the
  hunter can't control). Never mock real people; tease characters gently.
- **situation**: 1 to 3 plain sentences, out of character: what actually happened.
- **flavor**: one short line, like flavor text under the picture. Witty or poignant, under 90 characters.
- **title**: 2 to 5 words, like a chapter title.
- **Captions** (every scene and screenshot, `caption.en` / `caption.tr`) say what the picture cannot
  show: the words, the meaning, the why. Never describe what the eye already sees (who stands where,
  who points, who keeps their head down, the moonwell in the back).
  1. If someone said something in that moment, the caption is their words, word for word:
     `Kyuzo: "The friend of my enemy is my enemy."` Words come only from the user's own telling (the
     story) or the add-on's chat records (`wowdata.py chat`); never invented, never reworded into a
     quote. `caption.tr` uses the same words as the Turkish story gives them (the story's own
     translation of that line); a line found only in the chat records is translated faithfully.
  2. With no words on record, say what the moment means: `Kyuzo speaks against the pact: the Horde
     cannot be trusted.`, not `Kyuzo stands in the middle, pointing at the Horde druids.`
  3. Last resort, only when the records give neither words nor meaning: a plain line of what is going
     on (`Kyuzo and Thaelin prepare for war.`), still not the poses.
  4. One short line, about the people and what is at stake; no "in this picture", no camera talk.
- Other players appear by their RP name when their TRP3 profile has one, else their character name.

## Character file: `journal/characters/<slug>/character.json`

Made-up example:

```json
{
  "slug": "aelwyn", "name": "Aelwyn", "full_name": "Aelwyn Example", "trp3_key": "Aelwyn Example",
  "race": "Night Elf", "class": "Hunter", "faction": "Alliance", "ruleset": "?",
  "color": "#AAD372",
  "look": { "en": "Prompt-ready description of how the character looks in game right now." },
  "sheet": "sheet.png",
  "tagline": { "en": "...", "tr": "..." }
}
```
`color` is the class color. `profile` (+ `profile_saved`) is the character's own TRP3 snapshot from
`wowdata.py mine`; the page shows it from the "RP profile" button under the character's name and
from their name in a party. Refresh it whenever add-on data is newer. `notes.md` holds the RP voice
notes and anything the user tells about the character.

## Companion file: `journal/companions/<slug>.json`

```json
{
  "slug": "exampla-sample", "name": "Exampla", "trp3_key": "Exampla Sample",
  "class": "Paladin", "race": "Human", "guild": "Example Guild", "faction": "Alliance",
  "look": { "en": "Prompt-ready appearance, from screenshots + TRP3." },
  "profile": { "...": "TRP3 snapshot from wowdata.py" },
  "profile_saved": "2026-01-10T21:40",
  "entries": ["2026-01-10-deadmines-first-run"]
}
```
Each character tab has a **People met** section listing every companion from that character's
entries (searchable); clicking one opens their profile and the list of adventures together.
Companions' TRP3 profiles are shown on the shared page (they are public in game too).
Everyone else the journal knows (party members without a companion file, every player fought or
dueled in World PvP) also gets a profile on the page, built from the data: level, race, class, guild,
faction, the score with the owner, the fights and adventures shared, and an **Armory** link (official
Blizzard profile, from the in-game first + last name and `journal/config/journal.json` → `armory_region`,
which setup reads from the game's `WTF/Config.wtf`). Each World PvP fight also keeps the owner's level
then (`my_level`, from the add-on's login and level-up records).
So: every other player in an entry who has a TRP3 profile, was in the user's group, or matters to
the story gets a companion file and a `companion` link in `party`, and their `entries` list stays
up to date. No TRP3 profile → `"profile": null`; the page then says "no RP profile".
Show the profile as their own words, unedited; don't add your own judgments to it.
Guild names are written exactly as the game shows them (screenshots, companion files, add-on logs).

## Sources

Every entry lists the user's screenshots (always shown on the page, under the story) and the web pages
used for lore. No lore claim without a source link.

## Naming

On the page and to the user, a journal entry is an **adventure** (in the user's language too), not a
"moment".
