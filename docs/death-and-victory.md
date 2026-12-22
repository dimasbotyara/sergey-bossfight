# 💀 Death, VHS, Re:Zero — and victory

> 🇬🇧/🇷🇺 <a href="death-and-victory.ru.md">🇷🇺 Русская версия</a> · <a href="../README.md">⬆️ Main README</a>

The exact death timeline second by second, the Re:Zero resurrection, and what happens after victory.

## 📑 In this file

- [💀 Death, VHS and Re:Zero resurrection (exact timeline)](death-and-victory.md#sec-death)

---

<a id="sec-death"></a>
## 💀 Death, VHS and Re:Zero resurrection (exact timeline)

Player death is staged as a three-act play. Time constants live in the pure **`game/game/death_timing.py`** module (no pygame, no sound — easily testable): `CORPSE_DURATION = 1.0`, `VHS_DURATION = 2.5`, `DISAPPOINTED_AT = 3.5`. The `phase_at(death_t)` function returns `"corpse"` under `1.0`, `"vhs"` under `3.5` and `"disappointed"` beyond. At `_enter_death()` the battle mutes every extraneous channel (`stop_all_effects`, stops synth on channels `3/4/6`, video and air-raid), the song clock pauses, and `deaths +1` is written to the profile (saved) with achievements refreshed!

### Phase 1 — “Не встал” (`0.0–1.0` s): a body on the grass and one of three starter sounds

![Death, phase 1 (0–1 s) — fallen body «не встал», no flying emotes](images/15_death_corpse.png)
*🖼️ Death phase 1 (`death_t ≈ 0.55 s` — `phase_at(0.55)` is `'corpse'`, under `1.0 s`) after `_enter_death()` in Famsul mode. Camera centers toward the fallen player. On the grassy arena `димас ботяра` lies **rotated horizontally on the ground** with the outlined label **`димас ботяра (не встал)`** below him, with no flying emotes around him. Above, a banner with the pink title **`БАМ!`** shows the white subtitle `димас ботяра упал на траву...`, and Sergey's cutout stands behind the banner edge. No combat HUD panels (HP/mana/sobriety/abilities) are drawn on death, and Retry buttons are not visible yet (they are drawn only in phase 3, `disappointed`).*

- The meadow is cleared at once (`_clear_hostile_field`): started attacks, projectiles, warnings, gas, vortexes, the planes with the air-raid hymn and the blast craters all disappear.
- The camera smoothly centers on the player (`target_cam = player_pos + (0, -60)`, smoothed by `min(1, 4.5*dt)`), the character lies turned on his side with the caption **`димас ботяра (не встал)`**, a banner on top with a headline and the line `димас ботяра упал на траву...`.
- No emotes fly on the death screen: the ones already in the air are removed and no new ones appear (the same goes for the victory screen).
- Death sound: randomly **one** of three pre-cut offline clips (`death_variant = rng.randrange(3)`, played on the separate `CH_DEATH` channel):
  - `death_zvuk_udara` — clip `0.0..0.92` s of the first metal hit (`zvuk-udara-po-metalu`);
  - `death_roblox` — clip `0.45..0.88` s of `roblox-death-sound_1` (recorded in `DEATH_SOUNDS` as start `0.45`, duration `0.43`);
  - `death_tmp` — clip `0.29..0.92` s of `tmp_7901-951678082`.
- Frame shake: `fx.shake(18, 0.4)` on entering death.

### Phase 2 — VHS (`1.0–3.5` s): a distorted dark arena, NOT a black empty screen!

![Death, phase 2 (1–3.5 s) — VHS glitch drawn over a darkened, torn arena (not a black screen)](images/16_death_vhs.png)
*🖼️ VHS phase (`phase_at(death_t)` is `'vhs'`, interval `1.0–3.5` s; capture stops around `death_t ≈ 2.05 s`). Honest truth vs stale comments: frame `16` is NOT an empty black screen — it shows the same arena, grass and Sergey's sprite darkened and torn by horizontal glitch bands! The label `димас ботяра (не встал)` is still visible in the lower third above the fallen player sprite. The image is dark and shifted sideways, cut into displaced rectangular slices (notice sliced strips of Sergey's photo and trees offset from their positions), and across the lower-middle area (`y ≈ 440–520`) run **bright red and cyan chromatic horizontal streaks, pale tear lines and noise speckles**! There is NO literal «VHS» text drawn on the canvas itself (the in-game «Стр. 2» help page text claiming «black VHS with white stripes» is outdated — README describes `_draw_vhs_glitch` as it really works). During this phase the offline loop `vhs_loop.ogg` plays via `start_vhs_noise()` (normalized offline to quiet ~`-43 dBFS` RMS).*

