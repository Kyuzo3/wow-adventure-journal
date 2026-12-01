# Art style

## Current method: ChatGPT Images, three styles to choose from

This replaces everything below it where they conflict. Pictures are made in **ChatGPT Images**
(chatgpt.com, the user's own ChatGPT account), in the Claude desktop app's **own browser pane**
through the picture bridge ("Running it" below), so the user's Chrome stays free. Where there is no
pane (the terminal, another app) or the user picked it, the older way runs in the user's Chrome
through the Claude in Chrome extension. For every scene, Claude proposes a style and the user decides. **Default: C, Warcraft
splash art.**

| Style | Use for | Style sentence (last words of the prompt) | 3rd attached image |
|---|---|---|---|
| **C. Warcraft splash art** (default) | battles, epic and serious moments | "use the signature world of warcraft splash art style, painted like the third attached image: take only its painting style, not its character or layout." (the first part verbatim) | `journal/style/style-c.*` if the journal has one (style only, never its outfit, face or weapon); else no image: end with "use the signature world of warcraft splash art style" and describe it in words (bold, painterly Blizzard key art, warm light against cold light, characters close to the camera) |
| **A. Hearthstone** | funny, light moments | "Paint it in the style of Hearthstone card art: bold, vivid, painterly Blizzard fantasy illustration with rich color and strong lighting." | none |
| **B. Hand-painted** | calm, warm, storybook moments | "Paint it exactly like the third attached image: a traditional hand-painted fantasy illustration, as if painted with real brushes, with visible soft brush strokes, painterly textured edges, gentle color blending and a hand-crafted, storybook feel. It must look painted by hand, not a glossy digital render. Take only the painting style from the third image, not its character, setting or composition." | `journal/style/style-b.*` if the journal has one: an approved hand-painted picture of its own (style only, never its people or layout); else no image: drop "exactly like the third attached image" and "Take only..." and keep the rest of the sentence. (`docs/style/reference-dwarf.webp` is a realistic-painting example, not hand-painted: never use it for B.) |

The "Use for" column is only a starting suggestion; the user picks.

**Each journal's own references and lessons.** A journal may keep its own style references and
approved example pictures in `journal/style/`, and its own lessons (what worked, what failed, look
rules for its characters) in `journal/notes/art-lessons.md`. Read both before writing a prompt and
copy the shape of approved prompts.

What failed, so don't repeat it: the style C phrase without a style image can come out cartoonish;
a "photorealistic film still" block looked flat and plastic; style B without "hand-painted, visible
brush strokes" looked like a glossy render.

### Everyone looks like themselves (hard rule)

Other players will open the journal and look for their own characters, so every recognizable
person must look exactly as in game; the same goes for NPCs and bosses.
- **Players, Armory first:** for each party member or known companion in the scene, open their
  official Armory page (`https://worldofwarcraft.blizzard.com/en-gb/forever/<region>/armory/character/<first>-<last>`,
  region from `journal/config/journal.json` → `armory_region`). The page holds a whole-body picture,
  `https://render.worldofwarcraft.com/forever-<region>/character/.../<id>-main-raw.png`: get it with
  `py -I scripts/armory.py ref <slug>` (a trimmed copy in a temporary folder, never kept in the journal),
  attach it and write "draw <Name> exactly like attached image N" plus a precise description (race, sex,
  hair, beard, armor colors, weapon). When the pictures are done, `py -I scripts/armory.py clean`.
- **The player's own character too:** their Armory picture (`py -I scripts/armory.py ref <slug> "First Last"`),
  never an old character-select or login screenshot (gear changes). Pick the form per scene from the
  records and the user: a druid resurrecting or healing is in their normal form (Armory); in a fight,
  the form the combat log shows (Rake, Claw, Ravage, Ferocious Bite = cat; Maul, Swipe = bear) from
  `journal/characters/<slug>/refs/*-cat.*` / `*-bear.*`; a caster-form fighter as in the Armory.
- **Screenshot instead of Armory** when that adventure's screenshots show them looking different: a toy
  or costume transformation (furbolg, skeleton...), a druid form, other gear at the time. Then crop the
  clearest screenshot into `journal/companions/refs/<slug>.png` and use that for this adventure.
  No Armory page (a deleted or renamed character)? Use the clearest screenshot crop.
- **Key enemies as themselves:** in a battle, the enemy players who stood out (`py -I scripts/combatlog.py notable "<from>" "<to>"`:
  most damage, healing, killing blows, took the most and lived) and rivals seen on many nights are drawn from
  their Armory picture too, doing what they did (the healer healing, the killer in front). Other Horde fighters
  may be anonymous.
- **Story people in the pictures:** everyone named in the story appears in the adventure's pictures;
  the main characters of the story in several of them, not just one. Dungeon groups are always drawn.
- **Only people who were really in that moment:** the party of an adventure is everyone in the whole
  adventure; a scene shows only those the records or the user place in it. When unsure, ask; never add a
  recurring face just because they fit. Healers are drawn healing.
- **Anatomy fixes name the side:** "the dwarf has two left arms and one right arm: remove the extra LEFT
  arm and keep his right arm". Without the side, ChatGPT may remove the wrong one.
- **Hammers are T-shaped:** the head lies crosswise and the handle goes into the middle of the head at
  a right angle (90 degrees), like a real sledgehammer. Never a head in line with the handle (a cap on
  a stick) and never a barrel or mallet. Never write "barrel-headed" or "barrel-shaped head": ChatGPT
  draws a barrel. Write "a war hammer: a long straight handle entering the middle of a compact block
  head at a right angle, T-shaped" in every prompt with a hammer (also one hanging at a belt), and
  check the joint before showing the picture.
- **NPCs and bosses:** look up their real in-game appearance (warcraft.wiki.gg model images) and
  attach/describe it. Never a generic "white-haired priestess".
- **No invented people:** everyone drawn is someone the add-on log puts in that moment (the group and
  `nearby` on the screenshot closest in time), drawn from their Armory picture. Attach numbered sheets
  of the Armory pictures ("N Name" under each) and say "every person is one of the numbered people,
  each exactly once, no others". Only when the records give fewer people than the scene needs may
  the user allow anonymous fillers.
- **Check every result before showing it:** each person matches their reference, bodies are whole
  and natural (no twisted necks, missing torsos, extra limbs), sexes and beards right. If not, fix
  it in the same chat or redo it.
- **One picture at a time:** show it, wait for the user's OK or correction, then the next.
- **Faces are not required:** choose the camera the scene needs: from behind, from the side, in
  profile, from far away. Often the best shots are from behind or the side. Never write poses that
  make people face the camera; asking for a face makes ChatGPT twist bodies (back turned but face to
  the viewer). Write each pose as a real action in the scene's direction.
- **Named people face the fight, not us:** when a specific person is added (an Armory or screenshot
  reference), ChatGPT tends to turn them toward the viewer to show the face, even with their back to the
  enemy. Always write, for each named person: which way the enemy is ("the Horde, up the hill to the upper
  right"), that they face it, and that they are seen from behind or the side, "like <an existing figure in
  the picture that is drawn right>", plus "nobody looks at the viewer; recognize them by armor, beard and
  colors". Check the result for anyone looking at nobody or at us and fix it in the same chat.
- **Each person does what their class does in that fight:** a shaman throws lightning or fire unless the user
  says they healed; a priest heals only if they were the healer. Take the class and role from the add-on log
  and the user, never guess a healer.
- **Only what the user described:** draw the moment as the user told it. Don't add your own gags or
  extra actions (someone laughing, someone flying through the air); ChatGPT exaggerates every extra
  instruction.

### Boss scenes

Every dungeon or raid adventure gets at least one boss scene: the memorable boss(es) as they look in
game, doing what the fight is known for (Scarlet Monastery Cathedral: High Inquisitor Whitemane
raising Scarlet Commander Mograine while Scarlet soldiers pour in), with the party fighting them. It
gives the "I was there and met <boss>" feeling. Research the fight on warcraft.wiki.gg first.

### Writing the scene prompt

1. **Research first.** Read the place's and enemies' pages (warcraft.wiki.gg) and describe the real
   monsters of that place by their look (e.g. Gnomeregan: troggs and leper gnomes). Never generic
   "monsters". Named NPCs by their real name.
2. **Images, in this order, and say which is which:** 1) the user's character in game
   (`journal/characters/<slug>/refs/*-front.webp`), 2) the party screenshot of the moment, 3) the
   style image if the style needs one. Tell it to leave out name labels and stray pets.
