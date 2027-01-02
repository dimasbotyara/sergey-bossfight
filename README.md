[🇷🇺 **Читать на русском — русская версия README**](README.ru.md)

# 👹🍸🌻 Sergey Bossfight (`sergey-bossfight`) — v0.1.6

![Version](https://img.shields.io/badge/version-0.1.6-ff4f9a?style=for-the-badge)
![Engine](https://img.shields.io/badge/engine-pygame-ce%202.5%2B%20%2F%20SDL%202-55d6be?style=for-the-badge)
![Python](https://img.shields.io/badge/python-3.10%2B%20%28tests%20on%203.11%29-3776ab?style=for-the-badge)
![Tests](https://img.shields.io/badge/pytest-859%20passed-brightgreen?style=for-the-badge)
![Canvas](https://img.shields.io/badge/canvas-1280%C3%97720-f2c14e?style=for-the-badge)

**«Сергей Боссфайт» v0.1.6** is a meme boss-rush on **pygame-ce**. You play as **`димас ботяра`** (140 HP, 100 mana) and fight the boss **Sergey** (2400 to 21600 HP depending on difficulty, **3 phases**) on a round vegetable garden (arena diameter **2560 px**, camera view **1280 px**), drop into the «Пандемониум» bar, watch memes right in the middle of battle and collect whole museums from the pack.

This is a game where:

- 🌻 **Аня** hides behind Sergey's back and throws tomatoes at you (try to hit her — **Sergey will intercept the hit onto himself**!), and Sergey himself fires lasers from his sticker eyes (`67 OKAK`) and uses **47 moves from the Codex**;
- 🍸 **Фам Суль** meets you in the **«Пандемониум»** bar to the track **DEMON'S-SHOT** (`126 BPM`, `255.28 s` ≈ `4:15`, **6 drops**, **EN/RU subtitles** and **shot roulette** in the spirit of *Drunken Goddess Reflux*), and you have a **sobriety** scale that really makes the world spin;
- 📺 **TikTok literally invades the battle** (honestly freezing the battle and song clocks!), **Влад from the voice chat** bursts in on the `V` key with the legendary loud `z.mp4` and hits Sergey with red sound waves, and death turns into a three-act play with a resurrection to **Re:Zero**;
- 🏛️ The main menu opens the **Museums** overlay (Attack Codex, **17 Sergey stickers**, **220 cursor slots**), plus **50 achievements**, a **22-stage tutorial**, and a bunch of extra pack museums/galleries accessible from the console;
- 💻 The **in-game console** (`Ё` key) with autocomplete, history search, `wipedata` (with confirmation dialog), detailed help — plus **`F12` screenshots** and an **FPS counter**.

> 📚 **This README is the short version.** The full, very detailed documentation lives in topic files in [`docs/`](docs/) — see the [documentation map](#-documentation-map-full-details) below. Every topic exists in English and Russian.

---

## ✨ What's new in v0.1.6

- 💥 **Barrel explosion knockback & stun:** exploding a barrel near the player (`<= 130` px) that deals damage now stuns dimas and launches him spinning into the air by the blast wave (just like the Day 2 pitbike crash, without text lines), returning control after 0.85s. Safe distance or invulnerability avoids the effect.
- 🎨 **UI and menu animation optimizations:** polished menu transitions and compact ability HUD.

## ✨ What's new in v0.1.5

- ✨ **Animated exit confirmation:** the “Quit the game?” dialog now opens with a smooth pop-in, slight slide and fading backdrop, matching the other modals.
- 🪟 **Fixed Windows PyInstaller build:** removed the redundant `assets/stockfish-lite/stockfish` symlink that made the build fail with “Failed to create symbolic link”.

## ✨ What's new in v0.1.4

- 🏥🗺️ **Story Mode — Day 3 («The hospital basement»):** after dying in Day 2, dimas wakes up in his own basement — and it turns out that over the years it has grown into a whole **hospital complex**. Every resident is frozen in place. The map is **200×200 tiles (6400×6400 px)** with **13 zones**: resuscitation, wards, a storage room, a kitchen, catacombs, a library, a prison, a labyrinth, a mine, a garage, a shop — plus three forced serpentine ward-blocks. The shortest route from spawn to the exit is **2928 tiles ≈ 4.9 minutes** of straight walking, and **6–9 minutes** with exploring; arrows on the map show the way.
- ⚔️ **20 HP on respawn:** you start Day 3 exactly where Day 2's scripted death left you — with **20 HP out of 140**, the rest is up to the potions scattered through the rooms (**107 potions**, including the rare rainbow, blink and Vlad ones, and **95 coins worth 1005**).
- 💬 **Dimas talks:** **15 dialogue triggers** across the map — the intro monologue in the resuscitation room, plus a line in every zone (wards, catacombs, the labyrinth, the mine, the garage…), all with portraits, thoughts and moods.
- 🛒 **Aleksey Navalny's shop at the very end:** the new character from `assets/navalniy/` sells potions for coins (`1–5` to buy, `Esc` to leave), right next to the **exit from the basement** that closes the day.
- 🎵 **Basement music in three layers:** the tracks from `assets/music/basement/` are picked **again every time a song ends**, based on how close you are to the exit — **L03** near the exit, **L02** mid-route, **L01** everywhere else. Navalny's shop has its own track (`привет-с-большого-бодуна.ogg`).
- 🗺️ **Deterministic map builder:** `tools/build_day3_map.py` (seed `20261228`) generates the whole complex from **only** the Kenney 1-Bit pack tiles (`colored_packed.png`, `Tilesheet.txt`, `tile_definitions.json`) — the map is reproducible, not hand-placed.
- 🖼️ **Fresh screenshots:** the whole gallery was re-shot (**34 frames**), including **five new Day 3 frames** — the respawn in resuscitation with the intro dialogue, the endless corridors, the labyrinth, Navalny's shop and the way out.

## ✨ What's new in v0.1.3

- 🌼 **Flowers and grass in EVERY location:** the arena, the dacha plot and the forest are no longer bare — wildflower clusters (daisies, buttercups, pink, violet, blue) and tall grass tufts are scattered across the ground and gently sway in the wind. They live on their own `MeadowLayer` (a spatial grid draws only what is visible — about 5× fewer blits than the whole meadow) and have no collisions: the layout of trees, bushes, crates and barrels is unchanged, and in battle the flowers are covered by heroes and telegraphs just like real grass.
- 🎵 **The Saint Sahur chase is louder and longer:** the chase song (`Flow x Last Sahur`) now plays with its own boost (`MusicDirector.TRACK_GAIN["sahur"] = 1.65`), clearly louder than the other tracks at the same volume settings. And you now have to **walk through the forest for ~30 seconds** before meeting him: he waits deep in the woods (`SAINT_START_S` → ~9,000 px of trail arc), the trail got a new northern section, and he finishes his flight far away too — landing right by the trail's end (`SAINT_FLIGHT`).
- ⚙️ **Redesigned Settings menu:** vertical **sidebar tabs**, pixel icons from `rpgiab_icon_pack_v1.3` across every tab, row and button, draggable volume sliders with quick presets, animated-style toggle switches, **scrollable dropdown menus** (font, FPS limit, subtitle size, cursor scale), 2×2 theme swatch cards, and a live HUD & typography preview.
- 🏠 **Main menu redesign & «Museums» overlay:** fresh card layout plus a unified `Музеи` modal for Codex, Sergey stickers and Cursors museum.
- 🔤 **Fira Code font option** added alongside Pixeloid (both with Cyrillic support; bold headings use each font's bold face automatically).
- ✨ **S/A/B-tier spell & telegraph visual overhaul:** new cached rendering module (`game/fx/spell_visuals.py`) with polygon-chevron dash corridors, glowing plasma / `split_orb` / `neuro` orbs, shaded TNT bundle, organic multi-layer flames & puddles, elliptical rocket reticles, distinct cluster vs frag bomb trails, energy beams with wave ribbons, and upgraded `parry`/`shield` auras (plus `melee_smack` wind-up & slash animation). Hitboxes remain strictly honest.
- ⚡ **Performance round 2 & GPU output (`SCALED`):** major FPS boost across battle, VHS death, roulette, museums, intro and dialogues with optional hardware-accelerated SDL2 scaling (`hw_accel`), VSync toggle and uncapped FPS by default (`fps_limit = 0`).
- 🔊 **First-launch audio setup & pause audio:** dedicated volume setup overlay on first launch, and battle/bar audio properly pauses during the pause menu and bar roulette.
- ⚖️ **Balance & hitbox fixes:** `ENEMY_DAMAGE_BASE_MULT = 0.60` (keeping `PLAYER_MAX_HP = 140` and difficulty «Честный «67»» multipliers at `1.00`), plus `laser_sweep`, `eye_lasers` and `nerd_beam` honesty fixes.
- 💻 **Console additions:** `wipedata` / `удалить_данные` (with warning confirmation overlay). Cheats lock achievements for the current battle until retry/new battle, and `unlockall` has been removed.
- 🪟 **No console window:** the Windows release build is now windowed — double-click and only the game window opens, no black console behind it.
- 🏡🌻 **Story Mode — Day 2 («Дача димаса ботяры»):** after Day 1, dimas returns to the shed for just a bucket, waters four beds (the basin runs dry on the second fill), carries the harvest by hand (max 2 plants, never together with a tool), fills four crates — and races a pitbike through golden rings to «ГАЗЯВА» starting at 00:10.76 (Russian subtitles, traffic-light start). Strong Sergey then waits on the arena for a scripted, unwinnable fight (nightmare ×8 attacks, 20 HP/s regen, cheats and surrender disabled).
- 🖼️ **Fresh screenshots:** all 29 reachable frames re-shot in `docs/images/`, including four new Story Day 2 frames (bucket run, harvest, the «ГАЗЯВА» pitbike race with subtitles, and strong Sergey waiting on the arena) and a Day 1 forest frame (in the last 2 seconds of Saint Sahur's blessing Sergey transforms into his strong battle form); unreachable console-only menu shots (`07_museum_sounds.png`, `22_cinema_video.png`) stay out of the gallery.

## ✨ What's new in v0.1.2

- 📦 **One-file builds:** release zips now contain a single self-contained executable — unzip and play, no folder of files.
- ⭐ **Unmissable stun:** while Sergey is stunned his whole HP bar turns yellow, his name reads «Сергей (в стане)» and big stars circle his head (he even nods off).
- 🍋 **Lemon warnings:** lemon puddles now telegraph with a pulsing ring before they spill.
- ⚡ **Instant blink:** teleport fires on key press towards the cursor — far cursor means the closest max-range point; no mana means a half-range hop.
- 🎵 **Scripted attacks 1 s early:** DEMON'S-SHOT cues start a second before their lyric line so you can actually dodge; drop groove pulses harder on the beat.

## ✨ What's new in v0.1.1

- 🍸 **Bar rework:** real drink animations, identical glasses with honest ABV degrees (duplicates kept!), and **trick cards** — «Проверка», Гордыня and Зависть via the **ТРЮКИ [T]** button. The other sins are gone. → [Bar & roulette](docs/bar.md#sec-roulette)
- 🤺 **Proximity melee:** come within 205 px and Sergey swings over the attack limit, with a fair 0.72 s windup. **Hitboxes now exactly match the drawn telegraphs.** → [Gameplay](docs/gameplay.md#sec-attacks)
- 🌻 **Lively grass:** richer baked meadows with tone patches, tall tufts and flowers. The disk ground cache moved to **v3**, so a stale flat-color cache is discarded automatically.
- 🖼️ **All 23 reference screenshots re-shot** — everything below is a real game frame.
- 🧪 **Tests are several times faster:** shared setup per process + parallel runs (`-n auto`) — the full suite is about a minute instead of twenty. → [Development](docs/development.md#sec-tests)

---

## 🎬 Gallery — real game frames

*Every frame below is a genuine `1280×720` screenshot produced headlessly by [`tools/capture_screenshots.py`](tools/capture_screenshots.py) — no mockups. The same frames also illustrate the topic docs they belong to.*

| | |
|---|---|
| ![Main menu](docs/images/01_main_menu.png)<br>**1 · Main menu** | ![Settings sound](docs/images/24_settings_sound.png)<br>**2 · Settings — Sound tab (sidebar & sliders)** |
| ![Settings gameplay dropdown](docs/images/25_settings_gameplay_dropdown.png)<br>**3 · Settings — Gameplay & dropdown menu** | ![Settings graphics](docs/images/02_settings_graphics.png)<br>**4 · Settings — Graphics tab** |
| ![Settings theme font](docs/images/03_settings_theme_font.png)<br>**5 · Settings — Theme & font** | ![Museums overlay](docs/images/26_museums_overlay.png)<br>**6 · Museums overlay** |
| ![Intro dialogue](docs/images/04_intro_dialogue.png)<br>**7 · Intro dialogue before battle** | ![Codex](docs/images/05_codex_attacks.png)<br>**8 · Attack Codex (47 moves)** |
| ![Achievements](docs/images/06_achievements.png)<br>**9 · Achievements (50)** | ![Cursor museum](docs/images/08_museum_cursors.png)<br>**10 · Cursor museum** |
| ![Tutorial](docs/images/09_tutorial.png)<br>**11 · Tutorial with Sergey (22 stages)** | ![Battle Anya](docs/images/10_battle_anya_meadow.png)<br>**12 · Battle «Сергей + Аня» — air raid under the anthem** |
| ![Battle Famsul drop](docs/images/11_battle_famsul_drop.png)<br>**13 · Battle «Сергей + Фам Суль» — song drop** | ![Famsul lyrics](docs/images/12_famsul_lyrics.png)<br>**14 · Song subtitles & sobriety** |
| ![Shot roulette](docs/images/13_shot_roulette.png)<br>**15 · Shot roulette of the Goddess Pandemonium** | ![TikTok invasion](docs/images/14_tiktok_invasion.png)<br>**16 · TikTok invasion mid-battle** |
| ![Death corpse](docs/images/15_death_corpse.png)<br>**17 · Death — «Не встал»** | ![Death VHS](docs/images/16_death_vhs.png)<br>**18 · Death — VHS interference** |
| ![Death disappointed](docs/images/17_death_disappointed.png)<br>**19 · Death — disappointed Sergey** | ![Retry Re:Zero](docs/images/18_retry_rezero.png)<br>**20 · Re:Zero resurrection** |
| ![Victory](docs/images/19_victory.png)<br>**21 · Victory!** | ![Console](docs/images/20_console.png)<br>**22 · In-game console (Ё)** |
| ![Story Day 2 bucket](docs/images/27_story_day2_start.png)<br>**23 · Story Day 2 — bucket from the shed** | ![Story Day 2 harvest](docs/images/28_story_day2_harvest.png)<br>**24 · Story Day 2 — harvest in hand (2 max)** |
| ![Story Day 2 race](docs/images/29_story_day2_race.png)<br>**25 · Story Day 2 — pitbike race «ГАЗЯВА»** | ![Story Day 2 strong Sergey](docs/images/30_story_day2_arena_sergey.png)<br>**26 · Story Day 2 — strong Sergey awaits** |
| ![Story Day 1 ending](docs/images/31_story_day1_ending.png)<br>**27 · Day 1 forest — Sergey transforms strong** | ![Story Day 3 respawn](docs/images/32_story_day3_respawn.png)<br>**28 · Day 3 — respawn in the hospital basement (20 HP)** |
| ![Story Day 3 corridors](docs/images/33_story_day3_corridors.png)<br>**29 · Day 3 — endless corridors** | ![Story Day 3 maze](docs/images/34_story_day3_maze.png)<br>**30 · Day 3 — the labyrinth** |
| ![Story Day 3 shop](docs/images/35_story_day3_shop.png)<br>**31 · Day 3 — Aleksey Navalny's shop** | ![Story Day 3 exit](docs/images/36_story_day3_exit.png)<br>**32 · Day 3 — the way out** |

---

## 🎮 The game in brief

- 👹 **Boss fight on a round garden (Ø2560).** Sergey has **3 phases**, 5 difficulties scale his HP from 2400 to 21600 — every multiplier is documented honestly. → [Gameplay basics](docs/gameplay.md#sec-gameplay) · [Difficulties](docs/menus.md#sec-settings)
- ⚔️ **47 Codex moves, honest telegraphs.** Attacks queue and clash in pairs; since v0.1.1 the painted zone *is* the hitbox — and standing close triggers Sergey's **proximity melee** over the limit. → [Sergey's attacks](docs/gameplay.md#sec-attacks)
- 🕹️ **You fight with mana.** Reflect projectiles, parry, blink to the cursor, shield — all on real scancodes (Russian layout works!). **Влад** joins on the `V` key. → [Controls & abilities](docs/gameplay.md#sec-controls)
- 🤝 **Companions are untouchable.** Аня and Фам Суль hide behind Sergey's back; poking them makes Sergey take the hit himself — and their album is in the museum. → [Companion rules & Codex](docs/gameplay.md#sec-codex)
- 🍸 **The «Пандемониум» bar.** Sobriety really spins the world; in shot roulette you drink the glass you picked and Famsul drinks the rest — degrees are shown honestly, trick cards included. → [Sobriety](docs/bar.md#sec-sobriety) · [Shot roulette](docs/bar.md#sec-roulette)
- 🎤 **DEMON'S-SHOT (126 BPM).** 6 drops, 8 song-scripted attacks, EN/RU subtitles flying with the lyrics — and drop practice to rehearse any second of the track. → [Subtitles](docs/bar.md#sec-subtitles) · [Drop practice](docs/menus.md#sec-museums)
- 📺 **TikTok invasions** freeze the battle and the song while memes play right in the arena. → [TikTok invasions](docs/gameplay.md#sec-tiktok)
- 💀 **Death is a three-act play:** the body on the grass, VHS interference, disappointed Sergey — then **Re:Zero** and you retry. Victory leads to dialogue and stat cards. → [Death & victory](docs/death-and-victory.md#sec-death)
- 🏆 **Around the fight:** 50 achievements, a 22-stage tutorial with Sergey, the Museums overlay (Codex, Sergey stickers, Cursors), 4 themes, 4 fonts, 5 difficulties — and secrets (type «окакъ» in the menu!). → [Menus, museums & settings](docs/menus.md#sec-museums) · [Secrets](docs/menus.md#sec-secrets)
- 💻 **Developer console on `Ё`:** 55 commands, 25 settings, `Tab` autocomplete, `Ctrl+R` history search, RU/EN messages, `F12` screenshots and an FPS counter. → [Console](docs/console.md#sec-console)

---

## 📚 Documentation map (full details)

| Topic | English | Русский |
|---|---|---|
| 🎮 Gameplay, modes, music, attacks, controls, Codex, TikTok | [docs/gameplay.md](docs/gameplay.md) | [docs/gameplay.ru.md](docs/gameplay.ru.md) |
| 🍸 Bar «Пандемониум»: sobriety, shot roulette, trick cards, subtitles | [docs/bar.md](docs/bar.md) | [docs/bar.ru.md](docs/bar.ru.md) |
| 💀 Death & Re:Zero timeline and victory | [docs/death-and-victory.md](docs/death-and-victory.md) | [docs/death-and-victory.ru.md](docs/death-and-victory.ru.md) |
| 🏆 Menus, achievements, tutorial, practice, museums, settings, secrets | [docs/menus.md](docs/menus.md) | [docs/menus.ru.md](docs/menus.ru.md) |
| 💻 In-game console: hotkeys, help, all 55 commands & 25 settings, FPS | [docs/console.md](docs/console.md) | [docs/console.ru.md](docs/console.ru.md) |
| 🛠️ Development: install & flags, tests, screenshot generator, logs, window title, saves & repo structure | [docs/development.md](docs/development.md) | [docs/development.ru.md](docs/development.ru.md) |

---

## 🚀 Quick start

```bash
pip install -r requirements.txt
python main.py
```

- **All `main.py` flags** (`--version`, `--mode`, `--smoke-seconds`, `--no-color`, `--force-color`; the `--windowed` flag belongs to the PyInstaller build, not `main.py`) and release builds via PyInstaller (tag `v*` → Windows/Linux zips on GitHub Releases): → [Install, launch & flags](docs/development.md#sec-install)
- **Tests** (fast now): `pip install -r requirements-dev.txt` then `python -m pytest -q -n auto` — 836 tests in under a minute; without `-n auto` it is still much faster than before thanks to shared setup. Slowest tests are printed every run (`--durations=15`). → [Tests & screenshot generator](docs/development.md#sec-tests)
- **Re-shoot the gallery:** `python tools/capture_screenshots.py --out docs/images` (headless, no window needed; your saves are never touched).
- **Where saves live** depends on the OS — data dir vs config dir are *different* folders; details and the full repo tree: → [Saves & structure](docs/development.md#sec-layout)

---

*«Сергей Боссфайт» v0.1.6 · pygame-ce / SDL2 · canvas 1280×720 · arena Ø2560 · screenshots are real frames, telegraphs are honest, and the grass is finally alive.* 🌻