**An honest code-vs-comments discrepancy:** the `death_timing.py` docstring and the in-game “Стр. 2” help page both write about a “black VHS screen with white glitches”, but the real `battle.py` render (`_draw_vhs_glitch`) draws **the same arena darkened and sliced by glitch bands** — exactly as on frame `16`: a darkened meadow with grass, sliced offset chunks of Sergey's photo and trees, the `димас ботяра (не встал)` caption at the bottom, and red-cyan chromatic streaks, white tear lines and noise running across the lower-middle band of the frame. There is no literal “VHS” text on the canvas itself. The effect is built from frame darkening, vertical/horizontal “slipped film” tearing (bands shifted by tens of pixels), chromatic channel splitting and static noise; intensity grows with `death_t` (`death_t * 96` etc. in code — exact coefficients in `_draw_vhs_glitch`!).

The phase sound is the tape loop `vhs_loop.ogg` via `start_vhs_noise()` (offline-normalized to about `−43 dBFS` RMS; started once on phase entry via the `_vhs_started` flag, stopped on phase exit).

### Phase 3 — disappointed Sergey (`>= 3.5` s): a quote, a voice and buttons

![Death, phase 3 (≥ 3.5 s) — disappointed Sergey, quote «Чо за хуйня ебаня» and retry buttons](images/17_death_disappointed.png)
*🖼️ Disappointment phase (`death_t ≈ 4.85 s`, i.e. `>= 3.5 s`, `state == 'dead'`). The player still lies on the grass with label `димас ботяра (не встал)`. To his right stands a large cutout of Sergey (glasses and water bottle sticker, Famsul peeking behind). Top banner with pink title **`Сергей разочарован...`** and subtitle **`Сергей смотрит на упавшего димас ботяру...`**. In the lower part of the screen (`y=548..622`) sits a wide plaque with ONE random quote from the six `DISAPPOINTED_QUOTES` (cached once per death in `_death_quote` so it does not flicker!) — on frame `17` it rolled the sixth one: **`«Чо за хуйня ебаня»`** (the exact typo `ебаня` from game data!). Below the quote is the line **`Попробуй снова — вернёшься в бой с нуля!`** and two buttons: pink **`Попробовать ещё раз`** on the left and dark **`В главное меню`** on the right. On this phase `Space` / `Enter` / `R` (`KSCAN_R`, Russian `К` on ЙЦУКЕН) trigger Retry, and `Esc` returns to the main menu (Esc returns to menu on earlier death phases too).*

- Sergey is placed next to the body (`boss_pos.update(player_pos.x + 145, player_pos.y)`), his pose/sticker is `areyouserious`; on top a plate **`Сергей разочарован...`** and the grey line **`Сергей смотрит на упавшего димас ботяру...`** (accusative case — a verbatim code literal!).
- Once per death a quote is picked from **`DISAPPOINTED_QUOTES`** (6 pieces, stored in `_death_quote` so it does not flicker every frame; on frame `17` the sixth rolled by chance):
  1. `А ты лох пузатый`
  2. `окакъ`
  3. `Попался, пузатый!`
  4. `Лох! Ахахах, Сергей — 1, димас ботяра — 0.`
  5. `Вот тебе от короля нейронки... нет, стоп, я не он!`
  6. `Чо за хуйня ебаня` (the last — with exactly the `ебаня` typo, as in data; on frame `17` it is in guillemets in the plate: `«Чо за хуйня ебаня»`)
  Under the quote always stands the small grey line **`Попробуй снова — вернёшься в бой с нуля!`**.
- Sergey's voice: once on phase entry a clip is chosen (`disapp_key = rng.choice([...])`) and played on the disappointment channel:
  - `disapp_pepsi` ← `s-pisiunom-blin-poigrai` (to the file end);
  - `disapp_mimimi` ← `mimimi-clash-royale` (up to `3.6` s);
  - `disapp_domoi` ← `domoi-uolter` **strictly from the clip cut at the 9th second** (`9.0..11.66` s of the offline clip!).
  In parallel Sergey says that very quote in a bubble (`say("Сергей", quote, life=9.0)`) — it duplicates the bottom plate and lives `9` s; no emotes fly over him.
