# 🛠️ Development: install, tests, logs, saves and structure

> 🇬🇧/🇷🇺 <a href="development.ru.md">🇷🇺 Русская версия</a> · <a href="../README.md">⬆️ Main README</a>

For those who read code: installation and flags, the test suite and screenshot generator, terminal logs, the dynamic window title, and where everything is stored.

## 📑 In this file

- [✨ What is new and polished in v0.1.0](development.md#sec-new)
- [📦 Installation, launch and `main.py` flags](development.md#sec-install)
- [🧪 Tests (362 passed) and screenshot generator](development.md#sec-tests)
- [📊 Colored startup logs, ANSI, honest GPU probe and context tags](development.md#sec-logs)
- [🪟 Dynamic window title (and manual override)](development.md#sec-title)
- [📁 Saves, data folders and repository structure](development.md#sec-layout)

---

<a id="sec-new"></a>
## ✨ What is new and polished in v0.1.0

The version in code is **`0.1.4`** (`game/__init__.py` → `__version__ = "0.1.4"`), and everywhere in service plates and the window title it is printed with the **`v`** prefix: **`Сергей Боссфайт v0.1.4`** (in release builds, too — the Windows executable is windowed, see below, so no console shows).

**v0.1.2 highlights:** releases now ship as **single-file (onefile)** executables — unzip and run one file; Sergey's stun is unmissable (whole HP bar turns yellow, name reads «Сергей (в стане)», big stars circle his head); lemon puddles telegraph before they spill; blink fires **instantly on press** towards the cursor (max-range point if the cursor is farther, half-range without mana); DEMON'S-SHOT scripted attacks now trigger **1 s before** their lyric line; the drop groove pulses harder on the beat.

**v0.1.1 highlights:** the «Пандемониум» bar now plays real drink animations with **trick cards** («Проверка»/Гордыня/Зависть — the other sins are gone), Sergey charges a **proximity melee** when you stand close (over the attack limit, fair 0.72 s windup), **hitboxes exactly match the drawn telegraphs**, and the arena grass is finally **lively**: richer baked meadows with tone patches, tall tufts and flowers — the disk ground cache moved to **v3**, so a stale flat-color cache from older builds is discarded automatically. All 23 reference screenshots were re-shot for this release.

What appeared or was tidied in this release (verified against module code and a live launch):

1. **🖥️ Honest colored terminal logs with no third-party libraries** (`game/core/logger.py`):
   - a custom `ColorLogger` on raw ANSI codes (`\x1b[...m`), 5 levels (`debug`, `info`, `ok`, `warning`, `error`), domain tags (`tag_width=7` by default, padded with spaces in `emit`, truncated to `[:tag_width]`), timestamps `[HH:MM:SS.mmm]`, `rule()` dividers and aligned `key: value` pairs via `kv()`;
   - smart color switching (`NO_COLOR`, `FORCE_COLOR`, `CLICOLOR_FORCE`, `isatty()`, `TERM=dumb`, `--no-color` / `--force-color` flags), auto-enabling Virtual Terminal Processing and UTF-8 on Windows 10/11;
   - protection against `BrokenPipeError`, `UnicodeEncodeError` and closed streams: the logger marks itself `_broken` (or drops the log file) and **never crashes the game**;
   - an extra UTF-8 `log_file` that is **always written without ANSI codes** and with a `YYYY-MM-DD` date at the start of each line.
2. **🧠 Hardware and paths section at startup** (`game/core/sysinfo.py` + `log_boot` in `App`):
   - the boot log prints OS, Linux distro/kernel, architecture, CPU with physical/logical core counts, the GPU or an **honest explanation when no GPU can be detected** (e.g. `не определена в системе (headless SDL-драйвер: dummy)`), window/canvas sizes, RAM and process RSS, Python/pygame/SDL/numpy versions, SDL mixer rate/channels, chosen difficulty/theme/font/FPS limit, profile progress, data-dir and settings-file paths, and a console/F12 hint. The whole hardware probe takes milliseconds (`0.5 ms` in our log).
3. **🪟 Dynamic window title** (`game/core/context.py` and `App.refresh_window_context`):
   - the title follows where you are: menu, a concrete settings tab (even the key-rebinding listening mode!), intro, tutorial (with stage number and name), battle (`Фаза 1..3`, active song drop with its name, place, timer), battle pause, Shot Roulette, TikTok invasion (with clip name), death (with phase name), Re:Zero, victory, ending choice, a concrete ending screen, and video player (`Видео: ...`);
   - with the console open the suffix **` [Консоль]`** is appended on the right;
   - the `dynamic_window_title` setting freezes title updates (but not transition logging), and the `title <text>` command sets a manual title (`title reset` returns automatic).
4. **🧭 Context transition events in the log**:
   - on every context-key change (`ctx["key"]`) the terminal and the `app.debug_events` ring buffer get `Открыт экран: …` (first time) or `Переход: {previous log_label} → {current log_label}` with its own colored tag by `kind` (`MENU`, `SETT`, `BATTLE`, `PRACT`, `END`, `BAR`, `TIKTOK`, `DEATH`, `RE:ZERO`, `WIN`, etc.).
5. **💻 Reworked in-game developer console v0.1.0** (`game/ui/console.py` + `game/ui/console_docs.py`):
   - **41 canonical commands** with Russian synonyms (together **107 unique names** for input and Tab-completion), split into **5 categories** `CATEGORIES`;
   - detailed `help <command>` (card with header, syntax, explanation, argument notes, examples and the full alias list) and `help <setting>` for any of the **25** console-adjustable `SETTINGS`;
   - `Tab` / `Shift+Tab` autocompletion (commands, aliases, settings, their values, sections, modes, themes, languages) with a neat suggestion strip separate from the input line and log;
   - interactive reverse history search `Ctrl+R` (and `Ctrl+S` for newer matches **inside search mode**); `Esc` in search closes only the search, not the console;
   - history of up to **200** entries persisted to `console_history.txt` in the game data dir, surviving restarts (repeating the same command consecutively is not duplicated);
   - message/error language `console_language` (`ru` or `en`) translating `ConsoleError` texts and `SETTING_DESCRIPTIONS` / `COMMANDS_DOC`.
6. **📸 F12 screenshots and the `screenshot` command** (`game/core/screenshots.py`, `App.take_screenshot`):
   - saves the current `1280×720` canvas (`app.canvas`) into **`<data_dir>/screenshots/`** (not the repo folder and not `docs/images/`!), shows a `Скриншот сохранён: <filename>` plate for 3.5 s and logs a `SHOT` event.
7. **🩺 `sysinfo` command (`sys`) — fixed in this build**:
   - it calls `collect_system_info(self.app)` and prints a compact 7-line summary straight in the console: CPU, GPU (`gpu_summary_text`) + SDL video driver, RAM (`format_bytes` with available memory), OS (no empty `[]` when `session_type` is empty!), Python/pygame/SDL/numpy versions, window and canvas sizes plus the current window title, and the data dir;
   - **what was fixed:** `collect_system_info` already returns the SDL version as the string `'2.28.4'`, while the old output tried to “join” it with `'.'.join(...)`, producing character garbage like `2.2.8...`, and printed stray `[]` for an empty `session_type`. The fixed `_cmd_sysinfo` handles both a plain string and (defensively) a `(major, minor, patch)` tuple/list, and simply omits the suffix when `session_type` is empty. After this fix (and a tightened `sysinfo` test) the full suite was re-run: **`270 passed`, exit code `0`**.
8. **📈 Built-in FPS counter** (`show_fps` on the `Графика` settings tab or `set show_fps on` in the console): drawn over the game and menus, measuring the real frame loop (`self.fps_real`).
9. **🎬 Nickname intros before the menu** (`game/scenes/splash/`): 7 variants set to the meme sound — see [the intro section](menus.md#sec-splash).
10. **🔇 Battle sounds no longer carry on after leaving a battle** (`SoundBank.stop_battle_audio` in `BattleScene.leave`): quitting to the menu, restarting or going to the endings silences the death clip, disappointed Sergey, the salute, Re:Zero, VHS, the hymn, videos and memes (the menu button click still plays). On the first death-screen frame, anything started in the same frame as the killing blow is silenced too.
11. **⚔️ Difficulty now changes the fight itself** (`DIFFICULTY_PRESETS`): its own Sergey HP (2400…21600), damage, projectile speed and number of attacks at once (1, 2 or 3) — see [Sergey's attacks](gameplay.md#sec-attacks).
12. **🎵 Song attacks start exactly on the beat**, on top of whatever is already active, and do not wait for a stun to end.

---

<a id="sec-install"></a>
## 📦 Installation, launch and `main.py` flags

### Requirements and installation

`requirements.txt` in the repo root contains exactly **three packages** (and nothing else):

```text
pygame-ce>=2.5
numpy>=1.24
python-chess>=1.999
```

Officially **Python 3.10+** is declared (badges say “tested on 3.11”). Our checks on Linux x86_64 (Debian 12) passed on **Python 3.11.2**, **pygame-ce 2.5.9** (inside it **SDL 2.32.10**) and **numpy 2.4.6** — those exact versions are printed in the boot log and `sysinfo`. For the test suite you additionally need **`pytest`** (it is not in `requirements.txt`, so install it separately).

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
# Only if you are going to run the test suite:
pip install pytest

python main.py
```

### Release builds (Windows/Linux, PyInstaller)

Release builds are published **only for Windows and Linux** via PyInstaller (not as raw source). The GitHub Actions workflow `.github/workflows/release.yml` runs the tests, builds on `windows-latest` and `ubuntu-latest` with `tools/build_release.py`, smoke-tests the executable, and publishes a GitHub Release with zip archives (each containing a single **onefile** executable) plus `SHA256SUMS.txt`.

Local build (for your current OS):

```bash
pip install pyinstaller
python tools/build_release.py --smoke-seconds 3
# Result: dist/sergey-bossfight-0.1.4-windows-x64.zip or ...-linux-x64.zip (each holds one onefile executable)
```

To cut `v0.1.4`: `git tag v0.1.4 && git push origin v0.1.4`, or run the workflow manually from the Actions tab. The Windows build is made with `--windowed` (see `tools/build_release.py`, `win32` only): the game opens with no console window; the Linux build is unchanged.

On a normal start (`python main.py`, windowed Pygame) the game creates a window on a fixed logical canvas of **`1280×720`** (`CANVAS_W = 1280`, `CANVAS_H = 720`), scaled according to the display-mode settings. By default the window size itself follows the monitor (the `resolution_auto` setting): the largest of `1280×720`, `1600×900`, `1920×1080`, `2560×1440` that fits on the screen; in fullscreen, “Auto” takes the monitor resolution.

### All `main.py` command-line flags (complete list from `build_parser`)

In `main.py`, `build_parser()` adds exactly **5 of its own flags** (plus the standard `-h` / `--help` auto-generated by `argparse.ArgumentParser(description="Сергей Боссфайт — 2D пиксельный босс-раш по мемам друзей.")`):

| Flag | Parameter / type | Default | What it really does in `main.py` |
|---|---|---|---|
| `--version` | none (standard `action="version"`) | — | Immediately prints `Сергей Боссфайт v0.1.0` (`f"Сергей Боссфайт v{__version__}"`) and exits **before** creating a window or importing `pygame`/`App`. |
| `--mode {menu,anya,famsul}` | `choices=("menu", "anya", "famsul")` | `"menu"` | Sets the initial screen `App(initial_scene=..., log_boot=True)`. `menu` plays a [nickname intro](menus.md#sec-splash) and then opens the main menu (smoke runs go straight to the menu); `anya` and `famsul` start that mode's battle right away with `skip_intro=True` (no intro shown!). |
| `--smoke-seconds N` | `float` (fractional allowed, e.g. `1.5`) | `0.0` | If `N > 0` — enables a headless smoke run: **before** importing `pygame` it sets `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy` (via `os.environ.setdefault(...)`, so values you already set are not overwritten!), then spins a manual loop `app.handle_window_events()` → `app.step(1.0 / 60.0)` → `app.draw(app.canvas)` → `app.present()` until `app.time < N` (or `app.running` flips / a quit is requested). Logs `Smoke-прогон завершён успешно (<time> с игрового времени).` with tag `SMOKE` and exits `0` through `finally` (`app.quit()` + `pygame.quit()`). If `N <= 0`, the game runs the normal `app.run()` loop. |
| `--no-color` | boolean (`action="store_true"`) | off | Sets the color preference to `False`: disables ANSI codes in logger output. In `main.py` the choice is `color_pref = False if args.no_color else (True if args.force_color else None)` — **if you pass both `--no-color` and `--force-color`, `--no-color` wins!** |
| `--force-color` | boolean (`action="store_true"`) | off | Sets the color preference to `True` — forces ANSI colors in the terminal even when redirected to a pipe/file (`log.txt`) and even if `NO_COLOR` is set (`colors_enabled()` checks the explicit `_color_pref` first!). |

What `main.py` does **not** have (do not confuse real flags with Python-API settings):
- there is no `--log-file` CLI flag — the log-file path is set in code via `configure_logger(log_file="...")` or `logger.set_log_file(path)`;
- there is no `--data-dir` CLI flag — the data directory is set by the **`SERGEY_BOSSFIGHT_DATA_DIR`** environment variable or the `App(data_dir=...)` constructor parameter (details in `sec-layout`).

### Shutdown and Ctrl+C

`main()` wraps its work in `try / except KeyboardInterrupt / finally`:
- on `Ctrl+C` it catches `KeyboardInterrupt` and logs a warning with tag `QUIT`: `Прервано пользователем (Ctrl+C).`;
- in `finally` it **always** calls `app.quit()` (saving profile and settings to disk — the log shows `Профиль и настройки сохранены на диск. Завершение работы игры.`) and `pygame.quit()`, and `main()` returns exit code `0` (`SystemExit(main())`).

---

<a id="sec-tests"></a>
## 🧪 Tests (362 passed) and screenshot generator

### The honest counter: 362 tests in 30 files, verified `362 passed` and exit code `0`

*Update (v0.1.1): the suite now has **385 tests in 33 files** and runs in about a minute (`python -m pytest -q -n auto`, shared setup per process). The verified 362-run below is the v0.1.0-era record.*

The figure **`362`** here is not made up — it was verified two ways:
1. `pytest --collect-only` on the current tree collects exactly **362** tests (sum over all `tests/test_*.py` = `362`), spread across **30** test modules `test_*.py` (list below). Of those, **337** are the earlier tests, and the combat rework (blink to the cursor, corks, the «67» vortex, Vlad, the death screen, attacks without pauses) adds **25**: 24 in the new `tests/test_combat_feel.py` and 1 in `tests/test_difficulty_scaling.py` (337 + 25 = 362).
2. A full real `pytest` run **without** any filters (`-k`), skips or `| tail` pipes was performed after the combat rework. Full output was written wholesale to `/tmp/full_pytest.log` (`pytest > /tmp/full_pytest.log 2>&1`), and the real process exit code was `PYTEST_EXIT:0` (printed by the command below).

How it was run in an isolated virtualenv:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy SERGEY_BOSSFIGHT_QUIET=1 \
  python -m pytest > /tmp/full_pytest.log 2>&1
echo "PYTEST_EXIT:$?"
```

> **Speed tip (current):** the suite is still 385 honest tests, but test setup reuses one loaded `AssetLibrary` and one baked ground per process (`tests/conftest.py`), and CI runs pytest in parallel (`python -m pytest -q -n auto`, pytest-xdist). Locally: `pip install -r requirements-dev.txt` then `python -m pytest -q -n auto` — several times faster on a multi-core machine. `--durations=15` in `pytest.ini` always prints the slowest tests.

The full actual contents of that run's `/tmp/full_pytest.log` (6 progress lines, because `pytest.ini` sets `addopts = -q` — “quiet”):

```text
........................................................................ [ 19%]
........................................................................ [ 39%]
........................................................................ [ 59%]
........................................................................ [ 79%]
........................................................................ [ 99%]
..                                                                       [100%]
362 passed in 300.83s (0:05:00)
```

- **Real result:** **`362 passed in 300.83s (0:05:00)`**, **exit code — `0`**.
- **Run time:** per pytest's own measurement — **`300.83` seconds** (in brackets `0:05:00`, i.e. **five minutes**). This is copied straight from the real log's final line, not estimated.
- The repo's `pytest.ini` sets:
  - `testpaths = tests` and `python_files = test_*.py`;
  - `addopts = -q` (laconic dot output);
  - an `ignore::DeprecationWarning` filter (so third-party deprecation noise from `pygame`/packages does not clutter output).

All 30 test files in the current suite:

```text
tests/test_assets_cursors_sounds.py      tests/test_new_drinks_gas.py
tests/test_battle_mechanics_drops_tiktok.py tests/test_reflection_animation_femboy.py
tests/test_bushes_barrels_hover_flag_blackbg.py tests/test_retry_audio_and_visual_regressions.py
tests/test_codex_23_attacks.py           tests/test_roulette_rules.py
tests/test_companion_arena_femboy.py     tests/test_settings_practice_menus.py
tests/test_console.py                    tests/test_sobriety_and_reflect.py
tests/test_death_scenario.py             tests/test_song_script_attacks.py
tests/test_difficulty_scaling.py         tests/test_tiktok_reaction_skip_and_arena_refresh.py
tests/test_endings_achievements.py       tests/test_tutorial.py
tests/test_graphics_anya_attacks.py      tests/test_tutorial_balance_icon_achievements.py
tests/test_logging_context_console_extra.py tests/test_tutorial_drunk_vlad_subtitles.py
tests/test_museums_cinema_cursors.py     tests/test_ui_refresh.py
tests/test_music_menu_intro.py           tests/test_user_regressions.py
tests/test_new_attacks_67.py             tests/test_splash.py
tests/test_display_and_fonts.py          tests/test_combat_feel.py
```

Tests in `tests/` **do not read `README.ru.md` or `README.md` from disk** (verified by searching test sources), and the main `README.md` badge carries the current `385` counter in its description (this topic file keeps the historical 362-run record below).

### What the 30 test files check (by code area)

- **Fonts and resolution (`test_display_and_fonts.py`):** pixel text has no gray edges and keeps the width `size()` promises; the native size matches FreeType pixel for pixel; auto size for different monitors; migration of old saves; window size per mode; dragging the window turns Auto off; the resolution overlay; presenting in a shrunk window.

- **Intros and silence after battle (`test_splash.py`):** the no-repeat queue remembered in the profile, skipping with a key or the mouse, returning to the menu when the track ends, drawing the whole timeline of all 7 variants, 12 typewriter thuds, the photo mirroring every 0.2 s; after leaving a battle every channel is silent except the button click.

- **Logger, window context, hardware, screenshots, console (`test_logging_context_console_extra.py`, `test_console.py`):**
  - the ANSI palette, `[...m` + `RESET` wrapping and `strip_ansi` cleanup;
  - color on/off priority (`color=False`/`True`, `NO_COLOR`, `FORCE_COLOR`, `CLICOLOR_FORCE`, `isatty()`, `TERM=dumb`), UTF-8, panic protection against closed streams;
  - the clean `log_file` (no `` escapes in it, dates and messages present);
  - the boot log (paths, hardware tags, CPU/GPU/RAM, profile progress) and the honest GPU fallback when no GPU exists or the `dummy` driver is used;
  - every window title per screen (menu, settings, battles outside and inside drops, roulette, TikTok, death, Re:Zero, victory, endings, video), the manual `title` override and string-length limits;
  - console commands: 41 commands (`ALIASES`), `Tab`/`Shift+Tab` completion, reverse search `Ctrl+R` and `Esc` in search, battle freeze while the console is open and pause save/restore after closing it, history in `console_history.txt` (limit 200), `set`/`get`/`toggle`/`theme`/`language` settings, categorized `help` and command cards, and — importantly after our fix — the `sysinfo` command (checks that its output has a normal SDL version without per-character shredding `2.2...`, no empty `[]` from `session_type`, and all 7 lines non-empty!).
- **Battle, projectiles, boss phases and difficulty (`test_battle_mechanics_drops_tiktok.py`, `test_difficulty_scaling.py`, `test_bushes_barrels_hover_flag_blackbg.py`, `test_companion_arena_femboy.py`, `test_graphics_anya_attacks.py`):**
  - damage and difficulties (`story`…`nightmare`: Sergey's HP from `2400` to `21600`, multipliers for player damage and projectile speed, attacks at once and clashing pairs, HP rescale when difficulty changes mid-battle), shield absorption, heals and meadow pickups;
  - companion behavior (invulnerable thanks to Sergey's interception, hiding behind his back, throwing tomatoes), crates/barrels, bushes/flag/black-background femboy visuals, boss phase and attack cadence.
- **Codex and Sergey attacks (`test_codex_23_attacks.py`, `test_new_attacks_67.py`, `test_new_drinks_gas.py`, `test_song_script_attacks.py`):**
  - ID sets in the Codex (`CODEX_LIST` = 44, `COMMON_CODEX_IDS` = 32, `ALL_CODEX_IDS`), real card opening via `discover` when an attack is performed;
  - new meme attacks (`67 OKAK`, lasers, corks, orbs, splitting orbs, etc.), gas attacks, Famsul song-script attacks by `SONG_SCRIPT_CUES` (`t` timings).
- **Combat feel (`test_combat_feel.py`):**
  - blink jumps to the cursor (at most `230` px), not where you walk: a quick tap still works, losing input does not fling the player, holding the key fades in a translucent ring;
  - cork ricochets pass near the player; only dash and blink together get you out of the «67» vortex, and two overlapping vortexes hit once;
  - Vlad is called only with `V`, drains `240` HP over his `5` s stun and sends red waves into Sergey; dying cancels the call;
  - no emotes fly on the death and victory screens, no attacks or projectiles remain on the death screen; Sergey can say `кликаешь=лох` in the poke bubble when clicked.
- **Sobriety, reflection, roulette and death (`test_sobriety_and_reflect.py`, `test_reflection_animation_femboy.py`, `test_roulette_rules.py`, `test_death_scenario.py`, `test_retry_audio_and_visual_regressions.py`):**
  - the sobriety scale and its thresholds in `sobriety.py`, the mana surcharge at `s <= 60`, aim spread, projectile reflection (including the `REFLECT_MIN_AGE = 0.5` s age gate and blue-outline disappearance);
  - drink formulas and deal weighting, sins, `Реролл`, `40/40` overflow, carrying `player_drunk`/`famsul_drunk`/`used_sins` between choices of a visit;
  - exact death phases (`corpse`, `vhs`, `disappointed` in `death_timing.py`), `press_retry` firing and white-screen / Re:Zero / salute / music-return timings, plus restart-frame visual regressions.
- **TikTok invasions (`test_tiktok_reaction_skip_and_arena_refresh.py`):**
  - skip buttons, cutting `0.5` s off the skip threshold per reaction click (`TIKTOK_REACTIONS`), one-per-round limit, battle-clock pause and honest arena refresh after closing.
- **Museums, endings and achievements (`test_museums_cinema_cursors.py`, `test_endings_achievements.py`, `test_assets_cursors_sounds.py`, `test_music_menu_intro.py`):**
  - cursor museum (220 slots, 38 empty, refusing to equip empty slots and honest preview-only selection on click), the 48-emote gallery, the 80 `.ogg` sounds museum, cinema and the special sound rules (`homelander` strictly silent!), 17 Sergey stickers and 5 evidence shots;
  - 50 achievements, 8 secrets, 6 endings with any-of-six choice after victory, the gallery, asset paths and menu/intro music.
- **Tutorial, settings, practice and UI (`test_tutorial.py`, `test_tutorial_balance_icon_achievements.py`, `test_tutorial_drunk_vlad_subtitles.py`, `test_settings_practice_menus.py`, `test_ui_refresh.py`, `test_user_regressions.py`):**
  - 19 `STAGES`, advancement by `checks`, protecting the real profile from tutorial rewards, `tutorial_completed` in `settings.json`, the `неуязвим` (invulnerable) plate and the no-damage tutorial Vlad call;
  - settings saving, defaults (40 `DEFAULT_SETTINGS` keys), themes, fonts, scancode key rebinding, the practice menu and UI user regressions.

### About the reference-screenshot generator `tools/capture_screenshots.py` (and what it is not!)

All **34 images `docs/images/01_main_menu.png` … `docs/images/36_story_day3_exit.png`** already live in the repo and are tracked by Git (`git check-ignore docs/images/01_main_menu.png` prints nothing). **The whole gallery was re-shot for v0.1.4**, including the five new Story Day 3 frames (`32`–`36`); the older v0.1.1 re-shoot (`01`, `09`, `10`, `11`, `12`, `14`, `15`, `17`, `18`, `19`, `23`) is superseded. All of them are real game frames, not mockups!

But the script that originally shot those 23 references is in the repo and is fully honest — `tools/capture_screenshots.py`:

```bash
python tools/capture_screenshots.py
python tools/capture_screenshots.py --out docs/images --only main_menu,battle
```

How it works under the hood (exactly per its source):
- it sets `os.environ.setdefault("SDL_VIDEODRIVER", "dummy")` and `SDL_AUDIODRIVER=dummy` **before** importing `pygame` and launching — so it needs **no monitor, no X11/Wayland, no `xvfb-run`, no `scrot`/ImageMagick**;
- it raises a **real `game.app.App`** (`App(..., headless=True, initial_scene="menu", log_boot=False)`) in an isolated `tempfile.TemporaryDirectory` data folder (via `SERGEY_BOSSFIGHT_DATA_DIR` and/or the `data_dir` parameter — **your own saves and `settings.json` are never touched**);
- it runs deterministic game time in steps of `DT = 1.0 / 60.0` (`app.step(DT)`) with RNG seed `SEED = 20261221` (and per-scene deterministic offsets like `SEED + 11`, `SEED + 22`, `SEED + 101`);
- before each shot it stages the exact game state — e.g. on `11_battle_famsul_drop.png` it sets `app.music.song_time = 20.5` via a `pre_draw` callback, on `12_famsul_lyrics.png` it finds a real LRC line in the `2..16` s range and sets `player_drunk = 30.0` (`Трезвость 70%`), on `05_codex_attacks.png` it marks the first 8 moves discovered via the standard `app.profile.discover_attack(...)` (which is why frame `05` honestly shows `8 / 43`, not all `43` and not `0`!);
- textual frames call `clean_ui_fx(app)` first (clearing achievement toasts `app.toasts` and flying particles `app.emote_sys`, so text is never covered); the death and victory screens have no flying emotes anyway — the game removes them itself;
- it draws the real canvas `app.draw(app.canvas)` and saves exactly that (`pygame.image.save(app.canvas, str(path))`) as PNG `1280×720` — with no “screenshot saved” plates (`app._shot_notice = ""`).

**Do not confuse the paths:**
- `docs/images/*.png` — reference documentation shots from the repo folder (the script's `--out` default);
- ordinary player shots on **`F12`** (or the `screenshot` command) in a running game go to **`<data_dir>/screenshots/`** (`game/core/screenshots.py` → `get_screenshots_dir` → `<data dir>/screenshots`). These are different directories, and F12 never writes into `docs/images/`.

---

<a id="sec-logs"></a>
## 📊 Colored startup logs, ANSI, honest GPU probe and context tags

### Launch and output streams

- Logging lives in **`game/core/logger.py`** (`ColorLogger`), configured via `configure_logger(color=..., log_file=..., min_level=..., stream=...)` and fetched everywhere via `get_logger()`.
- The game writes to `sys.stdout` (by default). Events carry levels and tags, and `App._emit_debug(msg, tag=..., level="info", ...)` additionally appends the triple `(HH:MM:SS, tag, text)` to the in-memory `app.debug_events` list.
- In `main.py`, `configure_logger(color=color_pref)` runs **before** importing `pygame` and creating `App`. With `App(..., log_boot=True)` a large startup summary is printed (inside a frame of double-line characters `═` / `=` depending on whether the stream's encoding supports UTF-8!).

### What is really printed at startup (a real live-run log)

Below are the **real 27 lines** obtained with `python main.py --smoke-seconds 1.5 --no-color` with `SERGEY_BOSSFIGHT_DATA_DIR` pointed at a temporary folder and `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy` (which is why the video/GPU lines honestly say `dummy`, and the data folder is `/tmp/bootrun1_HioD`, this smoke run's temp directory):

```text
pygame-ce 2.5.9 (SDL 2.32.10, Python 3.11.2)
Hello from the pygame community. https://www.pygame.org/contribute.html
════ Сергей Боссфайт v0.1.0 • Старт игры ═════════════════════════════════════════
[22:27:01.406] [BOOT   ] Сергей Боссфайт v0.1.0 запускается! Добро пожаловать в босс-раш, димас ботяра.
[22:27:01.406] [OS] ОС:                         Linux 6.1.158+
[22:27:01.406] [DISTRO] Дистрибутив Linux:          Debian GNU/Linux 12 (bookworm) [ID=debian, версия=12]
[22:27:01.406] [KERNEL] Ядро / сессия:              ядро 6.1.158+
[22:27:01.406] [ARCH] Архитектура / машина:       x86_64 (64-бит), хост e2b.local
[22:27:01.406] [CPU] Процессор (CPU):            Intel(R) Xeon(R) Processor @ 2.60GHz
[22:27:01.406] [CPU] Ядра и частота:             1 физ. ядер / 2 потоков • load avg: 0.56, 0.16, 0.08
[22:27:01.406] [GPU] Видеокарта (GPU):           не определена в системе (headless SDL-драйвер: dummy)
[22:27:01.406] [VIDEO] Видеовывод SDL / окно:      SDL драйвер: dummy; окно 1280x720 (windowed, холст 1280x720), 32 бит, рабочий стол 1024x768
[22:27:01.406] [RAM] Оперативная память (ОЗУ):   3.85 ГиБ (4.1 ГБ) всего; доступно сейчас 3.13 ГиБ; занято ~736 МиБ
[22:27:01.406] [MEM] Память процесса:            сейчас использует сама игра (RSS): 111 МиБ
[22:27:01.406] [ENGINE] Платформа игры:             Python 3.11.2, pygame-ce 2.5.9 (SDL 2.32.10), numpy 2.4.6
[22:27:01.406] [AUDIO] Звук (mixer SDL):           44100 Гц, -16-бит, стерео
[22:27:01.406] [CONF] Настройки запуска:          сложность Честный «67», тема bar, шрифт pixeloid, лимит FPS 60, динамич. заголовок окна вкл
[22:27:01.406] [SAVE] Прогресс профиля:           боёв начато: 0, побед Аня/Фам Суль: 0/0, смертей: 0; Кодекс: 0/42, ачивки: 0/50, концовки: 0/6
[22:27:01.406] [PATH] Папка данных / сейвов:      /tmp/bootrun1_HioD
[22:27:01.406] [PATH] Файл настроек:              /tmp/bootrun1_HioD/settings.json
[22:27:01.406] [DEBUG  ] Каталог запуска: /home/user/sergey-bossfight; PID 3326; опрос железа занял 0.5 мс
[22:27:01.406] [HOTKEY ] Подсказка: ` / Ё — внутриигровая консоль (Tab автодополнение, Ctrl+R поиск по истории, help <команда> справка); F12 — скриншот.
══════════════════════════════════════════════════════════════════════════════════
[22:27:01.414] [MENU   ] Открыт экран: Главное меню
[22:27:01.414] [BOOT   ] Инициализация игры завершена за 1.21 с. Заголовок окна: «Сергей Боссфайт v0.1.0 — Главное меню»
[22:27:02.492] [SMOKE  ] Smoke-прогон завершён успешно (1.52 с игрового времени).
[22:27:02.492] [QUIT   ] Профиль и настройки сохранены на диск. Завершение работы игры.

Reading this example shows how the lines are built:
- Lines like `[OS]`, `[CPU]`, `[GPU]`, `[PATH]` come from **`log.kv(key, value, tag=...)`**: the tag prints as `f"[{tag}]"` **without** trailing-space padding, and after the colon a fixed number of spaces aligns the value column (`pad = max(2, width - len(k) + 2)` with the default `width=26`). Inside the boot header many `kv` label keys are baked wider (`ОС:                         ...`), which keeps the values in one straight column.
- Lines via **`log.emit` / `log.info` / `log.debug` / `log.ok`** (e.g. `[BOOT   ]`, `[MENU   ]`, `[DEBUG  ]`, `[HOTKEY ]`) format the tag as `tag_str = str(tag)[:tag_width]` and `f"[{tag_str:<{tag_width}}]"` — i.e. they truncate long tags to `7` chars and right-pad short ones with spaces to `tag_width = 7` (`tag_width` in the constructor is floored by `max(4, int(tag_width))`).
- The time at the line start is the process local time with milliseconds: `[HH:MM:SS.mmm]` (`time.strftime("%H:%M:%S")` plus 3 millisecond digits from `int(time.time()*1000) % 1000`). With `timestamps=False`, the time block is not drawn in console lines.

### Which colors and when (ANSI, `NO_COLOR`, `FORCE_COLOR`, `CLICOLOR_FORCE`)

`ColorLogger` uses pure 16-color ANSI SGR codes (`game.core.logger.Colors`):

| Name in `Colors` | Escape sequence | Where it is used in logs |
|---|---|---|
| `RESET` | `\x1b[0m` | color reset at the end of a colored fragment (`_paint` wraps a fragment as `{ansi}{text}{RESET}` — the reset code goes only around the painted fragment, not once for the whole line!) |
| `BOLD` | `\x1b[1m` | available in `Colors` (used in styling) |
| `DIM` | `\x1b[2m` | available in `Colors` |
| `GRAY` | `\x1b[90m` | grey timestamp brackets `[HH:MM:SS.mmm]` and the `debug` level (tag and text `GRAY` in `LEVEL_STYLE`) |
| `BRIGHT_CYAN` | `\x1b[96m` | tag color in `kv(...)` (default) and the `settings`, `intro`, `tutorial`, `PRACT` tags |
| `CYAN` | `\x1b[36m` | the `key:` part in `kv(...)` (`key_color=Colors.CYAN`) and the fallback `SCENE` tag color |
| `BRIGHT_BLUE` | `\x1b[94m` | the default `INFO` tag color of the `info` level (when no `tag_color` is given from outside — while `App` context transitions pass their own `tag_color` from the table below!) |
| `BRIGHT_GREEN` | `\x1b[92m` | the `ok` level (green `OK` tag), `retry` and `victory` (tag and text) |
| `BRIGHT_YELLOW` | `\x1b[93m` | the `warning` level (`WARN` tag and text yellow), `battle` tag, `pause` (tag and text) |
| `BRIGHT_RED` | `\x1b[91m` | the `error` level (`ERROR` tag and text red), `death` (tag and text) |
| `BRIGHT_MAGENTA` | `\x1b[95m` | `menu`, `museum`, `cinema`, `endings`, `roulette` (`BAR`), `tiktok`, `video` — their tag colors |

`LEVEL_STYLE` defines 5 levels and their priorities in `LEVEL_PRIORITY`:
- `debug` — priority `10` (default tag `DEBUG`, tag and text grey `GRAY`);
- `info` — priority `20` (default tag `INFO`, tag `BRIGHT_BLUE`; note the `log.info(msg, tag=...)` wrapper passes `Colors.BRIGHT_WHITE` as the text color by default — even though `LEVEL_STYLE`'s own text color is empty, the wrapper supplies bright white, as the live test below shows!);
- `ok` — priority `20` (default tag `OK`, tag `BRIGHT_GREEN`, text not repainted: in the test below there is no text-color code between tag and text!);
- `warning` (`warn` — synonym) — priority `30` (default tag `WARN`, tag and text `BRIGHT_YELLOW`);
- `error` — priority `40` (default tag `ERROR`, tag and text `BRIGHT_RED`).

The `min_level` parameter (default `"debug"` in `ColorLogger.__init__`, changeable via `configure_logger(min_level=...)`; only `LEVEL_STYLE` keys are accepted, otherwise it falls back to `"debug"`) drops lower-priority messages: with `min_level="warning"` (priority 30), `debug` (10), `info` (20) and `ok` (20) messages are output nowhere.

**The exact `colors_enabled()` priority order** (method code, not a guess):

1. **An explicit `_color_pref` beats every environment variable:**
   - `_color_pref is True` (e.g. `python main.py --force-color` or `configure_logger(color=True)` / `logger.set_color(True)`) → colors are **always on**, even if `NO_COLOR` is set and the stream is not a terminal;
   - `_color_pref is False` (`--no-color` or `configure_logger(color=False)` / `logger.set_color(False)`) → colors are **always off**, even with `FORCE_COLOR` and even in a real TTY;
   - note: if both `--no-color` and `--force-color` are passed, `main.py` passes `False` to `configure_logger` (`--no-color` wins).
2. **`NO_COLOR` (the no-color.org standard):** checked as `os.environ.get("NO_COLOR", "") != ""` — disables colors for **any non-empty** value (`NO_COLOR=0` also disables colors! An important difference from `_truthy_env` below!).
3. **`FORCE_COLOR` or `CLICOLOR_FORCE`:** checked via `_truthy_env(name)` — they trigger when the variable is set and its stripped value is not in the off-list `("", "0", "false", "False", "no")` (so `FORCE_COLOR=0` or `FORCE_COLOR=false` do NOT enable colors, while `FORCE_COLOR=1` or `FORCE_COLOR=2` do!).
4. **Automatic by stream:** `stream.isatty()` is checked. The code expression is `bool(isatty and term.lower() != "dumb") or (bool(isatty) and not term)` — in effect it is True when `isatty` holds and `TERM` is either unset/empty or not `"dumb"` (lowercase). On a plain redirect to a file (`python main.py > run.log`) or pipe (`python main.py | cat`), `isatty()` is False → output goes out in plain letters without ANSI.
- The result of steps 2–4 is cached under the key `(id(self.stream), no_color, force)` until the stream or those flags change.

**Windows, encodings and crash protection:**
- On Windows (`sys.platform == "win32"`), when the stream is a console (`is_tty` or `_color_pref is not False`), `enable_windows_ansi()` via `ctypes` (WinAPI `GetStdHandle` / `GetConsoleMode` / `SetConsoleMode` with the `ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004` flag) enables ANSI interpretation in Windows Terminal, PowerShell or `cmd`, and tries to switch the console output code page to UTF-8 (`SetConsoleOutputCP(65001)`). On Linux/macOS this function immediately and safely returns `False` and does nothing.
- If the stream encoding is not `utf-8` and the stream has `reconfigure`, TTY (or Windows) streams get `reconfigure(encoding="utf-8", errors="replace")`. If a write somehow raises `UnicodeEncodeError`, `ColorLogger` retries by encoding the line into the stream encoding with `errors="replace"`. On `BrokenPipeError` (`... | head`!), a closed pytest stream or any other output error it sets `_broken = True` (and stops trying to write to the broken stream — the game keeps running!).
- `rule(title)` dividers are drawn with `"═"` when the stream supports UTF-8 and the character encodes in its encoding, otherwise they fall back to plain `"="`. Example start line: `════ Сергей Боссфайт v0.1.0 • Старт игры ═════════════════════════════════════════`.

### The `log_file` file — always clean UTF-8 text with a date and no ANSI

Pass `log_file` via `configure_logger(log_file="...")`, the `ColorLogger(log_file=...)` constructor, or later via `logger.set_log_file(path)` (`None` disables file logging).

How it works in `set_log_file` and `_write_raw`:
- the file receives a line built **only from `plain_text`** — text with no colors at all, passed once more through `strip_ansi(plain_text)` (the regex `r"\x1b\[[0-?]*[ -/]*[@-~]"` scrubbing any ANSI sequences!);
- the file is opened for appending (`open(..., "a", encoding="utf-8")`); parent folders are created on first use (`mkdir(parents=True, exist_ok=True)`);
- **each file line is prefixed with the date plus a space** (`stamp = time.strftime("%Y-%m-%d ") if self.timestamps else ""`, e.g. `2026-12-22 `), followed by the usual `[HH:MM:SS.mmm]` time and tag. So with `timestamps` on, each file line looks like `YYYY-MM-DD [HH:MM:SS.mmm] [TAG    ] text` (whereas the console shows only the time instead of the date!);
- if the file cannot be written (`OSError` — no permissions, disk full, etc.), the logger simply sets `self._file_path = None` (stops writing to that file but **does not crash** and keeps writing to the terminal!).

We verified this on a live `ColorLogger` outputting simultaneously to a colored buffer `stream` and to `log_file="/tmp/logfile_check2.txt"`. Real data:
- in the `stream` (`repr` of the line): `'\x1b[90m[04:44:07.086]\x1b[0m \x1b[94m[CHECK  ]\x1b[0m \x1b[97mТестовая строка в терминал\x1b[0m\n'` (grey time, bright-blue `CHECK` tag, bright-white text — colors present!);
- in the file `/tmp/logfile_check2.txt` exactly two lines, **not a single `\x1b` character**:
```text
2026-12-22 [04:44:07.086] [CHECK  ] Тестовая строка в терминал
2026-12-22 [04:44:07.086] [OK     ] Всё хорошо
```

### Honest GPU fallback — what you see on real hardware and under `dummy`

Hardware detection lives in **`game/core/sysinfo.py`** (the `collect_system_info(app)` function).

Under `SDL_VIDEODRIVER=dummy` (our log above, the `[GPU]` and `[VIDEO]` lines) the game **does not invent a graphics-card model**:
- the boot-log `[GPU]` line prints exactly `Видеокарта (GPU): не определена в системе (headless SDL-драйвер: dummy)` (when the GPU cannot be obtained on the machine, it explains why instead of substituting a fabricated NVIDIA/AMD name!);
- next to it `[VIDEO]` states the real SDL/window state: `SDL драйвер: dummy; окно 1280x720 (windowed, холст 1280x720), 32 бит, рабочий стол 1024x768` — all these window, canvas and “desktop” numbers come straight from `pygame.display` at log time, so on your computer they will be your real screen resolutions and window mode, and the SDL driver will be the real one (e.g. `x11`, `wayland`, `windows` or `dummy`).
- The `sysinfo` console command uses the same `collect_system_info` base and prints the `GPU: ... | SDL video: ...` line via `gpu_summary_text(gpu)` (the same honest GPU summary) and `SDL video: ...` (the real `sdl_video_driver`), and in the OS line prints `OS: {os_label}` without a `[...]` suffix when `session_type` is an empty string (as in the headless dummy environment, where it is empty!). In the startup log (`[KERNEL]`) an empty session type simply prints `ядро 6.1.158+` with no empty-type brackets.

### Context transition tags: where `kind`, `tag` and `log_label` come from

The **`game/core/context.py`** module turns the current scene (or an overlay on top of it) into a dict of 4 fields:
- **`kind`** — the logical situation type (used to pick the log tag/color and for grouping);
- **`label`** — the short part of the **window-title** string (without the version prefix — `build_window_title` adds it; a battle `label` differs from `log_label`! For example, a drop's `label` uses the short name like `Дроп №1 «Пьём до смерти»` with no dash, while `log_label` contains the full drop title with a dash `Дроп №1 — «Пьём до смерти»`);
- **`log_label`** — a fuller, human-readable description of the current place for the terminal transition log (no game version, tags like `Практика дропов «...» в режиме «...»`, etc.);
- **`key`** — a stable context tuple that **contains no per-second timers or HP**, so the log is written **only on a real context change**, not on every timer tick!

In `App.refresh_window_context` the condition `ctx["key"] != self._last_context_key` is checked (and the one-shot `_suppress_context_log_once` flag is not set):
- if this is the very first fixed context (`_last_context_key is None` / `prev_key is None`), the message is **`Открыт экран: {ctx['log_label']}`** (which is why the first boot line reads `[MENU   ] Открыт экран: Главное меню`!);
- on later `key` changes the message is **`Переход: {prev_log_label} → {ctx['log_label']}`**, where `prev_log_label` is the stored previous `log_label` (not `label`!).
- Tag and colors come from the `style_map` in `app.py` by the value `k = ctx["kind"]` (written at `level="info"` via `_emit_debug`, so no `debug` filter drops it when `min_level <= 20`).

| `kind` from `describe_context(app)` | log `tag` (after width-7 formatting) | Tag color (`tag_color`) | `text_color` of the message |
|---|---|---|---|
| `menu` | `MENU` (`[MENU ]`) | `Colors.BRIGHT_MAGENTA` (`\x1b[95m`) | no separate text color (`text_color=""` in the call) |
| `museum` | `MENU` (`[MENU ]`) | `Colors.BRIGHT_MAGENTA` | no separate text color — museums share the same `MENU` tag as the menu! |
| `cinema` | `MENU` (`[MENU ]`) | `Colors.BRIGHT_MAGENTA` | no separate text color |
| `overlay` | `MENU` (`[MENU ]`) | `Colors.BRIGHT_CYAN` (`\x1b[96m`) | no separate text color |
| `settings` | `SETT` (`[SETT ]`) | `Colors.BRIGHT_CYAN` | no separate text color |
| `intro` | `INTRO` (`[INTRO ]`) | `Colors.BRIGHT_CYAN` | no separate text color |
| `tutorial` | `TUTOR` (`[TUTOR ]`) | `Colors.BRIGHT_CYAN` | no separate text color |
| `practice` | `PRACT` (`[PRACT ]`) | `Colors.BRIGHT_CYAN` | no separate text color |
| `endings` | `END` (`[END ]`) | `Colors.BRIGHT_MAGENTA` | no separate text color |
| `battle` | `BATTLE` (`[BATTLE ]`) | `Colors.BRIGHT_YELLOW` (`\x1b[93m`) | `Colors.BRIGHT_WHITE` (`\x1b[97m`) |
| `pause` | `PAUSE` (`[PAUSE ]`) | `Colors.BRIGHT_YELLOW` | `Colors.BRIGHT_YELLOW` (tag and text both bright yellow!) |
| `roulette` | **`BAR`** (`[BAR ]`) — not “ROULETTE”! | `Colors.BRIGHT_MAGENTA` | `Colors.BRIGHT_WHITE` |
| `tiktok` | `TIKTOK` (`[TIKTOK ]`) | `Colors.BRIGHT_MAGENTA` | `Colors.BRIGHT_WHITE` |
| `death` | `DEATH` (`[DEATH ]`) | `Colors.BRIGHT_RED` (`\x1b[91m`) | `Colors.BRIGHT_RED` (tag and text both red) |
| `retry` | **`RE:ZERO`** (`[RE:ZERO]` — exactly 7 chars, fits `tag_width=7` whole!) | `Colors.BRIGHT_GREEN` (`\x1b[92m`) | `Colors.BRIGHT_GREEN` |
| `victory` | `WIN` (`[WIN ]`) | `Colors.BRIGHT_GREEN` | `Colors.BRIGHT_GREEN` |
| `video` | `VIDEO` (`[VIDEO ]`) | `Colors.BRIGHT_MAGENTA` | `Colors.BRIGHT_WHITE` |
| any other `kind` (e.g. `other` — the fallback in `style_map.get(k, ...)`) | `SCENE` (`[SCENE ]`) | `Colors.CYAN` (`\x1b[36m`) | no separate text color |

Verified live lines from a real `App` log (captured while walking the startup screens):
```text
[04:48:20.739] [MENU   ] Открыт экран: Главное меню
[04:48:20.740] [SETT   ] Переход: Главное меню → Настройки — вкладка «Звук»
[04:48:20.740] [MENU   ] Переход: Настройки — вкладка «Звук» → Главное меню
[04:48:20.741] [INTRO  ] Переход: Главное меню → Интро с выбором ответа перед боем «Сергей + Аня»
[04:48:21.015] [BATTLE ] Переход: Интро с выбором ответа перед боем «Сергей + Аня» → Бой «Сергей + Аня» (Огород Сергея)
[04:48:21.036] [BATTLE ] Переход: Бой «Сергей + Аня» (Огород Сергея) → Бой «Сергей + Фам Суль» (Бар «Пандемониум»)
[04:48:21.041] [BAR    ] Переход: Бой «Сергей + Фам Суль» (Бар «Пандемониум») → Шот-рулетка Богини Пандемониума в бою «Сергей + Фам Суль»
[04:48:21.068] [RE:ZERO] Переход: Экран смерти в бою «Сергей + Фам Суль»: разочарованный Сергей и его фраза → Повторная попытка / Re:Zero в бою «Сергей + Фам Суль»
[04:48:21.108] [WIN    ] Переход: Бой «Сергей + Аня» (Огород Сергея) → Победа над Сергеем в режиме «Сергей + Аня»
```
(In the example above we spliced lines from our live run — the times `04:48:20.739`–`04:48:21.108` are real logger output; `[RE:ZERO]` tags print with no padding space because the string `RE:ZERO` is exactly 7 chars!)

A useful nuance about an ending's `log_label` (`app.py` / `context.py`): the ending's own name `etitle` already contains guillemets `«Концовка №3 — «...»»`, and the `log_label` template wraps `etitle` in another pair of guillemets `Просмотр концовки «{etitle}»` — so real output gets a doubled closing pair, e.g.: `Переход: Экран выбора одной из 6 концовок после победы → Просмотр концовки «Концовка №3 — «Закрытие бара Пандемониум»»` (verified in our live log above — we are not embarrassed by the literal code output!). And other game events have their own tags besides the transition table — e.g. achievements are written with tag `[ACH    ]` (`Открыто достижение: «...»`), boss phase transitions with `[BOSS   ]` (`Сергей переходит в фазу ...`), and console commands write a `[Консоль] <command text>` line with the `CONSOLE` tag.

The priority order for describing the context in `describe_context(app)` is top-down:
1. **An active video player on top of everything (`app.video_overlay` open and not closed)** → `kind = "video"`, `label = "Видео: {vt}"` (where `vt` is the video title from `VIDEO_TITLES`, e.g. `Вставка №5 — чат улетает в космос`), `log_label = "Видеоплеер: просмотр «{vt}» ({vid})"` (note: `log_label` carries the `vid` key itself in brackets — `"5"` or `"vlad_z"`!).
2. **A non-empty scene stack over the battle pause (`app.scene_stack`)** → the last stack scene is taken; `ctx["kind"]` equals its `kind` if it is `settings` or `practice` (otherwise `kind = "overlay"`!), the `label` gets the suffix ` • пауза боя` (`f"{loc} • пауза боя"`), and `log_label` gets ` (открыто поверх паузы боя)`. This is exactly where the live title `Сергей Боссфайт v0.1.0 — Настройки • Управление • пауза боя` comes from when settings are opened from the battle pause!
3. **The base active scene** (battle, tutorial, menu, intro, settings, museums, endings, etc.). For museums and other `BaseScene`s, `label` takes their `title` attribute (trimmed by `clean_text(..., 74)`) plus the `_pager_suffix` page suffix (if the screen has pages), while `log_label` matches the title (exceptions with special `log_label`s are concrete endings and the ending-choice screen).

---

<a id="sec-title"></a>
## 🪟 Dynamic window title (and manual override)

The base window name lives in the `WINDOW_TITLE_BASE` constant (imported into `game/core/context.py` from `game/core/config.py`) — the string **`Сергей Боссфайт v0.1.0`**.

### The string-building formula in `build_window_title(app, ctx)` and `clean_text`

At the end of `game/core/context.py` stands all the title logic (let us state its formula in words, verbatim):

1. **`app.window_title_override` is checked first** (an `App` attribute):
   - if an override is set (non-empty string): `base_label = clean_text(override, 70)` and the string is built as **`{base_label} — {WINDOW_TITLE_BASE}`** — i.e. **your text stands LEFT of the dash, and the game name with version stands RIGHT of the dash** (reverse order from the usual form!).
   - if no override is set (`None` or empty): the string is built as **`{WINDOW_TITLE_BASE} — {clean_text(info['label'], 96)}`** — first `Сергей Боссфайт v0.1.0`, then an em dash `—` (U+2014 with spaces around it) and the current-context label `ctx['label']`.
2. **Open-console suffix:** if `app.console` exists and `app.console.is_open == True`, exactly **` [Консоль]`** is appended to the resulting string (`title = f"{title} [Консоль]"`).
3. **Final `clean_text(text, max_len)` cleanup** (the last line `return clean_text(title, 118)`):
   - it collapses any repeated spaces, tabs and newlines into a single space (`" ".join(str(text or "").split())`);
   - if the string is longer than `max_len`, it takes the head `s[: max(1, max_len - 1)].rstrip(" ,;:-")` (stripping a dangling comma, space, semicolon, colon or hyphen at the cut) and appends **one ellipsis character `…`** (not three dots `...`), returning a string no longer than `max_len`.

Length limits at the different steps of the chain (which is why you should not memorize one number!):
- when you type the `title ...` console command, `_cmd_title` first hard-truncates the typed text to **`90`** characters (`clean[:90]`, a plain slice with no ellipsis);
- then `build_window_title` runs it through `clean_text(override, 70)` — softly squeezing it to **`70`** characters with a possible `…`;
- the `info['label']` part in `context.py` already passes its own local limits (`clean_text` with limits `78`–`100` depending on the scene, plus a general `clean_text(label, 88/92/96)`), and in `build_window_title` it is cut to `96`;
- the whole final string is limited to **`118`** characters with a trailing `…` (`clean_text(title, 118)`).

### Table of 20 real window titles (read live from `pygame.display.get_caption()`)

Below there is not a single hand-rewritten value: these strings were read from the real `pygame.display.get_caption()[0]` after `app.step` and `app.refresh_window_context(force=True)` steps in our live `App` run (no override, `dynamic_window_title=True`):

| Condition (in a real running `App` with `dynamic_window_title = True` and no override) | Actual `pygame.display.get_caption()[0]` value |
|---|---|
| Main menu | `Сергей Боссфайт v0.1.0 — Главное меню` |
| Settings opened from the menu (the default `Звук` tab on first open; the selected `tab` is reflected in the `Настройки • {tab}` string) | `Сергей Боссфайт v0.1.0 — Настройки • Звук` |
| Intro before the «Сергей + Аня» battle (`app.start_story('anya')`) | `Сергей Боссфайт v0.1.0 — Интро перед боем • Сергей + Аня` |
| «Сергей + Аня» battle at second `2`, boss knocked to `50%` HP (phase 2, `frac` in (0.33, 0.66]) | `Сергей Боссфайт v0.1.0 — Бой: Сергей + Аня • Огород Сергея • Фаза 2 • 00:02` |
| «Сергей + Фам Суль» battle at `song_time = 18.5` s — Drop #1 is playing (`17.30–31.66` s)! Note: the window title reads `Дроп №1 «Пьём до смерти»` (no dash — the short `short_drop`), place `Бар «Пандемониум»`, and `mmss` shows `00:18` with two minute digits! | `Сергей Боссфайт v0.1.0 — Бой: Сергей + Фам Суль • Дроп №1 «Пьём до смерти» • Бар «Пандемониум» • 00:18` |
| «Сергей + Фам Суль» battle at `song_time = 50.0` s — outside a drop window (phase 1) | `Сергей Боссфайт v0.1.0 — Бой: Сергей + Фам Суль • Бар «Пандемониум» • Фаза 1 • 00:50` |
| Shot Roulette overlay open in a Famsul battle | `Сергей Боссфайт v0.1.0 — Шот-рулетка Богини Пандемониума • Сергей + Фам Суль` |
| A TikTok invasion is playing (this run happened to roll `homelander` titled «Смех Хоумлендера»; the window title uses the shortened `short_part` — `ТикТок-вторжение • Смех Хоумлендера • ...`) | `Сергей Боссфайт v0.1.0 — ТикТок-вторжение • Смех Хоумлендера • Сергей + Фам Суль` |
| Settings opened OVER the battle pause (non-empty `scene_stack` — hence the ` • пауза боя` tail) | `Сергей Боссфайт v0.1.0 — Настройки • Управление • пауза боя` |
| Back to the Famsul battle after closing the pause stack | `Сергей Боссфайт v0.1.0 — Бой: Сергей + Фам Суль • Бар «Пандемониум» • Фаза 1 • 00:50` |
| In-game console open in battle (`console.is_open == True` → suffix **` [Консоль]`** on the right) | `Сергей Боссфайт v0.1.0 — Бой: Сергей + Фам Суль • Бар «Пандемониум» • Фаза 1 • 00:50 [Консоль]` |
| Player death, `corpse` phase (`death_t` under `1.0` s — short label `Лежит тушка (не встал)`) | `Сергей Боссфайт v0.1.0 — Смерть • Лежит тушка (не встал) • Сергей + Фам Суль` |
| Player death, `vhs` phase (`1.0–3.5` s — the window reads `Помехи VHS`) | `Сергей Боссфайт v0.1.0 — Смерть • Помехи VHS • Сергей + Фам Суль` |
| Player death, `disappointed` phase (`>= 3.5` s — label `Разочарованный Сергей`) | `Сергей Боссфайт v0.1.0 — Смерть • Разочарованный Сергей • Сергей + Фам Суль` |
| Life restart after pressing Retry (`state == 'retry'`, `Возрождение (Re:Zero)`) | `Сергей Боссфайт v0.1.0 — Возрождение (Re:Zero) • Сергей + Фам Суль` |
| Victory over the boss (`state == 'victory'`) | `Сергей Боссфайт v0.1.0 — Победа! • Сергей повержен (Сергей + Аня)` |
| The one-of-6-endings choice scene (`EndingChoiceScene`) | `Сергей Боссфайт v0.1.0 — Выбор концовки` |
| A concrete ending screen (`EndingScene` for `ending_bar` — the full `entry['title']` `Концовка №3 — «...»` in the title!) | `Сергей Боссфайт v0.1.0 — Концовка №3 — «Закрытие бара Пандемониум»` |
| Video player open over the main menu with clip `id='5'` | `Сергей Боссфайт v0.1.0 — Видео: Вставка №5 — чат улетает в космос` |
| Drop-practice menu (`PracticeDropsScene`; the window title contains `Практика дропов DEMON'S-SHOT`) | `Сергей Боссфайт v0.1.0 — Практика дропов DEMON'S-SHOT` |

Notice how the code and the live titles line up in detail:
- `mmss(seconds)` in `context.py` writes time as **`MM:SS` with two minute digits and two second digits** (`s = max(0, int(seconds)); return f"{s // 60:02d}:{s % 60:02d}"`) — which is why battle titles read `00:18` or `00:50`, not `0:18`!
- The battle place in the string depends on `mode`: in `context.py`, `_arena_place(mode)` yields `Огород Сергея` for Anya mode (`Сергей + Аня` in `_mode_label`) and `Бар «Пандемониум»` for Famsul (`Сергей + Фам Суль` in `_mode_label`). The window title writes `Бой: Сергей + Фам Суль • Бар «Пандемониум»` — although in the actual battle, as frames `11`, `12` and `18` show, the graphic map is drawn on this same grassy meadow arena with crates and trees (`_draw_arena`/`draw_bg` of the battle). These are exactly the context strings, not visual rooms!
- The tutorial title shows the current stage (`Обучение: этап 1/19 — Передвижение` — verified in `/tmp/titles_out.txt`!), and a settings `label` carries clarifications for open modes (`Выбор сложности` with an open `difficulty_overlay`, `Нажмите клавишу` while listening for a rebind, etc.).
- For museums and paged sections, `label` comes from the scene's `title` attribute (not the big canvas header — e.g. the achievements screen is built with `title="Достижения — 50 штук"` while the canvas shows just `Достижения`; Vlad's museum has `title="Музей Влада — легенда z.mp4"`). So the window title of museums and sections contains the scene's `title` plus the page indicator (`Стр. K / N` from `_pager_suffix`, when the scene has pages — otherwise none).

### The `dynamic_window_title = False` setting — what it does and does not do

In `App.refresh_window_context` stands the condition:

```python
if override or dynamic_on or not self._current_window_title:
    title = build_window_title(self, ctx)
else:
    title = self._current_window_title
```

Three code facts follow from it:
1. With `dynamic_window_title` on (`True` — the standard in `DEFAULT_SETTINGS`), the title is recomputed on every `refresh_window_context` and updated via `pygame.display.set_caption(title)` **only when the string actually changes** (no redundant SDL calls!).
2. With `dynamic_window_title` off (`set dynamic_window_title off` in the console or `dynamic_window_title=False` in settings) and no `override`, **the title string freezes** at the last `self._current_window_title` value and stops following battle/drop/phase changes!
   In our live test with dynamic title disabled and a menu→battle start: with dynamic_window_title=False starting menu->battle: caption stays 'Сергей Боссфайт v0.1.0 — Главное меню' (after: 'Сергей Боссфайт v0.1.0 — Главное меню').
   Meanwhile the **context `ctx` and transition logging** inside `refresh_window_context` keep working by `ctx["key"]` — i.e. the terminal still gets `Переход: ... → ...` lines even though the window keeps the old text! And if you then open the console and run `title reset` or clear the override — keep in mind the title stops auto-updating only while `dynamic_window_title` stays off (but while an `override` is set, the `if override` condition rewrites the title!).
3. A manual override **overrides the freeze**: even with `dynamic_window_title=False`, while `window_title_override` is non-empty the condition `override or dynamic_on` is true and `build_window_title` sets your manual text `Your text — Сергей Боссфайт v0.1.0` (+ ` [Консоль]` if the console is open).

### The `title` command and the Python-API `set_window_title_override`

In the console (`sec-c-cmds`) the **`title`** command works (synonym **`заголовок`**):
- `title` (no arguments) — shows the current window title `pygame.display.get_caption()[0]` in the console and marks the mode: `автоматический` (automatic, if `dynamic_window_title=True` and the override is empty) or `ручной/зафиксированный` (manual/fixed);
- `title Привет, мир!` — sets the manual text `app.window_title_override` (collapsing spaces and truncating in `_cmd_title` to `90` chars) and immediately calls `refresh_window_context(force=True)`. In our live test we got exactly:
  `'Привет, мир! — Сергей Боссфайт v0.1.0'`;
- `title reset` (the words **`auto`**, **`сброс`** and **`авто`** also work — the check is `val.lower() in ('reset', 'auto', 'сброс', 'авто')`!) — sets `window_title_override = None`, refreshes the title and prints `[OK] Ручной заголовок сброшен — снова работает динамический заголовок окна.` After `title reset` in our run the window was back to `'Сергей Боссфайт v0.1.0 — Главное меню'`.
- From the Python API the same effect is done by `app.set_window_title_override(text)` (if `text` is empty or `None` after `.strip()`, it resets `window_title_override = None`).

---

<a id="sec-layout"></a>
## 📁 Saves, data folders and repository structure

### Where the game writes files on different OSes (`data_dir` vs `config_dir` — they are DIFFERENT!)

The game separates two folders: the **data folder** (`get_data_dir()` — profile, console history, screenshots) and the **config folder** (`get_config_dir()` — `settings.json` is read from there by default!). Both functions live in `game/core/config.py`:

| Platform | `data_dir` (`get_data_dir()`) | `config_dir` (`get_config_dir()`) |
|---|---|---|
| **Linux** (other OSes) | `$XDG_DATA_HOME/sergey-bossfight` or `~/.local/share/sergey-bossfight` | `$XDG_CONFIG_HOME/sergey-bossfight` or `~/.config/sergey-bossfight` |
| **Windows** (`sys.platform.startswith("win")`) | `%LOCALAPPDATA%\SergeyBossfight` (fallback — `%APPDATA%`) | `%APPDATA%\SergeyBossfight` |
| **macOS** (`darwin`) | `~/Library/Application Support/SergeyBossfight` | **the very same folder** `~/Library/Application Support/SergeyBossfight` |

Both functions equally respect the environment variable **`SERGEY_BOSSFIGHT_DATA_DIR`**: if it is set to a non-empty string, both folders point to it (with `expanduser()` — `~` expands!). Both create the folder via `mkdir(parents=True, exist_ok=True)` on access.

**How `App` chooses paths (an important subtlety, verified per `app.py:67–85` and `settings.py`):**
- If `App(data_dir=...)` is passed **explicitly** (e.g. tests and the capture script): `self.data_dir` becomes that path, the `SERGEY_BOSSFIGHT_DATA_DIR` environment variable is set as well, and settings are created as `SettingsManager(path=self.data_dir / "settings.json")` — i.e. `settings.json` lies **in the data folder** next to the profile! (`profile.json` is always built as `self.data_dir / "profile.json"`!)
- If `data_dir` is **not passed** (`App()` from `python main.py`): `self.data_dir = get_data_dir()` (profile, console history and screenshots go there!), and `SettingsManager(path=None)` takes **`get_config_dir() / "settings.json"`** by default. Migration works meanwhile: if the settings file does not yet exist in the config folder but an old `settings.json` lies in the data folder, it is copied there via `shutil.copy2` (copy errors are silently ignored — defaults remain).
- Result for ordinary play without the environment variable on Linux: `profile.json`, `console_history.txt` and `screenshots/` — in `~/.local/share/sergey-bossfight/`, and `settings.json` — in `~/.config/sergey-bossfight/`! On Windows — profile in `%LOCALAPPDATA%\SergeyBossfight`, settings in `%APPDATA%\SergeyBossfight`. On macOS both folders coincide.

**Player screenshots (`F12` / `screenshot` command):** always in **`<data_dir>/screenshots/`** (`game/core/screenshots.py` → `get_screenshots_dir(data_dir)`), never in the repository folder and not in `docs/images/`! Names without an argument — `screenshot_YYYYMMDD_HHMMSS.png`; with an argument — name sanitization (only the last path component, without `..`/`/`/`\`, length up to `64` characters, no duplicates — suffixes `_2`, `_3`…).

### Repository structure (verified against the file tree!)

```text
sergey-bossfight/
├── main.py                  # entry point: argparse (--version/--mode/--smoke-seconds/--no-color/--force-color), smoke run on dummy SDL
├── requirements.txt         # pygame-ce>=2.5, numpy>=1.24, python-chess>=1.999
├── pytest.ini               # testpaths=tests, addopts=-q --durations=15, ignore DeprecationWarning
├── README.md                # English documentation — short main page + gallery
├── README.ru.md             # Russian documentation — short main page + gallery
├── docs/                    # full topic docs: gameplay/bar/death-and-victory/menus/console/development (.md + .ru.md)
├── docs/images/             # 34 reference PNG 1280×720 for README (01_main_menu … 36_story_day3_exit)
├── tools/
│   ├── capture_screenshots.py  # headless generator of reference frames on the real App (dummy SDL, seed 20261221)
│   ├── create_icon.py / prepare_assets.py / prepare_sprites.py / synth_sources.py
├── assets/                  # image/sound/font/video packs (sergey/, emotes/, memes/, mainmenu/, videos/ .bin frames, fonts …)
├── game/
│   ├── __init__.py          # __version__ = "0.1.4"
│   ├── app.py               # App: window/canvas 1280×720, step/draw/present loop, titles and log transitions, F12 screenshots
│   ├── video_player.py      # VideoStream/VideoOverlay: .bin frames 12 fps, cinema + TikTok, effective_end without loop
│   ├── core/                # config.py (paths/constants/arena), settings.py (40 defaults, sanitization),
│   │                        # display.py (DPI, auto resolution), pixel_font.py (crisp text),
│   │                        # logger.py (ANSI log), sysinfo.py (hardware/GPU), context.py (kind/label/log_label/title),
│   │                        # screenshots.py (F12 into data_dir/screenshots), save_manager.py (ProfileData),
│   │                        # achievements.py (grant/refresh/STAT_ACHIEVEMENTS), input_state.py (scancodes), camera.py, fonts.py, session.py, utils.py
│   ├── data/                # achievements.py (51 defs), codex_data.py (44 moves), dialogue_lines.py (intro/endings),
│   │                        # drink_data.py (10 drinks/formulas), lyrics_translation.py (RU subtitles), video_meta.py
│   ├── audio/               # music_director.py (.ogg tracks per screen), music_timing.py (DROP_WINDOWS 6, SONG_SCRIPT_CUES 8, PRACTICE_DROP_PRESETS 7),
│   │                        # sound_bank.py (channels, meme .ogg, play_video_audio with loud muting)
│   ├── assets/              # sprite_lib.py (pack loading, EMPTY_CURSOR_INDICES, Kenney cursors)
│   ├── fx/                  # hit/wave effects and particles
│   ├── game/                # battle.py (the whole battle), arena.py, dialogue_system.py (intro/victory dialogues),
│   │                        # roulette.py (round/sins/Reroll/overflow), sobriety.py (sobriety/surcharge),
│   │                        # subtitles.py (102 LRC cues, hidden intervals), death_timing.py (death phases/Re:Zero),
│   │                        # tutorial.py (19 STAGES stages, PRACTICE_ATTACKS demo attacks)
│   ├── scenes/              # main_menu.py (10 grid buttons + poke/okak hint), intro.py (CHOICE_REACTIONS),
│   │                        # splash/ — 7 dimasbotyara intros before the menu (scene.py picks one and plays the track)
│   │                        # codex_stats.py (Codex/achievements/statistics/help), endings.py (choice/view/gallery),
│   │                        # practice.py (practice launcher), roulette_overlay.py (roulette window 0.65/2.0/0.35),
│   │                        # settings_menu.py (5 tabs), museums.py (Sergey/Anya/Vlad/emotes/cursors/sounds/evidence/cinema),
│   │                        # common.py (BaseScene, PagedButtonsMixin ◀ Назад/Вперёд ▶)
│   └── ui/                  # console.py (41 commands/25 settings/search/Tab), console_docs.py (CATEGORIES/COMMANDS_DOC/SETTING_DESCRIPTIONS),
│                            # widgets.py (buttons, ДОСТИЖЕНИЕ ОТКРЫТО! toasts, CursorController), difficulty.py (difficulty modal),
│                            # resolution.py (resolution modal)
└── tests/                   # 33 test_*.py files = 385 tests
```

Note two often-confused structure details:
- `tutorial.py` lies in **`game/game/tutorial.py`** (the `TutorialScene` class), not in `game/scenes/`! And `roulette_overlay.py` is in `game/scenes/`, while the round logic itself, `roulette.py`, is in `game/game/`.
- The roulette overlay (`RouletteOverlay`) lives in scenes, and the round/sins/drink formulas — in `game/game/roulette.py` + `game/data/drink_data.py` (`SIN_CARDS` and `REFERENCE_DRINKS` are defined in `game/game/roulette.py`, not in the data module!).

### What the tests check (briefly — full details in `sec-tests`)

A set of **362** tests in **30** files: fonts and resolution (`test_display_and_fonts.py`), intros and silence after battle (`test_splash.py`), logger/ANSI/context/titles (the new `test_logging_context_console_extra.py` file — 26 checks — together with the old console checks in `test_console.py`; the tightened `sysinfo` check lives there too!), battle/difficulty/companions, blink, corks, vortex and Vlad (`test_combat_feel.py`), Codex and song attacks, sobriety/reflections/roulette/death (`death_timing` timelines), TikTok skip-by-reactions, museums/cinema/cursors/sounds, endings and achievements, tutorial (19 stages, training profile copy), settings/practice/UI and user regressions. The tests do **not read README from disk** — the `362` counter in this document is verified by a separate `pytest --collect-only` and the full run above (`362 passed in 300.83s (0:05:00)`, code `0`).

---

[🇷🇺 **Читать на русском — русская версия этого README (README.ru.md)**](../README.ru.md)
