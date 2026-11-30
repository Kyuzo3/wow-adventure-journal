# WoW Adventure Journal

**Turn your World of Warcraft: Forever adventures into an illustrated journal, made together with Claude.**

You play and take screenshots. Afterwards you open this folder in the Claude desktop app and say
*"I played, look at my screenshots"*. Claude finds the memorable moments, asks you what happened, and
turns each one into a journal page: a wide painting of the scene, the story in your words, the people you
played with, the lore of the place and your own screenshots. You share the journal as a link.

![The journal page](docs/screenshots/journal.jpg)

*Made by Kyuzo Valarei.* Built with [Claude](https://claude.ai) and meant to be used with Claude:
there is no app to learn, you just talk to it.

## How it works

1. **The add-on watches while you play.** *Adventure Journal Chronicle* (included) remembers who was
   in your group, battlegrounds, world PvP fights, duels and boss kills, and takes a screenshot at big
   moments, so the journal knows who was there and what happened.
2. **Claude writes the journal.** It reads the add-on's records and your screenshots, researches the
   place and the bosses, writes the story only from what you said and what the screenshots show, and
   (optional) paints the scene in ChatGPT Images inside the Claude app, with everyone looking like
   themselves.
3. **You get a journal page.** A private claude.ai page with a map of Azeroth, every adventure, everyone
   you met (with their Armory and RP profiles) and a World PvP log. Share it when you like.

![An adventure](docs/screenshots/adventure.jpg)
![World PvP](docs/screenshots/pvp.jpg)

## Start (Windows)

1. **Download**: green **Code** button → **Download ZIP**, unzip it anywhere (e.g. `D:\WoWAdventureJournal`).
2. Open the **Claude desktop app** → **Code** tab → choose that folder.
3. Type **`setup`**. Claude finds WoW, installs the add-on, makes your empty journal and its page, and
   asks a few short questions. No technical knowledge needed; Claude explains anything it asks.

Then play, take screenshots, come back and say *"I played, look at my screenshots"*.

## What you need

- Windows, World of Warcraft: Forever, and a Claude plan that includes Claude Code (desktop app).
- Optional, for paintings: a ChatGPT account (you sign in once in the Claude app's browser pane). Without it every
  adventure still gets a page with your screenshots.
- Optional: the Total RP 3 add-on, so the journal shows RP profiles.

## Just ask Claude

Claude already knows how to do these; say it in your own words, in any language:

| Say | What happens |
|---|---|
| *"I have new adventures, let's update the journal"* | The main one. Claude finds your new screenshots and the add-on's records, asks what happened, writes the new pages, shows you the pictures and text, and publishes after your OK. |
| *"edit this adventure: ..."* | Changes a story, a picture, who was there; or edit captions, order and the cover yourself on the page. |
| *"make it a website"* | Your journal also gets a free public site on GitHub Pages with a plain link, updated on every publish. |
| *"back up my journal"* | Help with a Google Drive / OneDrive folder, the built-in history, or a private GitHub copy. |
| *"new computer"* | Moves your journal and sets the add-on up again. |
| *"update"* | Gets the newest kit; your journal is never touched. |
| *"I want to change the kit"* | Changes the page, add-on or rules for you, and can send them back here. |

## Your data stays yours

Your journal lives in the `journal/` folder on your PC, with its own history. It is never part of the
kit and is only uploaded where you choose: your private journal page, and a website or backup if you ask
for one. Nothing costs money without your yes.

## Make it your own

Fork it, change anything, and send improvements back as pull requests. See [CONTRIBUTING.md](CONTRIBUTING.md);
Claude can do the git part for you.

---

## Türkçe

**World of Warcraft: Forever maceralarını, Claude ile birlikte resimli bir günlüğe dönüştür.**

Oynarken ekran görüntüsü al. Sonra bu klasörü Claude masaüstü uygulamasında aç ve *"oynadım, görüntülere
bak"* de. Claude anları bulur, ne olduğunu sana sorar ve her birini bir sayfaya dönüştürür: sahnenin geniş
bir resmi, senin anlattığın hikâye, birlikte oynadığın kişiler, yerin hikâyesi ve kendi ekran görüntülerin.

1. Kiti indir (yeşil **Code** → **Download ZIP**) ve bir klasöre çıkar.
2. **Claude masaüstü uygulamasında** **Code** sekmesini aç, o klasörü seç.
3. **`kur`** yaz. Gerisini Claude halleder.

Sonra istediğini kendi cümlelerinle söyle. En önemlisi: *"yeni maceralarım var, günlüğü güncelleyelim"*.
Diğerleri: *"bu macerayı düzenle"*, *"web sitesi yap"*, *"günlüğümü yedekle"*, *"güncelle"*,
*"kiti değiştirmek istiyorum"*.

---

World of Warcraft is a trademark of Blizzard Entertainment. This is a fan project, not affiliated with
or endorsed by Blizzard. The map image is Blizzard's, used for this non-commercial fan kit.