3. **Everyone in words too:** each person's race, class, hair, beard, outfit colors and weapon,
   exactly as in game, including transformations (a druid in bear or cat form). Fixed traits of the
   user's character (from `look.en` and `journal/notes/art-lessons.md`): say them every time.
4. **The moment:** place, what happens, who does what, from what the user said. The user's
   character doing their real role (a healer heals, a tank holds the enemies).
5. **A pose and feeling for each person**, all different; never let a group share one pose.
6. For crowded or tricky scenes, the exact number of figures and "each appears once".
7. Describe what you want, not what you don't ("an empty street", not "no cars"); the one exception
   that works is the closing line "The picture shows only the scene, with no written names or labels."
8. Start the prompt with "Create a wide landscape image (16:9) of ..." and end with the style sentence.

### Running it

- One new ChatGPT chat per picture (open chatgpt.com fresh); one picture at a time, shown
  to the user before the next.

**In the app's browser pane (main way).** The pane has no file upload tool and its downloads open a
save window, and its page may not call this computer in the background; but it may navigate here and
send a form. `scripts/capture/bridge.py` (read its header) does both, with no screenshots, no
clipboard and no save window. The user signs in to ChatGPT in the pane once, themselves.
1. Start it: `preview_start` with name `picture-bridge` (it opens a tab on 127.0.0.1:8781: close that
   tab). `py -I scripts/capture/bridge.py clear`, then `py -I scripts/capture/bridge.py put <refs...>`
   (big pictures are turned into JPEG; one trip carries about 1.4 MB).
