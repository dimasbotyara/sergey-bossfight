# 🏆 Menus, achievements, tutorial, museums and settings

> 🇬🇧/🇷🇺 <a href="menus.ru.md">🇷🇺 Русская версия</a> · <a href="../README.md">⬆️ Main README</a>

Everything around the battle: splash intro, achievements, the 19-stage tutorial, drop practice, all the museums, settings and secrets.

## 📑 In this file

- [🎬 Nickname intro animations before the menu](menus.md#sec-splash)
- [🏆 Achievements, practice, tutorial and museums](menus.md#sec-museums)
- [🎨 Settings: 6 tabs, 4 themes, 3 fonts, 5 difficulties](menus.md#sec-settings)
- [🔓 Secrets and easter eggs](menus.md#sec-secrets)

---

<a id="sec-splash"></a>
## 🎬 Nickname intro animations before the menu

A regular `python main.py` launch now opens with one of **7 short intros** animating the nickname **`dimasbotyara`** to the `sasha-tania-smeshnoi-zvuk` meme sound (**5.69 s** long, the melody drops at **4.34 s**), then the main menu appears.

| # | Key | What happens |
|---|---|---|
| 1 | `crusher` | The nickname types itself smoothly; on the drop Sergey belly-flops from above, knocks out half of the letters and keeps falling |
| 2 | `pixels` | The screen breaks into pixels that fly together into the nickname on the drop |
| 3 | `glitch` | The nickname keeps appearing and vanishing with red/green shifts and VHS noise, then the screen collapses like an old TV |
| 4 | `chase` | Letters on little legs run away from a giant laser-eyed Sergey, scatter on the drop and regroup |
| 5 | `zoom` | A tiny nickname grows with the beat until the camera dives into the letter “o” |
| 6 | `typewriter` | Letters drop one by one with a dull thud; on the drop the nickname flashes and glitches |
| 7 | `symmetry` | Sergey's photo mirrors every 0.2 s above the caption `symmetry.`, which turns into the nickname for 0.3 s every 1.5 s |

- **Order:** random, but every variant not yet seen is shown first (remembered in `splash_seen` / `splash_last` in `profile.json`); then a new round starts without repeating the last one.
- **Skip:** any key or mouse button goes straight to the menu. `F11` (fullscreen), `F12` (screenshot), the console key and the mouse wheel don't count.
- **No intro:** `--mode anya`, `--mode famsul` and `--smoke-seconds` start as before.
- **Code:** `game/scenes/splash/`. A specific variant can be shown from Python: `app.show_splash("zoom")`.
- The thud in variant 6 is the `intro_thud` synth effect (`make_thud` in `tools/synth_sources.py`).

---

![Main menu of Sergey Bossfight v0.1.0](images/01_main_menu.png)
*🖼️ Main menu on a fresh temporary profile (0 progress, `bar` theme «Паб «Пандемониум»», Pixeloid font). At the top: the `СЕРГЕЙ БОССФАЙТ` logo and a subtitle about `димас ботяра` (140 HP, 100 mana) and `HP Сергея 9600` (the default «Честный» difficulty). On the left: two mode cards — `Сергей + Аня` (`«Светлячки в небе»`, pink button `Играть: Сергей + Аня!`) and `Сергей + Фам Суль` (`DEMON'S-SHOT - 126 BPM`, golden button `Играть: Сергей + Фам Суль!`) — and below them a **2×5 grid of 10 section buttons** (Codex, Achievements, Sergey Museum, Cursors Museum, Endings Gallery, Drop Practice, Stats, Settings, Help/Rules, Tutorial). Under the grid in the left panel there is empty space (the static `кликаешь=лох` inscription was removed: Sergey may now say it in the poke bubble when clicked). On the right: panel `Сергей — босс (тыкай по нему мышкой!)` with Sergey's photo on a green pedestal and the line `«ты не выиграешь эту игру из-за своего поведения»` in a dark quote box. Below the pedestal: `Ачивки 0/50 · Кодекс 0/42 · Концовки 0/6`, the button `Сложность: Честный «67»`, and a small grey bottom hint `Секрет: набери «окакъ» на клавиатуре прямо в меню!`. The secret has NOT been typed on this frame: there is no `СЕКРЕТ ПОЙМАН` banner and no toast, and there is no poke counter drawn on the menu canvas.*

<a id="sec-museums"></a>
## 🏆 Achievements, practice, tutorial and museums

### Achievements: 50 pieces, a filter of 3 states (not by categories!), 5 pages of 12

![Achievements screen — 50 achievements, page 1 of 5](images/06_achievements.png)
*🖼️ The `AchievementsScene` on a fresh profile (`0` unlocked). Header: `← Назад`, title `Достижения`, centered dark filter button **`Фильтр: все 50`** and `Открыто: 0 / 50` on the right. That single button cycles exactly 3 states (`filter_mode` 0→1→2): `Фильтр: все 50`, `Фильтр: только открытые`, `Фильтр: только закрытые` — there is NO category filter on screen (even though the 9-entry `ACHIEVEMENT_CATEGORIES` constant with «Все» exists in data, `AchievementsScene` does not use it!). On `Стр. 1 / 5` we see a **3×4 grid of 12 cards** — exactly the first 12 entries of `ACHIEVEMENT_DEFS` from «Первый контакт» (`0/1`) to «Истинная форма» (`0/1`), including `0/2`, `0/5`, `0/10` and `0/25` cards. Cards show a dimmed emote, an empty progress bar and `0/target` text on the right; beneath the emote a tiny grey caption draws `category` sliced to 11 chars (`d['category'][:11]`). The `reward` field is never drawn — despite a code comment above it mentioning «звание-награда», the string drawn there is `category`!*

The `AchievementsScene` screen (`game/scenes/codex_stats.py`): grid **3×4 = 12 cards per page**, `per_page=12`, total **5 pages** (`Стр. 1 / 5` … `Стр. 5 / 5`), buttons `◀ Назад` / `Вперёд ▶`, a header with the counter `Открыто: N / 50`.

**The filter is one button with three states** (`filter_mode` cycles `0→1→2`):
`Фильтр: все 50` → `Фильтр: только открытые` → `Фильтр: только закрытые` → back to all. **There is no filter by categories on the screen!** The `ACHIEVEMENT_CATEGORIES` constant in data holds 9 entries (`Все` + 8 real categories), but the achievements scene does not use it for filtering. The real categories in data (counted over `ACHIEVEMENT_DEFS`): **Бой — 13, Чат и мемы — 8, Флекс — 7, Выпивка — 6, Концовки и кодекс — 5, Секреты — 5, Музыка и дропы — 3, Компаньоны — 3** (sum `50`). The small grey caption under a card icon draws `category`, truncated to 11 characters (`d['category'][:11]` — that is why «Чат и мемы» fits entirely in exactly 11 characters, while long categories are visually cut on cards).

**Card and toast:**
- Opened: golden frame, bright icon, `title` + `desc` verbatim, progress bar full, checkmark `✓` on the right.
- Locked ordinary: dimmed icon (alpha `115`), `title`/`desc` visible, progress as-is (`N/target`, and at `target >= 100` — just the shot/damage number without a fraction), `N/target` on the right.
- Locked **secret** (`secret=True`): header **`??? (Секретное достижение)`**, description **`Условие держится в секрете — проявите любопытство в игре!`**, progress forcibly `0`, `?` instead of a number on the right.
- **Toast on opening** (`ДОСТИЖЕНИЕ ОТКРЫТО!` in `widgets.py`, lives about `4,8` s): only the achievement `title` and `desc` — the **`reward`** field from data is drawn nowhere on screen (neither in the toast nor on the card; the «Звание-награда» comment in the card code is misleading — under the icon what is actually drawn is `category`!). The old invented «honorary titles» («Друг черепа», «Человек-лимон», «Ди-джей из войса» etc.) are exactly those `reward` strings, which the player never sees!

| No. | `id` | `title` shown on card & in toast | `desc` shown on card & in toast (verbatim RU from data) | Category `category` (verbatim) | `target` and kind | How it is actually awarded in code (`reward` is NEVER drawn in game!) |
|---|---|---|---|---|---|---|
| 1 | `first_step` | Первый контакт | Начать бой хоть с одним вариантом босса. | `Бой` | 1 (normal) | `battles_started >= 1` — start any real battle (tracked via `profile` stats and `refresh()`). |
| 2 | `win_anya_once` | Семейный куш | Победить связку «Сергей + Аня». | `Бой` | 1 (normal) | `wins_anya >= 1` — win the «Сергей + Аня» mode once (`record_win('anya', ...)`). |
| 3 | `win_famsul_once` | После закрытия бара | Победить связку «Сергей + Фам Суль». | `Бой` | 1 (normal) | `wins_famsul >= 1` — win the «Сергей + Фам Суль» mode once (`record_win('famsul', ...)`). |
| 4 | `win_both` | Обоим показал | Одолеть и Аню с Сергеем, и Фам Суль с Сергеем. | `Бой` | 2 (normal) | `agg_checks` in `refresh()` computes `min(2, (wins_anya>0)+(wins_famsul>0))` — win once in each of the two modes. |
| 5 | `wins_5` | Пять портретов в рамку | Победить босса 5 раз (в любых режимах). | `Бой` | 5 (normal) | `total_wins = wins_anya + wins_famsul >= 5` — 5 total wins in any combination of modes. |
| 6 | `hard_win` | Без шансов, лох пузатый | Победить на сложности «Хардкор „лох пузатый“». | `Бой` | 1 (normal) | In `_enter_victory` it checks strictly `difficulty == 'hard'` (`Хардкор «лох пузатый»`). `nightmare` (`Кошмар`) does NOT grant it even though it is harder! |
| 7 | `no_hit_win` | Даже не задело | Победить босса, получив не больше 10 единиц урона за весь бой. | `Бой` | 1 (normal) | In `_enter_victory`: `damage_taken <= 10.0` — take at most 10 damage in the current life (`damage_taken` resets on Re:Zero!). |
| 8 | `speed_win` | Недолго шуметь | Победить босса быстрее чем за 75 секунд. | `Бой` | 1 (normal) | In `_enter_victory`: `battle_time < 75.0` — win in under 75 seconds of combat time `battle_time` (which does not advance on pause, roulette, TikTok, death or Re:Zero). |
| 9 | `death_1` | Тело упало | Умереть хотя бы раз и услышать, что о тебе думает Сергей. | `Чат и мемы` | 1 (normal) | `deaths >= 1` — die once (`_enter_death` increments `deaths` in the profile with `save=True`). |
| 10 | `deaths_10` | Постоянный клиент ВЛС | Потерпеть 10 поражений. | `Чат и мемы` | 10 (normal) | `deaths >= 10` — 10 cumulative deaths in the profile. |
| 11 | `deaths_25` | Парень из Re:Zero (без маны) | Умереть 25 раз и всё равно продолжать нажимать «Попробовать ещё раз». | `Чат и мемы` | 25 (normal) | `deaths >= 25` — 25 cumulative deaths in the profile (`STAT_ACHIEVEMENTS` counts deaths themselves, not clicks on the Retry button). |
| 12 | `femboy_first` | Истинная форма | Впервые активировать ульту «Фембой-прилив». | `Флекс` | 1 (normal) | `femboy_ults >= 1` plus `grant('femboy_first')` inside `try_femboy_ult` — activate the femboy form once. |
| 13 | `femboy_10` | Розовый калибр | Превращаться в фембой-форму 10 раз. | `Флекс` | 10 (normal) | `femboy_ults >= 10` (`STAT_ACHIEVEMENTS`) — transform 10 times total (saved to disk immediately). |
| 14 | `femboy_kill` | Убит стилем | Добить Сергея, пока ты в форме фембоя. | `Флекс` | 1 (normal) | In `_enter_victory`: `by_femboy or self.femboy_timer > 0` — finish Sergey while femboy form is active. |
| 15 | `drops_1` | Всё поплыло | Пережить свой первый дроп в «Выстреле демона». | `Музыка и дропы` | 1 (normal) | `drops_survived >= 1` — survive until the END of a drop window in Famsul mode (`_update_music_drops` adds `+1` when leaving an active drop window with `player_hp > 0` and `state == 'fight'`, and also heals `+8 HP`!). |
| 16 | `drops_5` | Пять дропов — ни одного мозга | Пережить 5 дропов в сумме. | `Музыка и дропы` | 5 (normal) | `drops_survived >= 5` — survive 5 drop windows to their end across your profile (cumulative). |
| 17 | `drop_finale` | Дотянул до финального рейва | Дожить под музыкой Фам Суль до финального дропа после 3:38. | `Музыка и дропы` | 1 (🔒 secret) | 🔒 Secret. In `_update_music_drops` inside a drop window with `st >= 218.59` (the final drop at `218.59 s` = `3:38.59` of DEMON'S-SHOT) `grant('drop_finale')` is called (once per life via `drop_finale_done`). |
| 18 | `drink_win_1` | Минимум крепости | Выбрать самый слабый напиток в шот-рулетке. | `Выпивка` | 1 (normal) | `drinks_won >= 1` — win a Shot Roulette round: `good_for_player=True` means your glass had the minimum ABV of the three (ties with min ABV count as your win!). Winning also restores `+25` mana and increments `roulette_streak`. |
| 19 | `drink_lose_1` | Перепутал бутылочку | Ошибиться в шот-рулетке и испытать на себе крепкий напиток. | `Выпивка` | 1 (normal) | `drinks_lost >= 1` — lose a Shot Roulette round (`not good_for_player` in `on_roulette_result`). Despite the word «крепкий» («strong») in `desc`, the code counts ANY lost round — e.g. drinking the 0-ABV berry juice when −3-ABV Water was on the table! Death at 100 drunk skips `on_roulette_result`. |
| 20 | `hellspirytus` | Это точно не вода | Выпить Хеллспиритус с крепостью 9. | `Выпивка` | 1 (normal) | `hellspirytus_drunk >= 1` — drink the `abv == 9` drink (`Хеллспиритус`, the near-black purple smoking flask) in roulette. |
| 21 | `famsul_out` | Излила душу (по-нашему) | Довести Фам Суль до предела опьянения оставленными ей крепкими рюмками. | `Выпивка` | 1 (normal) | `famsul_drunk_out >= 1` — push Famsul's bar to `40/40` overflow in Shot Roulette (`famsul_overflow` event increments the stat with `save=True`). |
| 22 | `drunk_max` | Максимум перегара | Довести своё опьянение до предела в 100. | `Выпивка` | 100 (normal) | Code quirk: target is `max_intoxication_reached >= 100`, and `max_stat('max_intoxication_reached', ...)` runs in `on_roulette_result` — but `_check_drunk_death()` runs BEFORE `_apply_live_events()` and calls `round.drain_events()`, discarding the result event! At exactly `100` drunk you die immediately (`player_hp = 0`, `_enter_death`), so the stat peaks at `99` in normal play. Documented honestly as a code-level catch-22. |
| 23 | `roulette_streak_3` | Три рюмки — ноль ошибок | Собрать серию из 3 верных рюмок подряд. | `Выпивка` | 3 (normal) | `best_roulette_streak >= 3` — win 3 roulette rounds in a row (`roulette_streak` resets on a loss, `best_roulette_streak` stores your record). |
| 24 | `intercept_1` | Галантный штурмовик | Замахнуться на компаньона и заставить Сергея принять удар на себя. | `Компаньоны` | 1 (normal) | `intercepts_by_sergey >= 1` — make Sergey intercept an attack aimed at the companion (`try_hit_companion`). |
| 25 | `intercept_10` | Он носится как пуля | Увидеть 10 перехватов ударов Сергеем со скоростью звука. | `Компаньоны` | 10 (normal) | `intercepts_by_sergey >= 10` — 10 interceptions total in the profile. The stat is throttled by `comp_intercept_cd = 0.42 s`. |
| 26 | `hide_15` | Прячутся за спину | Приблизиться к компаньону так, чтобы он спрятался за Сергеем, 15 раз. | `Компаньоны` | 15 (normal) | `companion_hides >= 15` — get closer than `275 px` (`COMPANION_HIDE_DISTANCE`) to the companion so she hides behind Sergey (counter increments on entering hiding; step back beyond `330 px` / `COMPANION_SAFE_DISTANCE` for her to come out). |
| 27 | `parry_miss_1` | Мимо — значит мимо | Сделать так, чтобы ближняя атака Сергея ушла в пустоту (звук парирования!). | `Бой` | 1 (normal) | `sergey_melee_misses >= 1` — `_boss_melee_missed` runs BOTH when Sergey misses a melee swing/dash (`melee_smack`, `charge_dash`, phantom clone) AND when you parry his melee strike with `parry`. Dodging works too! |
| 28 | `parry_miss_50` | «Оно не регает!» | Довести до 50 промахов ближнего боя Сергея. | `Бой` | 50 (normal) | `sergey_melee_misses >= 50` — 50 such melee whiffs (including melee hits parried by you) in profile stats. |
| 29 | `reflect_kill` | Верните отправителю | Добить Сергея отражённым клинком снарядом. | `Бой` | 1 (🔒 secret) | 🔒 Secret. Granted in `_enter_victory` when `reflected=True` — Sergey is finished off by a projectile with `reflected=True` (reflected by your slash arc `slash` or parry `parry`). |
| 30 | `shots_1000` | Маномёт заводской | Выпустить 1000 мана-снарядов. | `Флекс` | 1000 (normal) | `shots_fired >= 1000` — 1,000 mana shots in profile stats. Detail from code: normal shots call `add_stat('shots_fired', 1)` once per ball, while femboy-form shots call it INSIDE the 3-heart fan loop (`+3` per fan shot!). |
| 31 | `potions_150` | Любитель синего | Собрать 150 зелий маны на арене. | `Флекс` | 150 (normal) | `potions_collected >= 150` — pick up 150 blue mana potions (`kind='potion'`, `+26` mana each). Red healing hearts (`heart`, `+20 HP`) do not count. |
| 32 | `crates_40` | Мебель в чёрный список | Разбить 40 ящиков и бочек на арене. | `Флекс` | 40 (normal) | `crates_broken >= 40` — despite «crates and barrels» in `desc`, the code only increments `crates_broken` inside `if pr.kind == 'crate':`! Breaking barrels (`kind == 'barrel'`) causes an explosion instead and does NOT increase this stat! Break 40 wooden crates (with your `slash` arc or by luring Sergey's melee strikes into them). Bonus: each broken crate drops a pickup (`72%` mana potion `potion`, `28%` healing heart `heart`). |
| 33 | `damage_100k` | Разбитое самолюбие | Нанести Сергею суммарно 100 000 единиц урона. | `Флекс` | 100000 (normal) | `damage_dealt >= 100000` — deal 100,000 total damage to Sergey on your profile (`damage_boss` records every point, including `source='intercept'` damage Sergey takes protecting companions!). |
| 34 | `burger_dodge` | Диета — наше всё | Пережить приземление 100 бургеров. | `Бой` | 100 (normal) | `burgers_dodged >= 100` — in the burger rain (`burgers_rain`): if a burger explodes with distance `d` to you satisfying `hz['r'] < d <= 260.0`, it adds `burgers_dodged + 1` (getting hit inside `r` hurts instead!). |
| 35 | `first_retry` | Новый круг | Нажать «Попробовать ещё раз» после смерти. | `Чат и мемы` | 1 (normal) | `grant('first_retry')` inside `_start_retry` when `self.state == 'dead'` — press «Попробовать ещё раз» (or `Space`/`Enter`/`R` on the disappointment phase) after dying. |
| 36 | `tiktok_1` | Алгоритмы против тебя | Пережить редкое вторжение ТикТок-видео прямо посреди боя. | `Чат и мемы` | 1 (normal) | `tiktoks_watched >= 1` — incremented in `_tiktok_finish` whenever an in-battle TikTok closes (either watched to its end OR skipped once the skip button unlocks!). |
| 37 | `museum_20` | Ушами в чат | Прослушать 20 разных мем-звуков в Музее звуков. | `Чат и мемы` | 20 (normal) | `museum_distinct_sounds >= 20` — listen to 20 DIFFERENT meme sounds in the Sounds Museum (`museum_sound_names` unique list in profile). The toast/title is «Ушами в чат» (`reward` strings like «Ди-джей из войса» are never drawn!). |
| 38 | `cursors_220` | Мышиный король | Открыть полную сетку всех 220 курсоров в Музее курсоров. | `Чат и мемы` | 220 (normal) | `cursors_220` (`target=220`) is granted on OPENING the Cursors Museum: `CursorsScene.enter()` calls `give_progress('cursors_220', 220)`. All 220 slots are on one screen. |
| 39 | `ending_1` | Одна история закрыта | Увидеть любую концовку после победы. | `Концовки и кодекс` | 1 (normal) | `agg_checks` in `refresh`: `len(profile.data['endings']) >= 1` — mark 1 ending as seen in your profile (`profile.mark_ending(...)` in `EndingScene.enter`). |
| 40 | `ending_3` | Три версии реальности | Открыть 3 разные концовки из 6. | `Концовки и кодекс` | 3 (normal) | `len(profile.data['endings']) >= 3` — collect 3 different endings out of 6 (can be done in one sitting after a win using «Выбрать другую из 6 концовок» on each ending screen!). |
| 41 | `ending_6` | Все шесть параллельных чатов | Собрать все 6 концовок. | `Концовки и кодекс` | 6 (🔒 secret) | 🔒 Secret. `len(profile.data['endings']) >= 6` — collect all 6 endings. There are only 3 achievements for endings (`ending_1`, `ending_3`, `ending_6`). |
| 42 | `codex_10` | Знает его приёмы | Увидеть в бою 10 разных атак босса. | `Концовки и кодекс` | 10 (normal) | `codex_10` receives `cnt = len(profile.data['discovered_attacks'])` from `BattleScene.discover(att_id)` — record 10 different boss moves performed in battle. |
| 43 | `codex_all` | Полное досье на Сергея | Открыть в кодексе все основные атаки босса (для обоих компаньонов). | `Концовки и кодекс` | 42 (normal) | `codex_all` receives that same `cnt` with `target=42` — all 42 IDs of `ALL_CODEX_IDS`. Since 3 moves are `mode='anya'` and 7 are `mode='famsul'`, you must fight both companions' bosses. |
| 44 | `poke_20` | Ткнул пальцем в босса | 20 раз кликнуть по Сергею в главном меню. | `Чат и мемы` | 20 (normal) | NOT secret (`secret=False`)! Click Sergey (`poke_rect`) 20 times in the main menu: `menu_sergey_pokes` grows and `give_progress('poke_20', min(20, pokes))` is called. No counter is drawn on the menu canvas. |
| 45 | `seconds_600` | С ним и минуты мало | Прожить суммарно 10 минут боя. | `Бой` | 600 (normal) | `battle_seconds >= 600` — spend 600 cumulative seconds of active `battle_time` in the profile (`battle_seconds` ticks +1 once per whole second inside the active `fight` branch only). |
| 46 | `moral_decay_600` | Абсолютный моральный распад | 10 минут чистого геймплея: без пауз, рулеток и тиктоков. Только ты и Сергей. | `Секреты` | 600 (🔒 secret) | 🔒 Secret — and here is the big code truth: `STAT_ACHIEVEMENTS['moral_decay_600']` maps to the EXACT SAME `('battle_seconds', None)` stat with the same `target=600` as `seconds_600`! `battle_seconds` is cumulative across your whole profile (continuity in a single run is NOT checked!). So after 600 total seconds of `battle_time` in the profile, BOTH `seconds_600` and `moral_decay_600` unlock. |
| 47 | `secret_skull` | Ты нажимал на череп? | В «Галерее эмоций» пооткрывать частицы и особо усердствовать с черепом. | `Секреты` | 25 (🔒 secret) | 🔒 Secret. `emotion_skull_clicks >= 25` — click the `skull` emote card 25 times in the Emotes Gallery (`EmotesScene`), which already opens on page 3 of 4 with `skull` selected. |
| 48 | `secret_lemon` | Кислая любовь | Настоять в кислых лужах лимона суммарно 20 секунд. | `Секреты` | 20 (🔒 secret) | 🔒 Secret. `lemon_seconds >= 20` — spend 20 cumulative seconds in puddles with `kind == 'lemon'` spawned by `lemon_puddles` («Кислый лимонад»: 7 puddles, `r=92` px, `14 s` duration, `3` HP damage per `0.55 s` tick!). NOT `lemonade_flood` (`kind == 'lemonade'`, `r=175`, `11 s` life, `+5` drunk per `0.8 s`, zero HP damage, never increases `lemon_seconds`)! |
| 49 | `low_mana_win` | Ни капли синего | Победить босса, потратив за весь бой не больше 40 единиц маны. | `Секреты` | 1 (🔒 secret) | 🔒 Secret. In `_enter_victory`: `self.mana_spent_total <= 40.0` — win having spent at most 40 mana in this life (all `_spend_ability` costs plus drunk surcharges count; `mana_spent_total` resets to `0` on Re:Zero). |
| 50 | `okak_secret` | ОКАКЪ | В главном меню поймать фирменное слово Сергея. | `Секреты` | 1 (🔒 secret) | 🔒 Secret. Type `окакъ` via scancodes in the main menu (`_check_okak_typing` matches the last 5 scancodes against either `self.okak_target = (KSCAN_O, KSCAN_K, KSCAN_A, KSCAN_K, KSCAN_RIGHTBRACKET)` or `ru = (KSCAN_J, KSCAN_R, KSCAN_F, KSCAN_R, KSCAN_RIGHTBRACKET)`). Full key instructions in the Secrets section. |

`STAT_ACHIEVEMENTS` is the dictionary of statistical achievements (`id → (stat key, extra check)`): `refresh()` in the achievements service each time recalculates progress from profile stats (`battles_started`, `wins_*`, `deaths`, `femboy_ults`, `drops_survived`, `drinks_won/lost`, `hellspirytus_drunk`, `famsul_drunk_out`, `max_intoxication_reached`, `best_roulette_streak`, `intercepts_by_sergey`, `companion_hides`, `sergey_melee_misses`, `shots_fired`, `potions_collected`, `crates_broken`, `damage_dealt`, `burgers_dodged`, `tiktoks_watched`, `museum_distinct_sounds`, `battle_seconds`), while the aggregate `win_both`, `ending_1/3/6` are counted by a separate `agg_checks` verification over profile dictionary lengths!

### Tutorial with Sergey: 19 stages, immortality, a training copy of the profile

![Tutorial with Sergey — training arena on stage 4 «Отражение»](images/09_tutorial.png)
*🖼️ The `TutorialScene` on a grassy field with trees, bushes and crates (the capture script sets `t.stage = 3` — the 4th of 19 stages — and `t.boss_hp` to 85%). Top-left badge `ОБУЧЕНИЕ - Сергей`. On the right, a large dark goal card with golden border: amber `ЦЕЛЬ 4/19`, title `Отражение`, the goal text `Отбей снаряд дугой в сторону курсора. Синяя обводка исчезает через 0,5 секунды — тогда снаряд можно отбить.` and amber caption `Кнопка: ПКМ`. On the field, `димас ботяра` stands in the middle, a blue mana orb is approaching him from Sergey on the right, and Sergey stands with his sticker and a thin pink health bar overhead. Above the bottom-left player block is Vlad's badge `Влад готов! Нажми V` with the special tutorial subtitle `Учебный вызов без урона` (Vlad's call deals no boss HP damage in tutorial!). The bottom-left player block is titled `димас ботяра · неуязвим` and has bars `Здоровье 140/140` and `Мана 100/100` (no sobriety bar, no regen rate in brackets). Bottom-center banner: `Сергей: «Верни мне снаряд!»`, and pale text `Esc — пауза / выход` in the extreme bottom-left corner. There is no «Далее» button visible on this `slash` stage — it advances by actually reflecting a projectile.*

The tutorial opens with the main-menu grid button **`Обучение с Сергеем`** (wide 10th button — it calls `app.start_tutorial()`; note: `app.open_section('tutorial')` for this key throws `KeyError`, because the `open_section` dictionary has no such key — only the direct method!) or the first-launch modal (see «Секреты» about entering `окакъ` — the «Пройти обучение?» modal blocks input!).

- **Immortality and training damage:** `TutorialScene` overrides `_hurt_player` — always returns `False` (health is never removed, only the shield nicely absorbs training hits and counts `stage_shield_blocks`); the overridden `damage_boss` does not remove boss HP, it only pops «Попадание!» and counts `stage_hits`. The player card in the tutorial is signed `димас ботяра · неуязвим` (frame `09`), scales — `Здоровье 140/140` (the word «Здоровье», not «HP»!) and `Мана 100/100` without a regeneration parenthesis.
- **Profile copy:** during every tutorial frame `update` temporarily substitutes `app.profile` and `app.achievements` with training copies (`_training_profile`/`_training_achievements`) and restores the real ones in `finally` — battle actions in the tutorial do **not** write into the real profile and grant no real achievements!
- **Tutorial pause:** `Esc` toggles the tutorial scene's **own** `self.paused` flag (not the battle `b.paused`!): on pause — a separate plate with **Продолжить** (`resume_btn`) and **Выйти** (`exit_btn`) buttons, music pauses; without pause the `Esc — пауза / выход` hint hangs in the bottom-left corner of the canvas (visible on frame `09`!).
- **Stage transitions** — exactly per the `checks` dictionary in `tutorial.py`: `move` — walked `>= 100` px (`walked`); `dash`/`blink` — fresh cooldown went to `> 0`; `attack` — `stage_hits > 0`; `slash`/`parry` — `stage_reflections > 0` (arc zart and parry respectively!); `shield` — `stage_shield_blocks > 0`; `ult` — form activated; `ult_attack` — shot in form + `stage_time >= 1.0` (meanwhile `femboy_timer` at the stage is specially held `>= 3.0` s!); `pickup`/`health_pickup` — exactly the training item picked up (`_target_pickup`); `vlad` — `stage_vlad_calls > 0`.
- **Goal-card buttons:** `Далее` (`next_btn`, click counts only at `can_continue` — for `info` immediately, for demo attacks after `stage_time >=` demo duration from `PRACTICE_ATTACKS`: lasers `3.5` s, bombs `4.0` s, planes `7.0` s), `Посмотреть видео` (`video_btn`, only at the `practice_video` stage — launches `trigger_tiktok(force=True)`, and closing the show itself calls `_next_stage()`!), on the last stage — `Завершить обучение` (`finish_btn`): sets **`tutorial_completed = True`** in `settings.json` (saved to disk!) and closes the tutorial. While the setting is not set, on each entry into the main menu (once per session, flag `_tutorial_prompt_seen`) the «Пройти обучение?» modal may pop up with `Да, начать!` / `Нет, позже` buttons — its input blocks the `окакъ` easter egg (see `sec-secrets`)!

| Stage | Title `STAGES[i][0]` (verbatim) | `action` code (`STAGES[i][3]`) | Goal text on right card (`STAGES[i][1]`, verbatim RU) | Bottom quote banner (`STAGES[i][2]`, verbatim RU) | Exact advance condition from `tutorial.py` |
|---|---|---|---|---|---|
| 1 | **Передвижение** | `move` | Пройди немного по арене. Управление можно изменить в настройках. | `Сергей: «Начнём с движения!»` | Auto-advances once total distance walked in this stage reaches `self.walked >= 100` px. |
| 2 | **Рывок** | `dash` | Сделай рывок. Во время рывка ты ненадолго неуязвим. | `Сергей: «Попробуй увернуться!»` | Auto-advances when a fresh dash starts (`dash_cd` goes from `<= 0` to `> 0`). |
| 3 | **Выстрел маной** | `attack` | Наведи курсор на Сергея и попади в него. Мана постепенно восстанавливается. | `Сергей: «Ну-ка, попади!»` | Auto-advances once one of your mana shots hits Sergey (`stage_hits > 0`; tutorial `damage_boss` is overridden to never damage boss HP and just count hits and show «Попадание!»). |
| 4 | **Отражение** | `slash` | Отбей снаряд дугой в сторону курсора. Синяя обводка исчезает через 0,5 секунды — тогда снаряд можно отбить. | `Сергей: «Верни мне снаряд!»` | Auto-advances when an enemy projectile is reflected specifically by the slash arc (`_in_slash` True → `stage_reflections > 0`). Sergey fires slow practice orbs every `2.5 s` (teleporting to `270 px` range if too far for an honest 0.5 s window). |
| 5 | **Парирование** | `parry` | Подожди, пока снаряд подлетит и синяя обводка исчезнет, затем парируй рядом с собой. | `Сергей: «А теперь парируй!»` | Auto-advances when an orb is reflected by parry (`parry_timer > 0` and NOT from `do_slash` → `stage_reflections > 0`). Practice orbs fire every `2.5 s`. |
| 6 | **Щит** | `shield` | Включи щит и прими им выстрел Сергея. Щит поглощает урон, но тратит ману. | `Сергей: «Защищайся!»` | Auto-advances when your active shield absorbs a practice orb (`stage_shield_blocks > 0` inside tutorial's overridden `_hurt_player`). |
| 7 | **Телепорт** | `blink` | Наведи курсор и нажми телепорт: прыгнешь к нему и ненадолго станешь неуязвимым. Удержи кнопку, чтобы увидеть дальность. | `Сергей: «Куда пропал?!»` | Auto-advances when Blink triggers (`blink_cd` changes from `<= 0` to `> 0`). |
| 8 | **Особая форма** | `ult` | Активируй фембой-прилив: выстрелы станут веером сердечек, а мана восстанавливается быстрее. | `Сергей: «Вот это превращение!»` | Auto-advances when femboy form activates (`femboy_timer` goes from `<= 0` to `> 0`). |
| 9 | **Выстрел в форме** | `ult_attack` | Пока действует фембой-прилив, выстрели: вместо одного снаряда полетит веер сердечек. | `Сергей: «Сразу три?!»` | During this stage `femboy_timer` is held at `>= 3.0` s so the form never expires early. Advances once you fire a shot in femboy form (`stage_femboy_shots > 0`) and `stage_time >= 1.0` s. |
| 10 | **Зелье маны** | `pickup` | Подбери синее зелье на земле: оно восстанавливает ману. Красное зелье лечит. | `Сергей: «Подбирай припасы!»` | Spawns one blue mana can (`potion`) for the goal and sets mana to `50`. Advances once that specific can is picked up (`self._target_pickup not in self.pickups`). |
| 11 | **Зелье здоровья** | `health_pickup` | Подбери красное зелье: оно восстанавливает 20 здоровья. Здесь здоровье временно снижено только для примера. | `Сергей: «Не забудь полечиться!»` | Spawns one red healing item (`heart`) and temporarily sets `player_hp = max_player_hp - 50` (`90`) so the `+20 HP` heal is visible. Advances once picked up. |
| 12 | **Влад в войсе** | `vlad` | Нажми V, чтобы позвать Влада. В бою он орёт Сергею в уши 5 секунд: тот оглушён и понемногу теряет 240 здоровья. Перезарядка 28 секунд; здесь урона нет. | `Сергей: «Только не Влад!»` | Call Vlad with `KSCAN_V` (the physical `V` key — Russian `М` on ЙЦУКЕН); clicking the badge does not call him. Tutorial's `trigger_vlad_voice` calls base with `deal_damage=False` (`stage_vlad_calls` increments). |
| 13 | **Компаньонки** | `info` | В бою с Аней или Фам Суль не стреляй по компаньонке: Сергей перехватит попадание. У каждой свои механики. | `Сергей: «Не трогай их!»` | Info slide: no combat check in `checks` (`False`). Advance via the **«Далее»** button (`can_continue` is True for `action == 'info'`). |
| 14 | **Трезвость и видео** | `info` | С Фам Суль следи за трезвостью: вода восстанавливает её и лечит. Тикток ставит бой на паузу; пропуск доступен через 10 секунд. | `Сергей: «Воду не забывай!»` | Info slide: no combat check in `checks` (`False`). Advance via the **«Далее»** button (`can_continue` is True for `action == 'info'`). |
| 15 | **Лазеры** | `practice_laser` | Сергей целится линиями, затем стреляет лучами. Уходи в сторону от линии! После показа нажми «Далее». | `Сергей: «Не стой под прицелом!»` | Demo loop of Sergey's `eye_lasers` attack (see `PRACTICE_ATTACKS`). The **«Далее»** button only accepts clicks once `can_continue` (`stage_time >= 3.5` s). |
| 16 | **Бомбы** | `practice_bombs` | Тени показывают, куда упадут бомбы. Отойди от них или используй рывок! После показа нажми «Далее». | `Сергей: «Берегись сверху!»` | Demo loop of `sky_bombs_frag` (bombs with target shadows). **«Далее»** accepts clicks once `can_continue` (`stage_time >= 4.0` s). |
| 17 | **Самолёты** | `practice_planes` | Во время авианалёта самолёты сбрасывают бомбы. Следи за тенями и уходи из опасных мест. После показа нажми «Далее». | `Сергей: «Вылетаем!»` | Demo loop of `air_raid_hymn` (planes dropping bombs — `_update_planes`, `_update_hazards`). **«Далее»** accepts clicks once `can_continue` (`stage_time >= 7.0` s). |
| 18 | **Тикток** | `practice_video` | Во время видео бой и его часы стоят. Через 10 секунд можно пропустить его клавишей Esc, Пробелом или кнопкой. | `Сергей: «Сначала посмотрим видео!»` | Card shows the **«Посмотреть видео»** button (`self.video_btn`). It triggers a demo TikTok video; as soon as that overlay closes (`self.tiktok` finishes), `update` calls `self._next_stage()` automatically! |
| 19 | **Готово!** | `finish` | Следи за здоровьем, маной и атаками Сергея. Удачи в настоящем бою! | `Сергей: «Теперь ты готов!»` | Final stage with **«Завершить обучение»** (`self.finish_btn`, handled on the last stage and drawn on `action == 'finish'`). Clicking it sets `tutorial_completed` in settings and exits tutorial (no auto-check in `checks`). |

### Drop practice (7 presets)

The `PracticeDropsScene` launcher offers 7 start seconds of the song (`PRACTICE_DROP_PRESETS`; the table is the same as in `sec-gameplay`, repeated here as the entry point from menu/pause):

| No. | Preset label (`PRACTICE_DROP_PRESETS`) | `start_song_offset` (s) | Note |
|---|---|---|---|
| 1 | Интро «Чокнемся» (0:00) | `0` | very start of the track (`0` s); first drop hits at `17.3` s |
| 2 | Дроп №1 (0:15) | `15` | — |
| 3 | Припев «Расслабься» (1:12) | `72` | — |
| 4 | Инструментальный мега-дроп (1:44) | `104` | about `4.57` s before the mega-drop at `108.57` s — lands you right inside it! |
| 5 | Вопрос «Ещё круг?» и бас-дроп (1:59) | `119` | — |
| 6 | Перед «Сойдём с ума» (2:45) | `165` | — |
| 7 | Финальный рейв (3:32) | `212` | about `6.59` s before the final drop at `218.59` s (after `3:38`) |

Each preset starts a Famsul battle with `start_song_offset` and `practice_label` — the window title meanwhile shows `Практика: <label>` (live example: `Практика: Дроп №1 (0:15)` — we captured it in a live run!). From the battle pause, practice opens as an overlay (`open_practice_menu` pauses the battle and puts the scene on the stack — the title gains the tail `• пауза боя`).

### Museums

#### Sergey Museum: 17 stickers, «Сказать фразу!» and «Партиклы из эмоций»

`SergeyStickersScene` (canvas header **`Музей Сергея: 17 стикеров`**): thumbnail grid 5 per row (`N/17` on the card, nick `STICKER_NICKS[stem]` below) + a big card of the selected one on the right (`Стикер №N из 17`, `имя файла: {stem}`, lore text `STICKER_LORE[stem]`). Stickers can be browsed by click or arrows `←`/`→` (scancodes!). Buttons (verbatim, including spelling): **`Сказать фразу!`** (cycles `SERGEY_MENU_QUOTES` quotes in a frame on the card for `5` s with the line «— Ведешкин Сергей, из чата (100% цитата)») and **`Партиклы из эмоций`** (not «Партикулы»! — a particle burst from the `wink/yay/laughing/shocked/nerd` pool above the panel). Six main-menu quotes (`SERGEY_MENU_QUOTES`): «А ты лох пузатый», «окакъ», «король нейронки», «нейронка не заменит родителей», «ты хоть раз видел что бы с этой шутки хоть кто то смеяйца», «Чо за хуйня ебаня».

#### Anya Album: Photoshop (left) vs AI (right)

`AnyaMuseumScene` — two panels side by side on one screen, no pages: header `Альбом Ани: реальное фото (слева) и арт ИИ (справа) — отдельно`. On the left `ВАРИАНТ 1 — ФОТОШОП / МОНТАЖ (фото человека)` with the badge **`РЕАЛЬНОЕ ФОТО АНИ`** under the picture, on the right `ВАРИАНТ 2 — ИИ / НЕЙРОСЕТЬ (арт нейронки)` with the badge **`ИИ (НЕЙРОСЕТЬ)`**. Under each — an explanatory text (left about Anya's battle cutout, right about the «король нейронки» and «нейронка не заменит родителей» quotes from the evidence items!).

#### Vlad Museum: `z.mp4`, loudness modal, readiness flags (and the truth about the battle gate!)

`VladMuseumScene`: preview — a video frame at timestamp **`2.4` s** (`frame_at(2.4)`; this is the **preview position, not the clip length** — `vlad_z` runs `11.917` s, see the video table below!), caption `Настоящий кадр из z.mp4 (2.4 с)`, a card with `ТИШЕ` and `RMS ≈ −1.6 дБ` (typographic minus `−` U+2212!). Buttons: **`Смотреть z.mp4`** (opens the modal), **`Подготовить Влада к вызову!`**, **`Сразу в бой с Фам Суль — вызови Влада по V!`**. Modal **`ВНИМАНИЕ: ЗВУК ВЛАДА`** with text about the silenced Sketchbook and the muted-but-loud source; buttons **`Я готов — включай!`** and **`Лучше не надо [Esc]`**.

Honest flag facts (verified in code):
- the «Подготовить» and «Сразу в бой» buttons **immediately** set `vlad_unlocked = True` and `session.vlad_ready_for_battle = True` **without watching the video**;
- even an early player close in `_after_vlad_video` still sets battle readiness, while `vlad_video_watched = True` is set only if the clip was watched almost to the end (`t >= limit − 1.0` or reason `finished`);
- **and in battle itself Vlad's gate is only the `_vlad_cd` cooldown** (starts at `0.0`, so `Влад готов!` from the first second!): the `trigger_vlad_voice` method does not check `vlad_unlocked` at all (in detail — in `sec-controls`!).

#### Emotes gallery: 48 smileys, skull page on entry, distinct counter

`EmotesScene`: grid **4×3 = 12 cards**, **4 pages**. On entry **the skull page opens immediately** (`page = index(skull) // 12` = page 3, `Стр. 3 / 4`) and `skull` is selected. Header on the right: **`Открыто эмоций кликом: N / 48`** — this is the number of **distinct** viewed smileys (`viewed_emotes`), not the number of clicks! A click on a card adds the emote to `viewed_emotes` and sprays particles (`10` if already seen, `18` if new); on the `skull` card `emotion_skull_clicks` additionally grows (secret target — `25`, the hint on the right panel directly writes `Нажатий на череп: N`). Buttons: **`Нажать на смайл (пустить частицы)`** and **`Показать череп (skull) и выделить`** (jumps to the skull and clicks it once immediately!).

#### Cursors museum: 220 slots 20×11 on one screen, click only selects in preview

![Cursors Museum — all 220 slots in a 20×11 grid on one screen](images/08_museum_cursors.png)
*🖼️ The `CursorsScene` screen with default cursor settings. Header: `← Назад`, title `Музей курсоров: 220 слотов (20 × 11)` and `Меню: №26 · Прицел: №122` on the right. On the left, a single large **20 columns × 11 rows = 220 cells** grid with indices `0` (top-left) to `219` (bottom row — small labels under icons show `0, 1 ... 219` without leading zeros). Slot `26` has the **yellow border** (it is `selected`, the slot shown in preview). Green dots mark the current menu cursor and blue dots the current battle crosshair on their cells. Under the grid, a golden line reads `Пустых слотов в паке: 38 (38 пустых!) · Непустых: 182 из 220` (that exact literal lives in the code!), followed by the 3-line legend explaining yellow border, green/blue dots and fully transparent `16×16` tiles from the Kenney pack. On the right panel: title `Слот №26`, a large white arrow cursor, green label `Рисованный курсор (16×16)` and the blue hint `Кликни по любой ячейке слева — курсор появится в превью справа!`. Below it, 4 buttons: pink `Курсором в меню`, orange `Прицелом в бою`, dark `Стандарт (26 / 122)` and **`Про 38 пустых`** (the exact caption drawn by `draw`).*

`CursorsScene` — all **220** Kenney pack slots as one grid **20 columns × 11 rows** without pages, with numbers `0..219` under tiles. **38 empty** (fully transparent `16×16`) and **182 non-empty** — the honest line under the grid verbatim: `Пустых слотов в паке: 38 (38 пустых!) · Непустых: 182 из 220`. Legend: **yellow frame — selected slot; green dot — current menu cursor; blue dot — current battle crosshair.**

The key truth about choice (the old README lied):
- **A click on a grid cell only sets `selected` in the preview on the right** (`Слот №N`, big tile, caption `Рисованный курсор (16×16)` or `Пустой слот пака (0 px)`) — the cursor is **not equipped immediately**!
- Only two separate buttons equip: **`Курсором в меню`** (`choose_menu`: writes `cursor_menu_id` into settings and `chosen_menu_cursor` into the controller; an empty slot is rejected with the hint `Слот №N — пустой в исходном паке! У него 0 пикселей — выбери любой нарисованный.`) and **`Прицелом в бою`** (`choose_battle`: writes `cursor_crosshair_id` and `chosen_battle_cursor`; empty rejected: `Слот №N пустой — бой без прицела не оставим! Выбери непустой слот.`).
- **`Стандарт (26 / 122)`** — reset to arrow №26 and crosshair №122 (and clearing session `chosen_* = None`!);
- **`Про 38 пустых`** (in draw the button text switches to `Список всех 220` with the modal open) — opens the modal **`Все 38 пустых слотов курсорного пака`** with all numbers as `10×4` tiles and the caption «Каждый из этих 38 слотов реально прозрачный — проверено попиксельно!»;
- opening the museum in `enter()` honestly grants the `cursors_220` achievement (`give_progress(..., 220)`) — exactly as its `desc` says: «Открыть полную сетку всех 220 курсоров…».

#### Sounds museum: 80 memes, 5 pages of 16, distinct counter

> *(Screenshot removed — this museum is currently accessible only via the console command `open sounds`.)*
*🖼️ The `SoundsMuseumScene` (opened in capture via `app.open_section("sounds")` — it is NOT one of the 10 buttons in the main menu grid, but is reachable via the `open sounds` console command!). Header: `← Назад`, title `Музей звуков: 80 мемов`, and right counter `Услышано разных: 0 / 80 (ачивка за 20!)`. Grid is **4×4 = 16 cards per page** (`#1`–`#16` on page 1 of 5), each with a blue speaker icon, name, bottom `▸ нажми, чтобы услышать` line and `#N` index on the right. The first cards follow `sorted(app.sounds.meme_keys())` alphabetically: `#1` `123444` (digits sort first!), `#2` `4092 mango phonk`, `#3` `a train zoom`, `#4` `allah akbar sound`. At the bottom there are TWO button rows: upper row with pink `Случайный мем!`, dark `Стоп всё (тишина)` and the yellow hint `Нажми на карточку мема — прозвучит его .ogg из пака! Громкость меняется в Настройках → Звук.`; lower row with paginator `◀ Назад`, `Стр. 1 / 5` and `Вперёд ▶`.*

`SoundsMuseumScene`: keys go in alphabetical order `sorted(app.sounds.meme_keys())` (`#1` — `123444` starting with digits!, `#2` — `4092 mango phonk` etc. — visible on frame `07`)! Grid **4×4 = 16**, **5 pages**, header: **`Музей звуков: 80 мемов`** and on the right **`Услышано разных: N / 80 (ачивка за 20!)`** — a counter of **unique** names (`museum_sound_names` in the profile; replaying the same meme does not move progress, but `sounds_played_in_museum` still grows!). Under the grid the top row of buttons: **`Случайный мем!`** and **`Стоп всё (тишина)`**, next to them a yellow hint about `.ogg` from the pack and volume in `Настройки → Звук`. It opens from the menu not with a grid button (there is none!), but with the command `open sounds` / `open звуки` (and direct `app.open_section("sounds")`!).

#### Evidence items: 5 chat screenshots, modal without a quote over the screenshot

`EvidenceScene`: list of 5 rows (each `120` px tall), header **`Вещдоки: 5 скринов Telegram`** and on the right `Рассмотрено: N / 5 · клик — открыть!`. In a row: a screenshot thumbnail in its frame, `Вещдок №K · {title}`, `stem` top-right, `quote` bold and the line `{time}  ·  {stem}`; viewed rows are highlighted with a light-blue frame (`viewed_evidence` in the profile).

Modal on click: header **`ВЕЩДОК №K: {title}`**, subtitle `Номер слота/файла в паке: {stem}  ·  ← → — листать вещдоков`, on the left a clean screenshot **without text over it** with caption `Оригинальный скрин из пака: {stem} ({W}×{H} px)`, on the right a panel: hard-printed literal **`Автор: Ведешкин Сергей`** (the same for all five, even where data `author` is longer!), below `time`, `lines` text (`max_lines=12`) and a green bottom plate `lore` (`max_lines=9`). The `quote` field is **not drawn** by the modal (it is visible only in the list row!). Button `Закрыть [Esc]`, evidence can be browsed with `←`/`→` arrows. All original typos (`смефно`, `смеяйца`, «ебаня») in the table below are preserved verbatim — they come from game data, not from our mistakes!

| No. | `stem` (asset file, printed on list row & modal) | `title` (`Вещдок №K · title` in list; `ВЕЩДОК №K: title` in modal) | Modal `lines` (joined with `\n` in `max_lines=12`, verbatim — original typos «смефно»/«смеяйца»/«ебаня» intentionally kept!) | `time` in modal | Green bottom `lore` box in modal (verbatim) |
|---|---|---|---|---|---|
| 1 | `fat-лох` | **«А ты лох пузатый» — фундамент вселенной босса** | Ведешкин Сергей пишет сообщение:<br>«А ты лох пузатый» (13:02).<br>Слово «пузатый» на скрине написано именно так — без мягкого знака. | 13:02 (9 просмотров) | Эта самая фраза потом перекочевала и в заголовок нашей VHS-смерти («Ну ты и лох пузатый...»), и в название хардкорной сложности! |
| 2 | `king-of-ai` | **«король нейронки» и «нейронка не заменит родителей»** | Первое сообщение: «король нейронки» (19:14).<br>Второе сообщение под ним: «нейронка не заменит родителей». | 19:14 (8 просмотров) | Две легендарные реплики Сергея про нейросети. Слова «король нейронки» и «нейронка не заменит родителей» мы сохранили дословно! |
| 3 | `lowkeyatsundere` | **Твин-реплай про Аню и «смеяйца»** | В цитируемой шапке (реплай): собеседник —<br>«а нахуя ты шутишь про родителей».<br>Ответ Сергея, первая реплика: «даун ты шутишь про аню под столом уже месяц и думаешь что это кому то смефно».<br>Вторая реплика: «ты хоть раз видел что бы с этой шутки хоть кто то смеяйца». | 19:18 (7 и 8 просмотров) | ВАЖНО: на скрине в оригинале действительно написано «смефно» (с буквой Ф!) и «смеяйца». Мы не стали это «исправлять», потому что смешно именно в оригинале. |
| 4 | `okak` | **Великое «окакъ»** | Ведешкин Сергей отправляет одно слово:<br>«окакъ» (17:24, 19 просмотров). | 17:24 (19 просмотров) | Самое короткое и самое частое сообщение Сергея. Оно есть и вариантом вежливого ответа в интро, и секретной пасхалкой «окакъ» в главном меню! |
| 5 | `wtf` | **Ответ в чате — «Чо за хуйня ебаня»** | Реплай на: собеседник — «Это пиздец.....»<br>(пять точек на скрине — как есть).<br>Ответ Сергея дословно: «Чо за хуйня ебаня» (18:45). | 18:45 (8 просмотров) | Слова «ебаня» на последнем скрине написано именно с буквой «я» в конце — «ебаня», а не «ебаная»! Сверено по пикселям оригинала. |

#### Cinema: 26 cards, 9 per page, sound badges and the `vlad_z` modal

`CinemaScene`: **26 cards as a 3×3 grid, paged 9 per page (`PagedButtonsMixin` — bottom prev/next buttons and arrow keys)**. Badges in the player (verbatim per `VideoOverlay.draw` code):
- `homelander` — **`РЕЖИМ: СТРОГО БЕЗ ЗВУКА (музыка на паузе)`** (the clip has `audio = None` — there is no track at all, Sketchbook stands paused, the video channel does not turn on!);
- `vlad_z` — **`РЕЖИМ: ЗВУК ВЛАДА ПРИГЛУШЁН`** (`loud: true` in manifest: at runtime additionally ×`0.4` in `play_video_audio`);
- the other 24 — **`СО ЗВУКОМ (звук на выделенном канале видео)`**.

Opening `vlad_z` from the cinema goes **through the same confirmation modal** `ВНИМАНИЕ: ЗВУК ВЛАДА` (`CinemaScene.open_video` for `vlad_z` does not play immediately, it sets a confirming state; buttons `Я готов — включай!` / `Лучше не надо [Esc]`) — just like in the Vlad museum. Playback — from `.bin` pack frames (`pygame.image.load(BytesIO, "frame.jpg")`, `fps = 12`, no runtime `ffmpeg` needed!): the current frame is taken by index `int(t * fps)`, show end — `effective_end = min(duration, count / fps)`; on reaching the end the player **closes itself in all modes** (does not loop!). Player buttons: `Пауза [Пробел]`/`Играть [Пробел]`, **`В начало [<-]`** (ASCII `<-`, not the arrow `←`!), `Закрыть [Esc]`; seeking with `←`/`→` arrows by `±3` s restarts the sound track. Timer in format `f"{format_clock(t)} / {format_clock(end)}   {'[Пауза]' if paused else '[Идёт показ]'}"` — with **three spaces** before the bracket (on frame `22` a wide gap is visible in `0:02 / 0:11   [Идёт показ]`)!

> *(Screenshot removed — the cinema is currently accessible only via the console command `open cinema`.)*
*🖼️ Open **`VideoOverlay` in `'cinema'` mode** for clip `id = "5"` (capture script called `app.open_video("5")` on top of the main menu after `reset_to_menu`, so through the dark veil `rgba(8, 10, 20, 215)` behind the player you can faintly see the main menu buttons and its top music note `Музыка меню/музеев/интро: Sketchbook...` — this is the open player itself, not the paged `CinemaScene` grid!). Window with themed border. Top-left title is the exact `VIDEO_TITLES["5"]` — **`Вставка №5 — чат улетает в космос`**, top-right badge in amber **`СО ЗВУКОМ (звук на выделенном канале видео)`** (for `homelander` the badge is `РЕЖИМ: СТРОГО БЕЗ ЗВУКА (музыка на паузе)` and for `vlad_z` it is `РЕЖИМ: ЗВУК ВЛАДА ПРИГЛУШЁН`). Inside the dark viewing area sits a vertical portrait frame preserving aspect ratio (`frame_w=144`, `frame_h=256` in manifest — showing a person in a dark coat walking along a path near a reddish house with trees). Bottom-left timer: **`0:02 / 0:11`** and **`[Идёт показ]`** — in code the format string has **three spaces** before `[Идёт показ]` (`f"... / ...   [Пауза]/[Идёт показ]"`), which explains the wider gap; and the clip length is `~11.583 s` (`11` seconds in `format_clock`, so `0:11` rather than `0:12`). Three buttons at the bottom: dark `Пауза [Пробел]` (switches to `Играть [Пробел]` when paused), **`В начало [<-]`** (ASCII `<-` literal in code, not `←`), and `Закрыть [Esc]` on the right. When playback reaches `effective_limit_time()` the overlay closes itself without looping.*

| No. in `VIDEO_IDS` | `id` | `VIDEO_TITLES[id]` (exact player title) | `src` source file | Frame size | FPS / frame count | `effective_end` (`format_clock` form in brackets) | Top-right badge in player + `VIDEO_NOTES` note |
|---|---|---|---|---|---|---|---|
| 1 | `5` | **Вставка №5 — чат улетает в космос** | assets/videos/5.ogv | `144×256` | 12 FPS, 139 frames | 11.583 s (`0:11`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 2 | `9` | **Вставка №9 — короткий мем на весь зал** | assets/videos/9.ogv | `144×256` | 12 FPS, 125 frames | 10.417 s (`0:10`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 3 | `10` | **Вставка №10 — мем на пятнадцать секунд** | assets/videos/10.ogv | `256×256` | 12 FPS, 177 frames | 14.750 s (`0:14`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 4 | `14` | **Вставка №14 — длинный реплик без тормозов** | assets/videos/14.ogv | `192×256` | 12 FPS, 662 frames | 55.167 s (`0:55`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 5 | `15` | **Вставка №15 — когда Сергей пишет «окакъ»** | assets/videos/15.ogv | `256×256` | 12 FPS, 547 frames | 45.583 s (`0:45`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 6 | `16` | **Вставка №16 — эмоции зашкаливают** | assets/videos/16.ogv | `192×256` | 12 FPS, 286 frames | 23.833 s (`0:23`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 7 | `17` | **Вставка №17 — классика вечерних чатов** | assets/videos/17.ogv | `144×256` | 12 FPS, 342 frames | 28.500 s (`0:28`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 8 | `tt1` | **#AnimeSe #CapCut #fyp #benjaminnetanyahu #israel** | assets/videos/#AnimeSe #CapCut #fyp #benjaminnetanyahu #israel  [7686901639411764493].mp4 | `256×256` | 12 FPS, 171 frames | 14.25 s (`0:14`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 9 | `tt2` | **#creatorsearchinsights #mermaidgoddesspainting подправил #fyp…** | assets/videos/#creatorsearchinsights #mermaidgoddesspainting  подправил #fyp #школа... [7711334682582895892].mp4 | `144×256` | 12 FPS, 448 frames | 37.333 s (`0:37`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 10 | `tt3` | **#notsatire** | assets/videos/#notsatire  [7701418615291022622].mp4 | `144×256` | 12 FPS, 85 frames | 7.083 s (`0:07`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 11 | `tt4` | **#лунтик #rytp #пуп #рутп #офники👿 #офник #fake #офник** | assets/videos/#лунтик #rytp #пуп #рутп #офники👿 #офник #fake #офник  [7697235986886987016].mp4 | `142×256` | 12 FPS, 180 frames | 15.0 s (`0:15`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 12 | `tt5` | **Bobby Theo von 😭🔥‼️ #xbycba #memes #triplet #fyp #foryou** | assets/videos/Bobby Theo von 😭🔥‼️ #xbycba #memes #triplet #fyp #foryou  [7598255233155812638].mp4 | `144×256` | 12 FPS, 234 frames | 19.5 s (`0:19`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 13 | `tt6` | **Bro said heath bar #lamesj #podcast** | assets/videos/Bro said heath bar #lamesj #podcast  [7679962770338532639].mp4 | `144×256` | 12 FPS, 119 frames | 9.917 s (`0:09`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 14 | `tt7` | **Japan is turning talking Santa into electricity** | assets/videos/Japan is turning talking Santa into electricity  [7717549572226125070].mp4 | `300×256` | 12 FPS, 360 frames | 30.0 s (`0:30`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 15 | `tt8` | **Lil bro doesn’t know…. #333 #larp #sinister #symbols #larping…** | assets/videos/Lil bro doesn’t know…. #333 #larp #sinister #symbols #larping @𝖿𝗋౿౿ડო... [7690470103007169805].mp4 | `144×256` | 12 FPS, 145 frames | 12.083 s (`0:12`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 16 | `tt9` | **MO HATE NO CRUELTY LOVE EVERYONE** | assets/videos/MO HATE NO CRUELTY LOVE EVERYONE  [7695375449039424781].mp4 | `456×256` | 12 FPS, 72 frames | 6.0 s (`0:06`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 17 | `tt10` | **Same shirt btw ｜ SONG： NAVA CAIDO - Slowed by Minx #tompearl…** | assets/videos/Same shirt btw ｜ SONG： NAVA CAIDO - Slowed by Minx #tompearl #heyselc... [7698390497269746974].mp4 | `256×256` | 12 FPS, 249 frames | 20.75 s (`0:20`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 18 | `tt11` | **nick eh 30 tribute #nickeh30 #gta #gta6 #rockstargames #edit** | assets/videos/nick eh 30 tribute #nickeh30 #gta #gta6 #rockstargames #edit  [7716448020950289694].mp4 | `256×256` | 12 FPS, 267 frames | 22.25 s (`0:22`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 19 | `tt12` | **ts tik tok for da BOİZZZZ ☠️🥶👌** | assets/videos/ts tik tok for da BOİZZZZ ☠️🥶👌 [7719738538987621645].mp4 | `144×256` | 12 FPS, 325 frames | 27.083 s (`0:27`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 20 | `tt13` | **буква z это движуха #движуха #троекратноеура #путин** | assets/videos/буква z это движуха #движуха #троекратноеура  #путин  [7710574702653181197].mp4 | `114×256` | 12 FPS, 282 frames | 23.5 s (`0:23`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 21 | `tt14` | **было потненько #мопс #Roblox #семья #мем #УкрадиЯйцо #fyp…** | assets/videos/было потненько #мопс #Roblox #семья #мем #УкрадиЯйцо #fyp #динозавры ... [7694317623886105887].mp4 | `144×256` | 12 FPS, 211 frames | 17.583 s (`0:17`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 22 | `tt15` | **какой милашка💕💕#Путин #путин #Россия #цундере #милашка #мили…** | assets/videos/какой милашка💕💕#Путин #путин #Россия #цундере #милашка #мили #эдитор ... [7700595508871531790].mp4 | `256×256` | 12 FPS, 214 frames | 17.833 s (`0:17`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 23 | `tt16` | **песня тамам для фанатов человечности #человечность #мем** | assets/videos/песня тамам для фанатов человечности #человечность  #мем [7686044157068021006].mp4 | `144×256` | 12 FPS, 210 frames | 17.5 s (`0:17`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 24 | `tt17` | **это ровно #марат #словопацана #настоящий #балди #эдит…** | assets/videos/это ровно #марат #словопацана #настоящий #балди #эдит #красавамарат #... [7688069218952072455].mp4 | `116×256` | 12 FPS, 182 frames | 15.167 s (`0:15`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 25 | `homelander` | **Смех Хоумлендера — БЕЗ ЗВУКА (строго)** | assets/videos/homelander-laugh.mp4 | `456×256` | 12 FPS, 25 frames | 2.083 s (`0:02`) | `РЕЖИМ: СТРОГО БЕЗ ЗВУКА (музыка на паузе)`<br>_Это видео специально идёт вообще БЕЗ звука: ни дорожки, ни музыки фона!_ |
| 26 | `vlad_z` | **Влад прислал видос z.mp4** | assets/friend-vlad/z.mp4 | `342×256` | 12 FPS, 143 frames | 11.917 s (`0:11`) | `РЕЖИМ: ЗВУК ВЛАДА ПРИГЛУШЁН`<br>_Исходная дорожка громкая; в игре её звук приглушён._ |

Header №14 in data is recorded with the typo **`Вставка №14 — длинный реплик без тормозов`** (the word «реплик») — preserved verbatim. `VIDEO_NOTES` exists only for `homelander` and `vlad_z` (see badges above).

---

<a id="sec-settings"></a>
## 🎨 Settings: 6 tabs, 4 themes, 3 fonts, 5 difficulties

![Settings — Theme and font tab](images/03_settings_theme_font.png)
*🖼️ The `Тема` tab (`tab=4`, fifth of the five tab buttons on the right). Shown are exactly its controls: label `Цветовая тема меню и панелей:` and 4 theme buttons (`Неон из чата`, `Паб «Пандемониум»` — selected pink, `Огород Ани`, `Gruvbox Dark`); label `Шрифт интерфейса (у всех есть русские буквы!):` and 2 font buttons (`Pixeloid (по умолчанию)` — selected pink, `Fira Code`); below them two cursor buttons `Курсор из пака (220 шт.): ДА` and `Масштаб курсора: ×1.00`. At the bottom, a bordered font sample box with `Пример текста: Сергей сказал «А ты лох пузатый», а димас ботяра ответил «окакъ»!` and `Ёлки, мёд и цыбульки — проверка букв Ё, Щ, Ъ, Ы и всей кириллицы Pixeloid.`. Screen-shake or cursor-trail buttons are NOT on this tab (neither in the code nor on the frame).*

The screen — `SettingsScene` (`game/scenes/settings_menu.py`), the window title depends on the tab (`Настройки • Звук` etc.; with the difficulty modal open — `Настройки • Выбор сложности`, while listening to a bind — `Настройки • <вкладка> • Нажмите клавишу`!). At the top there is always the `← Назад` button and **5 regular tabs** (`TAB_NAMES = ["Звук", "Управление", "Геймплей", "Графика", "Тема", "dimasbotyara"]`, `tab` 0–5) plus the author plashka `dimasbotyara / Другие мои игры` at the bottom of the sidebar (crab icon from `assets/crab/` that walks on hover via `draw_tab_hover_animation`; every regular sidebar tab icon also has a code-only hover animation — sound pulses, keyboard bounces/tilts, swords swing, fullscreen expands, palette sways — via `TAB_CODE_HOVER_ANIMATIONS`/`CodeTabHoverAnimation`, transforms of scale/rotation/offset over time), opening the «Другие мои игры» tab (`tab=5`, `AUTHOR_TAB_INDEX`) with link cards (Telegram `@dimasbotyaragames`, GitHub, personal site; click → Скопировать / Открыть / Отмена dialog) and an in-game sprite showcase. Hint in the header on the right: `Звучит Sketchbook из пака (только .ogg)` (music in the settings themselves!).

In `DEFAULT_SETTINGS` there are in total **40 keys**; only a subset of **25** can be changed via the console (`SETTINGS`, full table — in `sec-c-set`!). Below is what really sits on each tab (verified per `_draw_*_tab` and `body_buttons` construction!):

### Tab «Звук» (`tab=0`)
6 volumes with `−`/`+` buttons (step `0.1` via `settings.adjust(key, delta, 0.0, 1.0)`) and a `Проверить` button (a test sound for each):
`Общая громкость` (`master_volume`), `Громкость музыки (.ogg)` (`music_volume`, the check button only flashes «Громкость музыки уже регулирует трек, который играет сейчас!»), `Звуковые эффекты` (`sfx_volume`, check — `hit_mana`), `Мем-звуки (80 шт.)` (`meme_volume`, check — meme `correct`), `Звуки интерфейса` (`ui_volume`), `Громкость видео в музеях` (`video_volume`). Defaults: `0.85 / 0.62 / 0.78 / 0.78 / 0.72 / 0.78`.

### Tab «Управление» (`tab=1`)
11 actions × 2 bind slots + a reset button — fully dissected in `sec-controls` (listening `0.2` s, captions `Нажмите клавишу…` / `— не назначено —` / `+ вторую клавишу`, on the right a green panel «Почему работает русская ЦФЫВ?»!).

### Tab «Геймплей» (`tab=2`) — exactly these rows, no more!

In `_draw_gameplay_tab` there are only **5 toggle rows** top to bottom (`y = 150 + i*70`) plus one bottom panel:

| Row on the tab (caption on the left) | Key in `settings` | Button values (first — default/ordinary) |
|---|---|---|
| `Сложность босса` | `difficulty` | `Прогулка` (`story`) / `Легко` (`easy`) / `Обычная` (`normal`, default) / `Хардкор` (`hard`) / `Кошмар` (`nightmare`) — opens the difficulty modal (see below!) |
| `Субтитры песни EN/RU (Фам Суль)` | `show_subtitles` | `Включены` (`True`, default) / `Выключены` (`False`) |
| `Цифры урона над Сергеем` | `show_damage_numbers` | `Показываются` (`True`, default) / `Скрыты` (`False`) |
| `Кровь` | `show_blood` | `ВКЛ` / `ВЫКЛ` (**default** — blood is off). Turns on the wounded Dimas sprites (`dimas_idle_anim_hpNN.png` / `dimas_run_hpNN.png`, where NN is the remaining HP: `hp90` slightly hurt … `hp10` nearly dead) and blood particles when the player takes damage |
| `Меньше вспышек (мягкий режим)` | `reduce_flashes` | `Включено (бережно)` (`True`) / `Стандартные` (`False`, default) |
| `Спрайты Сергея` | `sergey_background` | `С фоном` (`True`, default) / `Вырезанные` (`False`) |

The first encounter with blood is a separate first-run window (after the audio and font steps, but BEFORE the tutorial prompt, `game/ui/blood_setup.py`): two options `Без крови` / `С кровью`, the default being "no blood". The right side is a live preview: with the option off it shows the ordinary Dimas botyara; as soon as the player enables blood, the preview cycles every 0.5 s through all wounded sprite variants (`hp90 → hp10`) and throws blood particles. The `blood_setup_done` flag hides this window afterwards, and `Esc`/`Продолжить` keep the setting as it is.

At the bottom a separate panel (`y=500`): caption **`Частота ТикТок-вторжений`** and **two** buttons on the right: `Размер субтитров: ×N.NN` (`subtitle_size`, step `+0.25`, wrap `>1.4 → 0.8`!) and `Частота тиктоков: ×N.N` (`tiktok_intensity`, step `+0.5`, wrap `>2.5 → 0.5`!). At the very bottom of the tab a memo: «Заметь: в мега-дропе DEMON'S-SHOT с 108.57 до ~123.5 секунды субтитры ВЫКЛЮЧАЮТСЯ полностью — это канонный инструментальный проигрыш!»

**What this tab does NOT have (the old README attributed it wrongly!):** `tiktok_enabled` buttons (battle ignores it — see `sec-tiktok`!), `screen_shake` and `drop_fx_intensity` are not here. `screen_shake` really works (shake multiplier), but changes only via console/`settings.json`; `drop_fx_intensity` is stored and sanitized (`0..1.5` on file read), but is not read anywhere in drop FX code at all (drop strength is set by the `intensity` field of each window in `DROP_WINDOWS`!).

![Settings — Graphics tab](images/02_settings_graphics.png)

### Tab «Графика» (`tab=3`) — frame `02` above!

- `Режим отображения`: three buttons `Оконный` (`windowed`, default) / `На весь экран` (`fullscreen`) / `Оконный без рамки` (`borderless`); applied immediately — writes `display_mode` and the `fullscreen` flag, calls `apply_display_settings()` (on failure flashes «Не получилось переключить экран — оставил прежнее окно.»). `F11` toggles windowed/fullscreen; borderless takes the desktop size (`_desktop_size` — on the capture frame honestly `1024×768` from the SDL `dummy` driver!).
- `Разрешение экрана`: a single button with the current value (`Авто: 1600 × 900 ▼` or `1280 × 720 ▼`) opens the **`ResolutionOverlay`** (`game/ui/resolution.py`): an «Авто по экрану» row, all available resolutions below it (`_available_resolutions()`) and a `Назад` button (or `Esc`). Auto (`resolution_auto`, default `True`) picks the size from the monitor; a manual choice is stored in `resolution`, and dragging the window with the mouse also counts as a manual choice. Applied immediately in windowed and fullscreen modes, ignored in `borderless` (always desktop size). Sanitization on read: width `640..7680`, height `360..4320` (separator `x` or `×`!).
- `Ограничение FPS`: `-`/`+` buttons over the `FPS_OPTIONS = (30, 45, 60, 75, 90, 120, 144, 165, 240, 0)` list; centered caption — `60 FPS` (default) or `Без лимита` at `0`. Sanitization: `0` (no limit) or `15..360`!
- `Фильтр масштабирования`: button `Сглаживание: ВКЛ`/`ВЫКЛ` (`smooth_scaling`, default `False` — pixel-sharp vs smooth-soft). A window smaller than the canvas (e.g. `960×540`) is always smoothed: otherwise letters lose strokes when shrunk.
- `Счётчик производительности`: button `Счётчик FPS: ВКЛ`/`ВЫКЛ` (`show_fps`, default `False`) — fully dissected in `sec-fps`!

### Tab «Тема» (`tab=4`) — frame `03` above!

- Caption `Цветовая тема меню и панелей:` and **4 theme buttons**: `Неон из чата` (`neon`), `Паб «Пандемониум»` (`bar`, **default** `ui_theme`), `Огород Ани` (`grass`), `Gruvbox Dark` (`gruvbox`). The current theme is highlighted pink (`primary`).
- Caption `Шрифт интерфейса (у всех есть русские буквы!):` and **3 font buttons**: `Pixeloid (по умолчанию)` (`pixeloid`, default `font_id`), `Fira Code` (`fira_code`). Both with Cyrillic; bold headings use each font's bold face automatically (Pixeloid Bold / Fira Code Bold, not selectable).
- Below only two cursor buttons: `Курсор из пака (220 шт.): ДА`/`НЕТ (системный)` (`custom_cursor`, default `True`) and `Масштаб курсора: ×N.NN` (`cursor_scale`, default `1.0`; the button walks within UI sanitization limits!). **There is no cursor trail on this tab** — the `cursor_trail` setting (default `False`) is not delivered to draw code at all: `CursorController.update` forcibly does `self.trail.clear()` every frame (see `sec-c-set` about «dead» settings!).
- At the bottom a sample frame with two font-check lines: `Пример текста: Сергей сказал «А ты лох пузатый», а димас ботяра ответил «окакъ»!` and `Ёлки, мёд и цыбульки — проверка букв Ё, Щ, Ъ, Ы и всей кириллицы Pixeloid.`

Separately about subtitles: their font (**Fira Code**) does **not** depend on this tab — subtitles are always drawn with Fira Code from `assets/fonts/fira-code/FiraCode-VF.ttf` (`game/game/subtitles.py`), while the «Тема» tab chooses only the interface font!

### Difficulty: 5 levels, modal and honest multipliers

A click on the `Сложность босса` row on the «Геймплей» tab opens **`DifficultyOverlay`** (`game/ui/difficulty.py`) over the settings: 5 buttons with `DIFFICULTY_LABELS` + `DIFFICULTY_DESCRIPTIONS` descriptions (verbatim from data!) + a `Назад` button. The same choice is available with the `Сложность: <label>` button in the main menu (under Sergey's pedestal, on frame `01` — `Сложность: Честный «67»`)!

| Key `difficulty` | Main-menu button (`DIFFICULTY_LABELS`) | Row on the «Геймплей» tab | Sergey HP | Damage TO YOU (`_hurt_player`) | Enemy projectile speed | Attacks at once | Modal description (`DIFFICULTY_DESCRIPTIONS`, verbatim) |
|---|---|---|---|---|---|---|---|
| `story` | `Прогулка` | `Прогулка` | **2400** | **×0.40** | **×0.60** | **1** | `HP Сергея 2400 · урон ×0,40 · снаряды ×0,60 · по одной атаке. Самый щадящий.` |
| `easy` | `Мягкая «окакъ»` | `Легко` | **4800** | **×0.55** | **×0.72** | **1** | `HP Сергея 4800 · урон ×0,55 · снаряды ×0,72 · по одной атаке.` |
| `normal` (default) | `Честный «67»` | `Обычная` | **9600** | **×1.00** | **×1.00** | **2** | `HP Сергея 9600 · урон и снаряды ×1,00 · 2 атаки разом.` |
| `hard` | `Хардкор «лох пузатый»` | `Хардкор` | **14400** | **×1.22** | **×1.18** | **2** | `HP Сергея 14400 · урон ×1,22 · снаряды ×1,18 · 2 атаки разом. Победа даёт отдельную ачивку.` |
| `nightmare` | `Кошмар` | `Кошмар` | **21600** | **×1.50** | **×1.32** | **3** | `HP Сергея 21600 · урон ×1,50 · снаряды ×1,32 · 3 атаки разом. Максимальный вызов.` |

Difficulty nuances, straight from the code:
- How Sergey runs several attacks is described in [“Sergey's attacks”](gameplay.md#sec-attacks).
- Difficulty can be changed mid-battle (pause → settings): boss HP is rescaled keeping the share.
- The separate `hard_win` achievement «Без шансов, лох пузатый» is granted **only at `difficulty == 'hard'`** at the victory moment — a `nightmare` victory does NOT grant it (the code compares strictly with `'hard'`!)!

### What else is stored in `settings.json` but has no UI buttons

The full default set — 40 `DEFAULT_SETTINGS` keys (see the 25-entry console settings table in `sec-c-set` — its defaults column!). Keys without UI buttons (changed via console or file): `version` (`2`), `dynamic_window_title` (`True`, present in the console!), `vsync` (`False` — no UI buttons), `screen_shake`/`drop_fx_intensity`/`emote_density` (see the console file about dead/partial settings), `cursor_trail` (dead!), `show_intro_on_retry` (dead!), `tutorial_completed` (`False` — set by the tutorial!), `console_language` (`'ru'`, changed by the `language` command!), `dialogue_text_speed` (`58`, console only!). On file read `SettingsManager.load()` sanitizes ranges (volumes and `emote_density` → `0..1`, `tiktok_intensity` → `0.5..2.5`, shake/effects → `0..1.5`, `cursor_scale` → `0.75..2.0`, `subtitle_size` → `0.75..1.4`, `ui_scale` → `0.85..1.25`, `fps_limit` → `0` or `15..360`), and `SettingsManager.set()` itself does **not** clamp values (only the console wrapper and UI buttons clamp — see `sec-c-set`!).

---

<a id="sec-secrets"></a>
## 🔓 Secrets and easter eggs

### The «окакъ» secret in the main menu (`okak_secret`) — scancodes working in both layouts!

In the main menu type the word **`окакъ`**, and the game will grant the secret achievement `okak_secret` («ОКАКЪ») with a festive banner **`СЕКРЕТ ПОЙМАН: «ОКАКЪ»!`** and subtitle `Открыто секретное достижение! Сергей в шоке.` (lives `5` s, Sergey temporarily becomes the `nerd` sticker, emotes fly and the `smekhuiatina` meme plays!).

The check is done with **physical scancodes** of the last 5 pressed keys (`_check_okak_typing` in `main_menu.py` takes `inp.key_presses` and keeps the tail `self.okak_seq[-5:]`), so **both** layouts work — you need to type exactly the key positions:

| Layout | Physical keys pressed in order | Scancode literal in code |
|---|---|---|
| English (QWERTY) | `O` → `K` → `A` → `K` → `[` (the key above `Enter`, next to `P`) | `(KSCAN_O, KSCAN_K, KSCAN_A, KSCAN_K, KSCAN_RIGHTBRACKET)` — this is `self.okak_target` |
| Russian (ЙЦУКЕН) | `О` (physical `J`) → `К` (physical `R`) → `А` (physical `F`) → `К` (physical `R`) → `Ъ` (the same `[`/`]` key!) | `(KSCAN_J, KSCAN_R, KSCAN_F, KSCAN_R, KSCAN_RIGHTBRACKET)` — variable `ru` in `_check_okak_typing` |

That is, the Russian variant is the physical keys **`J-R-F-R-]`**, and the English one is **`O-K-A-K-]`** (the last key is the same: in EN it carries `[`, in RU — `Ъ`!). The in-game «Стр. 2» help page writes about this with the outdated notation `«(O-K-A-K-'[')»` — do not confuse the last `'` with a real key: it is exactly the right square bracket `]` (`KSCAN_RIGHTBRACKET`)!

Nuances:
- The secret hint hangs at the very bottom of the main menu right panel in small grey font: **`Секрет: набери «окакъ» на клавиатуре прямо в меню!`** (visible on frame `01`!) — but the `СЕКРЕТ ПОЙМАН` banner itself is **not shown** on reference frame `01`: the frame was shot at start with a fresh profile and the secret was not typed there!
- While the tutorial modal is open in the menu (`Пройти обучение?` — appears once per session at `tutorial_completed = False`, flag `_tutorial_prompt_seen`), key input goes to the modal first, not to the secret check: close it first (`Да, начать!` or `Нет, позже`/`Esc`) — only then type `окакъ`!
- Presses count from the main-menu scene's `key_presses`: extra keys between letters will break the 5-tail — type consecutively without stray keys.

### All 8 secret achievements (`secret = True`) — an honest list per `ACHIEVEMENT_DEFS`

The game has exactly **8** achievements with the `secret=True` flag (verified by `Counter` over data!): locked, they show `??? (Секретное достижение)` and `?` progress on screen, and their conditions below are exactly as coded (the full 50-achievement table with `title`/`desc`/`target` — in `sec-museums`!):

| # | `id` | Condition per code (honestly, in spoiler-free style!) |
|---|---|---|
| 1 | `drop_finale` «Дотянул до финального рейва» | Survive in a Famsul battle to being **inside the final drop window** starting at song second `218.59` (`3:38`): the `st >= 218.59` check in `_update_music_drops` immediately on window entry! |
| 2 | `reflect_kill` «Верните отправителю» | Finish Sergey in victory with the `reflected=True` flag — the last significant hit must be **your reflected** Sergey projectile (a `slash` arc or a `parry` with damage leak `dmg*2.4 + bonus`)! |
| 3 | `ending_6` «Все шесть параллельных чатов» | Collect all **6** endings in the profile (`len(endings) >= 6` in the aggregate `refresh` check). You can open all six in a row after one victory via the «Выбрать другую из 6 концовок» button! |
| 4 | `moral_decay_600` «Абсолютный моральный распад» | **The very same counter as the ordinary `seconds_600` achievement!** In `STAT_ACHIEVEMENTS` it holds the pair `('battle_seconds', None)` and target `600`: in total `600` seconds of active `battle_time` in the profile (continuity of one life is NOT checked!). After `600` s of total battle both achievements open at once. |
| 5 | `secret_skull` «Ты нажимал на череп?» | `25` clicks on the `skull` card in the Emotes Gallery (`emotion_skull_clicks`, target `25`). The gallery already opens the skull page on entry (p. 3/4) and selects it! |
| 6 | `secret_lemon` «Кислая любовь» | In total **`20` seconds** inside puddles with **`kind == 'lemon'`** from the `lemon_puddles` move («Кислый лимонад»: 7 puddles, `r=92`, tick `3.0` HP every `0.55` s). Lemonade Flood puddles (`kind == 'lemonade'`) do **not** count here (see the two-lemons table in `sec-codex`)! |
| 7 | `low_mana_win` «Ни капли синего» | Beat the boss spending in one life (`mana_spent_total`) **no more than `40.0` mana** (all spends with the `+3` surcharge at `s <= 60` count! Re:Zero resets the counter to `0`). Hint right in the Anya battle HUD: `Мана потрачено: N (ачивка ≤40!)` |
| 8 | `okak_secret` «ОКАКЪ» | Type `окакъ` with scancodes in the main menu (see the table above: EN `O-K-A-K-]` or RU `J-R-F-R-]`!). |

### What is NOT a secret (common confusions fixed!)

- **`poke_20` «Ткнул пальцем в босса» is NOT secret** (`secret = False`)! It is a target of `20` mouse clicks on Sergey on the pedestal in the main menu (`poke_rect` around his sprite). **There is no poke counter on the menu canvas** — only the `menu_sergey_pokes` profile stat grows, while on screen emotes fly and lines from `POKE_PHRASES` (9 phrases, including `окакъ` and `кликаешь=лох`!) show and Sergey's pose changes (`sergey_stem` randomly from `SERGEY_POKE_STEMS`). Do not look for an «N/20» caption on frame `01` — it is physically not drawn there!
- There are **no achievements for intro answers or skipping it** (`rude_choice`/`polite_choice`/`skip_dialogue` are dead `grant` calls absent from `ACHIEVEMENT_MAP`; in detail — in `sec-gameplay`!). No real achievements are granted for the intro.
- **`drunk_max` «Максимум перегара»** is not secret (`secret = False`), but nearly unreachable by honest play because of the `_check_drunk_death` → `drain_events` order (the peak is recorded at `99`, see `sec-sobriety` and the achievements table!).
- **`cursor_trail`, `show_intro_on_retry`, `drop_fx_intensity`** are «dead» toggles (stored, but code never applies them; in detail — in `sec-c-set`!). And `tiktok_enabled` is hard-ignored by battle (`self.tiktok_enabled = True` in the battle constructor!).

### Other easter eggs that really exist in code

- **Vlad in battle without the museum:** the `V`/`М` key works from the first battle second (the gate is only the `_vlad_cd = 0` cooldown at start), although museum story flags (`vlad_unlocked`) are set separately (see the Vlad museum!).
- **20 pokes without a counter, but with lines:** clicks on Sergey in the menu show his phrases from `POKE_PHRASES` (`А ты лох пузатый!`, `окакъ`, `Ты чего меня тыкаешь, король нейронки?!`, `Да не кликай по мне мышкой!`, `Я сейчас Аню позову, честно!`, `нейронка не заменит родителей`, `ты хоть раз видел что бы с этой шутки хоть кто то смеяйца`, `Чо за хуйня ебаня...`, `кликаешь=лох`), play `voice_a`/`voice_b` sounds, every fourth poke additionally plays the `correct` meme (otherwise `roblox-death-sound_1`) and changes his pose sticker!
- **Restarting the battle from the endings screen in the same mode** with one `Ещё раз в тот же бой!` button (preserving practice `start_song_offset`!) — handy for farming endings without going to the menu each time.

---