- Buttons are visible and clickable exactly from the disappointment phase: pink **`Попробовать ещё раз`** (`press_retry`) and dark **`В главное меню`**. Keys on this phase: `Space`/`Enter`/`R` (`KSCAN_R`, Russian `К`!) — retry; `Esc` (works earlier too!) — to the main menu. The public `press_retry()` meanwhile works from any death moment (for tests/buttons), but is shown by default only here.

### Re:Zero: the “Попробовать ещё раз” button and the exact white-screen timeline

![Re:Zero revival — fading white overlay, meadow and restored HUD at retry_t ≈ 3.02 s](images/18_retry_rezero.png)
*🖼️ The `retry` state after `press_retry()`: capture script stopped at `retry_t ≈ 3.02 s` using `retry_timeline(True)`. Computing `white_alpha_at(3.02, tl)` directly from `death_timing.py`: the white layer fades out smoothly between `2.0` and `3.4` s along a smoothstep curve, so at `3.02 s` its alpha is **`46` out of `255`** — which is why only a faint, milky ~18% white mist is left over the already-visible green meadow (it is almost clear, not a solid white screen!). The player is already alive and standing: `_respawn_fight_state()` ran earlier at `respawn_at = 2.0 s` (**at the start of the white fade-out**), giving `HP 140/140`, `Мана 100/100 (+3/с)` and **`Трезвость 100%`** (`player_drunk = 0`, Famsul drunk also reset to `0.0`), and HUD alpha is already back near `209/255` (`retry_ui_alpha_at(3.02)`), with the subtle cool `glow` tail decaying until `3.82 s`. Boss HP bar is back at `9600 / 9600 HP`, phase label says `Фаза 1 из 3 · 0 с` (`battle_time` was reset to `0` and stays frozen during `retry` until `done_at = 3.4 s` switches `state` back to `'fight'`), and the `DEMON'S-SHOT` panel shows the track still near `0:00` (battle music restarts at `music_restart_at = 3.4 s`). Sergey and Famsul are back on the field, and death buttons/dialogs are gone.*