2. References to ChatGPT, one trip per file or a few small ones: in the ChatGPT tab `navigate` to
   `http://127.0.0.1:8781/give?n=<name>[,<name>]&back=<the chat's URL or https://chatgpt.com/>`; it
   comes back on its own. Then keep what came with this page script (run after every trip):
   `const h=location.hash;if(h.startsWith('#ajrefs=')){sessionStorage.ajrefs=(sessionStorage.ajrefs?sessionStorage.ajrefs+'|':'')+decodeURIComponent(h.slice(8));history.replaceState(null,'',location.pathname+location.search)}`
   After the last trip, attach them all at once (anything typed before is lost by the trips):
   `const dt=new DataTransfer(),names=[];for(const p of (sessionStorage.ajrefs||'').split('|').filter(Boolean)){const i=p.indexOf(':'),n=p.slice(0,i),b=atob(p.slice(i+1)),u=new Uint8Array(b.length);for(let k=0;k<b.length;k++)u[k]=b.charCodeAt(k);const e=n.split('.').pop().toLowerCase();dt.items.add(new File([u],n,{type:e==='jpg'?'image/jpeg':'image/'+e}));names.push(n)}const inp=[...document.querySelectorAll('input[type=file]')].find(x=>x.accept==='image/*');inp.files=dt.files;inp.dispatchEvent(new Event('change',{bubbles:true}));delete sessionStorage.ajrefs;names`
   Check with `find "Remove"` that each file shows in the message box, in the order you attached.
3. Type the prompt into the "Ask ChatGPT" box, press Enter, wait (about 1 to 3 minutes); read the
   page with `javascript_tool` (count of `img` with naturalWidth > 1000), never a screenshot.
4. Bring the finished picture here, full size, with this page script (`NAME` = the file name without
   extension); the page goes to the bridge and comes back to the chat:
   `const ims=[...document.images].filter(i=>i.naturalWidth>1000);const im=ims[ims.length-1];let b;try{b=await (await fetch(im.src)).blob()}catch(e){}if(!b||!b.type.startsWith('image/')){const c=document.createElement('canvas');c.width=im.naturalWidth;c.height=im.naturalHeight;c.getContext('2d').drawImage(im,0,0);b=await new Promise(r=>c.toBlob(r,'image/png'))}const d=await new Promise(r=>{const f=new FileReader();f.onload=()=>r(f.result);f.readAsDataURL(b)});const ext={'image/png':'png','image/jpeg':'jpg','image/webp':'webp'}[b.type]||'png';const f=document.createElement('form');f.method='POST';f.action='http://127.0.0.1:8781/in';f.enctype='multipart/form-data';for(const[k,v]of[['name','NAME.'+ext],['back',location.href],['data',d]]){const t=document.createElement('textarea');t.name=k;t.value=v;f.appendChild(t)}document.body.appendChild(f);setTimeout(()=>f.submit(),50);[im.naturalWidth,im.naturalHeight,b.type,b.size]`
   The file lands in `%TEMP%/AdventureJournal/bridge/in/`; copy it into the entry's `art/` and look
   at it there (Read the file). This is ChatGPT's own full-size original, no stitching.
5. Stop the bridge (`preview_stop`) when the pictures are done.

**In the user's Chrome (older way).**
- Upload with the "Attach photos or videos" file input, paste the prompt, press Enter, wait for the
  img with alt "Generated image" (about 1 to 2 minutes).
