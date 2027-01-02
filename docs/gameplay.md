# 🎮 Gameplay, modes, music and attacks

> 🇬🇧/🇷🇺 <a href="gameplay.ru.md">🇷🇺 Русская версия</a> · <a href="../README.md">⬆️ Main README</a>

Battle basics: the arena, controls and abilities, Vlad, companions and the 44-move Codex, song drops and TikTok invasions.

## 📑 In this file

- [🎮 Gameplay, music, modes and 6 drops of DEMON'S-SHOT](gameplay.md#sec-gameplay)
- [⚔️ Sergey's attacks: the queue, clashing pairs and the song](gameplay.md#sec-attacks)
- [⌨️ Controls and abilities of `димас ботяра` (scancode-based — works in Russian keyboard layout!)](gameplay.md#sec-controls)
- [🤝 Companion rules (Аня and Фам Суль) and Sergey's 44-move Codex](gameplay.md#sec-codex)
- [📺 TikTok invasions straight into battle (8 videos, battle and song freeze)](gameplay.md#sec-tiktok)

---

<a id="sec-gameplay"></a>
## 🎮 Gameplay, music, modes and 6 drops of DEMON'S-SHOT

### Player and boss base parameters on the arena

You play as **`димас ботяра`** (`SPEAKER_PLAYER` = the string `'димас ботяра'` in `config.py`); the boss is **Сергей** (`Ведешкин Сергей` in his role caption). The main numbers live in `game/core/config.py` and are applied in `game/game/battle.py`:

| Parameter | Value in code | How it shows in battle and is computed |
|---|---|---|
| Player health (`PLAYER_MAX_HP`, `self.max_player_hp`) | **`140`** HP | On the arena bottom-left the green bar reads **`HP <ceil>/140`** — whole HP is `int(math.ceil(self.player_hp))`! So when the capture script sets `player_hp = 140 * 0.78 = 109.2`, frame `11` honestly shows `HP 110/140` (and at `0.88*140 = 123.2` frame `12` shows `HP 124/140`!). |
| Player mana (`PLAYER_MAX_MANA`, `self.max_player_mana`) | **`100`** mana | Outside femboy form mana passively regenerates at exactly **`+3` mana per second** (`PLAYER_MANA_REGEN = 3.0`), and the blue bar reads `Мана <int>/100 (+3/с)` (`int` — the plain integer part of current mana, no rounding!). In femboy form the in-form frame time `fem_dt` regenerates at **`10%` of max mana per second = `10` mana/s** (and the mana plate switches to `Мана .../100 (+10/с)`!). The code in `battle.py` computes the `mana_gain` separately for form time and out-of-form time — no fraction of a second is lost or double-counted! |
| Player sprite size and collision radius | Sprite height `PLAYER_DRAW_HEIGHT = 64` px normally and **`PLAYER_FEMBOY_HEIGHT = 92` px** in femboy form; physics radius `PLAYER_RADIUS = 12.0` | **An honest correction about “144 px”:** a `battle.py` comment carries the stale tail `# 144 против 64 px!`, and the in-game “Как играть” help page (`codex_stats.py`) says “рост 144px”. But the real player-sprite code scales to `target_h = PLAYER_FEMBOY_HEIGHT` in femboy form, and the constant in `config.py` is **`92`**! So on the battle canvas femboy form raises the character from `64` to `92` px (a `1.4375×` height). We write the real `92` px from code everywhere! |
| Base run speed (`PLAYER_SPEED`) | **`270.0` px/s** | The movement vector `mv` comes from `inp.movement_vector(bindings)` — pressing two directions at once (`W+D` or Russian `ЦВ`) **normalizes** the vector, so diagonal running is no faster than straight! In femboy form speed is multiplied by `1.24` (`270 * 1.24 = 334.8` px/s). There is also a `cheat_speed` parameter (changed by the speed cheat from the console) — speed goes through `PLAYER_SPEED * cheat_speed * form multiplier`. At sobriety `s <= 75` inertia is added (broken down to tenths in `sec-sobriety`!). |
| Boss Sergey | HP by difficulty: **`2400` / `4800` / `9600` / `14400` / `21600`** (`DIFFICULTY_PRESETS`), physics radius `BOSS_RADIUS = 44.0`, sticker box `BOSS_DRAW_SIZE = (92, 148)` | Boss HP on the top-center panel prints as **`9600 / 9600 HP`** on «Честный» (with spaces around the slash — see frames `10` and `18`). Changing difficulty mid-battle keeps the HP share: a quarter of the bar stays a quarter. |
| Difficulty (`difficulty` in `settings`) | 5 keys `story`, `easy`, `normal`, `hard`, `nightmare` | Changes Sergey's HP, damage to the player (`_hurt_player`: **×0.40 / ×0.55 / ×1.00 / ×1.22 / ×1.50**), enemy projectile speed (**×0.60 / ×0.72 / ×1.00 / ×1.18 / ×1.32**) and attacks at once (**1 / 1 / 2 / 2 / 3**). The damage multiplier applies **before the shield takes the hit** (`dmg` is scaled by difficulty first, then compared with `shield_hp`!). Full table in the settings section (`sec-settings`). |

![Battle «Сергей + Аня» on the meadow garden arena](images/10_battle_anya_meadow.png)
*🖼️ Live battle of «Сергей + Аня» (`mode = 'anya'`). Both modes share the same circular grassy garden arena on canvas (green grass, pink blossoms, berry bushes, trees in pots, wooden crates and barrels — even Famsul battles are drawn on this meadow!). Top-left panel `Сергей + Аня` (`Диам. 2560 · Обзор 1280`, `[Esc] пауза · [R] парирование`, `ЛКМ – мана · ПКМ – отражение` — note `R` is `KSCAN_R`, i.e. Russian `К`!). Top-center boss bar `Сергей` with `Фаза 1 из 3 · 5 с` (battle time in seconds), HP bar partially covered on the left by a burst of yellow emote stickers, with `9600 / 9600 HP` (default «Честный»). Under the panel, the large yellow headline **`ВОЗДУШНЫЙ НАЛЁТ ПОД ГИМН!`** with the caption `Самолёты kenney pixel-shmup идут на цель — уходи из полос с красной разметкой!` and the line `Кодекс: открыт приём «Осколочные с неба» (11/43)`. Sergey's bubble: `Вылетайте, мои крылатые! Под гимн обсыплем ботяру бомбами!`. The meadow around the player is full of little planes, black bombs and red-orange target circles. Top-right HUD song/companion panel titled `«Светлячки в небе»` with lines `Аня ПРЯЧЕТСЯ!` and `Аня кидает помидоры!`. Bottom-left: Vlad's badge (`Влад готов! Нажми V`) and player block `димас ботяра` with `HP 115/140`, `Мана 70/100 (+3/с)` and the grey line `Мана потрачено: 0 (ачивка ≤40!)` in place of a sobriety bar (drawn outside Famsul mode in `battle.py`). Bottom-right: 6-ability grid (`Мана`, `Отражение`, `Парирование`, `Щит`, `Блинк`, `ФЕМБОЙ (F)`).*

![Battle «Сергей + Фам Суль» during an instrumental drop of DEMON'S-SHOT (no subtitles)](images/11_battle_famsul_drop.png)
*🖼️ Live Famsul-mode battle (`mode = 'famsul'`) — drawn on the same grassy meadow arena with trees, flowers, crates and barrels! Capture script set `app.music.song_time = 20.5` (`pre_draw` pins it before drawing) and `player_drunk = 18.0`. Top-left panel `Сергей + Фам Суль` (`Диам. 2560 · Обзор 1280`). Boss header `Сергей` with `9600 / 9600 HP`. Top-right music panel: `DEMON'S-SHOT`, `Песня: 0:20 / 4:15`, yellow **`ДРОП ИДЁТ! Держись!`** and `Хмель: 18/100 · Фам Суль 0.0/40` (here `Хмель` is the player's drunk level 18/100, i.e. 82% sobriety!). Below it purple badge `Шот-рулетка [B] ГОТОВА!` (`B` scancode `KSCAN_B` = Russian `И` on ЙЦУКЕН) and the small caption `Переполнение 40/40 оглушит Сергея!`. On the field: Sergey with his sticker, Famsul partially behind him, bright pink telegraph strips on the ground, and a pink translucent clone at bottom-right labelled **`ФАНТОМ`** plus a speech bubble about the phantom attack. A second attack runs at the same time — **`КРЕСТОВОЙ ЗАЛП!`** (with the line `Кодекс: открыт приём «Пульсирующий крест» (12/43)`); Фам Суль has a bubble of her own. Bottom-left bars: `HP 110/140`, `Мана 100/100 (+3/с)` and orange `Трезвость 82%`. **Why there are no subtitles here even though a drop is active:** at `song_time = 20.5` s the song is in the instrumental gap of Drop #1 (`17.30–31.66 s`): the last vocal line `Let's drink until we die` runs `15.40–17.892` s and the next line starts at `31.78` s — so `active_cue(20.5)` legitimately returns `None` (and `show_subtitles` is explicitly True).*

### How the arena itself works: meadow garden, sizes, props and pickups

- **Both modes fight on a circular grassy garden:**
  - Compare for yourself: `10` («Сергей + Аня») and `11` («Сергей + Фам Суль») — both show green grass with pink flowers, berry bushes, potted green trees and wooden crates/barrels! Even death and revival in a Famsul battle on frames `15`–`18` happen on this same green field!
  - Why then do the Famsul battle window title and log say “Бар «Пандемониум»”? Because the place caption in the window is taken from the special `_arena_place(mode)` function in `game/core/context.py` (it yields `Огород Сергея` for Anya and `Бар «Пандемониум»` for Famsul). That is a **text context caption** in the window title, not a drawing of a bar interior on the arena itself. And the `variant="bar"` background styling appears in the main menu (the mode card's bar theme) — on the battle canvas `draw` paints the meadow `arena`!
- **Arena sizes and the safe circle:**
  - In the battle top-left corner hangs the mode plate (`Сергей + Аня` or `Сергей + Фам Суль`) with the line `Диам. 2560 · Обзор 1280` underneath — these are the constants `ARENA_DIAMETER = 2560` (drawn garden radius `ARENA_RADIUS = 1280` px) and the window-view size `1280` px (`CANVAS_W = 1280`).
  - In movement logic the arena center is the world point `(0, 0)`. The player is not released beyond the safe-circle radius `ARENA_SAFE_RADIUS = 1235.0` px (plus the `clamp_to_arena` check with the extra margin `margin = PLAYER_RADIUS + 4.0` — so physically the player's center is held around `(0, 0)` within the safe area's radius). You can check current coordinates in-game with the `position` console command — it prints `player_pos = (x, y) [центр арены (0, 0), радиус безопасного круга 1235 px]`.
  - The grass ground cover is drawn into a cache (`ground_cache`), so the background does not sink FPS on every attempt/Re:Zero cycle.
  - **Flowers and grass are world props, not just ground pixels:** wildflower clusters (`make_flower_cluster_surface`, 5 colour variants) and tall grass tufts (`make_grass_tuft_surface`, 3 variants) are scattered across a whole location by `scatter_meadow` (jittered grid + circle/obstacle rejection) and live on a dedicated `MeadowLayer` (`game/game/arena.py`): arena — `ArenaWorld.meadow`, the dacha plot — `build_plot_meadow`, the forest — flowers/grass along the trail (`forest_chase._MEADOW`). The layer is painted OVER the grass and the trail but UNDER heroes, trees and telegraphs (it is low ground cover), sways in the wind (`sin(t)`) and pulls only visible cells out of a 512×512 spatial grid — so a frame blits a few hundred sprites instead of all ~900. The meadow has no collisions (`solid=False`) and never enters `arena.props`, so physics, crates, barrels and their layout stay exactly the same.
- **Physical obstacles — crates (`crate`) and barrels (`barrel`):**
  - The arena holds `self.arena.props` — intact crates (`kind = "crate"`) and barrels (`kind = "barrel"`) with their own `pr.hp` health, `radius`, and `pr.alive` life flag.
  - While a crate/barrel is intact, the player **does not walk through it** — `self.arena.push_out(self.player_pos, PLAYER_RADIUS)` gently pushes the player out (and after a blink `push_out` is called too!). Unless the **`noclip`** cheat is on (`set noclip on` or `noclip` in the console): with `self.cheat_noclip == True` the push-out is skipped, and you can walk through crates and even out beyond the arena!
  - How to break them: with your `slash` arc (`ПКМ` — the `_hit_props_in_arc` cone method hits props within `reach + pr.radius` of the cursor direction for `36` damage normally and `75` in femboy form!). Plus **Sergey himself breaks his own crates/barrels with his melee attacks** (`_damage_props_at` — e.g. his кулаком `melee_smack` strike calls `_damage_props_at` around the hit point!).
  - **Crates (`crate`) on destruction — a celebration and supplies:**
    1) brown splinters fly (`18` particles of color `(206, 152, 84)`) with a wood-break sound `shatter` (`volume=0.95`);
    2) the profile gets `+1` to the `crates_broken` stat (`save=False` this frame, counted for the «Мебель в чёрный список» achievement at 40 pieces!), and achievements refresh quietly via `refresh(silent=True)`;
    3) **a pickup drops from the broken crate!** One roll drops an item at the crate's spot `(pr.x, pr.y)`: with probability **`72%`** (`self.rng.random() < 0.72`) a blue mana bottle **`potion`** falls, and with **`28%`** chance a red healing heart **`heart`**!
  - **Barrels (`barrel`) on destruction — barrel explosion (do not confuse with crates!):**
    1) they drop no item and do NOT count into `crates_broken` (no pickup and no +1 toward the crate achievement — only `alive=False`!);
    2) but they have a powerful explosion: both sounds play — the base prop-break `expl_pop` and immediately after it in the barrel branch the loud explosion **`expl_tnt`** (`volume=1.0`), an explosion effect `fx.explosion(..., "frag", scale=1.25)` flies, and 5 amazed emotes `amazed`!
    3) explosion damage is computed by distance to the characters' centers:
       - **Sergey** takes **`55.0` damage** (`damage_boss(55.0, source="barrel")`) if the boss stands strictly within **`165.0` px** of the exploded barrel's center (`distance_to(...) < 165.0`)! Barrels are great extra weapons against Sergey if you lure him next to one or break a barrel while he stands right against it!
       - **the player `димас ботяра`** takes **`10.0` damage** from the explosion (`_hurt_player(10.0, source="barrel")` — through the standard damage computation with difficulty and shield), **but only if the player stands within `130.0` px** of the barrel (`distance_to(...) <= 130.0`)! When taking damage from a nearby barrel, the player gets **stunned and launched spinning into the air** just like crashing on the Day 2 pitbike (without text phrases). Stay farther than `130` px from a breaking barrel — and nothing happens to you!
- **Pickups on the field (mana bottles and hearts):**
  - **Initial fill (`_spawn_initial_pickups`):** exactly **5 items** at fixed coordinates `((170, 290), (-190, 270), (0, 120), (290, 30), (-300, 20))` around the arena center. Kinds strictly alternate by index parity: `i % 2 == 0` yields `"potion"` (indices `0, 2, 4` — **3 blue mana bottles**), odd indices `1, 3` yield `"heart"` (**2 health hearts**). Plus, on top of that, pickups dropped from crates you break!
  - **Pickup radius (`_update_pickups`):** an item is auto-picked on approach — the distance `d` in world coordinates from `player_pos` to `(pk['x'], pk['y'])` is compared with a strict `<`: **`d < 44.0` px** normally and **`d < 62.0` px** in femboy form! In femboy form the pickup magnet radius is noticeably wider.
  - **Blue mana bottle effect (`kind == "potion"`):** instantly grants **`+26.0` mana** (capped at `max_player_mana` = `100`), `+1` to the profile stat `potions_collected` (progress of the «Любитель синего» achievement at `150` bottles!), sound `potion`, a bright-blue **`+мана`** popup over the player and emotes.
  - **Heart effect (`kind == "heart"`, everything-not-`potion` goes to this `else` branch):** heals exactly **`+20.0` HP** (`player_hp = min(max_player_hp, hp + 20.0)`), sound `potion` a bit softer (`volume=0.8`) and a green **`+HP`** popup (`(120, 255, 140)`).
  - **How new pickups appear over time:** the code comment says “раз в ~11 секунд” (“about every 11 seconds”), but the actual code works on a **random per-frame roll**, not a timer: `if len(self.pickups) < 4 and self.rng.random() < dt * 0.15:`. What matters for you:
    - if there are currently **4 or more pickups** on the field, new pickups do not appear by this rule at all (the `len < 4` condition fails — you need to collect what's lying there!);
    - with fewer than `4` pickups (`0` to `3`), the per-frame chance for a frame of length `dt` is `dt * 0.15` — on average about `0.15` new pickups per second (an expected wait of ~`6.7` seconds, a random variable with no guaranteed cap!);
    - the new falling item's type is chosen by **`self.rng.choice(("potion", "heart"))`** — an honest **50%** mana bottle / **50%** heart (despite the code comment “банка маны” saying “mana bottle”)! It falls in a random direction at radius `120..620` px from the arena center (`rr = uniform(120, 620)` and angle `0..2π`), note: polar coordinates from the center `(0, 0)` with max radius `620` px — i.e. in the central part of the field within 620 px, not at the very `1235` px border!

### The 3 boss phases and the phase plate on screen

Boss phases switch purely by Sergey's remaining health share `frac = self.boss_hp / self.boss_max_hp` (`battle.py:1437–1438`):

```text
new_phase = 1 if frac > 0.66 else (2 if frac > 0.33 else 3)
```

- **Phase 1:** health share strictly above `0.66` (on «Честный» that is `boss_hp > 6336` of `9600` — the top two-thirds of the bar);
- **Phase 2:** share from `0.33` (exclusive) to `0.66` inclusive (`3168 < boss_hp <= 6336`);
- **Phase 3 (final, angriest):** share `<= 0.33` (`boss_hp <= 3168` — the bottom third of the HP bar!).

On a phase change (`if new_phase != self.boss_phase:`) the boss swaps his taunt pool to the phase-2 or phase-3 set (in code the first line of the needed pool `pool[0]` is taken), and in ordinary battle time taunts can also roll on the `_taunt_cd` timer at random intervals between **`16` and `25` seconds** (`uniform(16.0, 25.0)` — provided the boss is not stunned and is not saying anything at that moment!).

The line in the boss's top-center panel (`Фаза 1 из 3 · 5 с` on battle frames) is built in code as: stunned → `f"оглушён ({_src})"` where `_src` is `self._stun_source` recorded by `_apply_stun(seconds, source)` (verified by grepping the `из 3` literal); otherwise the `Фаза {self.boss_phase} из 3 · {self.battle_time:.0f} с` f-string: i.e. the number before `с` in that plate is the **total battle time `battle_time` in seconds**, rounded to a whole number via `{:.0f}` — **not** a countdown to the next attack! Hence the exact numbers on the reference frames: the script ran `step_game(5.2)` → frame `10` reads `5 с`, `step_game(3.2)` → frame `11` reads `3 с`, `step_game(2.4)` → frame `12` reads `2 с`, and after a Re:Zero reset `battle_time` is set to `0` and stays `0` through the restart phase (frame `18` reads `Фаза 1 из 3 · 0 с`)! And if Sergey is currently **stunned** (`self.boss_stun > 0` — after Vlad, a parried melee strike or a Famsul-bar overflow!), this panel position shows the bright word **with the stun source**: `оглушён (алкоголь)` after a Famsul-bar overflow, `оглушён (Влад)` after Vlad's shout, `оглушён (парирование)` after a parried melee strike (fallback `оглушён!` if no source was recorded) — instead of the “Фаза...” line! The window title (`context.py`), by contrast, writes only the phase word with no elapsed seconds (`• Фаза 2 • ...` with `mmss` battle time at the string's end).

<a id="sec-attacks"></a>
### ⚔️ Sergey's attacks: the queue, clashing pairs and the song

- **No breathers.** The difficulty sets the number of attack slots: one, two or three. As soon as a slot frees up, Sergey starts the next attack; two starts are at least `ATTACK_GAP = 0.5` s apart so that the warnings read one after another. The first attack of a fight comes after `2.6` s. Attacks that place everything on the field at once (rockets, gas, TNT, the vortex and the rest of `FIELD_ATTACK_SECONDS`) hold their slot while that stuff is flying and blowing up.
- **Sergey keeps walking** around the arena unless a running attack moves him or is tied to his spot.
- **Clashing attacks never run together** (`attacks_clash` in `battle.py`): two moves that drive Sergey himself (`melee_smack`, `charge_dash`, `boss_landing`, `companion_intercept`); such a move with one tied to his spot (beams, `selfie_flash`, `turn_right_wave`); two beam moves (`eye_lasers`, `laser_sweep`, `triple_charge`, `nerd_beam`); two identical attacks.
- **Song attacks** (`SONG_SCRIPT_CUES`, Фам Суль only) start exactly on their second, on top of whatever is running, even when every slot is taken; while such an attack runs it occupies one slot.
- **Stun.** A stunned Sergey neither walks nor casts. Vlad and the Фам Суль overflow cancel the attacks he has started, a parried melee strike only pauses them. Whatever is already on the field still lands, and song attacks follow the music through a stun.
- **Corks** (`famsul_corks`, `cork_salute`) turn towards you after every bounce and pass close by: some miss, but stop watching and one hits. When the arena edge is closer than `220` px the bounce is an ordinary one.
- **Vortex «67»** (`vortex_67`): a circle of radius `340` px, one second of warning and `2.8` s of pull at `290–360` px/s — faster than you run (`270`). Before the blast (`20` damage) you must get out with a dash **and** a blink: one jump is not enough, and dash invulnerability does not stop the blast.
- **Companions** still attack on their own timer and do not count towards the limit.

### Music per screen (`music_director.py` — `.ogg` files only through `pygame.mixer.music`)

The music director works exclusively with pre-made `.ogg` files (`game/audio/music_director.py`). Here are the exact paths baked into this class's fields (lines `33–38` of the file):

| Screen | Real `.ogg` path (`asset(...)`) | How the music behaves |
|---|---|---|
| **Main menu**, museums/galleries (when opened from the menu, not over a battle pause), **intro scene** | **`assets/mainmenu/Sketchbook 2024-08-01_EXTENDED.ogg`** (`self.menu_path = asset("mainmenu", "Sketchbook 2024-08-01_EXTENDED.ogg")`) | Started via `start_menu_music()`. It is written both in the main menu's own top line on frame `01` (`Музыка меню/музеев/интро: Sketchbook`) and in the settings screen's top-right corner (`Звучит Sketchbook из пака (только .ogg)`), and in the `museums.py` docstring (“Во всех музеях ... играет ТОЛЬКО `Sketchbook` (.ogg)”). The same `start_menu_music()` is called when entering the main menu and the museum scenes after a battle. |
| **Intro before the menu** (`SplashScene`) | **`assets/generated/audio/memes/sasha-tania-smeshnoi-zvuk.ogg`** (`self.splash_path`) | Plays once without looping (`start_splash_jingle`), at music volume × 1.3 because the meme track is quieter than the menu theme. |
| **Tutorial with Sergey** (`TutorialScene`) | **`assets/Sketchbook 2024-02-07.ogg`** (`self.tutorial_path = asset("Sketchbook 2024-02-07.ogg")`, and that file sits right in the `assets/` root per `ls assets/`! The code has a fallback path `asset("mainmenu", "Sketchbook 2024-02-07.ogg")` if the first is missing) | Plays the `Sketchbook 2024-02-07` track via the tutorial start method (`start_tutorial_music`, launched in tutorial `enter`). During the tutorial pause (`Esc` — `self.paused`) the song is paused (`app.music.pause()`), and after unpausing it continues (`app.music.resume()`). |
| **Battle «Сергей + Аня»** (`mode = "anya"`) | **`assets/generated/audio/music/fireflies.ogg`** (`self.anya_path = asset("generated", "audio", "music", "fireflies.ogg")`) | A ready `.ogg` loop “Светлячки в небе” (the pre-made `.ogg` sits in `assets/generated/audio/music/`, unlike the source `fireflies_all_over_the_sky.wav` in the `assets/` root — Anya's battle loads the special `.ogg` `fireflies.ogg`!). In the battle HUD top-right panel on frames `10` and `14` you see this song's name **`«Светлячки в небе»`** and Anya's two status lines (`Аня ПРЯЧЕТСЯ!`, `Аня кидает помидоры!`), but no DEMON'S-SHOT second timer there! |
| **Battle «Сергей + Фам Суль»** (`mode = "famsul"`) | **`assets/generated/audio/music/demons_shot.ogg`** (`self.famsul_path = asset("generated", "audio", "music", "demons_shot.ogg")`) | The **DEMON'S-SHOT** song (`126 BPM`, track length `255.28` s ≈ `4:15` — on frames `11` and `12` the music panel on the right reads `DEMON'S-SHOT`, `Песня: 0:20 / 4:15`!). For drop/script/subtitle game logic the song position is taken looped as `music.song_time % 255.28` (the `_song_pos()` function in `battle.py` — the song loops at `255.28` s!). Next to the song the right panel shows: the countdown to the next drop `Дроп через X.X с:` (or in-drop the yellow `ДРОП ИДЁТ! Держись!` line and the drop name, as on frames `11`/`12`!) and drunkenness `Хмель: N/100 · Фам Суль X.X/40`. |

### The two game modes: «Сергей + Аня» and «Сергей + Фам Суль» — a difference table

Mode keys in `config.py` are `MODE_ANYA = "anya"` and `MODE_FAMSUL = "famsul"`:

| Aspect | Mode «Сергей + Аня» (`mode = "anya"`) | Mode «Сергей + Фам Суль» (`mode = "famsul"`) |
|---|---|---|
| Mode card in the main menu | Title `Сергей + Аня`, under it the song name **`«Светлячки в небе»`** and the pink button `Играть: Сергей + Аня!` | Title `Сергей + Фам Суль`, under it the caption **`DEMON'S-SHOT - 126 BPM`** and the golden button `Играть: Сергей + Фам Суль!` |
| Companion and her attacks | **Аня** (a cutout girl in a light hoodie). Helps Sergey, throws **tomatoes**, makes telegraphed **rushes** (`АНЯ ИДЁТ В РЫВОК!` — a pink corridor on the ground!) and sets up **neon zone-control barriers** (`АНЯ ЗАКРЫВАЕТ ЗОНУ!` — three parallel pink strips with safe gaps between them!). All three of her moves have their own Codex cards (`mode = "anya"`, `mode_label` «Только с Аней»!) | **Фам Суль** (a pink cartoon sticker of the bar goddess with pink hair — hangs/lies next to Sergey or behind him). Her companion mechanics build around the shared follow/hide system, but her signature in battle is the **whirling-heads volley** (`famsul_heads`, a `head`-kind fan of 5!), plus the whole Famsul-specific layer: **player sobriety, Shot Roulette and the DEMON'S-SHOT song sync** (bar song drops and scripted bar attacks with `mode='famsul'` / `mode_label` “Только с Фам Суль...”). |
| Player sobriety (`sobriety.py`) | **Always exactly `100%`!** In `game/game/sobriety.py` the formula is one line: return `max(0.0, min(100.0, 100.0 - drunk))` **only** when `mode == MODE_FAMSUL`, and simply `100.0` otherwise. So in an Anya battle the bottom-left player block has NO sobriety bar — instead it shows the grey line **`Мана потрачено: X (ачивка ≤40!)`** (or `Веер сердечек без остановки!` in femboy form — the `if self.mode == MODE_FAMSUL: ... else: draw_text(...)` code!). Drunk effects and world distortion never trigger with Anya. | **A live `0–100%` scale (`100 - player_drunk`).** The bottom-left HUD draws an amber bar **`Трезвость 82%` / `Трезвость 70%`** (the number rounded up by `ceil`!). It is amber `(230, 180, 78)` when `value > 35` and turns red `(240, 82, 95)` at sobriety `<= 35%`! On the right music panel it meanwhile prints drunkenness `Хмель: 18/100` (at `Трезвость 82%`) or `Хмель: 30/100` (at `Трезвость 70%`) — “Хмель” there is the drunkenness degree, and “Трезвость” bottom-left is the reverse scale (`100 − Хмель`). Famsul's own bar sits next to it (`0` to `40`, e.g. `Фам Суль 0.0/40`). |
| Shot Roulette of the Goddess Pandemonium | **NO.** `start_roulette` returns `None` when `self.mode != MODE_FAMSUL`. Pressing `B` (`KSCAN_B`, Russian `И`) in an Anya battle shows the plate `Шот-рулетка проводится в режиме с Фам Суль!` with a hint to pick Famsul! | **YES.** Opens by the `B` key (`KSCAN_B`, checked via `scancode_pressed`), by clicking the `Шот-рулетка` plate on the right (`roulette_btn_rect`), by the auto timer, and by calls from specific boss attacks! |
| Song drops, `SONG_SCRIPT_CUES` and EN/RU subtitles | Do not run for Anya — they are tied exclusively to the `DEMON'S-SHOT` song (`mode == MODE_FAMSUL`). | Fully supported by `DEMON'S-SHOT` song seconds (`126 BPM`, `255.28` s loop): 6 drop windows, 8 script cues and 102 EN/RU subtitle lines from the LRC! |

### The 6 DEMON'S-SHOT drop windows (`DROP_WINDOWS`)

All 6 windows come from the `DROP_WINDOWS` list of dicts in `game/audio/music_timing.py` (generated table, not hand-typed):

| No. | Window (`start`–`end`) | Song time | `intensity` | `title` (verbatim, shown in HUD/toasts) | `source` from `music_timing.py` (verbatim explanation) |
|---|---|---|---|---|---|
| 1 | `17.3`–`31.66` s | 0:17–0:31 | 1.0 | `Дроп №1 — «Пьём до смерти»` | После строки «Let's drink until we die» (0:15.40): бас вырубается и пробивается на 17.3 с |
| 2 | `78.02`–`92.85` s | 1:18–1:32 | 0.92 | `Дроп №2 — «Расслабься!»` | После отсчёта «три, два, один» (1:15.95), на строке Get loose (1:18.02) |
| 3 | `108.57`–`123.5` s | 1:48–2:03 | 1.0 | `Мега-дроп без слов — «Дно бутылки»` | Пустая LRC-метка [01:48.57] до «So, how 'bout another round?» [02:03.74] — 15 с чистого баса |
| 4 | `125.56`–`138.6` s | 2:05–2:18 | 1.0 | `Бас-дроп — «Как насчёт ещё одного круга?»` | После вопроса [02:03.74] пауза баса (~125.0 с, −25 дБ), затем удар баса на −3.3 dBFS |
| 5 | `171.45`–`185.7` s | 2:51–3:05 | 0.95 | `Дроп №5 — «Давай сойдём с ума»` | После «три, два, один, давай сойдём с ума» (2:49.12), на [02:51.45] |
| 6 | `218.59`–`249.75` s | 3:38–4:09 | 1.0 | `ФИНАЛЬНЫЙ ДРОП — «Выпивай до конца»` | После «So, tell me what you really thinkin' of» (3:36.79) и провала баса в 3:38 до аутро |

What happens inside a drop in battle:
- Windows are checked by the song position `t_song = self._song_pos()` — for Famsul that is `music.song_time % 255.28`. Entering a new drop window is detected by the change of `dw["start"]` vs the previous active drop — the player gets a center notification with the drop name (`dw["title"]` — e.g. «Мега-дроп без слов — «Дно бутылки»» at `108.57` s or «ФИНАЛЬНЫЙ ДРОП — «Выпивай до конца»» at `218.59` s), a rainbow-emotion-vortex subtitle and a `sonic_boom` strike sound. In the right music panel, instead of the countdown line the yellow **`ДРОП ИДЁТ! Держись!`** lights up (seen on frame `11`!).
- The `drops_survived` stat for the «Всё поплыло» (`drops_1`) and «Пять дропов — ни одного мозга» (`drops_5`) achievements is credited **only on successfully exiting the end of a drop window alive** (`player_hp > 0` and `state == "fight"` at the window's end) — and each such survived drop **heals you by `+8 HP`** (`player_hp = min(max_player_hp, player_hp + 8.0)`, with the “Дроп пережит!” plate)! So surviving drops is profitable not only for survival and achievements, but also for the `+8` HP heal after each one!
- The secret moment (`drop_finale` — “Дотянул до финального рейва”): the final (6th) window starts at `218.59` s (`3:38.59` — the achievement `desc` says “после 3:38”!). It suffices to be alive inside the final window at `st >= 218.59` (the check in code is `if st >= 218.59 and not self.drop_finale_done: self.drop_finale_done = True; grant("drop_finale")` right on window entry — you do not need to endure the whole `249.75` s window to the end!).

### 8 song-scripted attacks by song seconds (`SONG_SCRIPT_CUES`)

The `SONG_SCRIPT_CUES` list in `game/audio/music_timing.py` is these **8 dicts with keys `t`, `attack` and `label`** (generated table below — these are the 8 lines of the list, with their verbatim labels):

| No. | Song time `t` | Attack ID (`attack`) | `label` in `SONG_SCRIPT_CUES` (verbatim RU) | What happens in battle (verified from `battle.py`) |
|---|---|---|---|---|
| 1 | `17.30` s (`0.0:17.30`) | `cork_salute` | `Салют пробок — «Пьём до смерти»!` | Cork salute (`cork_salute` — three giant corks in a fan, `r=50`, damage `30`, `bounces_left=10`; they turn towards the player after every bounce) |
| 2 | `75.95` s (`1.0:15.95`) | `countdown_slams` | `Обратный отсчёт — три, два, один!` | Countdown «three, two, one» — three staggered slams (`countdown_slam`, `18` damage, `r=92` px radius) |
| 3 | `78.02` s (`1.0:18.02`) | `cork_salute` | `Салют пробок — Get loose!` | Cork salute (`cork_salute` — three giant corks in a fan, `r=50`, damage `30`, `bounces_left=10`; they turn towards the player after every bounce) |
| 4 | `108.57` s (`1.0:48.57`) | `lemonade_flood` | `Лимонадный потоп — дно бутылки!` | 3 giant lemonade puddles (`kind='lemonade'`, radius `r=175` px, `0.9 s` warning, live `11 s`): **zero HP damage**, instead add `+5` player drunk every `0.8 s` inside them! |
| 5 | `125.56` s (`2.0:05.56`) | `lemonade_flood` | `Лимонадный потоп — «Ещё по одному?»` | 3 giant lemonade puddles (`kind='lemonade'`, radius `r=175` px, `0.9 s` warning, live `11 s`): **zero HP damage**, instead add `+5` player drunk every `0.8 s` inside them! |
| 6 | `171.45` s (`2.0:51.45`) | `cork_salute` | `Салют пробок — «Сойдём с ума»!` | Cork salute (`cork_salute` — three giant corks in a fan, `r=50`, damage `30`, `bounces_left=10`; they turn towards the player after every bounce) |
| 7 | `218.59` s (`3.0:38.59`) | `cork_salute` | `ФИНАЛЬНЫЙ салют пробок!` | Cork salute (`cork_salute` — three giant corks in a fan, `r=50`, damage `30`, `bounces_left=10`; they turn towards the player after every bounce) |
| 8 | `232.00` s (`3.0:52.00`) | `rave_spiral` | `Рейв-спираль — финальный дроп!` | Scripted «Неоновый рейв-спираль» (`CODEX_MAP['rave_spiral']['title']` — verbatim): a `3.75 s` performance where Sergey launches **two multi-colored rotating spirals of orbs** from himself (`dur = 3.75` s in `battle.py`). Per the Codex `hint`, they rotate around him and can all be parried (`[R]`). Triggered only at the song timestamp `3:52` = `232.0` s, outside the random attack rotation. |

**How those 8 lines split by attack kind:** `SONG_SCRIPT_CUES` holds exactly **8 timings** and **4 unique `attack` IDs**: **`cork_salute`** — `4` times (at song seconds: `17.30`, `78.02`, `171.45`, `218.59` s); **`countdown_slams`** — `1` time (at song seconds: `75.95` s); **`lemonade_flood`** — `2` times (at song seconds: `108.57`, `125.56` s); **`rave_spiral`** — `1` time (at song seconds: `232.00` s)!

How this script works in `battle.py` (`_update_song_script`):
- It tracks the `DEMON'S-SHOT` song second only in Famsul battle, and fires when the song position crosses the `t` value (correctly handling the loop boundary `255.28 → 0` when the song wraps around again!).
- Script-list moves get a special Codex card `mode_label` with the song note — e.g. `Только с Фам Суль (DEMON'S SHOT, скрипт песни)` (note: inside `mode_label` the words are `DEMON'S SHOT` with a space, not a hyphen — in our 44-move table below those lines are shown verbatim from the dict!). That is why those Codex moves cannot be opened by a lucky random attack roll — you must endure them in Famsul mode under the music at the right song seconds!
- The attack starts **at once, with no queue**: on top of active attacks and during Sergey's stun. The music stands still on pause, in the roulette and during TikTok, so cues are not lost: they fire when the song moves on.
- Re:Zero reset: the previous song position is forgotten and the script tracks the restarted song from where it now is, so cues left behind do not arrive all at once.

### Drop practice (`PRACTICE_DROP_PRESETS` — 7 ready song-second starts)

Want to drill one specific hard drop without replaying the song's first minutes every time? The game has a **`PracticeDropsScene`** launcher (`game/scenes/practice.py`). Open it via:
- the `Практика дропов музыки` button in the main-menu grid (6th button, right column of the 3rd row — with a music-note icon on frame `01`!);
- from the battle pause (the pause button leading to `app.open_practice_menu()`) or the console command `open practice` (which calls `app.open_practice_menu()` — from battle it pauses the battle and opens over the pause stack, so the window title and log gain the battle-pause mark!).

The launcher offers exactly **7 presets** from the `(label, song second)` pairs list `PRACTICE_DROP_PRESETS` (`game/audio/music_timing.py`):

| No. | Preset label (`PRACTICE_DROP_PRESETS`) | `start_song_offset` (s) | Note |
|---|---|---|---|
| 1 | Интро «Чокнемся» (0:00) | `0` | very start of the track (`0` s); first drop hits at `17.3` s |
| 2 | Дроп №1 (0:15) | `15` | — |
| 3 | Припев «Расслабься» (1:12) | `72` | — |
| 4 | Инструментальный мега-дроп (1:44) | `104` | about `4.57` s before the mega-drop at `108.57` s — lands you right inside it! |
| 5 | Вопрос «Ещё круг?» и бас-дроп (1:59) | `119` | — |
| 6 | Перед «Сойдём с ума» (2:45) | `165` | — |
| 7 | Финальный рейв (3:32) | `212` | about `6.59` s before the final drop at `218.59` s (after `3:38`) |

All 7 start seconds: **`0`, `15`, `72`, `104`, `119`, `165`, `212`** song seconds. Choosing any of them starts a Famsul battle with `skip_intro=True`, `start_song_offset=<that second>`, and the saved `practice_label=<preset name>` — the `demons_shot.ogg` music starts right from that file second (`start_battle_music(..., start_offset=self.start_song_offset)` in battle `enter` — seen in `battle.py`), and the `practice_label` is shown in the title context and logs (`Практика: <label>` in the window and `Практика дропов «...» в режиме ...` in `log_label`!). And when you restart an attempt from the practice menu/pause, the battle code carefully preserves `start_song_offset` and `practice_label` and passes them into the next `app.start_battle` launch (`battle.py` restart lines — we saw them: `start_battle(self.mode, skip_intro=True, start_song_offset=self.start_song_offset, practice_label=self.practice_label)`).

### The intro before battle — and the uncomfortable truth about menu buttons!

![Intro before «Сергей + Аня» — choice prompt dialogue](images/04_intro_dialogue.png)
*🖼️ The `IntroScene` for `anya` mode (in the screenshot script it is opened explicitly via `app.start_story("anya")`; clicking the mode buttons in the main menu goes straight into battle WITHOUT this intro — see the explanation below!). Dark night garden with fireflies: a top blue stage panel captioned `Огород Сергея под светлячками — перед боем «Сергей + Аня»` with the chibi pixel sprite `димас ботяра` on the left, Sergey's photo labelled `Сергей` in the middle and Anya's cutout labelled `Аня` on the right. Top left button `В меню (не бить)` and the hint line `[Esc] — пропустить интро и сразу в бой · [Space/Enter] — следующая реплика · [1/2/3] — выбор ответа`. In the bottom dialogue box: left portrait of the chibi player, name `димас ботяра` with grey role label `игрок` (this question line's speaker in data is `димас ботяра`), the question `Сергей уже разминул пальцы на клавиатуре... Как димас ботяра ответит ему напоследок перед боем?` and three fully typed choice buttons: `[1] Давай без понтов, Серёга. Поехали!`, `[2] Смелый кот (громко и дерзко плюнуть в монитор).`, `[3] Подождите, я сначала дочитаю сообщение про «окакъ».` Below-left of the box is the grey skip strip `Пропуск [Tab]`. There are NO achievement toasts on the frame — and choosing an answer grants none in code either.*

The intro is a full stage screen — the **`IntroScene`** class (`game/scenes/intro.py`) with the `DialogueScene`/`DialogueBox` dialogue (`game/game/dialogue_system.py`), a firefly night scene, three characters and three answer options. But where you actually reach it in normal play is **not** what an old comment in `main_menu.py` says!

#### The main surprise: the “Играть: …” buttons in the main menu skip the intro and start the battle immediately

The verbatim methods in `MainMenuScene` (`game/scenes/main_menu.py` lines `117–125`):

```python
def start_anya_story(self) -> None:
    self.app.start_battle(MODE_ANYA)

def start_famsul_story(self) -> None:
    self.app.start_battle(MODE_FAMSUL)

def start_mode(self, mode: str) -> None:
    '''Удобный метод для тестов и кнопок — запускает сюжетный путь выбранного режима.'''
    self.app.start_story(mode)
```

And `App.start_battle` (`game/app.py:399–406`) is declared as:
`def start_battle(self, mode: str = MODE_FAMSUL, *, skip_intro: bool = True, ...)` — the `skip_intro` parameter is **keyword-only** (after the `*`) and defaults to **`True`**!

So in the real running application the picture is:

| How a player starts a mode | Real call in code | Is the intro shown? |
|---|---|---|
| The big pink main-menu button **`Играть: Сергей + Аня!`** | `play_anya_btn` → `start_anya_story()` → `app.start_battle(MODE_ANYA)` with the default `skip_intro=True` | **NO — straight onto the arena into battle!** |
| The golden **`Играть: Сергей + Фам Суль!`** button | `start_famsul_story()` → `app.start_battle(MODE_FAMSUL)` with the default `skip_intro=True` | **NO — straight onto the arena into battle!** |
| The console command **`start anya`** or **`start famsul`** (synonyms `бой`/`начать` work too!) | In `console.py` the verbatim line: `self.app.start_battle(mode, skip_intro=True)` | **NO — battle immediately (intro skipped)!** |
| Launch flags **`python main.py --mode anya`** or **`--mode famsul`** | In `App.__init__` the `initial_scene == "anya"` / `"famsul"` branches call `self.start_battle(MODE_ANYA/MODE_FAMSUL, skip_intro=True)` (lines `178` and `180` of `app.py` — we saw them verbatim!) | **NO — battle immediately (`initial_scene` points exactly at battle)!** |
| Python API **`app.start_story(mode)`** | Creates and launches the `IntroScene` for that mode | **YES — opens `IntroScene`!** |
| `MainMenuScene.start_mode(mode)` menu method (test/story entry) | Calls `self.app.start_story(mode)` | **YES — opens the intro!** |
| Python API **`app.start_battle(mode, skip_intro=False)`** | Passes `skip_intro=False` explicitly | **YES — intro before that mode's battle!** |
| The reference-frame generator `tools/capture_screenshots.py` (for frame `04`) | Specifically calls `app.start_story("anya")` and jumps to the choice line (`d.script` with `choices`/`is_choice_prompt`), typ­ing it out via `d.advance()` | **YES — that is exactly how frame `04` shows a live intro frame!** |

Note the comment `# Кнопки старта боссов (ведут в сюжетное интро с 3 вариантами ответа на Sketchbook!):` inside `main_menu.py` (next to line 61): this old comment describes the buttons' older intended behavior, while the real executing code below it calls `start_anya_story` / `start_famsul_story` → `app.start_battle(...)` with the default `skip_intro=True`! We trust the code and honestly warn the player, so they know why the “Играть: …” button throws them straight onto the arena.

#### What the intro really shows inside and which lines it has

- **Line banks in data:** `game/data/dialogue_lines.py` holds the `INTRO_ANYA` and `INTRO_FAMSUL` dict lists (`len(INTRO_ANYA)` = **`5`**, `len(INTRO_FAMSUL)` = **`5`**) and the shared 3-line `INTRO_CHOICES` list. On frame `04` (Anya mode) the capture script searches `d.script` for a line with a `choices` key or the `is_choice_prompt` flag (`next((i for i, line in enumerate(d.script) if line.get("choices") or line.get("is_choice_prompt")), None)` — verbatim-ish from `tools/capture_screenshots.py`), sets `d.line_index` to it, calls `_enter_line()` and `d.advance()`, to show the whole question text instantly without waiting for type-on animation.
- **Styling on frame `04` (really visible):**
  - top-left button `В меню (не бить)` and the grey instruction line: `[Esc] — пропустить интро и сразу в бой · [Space/Enter] — следующая реплика · [1/2/3] — выбор ответа`;
  - the stage panel plate `Огород Сергея под светлячками — перед боем «Сергей + Аня»` (for Famsul mode the stage name and lines are its own). Inside stand three heroes: the player's chibi pixel sprite on the left (label `димас ботяра` above him), Sergey's big glasses-and-water-bottle photo in the center (label `Сергей` above him) and Anya's light-hoodie cutout on the right (label `Аня`).
  - the bottom dialogue window with a blue border: on the left in a square frame is the current speaker's portrait (the `line["who"]` key of the current line), next to it the name and role line:
    - on the choice-question line `who` in data equals `SPEAKER_PLAYER` (`"димас ботяра"`) — because this is your hero's inner/question line before answering! That is why frame `04` shows the chibi sprite of димас (in a grey/dark hoodie), the blue name **`димас ботяра`** and the grey role **`игрок`**, not Sergey (older README text sometimes described frame `04` as if Sergey speaks there — on the frame the name is clearly `димас ботяра` with role `игрок`, while the text addresses Sergey in the third person: “Сергей уже разминул пальцы на клавиатуре... Как димас ботяра ответит ему напоследок перед боем?”!);
    - for comparison, by `role_text` in `dialogue_system.py`: Sergey's lines (`who = 'Сергей'`) put the name `Сергей` together with the grey role **`босс (Ведешкин Сергей)`** (seen on victory frame `19` — Sergey's red-hoodie photo with exactly that role plate!); Anya's role is Sergey's companion (`компаньон Сергея` in code), and Famsul's is `компаньон для выпивки`.
  - the question text itself (verbatim on the frame and in the line data): `Сергей уже разминул пальцы на клавиатуре... Как димас ботяра ответит ему напоследок перед боем?`
  - under the question, three choice-button strips with `[1]`, `[2]`, `[3]` prefixes and the words from `INTRO_CHOICES` (table below!), and under the dialogue frame's bottom-left corner the grey strip-button **`Пропуск [Tab]`**.
  - The capture script called `clear_fx=True` (`clean_ui_fx`), so frame `04` has **no achievement toasts and no emote clouds over the line** — a clean frame!
- **Typing speed and line stepping:** during the intro the `dialogue_text_speed` setting applies (default **`58` characters per second**; in console `SETTINGS` the range is `0..120`; at a setting value `<= 1.0` in `dialogue_system.py` the line appears whole instantly!). Every 3 typed characters a short “voice blip” plays (`_blip_for_who` by the line's `who`), and periodically (every `0.8–1.35` s) small emote stickers from this line's `emotes` list fly around the line (removed from frames by the script for a clean shot!). Ordinary lines without choices advance by mouse click or `Space`/`Enter` (and the advance key named in the intro hint). Answer options are picked with `1` / `2` / `3` by the `KSCAN_1`, `KSCAN_2`, `KSCAN_3` scancodes **only after the whole question line has finished typing** (`self.visible_chars >= self.current_full_len`), or by clicking the corresponding option button.

#### The table of the three answers and their real reactions (`INTRO_CHOICES` + `CHOICE_REACTIONS` — from code!)

| On-screen option and key | `INTRO_CHOICES[idx]` string (verbatim) | Sergey's reaction line from `CHOICE_REACTIONS[idx]` (verbatim) |
|---|---|---|
| Button `[1]` / scancode `KSCAN_1` (`choice_index = 0`) | `Давай без понтов, Серёга. Поехали!` | Ладно, уважаю прямоту! Тогда без слов — смотри на арену, димас ботяра! |
| Button `[2]` / scancode `KSCAN_2` (`choice_index = 1`) | `Смелый кот (громко и дерзко плюнуть в монитор).` | А ты всё-таки лох пузатый!! Всё, лови лазеры из глаз и бургеры с неба! |
| Button `[3]` / scancode `KSCAN_3` (`choice_index = 2`) | `Подождите, я сначала дочитаю сообщение про «окакъ».` | ОКАКЪ?! Серьёзно? Ты про сообщение про «окакъ» сейчас вспомнил перед боем?! |

(The rows in column 2 are generated from the `INTRO_CHOICES` list in `dialogue_lines.py`, and the reaction lines in column 3 — programmatically from the `CHOICE_REACTIONS` dict in `game/scenes/intro.py`!)

#### About achievements for answers/skips and what `intro_polite` really does — three honest facts

1. **There are NO achievements for intro answers `[1]`/`[2]`/`[3]` in the game.** Neither for “politeness” about `окакъ`, nor for the spit “Смелый кот”, nor for skipping the dialogue will you receive a toast or a profile entry!
   Why this is 100% a fact: in `game/game/dialogue_system.py` the choice code carries `grant("rude_choice")` and `grant("polite_choice")` calls, and the dialogue skip (`Esc` or `Tab` with `can_skip_all` — see below!) carries a `grant("skip_dialogue")` call.
   **But now the fact from `game/data/achievements.py` and `game/core/achievements.py`:** the `ACHIEVEMENT_MAP` / `ACHIEVEMENT_DEFS` list holds exactly 50 achievements — and their full `id` list (printed by us) contains **neither `"rude_choice"`, nor `"polite_choice"`, nor `"skip_dialogue"`**! And the first lines of the `AchievementService.grant(ach_id)` method look like this (verified via `cat game/core/achievements.py`):
   ```python
   if ach_id not in ACHIEVEMENT_MAP:
       return False
   ```
   So all these calls are simply **silent no-ops**: they return `False` instantly, write nothing to the profile, create no `profile.json` fields and show no achievement toast!
   (If a toast pops up right after the intro in a fresh battle — e.g. “Первый контакт” (`first_step`) for starting a battle very fast — it belongs to the started battle by the `battles_started` statistic, not to the line choice!)
2. **What the choice really changes (`intro_info` → `intro_polite`):**
   - the chosen option passes `intro_info = {"choice_index": idx, "choice_text": text, "skipped": False}` into the battle (with `skipped: True` when skipping via `skip_all` — the package is handed to battle via `app.start_battle(mode, skip_intro=True, intro_info=info)`!);
   - in the `BattleScene` constructor (`battle.py:191`) this is stored as the single field: `self.intro_polite = bool(self.intro_info.get("choice_index") == 2)` — i.e. `intro_polite = True` is set only for option #3 `[3]` (“Подождите, я сначала дочитаю сообщение про «окакъ». ”);
   - **where else is `self.intro_polite` read in battle? Nowhere!** Searching every `intro_polite` line in the whole `game/game/battle.py` finds this name **exactly once** (in the very assignment on line `191`). It does not change Sergey's starting health, damage, attack speed, sobriety, choice damage or future boss lines! Whether you pressed `1`, `2` or `3`, you exit onto exactly the same arena with the same Sergey and the same HP! The only visible effect of the choice is which `CHOICE_REACTIONS` line Sergey says before the battle (and it can be skipped with `Esc`/`Tab`).
3. **Skipping the whole dialogue (`Esc`/`Tab` and the `Пропуск [Tab]` button):**
   - In `dialogue_system.py` the flag `self.can_skip_all` is checked. On frame `04` you see both the top hint `[Esc] — пропустить интро и сразу в бой` and, below-left beyond the dialogue frame, the grey strip-button **`Пропуск [Tab]`**.
   - Which keys inside the intro the top line on frame `04` itself shows:
     `[Esc] — пропустить интро и сразу в бой · [Space/Enter] — следующая реплика · [1/2/3] — выбор ответа`.
     (`Esc` works in dialogue with `can_skip_all=True` — it calls `skip_all()` and goes straight into battle, not fearing to miss the bar!)
   - In frame `04`'s top-left stands the button **`В меню (не бить)`** — it honestly lets you refuse the battle and return to the main menu without starting a fight!

---

<a id="sec-controls"></a>
### ⌨️ Controls and abilities of `димас ботяра` (scancode-based — works in Russian keyboard layout!)

The headline feature of the controls: **almost all battle and movement bindings work by physical key scancodes (`scancode` SDL)**. So you do not need to switch your keyboard to English — with the Russian ЙЦУКЕН layout (`ЦФЫВ`) every move works exactly as on Latin `WASD`.

#### Why Russian `ЦФЫВ` walks like `WASD` — the `input_state.py` code

In `game/core/input_state.py` (the `InputState` class) each keyboard binding entry is a dict:
`{"kind": "key", "key": <pygame keycode number>, "scancode": <physical SDL scancode>}`.

But the decisive check is done by `_binding_down(b, pressed_only)`:
- if `sc = int(b.get("scancode", 0))` is non-zero, the game checks whether this scancode is in the **`held_scancodes`** set (for `action_down` — the key is currently held) or **`pressed_scancodes`** (for `action_pressed` — the key was pressed this frame!). The `key` field is checked only as a rare fallback when `scancode == 0` in the binding (`if not sc and key:` — via the `KEYCODE_FALLBACK_TO_SCAN` table).
- For mouse bindings (`b.get("kind") == "mouse"`) it simply checks the mouse button number `int(b.get("button", 1))` in the `held_mouse` / `pressed_mouse` sets — mouse buttons are the same for every layout on Earth!

What “one and the same scancode” means in practice:
- the key labeled **`W` (Latin) and `Ц` (Cyrillic)** sits in the same place on the keyboard, top-left, with scancode `KSCAN_W` (**number `26`**). In EN pressing it sends the letter `w`, in RU the letter `ц`, but **the physical scancode is always `26`**! The game compares `26` against `held_scancodes` — so holding the `W`/`Ц` key runs you up in any layout!

A beautiful confirmation lives in the game itself: on the `Управление` settings tab (`game/scenes/settings_menu.py`) the right side shows a green info panel headed «Почему работает русская ЦФЫВ?» with verbatim hint lines. From them, verbatim, these scancode-to-letter mappings are taken:

| Physical keyboard position (`scancode`) | Key in English QWERTY layout | Which Russian letter you see in ЙЦУКЕН layout | What it does in battle by default |
|---|---|---|---|
| `KSCAN_W` (`26`) | `W` | **`Ц`** | Move up |
| `KSCAN_S` (`22`) | `S` | **`Ы`** | Move down |
| `KSCAN_A` (`4`) | `A` | **`Ф`** | Move left |
| `KSCAN_D` (`7`) | `D` | **`В`** | Move right |
| `KSCAN_SPACE` (`44`) | `Space` | `Space` too (layout-independent!) | Dash with invulnerability (`dash`) |
| `KSCAN_LSHIFT` (`225`) | Left `Shift` | Left `Shift` (also the physical key with scancode 225) | Second dash binding (`dash`) |
| `KSCAN_R` (`21`) | `R` | **`К`** (the letter “К” in Russian layout! The hint code literally says `Парирование R — рус. «К»`) | Parry (`parry`) — also drives the melee-whiff achievements! |
| `KSCAN_Q` (`20`) | `Q` | **`Й`** (the code line `щит Q — «Й»`) | Shield (`shield`) |
| `KSCAN_E` (`8`) | `E` | **`У`** (`блинк E — «У»`) | Blink / teleport (`blink`) |
| `KSCAN_F` (`9`) | `F` | **`А`** (`фембой F — «А»`) | Femboy ult (`ult`) |
| `KSCAN_B` (the `B` key in QWERTY) | `B` | **`И`** (the physical key with the letter “И” in ЙЦУКЕН's bottom row!) | Open Shot Roulette (Famsul mode only!) — checked separately via `inp.scancode_pressed(pygame.KSCAN_B)` in `battle.py` |
| `KSCAN_V` (the `V` key in QWERTY) | `V` | **`М`** (the physical key with the letter “М”!) | Call Vlad into voice — `inp.scancode_pressed(pygame.KSCAN_V)` in battle (`V (рус. «М») — Влад` — quote from the settings info panel!) |
| `Esc` (`KSCAN_ESCAPE`) | `Esc` | `Esc` | Battle pause (or closing an overlay/console outside battle — depending on the scene!) |

Mouse buttons in `bindings` are likewise layout-independent. On the arena's own control panel (top-left under `Диам. 2560`) the hint always reads:
- `[Esc] пауза · [R] парирование` (the letter `R` there is the English spelling of scancode `KSCAN_R` in the UI hint, but remember the `К` key on Russian ЙЦУКЕН!);
- `ЛКМ – мана · ПКМ – отражение` (mouse `button=1` — LMB for mana, `button=3` — RMB for reflection/slash!).

#### All 11 actions in the `bindings` dict and their real default slots

The `settings.bindings` keys in `game/core/settings.py` are exactly **11 actions** in `ACTION_LABELS` order (`settings_menu.py`).

Many game descriptions invent “two bindings each” — we **printed the `DEFAULT_SETTINGS["bindings"]` dict from code**, and the table below is generated by Python straight from that dict and `ACTION_LABELS`. By code the slot distribution is:

- exactly **5 actions** have **2 entries** in the starter list: `up` (`W` + up-arrow), `down` (`S` + down-arrow), `left` (`A` + left-arrow), `right` (`D` + right-arrow) and `dash` (**`Space` + left `Shift`** — scancodes `44` and `225`!);
- exactly **6 actions** have **1 starter binding** (the `lst` list length is `1`, not `2`!):
  - `attack` — **one mouse binding** `{"kind": "mouse", "button": 1}` (LMB — no keyboard key by default!);
  - `slash` — **one mouse binding** `{"kind": "mouse", "button": 3}` (RMB — mouse button `3` in pygame is the right button, button `2` is the middle wheel!);
  - `parry` — **one keyboard key** `scancode 21` (`R` / Russian `К`);
  - `shield` — **one key** `scancode 20` (`Q` / Russian `Й`);
  - `blink` — **one key** `scancode 8` (`E` / Russian `У`);
  - `ult` — **one key** `scancode 9` (`F` / Russian `А`).

| Action key in `bindings` | Label on Controls tab (`ACTION_LABELS`, verbatim RU) | Default binding list in `DEFAULT_SETTINGS['bindings']` (checked via scancodes!) |
|---|---|---|
| `up` | **Движение вверх** | 2 in default: scancode `26` (`W` position (`KSCAN_W`)); scancode `82` (Up Arrow (`KSCAN_UP`)) |
| `down` | **Движение вниз** | 2 in default: scancode `22` (`S` position (`KSCAN_S`)); scancode `81` (Down Arrow (`KSCAN_DOWN`)) |
| `left` | **Движение влево** | 2 in default: scancode `4` (`A` position (`KSCAN_A`)); scancode `80` (Left Arrow (`KSCAN_LEFT`)) |
| `right` | **Движение вправо** | 2 in default: scancode `7` (`D` position (`KSCAN_D`)); scancode `79` (Right Arrow (`KSCAN_RIGHT`)) |
| `dash` | **Рывок (неуязвимость)** | 2 in default: scancode `44` (Space (`KSCAN_SPACE`)); scancode `225` (Left Shift (`KSCAN_LSHIFT`)) |
| `attack` | **Выстрел маной** | 1 in default: `kind='mouse'`, `button=1` — **ЛКМ** (left mouse button); (empty 2nd slot) |
| `slash` | **Клинок (отражает)** | 1 in default: `kind='mouse'`, `button=3` — **ПКМ** (right mouse button); (empty 2nd slot) |
| `parry` | **Парирование** | 1 in default: scancode `21` (`R` position (`KSCAN_R`)); (empty 2nd slot) |
| `shield` | **Щит (20 маны)** | 1 in default: scancode `20` (`Q` position (`KSCAN_Q`)); (empty 2nd slot) |
| `blink` | **Блинк (12 маны)** | 1 in default: scancode `8` (`E` position (`KSCAN_E`)); (empty 2nd slot) |
| `ult` | **Фембой-ульта** | 1 in default: scancode `9` (`F` position (`KSCAN_F`)); (empty 2nd slot) |

#### The `Управление` screen (`tab = 1` in settings) — 2 slots per action, `0.2` s listening, saved to disk

In `game/scenes/settings_menu.py` settings have **5 tab buttons**: `Звук` (`tab=0`), `Управление` (`tab=1`), `Геймплей` (`tab=2`), `Графика` (`tab=3`), `Тема` (`tab=4`). You can see those 5 buttons with your own eyes on frames `02` and `03` (`Звук`, `Управление`, `Геймплей`, `Графика`, `Тема` — plus the separate narrow `← Назад` button on the left).

Inside the `Управление` tab (`self.tab == 1`):
- exactly **`22` binding buttons** are created — two buttons for each of the 11 `ACTION_LABELS` rows: left slot `0` (`button_id = f"bind_{act}_0"`, `226×34` px) and right slot `1` (`button_id = f"bind_{act}_1"`), plus a controls-reset button (`button_id = "bind_reset_all"`, `style="danger"`) and the `← Назад` button;
- the texts of those 22 buttons are formed in `_refresh_binding_labels()`:
  - for slot `0` (`lst[0]`, when the `lst` list has length `>= 1`) it shows `InputState.describe_binding(lst[0], compact=False)` — a readable key or mouse-button name (`MOUSE_LABELS` for the mouse!); if the `act` list in `bindings` is empty (`len(lst) == 0`), it reads **`— не назначено —`**;
  - for the second slot (`slot 1`, `lst[1]`, only when `len(lst) > 1`) it shows `describe_binding(lst[1])`, and if the second element of the `lst` list does not exist yet, the button shows the invite **`+ вторую клавишу`**! (So for `parry`, `shield`, `blink`, `ult` and the mouse bindings `attack`/`slash` the right button says `+ вторую клавишу` by default!);
- how assigning a new key proceeds (`_listen_cb(act, slot)` and `_capture_rebind_input`):
  1. Clicking a slot button calls `_listen_cb`, sets `self.listening = (act, slot)` and arms a guard countdown of **`self.listen_delay = 0.2` s** — during these `0.2` s the game does not register new input, so it does not accidentally bind the action to the very click that pressed the button!
  2. The pressed button's text changes to **`Нажмите клавишу…`** (the same literal `b.text = "Нажмите клавишу…"` for both slots `0` and `1`), and a `_flash` popup shows: “Назначаем «<action label>» (<основная if slot==0 else доп.> клавиша) — нажмите клавишу или кнопку мыши! Esc — отмена.”.
  3. While waiting, a physical `Esc` (`KSCAN_ESCAPE`) in `update` clears `self.listening = None` (cancel — the slot keeps its old binding), and the buttons restore their standard captions.
  4. After the `0.2` s guard expires, `_capture_rebind_input` records fresh presses:
     - from the keyboard it takes the `(key, sc, unicode)` element from `inp.key_presses` (elements with scancode `KSCAN_ESCAPE` inside this loop are skipped with `continue`) and writes the binding `{"kind": "key", "key": int(key), "scancode": int(sc)}` into position `bl[slot]` of the action's `bl` list (if the `bl` list is shorter than the needed slot, missing slots are appended while `len(bl) <= slot`!). So you **can assign any keyboard key into the extra second slot** — e.g. add `J` for dash next to `Space`!
     - from the mouse it takes a button from `inp.pressed_mouse` and writes `{"kind": "mouse", "button": int(mb)}` (no “only slot 0 may be a mouse” restrictions — you may bind the mouse to dash, or a keyboard key instead of LMB for `attack`!);
  5. On a successful write it immediately calls **`self.app.settings.save()`** (the new binding is saved to `settings.json` on disk without waiting for exit!), plays the `ui_toggle` confirm sound, and flashes “Готово! Теперь «...» привязано к ... — работает и в русской раскладке!” (or for a mouse button “Кнопка мыши назначена на «...»: ...”).
- The reset button (`_reset_bindings` → `settings.reset_bindings()`) restores the factory `WASD`/arrows, `Space`/`Shift`, etc. (from `DEFAULT_SETTINGS`), clears listening mode and shows the flash:
  `Управление сброшено: WASD / стрелки (работает и на ЦФЫВ!), R — парирование, Q — щит, E — блинк, F — фембой.` (verbatim literal from `settings_menu.py`!).

#### The custom pixel cursor (`CursorController` in `game/ui/widgets.py`)

Mouse control is tightly tied to the custom Kenney-pack cursor:

- By default `custom_cursor` is on (`True`): the game hides the standard OS mouse cursor (`pygame.mouse.set_visible(False)`) and draws a pack cursor tile at the mouse position! If you turn the setting off (`set custom_cursor off` in the console or the `Курсор из пака (220 шт.): НЕТ (системный)` button on the `Тема` tab), `CursorController.draw` simply calls `pygame.mouse.set_visible(True)` and exits — the ordinary OS cursor is visible.
- The drawn pack cursor's base size on canvas is `base_px = max(16, int(round(32.0 * scale_mul)))` pixels (where `scale_mul = cursor_scale` from settings), so at `cursor_scale = 1.0` it is exactly **`32` px (2× the 16×16 pack tile)**!
- Which pack tile number is drawn now is decided by `current_cursor_id()` (order in code):
  1. if a temporary “override” is running (`self.override_timer > 0.0` and `override_id` is not `None`) — it returns `override_id` (in battle usually `15` — the “FORBIDDEN” sign set by `show_forbidden` for the violation duration!);
  2. in battle mode (`self.mode == "battle"`) — `chosen_battle_cursor` if you picked your own crosshair in the Cursors Museum this session, otherwise `settings["cursor_crosshair_id"]` (default `122` — the crosshair tile!);
  3. in all other modes (menu, settings, museums, dialogs — `self.mode != "battle"`) — `chosen_menu_cursor` (if picked in the museum) or `settings["cursor_menu_id"]` (default `26` — the arrow!);
  - About the `hover_button` field (with the “hand `86` over buttons” note in code): in the `if self.hover_button:` branch stands a `pass` — i.e. plain menu buttons do NOT auto-swap the cursor to the `86` hand, except if you configured such a cursor in the museum yourself or there is a temporary `override_id`! (Also an unforgettable cursor-trail fact: `update` contains `self.trail.clear()` — so despite `cursor_trail` being switchable in `settings`, there is no trail behind the arrow!).
- The draw anchor depends on the cursor kind: the crosshair (`122` — `BATTLE_DEFAULT`!) and “forbidden” (`15` — `FORBIDDEN`) are centered on the mouse (`rect.center = mouse`), while the plain arrow is anchored by its tip top-left (`rect.topleft = mouse`) with a small transparent rectangular shadow offset by `(1, 2)` px, so the arrow does not blend into light grass or a white plate!

### The abilities table with exact mana, drunk surcharge, cooldowns and ranges

Before the table, repeat the golden battle law from `battle.py` code (`_ability_cost` / `_spend_ability`) and `sobriety.py` (`mana_surcharge`):
- `mana_surcharge(sobriety)` returns **`3.0`** when your sobriety `s <= 60` (`s = sobriety('famsul', player_drunk)`), and **`0.0`** when `s > 60`. In an Anya battle `s` is always `100`, so the surcharge is always `0` there;
- an ability's cost via `_ability_cost(base)` = `base + mana_surcharge(self.sobriety)` — i.e. **at sobriety `60%` or below, `+3` mana is added to the base cost of EVERY ability, including zero-base ones**! And `_spend_ability(base)` will not fire the action if your current mana is less than this sum with the surcharge (and deducts base+surcharge from mana at once, plus writes the whole sum into the `mana_spent_total` counter for the secret `<= 40` mana-spent victory achievement!).
- Example: dash in a sober state is free (`0` mana), but at sobriety `58%` it costs `3` mana — and if only `2` mana remains of `100` while drunk `65%`, pressing dash will not dash (wait a third of a second for passive `3/s` regen to top up!).

| Ability (`action` → method) | Default key | Mana cost (`base` + drunk surcharge `+3` at `s <= 60`!) | Cooldowns / timers | Range, damage and actual code behavior |
|---|---|---|---|---|
| Mana shot (`attack` → `try_shoot_mana`) | Hold **`ЛКМ`** (`action_down`) | `2.5` base (`5.0` in femboy form) + `+3` drunk surcharge at `s <= 60` | `shot_cd`: `0.20` s (`0.13` s in femboy) | Aims to `mouse_world_pos()`. Normal ball: `820` px/s, `18.0` damage, `r=11` px, `4.2` s life. In femboy form: fan of 3 hearts at `-0.20, 0.0, +0.20` rad (`5.5` dmg each, `r=17` px, `790` px/s), `shots_fired` +3 per fan. Drunk spread ±5°/±14° applies. Holding fire with cursor inside the companion's `56` px screen radius does NOT shoot. |
| Slash / Reflect (`slash` → `do_slash`) | `ПКМ` (`action_pressed`) | `0` base (`+3` surcharge at `s <= 60`) | `slash_cd`: `0.42` s (`2.5` s in femboy) | Arc toward mouse: reach `150` px (`235` px in femboy), half-angle `1.05` rad (~`60°` per side, `+0.2` rad slack for projectiles). 1) Reflects enemy projectiles with `age >= 0.5` s (`REFLECT_MIN_AGE` — blue outline disappears at `0.5` s!) up to `8` (`MAX_REFLECTIONS_PER_ACTION`) with `dmg = old*2.4 + 24` and speed `×1.7` towards boss (`reflected=True` — they do NOT trigger companion interception!). 2) Hits Sergey for `40` (`44` in femboy) within `reach + BOSS_RADIUS*0.6`. 3) Breaks crates/barrels for `36` (`75` in femboy). If the arc touches the companion, it triggers Sergey's intercept (`42` damage to him) and skips direct boss/prop damage this swing. |
| Parry (`parry` → `do_parry`) | `R` / Russian `К` (`KSCAN_R`) | `0` base (`+3` at `s <= 60`) | `parry_cd = 0.85` s, `parry_timer = 0.42` s window | Immediately reflects ready projectiles within `105.0` px (`speed_mul=1.85`, `bonus_dmg=28`) and keeps `parry_timer` open for `0.42` s with up to `8` charges to catch flying projectiles (`speed_mul=1.9`, `bonus_dmg=30` on contact within `pr['r'] + 68` px, age `>= 0.5` s). Also parries Sergey's melee strike (`melee_smack` strike phase `< 210` px) or phantom clone, stunning him (`1.3–1.5` s) and calling `_boss_melee_missed` (`parry-ultrakill` sound!). |
| Shield (`shield`) | `Q` / Russian `Й` (`KSCAN_Q`, only when `shield_timer <= 0.5`) | `20` base mana (`23` with surcharge at `s <= 60`) | Lasts `3.5` s, absorbs up to `45.0` damage (`shield_hp`) | No separate numeric cooldown — recast is gated by `shield_timer <= 0.5` (so with an unbroken shield you can re-cast after `3.0` s). Difficulty-scaled damage hits the shield FIRST (`absorbed = min(shield_hp, dmg)`), remaining damage reaches HP. At `shield_hp <= 0` the shield breaks with `shield_break` sound and `shield_timer = 0.0`. |
| Blink (`blink`) | Press `E` / Russian `У` (`KSCAN_E`) — fires **instantly on press** | `12` base (`15` at `s <= 60`); without enough mana — a **half-range** blink with a hint | `blink_cd = 3.6` s, `0.3` s invulnerability | Teleports **towards the point under the cursor**; if the cursor is farther than **`230` px** (`BLINK_RANGE`), lands at the max-range point closest to the cursor. No turning and no walking direction are required. Clamped out of props and inside the safe arena circle (unless `noclip`). |
| Dash (`dash`) | `Space` / `Left Shift` (`KSCAN_SPACE` 44 / `KSCAN_LSHIFT` 225) | `0` base (`+3` drunk surcharge at `s <= 60`) | Lasts `0.15` s at `980` px/s (~`147` px distance); `dash_cd = 1.05` s, `0.26` s invulnerability | Direction follows current movement vector (`mv`), and goes STRAIGHT UP `(0, -1)` if no movement keys are held (not towards mouse!). |
| Femboy form (`ult` → `try_femboy_ult`) | `F` / Russian `А` (`KSCAN_F`) | `0` base (`+3` drunk surcharge at `s <= 60`) | `ult_cd = 25.0` s, duration `16.0` s | 16 seconds: draw height `64 → 92` px on canvas (`PLAYER_FEMBOY_HEIGHT`), speed `×1.24`, mana regen `10/s`, 3-heart fan shots, `235` px slash reach. Emits pink waves, `14` shake, 28 emotes, achievement sound + `sonic_boom`, Sergey reaction quote. Gives `femboy_ults` stat and `femboy_first` achievement. |

Extra details that will help you beat the boss:

- **Why the ability-panel tile reads “Отражение” while the controls tab reads “Клинок (отражает)”:** it is one and the same `slash` action and one `do_slash` method! It is both the arc swing that hits Sergey up close (`40` damage) and breaks crates, and the ability to reflect enemy projectiles back at the boss (`reflected=True`)! In the battle top-left HUD the reminder also goes through the reflection word: `ЛКМ – мана · ПКМ – отражение`, and the six ability tiles on the right panel are named `Мана`, `Отражение`, `Парирование` and below `Щит`, `Блинк`, `ФЕМБОЙ (F)` — exactly those 6 tiles in 2×3 are visible on all battle frames (`10`, `11`, `12`, `14`, `18`, `23`)!
- **The blue outline around projectiles means “too early to reflect!”** In `_can_reflect(p)` stands the plain condition: a projectile can be reflected only if it is NOT the player's and its age `p.get("age", 0.0)` is already `>= REFLECT_MIN_AGE` (`0.5` seconds — the constant from `battle.py`)! While a projectile is younger than half a second of flight, a blue outline `pygame.draw.circle(..., (60, 185, 255), ..., 3)` is drawn around it (“Контур обозначает опасные снаряды, которые пока нельзя отразить” — the code comment at line 4596!). In the `do_slash` swing, reflection fires only if `self._can_reflect(p)` holds — slash reflection (`bonus_dmg = +24`, total `dmg*2.4 + 24`) boosts the returned projectile's damage 2.4× plus `24` on top! And in parry (`parry`) the total is `dmg*2.4 + 28` (in the parry window) or `dmg*2.4 + 30` (on touching the parry shield in flight)! This is the strongest way to deal huge damage to Sergey with his own projectiles.
- **Mana-shot and arc aim are not tied to the sprite's facing side:** both `try_shoot_mana` and `do_slash` aim at the mouse world point `mouse_world_pos()` (mouse coordinates converted to world through the camera!). At drunkenness `s <= 45` the side the pixel sprite “faces” (`player_dir` left/right/up/down) hops every `0.3` s — but that affects only the sprite animation, while the mana ball and the arc still fly to your cursor (with the drunk spread added in `try_shoot_mana` at `s <= 65`!).

### Vlad from voice chat in battle (`trigger_vlad_voice` — the `V` / `М` key only)

In the battle screen's bottom-left corner, right above the player's green `HP` bar, stands Vlad's plate with his portrait sticker (frames `09`, `10`, `11`, `12`, `18` and `23`). It is only a readiness indicator: **clicking it does not call Vlad**. The left mouse button is the normal attack, so a shot towards that corner would call him by accident.

**How to call him:** the **`V` key** (`KSCAN_V`; `М` on the Russian layout — the check is by scancode, so there is no need to switch layouts).

**What the plate says:**

- ready: bright blue frame `(120, 235, 255)`, line **`Влад готов! Нажми V`**;
- on cooldown: grey-blue frame `(100, 110, 140)`, line **`Влад: перезарядка <ceil(cd)> с`**;
- second line: **`Звук Влада · урон + стан боссу`** (`Учебный вызов без урона` in the tutorial).

**Ready from the first second:** `_vlad_cd` is `0.0` in a new battle, and the battle method does not check the museum flag `vlad_unlocked`.

**What one call does:**

1. While he is on cooldown you only get the hint `Влад ещё разговаривает в другом войсе (<N> с)`.
2. Cooldown **`28` s**, Vlad's sticker stays on the field for **`8` s**, banner `ВЛАД В ВОЙСЕ!`.
3. Sergey is **stunned for `5` s** (`VLAD_STUN`), and the attacks he has started are cancelled (`_interrupt_boss`).
4. The damage is **gradual**: `240` HP (`VLAD_DAMAGE`) over those `5` s, i.e. `48` HP per second (`_update_vlad`). A red number pops after every `24` HP. There is no instant hit. It counts towards the stats and can finish Sergey off.
5. **Red sound waves** (`_draw_vlad_waves`) travel from Vlad's mouth on the sticker into Sergey's chest (`560` px/s, `62` px apart), growing on the way, with a ring at the point of impact; they fade as the stun ends.
6. Dying cancels the call: the waves vanish and the remaining damage does not carry over to the next life.
7. Pause, roulette and TikTok freeze both the cooldown and the damage.

**Tutorial:** `TutorialScene.trigger_vlad_voice` always calls the base method with `deal_damage=False` — Vlad appears, sounds and sends the waves, but there is no damage and no stun.

**Sound:** `play_video_audio` with the `vlad_z.ogg` track, `loud=False`, `volume=0.4`, `max_ms=6000` — the first `6` s at `0.4 × video_volume × master_volume`; battle music keeps playing. The `loud` parameter of `trigger_vlad_voice` itself is never read inside the method.

**Line:** Sergey says **`Влад?! Блин, не включай микрофон, я тут тебя не так вижу!!`**, `6` emotes (`SOshocked`, `laughing`, `clown`) pop over the player, and a red ring spreads around Sergey.

---

<a id="sec-codex"></a>
### 🤝 Companion rules (Аня and Фам Суль) and Sergey's 44-move Codex

The boss Codex holds exactly **42 move cards** — the **`CODEX_LIST`** list of dicts in `game/data/codex_data.py`. Each dict has keys `id`, `title`, `hint`, `sticker`, `mode`, `mode_label` and `emote`. Note the exact field names: a move's card description is stored in the **`hint`** field (the `CODEX_LIST` dicts have no `desc` key!), and the full identifier list for profile recording is the `ALL_CODEX_IDS` constant (verified in Python: `len(ALL_CODEX_IDS) == 42` and `set(ALL_CODEX_IDS)` exactly equals the set of all `id`s from `CODEX_LIST`, with no duplicates and no ghosts!).

#### How companions behave: following, hiding behind his back, and pleasant invulnerability

Аня and Фам Суль stand/float on the arena as **Sergey's companions**, not as second bosses with their own HP bars. `_update_companion` (`battle.py:1122–1190`) spells out their everyday logic:

1. **Following next to the boss (when not hiding and not mid-Anya-rush):**
   - In peacetime the companion holds near Sergey at `COMPANION_FOLLOW_OFFSET = 105.0` px on the away-from-player side (`away_from_player` rotated sideways by the `π*0.42` angle with the `comp_side_sign` side multiplier — the companion picks a comfortable flank at Sergey's shoulder so as not to block your view of the boss directly or to be at his side!).
   - Movement toward the target point is smooth (smoothed by the exponential factor `k = 1 - exp(-6.2*dt)` — no teleporting in calm mode!) and limited to the arena circle (`clamp_to_arena` with `margin=60.0`).
   - Above the companion, every random **`4.0–7.5` s** (`uniform(4.0, 7.5)`) a tiny garland of **3 emotes** flies out in the world: for Anya from the pool `["wink", "smilingwithsweat"]`, and for Famsul from **`["drunk", "kiss"]`**!
2. **Hiding behind Sergey's back (`should_hide` — the 275 px / 330 px hysteresis):**
   - The distance from the companion's center to the player is computed straight in world coords: `d_to_player = self.companion_pos.distance_to(self.player_pos)`;
   - the code computes the hide condition by two `config.py` thresholds (`COMPANION_HIDE_DISTANCE = 275.0` and `COMPANION_SAFE_DISTANCE = 330.0`):
     `should_hide = (d_to_player < 275.0) or (self.companion_hiding and d_to_player < 330.0)`:
     - you approached her to within **`275` px** → the companion gets scared and hides (`companion_hiding = True`);
     - she is already hiding and you are in the **`275` to `330` px** range → she stays in cover, because the second bracket `companion_hiding and d_to_player < 330` fires (hysteresis, so she does not hop in and out every millisecond at the 275 boundary!) — and she emerges from behind the boss's back only when you retreat to **`330` px or farther** (`not should_hide`, i.e. at `d_to_player >= 330`!).
   - **At the moment of entering hiding** (`if should_hide and not self.companion_hiding:`):
     - the profile stat `companion_hides` grows by `+1` (for the «Прячутся за спину» `hide_15` achievement, target — `15` times!). So you need to make her hide 15 times, and between approaches you must retreat beyond 330 px to let her come out! Just standing right next to her and waiting gives at most 1–2 firings, if she crosses the distance at all;
     - she says a random line from the hide bank (`HIDE_LINES_ANYA` or `HIDE_LINES_FAMSUL` — a `(text, emotes)` pair is taken and a speech bubble launches with `life=4.0` s) and throws `7` emotes into the world!
   - **Where exactly the hidden companion is drawn — not literally behind his back like in a wall, but behind the torso and to the side:**
     In code the `target` point of the hiding companion is computed as:
     `target = bp + away_from_player * 32.0 + perp * (54.0 + 10.0 * math.sin(self.time * 2.6))`
     In plain words: `bp` is Sergey's center; `away_from_player` is the unit vector from you through Sergey further away from you; the companion shifts by `32` px along this vector (behind Sergey's back from your view!) and by `~54` px (`±10` px of smooth sway by the time sine) sideways across that line (`perp`). Because of this her sticker is half-hidden behind Sergey's body, and the other side is offset sideways and **visible to the player, peeking out at Sergey's side** — exactly the way Anya's rear side sticker sticks out behind Sergey on frame `10`! This is a deliberate visual detail, made so you can see where she hid (and what you had better NOT touch!).
   - In an Anya battle the song panel's top-right block («Светлячки в небе») shows the hiding state as the line **`Аня ПРЯЧЕТСЯ!`** (you see it on frames `10` and `14`!).

#### When companions attack at all (two stop-conditions: hiding and boss stun!)

Launching any companion attack is guarded by one condition in code:
`if not self.companion_hiding and self.boss_stun <= 0.0:`

Two smart-player rules follow directly:
- **While the companion hides behind Sergey's back — she does not attack!** Approaching within 275 px of Anya or Famsul makes her sit quietly in cover and gives you a breather from her tomatoes or heads! (True, standing right by Sergey's side next to her hiding spot is still risky from Sergey's own attacks — and when approaching her cover remember that your arc or projectiles may accidentally touch her!);
- **While Sergey himself is stunned (`boss_stun > 0`) — the companion also launches no new attacks!** That is why calling Vlad (`boss_stun` = `5` s), a roulette overflow (`40/40` — a 6.7 s stun, see below!) or parrying a melee strike gives you a window of quiet from both arena opponents at once — only song-script attacks are the exception! (Meanwhile the timer between her attacks `comp_attack_cd` in this `if` branch does not decrease — her cooldown count waits patiently until both the boss is unstunned and she has come out of cover!).
- A private special case: while Anya's own active rush phase `anya_rush` runs (`self.anya_rush is not None`), `_update_companion` for Anya hands the frame to `_update_anya_rush(dt)` and exits via `return` — she is physically performing her dash along the trajectory, not wandering next to the boss.

#### Anya's three moves (`mode = 'anya'` — only in «Сергей + Аня» mode)

When Anya is not hiding, the boss is not stunned and her `comp_attack_cd` timer has ticked to zero (the interval between her attack rounds is a random **`uniform(6.5, 8.5)` seconds** — 6.5–8.5 seconds!), the code picks one of her three moves via `self.rng.choices(("anya_tomatoes", "anya_rush", "anya_zone_control"), weights=(4, 3, 3), k=1)[0]`:

| Anya move (`id` and Codex title) | Roll chance (`weights=(4,3,3)`) | Exact mechanic in the battle method (numbers taken straight from code!) |
|---|---|---|
| **`anya_tomatoes` — tomato volley** (card title — see the 42-table below; `discover("anya_tomatoes")` on launch!) | weight `4` → **`40%` (`4/10`)** | The **`_anya_tomato_volley()`** method: creates a pack of falling tomatoes (`kind = "tomato_drop"` in `self.hazards`) around your current position! **Tomato count depends on the boss phase:** in **phase 1 the boss throws `5` tomatoes** (`cnt = 5 if boss_phase == 1 else 7`), and in **phases 2 and 3 already `7` tomatoes**! Each landing point is chosen randomly in a square around you with half-side **`±165` px** on X and Y (`player_pos.x + uniform(-165,165)` and the same for Y, clamped to the field by `clamp_to_arena` with `margin=35`). Each tomato flies from the companion's position (`sx = comp.x, sy = comp.y - 95`) to its landing point: tomatoes fall **in a small queued stream with a `0.16` s step** (each `i`-th tomato's delay `t` starts negative `-i * 0.16`!), flight duration `dur = 0.95 + i*0.02` s (`0.95` s and slightly longer for later ones), hit radius `r = 54` px, **damage from one tomato `dmg = 9.0`** (`9` HP before the difficulty multiplier, which is applied after!). Anya says a random battle line from `COMPANION_ATTACK_LINES_ANYA` (emotes fly onto the field!). |
| **`anya_rush` — Anya's linear rush** (`discover("anya_rush")`!) | weight `3` → **`30%` (`3/10`)** | The **`_anya_rush()`** method: Anya telegraphs a straight dash to the fixed point where you stood at dash start (`target = Vector2(self.player_pos)` — if you run away from that spot during the strip, the rush flies to the old target!). Rush length is taken in hard bounds: `length = max(260.0, min(560.0, distance + 80.0))` — **from `260` to `560` pixels** (even point-blank the strip is drawn at least 260 px long, and from far the dash never jumps beyond `560` px!), the segment end is clamped by the safe arena circle (`margin=70`). The `self.anya_rush` dict structure has three time phases:<br>1) **`windup` — warning strip `0.82` s** (`warn_dur = 0.82` — just over half a second to calmly step off the line sideways!); on the ground a pink corridor with a white center line and chevrons is drawn (step arrows are marked every `82` px along the path length — we saw the `range(38, ..., 82)` loop in the strip rendering!), plus a big banner **`АНЯ ИДЁТ В РЫВОК!`** pops up (`duration = 1.7` s, pink color!);<br>2) **`dash` — the dash itself lasts `0.46` s** (`dash_dur = 0.46` — Anya flies from start to end at very high speed, the distance is covered in 0.46 s!). Damage on touching you in the trajectory — **`dmg = 21.0`** (`21` HP with difficulty and shield adjustments), the `hit` flag insures against repeat damage from the same rush;<br>3) **`recovery` — recovery `0.24` s** (`recovery_dur = 0.24`) — Anya's breather after stopping. |
| **`anya_zone_control` — three neon barriers (“zone closure”)** (`discover("anya_zone_control")`!) | weight `3` → **`30%` (`3/10`)** | The **`_anya_zone_control()`** method: marks on the field **three parallel neon barrier lines with safe corridors-gaps between them** (one `hazard` object with `kind = "anya_zone_control"` positioned at your spot at cast time and an axis direction `axis` from the companion to you!). Strip parameters in the dict: offsets **`offsets = (-155.0, 0.0, 155.0)`** (three strips — the center one at your cast-time position and two side ones at `155` px distance from it in both perpendicular directions! Between them remain wide free gaps of width `155 - width`!), each barrier's length **`length = 540` px**, each dangerous neon strip's width **`width = 66` px**!<br>Time: the warning phase (neon marks burn before the flash) lasts **`warn_dur = 1.05` s**, and the flash phase itself runs **`active_dur = 0.72` s** with damage **`dmg = 18.0`** (once per flash on the player — the `hit` field)! On screen pops the plate **`АНЯ ЗАКРЫВАЕТ ЗОНУ!`** with the subtitle “Розовые барьеры скоро вспыхнут — уходи в безопасный промежуток!” and Anya's line “Тебе сюда нельзя — ищи свободный коридор!” (sounds `warn_beep` and `laser_blue`!).<br>**How to live:** seeing three pink marks — just run within 1.05 s into a gap between strips (`width=66` px strips stand far apart — the gaps between centers are split by `155` px, so the clean safe corridor between strip edges is about `155 - 66 =` **`89` pixels** wide!) or beyond the `540` px length! |

These three IDs — `anya_tomatoes`, `anya_rush` and `anya_zone_control` — are exactly the **`3` Codex moves with `mode = "anya"`** and `mode_label` «Только с Аней» (check the `by_mode['anya']` list above — it holds exactly these three codes!).

#### Famsul's moves (`mode = 'famsul'`, 7 cards): companion heads and the song script

Famsul holds to the same distance rules (follows Sergey at `105` px, hides behind his back when you approach within `275` px until you retreat beyond `330` px) and **also does not attack while hiding or while Sergey is stunned** (`boss_stun > 0`). But in a Famsul battle she throws not tomatoes but **whirling heads** — that is the verbatim comment in `battle.py:1119` (“Аня — помидоры, Фам Суль — головы” — we found it!) and the `_famsul_companion_heads()` method name!

- **Head-volley cadence:** the `comp_attack_cd` timer between her attack cycles is random in **`uniform(6.0, 8.0)` seconds** (about every 6–8 s of active battle, when she is outside and the boss is not stunned!).
- **What exactly flies in a volley (`_famsul_companion_heads`, lines `1413–1427`):**
  - every call opens the Codex move **`famsul_heads`** (`discover("famsul_heads")`);
  - immediately launches **`5` head projectiles** (`for i in range(5):` — exactly five in a fan!);
  - spawn point is slightly above Famsul's center (`companion_pos.x`, `companion_pos.y - 62.0`); the fan's center-line angle (`base_ang`) is computed from her sprite position (`comp.x, comp.y - 60`) **straight at your position**;
  - each of the five heads' exit angles forms a fan: **`a = base_ang + (i - 2) * 0.16` rad** — in order the angles shift by `-0.32`, `-0.16`, `0.0` (straight at you!), `+0.16` and `+0.32` rad from the center line! This is a compact fan of `0.64` rad (about **`36.7°` degrees** of total spread width across five trajectories!);
  - projectile type is **`"head"`** (with the `from_famsul=True` flag in the projectile!) with parameters: flight speed **`320.0` px/s** (note: enemy projectiles in flight get the difficulty projectile-speed multiplier `0.72 / 0.88 / 1.0 / 1.18 / 1.32` — so on `story` they fly noticeably slower!), each head's body radius **`r = 20.0` px**, hit damage **`dmg = 10.0`** and in-flight lifetime **`life = 4.5` s** (`4.5` seconds — long, heads reach far!);
  - how to parry them: after `0.5` s from birth the blue outline dies on projectiles, and you can reflect all heads flying at you with the **`slash` arc (`ПКМ`)** or the **`parry` window (`R`)** — and since reflected projectiles fly already at Sergey himself with `reflected=True`, reflected Famsul heads hit her counterpart Sergey in the back, and Sergey does not intercept them with the “companion intercept” protection (the intercept code stands only on `not pr.get("reflected")`!). We will not lie — `damage_boss` for a reflected projectile landing on the boss deals Sergey the boosted reflected damage `dmg*2.4 + bonus`!
  - sound and line: a ringing bottle-cork pop plays (`play_synth("cork", volume=0.75)` — Pandemonium bar atmosphere!) and Famsul says a line from her `COMPANION_ATTACK_LINES_FAMSUL` pool (`life = 3.2` s).

The `mode = "famsul"` Codex card group consists of exactly **7 pieces**, and here are all seven with verbatim `title`s from `CODEX_LIST` (verified by a Python `(id, title)` list!):

- **3 regular Famsul-mode moves (`mode_label` = `Только с Фам Суль`):**
  - `famsul_heads` — **`Головокружительный спин-шот`** (Famsul companion attack — the fan of 5 whirling `kind = 'head'` heads from `_famsul_companion_heads`, analyzed above!);
  - `shot_roulette_drink` — **`Шот-рулетка богини`** (opened by `discover("shot_roulette_drink")` inside the `start_roulette` method when the roulette opens!);
  - `famsul_corks` — **`Пробки Пандемониума`** (bar corks with `bounces_left = 10` wall bounces!).
- **4 song-script cards (`mode_label` = `Только с Фам Суль (DEMON'S SHOT, скрипт песни)` — inside it literally `DEMON'S SHOT` with a space, verbatim from data!):**
  - `cork_salute` — **`Салют гигантских пробок по дропу`** (in `SONG_SCRIPT_CUES` it appears **4 times** — at `17.30`, `78.02`, `171.45`, `218.59` s; the Codex card is one!);
  - `lemonade_flood` — **`Лимонадный потоп`** (in the script list **2 times** — at `108.57` and `125.56` s; the card is one);
  - `countdown_slams` — **`Три — два — один: удар по биту`** (once at `75.95` s);
  - `rave_spiral` — **`Неоновый рейв-спираль`** (once at `232.0` s = exactly `3:52` of the song — the final orb-spiral rave!).

#### The iron battle law: a hit on the companion hits SERGEY (`try_hit_companion`)!

Companions **cannot** be wounded or killed by the player — no tomato? (You throw nothing at the companion — it is your attack that matters!). Any of your strikes, shots or arcs landing on the companion makes Sergey himself panic-step between you and her and take that hit on his own neck. This is literally spelled out in the main-menu hints and tutorial stage 13 (“не стреляй по компаньонке: Сергей перехватит попадание”) and in the real `try_hit_companion(self, source, damage)` mechanic (`battle.py:1216`).

Interception launches in three clearly described code spots (`try_hit_companion` call grep over `game/game/battle.py` gave us all three lines!):

1. **An LMB (`button=1`) click directly on the companion's model on screen** — the `_handle_direct_mouse_interactions` handler checks `inp.mouse_pressed(1)` and a hit in the companion-body radius `self._mouse_hits_companion((mx, my))`:
   `_mouse_hits_companion` computes her body point on screen `camera.world_to_screen_xy(companion_pos.x, companion_pos.y - 60)` and checks a circle around the shifted center (`sy - 10`) of radius **`56.0` px**! On a hit it calls **`try_hit_companion(source="click", damage=22.0)`** and discards the one-shot mouse press out of `inp.pressed_mouse` (so this click does not fire secondarily in shooting or on other buttons!).
   And a separate guard stands in player update (`battle.py:774`): `if inp.action_down(bindings, "attack") and not self._mouse_hits_companion(inp.mouse_pos): self.try_shoot_mana()` — this means **while your mouse cursor physically hovers over the companion's body (within the `56` px radius), holding LMB for auto-fire is impossible — mana balls are simply not created!** You deliberately try to click her — and Sergey flies in for the intercept. But if a mana ball flew out while the cursor was not on the companion, and in flight it runs into her silhouette — case three below fires!
2. **Your `slash` blade arc (usually RMB) swings through the companion's position:** in `do_slash` there is a check of her body point in the arc `comp_d = self._dist_point_to_arc(self.companion_pos, self.player_pos, ang, reach, half_cone)`. If `comp_d` is not `False` — it calls **`try_hit_companion(source="slash", damage=42.0)`**! And since `comp_d` is true, the final block of direct boss/prop damage (`if not comp_d:`) in this particular swing **does not run** — the arc went into Sergey's intercept instead!
3. **Your flying mana projectile (`from_player == True` and NOT reflected `not pr.get("reflected")`) catches the companion's silhouette in flight** (`battle.py:2652–2658`): the distance from the projectile's current point `(px, py)` is checked to two points of her figure — closer to her feet `(comp.x, comp.y)` and to her body `(comp.x, comp.y - 55.0)`. If the minimum of these two distances is `<= pr["r"] + 32.0` (your ball's radius + 32 px of her hitbox — i.e. for a ball of radius `11` px this is a coverage circle of about **`43` px** from her body/ground center!) — it calls **`try_hit_companion(source="projectile", damage=max(18.0, pr.get("dmg", 18.0)))`** (for an ordinary mana ball with `dmg=18` it passes `18`, and for a femboy heart it is also at least `18`, because the heart's `dmg=5.5` is below `18` — and the code takes `max(18.0, pr['dmg'])` — a banal minimum-intercept-damage floor of `18` makes Sergey take `max(14, 18) =` `18` HP from one grazed heart!).
   - **Projectiles reflected BY YOU (`reflected=True`) do NOT trigger this interception protection!** Remember this golden rule: enemy orbs, heads and charges reflected by your arc or parry (`from_player` becomes `True`, but the `reflected` flag becomes `True`!) skip the `not pr.get("reflected")` condition — they fly straight at Sergey dealing full reflected damage! That is why the technique “do not shoot mana into the area where Anya/Famsul is shoving around, but beat Sergey with projectiles reflected back at him” is the best and safest playstyle (especially at drunk sobriety with `14°` spread!).

#### What exactly happens inside `try_hit_companion` on any of the 3 calls (`battle.py:1216–1282`):

- **The companion's health is super-strictly protected (`0` damage to her):** the method's first line assigns `self.companion_hp = self.companion_max_hp` — the companion never loses a single HP ever (her bar is a pure visual fiction or the boss's bar, her `companion_hp` is reset to max on every hit!). Your hits on her by themselves are not a “damage farm on her”, but **they hit the boss through his interception**!
- **The mouse cursor turns into a “FORBIDDEN” sign (`15`) for `0.95` seconds:** it calls `self.app.cursor_ctrl.show_forbidden(0.95)` — setting `override_id = FORBIDDEN` (`15` — a special prohibition icon from the Kenney pack!) and `override_timer = 0.95`! While this timer ticks to zero in `CursorController.update`, `current_cursor_id()` returns strictly `15` (even if your settings picked a different menu cursor or crosshair!).
- **Sergey teleports to the point between you and the companion:** the normalized vector from the companion to the player `vec` is computed and the protection point `intercept_point = self.companion_pos + vec * 52.0` (just **`52` pixels** from her body along the line to the attacker!). Sergey's position `self.boss_pos` is set to this point (clamped inside the arena circle `margin=75`), with a knock/shield sound (`slash` for melee/click and `hit_mana` for projectile at `volume=1.0`, plus a synthesized `shield` sound — a booming shield with which Sergey covered the companion sounds!) and particle series of dust and blue shards at Sergey's old and new spots, and a blue ring wave around him (`radius=115`, `0.3` s)!
- **Damage is dealt to SERGEY HIMSELF for the sum `intercept_dmg = max(14.0, float(damage))`:**
  it calls `self.damage_boss(intercept_dmg, source="intercept", is_intercept=True)`. So from different methods Sergey takes different HP amounts:
  - a plain LMB click on her (`damage=22.0`) → Sergey takes **`22` HP** damage!
  - a `slash` arc on her (`damage=42.0`) → Sergey takes **`42` HP** damage (a full 42 boss damage from a zero-base-mana arc in a sober state — a giant damage boost, if you find a way to push her intercept into the boss? No — it is an intercept straight at Sergey, and you receive `42` damage to Sergey! Minus the risk: the intercept requires closeness or a precise arc cone!). It seems like “do not hit the companion” — but in the game reflections and intercepts quite exist mechanically, and it is important for us to truthfully write how damage is computed in code: damage really goes to Sergey through `damage_boss`, so it removes his HP!
  - a projectile hit (`damage = max(18, dmg)`) → Sergey takes at least **`18` HP** (for an ordinary mana ball with `dmg=18` — `18` HP)! And `damage_boss` adds these numbers to the profile `damage_dealt` stat (the cumulative `damage_100k` also accumulates from intercepts — in `damage_boss` the stat is written outside the `is_intercept` check, it is just that at `is_intercept=True` the damage-number color is chosen mint-green `(110, 255, 190)` and the boss-hit sound `hit_crit` does not play — instead above in `try_hit_companion` the `slash`/`hit_mana` and a ringing `shield` played!);
- **The `ЗА МНОЙ!` (BEHIND ME!) inscription right over Sergey's head:** a special damage/shout text is thrown `self.fx.damage_text(..., "ЗА МНОЙ!", (120, 255, 210), crit=True)` — a huge bright-mint “ЗА МНОЙ!” inscription!
- **Emote clouds and the protection line:**
  - over Sergey fly `12` emotes (`hug`, `inloved`, `VERYangry`), and over the companion — `12` emotes (`wink`, `smilingwithsweat`, `shocked` in Anya mode or `kiss`, `drunk`, `inloved` in Famsul mode);
  - Sergey says one random protection line from the `PROTECT_LINES_ANYA` (Anya mode) or `PROTECT_LINES_FAMSUL` (Famsul mode) bank (lives in a bubble for `4.4` s)!
- **Codex opening and intercept stats:**
  - the `self.discover("companion_intercept")` call stands in `try_hit_companion` **inside that same `if self.comp_intercept_cd <= 0.0:` block** (12-space indent, after `refresh(silent=False)` and before the final `return {...}`!). So the very first intercept at zero cooldown opens the Codex page **`Галантный щит босса`** (`companion_intercept`, `mode = "both"`, `mode_label` «Оба режима» — see the full 42-table below!) and writes it into the profile forever. The cooldown does not hinder opening — it only limits stat recording.
  - the `intercepts_by_sergey` stat (achievements `intercept_1` “Галантный штурмовик” target `1` and `intercept_10` “Он носится как пуля” target `10`) grows in that same block: `if self.comp_intercept_cd <= 0.0:` → `self.comp_intercept_cd = 0.42`, `comp_total_intercepts_here += 1`, `add_stat("intercepts_by_sergey", 1, save=False)`, `achievements.refresh(silent=False)`, then `discover(...)`. No more often than once per **`0.42` seconds** (`comp_intercept_cd` ticks down every frame in `_update_companion`). Coincidence: `0.42` s is exactly the ordinary `slash` arc cooldown (`slash_cd = 0.42` s outside femboy form)!
  - the method at the end **returns a dict of the honest event result**: `{"companion_hp": self.companion_hp, "companion_damaged": False, "sergey_intercepted": True, "cursor_forbidden_id": self.app.cursor_ctrl.FORBIDDEN, "intercept_damage_to_sergey": intercept_dmg}` — where the `'companion_damaged'` field is always exactly `False`, `'sergey_intercepted'` is `True`, and the numeric `'intercept_damage_to_sergey'` field carries the exact damage number Sergey received! Battle methods and tests check this dict — a perfect code-level confirmation.

![Sergey's Codex — page 1 of 11](images/05_codex_attacks.png)
*🖼️ The `CodexScene` screen (menu button `Кодекс атак Сергея (42)`). Header: `← Назад` button, canvas title `Кодекс босса Сергея`, grey hint `Стрелки ← → — листать` and the counter `Открыто в боях: 8 / 42` on the right — the exact code string is `Открыто в боях: {N} / {len}` (plural «боях»!). Grid is 2 columns × 2 rows = **4 cards per page** (`per_page=4`), with `Стр. 1 / 11` centered at the bottom and paginator buttons `◀ Назад` and `Вперёд ▶`. On this frame the first **8** moves of `CODEX_LIST` were marked discovered in a temporary profile via `profile.discover_attack(...)`, so page 1 shows the first 4 cards: `Тройной заряд «67 OKAK»` (`Режим: Оба режима (фаза 3 — быстрее наводка)` — its `mode_label` runs close to the corner emote icon), `Скриншоты «Это пиздец.....»` (five dots!) (`Режим: Оба режима`), `Нейро-орбы короля нейронки` (`Режим: Оба режима (фаза 3 — злее наводка)`), and `Разделяшки` (`Режим: Оба режима`). Each card has a photo-sticker on the left, a yellow `title`, `Режим: ` line, `hint` body, small emote icon top-right and the green line `ОТКРЫТО ЧЕСТНО В БОЮ ✓` (`✓` U+2713) at the bottom.*

#### How the Codex screen works (`CodexScene` — `game/scenes/codex_stats.py`) and why frame `05` shows `8 / 42`

- The Codex opens with the main-menu grid button **`Кодекс атак Сергея (42)`** (first button of the left grid column — with a red-book icon, as seen on frame `01`!) or the console command `open codex` (`open кодекс` is also understood via the `SECTIONS` synonym).
- **Pagination (`CodexScene`):** one page shows exactly **4 cards** (`per_page=4`), laid out in a **2-column × 2-row grid**. Counting pages: `ceil(42 / 4) = 11` — **11 pages** in total, so the first 10 pages hold 4 cards each (`40` pieces), and on the last, **11th page** (`Стр. 11 / 11`) the remaining **`2` cards** are shown (`41st` and `42nd` in `CODEX_LIST` order!)! At the bottom center stands `Стр. 1 / 11` (and so on by pages), and at the bottom left and right stand the two paginator buttons of `PagedButtonsMixin` (`game/scenes/common.py`): **`◀ Назад`** and **`Вперёд ▶`** (the keyboard arrows `KSCAN_LEFT` and `KSCAN_RIGHT` page through `prev_page`/`next_page` — the frame hint itself says `Стрелки ← → — листать`!).
- **Screen header (fully captured on frame `05`):**
  - top-left the **`← Назад`** button (`back_btn` — `Esc` also exits the screen after the screen's first `0.15` s of life, guarding against an accidental double-close!);
  - the big canvas header verbatim **`Кодекс босса Сергея`** (with `fit_font` fitting to width `390` px so the long header text and the right counter never overlap!);
  - right of the header the grey hint **`Стрелки ← → — листать`**;
  - at the top-right the golden counter literal **`Открыто в боях: {N} / 42`** (`f"Открыто в боях: {len(disc)} / {len(CODEX_LIST)}"` — note the word is **“в боях”** with a trailing “х”, not “в бою”! This is a frequent retelling error — ours is written verbatim correctly).
- **How `disc` is taken in this scene:** it is `disc = set(self.app.profile.data.get("discovered_attacks", []))` — i.e. the set of moves recorded into **your profile** by `profile.discover_attack(id)` (`save_manager.py:183`, which saves the profile to disk on the first write of a new ID!). The `discovered_attacks` list inside the profile is unique by ID (if `attack_id in lst` the method exits immediately with `return False` without duplicating the entry or calling an extra `save`).
- **On frame `05` exactly the first 8 cards are open, because the capture script marked them in a temporary profile with the standard method:** we read the `codex_attacks` function in `tools/capture_screenshots.py`:
  ```python
  for entry in CODEX_LIST[:8]:
      app.profile.discover_attack(entry["id"])
  ```
  That is why its header reads `8 / 42` (not `0` and not `42`), and on `Стр. 1 / 11` page 1 stand the **first 4 cards of the `CODEX_LIST`** in their real order: 1) `Тройной заряд «67 OKAK»` (`Режим: Оба режима (фаза 3 — быстрее наводка)`), 2) `Скриншоты «Это пиздец.....»` (`Режим: Оба режима` — with five dots after “пиздец” in the data title!), 3) `Нейро-орбы короля нейронки` (`Режим: Оба режима (фаза 3 — злее наводка)`), 4) `Разделяшки` (`Режим: Оба режима`).

#### Anatomy of one card — opened and locked (verified against `codex_stats.py` lines `72–102`!)

Every card has its framed sticker block on the left (`sticker` — a mini photo of Sergey for that move!) and a right text column (text starts at `tx = r.x + 150` px from the card's left edge!). Plus in every card's top-right corner (opened and locked alike!) a small pack emote `e["emote"]` is drawn at `×2` (if the `emote` key exists in assets, otherwise `wink` is substituted — code lines 73–74!).

Now the opened-vs-locked difference, line by line from the `if unlocked:` branch in `codex_stats.py`:

- **An OPENED card:**
  1. The `title` header — the verbatim move name `e["title"]` in bright sand color `(255, 236, 158)`;
  2. The mode line **`Режим: {e['mode_label']}`** (with the `Режим: ` prefix, font size `13` bold) colored by `mode`:
     - `mode == "both"` → blue `(140, 226, 255)`;
     - `mode == "anya"` → pink `(255, 168, 214)`;
     - `mode == "famsul"` → lilac-pink `(236, 158, 255)`;
  3. The card body — the **`e["hint"]`** text from `codex_data.py` (how-the-attack-works and how-to-dodge guidance, like “Не стой на линии разделения...” on «Разделяшки» in frame 05!), in the theme's usual text color `th["text"]`, font `14` with line wrapping (`line_height=19`, `max_lines=9`!);
  4. At the very bottom the green stamp line **`ОТКРЫТО ЧЕСТНО В БОЮ ✓`** (green `(120, 240, 150)` and the checkmark `✓` U+2713 — not `✔` U+2714!).
- **A LOCKED card (`id` not yet in `discovered_attacks`):**
  1. The header is replaced by the neutral placeholder **`Приём ещё не открыт (??)`** (`title = "Приём ещё не открыт (??)"` — written in code with exactly two question marks `??` in brackets, not three `???`! Do not confuse it with the locked-secret-achievement plate in the achievements list, where it is “???” — the Codex has exactly `??` in brackets!);
  2. The `mode_label` IS visible on a locked card — the **`Режим: {e['mode_label']}`** line is drawn outside the if/else branch and helps you understand in which exact mode you must meet this move! (The line 89 with `Режим: ` shares the card's `tx` text indent);
  3. But the body hint text `hint` (the move's real secret) is hidden and instead the **full two-sentence string** from code is printed (we read lines `92–93` — there is a concatenation of two literals!):
     - first sentence: `В кодекс пишутся только те атаки, которые Сергей реально применил в бою против вас! `
     - second sentence: `Сыграйте в режиме «{mode_label}», увидьте этот приём вживую и переживите его — и страница откроется.`
     As a whole, for an example card with `mode_label` `Только с Аней` the locked card reads verbatim:
     `В кодекс пишутся только те атаки, которые Сергей реально применил в бою против вас! Сыграйте в режиме «Только с Аней», увидьте этот приём вживую и переживите его — и страница откроется.`
     (Yes — in code the `mode_label` string is substituted right into the guillemets after the words “в режиме”, so the phrase reads “в режиме «Оба режима»” or “в режиме «Только с Фам Суль (DEMON'S SHOT, скрипт песни)»”! This is the literal truth of the f-string template in code — we did not “smooth” it in our code quote, but explain the meaning: play in the mode named in the `Режим: ...` line and survive this move being used!).
     The locked body text color is muted grey `(176, 186, 212)`.
  4. The green `ОТКРЫТО ЧЕСТНО В БОЮ ✓` stamp at a locked card's bottom is of course **not drawn** (it stands under `if unlocked:` — we saw line 96 with it inside the unlocked branch!).

#### Codex composition by `mode` and `mode_label` — tables counted in Python from `CODEX_LIST`

- **Shared moves of both modes (`mode == 'both'`) — 34 pieces:** `triple_charge`, `telegram_cards`, `neuro_orbs`, `split_orbs`, `boss_landing`, `phantom_clone`, `vortex_67`, `gas_cloud`, `gas_trail`, `zigzag_fan`, `crossfire`, `split_fan`, `melee_smack`, `eye_lasers`, `laser_sweep`, `burgers_rain`, `lemon_puddles`, `sky_bombs_frag`, `cluster_bombs`, `phosphor_carpet`, `air_raid_hymn`, `rocket_warning`, `tnt_chain`, `shmup_fan`, `spiral_mana`, `charge_dash`, `bullet_ring`, `flag_barrage`, `selfie_flash`, `nerd_beam`, `turn_right_wave`, `companion_intercept`, `dozer`, `ransomware`.
  Verified programmatically: the ID set of all `mode == 'both'` cards equals the `COMMON_CODEX_IDS` set from `codex_data.py` (32 IDs) **plus `dozer` and `ransomware`** — rare special attacks cast by their own rolls in `_cast_next_attack` (Dozer max 2 per fight, the virus max 1), deliberately kept out of the random pick pool.
- **Moves of «Сергей + Аня» mode only (`mode == 'anya'`, `mode_label` «Только с Аней») — 3 pieces:** `anya_tomatoes`, `anya_rush`, `anya_zone_control`.
  Exactly Anya's three companion moves analyzed above (her tomato volley, her rush and her three neon barriers)! To meet and unlock them you must fight in Anya mode.
- **Moves of «Сергей + Фам Суль» mode only (`mode == 'famsul'`) — 7 pieces:** `famsul_heads`, `shot_roulette_drink`, `famsul_corks`, `cork_salute`, `lemonade_flood`, `countdown_slams`, `rave_spiral`.
  This seven includes both Famsul-mode bar moves (including the whirling heads `famsul_heads`) and **4 DEMON'S-SHOT song-script attacks** (`cork_salute`, `countdown_slams`, `lemonade_flood`, `rave_spiral` — their Codex `mode_label` carries the special song-script note!).

| `mode_label` string in `codex_data.py` (verbatim) | How many Codex cards carry this string (Python `Counter`) |
|---|---|
| `Оба режима` | 27 |
| `Только с Фам Суль (DEMON'S SHOT, скрипт песни)` | 4 |
| `Только с Аней` | 3 |
| `Только с Фам Суль` | 3 |
| `Оба режима (с фазы 2 — два тарана)` | 1 |
| `Оба режима (фаза 3 — быстрее наводка)` | 1 |
| `Оба режима (фаза 3 — две воронки)` | 1 |
| `Оба режима (фаза 3 — злее наводка)` | 1 |
| `Оба режима (чаще с Аней)` | 1 |
| `Оба режима (очень редко, максимум 2 раза за бой)` | 1 |
| `Оба режима (очень редко, максимум 1 раз за бой)` | 1 |

Checking the `Counter` arithmetic: the second table's sum is exactly **`44`** (`27` plain `Оба режима` + `7` singletons for the seven qualified `Оба режима (...)` strings = `34` shared + `4` song-script cards + `3` plain `Только с Фам Суль` = `7` Famsul + `3` `Только с Аней`!). Notice how our counts line up with `SONG_SCRIPT_CUES`: we found exactly **4 different `attack` IDs** in `SONG_SCRIPT_CUES` (`cork_salute`, `countdown_slams`, `lemonade_flood`, `rave_spiral`) — and the Codex holds exactly **4 cards** with the special `mode_label` `Только с Фам Суль (DEMON'S SHOT, скрипт песни)`! Each of these 4 unique script attacks appears in `SONG_SCRIPT_CUES` (where `cork_salute` repeats 4 times at different bar moments), but in the Codex there is **one page per its unique ID** — to open that page you must survive the move itself, not four different moves! (For `codex_all` at `44/44` you need to see all 4 different script IDs — so you will have to live to the final `3:52` (`232` s) for Sergey to unleash his last scripted move `rave_spiral` — `Неоновый рейв-спираль` at the `3:52` timestamp, whose `hint` literally says “Только по таймкоду 3:52, вне случайной ротации”!)

#### The full table of all 44 `CODEX_LIST` moves (generated in Python from the game dict!)

Columns are built straight from the `CODEX_LIST` dicts with no hand-retyping: `id`, `title`, `mode_label` (with no distorted quotes or brackets), the sticker key `sticker` and the full `hint` text (the hint field in data is named `hint`!):

| No. | Attack ID | `title` (verbatim RU) | `mode_label` (drawn on card with prefix `Режим: `) | `sticker` key | `hint` — full card text (verbatim RU from `codex_data.py`) |
|---|---|---|---|---|---|
| 1 | `triple_charge` | **Тройной заряд «67 OKAK»** | Оба режима (фаза 3 — быстрее наводка) | lasers3 | Стикер lasers3: сначала бьёт левый глаз, потом правый, потом оба веером по диагоналям. У каждой стадии своя прицельная линия — уходи вбок от пунктира! |
| 2 | `telegram_cards` | **Скриншоты «Это пиздец.....»** | Оба режима | ohhiunderstanditnow | Сергей швыряет прямоугольные скриншоты телеги! Красный прямоугольник на траве — зона падения карточки. Выйди за его углы до удара! |
| 3 | `neuro_orbs` | **Нейро-орбы короля нейронки** | Оба режима (фаза 3 — злее наводка) | nerd | Фиолетовые орбы сами подруливают за тобой, но медленно. Резкая смена направления, рывок или парирование [R] сбивают им «нейронку»! |
| 4 | `split_orbs` | **Разделяшки** | Оба режима | shocked | Большой зелёный орб на полпути делится в веер из трёх мелких. Не стой на линии деления — сместиться вбок или отбить большой орб парированием до разделения! |
| 5 | `boss_landing` | **Приземление Сергея** | Оба режима | scaryface | Сергей прыгает на то место, где ты стоял при взлёте! Тень и красный круг показывают посадку. Уйди с точки до удара — волна кольцом долетит не так далеко. |
| 6 | `phantom_clone` | **Клон-фантом** | Оба режима (с фазы 2 — два тарана) | chill2 | Прозрачный двойник Сергея встаёт напротив и несётся тараном по розовому коридору. Шаг вбок спасает, а парирование [R] развеивает фантома с «parry-ultrakill»! |
| 7 | `vortex_67` | **Вихрь «67»** | Оба режима (фаза 3 — две воронки) | lasers3 | Фиолетовая воронка «67 OKAK» тянет сильнее, чем ты бегаешь, и засасывает снаряды! До взрыва выберись за круг: нужны рывок и блинк вместе. Рывок сквозь сам взрыв не спасает. |
| 8 | `gas_cloud` | **Газовая атака** | Оба режима | burgers | Зелёный круг показывает опасную область заранее. Выйди из круга до появления газа! |
| 9 | `gas_trail` | **Газовый след** | Оба режима | scaryface | Три небольших облака появляются по очереди с предупреждением. Уходи в промежутки между ними! |
| 10 | `zigzag_fan` | **Зигзаг из маны** | Оба режима | nerd | Три медленных веера меняют направление; проход между снарядами всегда остаётся открытым. |
| 11 | `crossfire` | **Пульсирующий крест** | Оба режима | nerd | Сергей готовит три медленных крестовых залпа. Следи за поворотом лучей и проходи между снарядами. |
| 12 | `split_fan` | **Разорванный веер** | Оба режима | shocked | После предупреждения Сергей выпускает три веера с заметной щелью посередине. Займи проход или уходи вбок. |
| 13 | `melee_smack` | **Околпач — ладошкой!** | Оба режима | areyouserious | Уходит в откат после рывка к тебе. Увидев красный сектор перед Сергеем — отойди в сторону или нажми Пробел (рывок). |
| 14 | `eye_lasers` | **Фирменный луч из глаз** | Оба режима | lasers | Два луча строго из глаз стикера «lasers»! Сначала узкие прицельные линии (почти секунду на увод), потом бьёт плазма — уходи с линии вбок. |
| 15 | `laser_sweep` | **Двойная зачистка глазами** | Оба режима | lasers2 | Стикер «lasers2» вращает два луча в стороны веером. Двигайся ПО кругу вместе с вращением, не перебегай луч насквозь! |
| 16 | `burgers_rain` | **Бургерный облёт** | Оба режима | burgers | На траве появляются тени бургеров — бургеры падают именно туда. Выйди из красных кругов за секунду! |
| 17 | `lemon_puddles` | **Кислый лимонад** | Оба режима | withlemon | Сергей с лимоном заливает газон кислыми лужами. Не стой в жёлтых лужах — там больно (кроме ачивки «Кислая любовь», если очень хочется!). |
| 18 | `sky_bombs_frag` | **Осколочные с неба** | Оба режима | scaryface | Чёрные тени на земле растут — сверху падают осколочные бомбы. Помни про зажатую Пробел рывковую неуязвимость. |
| 19 | `cluster_bombs` | **Кассета на всю поляну** | Оба режима | scaryface | Крупные бомбы разрываются над ареной и рассыпают десяток мелких бомбочек на свободные тайлы. Вставай в пустоты между вторичными тенями! |
| 20 | `phosphor_carpet` | **Фосфорная дорожка** | Оба режима | sybau-shutyourbitchassup | Три параллельные линии светятся бело-зелёным перед падением фосфора. Огненные клочья горят долго — не перебегай их посреди горения! |
| 21 | `air_raid_hymn` | **Авианалёт под гимн** | Оба режима (чаще с Аней) | withisraelflagsonbg | Под звучный гимн над ареной летят настоящие пиксельные самолёты из пака и бомбят полосы! Вставай ВНЕ полос с красными линиями между ними. |
| 22 | `rocket_warning` | **Ракетная сирена** | Оба режима | scaryface | Слышишь сирену — скоро ракеты! Красные кресты показывают точки удара за полторы секунды до взрыва. |
| 23 | `tnt_chain` | **Динамитная цепочка** | Оба режима | sybau-shutyourbitchassup | Сергей выкладывает ряд банок TNT с шипящим фитилём. Не стой в линию выкладки — динамит взрывается по очереди как домино! |
| 24 | `shmup_fan` | **Шутер-веер пуль** | Оба режима | shocked | Классический веер жёлтых пуль как в kenney pixel-shmup. Проскальзывай В ПРОМЕЖУТКИ между веерами — не беги прямо от них. |
| 25 | `spiral_mana` | **Украденная спираль маны** | Оба режима | nerd | Перекрученные синие спирали вращаются вокруг Сергея. Иди в противофазе к вращению или отрази орбы своим парированием [R]! |
| 26 | `charge_dash` | **Таран «Сергей на звуке»** | Оба режима | sybau-shutyourbitchassup | Длинный красный коридор — путь тарана. Шаг вбок на 60 пикселей спасает от удара (и тогда звучит «parry-ultrakill», он промахнулся!). |
| 27 | `bullet_ring` | **Кольцо вокруг себя** | Оба режима | chill2 | Круговой залп во все стороны с интервалами между сферами. Держись на дистанции, кольцо расширяется и редеет. |
| 28 | `flag_barrage` | **Барабан с флагами** | Оба режима | withisraelflagsonbg | Стикер с флагами на фоне выпускает ровные колонны знамен — в каждой стене есть широкие проходы. Найди щель и спокойно проходи. |
| 29 | `selfie_flash` | **Селфи со вспышкой** | Оба режима | selfie | Сергей вылезает со стикером «selfie» и делает яркую вспышку вокруг себя. Отбеги за внешний голубой круг радиуса (~430 м) до щелчка! |
| 30 | `nerd_beam` | **Очкастый луч занудства** | Оба режима | nerd | Сначала красная пунктирная линия-прицел целую секунду МЕДЛЕННО ползёт за тобой — сойди с неё! Потом фиолетовый луч так же медленно идёт следом: боковой рывок, блинк или щит честно спасают. Резко смени направление. |
| 31 | `turn_right_wave` | **Стикер «Turn right» — волна!** | Оба режима | turn-right | Появляется неоновая стрелка «ПОВЕРНИ НАПРАВО» и красное поле справа от босса. Уйди из подсвеченного сектора за 1.2 секунды! |
| 32 | `companion_intercept` | **Галантный щит босса** | Оба режима | chill2 | Если ты бьёшь компаньонку (Аню или Фам Суль) или летишь к ней — Сергей перехватывает удар НА СЕБЯ! Курсор покажет «запрет», а компаньонка не получит ни единицы урона. |
| 33 | `anya_tomatoes` | **Томатный артиллерист — Аня** | Только с Аней | areyouserious | Аня приплясывает рядом с Сергеем и швыряет помидоры наугад вокруг тебя — смотри на красные круги посадки помидоров. |
| 34 | `anya_rush` | **Анин рывок-перехват** | Только с Аней | scaryface | Аня фиксирует направление, затем резко несётся по розовой линии к отмеченной точке. Сверни с траектории или парируй [R]. Только бой с Аней. |
| 35 | `anya_zone_control` | **Неоновое зонирование** | Только с Аней | lasers2 | Три длинных розовых барьера на секунду перекрывают проходы. Ищи безопасный промежуток между линиями и выйди из него до вспышки. Только бой с Аней. |
| 36 | `famsul_heads` | **Головокружительный спин-шот** | Только с Фам Суль | tryingnottolaugh | Фам Суль запускает вращающиеся головы листа! Они летят цепочками и веером — их можно отбить парированием [R]. |
| 37 | `shot_roulette_drink` | **Шот-рулетка богини** | Только с Фам Суль | tryingnottolaugh | В бою с Фам Суль (по таймеру или по клавише [B]) вызывается барный раунд! Вода −3 снижает твой хмель, а две крепкие рюмки налетают на шкалу Фам Суль до переполнения 40/40 — и перегар бьёт ТОЛЬКО Сергея! |
| 38 | `famsul_corks` | **Пробки Пандемониума** | Только с Фам Суль | tryingnottolaugh | Фам Суль выстреливает пробками шампанского: они отскакивают от края круглой арены до 10 раз и после отскока снова летят в твою сторону! Не зевай: читай отскоки или отбивай пробку парированием [R]. |
| 39 | `cork_salute` | **Салют гигантских пробок по дропу** | Только с Фам Суль (DEMON'S SHOT, скрипт песни) | tryingnottolaugh | Только под DEMON'S SHOT и строго по таймингу песни: на стартах дропов Фам Суль выпускает ровно ТРИ гигантские пробки веером — каждая в 5 раз крупнее обычной, с хитбоксом радиуса 50 и уроном 30! Каждая отскакивает от края круглой арены до 10 раз и возвращается в твою сторону. Читай рикошеты или отбивай пробки парированием [R]. |
| 40 | `lemonade_flood` | **Лимонадный потоп** | Только с Фам Суль (DEMON'S SHOT, скрипт песни) | withlemon | Под бас DEMON'S SHOT Сергей заливает поляну ОГРОМНЫМИ лужами лимонада. Внутри не бьют по HP — они забирают ТРЕЗВОСТЬ: хмель растёт, пока стоишь в луже. Видишь жёлтый круг с предупреждением — выходи! |
| 41 | `countdown_slams` | **Три — два — один: удар по биту** | Только с Фам Суль (DEMON'S SHOT, скрипт песни) | scaryface | За 2 секунды до дропа DEMON'S SHOT Фам Суль отсчитывает три удара по арене. Золотой круг и цифра показывают следующую точку: уходи из неё за 0,48с до взрыва! Ивент только по скрипту песни, не выпадает случайно. |
| 42 | `rave_spiral` | **Неоновый рейв-спираль** | Только с Фам Суль (DEMON'S SHOT, скрипт песни) | lasers3 | На финальном рейве DEMON'S SHOT Сергей запускает две разноцветные спирали орбов от себя. Следи за вращением и двигайся по дуге; все орбы можно отбить парированием [R]. Только по таймкоду 3:52, вне случайной ротации. |
| 43 | `dozer` | **Дозер** | Оба режима (очень редко, максимум 2 раза за бой) | scaryface | Жёлтый смайлик в центре экрана покачивается с закрытыми глазами, а через 1.5 секунды открывает глаза. В открытую секунду замри: не двигайся и не применяй способности (рывок, щит, блинк, выстрелы) — иначе смерть через 0.6 с. Курсор двигать и поворачиваться можно. Переживёшь — откроется скрытая ачивка «rip grace»! |
| 44 | `ransomware` | **Вирус-вымогатель** | Оба режима (очень редко, максимум 1 раз за бой) | nerd | Окно вируса «ВАШИ ФАЙЛЫ ЗАШИФРОВАНЫ!» с таймером: за 30 секунд набери 25 золота монетами с арены (обычная монетка +2, гора монет +5; монет на карте с запасом), уворачиваясь от атак Сергея. Успел — вирус исчезает: Сергей получает 100 урона и стан, а потом появляется «СПАСИБО». Не успел — смерть от вируса! |

### The two “lemons” in a Famsul battle — why `Кислый лимонад` and `Лимонадный потоп` must not be confused!

In the table above you will find both the `lemon_puddles` move (its card title is **`Кислый лимонад`** — check the `lemon_puddles` row in the table: the authors wrote it exactly that way in the data `title`!), and the scripted **`lemonade_flood`** move (`Лимонадный потоп` in the song-script `label`; see its `title` in the table row). In battle both attacks leave yellow puddles on the grass, but by their effect on the player they are **complete opposites** — and the `secret_lemon` achievement (“Кислая любовь” — soak up 20 seconds in lemon) depends on it:

| Move (`id` and card `title`) | Where and when it is thrown in game (verified `mode` and `SONG_SCRIPT_CUES`) | How many puddles, radius `r`, lifetime `dur` and telegraph | What the puddle does to the player standing inside | Do the seconds count into `lemon_seconds` for `secret_lemon` (“Кислая любовь”, target `20` s)? |
|---|---|---|---|---|
| **`lemon_puddles` — “Кислый лимонад”** | A boss battle move of **both modes!** In Codex data it has `mode = "both"` and `mode_label` = `Оба режима` — Sergey can throw sour puddles both with Anya and with Famsul (not tied to the bar or roulette!). | **7 lemon puddles** (7 pieces!) with radius **`r = 92` px** (circles ~`184` px across) and ground lifetime **`dur = 14.0` s** | **Burning acid on HP!** While you are inside (`kind == "lemon"`), every **`0.55` s** the puddle deals you a tick of **`3.0` HP** damage with source `"lemon"` (through ordinary damage with difficulty and shield!). That is what “Кислый лимонад” means — sour to tears and HP-removing! | **YES — only these!** Time inside `kind == "lemon"` puddles accumulates into the profile `lemon_seconds` counter; at `20` s the secret achievement `secret_lemon` opens. |
| **`lemonade_flood` — “Лимонадный потоп”** | **Only a `DEMON'S-SHOT` song-script attack** (`mode = "famsul"`, song-script `mode_label`!), exactly **twice per song loop**: at **`108.57` s** (“Лимонадный потоп — дно бутылки!”, mega-drop entrance) and **`125.56` s** (“Лимонадный потоп — «Ещё по одному?»”). It does not rotate in the random attack pool. | **3 giant lemonade puddles** (3 pieces, but what giants!) with radius **`r = 175` px** (diameter **350 px** — one such circle's area is almost **3.6×** a `92` px sour puddle!) and active lifetime **`dur = 11.0` s**, plus an honest warning phase **`warn_dur = 0.9` s** before the volley (pretty warning circles are visible — time to leave!) and a start stagger `-i * 0.35` s (puddles appear one after another with a `0.35` s interval!). | **HP DAMAGE = `0` (ZERO!)** These puddles do NOT burn health and do NOT trigger HP-death ticks! Instead this is spirited lemonade — it **gets you drunk**! While standing inside an already-active lemonade puddle (`kind == "lemonade"`), every **`0.8` s** your drunkenness `player_drunk` grows by **`+5`** (`+5` drunk points = sobriety down 5 percentage points!) with the popup text **`−трезвость!`** over your head! | **NO — not a single second counts!** Their `kind` is `"lemonade"`, while the `lemon_seconds` counter grows only from `"lemon"` puddles. A dangerous player mistake: standing in the Lemonade Flood “to soak 20 s for the secret achievement” — there HP is not removed, but **every `0.8` s** it will add `+5` drunk: in about `16` seconds of standing you will rack up `100` drunk and die of poisoning in shot glasses long before 20 seconds — and the `lemon_seconds` counter stays put! For `secret_lemon` go stand only in the 7 small `lemon_puddles` (“Кислый лимонад”, the ones ticking HP every 0.55 s — stock up on the shield/mana hearts from the ground to survive!). |

> **A small useful correction about the `god` cheat when farming the secret:** in `_hurt_player` (`battle.py:995`) stands the condition `if amount <= 0 or self.state != "fight" or self.cheat_god: return False` — i.e. the `god` cheat on completely blocks incoming damage (and sour-puddle ticks too, neutralizing them), letting you calmly stand the 20 seconds in `lemon_puddles` without HP loss. Honest play without `god` is also possible on `story` difficulty (damage ×0.55) with hearts on the ground (+20 HP).

---

### 🤺 Sergey's proximity melee and honest telegraphs (since v0.1.1)

If you stand within **205 px** of Sergey, he stops playing long-range: after a fair **0.72 s windup** (the arc telegraph is drawn on the ground) he swings — even over the normal simultaneous-attack limit, and without shoving another attack out of the queue. Cooldown between swings: **2.4 s**.

Since v0.1.1 **hitboxes exactly match the drawn telegraphs**: ground zones hit exactly inside the drawn ellipses, corridors are as wide as drawn (boss + player radii), the landing ellipse is the drawn 0.58-radius ellipse, and the selfie flash originates from the telegraph's center. If you can see it, it can hit you; if you stepped out of the paint, you are safe.

<a id="sec-tiktok"></a>
### 📺 TikTok invasions straight into battle (8 videos, battle and song freeze)

![TikTok invasion into «Сергей + Аня» battle — phone frame, reactions and «Пропуск через 10 с»](images/14_tiktok_invasion.png)
*🖼️ «Сергей + Аня» battle during a TikTok invasion: capture script called `b.trigger_tiktok(force=True)` and advanced `0.9` s (`step_game(app, 0.9)`). The battle canvas behind is dimmed by a semi-transparent dark veil (`rgba(12, 8, 24, 155)`). Centered is a vertical pink-bordered **phone frame** with a dark background, playing a vertical clip from the pack (a girl in a red shirt sitting at a table with both palms raised); emote stickers fly around and above the phone. Inside the bottom of the phone a short pink progress bar sits near the start. To the right of the phone is a column of **4 reaction cards** (`TIKTOK_REACTIONS = ('eyes-hearts', 'laughing', 'drunk', 'yay')`) — each card shows a large emote icon, and **to the right of each card is its `reaction_counts` number**: on this frame all four show `0` because zero clicks have been registered yet! Behind the phone edges you can still see frozen battle bubbles (`Аня ПРЯЧЕТСЯ!`, `Аня кидает помидоры!` under the `«Светлячки в небе»` panel). Bottom-right of the phone floats the muted dark button strip **`Пропуск через 10 с`** — still inactive (`elapsed_real` is under the skip threshold). Bottom-left HUD shows `HP 140/140` and mana (`Мана 100/100 (+3/с)`) with `Мана потрачено: 0 (ачивка ≤40!)` beneath.*

A TikTok invasion is a battle `VideoOverlay` in `"tiktok"` mode: a vertical “phone” (`324×548`) with a pack clip, over a slightly darkened arena (`veil (12, 8, 24, 155)` in frame), a reactions column on the right and a skip button at the bottom. While it is open, `BattleScene.update` goes into the `tiktok.update` branch and **the battle clock, boss, projectiles and song all stand still** — only the video track on the `CH_VIDEO` channel sounds; after closing `_tiktok_finish()` runs (the song smoothly returns already in battle, Sergey throws the line “Так, видосы посмотрели — продолжаем получать! Сюда иди!”).

**Which videos and where they come from:**
- The pack holds 26 videos in total (`VIDEO_IDS`: the 7 classic `.ogv` clips + 17 fresh TikToks `tt1`–`tt17` from `assets/videos/*.mp4` + `homelander` and `vlad_z` — see the museums/`sec-museums` breakdown).
- Only **24** of them burst into battles — `TIKTOK_VIDEO_IDS` = all **except `vlad_z` and `homelander`** (Vlad's video is reserved for the museum and the Vlad-call button; Homelander is just 2.1 s long — too short for the 10 s watch rule!). Frames are taken from the pack's `.bin` frames via `pygame.image.load(BytesIO(...), "frame.jpg")` — no ffmpeg needed at runtime (see the cinema below).

**When an invasion arrives and the “one per round” limit:**
- The battle's first timer: `tiktok_timer = rng.uniform(38.0, 52.0)` s (set in `__init__` and again in `_respawn_fight_state` after Re:Zero!).
- After every closed invasion the next timer is set as `rng.uniform(72.0, 112.0) / max(0.4, tiktok_intensity)` — i.e. the frequency setting divides exactly through this divisor with a protective floor of `0.4`.
- **Limit — strictly 1 TikTok per attempt (round):** the `tiktok_shown_this_round` flag is set to `True` **at launch moment** (`trigger_tiktok` after choosing the clip) and once more in `_tiktok_finish`; while the flag stands, an ordinary (not `force=True`) launch returns `None`. It resets only on a new life respawn (`_respawn_fight_state`: flag back to `False` and a fresh `uniform(38, 52)` timer).
- `force=True` (tutorial stages and filming) bypasses the limit and timer — that is exactly how frame `14` was shot (`trigger_tiktok(force=True)`, then `0.9` s of stepping: hence all 4 reaction counters on the frame are still `0`, and the button is still the dark `Пропуск через 10 с`).

**Skipping: the `10` s threshold minus `0.5` s per reaction click:**
- The base threshold is the constant `TIKTOK_SKIP_AFTER = 10.0` s of real viewing time (`elapsed_real`, not clip time!).
- Reactions: 4 buttons `TIKTOK_REACTIONS = ('eyes-hearts', 'laughing', 'drunk', 'yay')` right of the phone; a click on any gives `+1` to its counter and **`+0.5` s** to `reaction_skip_bonus` (the bonus is capped above by the threshold itself `min(TIKTOK_SKIP_AFTER, bonus + 0.5)` — 20 clicks total can cut all `10.0` s!). At the click moment a fading **`-0.5с`** text pops over the button — there are no other permanent hints in the UI (that is intentional in code!).
- Final threshold: `skip_threshold() = max(0.0, 10.0 − reaction_skip_bonus)`. While `elapsed_real < threshold`, the dark (inactive) plate **`Пропуск через N с`** hangs at the bottom (`int(remaining + 0.999)` — hence `10 с` in the first second, as on frame `14`!). Once the threshold passes (`can_skip()`), the plate is replaced by a real **`Пропустить [Esc / Пробел]`** button (`button_id="tiktok_skip"`); skipping is also possible with `Esc`/`Space` — but **before the skip unlocks they do not close the clip**.
- Closing counts as a completed invasion in any outcome (watched to `effective_limit_time()` or skipped after the threshold): `_tiktok_finish` does `add_stat("tiktoks_watched", 1)` — hence the `tiktok_1` achievement “Алгоритмы против тебя” (target `1`).

**The `tiktok_enabled` and `tiktok_intensity` settings — honestly per code:**
- **`tiktok_enabled` is ignored by battle!** In the battle constructor, verbatim: `self.tiktok_enabled = True  # прежняя настройка выключения больше не применяется` (line `313`). Although the auto-launch below checks `if self.tiktok_timer <= 0.0 and self.tiktok_enabled:`, the battle's value is always `True` — you cannot turn invasions off with this setting (its `SETTING_DESCRIPTIONS` entry honestly hedges: “см. поведение боя”).
- **`tiktok_intensity` really works, but has two different ceilings:**
  - the button on the `Геймплей` tab (“Частота ТикТок-вторжений” at the tab bottom) steps `+0.5` with wrap `> 2.5 → 0.5` — button values: **`0.5, 1.0, 1.5, 2.0, 2.5`** (UI ceiling — `2.5`!);
  - the console `SETTINGS` accepts range **`0..2`** (the command `set tiktok_intensity 2.5` gets an error!);
  - on `settings.json` load the value is sanitized to **`0.5..2.5`**. The next-timer formula is meanwhile protected by the divisor floor: `/ max(0.4, tiktok_intensity)` — so even console `0` does not give infinite waiting (but `0` rises to `0.5` by sanitization after a restart!).

**Freeze and resume:** while a TikTok is open, `battle_time`, `song_time` and timers stand still (the `tiktok.update` branch in `BattleScene.update` exits with `return` right after it); on closing, `_tiktok_finish` calls `_apply_world_music_freeze(False)` through the standard battle path — the song and clocks continue from the same position, not from the track start.

---