Pressing launches `_start_retry()` only from the `dead` state (from a living battle the method exits immediately — you cannot “farm” `first_retry` out of life!). Actions at click moment:
- `grant("first_retry")` (the “Новый круг” achievement, target `1` — it can only be opened by an honest press after death!);
- tape noise, the death clip, disappointment and video are stopped; VHS-layer flags are reset;
- **simultaneously** two sounds start on different channels: **`start_rezero_from_zero()`** (the Re:Zero track **from the file's very 0th second**!) and **`start_saliut_once()`** (the “салют” from source position `1.5` s in `retry_timeline` data, clip `saliut`);
- the session records the press (`session.mark_retry()`, `claim_saliut()`).

After that the pure `retry_timeline(True)` timeline from `death_timing.py` runs — all moments below count **from the click**, and the equal seconds inside the Re:Zero file match them, because `rezero_at = 0.0` and `rezero_source_start = 0.0`:

| Moment (`retry_t`, s) | What happens (exactly per `death_timing.py` and `_update_retry`!) |
|---|---|
| `0.0` | Retry click. Re:Zero (from file second `0`) and salute (source clip from `1.5` s) start. The session `rezero_play_count` stat `+1`. |
| `0.0 → 0.4` | The white screen **smoothly builds up** (`white_alpha_at`: linear growth `0→255` over `0.0–0.4` s: `0.0→0`, `0.2→128`, `0.4→255`). |
| `0.4 → 2.0` | Fully white screen (`alpha = 255`). The player is not yet revived, there is no control, the HUD is transparent (`retry_ui_alpha_at = 0`). |
| **`2.0`** | **The white screen starts smoothly fading out** (smoothstep decay over `2.0–3.4` s) **and at this same moment** `_respawn_fight_state()` fully rebuilds the attempt (`respawn_at = 2.0` = `control_returned`!): boss at the full HP of its difficulty, phase 1, Sergey at `(150, -5)`, player at `(0, 175)`, companion at `(55, -2)`, player `HP 140`/`мана 100`, `player_drunk = 0`, `famsul_drunk = 0`, `mana_spent_total = 0`, `damage_taken = 0`, ult/shield/parry/dash/blink at `0`, invulnerability `2.0` s (granted exactly in respawn!), `battle_time = 0`, projectiles/hazards/planes/bubbles cleared, arena crates and barrels restored, camera to the player, the TikTok limit allowed again (`tiktok_shown_this_round = False`, fresh `uniform(38,52)` timer), the song position for script attacks forgotten. Control of димас returns **with the start of the white fade-out**, not at its end! |
| `2.0 → 3.4` | White fades by smoothstep (`u = (t-2.0)/1.4`, `alpha = 255*(1 − (3u²−2u³))`). At the moment **`3.02` s** (frame `18`) the white alpha is already just **`46` of `255`** (a pale milky haze ~18% remains), the HUD is emerging (`retry_ui_alpha_at ≈ 209`, residual cool `glow ≈ 21`). The battle song has not returned yet at this moment (its counter stands near `0:00` — the `Песня: 0:00 / 4:15` plate on frame `18`!). |
| **`3.4`** | White is fully gone (`alpha = 0`, `done_at = 3.4`). **At this same moment** (`music_restart_at = 3.4`) the boss track restarts: `music.start_battle_music(mode, start_offset=start_song_offset, restart=True)` — i.e. the song returns **from the attempt's same start second** (from its preset in practice, from `0` in an ordinary battle!). The battle state switches back to `"fight"`, the Re:Zero timeline is cleared. |
| `3.4 → 3.82` | `ui_reveal_end = 3.82`: the soft cold HUD backlight (`retry_ui_glow_at`: from `52` down to `0`) burns out to the end. This is not a blocking timer — battle already runs from `3.4` s. |

**What exactly a new life resets, and what is kept forever:**
- Reset (see `_respawn_fight_state` in `battle.py`): player and Famsul health/mana/drunk, spent mana (`mana_spent_total = 0`), damage taken (`damage_taken = 0`), battle time (`battle_time = 0`, `boss_clock = 0`), all projectiles/hazards/planes/bubbles, phase progression and boss position, the song-script queue, TikTok/roulette timers and ability cooldowns.
- **Kept in the profile forever:** `deaths`, all achievements, the Codex (`discovered_attacks`), endings, records and statistics (`damage_dealt`, shots, bottles, sessions)! That is, Re:Zero gives **a new life in a new attempt**, not a progress reset: e.g. `no_hit_win` counts if in *this* life you took `<= 10` damage (the `damage_taken` counter is zeroed by respawn), while cumulative `seconds_600`/`moral_decay_600` accrue through all lives!

**About the `show_intro_on_retry` setting:** despite its name and presence in `DEFAULT_SETTINGS` (`False`) and in the console, battle code **reads it nowhere** (a full search over `game/` finds this name only in defaults, the settings grouping and console docs!). A retry **always goes without an intro**: the Retry button is Re:Zero inside the battle, and the “Ещё раз в тот же бой!” button on the ending-choice screen calls `start_battle(..., skip_intro=True)` directly.

---

### Victory: first the dialogue, then the stat cards, then the ending choice

![Victory in Anya battle — «СЕРГЕЙ ПОВЕРЖЕН!» ribbon and the still-active victory dialogue (no stats cards)](images/19_victory.png)
*🖼️ «Сергей + Аня» after `_enter_victory(reflected=True)` with `1.8 s` elapsed. At the top of the meadow a dark golden victory ribbon **`ПОБЕДА! СЕРГЕЙ ПОВЕРЖЕН!`** carries the mode caption `«Сергей + Аня» сдался — помидоры отменяются!` (in Famsul mode it would say `«Сергей + Фам Суль» отыгран до конца — бар закрывается!`). Below stand Sergey's sticker with an empty health bar over it, Anya behind him and mana/heal pickups on the grass; no emotes fly, and `димас ботяра` stands lower right of the boss. **The bottom of the screen is occupied by an active dialogue box**: Sergey's red-hoodie portrait on the left, name `Сергей` with grey role `босс (Ведешкин Сергей)`, the line **`Ух... блин... моя голова... Аня?! Фам Суль?! Где компаньон, где девушка, с которой я стоял так гордо?!`**, bottom-right hint `Клик / Пробел — дальше` and grey `Пропуск [Tab]` strip below-left! **Why there are no stat cards:** `_draw_victory_overlay` explicitly runs `if dlg_active: return` — while `self.dialogue.active` is True, the statistics panel (`_win_buttons` and the 6 stat cards) is neither drawn nor handled by `update`. It appears only after the victory dialogue finishes or is skipped.*

Victory over Sergey (`_enter_victory`) first stops battle music and sounds, clears projectiles, hazards and flying emotes and launches **Sergey's final dialogue** (`dialogue` in `BattleScene`). While the dialogue is active (`dialogue.active == True`), `_update_victory` hands it all events and exits immediately, and `_draw_victory_overlay` after the golden ribbon **`ПОБЕДА! СЕРГЕЙ ПОВЕРЖЕН!`** makes an early `return` — that is why on frame `19` **there are as yet no stat cards and no ending buttons**: at the bottom runs the live dialogue window (name `Сергей`, role `босс (Ведешкин Сергей)`, line «Ух... блин... моя голова... Аня?! Фам Суль?! Где компаньон, где девушка, с которой я стоял так гордо?!», hint `Клик / Пробел — дальше` and the `Пропуск [Tab]` plate!).

Only after the dialogue is closed (clicked through to the end or skipped) do the **6 stat cards** of the victory panel appear (`panel (96,122,1088,470)`): `Время боя` (`format_clock_battle(battle_time)`), `Получено урона` (`damage_taken`), `Потрачено маны` (`mana_spent_total`), `Сложность` (the name from `DIFFICULTY_LABELS` of the difficulty you won on). Next come `Попыток в сессии` (`battles_started` battles) and `Концовок в коллекции` (`N из 6`). Under the cards stands the text «Теперь можно выбрать любую из 6 концовок...» and buttons (`_win_buttons`): ending choice and «Ещё раз в тот же бой» (`start_battle(mode, skip_intro=True, start_song_offset=..., practice_label=...)` — preserving practice!).

![Post-victory ending choice screen — all 6 endings selectable at once (tip on #3)](images/20_ending_choice.png)
*🖼️ The `EndingChoiceScene` (opened here with `mode='famsul'`). Big yellow header `ПОБЕДА! Выбери, чем закончится история:` and subtext `Любую из 6 концовок можно открыть прямо сейчас — у каждой своя история, стикер и ачивки за сбор (1, 3 и все 6)!`. A **3×2 grid of 6 cards**: №1 «Лох пузатый и его огород», №2 «Розовый ультиматум», №3 «Закрытие бара Пандемониум», №4 «Мир и чай», №5 «Влад залетел в войс», №6 «Нейронка не заменит родителей» — each with its photo-sticker on the left, `short` text on the right and bottom tag `Новая концовка!` (or `Открыта ранее ✓` if already collected in the profile). **All six have working buttons `Выбрать эту концовку →`** — no extra conditions restrict which one you pick! Only card **№3** has a golden border, pink `primary` button and `Совет после этого боя!` label, because `self.mode == MODE_FAMSUL` makes `_recommended_idx()` return `2`. At the bottom: dark `В главное меню` button on the left, orange `Ещё раз в тот же бой!` in the middle (`skip_intro=True`) and `Уже собрано в профиле: 0 из 6` counter on the right.*

**The choice screen (`EndingChoiceScene`) — any of the 6 can be opened right after a victory.** Grid 3×2, each card has sticker art on the left, `short` on the right, a status (`Новая концовка!` / `Открыта ранее ✓`) and a **`Выбрать эту концовку →`** button at the card bottom. There are no prerequisites for a specific ending — a previously locked ending opens with this very click (`choose(ending_id)` → `app.start_ending(...)`)!

The «Совет после этого боя!» hint (gold frame + pink `primary` button) is placed by the `_recommended_idx()` method:
- in Famsul mode always index `2` — ending №3 «Закрытие бара Пандемониум» (exactly as on frame `20`!);
- in Anya mode it strongly depends on how the screen was created: the standard `App.open_ending_choice` passes `source_battle=None`, so `_recommended_idx()` falls to `return 0` (№1); index `1` (№2 «Розовый ультиматум») is possible only when the scene is created directly with a battle source and `femboy_timer > 0`.

At the bottom of the choice screen: `В главное меню`, golden `Ещё раз в тот же бой!` (restart of the same battle with `skip_intro=True`) and the counter `Уже собрано в профиле: N из 6`.

![Ending №3 «Закрытие бара Пандемониум» screen — story text and saved to profile](images/21_ending_bar.png)
*🖼️ The `EndingScene` for `ending_bar` (opened via `app.start_ending("ending_bar")`). A large golden-bordered panel over a meadow background. Big yellow title **`Концовка №3 — «Закрытие бара Пандемониум»`** and subtitle `short` **`Фам Суль пьянит тебя не смогла, а Сергей даже водой сбился.`** Left column shows glowing golden circles behind Sergey's cutout with 3 emotes above it and two lines below: yellow **`В коллекции: 1 / 6`** and green **`✓ Записано в сохранение профиля`** (because `EndingScene.enter()` immediately calls `profile.mark_ending(self.ending_id)`, `profile.save()` and `achievements.refresh(silent=False)`!). On the right are the **three story paragraphs of `e['text']`**: cherry mist and the `Kenney Tiny Farm` crate («Кажется... мне тоже бы выпить чего-нибудь слабого»), the glass of Water at strength **`«минус три»`** («минус три. Да, минус три» — negative intoxication as a boomerang!), and Sergey sobering up, recalling his messages from the past month and deleting the phrase **`«смехно»`** from autocorrect (the string `смехно` is verbatim in `ENDINGS` data!) until next Monday. Bottom buttons: dark `Выбрать другую из 6 концовок` (returns to the `EndingChoiceScene` with all 6 selectable cards) and pink `В главное меню`.*

**The opened-ending screen (`EndingScene`)** writes the ending into the profile on entry (`enter`) right away: `profile.mark_ending(ending_id)`, `profile.save()`, `achievements.refresh(silent=False)` — that is why the collection counter (`В коллекции: N / 6`, the `✓ Записано в сохранение профиля` line on frame `21`) grows at the moment of opening, not on exit. At the bottom are two buttons: `Выбрать другую из 6 концовок` (return to the general choice — you can open the next one right there without a new victory!) and `В главное меню`; `Esc` to the main menu works after `0.2` s of screen life.

**The endings gallery from the main menu (`EndingsGalleryScene`)** shows all 6 cards, but only already-recorded ones can be opened: clicking a locked one does not open it, it shows the hint **`Эта концовка ещё не открыта! Победи Сергея — после победы можно выбрать ЛЮБУЮ из 6 концовок.`** and plays an error sound. An opened one leads into the same `EndingScene` (returning back to the gallery via `on_close`).

| No. | `id` | `title` shown on card & ending screen | `short` subtitle (verbatim RU) | Art sticker `art` | Recommendation badge truth |
|---|---|---|---|---|---|
| 1 | `ending_ogorod` | **Концовка №1 — «Лох пузатый и его огород»** | Ты разбил босса маной, забрал огород и посадил помидоры. | `chill2` | Default recommendation in Anya mode via `App.open_ending_choice`: that helper passes `source_battle=None`, so `_recommended_idx()` falls through to `return 0`. |
| 2 | `ending_femboy` | **Концовка №2 — «Розовый ультиматум»** | Фембой-форма сокрушила самоуверенность босса за одну секунду. | `shocked` | In `_recommended_idx()` index `1` is reachable only if `source_battle` is passed explicitly with `femboy_timer > 0` in `anya` mode — but the normal `App.open_ending_choice` helper explicitly passes `source_battle=None`. |
| 3 | `ending_bar` | **Концовка №3 — «Закрытие бара Пандемониум»** | Фам Суль пьянит тебя не смогла, а Сергей даже водой сбился. | `tryingnottolaugh` | Recommended in Famsul mode (`_recommended_idx()` returns `2` when `self.mode == MODE_FAMSUL`): golden frame, pink `primary` button, badge «Совет после этого боя!» (exactly what screenshot `20` shows!). |
| 4 | `ending_peace` | **Концовка №4 — «Мир и чай»** | Вы не подрались больше — пили чай и разбирали сообщения в чате. | `areyouserious` | Never gets the «Совет после этого боя!» badge — but its button works immediately, just like any other of the six! |
| 5 | `ending_vlad` | **Концовка №5 — «Влад залетел в войс»** | В последний момент в голосовой канал друга подключился Влад. | `ohhiunderstanditnow` | Never gets the «Совет после этого боя!» badge — but its button works immediately, just like any other of the six! |
| 6 | `ending_ai` | **Концовка №6 — «Нейронка не заменит родителей»** | Сергей сдался перед цитатами. | `withlemon` | Never gets the «Совет после этого боя!» badge — but its button works immediately, just like any other of the six! |

For endings there are in total **three** achievements (`ending_1` «Одна история закрыта» target `1`, `ending_3` «Три версии реальности» target `3`, `ending_6` «Все шесть параллельных чатов» target `6`, the last one secret): there are no separate achievements for each of the six endings!