- Capture at **full quality** without a download window (a single viewport-sized capture loses
  detail). Overlay the image at 1 CSS px per image px (bigger if the window is small) and capture it
  in overlapping viewport-sized tiles with `zoom` + `save_to_disk`, moving the image between tiles;
  then stitch the tiles into a 1672x941 PNG on this machine with `scripts/capture/stitch.ps1`. Check
  a seam before using it. Zoom regions are in the screenshot's coordinate frame (it can be smaller than
  CSS pixels): convert 900x520 CSS tiles into that frame. Run the stitch script in the PowerShell tool's
  own shell (`& .\scripts\capture\stitch.ps1 -X 0,772 ...`), not through `powershell -File` or Bash:
  those turn the -X/-Y/-Tiles lists into one string and the tiles land wrong. Delete the tiles only
  after checking the stitched picture. A direct `fetch` of the file URL fails (404), and the download button opens
  a save window: never use it.
  Save drafts as `art/chatgpt-<n>-<style>.png`, the full-quality copy as `art/hq-scene-<n>.png`.
- The web copy is JPEG quality 93 (`scripts/build.py`).
- Fixes go in the **same chat** ("keep everything else the same, only ..."), not from scratch.
- **Retouching an approved picture** (someone missing or drawn wrong, a body error): new chat; attach the
  approved picture first, then the references (Armory pictures). Say "edit the first image, keep it exactly
  the same" and list only the people or parts to change, each with its place and size in the picture. Save the
  result next to the old one as `scene-N-v2.png` (the old file is never overwritten), point `scenes[].image` at
  it, keep the old name in `scenes[].previous` and write what changed in `scenes[].retouch`. Show old and new
  side by side and say exactly what changed.
- ChatGPT accounts have a daily image allowance. At the limit, stop and tell the user; no paid
  upgrade or API without the user's yes.
- Approved picture → `scene-N.png` in the entry, listed in `scenes` with its `prompt`, then publish.

## Older notes

**The house style reference is `docs/style/reference-01.webp`.** Every illustration is a **wide
16:9 scene** made for a desktop monitor, never card-shaped. When talking to the user, call them
pictures or scenes, not cards.

Every illustration must look like it belongs to the same set, and every character must look the
same from scene to scene: same style block, same style reference, character reference images, and
the fixed look descriptions.

## What the reference image does well (learn this, don't copy the picture)

1. **It tells a moment.** The people are *doing something* that explains the situation (in it: two
   friends planning a battle over a war map). Nobody looks at the camera, nobody stands in a line.
2. **Everyone around them belongs to the same moment**, busy with their own part of it, so the
   viewer understands the situation from the crowd alone.
3. **Cinematic camera:** close and low, inside the action, framed by out-of-focus foreground
   figures and objects; shallow depth of field; layers of people receding into haze.
4. **Props that carry the story** (map with red arrows, banners, tents, lanterns, tankards).
5. **Light:** warm firelight/lantern light on faces against a cold moonlit purple-blue world, glowing
   eyes, strong contrast.
6. **Rendering:** highly detailed, semi-realistic digital painting; real textures (feathers, worn
   leather, metal, skin), believable faces, painterly but not cartoon.

**Copy only 5 and 6 from the image itself.** For 1-4, invent a *new* composition that fits the new
moment. A picture that re-stages the reference almost exactly gets rejected: the user wants the
*method*, not the same picture.

## Fixed style block (older Gemini method, superseded by the styles above)

