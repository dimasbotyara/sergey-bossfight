# 🍸 Bar «Пандемониум»: sobriety, shot roulette and subtitles

> 🇬🇧/🇷🇺 <a href="bar.ru.md">🇷🇺 Русская версия</a> · <a href="../README.md">⬆️ Main README</a>

The Famsul-mode bar under DEMON'S-SHOT: the sobriety scale, shot roulette with trick cards, and EN/RU song subtitles.

## 📑 In this file

- [🍷 Sobriety mechanics in Famsul mode (`game/game/sobriety.py` + `battle.py`)](bar.md#sec-sobriety)
- [🍸 Shot Roulette of the Goddess Pandemonium (Famsul mode only!)](bar.md#sec-roulette)
- [🎤 EN/RU subtitles of DEMON'S-SHOT (`game/game/subtitles.py`)](bar.md#sec-subtitles)

---

### 🍸 Drinks, ABV and trick cards (the bar rework, since v0.1.1)

In the shot roulette **you drink the glass you picked** — Famsul drinks the rest. The side panel shows the real ABV of every glass, and **duplicates are kept** (three glasses can be equally strong). Water is `ABV −3`. Your intoxication grows by `ABV × 3.0`; Famsul's conversion: water `ABV × 2.0`, alcohol `ABV × 3.6 + 4.4`. Overflow to 40/40 costs **240 damage** and stuns Sergey for 5.5 s. Glasses per round by Famsul sobriety: `100/66 → 1`, `65/36 → 2`, `35/26 → 3`, `25/0 → 5`.

The **ТРЮКИ [T]** button opens the trick cards: **Проверка** (arm it, then click a glass), **Гордыня** (Pride — reveals the **center** glass's true ABV) and **Зависть** (Envy). The other sins — Похоть, Жадность, Чревоугодие, Гнев, Леность — were removed in v0.1.1 and politely refuse now; carried trick cards burn on death. Drink animations play in the bar overlay (the glasses are decoded from the source GIFs to frames).

> ⚠️ **Historical note:** the detailed sobriety/roulette tables below still describe the removed sins (Похоть, Жадность, Чревоугодие, Гнев, Леность) as they worked in v0.1.0. Where they conflict with this section, **this section wins** — the removed sins now simply refuse.

<a id="sec-sobriety"></a>
### 🍷 Sobriety mechanics in Famsul mode (`game/game/sobriety.py` + `battle.py`)

Sobriety works **only in Famsul mode**. The single formula lives in `game/game/sobriety.py`:

```python
def sobriety(mode, drunk):
    return max(0.0, min(100.0, 100.0 - float(drunk))) if mode == MODE_FAMSUL else 100.0
```

That is, with Anya sobriety is always exactly `100` (and drunk effects never switch on), while with Famsul `s = 100 − player_drunk`, clamped to `0..100`. Hence the frame mirror at once: `Хмель: 18/100` on the right = `player_drunk 18` = `Трезвость 82%` on the left (`11`), `Хмель: 30/100` = `Трезвость 70%` (`12`).

#### Two scales that must not be confused

| Scale | Range and where it is stored | What the limit means |
|---|---|---|
| **Player drunk/sobriety** (`player_drunk` in battle and `round.player_drunk` in roulette, synced by `_sync_bars_to_battle`) | `player_drunk` `0..100`, sobriety `s = 100 − player_drunk`. In the HUD bottom-left an amber/red bar `Трезвость <ceil> %` (the number rounds **up** by `math.ceil`!); on the right music panel — the reverse counter `Хмель: N/100` | `PLAYER_DRUNK_MAX = 100` (`Трезвость 0%`) — **blackout**: the sobriety bar shatters into pieces, the menu closes, and 10 seconds of fighting remain at 70% slow (see below) |
| **Famsul's own drunkenness** (`famsul_drunk` in battle / `round.famsul_drunk`) | `0..40`. In roulette on the left “Шкала Фам Суль (0–40)”, in the battle HUD on the right the tail `Фам Суль X.X/40` | `FAMSUL_DRUNK_MAX = 40` — the `40/40` overflow stuns **only Sergey** (`240` damage and a `6.7` s stun — see roulette!) |

How the scales move over time:
- **Player drunk does not cool down by itself.** Active battle has no `player_drunk` decrease from `dt`. Only these lower it: Water in roulette (`−3` ABV: `−9` drunk = `+9%` sobriety and `+8` HP; with Greed `F3` — `−18` drunk and `+22` HP), a new life via Re:Zero (`_respawn_fight_state` sets `player_drunk = 0.0` — `Трезвость 100%` on frame `18`!), or the `sobriety <0..100>` console command (sets `player_drunk = 100 − v`, Famsul only!).
- **Famsul's drunk passively cools in battle:** `famsul_drunk = max(0.0, famsul_drunk − 0.55*dt)` in `_update_bubbles` — by **`0.55` units/s** outside the roulette window. In roulette her bar must be filled within one visit!

#### Death by drunkenness (`s <= 0` / drunk `100`) — three verified paths

**Blackout (`s <= 0`) — drink first, fall after.** There is no instant death at zero sobriety anymore:

1. **Inside the bar the player finishes the drink**: the `glass → famsul_pause → famsul1 → famsul2 → gap → video → wait → result` animation plays to the end (after your glass, Famsul takes the two remaining ones one by one — `0.4` s pause, then `0.5` s per glass, left to right), the sobriety bar eases to its new value. No death inside the open roulette window at all.
2. **Phase `break`** (only when sobriety hit 0): the sobriety bar literally shatters into 9 pieces (`shatter` sound), the panel exits, the window closes. No next round starts at zero sobriety.
3. **In the fight — the last 10 seconds** (`BLACKOUT_GRACE` in `sobriety.py`, ticked by `_tick_blackout` from `_update_player`): "ДО ОТКЛЮЧКИ N" burns under the boss bar, movement is slowed by 70% (`BLACKOUT_SLOW_MULT = 0.3`). The bar cannot be opened during these seconds (`start_roulette` returns `None`) — you cannot sober up with the next glass.
4. **Killed the boss within the 10 seconds — the death is cancelled** (victory is also checked inside the blackout tick itself). Otherwise `_death_cause = "blackout"`, `player_hp = 0`, `_enter_death()`.

With `god` on, the blackout never starts.

#### How many glasses a visit requires (`required_drinks` in `sobriety.py`)

| Current sobriety `s` at open/after a glass | `required_drinks(s)` — glasses per visit |
|---|---|
| `s <= 25` | **5** |
| `25 < s <= 35` | **3** |
| `35 < s <= 65` (e.g. `62%` → `Выбор 1 из 2` on frame `13`!) | **2** |
| `s > 65` | **1** |

Inside a visit the target only grows: after every Lock In and after the result show it does `drinks_required = max(drinks_required, required_drinks(battle.sobriety))` — if you got drunker mid-drinking, the required number jumps up (`1→2→3→5`), but never falls back down in the same window, even if you sober up with Water afterwards. The window closes (`close("auto_done")`) only when `drinks_completed >= drinks_required`; otherwise `_next_round()` deals a fresh trio (`Выбор K из N`), carrying over `player_drunk`, `famsul_drunk` and used sins `used_sins`. (Enter `0.65` s / result `2.0` s / exit `0.35` s details — in the next roulette section!)

#### All sobriety thresholds in one place

| Sobriety threshold `s` (`s = 100 − player_drunk` in Famsul; always `100` with Anya) | Exact effect in code (`battle.py` / `sobriety.py`) |
|---|---|
| `s > 90` (sobriety 91–100%, drunk 0–9) | Reference sobriety: no sprite sway, no inertia, no world waves or tint (the effect method is not called at all above 80), no aim spread, sprite gaze follows the mouse. Roulette: `required_drinks` = `1`. |
| **`s <= 90`** (drunk from `10`) | **Player-sprite sway only:** `angle = 12.0 * sin(battle_time * 4.0)` degrees (premultiplied rotation so no black fringe) — the димас sprite rocks, NOT the world and NOT the camera! Famsul `fight` only. |
| **`s <= 80`** (drunk from `20`) | `_draw_sobriety_effect` is called (draw condition: `state == 'fight' and mode == MODE_FAMSUL and sobriety <= 80`). The **purple tint `(170, 72, 154, alpha)`** starts landing on the world (not the HUD!) in the steps below. |
| **`s <= 75`** (drunk from `25`) | **Movement inertia (“cottony feet”):** `_drunk_velocity` smoothly catches up to `mv * speed` via `blend = 1 - exp(-rate*dt)`. `rate = 7.0` at `70 < s <= 75` and **`rate = 4.0` at `s <= 70`** — the character accelerates and brakes more sluggishly. |
| **`s <= 65`** (drunk from `35`) | **World waves in 24 px strips:** `offset = int(sin(y*0.018 + time*2.2) * strength)`, `strength = 4` at `s > 40`, **`9` at `s <= 40`**. Plus **aim spread ±5°** (`spread = 5` in `40 < s <= 65`). At `s <= 65` roulette already requires `2` glasses (`required_drinks`). |
| **`s <= 60`** (drunk from `40`) | **+3 mana surcharge** on all abilities via `mana_surcharge` (`3.0` at `s <= 60`, else `0.0`) — including “free” dash/slash/parry/ult through `_spend_ability(0)`. Insufficient mana for base+3 means the ability does not fire. |
| **`s <= 55`** (drunk from `45`) | **First world doubling:** a copy of the world is blitted shifted `(+8, 0)` with alpha **`55`** (while `s > 15`). |
| **`s <= 45`** (drunk from `55`) | **Sprite gaze “wanders” through 4 directions** `up → right → down → left` every **`0.3` s** (`int(battle_time / 0.3) % 4` in `_facing_direction`). It affects only the drawn `player_dir` side — shots and the slash still aim at the mouse (`mouse_world_pos()`; code comments: “Поворот анимации не меняет направление выстрела”) and only gain the drunk spread above. |
| **`s <= 40`** (drunk from `60`) | **Maximum “floatiness”:** aim spread **`±14°`**; world waves `strength = 9`; **ghost-silhouette trail** behind the moving player — snapshots every **`0.11` s**, living **`0.65` s**, keeping the last **`7`** (`_ghost_trail[-7:]`). The HUD sobriety bar is already red (at `s <= 35` color `(240, 82, 95)`). |
| **`s <= 35`** (drunk from `65`) | The HUD `Трезвость` bar turns **red** (`(240, 82, 95)` at `value <= 35`, amber `(230, 180, 78)` above). Roulette requires `3` glasses at `s <= 35`. |
| **`s <= 30`** (drunk from `70`) | **Pink edge glow:** a huge soft ellipse `(-120, -100, w+240, h+200)` with `40` thickness, alpha **`65`** (`15` with `reduce_flashes`). Plus tint step `112` in the `25 < s <= 30` band. |
| **`s <= 25`** (drunk from `75`) | World tint reaches its maximum **`alpha = 140`** (clamped to `30` with `reduce_flashes`). Roulette requires **`5`** glasses (`required_drinks` at `s <= 25`). The second doubling ghost does **NOT** exist here yet — it starts only at `s <= 15`! |
| **`s <= 15`** (drunk from `85`) | **Full triple doubling:** ghost alpha becomes **`70`**, and the world copy is blitted **twice** — `(+8, 0)` and `(-8, 0)`. Real world in the center, two phantom worlds offset by 8 px on both sides. |
| **`s <= 0`** (drunk `100`) | **BLACKOUT.** In the bar: after the drinking animation the sobriety bar shatters into pieces (phase `break`) and the window closes. In the fight: 10 seconds of "ДО ОТКЛЮЧКИ N" with movement slowed by 70%; kill the boss in time — victory, otherwise death (`_death_cause = "blackout"`). |

**Tint steps — strictly by the nested `if/else` chain in `_draw_sobriety_effect`:**

| Step by the chain `38 if s > 70 else 65 if s > 50 else 90 if s > 30 else 112 if s > 25 else 140` | Tint alpha `(170, 72, 154, alpha)`; with `reduce_flashes=True` everywhere `min(alpha, 30)` |
|---|---|
| `70 < s <= 80` (method called; the `s > 70` check holds) | `alpha = 38` |
| `50 < s <= 70` (including exactly `s = 70` — frame `12`!) | `alpha = 65` |
| `30 < s <= 50` (including exactly `s = 50`) | `alpha = 90` |
| `25 < s <= 30` (including exactly `s = 30`) | `alpha = 112` |
| `s <= 25` (down to `0`) | `alpha = 140` |

Remember: the method is called only at `s <= 80`, so the `s > 70` step really means the `70 < s <= 80` band, and a sober world at `s = 90–100` gets no tint at all. All effects (`_draw_sobriety_effect`) are drawn **only on the world** — the code comment says: “Оптическое искажение только мира: шкалы и меню остаются читаемыми” (world-only distortion: bars and menus stay readable). The HUD, panels, subtitles and dialogs on top stay clean!

On frame `12` (`Трезвость 70%`) all of these are simultaneously active: sprite sway (`s <= 90`), the world purple tint at step `65` (because `s = 70` fails the strict `s > 70` test), movement inertia in the `s <= 70` branch (`rate = 4.0`) — and meanwhile no waves (`s > 65`), no doubling (`s > 55`) and no aim spread (`s > 65`). The HP/mana/sobriety panels and subtitles over the filter stay clean — the filter covers only the already-drawn world.

You can try thresholds live with the `sobriety 70` / `sobriety 40` / `sobriety 15` console commands in a Famsul battle (only a `0..100` number is accepted, otherwise an error like `Трезвость должна быть от 0 до 100`).

---

<a id="sec-roulette"></a>
### 🍸 Shot Roulette of the Goddess Pandemonium (Famsul mode only!)

![Shot Roulette of the Goddess Pandemonium — three glasses, glass #2 highlighted](images/13_shot_roulette.png)
*🖼️ Shot Roulette overlay in Famsul mode. Before opening, capture script set `player_drunk = 38.0` (`sobriety = 62%`, so `required_drinks(62) = 2` → `Выбор 1 из 2`) and called `start_roulette(by_player=True)`. Panel title: `ШОТ-РУЛЕТКА БОГИНИ ПАНДЕМОНИУМ`, right timer in green **`Таймер: 28с`**. Subtitle line: **`Выбор 1 из 2 · ты пьёшь одну рюмку, Фам Суль — остальные!`**, and on the right **`Клик / 1–3 — пить · C — перемешать · F1–F7 — грехи`** (literally saying click/1–3 DRINK!). Left column: `Шкала Фам Суль (0–40)` with empty `0.0 / 40` bar and explanation that overflow hits ONLY Sergey; below in blue `Твоя трезвость`, blue bar `Трезвость: 62%` and `Ледяная вода лечит и восстанавливает трезвость на 9%.`. On the wooden counter stand 3 glasses with different liquid colors: glass #1 (`Рюмка №1 (клик — пить)`, greenish liquid), **glass #2 highlighted with golden border and `Рюмка №2 — ВЫБРАНА!`** (red liquid) and glass #3 (bright pink liquid with ice). Under each glass a paper label `ЭТИКЕТКА ЗАПАХА (подсказка):` — under #1 `Пахнет полынью, лесными травами и сладкой мятой. Зеленоватый травяной дух.`, under #2 `Пахнет терпкой вишней.`, under #3 `Пахнет лесными ягодами.` — right below the banner **`Выбери рюмку! Цвет жидкости — ВСЕГДА честный. А вот запаху верь только наполовину!`**. We deliberately do NOT assign true ABVs from those smell labels on this frame, because labels can be shuffled while liquid color is always honest! Buttons below glasses: `Change — БЕСПЛАТНО [C]` and pink `LOCK IN — ПИТЬ! [Enter]`. Along the bottom: all **7 sin cards** `1. Гордыня` … `7. Леность` with their `short` texts, and the very bottom 2×5 legend strip listing all 10 drinks with their colored dots and ABV values.*

Shot Roulette opens **only in a Famsul battle in the `fight` state** (`start_roulette` exits immediately when `mode != MODE_FAMSUL or state != "fight"`). In Anya mode there is no roulette at all: the `B` key there shows the plate “Шот-рулетка проводится в режиме с Фам Суль!”.

**How the roulette appears on screen:**
- **Automatically:** first time — by the `roulette_auto_timer = 32.0` s battle timer; every auto-open reloads it to `52.0` s and throws a Famsul taunt line from `DRINK_CHALLENGE_REACT`;
- **By the `B` key** (`KSCAN_B` — on Russian ЙЦУКЕН that is the `И` key): if the `roulette_key_cd` cooldown has expired, roulette opens manually (`by_player=True`), sets a **`24.0` s** key cooldown, and shifts the auto-timer to no sooner than `22.0` s (`max(auto_timer, 22.0)`). If the cooldown is still running, a “Шот-рулетка остынет через N с” popup shows with an error sound;
- **By clicking the purple plate `Шот-рулетка [B] ГОТОВА!`** in the battle top-right HUD (the same plate seen on frames `11` and `12`; on cooldown it writes the remaining time instead of “ГОТОВА!”).

While the window is open, `world_paused()` is true (`roulette is not None`), and `BattleScene.update` hands the frame to the overlay: battle clock, boss, projectiles and music all stand still. The music is not “rewound” meanwhile — after closing, battle and song continue from the same position.

**Window animation (exact times from `roulette_overlay.py`):**
- entrance from above with a bounce — **`ENTER_DURATION = 0.65` s**, and for the first `0.65` s input is fully blocked (clicks and keys do not work yet!);
- after Lock In the result is shown for **`RESULT_DURATION = 2.0` s**;
- your glass animates first (`glass`, `0.6` s), then **Famsul takes the two remaining glasses one by one**: **`FAMSUL_TAKE_DELAY = 0.4` s** pause, then **`FAMSUL_TAKE_DURATION = 0.5` s** per glass (`famsul1`, `famsul2`, left to right; each taken glass lifts, drifts left toward Famsul and leaves the counter) — so the player sees that she drank the other two instead of two dead glasses standing until the result panel;
- in the last **`EXIT_DURATION = 0.35` s** of the result the panel exits upward with acceleration (`p*p`) — that is why on a closing-moment frame the window has already partly flown upward.
- The choice-round timer is **`DEFAULT_ROUND_SECONDS = 28.0` s** (`Таймер: 28с` on frame `13` — no space before the “с”!); it reddens at `<= 10` s. On timeout `round.update` calls `lock_in(self.selected)` — **with the slot passed**, so `lock_reason` comes out **`"lock_in"`**, not `"auto"` (the `"auto"` value happens only on a bare `lock_in()` call with no argument! Older descriptions wrote this wrongly — fixed per code: `lock_reason = "lock_in" if slot is not None else "auto"`).

**Selection controls — click and keys 1–3 drink IMMEDIATELY:**
- The window header itself hints: **`Клик / 1–3 — пить · C — перемешать · F1–F7 — грехи`** (frame `13`).
- **A mouse click on a glass** or the **`1`/`2`/`3`** keys (digit scancodes, working in any layout) — that is NOT “select”, it is immediately `select(i)` + `do_lock_in()`: the glass is drunk in the same frame!
- **Arrow keys `←`/`→`** move only the `selected` highlight (initially `1` — the middle glass #2, golden-framed on solely glass #2 with the caption `Рюмка №2 — ВЫБРАНА!` on frame `13`), drinking nothing.
- **`Enter`/`Space`** or the **`LOCK IN — ПИТЬ! [Enter]`** button drinks the arrow-selected glass.
- **`C`** or the **`Реролл — БЕСПЛАТНО [C]`** button — replace the glasses' contents entirely (below).
- **`F1`–`F7`** or a click on a bottom sin card — apply a sin (only before Lock In; after locking the cards answer “Выбор уже зафиксирован — карты грехов применяются до Lock In!”).

**What is honest and what is a trap (color vs smell):**
- **Liquid color is ALWAYS honest** — the window header on frame `13`: “Цвет жидкости — ВСЕГДА честный. А вот запаху верь только наполовину!” Color is set by the drink's `liquid` field (`RGB(...)` in the table below!).
- **Smell — with 50% probability:** on a deal, with probability `0.5` it sets `labels_shuffled = True` and smell labels are permuted by a random `rng.shuffle(labels)` shuffle (it may accidentally partially match, or even fully coincide with the original order — it is a permutation, not a guaranteed derangement!). The label then prints strictly the `smell_honest` of **the drink whose label landed under the glass** (the data `smell_alt` field is not used on labels!). That is why the “trust the smell” strategy lands on the minimum ABV only in about `2/3` of cases (the code even has a `simulate_smell_strategy` simulator!).
- Famsul after your choice **finishes the remaining glasses** that are not yet drunk (`not pre_drunk`; there is a safeguard: if no “remaining” glasses are left — she drinks one of the slots you did not pick). If your glass turned out minimal by ABV (a tie at the minimum also counts for you: `drank_abv == min(...)`), that is `good_for_player` — you gain **`+25` mana** and `+1` to the `roulette_streak` series; otherwise the round is lost. The ABV sum for the “Трезвая рука!” penalty (`45` if the others' sum `>= 6`, else `18`) is computed only over the glasses Famsul actually finishes now (excluding ones already drunk through Gluttony!). If your drink had `abv == 9`, the `hellspirytus_drunk` stat grows.

| ID (`DRINK_IDS`) | `name` (verbatim RU shown in UI & legend) | `ABV` | To player (`player_intoxication_gain`) | To Famsul (`famsul_drink_gain`) | `liquid` color (ALWAYS honest!) | Glass & ice (`glass`) | `smell_honest` (this is the exact text printed on smell labels!) |
|---|---|---|---|---|---|---|---|
| `water` | Вода | -3 | `−9` player drunk (**+9% sobriety**) and **`+8 HP`** heal; with Greed (`F3`): **`−18` drunk (+18% sobriety)** and **`+22 HP`** | `-6` on Famsul's bar | RGB(182, 232, 255) | `tumbler`, ice | Пахнет просто чистой студёной водой. Никакого спирта — хоть умойся. |
| `hellmouth` | Хеллмаут | 1 | `+3` player drunk (**sobriety −3%**) | `+8` on Famsul's bar | RGB(136, 204, 118) | `shot` | Пахнет полынью, лесными травами и сладкой мятой. Зеленоватый травяной дух. |
| `hellquila` | Хеллкила | 5 | `+15` player drunk (**sobriety −15%**) | `+22.4` on Famsul's bar | RGB(238, 186, 74) | `glencairn` | Золотой аромат сладкой агавы, карамели и тёплых специй. Заметно согревает нос! |
| `hellspirytus` | Хеллспиритус | 9 | `+27` player drunk (**sobriety −27%**) | `+36.8` on Famsul's bar | RGB(42, 24, 76) | `flask_shot` | Тяжёлый чёрный перегар! Пахнет тёмным спиртом, дымом костра и жжёной сливой — нос сразу чихает! |
| `berry_soda` | Ягодный сок | 0 | `0` player drunk — sobriety unchanged (but if Water `−3` is on the counter, picking this `0` glass loses the round!) | `0` | RGB(225, 70, 122) | `shot`, ice | Пахнет лесными ягодами. |
| `mint_fizz` | Мятный шипучий | 2 | `+6` player drunk (**sobriety −6%**) | `+11.6` on Famsul's bar | RGB(83, 225, 178) | `tumbler`, ice | Пахнет прохладной мятой. |
| `plum_mix` | Сливовый микс | 3 | `+9` player drunk (**sobriety −9%**) | `+15.2` on Famsul's bar | RGB(168, 104, 212) | `glencairn` | Пахнет спелой сливой. |
| `orange_pop` | Апельсиновый | 4 | `+12` player drunk (**sobriety −12%**) | `+18.8` on Famsul's bar | RGB(255, 135, 54) | `shot` | Пахнет апельсиновой цедрой. |
| `cherry_ember` | Вишнёвый огонь | 6 | `+18` player drunk (**sobriety −18%**) | `+26` on Famsul's bar | RGB(178, 48, 60) | `glencairn` | Пахнет терпкой вишней. |
| `blue_night` | Синяя ночь | 7 | `+21` player drunk (**sobriety −21%**) | `+29.6` on Famsul's bar | RGB(51, 115, 209) | `flask_shot` | Пахнет черникой и лавандой. |

**`Реролл` (`C`, formerly the English `Change`) — full contents reroll paid in drunk:** after the free use the button turns into `Реролл (+4 хмеля) [C]`, but it actually adds `+4` to `player_drunk` (PLAYER drunkenness! −4% sobriety — the button caption is honest as can be!). Mechanics: a brand-new trio of three distinct drinks is rolled (`_roll_ids()`, respecting `strong_bias`), guaranteed **not** to be the same set that was standing before (re-rolled up to 16 times if it coincidentally matches), in random order. Checks made **before** the reroll do not apply to the new glasses: `checked`/`revealed` burn away with the old contents (a Check- or Pride-revealed glass is forgotten) and the Envy strongest-glass mark burns too. The Check trick itself is **not** banned — to learn a new glass's ABV you simply spend a check card again, as usual. The reroll itself neither grants nor spends check cards: charges are issued only when the bar is called / a new set is dealt, never for pressing reroll. The free reroll (`free_changes_left = 1`) is granted **fresh on every new deal inside the visit** (unlike sins!).

| `F` key (or card click) | Sin name | ID in `SIN_CARDS` | Caption on the bottom card (`short` — verbatim RU) | What `RouletteRound.use_sin` actually does in code |
|---|---|---|---|---|
| `F1` | **Гордыня** | `pride` | Показать настоящий ABV центральной рюмки | Sets `revealed=True` on the **center** glass of the counter (`len(glasses) // 2`), regardless of `round.selected`. Its real ABV is revealed; the selection arrows do not matter for Pride. |
| `F2` | **Похоть** | `lust` | Фам Суль +9 к шкале опьянения сразу | Immediately adds **`+9.0`** to Famsul's drunk bar (`_add_famsul_drunk(9.0)`). Can trigger the `40/40` overflow right on the spot before Lock In! |
| `F3` | **Жадность** | `greed` | Вода ×2 и лечение +14 HP | Sets `greed_active=True` **for the current deal only** (`RouletteRound` attribute: `_next_round()` creates a fresh `RouletteRound` where it is `False` again, while `greed` stays in the carry-over `used_sins`, so you cannot use `F3` again during the same visit!). In the deal where you used Greed, drinking Water on Lock In relieves `−18` drunk instead of `−9` and heals `8 + 14 =` **`+22 HP`** instead of `+8`. |
| `F4` | **Зависть** | `envy` | Правда об этикетках + метка сильнейшего | Tells you honestly in the window message line whether labels are shuffled (`labels_shuffled`) and marks **all glasses tied for the highest real ABV** with the red danger border (`marked_danger` — if two glasses share the max ABV, both are marked!). |
| `F5` | **Чревоугодие** | `gluttony` | Фам Суль залпом пьёт случайный бокал сразу | Famsul **immediately** grabs and drinks a random glass that is not `pre_drunk` yet: marks it `pre_drunk=True` and adds its `famsul_drink_gain(abv)` to her bar (with the normal overflow check!). At Lock In that glass is already empty and she skips it. |
| `F6` | **Гнев** | `wrath` | Сергею −40 HP | Queues a `sergey_damage` event with `amount=40` — turned by `handle_roulette_events` into `damage_boss(40)`, dealing exactly `40` damage to Sergey's HP. |
| `F7` | **Леность** | `sloth` | Полный таймер + следующий Change бесплатно | Resets `time_left = self.duration` (the full `28.0 s`) and sets `free_changes_left = max(1, free_changes_left)` — giving you a free `Change` again in this deal. |

**Sins — once per visit, not per glass:** `used_sins` carries through `_next_round()` into all following deals of the same open window; pressing again prints verbatim `Грех «{name}» уже использован в этом раунде` (despite the word “раунде” in the text, by code it is the whole visit!). The bottom cards themselves print the `short` text, while the data `desc` field holds the expanded description (see the last column of the table above — what `use_sin` really does).

**The visit as a whole:** the window closes after the result **only if** `drinks_completed >= drinks_required`; otherwise — a fresh trio (`Выбор K из N`), with `player_drunk`/`famsul_drunk` and used sins `used_sins` carried over, and the drink set differs from the previous one (up to 8 re-deals + a forced one-slot replacement). How many glasses are needed is decided by sobriety per the `sec-sobriety` table (`1/2/3/5`), and the target **never falls down** inside a visit (`max(...)` after every glass).

**Famsul-bar overflow `40/40`:** the event carries `sergey_damage = 240.0` and `stun_seconds = 5.5`, but the battle handler sets `boss_stun = max(boss_stun, stun + 1.2)` — Sergey's real minimum stun is **`6.7` s**! Damage goes as `damage_boss(240, crit=True, source="famsul_overflow")` — and an honest detail from the `damage_boss` code: **there is no damage multiplier from `crit`**, the flag only paints the number yellow and picks the `hit_crit` sound (damage stays exactly `240`)! The player meanwhile takes **`0` damage**. Sergey yells: “АГХХ... ЧТО ЗА ПЕРЕГАР?! ОНА ДВЕ ВЫПИЛА, А ЛЕЖУ Я!!”. The `_overflow_emitted` flag resets on a new deal, but `famsul_drunk` carries over (and passively decays at `0.55/s` in ordinary battle). This stun also cancels the attacks Sergey has already started (`_interrupt_boss`), except the song-scripted ones; projectiles and puddles already in the air stay.

---

<a id="sec-subtitles"></a>
### 🎤 EN/RU subtitles of DEMON'S-SHOT (`game/game/subtitles.py`)

![Battle «Сергей + Фам Суль» with «Cheers / За встречу!» subtitles and 70% sobriety](images/12_famsul_lyrics.png)
*🖼️ Also Famsul mode, this time with vocals starting: the script searched LRC cues for the first one with `active_cue(mid_t) is not None` inside `2..16` s — that is **`Cheers`** (`start = 1.41`, `end = 2.96` s), and the exact `target_t` computed by the capture script's formula `cue.start + min(0.6, max(0.15, (cue.end - cue.start)*0.4))` is **`2.01` s**. The top-right panel shows `DEMON'S-SHOT`, `Песня: 0:02 / 4:15`, countdown to the drop (~`15.3` s until `17.3`) and upcoming `Дроп №1 — «Пьём до смерти»`, plus `Хмель: 30/100 · Фам Суль 0.0/40` — matching the bottom-left player HUD exactly: `HP 124/140` (`140 * 0.88` rounded up), `Мана 100/100 (+3/с)` and amber **`Трезвость 70%`** (`player_drunk = 30.0` → `sobriety = 70`). Famsul's cutout stands to Sergey's right with her speech bubble. Bottom-center: a compact **pure black opaque box `(0, 0, 0, 255)`** with white text (no outline/shadow, rendered in Fira Code) on two lines: **`Cheers`** (EN on top) and **`За встречу!`** (RU below)! The box is narrow (~210 px) because its width is computed from the actual rendered text width plus horizontal padding — it fits the song line snugly at the very bottom of the canvas (`bottom_margin=10` in HUD's `draw_subtitles_layer`, above the bottom edge and cleanly separated from the side panels).*

The subtitle layer is the `SubtitleRenderer` over a Famsul battle: the English song line goes on the **first line**, the Russian translation from `LYRIC_TRANSLATIONS` (`game/data/lyrics_translation.py`) on the second. Rendering in `render_to`: font **Fira Code** (`assets/fonts/fira-code/FiraCode-VF.ttf`, base size `22 * subtitle_size`, minimum `12`), box **pure black opaque `(0, 0, 0, 255)`**, text **pure white `(255, 255, 255)` with no outline or shadow**, vertical gap between lines `4` px, paddings `pad_x = 26`, `pad_y = 10` in the normal branch. The box stretches in width together with the text: `scale_x_at` smoothly goes from `1.0` to `1.5` over a cue (`1.0 + 0.5 * p`, where `p` is the cue fraction) — the plate literally “breathes” wider toward the line's end, height unchanged.

**How many lines and where ends come from:**
- The song LRC file is parsed in `parse_lrc_entries`: empty markers do **not** create cues, they close the previous line. A line's end is computed as `end = min(t_next, t + text_dur)`, where `text_dur = max(1.55, min(6.2, len(txt)*0.058 + 1.1))`, and if `t_next - t <= text_dur + 0.45` the end is stretched exactly to the next marker; plus a hard ceiling `end = min(end, next_empty_t)` by the nearest empty marker ahead. So lines can also vanish in ordinary pauses between lines — not only in hidden intervals!
- The live renderer total: exactly **`102`** non-empty cues (the last one — `Hahahahaha`, `252.1–253.78` s).
- **Hidden intervals** (`sr.hidden_intervals`, captured live): **`[(108.57, 123.74), (255.22, 999999.0)]`** — from the empty marker `[01:48.57]` (the wordless mega-drop!) to the next non-empty line `[02:03.74]`, and from the final empty marker `255.22` to infinity. Inside these windows `active_cue` always returns `None`, even if binary search found a cue overlapping the interval (the hidden check runs after the search!).

**Why frame `11` has no subtitles but frame `12` does:**
- Frame `12`: the capture script found the first line active inside `2..16` s — the cue **`Cheers`** (`start = 1.41`, `end = 2.96`), and the frame's exact time by its formula `cue.start + min(0.6, max(0.15, (cue.end-cue.start)*0.4))` equals **`2.01` s**. Hence the bottom black box with two lines: `Cheers` / `За встречу!` (on the frame its width is ~210 px — the box is fitted to the text width plus paddings, not full-screen!).
- Frame `11`: `song_time = 20.5` s — inside drop window #1 (`17.30–31.66`), **but** the vocal line `Let's drink until we die` runs `15.40–17.892`, and the next one (`Yeah, at the bottom of the bottle...`) starts only at `31.78` s. A live call confirms: `active_cue(20.5)` = `None`. The drop runs in an instrumental vocal gap — no subtitles is lawful, not a breakage! (The `show_subtitles` setting is explicitly `True` in the capture.)

**When the layer draws and when it does not** (`draw_subtitles_layer` in `battle.py`, called from `App.draw` after emotes):
all conditions are mandatory: `mode == MODE_FAMSUL`, a renderer exists, `show_subtitles == True`, `state == "fight"`, `not world_paused()` (not pause/TikTok/roulette/death-victory) and `video_overlay is None`. The box is set with `max_box_w = 410` and `bottom_margin = 10` — in the central corridor between the left player panel and the right abilities panel.
**An open console does NOT hide subtitles**: there is no `console.is_open` check in the conditions, and `App.draw` draws subtitles **before** the console (the console is a top strip `430` px tall, subtitles are at the bottom edge). Music stands paused with the console open, so the song line simply stays hanging in place (the old README wrongly claimed the opposite — fixed per code!).

**Subtitle size — three different limits, do not confuse them:**
- in the console `SETTINGS`: `subtitle_size` of type `float` in range **`0.7..1.6`** (the `set` command check!);
- on `settings.json` read in `SettingsManager` the value is clamped to **`0.75..1.4`** (so after a restart `1.6` becomes `1.4`!);
- the UI settings button (tab `Геймплей`, the “Субтитры песни EN/RU (Фам Суль)” row) steps the size by `+0.25` with wrap: `nxt = round(cur + 0.25, 2); if nxt > 1.4: nxt = 0.8` — real button values: `0.8 → 1.05 → 1.3 → (1.55 > 1.4) → 0.8...`. The renderer's base line size is `22 * subtitle_size`.

---