Words like "digital painting", "World of Warcraft artwork", "heroic proportions", "glowing magic"
made Gemini fall back to the stylized Warcraft/Hearthstone illustration look. This block asked for a
**photorealistic movie still** instead. It was later found to look flat and plastic (see "What
failed" above); kept here for reference only.

```
STYLE: Photorealistic cinematic film still, like a frame from a big-budget live-action fantasy
movie, matching the look of the style reference image (the last attached image): realistic human
anatomy and proportions, realistic faces with skin pores, individual hair strands, real worn leather,
cloth and steel, volumetric light and smoke, warm firelight against cold blue-purple moonlight, shallow
depth of field with bokeh, subtle film grain, dark and moody. Absolutely NOT an illustration, NOT
stylized, NOT cartoon, NOT comic, NOT game art, NOT painterly, no exaggerated proportions, no outlines.
Take only the look from the style reference, not its composition, people or props. 16:9, no text,
no logos, no user interface, no frame.
```

The page draws the title, date and other details itself; the image is only the painting.

## Prompt template (older Gemini method; `journal/entries/<id>/art/prompt.txt`, sent as one line)

```
Create a cinematic 16:9 illustration of a moment from World of Warcraft.
<STYLE block>
REFERENCES: Image 1 is <Name> in game: use it only for his face, hair, skin, outfit colors and
weapon. The last image is the style reference (style only).
THE MOMENT: <where, what is happening and why, from the user's words>
ACTION (candid, nobody looks at the camera, nobody poses):
- <Name>: <look.en>. <a concrete action and expression that fits the moment>
- <Companion>: <look.en>. <action>
- <the crowd: several groups, each busy with a specific part of the moment>
- <props that tell the story>
CAMERA: <a NEW composition for this moment: angle, distance, foreground framing, depth>
MOOD: <tone>
```

- Images: the user's character reference first, a companion's reference if any, the style
  reference **last**. Don't upload the moment's screenshots: they make Gemini line people up.
  Read them yourself and describe the place and crowd in words.
- The depicted action may be staging that fits what the user said happened; the written story
  may not invent events.
- Describe each person's look the same way every time (copy `look.en`).
- Keep the user's character the focal point unless the moment is about someone else.

## Character sheets

Each of the user's characters gets one canonical reference picture,
`journal/characters/<slug>/sheet.jpg`: a full-body front three-quarter view, neutral pose, plain
softly lit background, same style (this one may be portrait 3:4, it is a reference, not a journal
scene; the page shows it as a small round portrait). Generate it from the user's in-game screenshot
+ TRP3 appearance, get the user's approval, then never change it unless the character's look changes
in game (new armor set → new sheet, note the date). Companions met often get a sheet too
(`journal/companions/<slug>.jpg`).

## Alternative: Gemini in the user's Chrome (older method)

The Gemini **API** free tier gives 0 images (see `docs/SETUP.md`), so this route used the Gemini
web app with the user's own Google account, in the user's **Chrome** through the Claude in Chrome
extension (`mcp__claude-in-chrome__*` tools), only with the user's yes. (The Claude app's built-in
browser pane can generate, but it cannot upload reference images, so it's not used.)

1. `tabs_context_mcp` (createIfEmpty) → use only the tab Claude's own group gets; never touch the
   user's other tabs. `navigate` it to `https://gemini.google.com/app` (a new chat each time).
2. Upload references: click **"Upload & tools"**, then `find` "file input element" and use
   `file_upload` with absolute paths (character sheet first, then the screenshot). `.webp`, `.png`,
   `.jpg` all upload.
   **Before uploading, switch on the image tool** (this is what makes it work; plain chat mode errors):
   "Upload & tools" → **"Create image"**, then the **aspect ratio** button under the prompt → **16:9**.
   The upload button then becomes the "+" at the left of the prompt box.
3. Click the prompt box, type the prompt as ONE line (a newline sends it early), press Enter.
   Wait ~30 s; the result is 1376×768.
4. Check the result with a small `javascript_exec` that reads only `model-response` elements
   (text of the last answer, sizes of its images). **Never `get_page_text` / `read_page` the whole
   Gemini page:** its sidebar lists the user's private chats. Screenshots only of the Gemini answer area.
5. **Never click Gemini's download button** (Chrome opens a save window on the user's screen).
   Instead capture the image without downloading:
   - `javascript_exec`: put the result image (the `model-response img` with naturalWidth > 300) in a
     full-window black overlay at `left:0;top:0;width:<naturalWidth>px;height:<naturalHeight>px`,
     await `img.decode()`, return `[innerWidth, innerHeight]`.
   - `computer` `zoom` with `save_to_disk: true`, `scale: 1`, region `[0, 0, W*f, H*f]` where
     f = screenshot frame width / innerWidth (e.g. 1456/1940 = 0.75). The saved PNG path is in the
     tool result (under the session's tool-results folder); copy it to `art/scene-vN.png`.
     Result ≈ 1360×760, good enough for the page.
6. Close the tab (`tabs_close_mcp`) when done.

The free account has a daily image limit. When it's used up, "Create image" is greyed out in the
Upload & tools menu and shows "Upgrade plan · Limit resets at <time>". Stop, tell the user the reset
time, never upgrade.

If Gemini answers with an error ("image generation service is currently unavailable", "I seem to be
encountering an error"): try once more in a new chat, then stop and tell the user; try again later.
Don't keep retrying, each try leaves a chat in the user's Gemini history.

Free Gemini images can carry a small Gemini sparkle mark in a corner; that's acceptable.
Never use a paid option (Gemini API billing, buying a plan) without the user's yes in chat.
