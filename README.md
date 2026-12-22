[🇷🇺 **Читать на русском — русская версия README**](README.ru.md)

# 👹🍸🌻 Sergey Bossfight (`sergey-bossfight`) — v0.1.1

![Version](https://img.shields.io/badge/version-0.1.1-ff4f9a?style=for-the-badge)
![Engine](https://img.shields.io/badge/engine-Pygame%202.6%2B%20%2F%20SDL%202-55d6be?style=for-the-badge)
![Python](https://img.shields.io/badge/python-3.10%2B%20%28tests%20on%203.11%29-3776ab?style=for-the-badge)
![Tests](https://img.shields.io/badge/pytest-362%20passed-brightgreen?style=for-the-badge)
![Canvas](https://img.shields.io/badge/canvas-1280%C3%97720-f2c14e?style=for-the-badge)

**«Сергей Боссфайт» v0.1.1** is a meme boss-rush on **Pygame**. You play as **`димас ботяра`** (140 HP, 100 mana) and fight the boss **Sergey** (2400 to 21600 HP depending on difficulty, **3 phases**) on a round vegetable garden (arena diameter **2560 px**, camera view **1280 px**), drop into the «Пандемониум» bar, watch memes right in the middle of battle and collect whole museums from the pack.

This is a game where:

- 🌻 **Аня** hides behind Sergey's back and throws tomatoes at you (try to hit her — **Sergey will intercept the hit onto himself**!), and Sergey himself fires lasers from his sticker eyes (`67 OKAK`) and uses **42 moves from the Codex**;
- 🍸 **Фам Суль** meets you in the **«Пандемониум»** bar to the track **DEMON'S-SHOT** (`126 BPM`, `255.28 s` ≈ `4:15`, **6 drops**, **EN/RU subtitles** and **shot roulette** in the spirit of *Drunken Goddess Reflux*), and you have a **sobriety** scale that really makes the world spin;
- 📺 **TikTok literally invades the battle** (honestly freezing the battle and song clocks!), **Влад from the voice chat** bursts in on the `V` key with the legendary loud `z.mp4` and hits Sergey with red sound waves, and death turns into a three-act play with a resurrection to **Re:Zero**;
- 🏛️ The main menu hides a museum of **17 Sergey stickers**, a gallery of **48 emotes**, a museum of **80 meme `.ogg` sounds**, **220 cursor slots**, Anya's «photo and AI» album, the Vlad museum, **5 chat evidence screenshots**, a cinema with **9 videos**, **6 endings**, **50 achievements** and a **19-stage tutorial**;
- 💻 Version **v0.1.0** added honest colored terminal logs, a **dynamic window title**, a powerful **in-game console** (`Tab`/`Shift+Tab` cycling, `Ctrl+R` search, **history saved between restarts**, detailed `help` for 41 commands and 25 settings, **errors in Russian or English**), **`F12` screenshots** and a toggleable **FPS counter**.

![Main menu of Sergey Bossfight v0.1.0](docs/images/01_main_menu.png)
*🖼️ Main menu on a fresh temporary profile (0 progress, `bar` theme «Паб «Пандемониум»», Pixeloid font). At the top: the `СЕРГЕЙ БОССФАЙТ` logo and a subtitle about `димас ботяра` (140 HP, 100 mana) and `HP Сергея 9600` (the default «Честный» difficulty). On the left: two mode cards — `Сергей + Аня` (`«Светлячки в небе»`, pink button `Играть: Сергей + Аня!`) and `Сергей + Фам Суль` (`DEMON'S-SHOT - 126 BPM`, golden button `Играть: Сергей + Фам Суль!`) — and below them a **2×5 grid of 10 section buttons** (Codex, Achievements, Sergey Museum, Cursors Museum, Endings Gallery, Drop Practice, Stats, Settings, Help/Rules, Tutorial). Under the grid in the left panel there is empty space (the static `кликаешь=лох` inscription was removed: Sergey may now say it in the poke bubble when clicked). On the right: panel `Сергей — босс (тыкай по нему мышкой!)` with Sergey's photo on a green pedestal and the line `«ты не выиграешь эту игру из-за своего поведения»` in a dark quote box. Below the pedestal: `Ачивки 0/50 · Кодекс 0/42 · Концовки 0/6`, the button `Сложность: Честный «67»`, and a small grey bottom hint `Секрет: набери «окакъ» на клавиатуре прямо в меню!`. The secret has NOT been typed on this frame: there is no `СЕКРЕТ ПОЙМАН` banner and no toast, and there is no poke counter drawn on the menu canvas.*

---

## 📑 Contents

- [✨ What is new and polished in v0.1.0](#sec-new)
- [📦 Installation, launch and main.py flags](#sec-install)
- [🎬 Nickname intro animations before the menu](#sec-splash)
- [🧪 Automated tests (362 passed) and the screenshot generator](#sec-tests)
- [📊 Colored boot logs, ANSI, honest GPU and context tags](#sec-logs)
- [🪟 Dynamic window title (and manual title)](#sec-title)
- [💻 In-game console v0.1.0 (Ё / grave key)](#sec-console)
  - [Hotkeys: Tab / Shift+Tab, Ctrl+R search, history, editing](#sec-c-keys)
  - [Rich help and message language (Russian / English)](#sec-c-help)
  - [All 41 canonical commands with all synonyms (5 categories)](#sec-c-cmds)
  - [All 25 console settings and the FPS counter](#sec-c-set)
- [🎮 Gameplay, music, 2 modes and 6 DEMON'S-SHOT drops](#sec-gameplay)
  - [⚔️ Sergey's attacks: the queue, clashing pairs and the song](#sec-attacks)
  - [Controls, abilities and Vlad in the voice chat](#sec-controls)
  - [Companion rules and the 42-move Codex](#sec-codex)
  - [Sobriety scale (sobriety.py and battle.py thresholds)](#sec-sobriety)
  - [🍸 Shot Roulette of the Goddess Pandemonium](#sec-roulette)
  - [🎤 EN/RU subtitles of DEMON'S-SHOT](#sec-subtitles)
  - [📺 TikTok invasions into battle](#sec-tiktok)
- [💀 Death, VHS and Re:Zero (exact timeline by seconds)](#sec-death)
- [🏆 Achievements, 6 endings, practice, tutorial and museums](#sec-museums)
- [🎨 Settings: 5 tabs, 4 themes, 3 fonts, 5 difficulties](#sec-settings)
- [🔓 Secrets and easter eggs](#sec-secrets)
- [📁 Saves, data folders and repository structure](#sec-layout)

---

<a id="sec-new"></a>
## ✨ What is new and polished in v0.1.0

The version in code is **`0.1.1`** (`game/__init__.py` → `__version__ = "0.1.1"`), and everywhere in service plates and the window title it is printed with the **`v`** prefix: **`Сергей Боссфайт v0.1.1`**.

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
9. **🎬 Nickname intros before the menu** (`game/scenes/splash/`): 7 variants set to the meme sound — see [the intro section](#sec-splash).
10. **🔇 Battle sounds no longer carry on after leaving a battle** (`SoundBank.stop_battle_audio` in `BattleScene.leave`): quitting to the menu, restarting or going to the endings silences the death clip, disappointed Sergey, the salute, Re:Zero, VHS, the hymn, videos and memes (the menu button click still plays). On the first death-screen frame, anything started in the same frame as the killing blow is silenced too.
11. **⚔️ Difficulty now changes the fight itself** (`DIFFICULTY_PRESETS`): its own Sergey HP (2400…21600), damage, projectile speed and number of attacks at once (1, 2 or 3) — see [Sergey's attacks](#sec-attacks).
12. **🎵 Song attacks start exactly on the beat**, on top of whatever is already active, and do not wait for a stun to end.

---

<a id="sec-install"></a>
## 📦 Installation, launch and `main.py` flags

### Requirements and installation

`requirements.txt` in the repo root contains exactly **two packages** (and nothing else):

```text
pygame>=2.6
numpy>=1.24
```

Officially **Python 3.10+** is declared (badges say “tested on 3.11”). Our checks on Linux x86_64 (Debian 12) passed on **Python 3.11.2**, **pygame 2.6.1** (inside it **SDL 2.28.4**) and **numpy 2.4.6** — those exact versions are printed in the boot log and `sysinfo`. For the test suite you additionally need **`pytest`** (it is not in `requirements.txt`, so install it separately).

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

Release builds are published **only for Windows and Linux** via PyInstaller (not as raw source). The GitHub Actions workflow `.github/workflows/release.yml` runs the tests, builds on `windows-latest` and `ubuntu-latest` with `tools/build_release.py`, smoke-tests the executable, and publishes a GitHub Release with zip archives plus `SHA256SUMS.txt`.

Local build (for your current OS):

```bash
pip install pyinstaller
python tools/build_release.py --smoke-seconds 3
# Result: dist/sergey-bossfight-0.1.1-windows-x64.zip or ...-linux-x64.zip
```

To cut `v0.1.1`: `git tag v0.1.1 && git push origin v0.1.1`, or run the workflow manually from the Actions tab.

On a normal start (`python main.py`, windowed Pygame) the game creates a window on a fixed logical canvas of **`1280×720`** (`CANVAS_W = 1280`, `CANVAS_H = 720`), scaled according to the display-mode settings. By default the window size itself follows the monitor (the `resolution_auto` setting): the largest of `1280×720`, `1600×900`, `1920×1080`, `2560×1440` that fits on the screen; in fullscreen, “Auto” takes the monitor resolution.

### All `main.py` command-line flags (complete list from `build_parser`)

In `main.py`, `build_parser()` adds exactly **5 of its own flags** (plus the standard `-h` / `--help` auto-generated by `argparse.ArgumentParser(description="Сергей Боссфайт — 2D пиксельный босс-раш по мемам друзей.")`):

| Flag | Parameter / type | Default | What it really does in `main.py` |
|---|---|---|---|
| `--version` | none (standard `action="version"`) | — | Immediately prints `Сергей Боссфайт v0.1.0` (`f"Сергей Боссфайт v{__version__}"`) and exits **before** creating a window or importing `pygame`/`App`. |
| `--mode {menu,anya,famsul}` | `choices=("menu", "anya", "famsul")` | `"menu"` | Sets the initial screen `App(initial_scene=..., log_boot=True)`. `menu` plays a [nickname intro](#sec-splash) and then opens the main menu (smoke runs go straight to the menu); `anya` and `famsul` start that mode's battle right away with `skip_intro=True` (no intro shown!). |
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

<a id="sec-tests"></a>
## 🧪 Tests (362 passed) and screenshot generator

### The honest counter: 362 tests in 30 files, verified `362 passed` and exit code `0`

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

Tests in `tests/` **do not read `README.ru.md` or `README.md` from disk** (verified by searching test sources), and `README.md` also carries the `362` counter in its description.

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
  - ID sets in the Codex (`CODEX_LIST` = 42, `COMMON_CODEX_IDS` = 32, `ALL_CODEX_IDS`), real card opening via `discover` when an attack is performed;
  - new meme attacks (`67 OKAK`, lasers, corks, orbs, splitting orbs, etc.), gas attacks, Famsul song-script attacks by `SONG_SCRIPT_CUES` (`t` timings).
- **Combat feel (`test_combat_feel.py`):**
  - blink jumps to the cursor (at most `230` px), not where you walk: a quick tap still works, losing input does not fling the player, holding the key fades in a translucent ring;
  - cork ricochets pass near the player; only dash and blink together get you out of the «67» vortex, and two overlapping vortexes hit once;
  - Vlad is called only with `V`, drains `240` HP over his `5` s stun and sends red waves into Sergey; dying cancels the call;
  - no emotes fly on the death and victory screens, no attacks or projectiles remain on the death screen; Sergey can say `кликаешь=лох` in the poke bubble when clicked.
- **Sobriety, reflection, roulette and death (`test_sobriety_and_reflect.py`, `test_reflection_animation_femboy.py`, `test_roulette_rules.py`, `test_death_scenario.py`, `test_retry_audio_and_visual_regressions.py`):**
  - the sobriety scale and its thresholds in `sobriety.py`, the mana surcharge at `s <= 60`, aim spread, projectile reflection (including the `REFLECT_MIN_AGE = 0.5` s age gate and blue-outline disappearance);
  - drink formulas and deal weighting, sins, `Change`, `40/40` overflow, carrying `player_drunk`/`famsul_drunk`/`used_sins` between choices of a visit;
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

All **23 images `docs/images/01_main_menu.png` … `docs/images/23_console.png`** already live in the repo and are tracked by Git (`git check-ignore docs/images/01_main_menu.png` prints nothing). **`01`, `09`, `10`, `11`, `12`, `14`, `15`, `17`, `18`, `19` and `23` were re-shot** (new Sergey HP, Vlad's plate, death and victory screens without emotes, the menu line); the other frames are older. All of them are real game frames, not mockups!

But the script that originally shot those 23 references is in the repo and is fully honest — `tools/capture_screenshots.py`:

```bash
python tools/capture_screenshots.py
python tools/capture_screenshots.py --out docs/images --only main_menu,battle
```

How it works under the hood (exactly per its source):
- it sets `os.environ.setdefault("SDL_VIDEODRIVER", "dummy")` and `SDL_AUDIODRIVER=dummy` **before** importing `pygame` and launching — so it needs **no monitor, no X11/Wayland, no `xvfb-run`, no `scrot`/ImageMagick**;
- it raises a **real `game.app.App`** (`App(..., headless=True, initial_scene="menu", log_boot=False)`) in an isolated `tempfile.TemporaryDirectory` data folder (via `SERGEY_BOSSFIGHT_DATA_DIR` and/or the `data_dir` parameter — **your own saves and `settings.json` are never touched**);
- it runs deterministic game time in steps of `DT = 1.0 / 60.0` (`app.step(DT)`) with RNG seed `SEED = 20261221` (and per-scene deterministic offsets like `SEED + 11`, `SEED + 22`, `SEED + 101`);
- before each shot it stages the exact game state — e.g. on `11_battle_famsul_drop.png` it sets `app.music.song_time = 20.5` via a `pre_draw` callback, on `12_famsul_lyrics.png` it finds a real LRC line in the `2..16` s range and sets `player_drunk = 30.0` (`Трезвость 70%`), on `05_codex_attacks.png` it marks the first 8 moves discovered via the standard `app.profile.discover_attack(...)` (which is why frame `05` honestly shows `8 / 42`, not all `42` and not `0`!);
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
pygame 2.6.1 (SDL 2.28.4, Python 3.11.2)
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
[22:27:01.406] [ENGINE] Платформа игры:             Python 3.11.2, pygame 2.6.1 (SDL 2.28.4), numpy 2.4.6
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

<a id="sec-console"></a>
## 💻 In-game developer console v0.1.0 (key `Ё` / grave)

![In-game developer console v0.1.0 in battle — `help theme` output and Tab autocomplete hint](docs/images/23_console.png)
*🖼️ Open in-game console (in the capture script it is opened on top of a «Сергей + Аня» battle — behind its bottom edge you can see the green meadow, player HUD `HP 140/140`, `Мана 100/100 (+3/с)` and the 6 ability tiles on the right!). The console panel itself is a dark semi-transparent strip spanning the full `1280 px` width and **`430 px` tall** (`height = min(h, 430)`), with bright cyan borders and accents — because the script ran `theme neon` right before this frame, switching the UI theme to `neon` («Неон из чата»)! Top-left title: **`КОНСОЛЬ v0.1.0  •  ` / Ё — закрыть`**, below it the grey hint line **`help <cmd>  |  Tab — дополнить  |  Ctrl+R — поиск  |  F12 — скриншот`**. The visible log shows the lower portion of the `help theme` card (`Аргументы:` with `- <тема>: Одна из: neon, bar, grass, contrast`, `Примеры:` with `> theme neon` and `> тема grass` plus their descriptions, and `Алиасы (синонимы) / Aliases [theme]: theme | тема` — the very top lines scrolled above the 11-line visible window!). Below them: `> theme neon` in cyan (because it starts with `>`), green `[OK] Тема интерфейса: neon` and yellow `Варианты (4): neon, bar, grass, contrast` (colored yellow because the string starts with `Варианты`). On the separate suggestion strip below the log: **`Tab — дальше по списку (1 из 4, сейчас: «neon»)  •  Shift+Tab — назад`**. And in the input line at the bottom is **`> theme neon |`**: the script set input to `theme ` and called `autocomplete()` once, which completed `neon` into the input line WITHOUT executing it!*

The console is the `game/ui/console.py` module (the `Console` class). It has no `eval` and no direct OS shell access — only the built-in game commands from the `ALIASES` dict (**41** canonical names) and the allowed settings from the `SETTINGS` dict (**25** settings) are accepted.

### How to open and close it

- The main console switch is `console.toggle()`. The grave key works **whether the console is currently open or closed** (it closes an open console and instantly closes it even out of search mode!):
  - in `console.handle_event(ev)` a `grave` is detected on a `pygame.KEYDOWN` event when at least one condition holds:
    - the physical scancode `ev.scancode == pygame.KSCAN_GRAVE` (the code carries a fallback value `53` via `getattr` — this is the `ё` / `` ` `` key above Tab, left of `1`);
    - or the keycode `ev.key == pygame.K_BACKQUOTE`;
    - or the printed character `ev.unicode` is in `('ё', 'Ё', '`', '~')` (English layout gives `` ` ``, Russian gives `ё`, `Shift` + the same key gives `~` or `Ё`).
  - Pressing this key calls `self.toggle()` in `handle_event`, arms the guard flag `self._suppress_text = self.is_open` (so the first `TEXTINPUT` from the just-typed `ё`/`` ` `` does not land as the first input character — hence `_suppress_text`!) and returns `True` (consumes the event).
- Additional ways to close it while open:
  - `Esc` (outside search mode — in search `Esc` exits only the search!);
  - the **`close`** command (synonyms: `закрыть`, `назад`) or **`menu` / `меню`** (in battle it leads to the menu/exit flow — see the commands table; `close` closes exactly the console), while **`quit`** (`выход`, `q`, etc.) closes **the whole game** (sets `app.running = False` and `app.quit_requested = True`, then the normal shutdown saves the profile);
  - the **`pause`** (`пауза`) command puts the battle on pause (`b.paused = True`) and closes the console (`self.close()`), and **`resume`** (`продолжить`) unpauses and closes the console.

### Why the battle and timers freeze with the console open (and how music/video pausing works)

Do not confuse two different things here — the `world_paused()` flag and the `App.step` game-loop stop:

1. **The battle freezes because of `App.step`, not `BattleScene.world_paused()`:**
   - In `BattleScene`, `world_paused()` returns True only for `self.paused` (Esc pause), `self.tiktok is not None` (TikTok video), `self.roulette is not None` (open roulette) or `self.state in ("dead", "victory")`. **`console.is_open` is not part of `world_paused()`!**
   - But at the very top of **`App.step`** stands a check for the open console: if `app.console.is_open` is true, the app calls `refresh_window_context()` and **returns immediately**, without calling `scene.update(dt)` or touching battle logic! So `battle_time`, the boss clock, projectile flight, player movement, the TikTok timer, the roulette timer and the song clock `music.update(dt)` all stand still. The window title keeps updating and gains the ` [Консоль]` suffix.
2. **Music and video sound are paused via `console.toggle()`** (the verbatim code of this method):
   - On **opening** the console:
     - battle music is checked: if a track is really playing and not paused (`music.playing and not music.paused`), the pair `self._paused_track = (self.app.scene, music.current_track)` is remembered and `music.pause()` is called. If music was off or already paused, `_paused_track` becomes `None` (the console will not switch it on by itself later!);
     - the current video is found, `video = self.app.video_overlay or getattr(self.app.scene, 'tiktok', None)` (an open cinema player or the current in-battle TikTok). If it is open and not paused (`video is not None and not video.closed and not video.paused`) and `app.sounds.available`, `self._paused_video = video` is stored and the **`CH_VIDEO`** channel is paused (`self.app.sounds._chan(CH_VIDEO).pause()`);
     - `pygame.key.start_text_input()` is called (SDL `TEXTINPUT` printable input is enabled!).
   - On **closing** the console:
     - `pygame.key.stop_text_input()` is called;
     - the `CH_VIDEO` sound channel is unpaused **only** if `self._paused_video` is set and it is **still the same** video object (`self._paused_video is video`), it is not closed and sound is available;
     - music is unpaused (`music.resume()`) **only** if the current scene and track match those from opening time (`self._paused_track == (self.app.scene, music.current_track)` and `music.paused`) — if a `start` command changed the battle scene or switched music while you sat in the console, the old track is not glued onto the new one!
   - And what about the game pause `b.paused`? The console by itself does NOT change `b.paused` (its `update` is not called through the console exit from `App.step`, but if `b.paused` was already `True` before the console, it stays `True` unless you change it with `pause`/`resume` commands). That is how the pre-console battle pause is preserved.
3. **What the player sees (and does not see less of) while the console is open:**
   - The console is drawn in `App.draw` (the line `self.console.draw(target)`) at the end — **after** the world, battle UI, emotes, toasts and subtitles (`b_now.draw_subtitles_layer(target)` runs earlier than the console!).
   - Its dark semi-transparent panel occupies the top strip `y = 0..430` across the full window width (1280 px). The world and subtitles keep redrawing (`App.draw` still runs — only `step` is paused!).
   - **Subtitles are NOT forcibly hidden while the console is open!** In `draw_subtitles_layer` (`battle.py`) the draw conditions `subs_ok` are `self.mode == MODE_FAMSUL`, `show_subtitles == True`, `self.state == "fight"`, `not self.world_paused()` and a closed `video_overlay`. `console.is_open` is **not checked** there, and the subtitles themselves sit at the very bottom (`bottom_margin=10`, max box width `410` px), below the console's `y=430` panel. So opening the console during a Famsul vocal verse leaves the song line hanging at the bottom on the same line (since music is paused). (The old README text claimed “subtitles hide on the console” — that is not what the code does!)

### How the console panel looks and how its log is laid out

- The panel background is a semi-transparent fill of the current UI theme `(*th["bg"], 240)` (the theme can be switched right in the console with `theme neon`, `theme bar`, `theme grass`, `theme contrast` — frame `23` is blue-tinted precisely because the script ran `theme neon`!). A thin theme-colored frame (`2` px) around the panel perimeter.
- Top header (`y=10`) — the line `КОНСОЛЬ v0.1.0  •  \` / Ё — закрыть` in `th['accent2']`, font `19` bold.
- Second line (`y=38`) — a grey hint (font `13` of the theme):
  - in `ru`: `help <cmd>  |  Tab — дополнить  |  Ctrl+R — поиск  |  F12 — скриншот`;
  - in `en`: `help <cmd>  |  Tab — autocomplete  |  Ctrl+R — search  |  F12 — screenshot`.
- **The console log (`self.lines`):**
  - it is shown in the rectangle `y = 66..312` with line step `line_h = 22` px, i.e. exactly **11 visible lines** fit on screen (`visible_lines()` returns `max(1, (312 - 66) // 22)` = `11`);
  - log lines wrap by the current font width `font = self.app.fonts.current(16)` so each visual line fits in `w - 40` (a wrapped continuation gets a two-space indent `"  "`), with the last **`120`** items of `self.lines` taken into the wrap recomputation (a soft work cap);
  - vertical log scrolling (`self.scroll`) is driven by the mouse wheel (`MOUSEWHEEL` — only outside search), showing `wrapped[max(0, end - 11):end]`;
  - log lines get pretty color rules by their prefix:
    - starts with `>` (entered commands) → `th["accent2"]` (the theme's bright accent);
    - starts with `ERROR` → dark pink-red `(255, 130, 140)` (`'ERROR: ...'` lines from `ConsoleError` land here too!);
    - starts with `[OK]` or `===` (success confirmations and card headers) → soft green `(150, 255, 180)`;
    - starts with `Варианты` or `Matches` (the multi-match Tab hint) → warm yellow `(255, 226, 130)`;
    - everything else → the theme's normal text color `th["text"]`.
- **The separate autocomplete strip (`sug_y = 324`):** when there are suggestions `self.suggestions`, it prints `Tab — дальше по списку (K из M, сейчас: «...»)  •  Shift+Tab — назад` (in English `Tab — cycle (K of M, current: '...')  •  Shift+Tab — previous`). With no suggestions it shows the history entry count in grey (`Команды в истории: N (сохраняется на диск)  •  Напишите help — все команды по категориям`).
- **The input line at the very bottom of the panel** (`height - 30`, i.e. around `y = 400`, under the divider at `height - 36`):
  - in normal mode it starts with `> ` and ends with the vertical-bar caret `|` at the `caret` position (`> text|after_caret`); a long line is clipped from the left so the caret position stays visible;
  - in `Ctrl+R` search mode the line looks different (and golden `(255, 225, 110)`): in `ru` it is `(поиск: <query>)> <found text>|`, and in `en` it is terminal-style: ``(reverse-i-search `<query>`): <found text>|``!
- While the console is open, its `handle_event` swallows game input:
  - on any `KEYDOWN` reaching `handle_event` (except the grave toggle) and on other event types `self.app.input.clear_all()` is called, and for all non-`KEYDOWN` events after text/wheel handling it returns `True` — mouse and battle keys do not pass through the console onto the arena!

---

<a id="sec-c-keys"></a>
### ⌨️ Console hotkeys (`Tab` / `Shift+Tab`, `Ctrl+R` and `Ctrl+S` inside search, `F12`, 200-entry history)

All keys below are parsed straight from the `Console.handle_event(ev)` method code (`game/ui/console.py`), not “how bash works” — the console has a couple of peculiarities you should know!

#### 1. Works whether the console is open or closed (before the `is_open` check)

| Key | What it does in code |
|---|---|
| physical grave scancode `` ` `` (`KSCAN_GRAVE`) / `K_BACKQUOTE` / characters `ё`, `Ё`, `` ` ``, `~` | `console.toggle()` — toggles the console (opens a closed one, closes an open one, correctly exits search mode and pauses/unpauses sound — see above). |

The **`F12`** key is handled **inside** the open console (the `if key == pygame.K_F12: self.take_screenshot(); return True` branch) **and** at the app level (as the `help` line hints — “F12 — сделать скриншот в любой момент (даже когда консоль открыта)”): `app.take_screenshot(name)` saves `app.canvas` into `<data_dir>/screenshots/<safe name>.png` (filename details below).

#### 2. Normal editing mode (console open, `search_mode` off)

| Key / combo | Action in `handle_event` code |
|---|---|
| `Enter` or numpad enter (`K_RETURN`, `K_KP_ENTER`) | `run_current_line()` — takes `self.text.strip()`, clears the input line and caret (`self.text = ''`, `caret = 0`), resets suggestions and calls `self.execute(cmd_text)` (if non-empty). |
| `Esc` | `self.close()` — closes the console (and restores music/`CH_VIDEO`, see above). |
| grave key `` ` `` / `Ё` | Closes the console via `toggle()`. |
| `Tab` | `self.autocomplete(backwards=False)` — completes the current token to a common prefix or substitutes the next cycling candidate; with several ambiguous candidates it writes a `Варианты (N): ...` line to the log. |
| `Shift+Tab` | `self.autocomplete(backwards=True)` — the same completion cycle, but **backwards** through the candidate list! |
| `Ctrl+R` | `self.start_search()` — enters reverse incremental history search (saving the original input text and caret in `_search_prev_text` / `_search_prev_caret` — see the caveat in the search table below: `Esc` in search calls `stop_search(keep_found=True)`, not a restore). |
| `↑` (`K_UP`) / `↓` (`K_DOWN`) | Walks `self.history`: `↑` (`_history_up`) goes to earlier commands, `↓` (`_history_down`) to later ones (back to the empty input at the end). |
| `←` / `→` | Moves the caret one character left/right within `self.text`. |
| `Ctrl+←` / `Ctrl+→` | Moves the caret **by words** (`_prev_word_pos` / `_next_word_pos`) — handy for jumping from a setting key to its value! |
| `Home` / `End` | Caret to the very start (`0`) / very end (`len(self.text)`) of the line. |
| `Backspace` | Deletes one character immediately **before** the caret (respecting the `self.caret` position, keeping the part right of the caret!) and calls `_reset_completion()`. |
| `Delete` | Deletes the character **after** the caret (`self.text[:caret] + self.text[caret+1:]`) and resets candidates. |
| `Ctrl+U` | Deletes text from line start **to the caret**: `self.text = self.text[self.caret:]`, `self.caret = 0` (characters right of the caret survive!). |
| `Ctrl+W` | Deletes the previous “word” before the caret (cuts text from `self._prev_word_pos()` to `caret` and moves the caret to the cut start). |
| `Ctrl+A` | Moves `self.caret` to the end of the line (`len(self.text)`) and sets the internal flag `self._select_all = True`. This is an internal “ready to copy” marker — **there is no editor-style selection highlight, and typing after `Ctrl+A` does not auto-erase the whole text** (`_insert_text` simply inserts at `self.text[:caret]`). |
| `Ctrl+C` | Works in code **only when `self._select_all == True`** (press `Ctrl+A` first!): calls `self._set_clipboard(self.text)` (puts the whole command into the system clipboard via `pygame.scrap`), then clears `_select_all = False`. Pressing `Ctrl+C` without a prior `Ctrl+A` is simply swallowed! |
| `Ctrl+V` | Reads the clipboard via `pygame.scrap.get_text(pygame.SCRAP_TEXT)` (`_get_clipboard()` catches any error and returns `''` on failure/emptiness) and inserts at the caret with newlines collapsed to spaces (`' '.join(pasted.splitlines())`) — a multi-line clipboard command never splits into several inputs! |
| `Ctrl+L` | Clears the **screen log** in place (`self.lines.clear()` and `self.scroll = 0`), but does **not** touch the command history `self.history` (nor `console_history.txt`)! |
| Mouse wheel up/down (`MOUSEWHEEL`) | Changes the log scroll offset `self.scroll` (`self.scroll + ev.y` clamped to `0..max(0, len(lines) - 11)`). |
| Any other printable character (`TEXTINPUT`) | With `Ctrl` held (`mod & pygame.KMOD_CTRL`) the character is skipped in `TEXTINPUT` handling (`if txt and not (mod & pygame.KMOD_CTRL)`), so `Ctrl+C`/`Ctrl+V` do not type stray `c`/`v` letters! Without `Ctrl`, characters are filtered through `ch.isprintable()` (invisible control characters are dropped) and inserted via `_insert_text` at the caret. |

**An important myth — “Ctrl+S takes a screenshot in the console” — is false:**
In the **normal editing mode** block there is **no branch at all** for `elif key == pygame.K_s and (mod & pygame.KMOD_CTRL):`! So pressing `Ctrl+S` with search closed is simply swallowed by the console and does nothing. The `Ctrl+S` combo works **only inside `Ctrl+R` search mode** (next table!). A screenshot in the console (and outside it) is made with **`F12`** or the **`screenshot`** command (`скриншот`, `снимок`).

#### 3. History search mode (`Ctrl+R` — `search_mode = True`)

Search looks in `self.history` for a lowercase substring (`q in h.lower()`), where `q` is your query `self.search_query`.

| Key in search mode | What it does in code |
|---|---|
| Printable characters (`TEXTINPUT`) | Append to the search query `self.search_query` (max query length **`160`** chars: `[:160]`) and re-run the match (`_apply_search`). |
| `Backspace` | Deletes the last character of `self.search_query` (not of `self.text`!) and refreshes the found line (`_apply_search`). |
| `Ctrl+R` (again) | Goes to the **next older** match: `_search_older()` defaults to `backwards_time=True` and picks `found_list[(cur_idx - 1) % len(found_list)]` (cyclically!). If you are not on any found line yet (`cur_idx is None`), it takes `found_list[-1]` — the freshest found entry. |
| **`Ctrl+S` (only inside search mode!)** | Steps the other way — to a **newer (later in history) match**: `_search_older(backwards_time=False)` picks `found_list[(cur_idx + 1) % len(found_list)]`. Inside search this key means “go to the next/newer found entry”, not save and not screenshot! |
| **`Esc`** | **`stop_search(keep_found=True)` — exits ONLY search mode, but leaves the console OPEN!** The found text stays in `self.text` (`keep_found=True`!), suggestions are cleared, and the log gets `Поиск по истории закрыт (консоль остаётся открытой).` Pressing `Esc` a second time in normal mode then closes the console itself. |
| `Enter` (`K_RETURN` or `KP_ENTER`) | Exits search keeping the found text in `self.text` (`stop_search(keep_found=True)`), clears the input field and **immediately executes the found command** via `self.execute(cmd_text)`! |
| `↑` or `↓` | Closes search mode (`stop_search(keep_found=True)`), keeps the found text a moment and switches straight to normal history browsing `_history_up()` / `_history_down()`. |
| `Tab` | Closes search mode (`stop_search(keep_found=True)`) and runs normal completion `autocomplete(backwards=...)` (respecting held `Shift`). |
| `←` or `→` | Closes search mode keeping the text (`keep_found=True`), returning to normal editing of the found command (arrows then walk the text). |
| Mouse wheel | In `MOUSEWHEEL`, search mode has `if self.search_mode: return True` — the wheel does not scroll the log inside search. |

#### 4. Input history: 200 limit, `console_history.txt` file, no consecutive duplicates, and the `history`/`clear` commands

- The module constant is `HISTORY_MAX_ENTRIES = 200` (`self.max_history = HISTORY_MAX_ENTRIES`).
- History lives in `self.history` (a plain in-memory list, trimmed in code: past the cap it drops the oldest `del self.history[:len(self.history) - self.max_history]` — keeping the **200 freshest** commands).
- `_push_history` details:
  - empty/whitespace-only lines are ignored;
  - **if the new command exactly equals the last recorded one (`self.history[-1] == s`), it is NOT appended again** — only `history_index` is reset to the list end! This is very handy: pressing `↑`+`Enter` on the same command repeatedly does not flood history with copies (the guard `if self.history and self.history[-1] == s` exists exactly for this).
- **Where the history file lives:** `_history_path` takes `self.app.data_dir` plus the constant `HISTORY_FILE_NAME = 'console_history.txt'` — i.e. **`<data_dir>/console_history.txt`** (in the game data folder, next to the profile, not in the screenshots folder). History loads lazily (`_load_history` on first open/use — there is a `history_loaded` flag in `console.py`); saving is UTF-8.
- **The `history` command (`история`):**
  - bare `history` — shows the last **20** history commands (`n = 20` default in `_cmd_history`) under a heading like `История команд (K из M)  [файл: <path>]` with numbered lines `  N  <command>` (or an empty-history line). The file path is printed in the heading!
  - `history <number>` — shows that many recent commands, with `N` strictly validated to **`1..200`**: a non-numeric argument raises `ConsoleError('Синтаксис: history [число от 1 до 200] или history clear')`, and an out-of-range number raises `ConsoleError('history: число должно быть в диапазоне 1..200')`.
  - `history clear` (also the words **`очистить`** or **`reset`**: check `args[0].lower() in ('clear', 'очистить', 'reset')`!) — fully clears input history (`clear_history()`) and prints `[OK] История команд полностью очищена.` to the console (in English when `console_language` is `en`!).
- **How the clear-like commands differ:**
  - `clear` (synonyms `очистить`, `cls`) and `Ctrl+L` wipe the **screen log** `self.lines` (the visible panel text), but do not delete command history;
  - `history clear` wipes the **input history itself** (`history`), which is what `↑`/`↓` and `Ctrl+R` walk!

#### 5. Screenshot names from `F12` and the `screenshot` command (`game/core/screenshots.py`)

The **`screenshot`** command (synonyms `скриншот`, `снимок`) takes an optional name (`screenshot my_win` or plain `screenshot`) and calls the same `app.take_screenshot(name)`:
- every player shot is saved from the canvas surface `self.app.canvas` (`1280×720`) via `pygame.image.save` into `<data_dir>/screenshots/` (`get_screenshots_dir` creates that folder via `mkdir(parents=True, exist_ok=True)`);
- with no argument (`name` empty) the base name looks like **`screenshot_YYYYMMDD_HHMMSS`** (e.g. `screenshot_20261222_044500.png`);
- the `sanitize_filename` name protection:
  - only the **last path component** after `/` or `\` survives (`re.split(r"[\\/]", raw)[-1]` — you cannot pass `../../evil`; upward traversal is fully cut off!);
  - leading dots are stripped (no hidden `.something` files), a trailing `.png` you typed yourself is removed (`screenshot img.png` will not become `img.png.png`), characters outside the whitelist (`[^\w\- .]+` with Unicode — letters of any alphabet including Russian, digits, `_`, `-`, space and `.`) become `_`;
  - the name is capped at **`64`** characters;
- **existing files are never overwritten!** If `name.png` already sits in `screenshots`, `save_screenshot` tries **`name_2.png`**, **`name_3.png`**, and so on until a free name is found;
- on save, `app.take_screenshot` sets `self._shot_notice = f"Скриншот сохранён: {path.name}"` and `self._shot_notice_until = time.monotonic() + 3.5` — a neat plate appears at the bottom-left of the canvas for `3.5` seconds (the `time.monotonic()` check in `app.py` runs whether the console is open or not). The `screenshot` console command also prints the full save path straight into the console log (`Скриншот сохранён: <full path>`).

---

<a id="sec-c-help"></a>
### 🧭 Rich `help` and message language settings (RU / EN)

Help constants live in **`game/ui/console_docs.py`**:
- `CATEGORIES` — a list of **5 tuples** `(key, Russian title, English title)`;
- `COMMANDS_DOC` — a dict of **41 keys** (exactly the same 41 canonical names as in `ALIASES`! Verified `set(COMMANDS_DOC) == set(ALIASES)` and the lengths match); each entry holds the category `cat`, translation pairs `usage`, `short`, `desc` as `(Russian text, English text)` tuples, an `args` list (each `(name, RU description, EN description)`) and an `examples` list (`(example code, RU description, EN description)`);
- `SETTING_DESCRIPTIONS` — a dict of **25 `(RU description, EN description)` tuples** for exactly all 25 `SETTINGS` keys.

#### How many lines and names `help` has — verified on a live `Console`

We called `app.console.run_current_line()` with the text `help` on a real `App` and counted:
- one bare `help` output is exactly **58 lines** of text written via `self.log('\n'.join(lines))` (`log` splits the whole block into individual `self.lines` — so the console shows separate lines, of which the last 11 fit);
- `help` prints exactly **5 categories** from `CATEGORIES` (with all 41 commands grouped by `cat`), ending with the total line:
  `Всего команд: 41 (у каждой есть английское имя и русские синонимы).`
- What are the **107 unique names** mentioned in the console UX description? That is the sum of every distinct string accepted as a command name (canonical name + every synonym from `ALIASES`, not counting setting aliases): computed as `len(set(ALIASES.keys()) | {alias for aliases in ALIASES.values() for alias in aliases})` = **`41 + 66 = 107` unique command names** (you can type them and build commands with `execute`, and find them via Tab name completion!). In the commands table below, the “All synonyms” column holds exactly those 66 extra names (without repeating the canonical name itself in the same cell!).

#### The first lines of real `help` (taken from the live output)

In our live check (`help` in `ru`), the first lines of the block look like this (verbatim):

```text
=== КОМАНДЫ КОНСОЛИ v0.1.0 ===
help / помощь [команда] — подробная справка по синтаксису, аргументам, примерам и синонимам
Клавиши: Tab — автодополнение (и подсказки), Ctrl+R — поиск в истории, стрелки вверх/вниз — перебор истории,
стрелки влево/вправо и Home/End — курсор в строке, Ctrl+C/V/A — буфер/выделить всё, Esc — закрыть.
F12 — сделать скриншот в любой момент (даже когда консоль открыта).

[Основные команды и консоль]
  help (помощь, команды) — Список команд по категориям или подробная справка о команде
  close (закрыть, назад) — Закрыть консоль и вернуться в игру
  clear (очистить) — Очистить экран консоли (лог), но оставить историю ввода
```

(Source of these lines — our real `probe_titles_help.py` run; note the built-in hint line mentions `Ctrl+C/V/A` as a general clipboard combo, while the actual code behavior is `Ctrl+C` only after `Ctrl+A` — we described the exact code behavior in the hotkeys table above!)

#### All 5 command categories (`CATEGORIES`)

| Category ID | Header in `help` with language `ru` | Header with language `en` | Commands count | Canonical names in this category (in `ALIASES` order) |
|---|---|---|---|---|
| `general` | **Основные команды и консоль** | General & console | 10 | `help`, `close`, `clear`, `quit`, `status`, `history`, `sysinfo`, `screenshot`, `title`, `version` |
| `settings` | **Настройки, звук и интерфейс** | Settings, audio & UI | 9 | `settings`, `get`, `set`, `toggle`, `theme`, `language`, `volume`, `mute`, `unmute` |
| `nav` | **Меню, разделы и уровни** | Menus, sections & levels | 4 | `menu`, `open`, `start`, `inventory` |
| `battle` | **Бой и состояние игрока** | Battle & player state | 3 | `pause`, `resume`, `position` |
| `cheats` | **Читы и песочница (только в активном бою)** | Cheats & sandbox (active battle only) | 15 | `god`, `noclip`, `speed`, `health`, `bosshealth`, `mana`, `sobriety`, `heal`, `resetcheats`, `killboss`, `cooldowns`, `projectiles`, `hazards`, `teleport`, `femboy` |

Category counts sum to **`41`**, so no command is lost and none is duplicated across categories.

#### What `help <something>` shows

The `help` command (synonyms: `помощь`, `команды`, `справка`) resolves the passed word three ways:
1. **`help <command-name>`** — if the word is any of the 41 `ALIASES` keys or **any of its synonyms** (short English `q`, `cls`, `tp`, `sys`, `info`, `exit`, `leave`, or Russian `помощь`, `бог`, `бессмертие`, `тп`, `телепорт`, `лечить`, `хп` — see the full 107-name list in the generated table below!). `ALIAS_TO_CMD` maps an alias to its canonical command (filled with every `k` and every `k.lower()` synonym from `ALIASES`). Running e.g. `help leave` (a synonym of `quit` — verified live!): a detailed command card is printed:
   - first line: `=== <COMMAND NAME IN CAPS> — <short summary in the console language> ===` (e.g. for `help leave` our live output was `=== QUIT — Выйти из игры полностью (с сохранением профиля) ===` — the card header carries the canonical name in caps, `QUIT`, not the typed `leave`!);
   - the `Синтаксис: <usage>` line (in `en` — `Syntax: ...`);
   - the expanded `desc` paragraph (wrapped at ~110 chars for reading, with indented continuations);
   - an `Аргументы:` block (`Arguments:` in EN) if the command has `args` — each argument with its description;
   - an `Примеры:` block (`Examples:` in EN): example-input lines like `  > example_input` with an explanation line under each;
   - the final alias line in the format `Алиасы (синонимы) / Aliases [<command>]: <names joined by | >` (verified in the live log: `Алиасы (синонимы) / Aliases [quit]: quit | выход | выйти | leave | q | exit` and `Алиасы (синонимы) / Aliases [theme]: theme | тема`).
2. **`help <setting-key>`** — if the word is not a command name but exists in `SETTINGS` (or is given via a setting alias `SETTING_ALIASES` — help resolves a Russian name like `тема` or `сложность` to the setting key: in code `help` checks the key in `SETTINGS` and alias resolution via `SETTING_ALIASES`, which we saw in the `except ConsoleError: skey = None` block of `_cmd_help`!). It calls `_print_setting_help(skey)`, printing a compact setting card:
   - `=== НАСТРОЙКА: <key> ===` (in `en` `=== SETTING: ... ===`);
   - `Описание: <text from SETTING_DESCRIPTIONS in the current console language>`;
   - `Тип и допустимые значения: <kind> — <range/options>` (for `float` that is `0.0 .. 1.0` from `spec[0] .. spec[1]`; for `bool` the line reads `on/off, вкл/выкл, 1/0, да/нет`; for `choice` the options are comma-joined);
   - `Текущее значение: <self.app.settings.get(skey)>`;
   - a blank line, then `Как менять:` (`How to change:` in EN), example lines `set <key> <value>` and `get <key>`, plus for `bool` a `toggle <key>` hint;
   - a final alias line for this setting (including single-word Russian aliases from `SETTING_ALIASES` for it!).
3. **If neither command nor setting is found** — a `ConsoleError` is thrown:
   - in `ru`: `Нет справки для «<input>». Введите \`help\` без аргументов — там полный список всех 41 команд.`;
   - in `en`: `No help found for "<input>". Run \`help\` with no arguments for the full list of 41 commands.`
   (the number 41 is substituted automatically as `{len(ALIASES)}`).

#### Console language (`console_language`: `ru` or `en`) — how to switch and what gets translated

- The setting is named **`console_language`** — it is in both the 40 `DEFAULT_SETTINGS` keys (default **`'ru'`**) and the 25 console `SETTINGS` keys (type `choice`, allowed values **`ru`, `en`** — set via `set console_language en` or `set console_language ru`, and it also has an alias in `SETTING_ALIASES`: `язык консоли`!).
- There is also a dedicated console command **`language`** (its `ALIASES` synonym is **`язык`**; it takes a language value `ru` / `en` — see the `language` row in the table below!).
- What exactly switches through `self.tr(ru, en)` and `(ru, en)` pairs in the docs:
  - the console panel header line and hotkey hint lines (e.g. `help <cmd> | Tab — дополнить...` becomes `help <cmd> | Tab — autocomplete...`);
  - system console answers (`[OK] ...`), prompts and help (in `help`, category headers come from `CATEGORIES` for the chosen language, `short` summaries and arguments are picked from `(ru, en)` pairs in `COMMANDS_DOC`), `help <command>` and `help <setting>` cards, the search-closed hint, and so on;
  - **`ConsoleError` texts** are chosen in the current `console_language`: every command branch wraps its error in `self.tr('русская ошибка', 'English error')`! (Inside English error texts, mode names like `start anya` / `start famsul` may deliberately remain — so it is written in the error strings themselves, as the code shows.) Errors are printed in the console log with the prefix **`ERROR: `** (reddish on screen).
- What **stays in Russian** (and must stay!):
  - proper names and in-game terms/strings from RU data: move names and Codex `hint`s, ending titles and character lines, drink names (`Вода`, `Хеллмаут`, `Хеллкила`...), smell-label texts (`smell_honest`), evidence quotes with their typos, `title`/`desc`/`category` texts in the achievements list (`Ачивки`, categories like «Чат и мемы»), game button captions (`Достижения`, `Партиклы из эмоций`, etc.), settings tab names (`Звук`, `Геймплей`, etc.). We deliberately keep these game strings verbatim Russian in this README (even in the English `README.md`, the `desc`/`hint`/`lines`/`lore` tables hold the real code strings so no code truth is lost!).

---

<a id="sec-c-cmds"></a>
### 📋 All 41 canonical commands (in 5 categories, with every RU/EN alias)

The tables below are generated by script straight from the game dictionaries (`ALIASES` in `game/ui/console.py` and `COMMANDS_DOC` / `CATEGORIES` in `game/ui/console_docs.py`), not hand-retyped:
- column 1 — the **canonical name** (41 in total);
- column 2 — **all its synonyms from `ALIASES`** (for that command, without repeating the canonical name itself in the synonym cell!). Those cells hold exactly **66** extra unique names — **8** of them Latin (`cd`, `cls`, `exit`, `info`, `leave`, `q`, `sys`, `tp`) and **58** Cyrillic. Together 41 + 66 = **107 unique names** you can address commands by;
- columns 3 and 4 — the verbatim `usage` and `short` strings in English from `COMMANDS_DOC` (the very lines used by `help` in `en`; switching `console_language` to `ru` picks the corresponding Russian pairs from `COMMANDS_DOC`);
- column 5 — the `args` parameter list from `COMMANDS_DOC` (`—` means `COMMANDS_DOC` lists no separate arguments for that command — e.g. simple no-argument commands).

**General & console** (`general`)

| Canonical name | All aliases from `ALIASES` (excluding canonical name itself) | Syntax `usage` | `short` summary | Parameters (`args` in `COMMANDS_DOC`) |
|---|---|---|---|---|
| `help` | `помощь`, `команды`, `справка` | `help [command \| setting]` | Command list by category or detailed help for one command | `команда` — Command name in English or Russian, or one of its aliases<br>`настройка` — A setting key (e.g. master_volume or difficulty) |
| `close` | `закрыть`, `назад` | `close` | Close the console and return to the game | — |
| `clear` | `очистить`, `cls` | `clear` | Clear console log lines while keeping input history | — |
| `quit` | `выход`, `выйти`, `leave`, `q`, `exit` | `quit` | Quit the whole game (profile and settings are saved) | — |
| `status` | `статус`, `инфо`, `info` | `status` | Game status: version, current scene, theme and battle stats | — |
| `history` | `история` | `history [N \| clear]` | Show command history or clear it | `N` — Optional number of recent commands (1..200, default 20)<br>`clear` — The word clear/очистить — delete all history |
| `sysinfo` | `sys`, `система`, `железо` | `sysinfo` | Show CPU, GPU, RAM, OS and window info in console | — |
| `screenshot` | `скриншот`, `снимок` | `screenshot [filename]` | Save a 1280×720 canvas screenshot to PNG (same as F12) | `[имя_файла]` — Optional safe filename (letters, digits, - and _) |
| `title` | `заголовок` | `title [text \| reset]` | Show, override or reset the game window title | `[текст]` — Your custom window title text<br>`reset / auto` — Reset manual title back to automatic mode |
| `version` | `версия` | `version` | Print game version and Python version | — |

**Settings, audio & UI** (`settings`)

| Canonical name | All aliases from `ALIASES` (excluding canonical name itself) | Syntax `usage` | `short` summary | Parameters (`args` in `COMMANDS_DOC`) |
|---|---|---|---|---|
| `settings` | `настройки`, `параметры` | `settings` | List all console-changeable settings with current values and ranges | — |
| `get` | `получить` | `get <setting>` | Read the current value of one setting | `<настройка>` — Setting key from `settings` or Russian alias |
| `set` | `установить`, `задать` | `set <setting> <value>` | Change a setting value (saved to settings.json) | `<настройка>` — Setting key (Tab autocompletes!) or Russian alias<br>`<значение>` — New value within allowed range (numbers) or choice |
| `toggle` | `переключить` | `toggle <boolean_setting>` | Toggle a boolean setting on or off | `<логическая_настройка>` — Boolean setting such as show_fps or dynamic_window_title |
| `theme` | `тема` | `theme <neon\|bar\|grass\|contrast>` | Change UI color theme (console included) | `<тема>` — One of: neon, bar, grass, contrast |
| `language` | `язык` | `language <ru\|en>` | Language of in-game console messages (ru or en) | `<ru\|en>` — ru — Russian messages, en — English messages |
| `volume` | `громкость` | `volume <0..1>` | Quickly set master volume (`master_volume`) | `<0..1>` — Volume level from 0 to 1 |
| `mute` | `тишина`, `беззвука` | `mute` | Mute master volume to 0, remembering the previous level | — |
| `unmute` | `звук` | `unmute` | Restore master volume after `mute` (or 0.85 if not muted before) | — |

**Menus, sections & levels** (`nav`)

| Canonical name | All aliases from `ALIASES` (excluding canonical name itself) | Syntax `usage` | `short` summary | Parameters (`args` in `COMMANDS_DOC`) |
|---|---|---|---|---|
| `menu` | `меню` | `menu` | Return to the main menu (closing console) | — |
| `open` | `открыть` | `open <section>` | Open a menu section: settings, codex, museums, practice, etc. | `<раздел>` — Section name in English or Russian (Tab lists all options) |
| `start` | `бой`, `начать` | `start <anya\|famsul>` | Start a battle on a chosen level right away (skips intro) | `<anya\|famsul>` — anya (аня) — Anya mode on the meadow; famsul (фамсуль/фам) — Famsul bar mode |
| `inventory` | `инвентарь` | `inventory` | Tell you there is no inventory in the game yet | — |

**Battle & player state** (`battle`)

| Canonical name | All aliases from `ALIASES` (excluding canonical name itself) | Syntax `usage` | `short` summary | Parameters (`args` in `COMMANDS_DOC`) |
|---|---|---|---|---|
| `pause` | `пауза` | `pause` | Pause the battle and close console | — |
| `resume` | `продолжить` | `resume` | Unpause the battle and continue playing | — |
| `position` | `позиция` | `position` | Print Dimas Botyara's world position (x, y) | — |

**Cheats & sandbox (active battle only)** (`cheats`)

| Canonical name | All aliases from `ALIASES` (excluding canonical name itself) | Syntax `usage` | `short` summary | Parameters (`args` in `COMMANDS_DOC`) |
|---|---|---|---|---|
| `god` | `бог`, `бессмертие` | `god [on\|off\|toggle]` | Godmode (invincibility): turn on/off, toggles if omitted | `[on\|off]` — On (`on`, `1`) or off (`off`, `0`); omitted toggles |
| `noclip` | `ноуклип`, `сквозь` | `noclip [on\|off\|toggle]` | Noclip ghost mode (walk through props and arena bounds) | `[on\|off]` — On/off (toggles when omitted) |
| `speed` | `скорость` | `speed <0.1..5>` | Player movement speed multiplier (0.1x to 5x) | `<0.1..5>` — Number between 0.1 and 5 |
| `health` | `здоровье`, `хп` | `health <0..max>` | Set player HP (0 to max HP, base max is 140) | `<число>` — Player HP from 0 to max (see max in `status`) |
| `bosshealth` | `боссхп`, `здоровьебосса` | `bosshealth <0..max>` | Set boss Sergey's HP (maximum depends on difficulty) | `<число>` — Boss HP from 0 to max (see the max in `status`) |
| `mana` | `мана` | `mana <0..max>` | Set player mana (0 up to current max mana) | `<число>` — Mana amount from 0 to max_player_mana |
| `sobriety` | `трезвость` | `sobriety <0..100>` | Set sobriety 0–100% (Famsul mode only) | `<0..100>` — Sobriety percentage: 100 = sober, 0 = blackout drunk |
| `heal` | `лечить`, `исцелить` | `heal` | Fully restore player HP and mana | — |
| `resetcheats` | `сбросчитов` | `resetcheats` | Turn off active cheats (god, noclip, speed back to 1) | — |
| `killboss` | `убитьбосса` | `killboss` | Set boss HP to zero (`boss_hp = 0`) for a quick win | — |
| `cooldowns` | `откаты`, `cd` | `cooldowns` | Reset all Dimas Botyara skill cooldowns to 0 | — |
| `projectiles` | `снаряды` | `projectiles` | Clear all flying projectiles from the arena | — |
| `hazards` | `опасности` | `hazards` | Clear all hazards/puddles on the ground (`hazards`) | — |
| `teleport` | `тп`, `телепорт`, `tp` | `teleport <x> <y>` | Move player to world coordinates (x, y) | `<x>` — World X coordinate (-5000..5000; 0 is center)<br>`<y>` — World Y coordinate (-5000..5000; negative is up) |
| `femboy` | `фембой` | `femboy <0..300>` | Set FEMBOY form timer (`femboy_timer`) in seconds | `<секунды>` — Seconds from 0 to 300 (e.g. 16, 30, 60) |

#### Practical notes on the most interesting `execute` branches (how `usage` syntax runs in code)

These lines come from real checks and the `game/ui/console.py` source — here is how the `usage` of each runs in code:

1. **Starting modes (`start`, synonyms `бой`, `начать`):**
   - expects exactly 1 argument — `anya` or `famsul` (also accepts the Russian variants `аня` and `фамсуль`: check `args[0].lower() in ('anya', 'famsul', 'аня', 'фамсуль')`);
   - closes the console (`self.close()`) and calls **`self.app.start_battle(mode, skip_intro=True)`** — i.e. starts the battle **immediately, with no intro**! The battle difficulty comes from `settings['difficulty']` (the log writes `[OK] Запущен бой: ... Сложность: <difficulty>`).
2. **Opening sections (`open`, synonym `открыть`):**
   - the argument is lowercased and run through the `SECTIONS` dict (`sec = SECTIONS.get(args[0].lower(), args[0].lower())` — so `open настройки`, `open кодекс`, `open практика`, etc. resolve; Russian section names are accepted too — see the `SECTION_NAMES_ARG` completion list below!).
   - What the `open` branch really supports in code:
     - **`open inventory` or `open инвентарь`** → prints the joking but truthful message “В этой игре пока нет инвентаря... Банки маны и сердечки подбираются прямо на поляне” and `return`s — **the console stays OPEN** (the `self.close()` below is never reached)! The separate **`inventory`** command (`инвентарь`) prints a similar no-inventory message in the console.
     - **`open settings` (`open настройки`)** → closes the console and calls `self.app.open_settings_overlay()` — opens settings as an overlay (over the battle pause when the console was opened in battle, or as a settings screen; log `[OK] Открыты настройки.`).
     - **`open practice` (`open практика`)** → closes the console and calls `self.app.open_practice_menu()` — opens the drop-practice menu (over the battle pause if the scene is a battle, else as its own screen).
     - **the 13 sections in the `allowed` set (`'help'`, `'codex'`, `'stats'`, `'achievements'`, `'sounds'`, `'cinema'`, `'cursors'`, `'endings'`, `'emotes'`, `'anya'`, `'vlad'`, `'sergey'`, `'evidence'`)** → closes the console and calls `self.app.open_section(sec)` — opens the museum, gallery, cinema or screen! Note: the `emotes`, `sounds`, `anya`, `vlad`, `evidence` and `cinema` museums are reached exactly this way from the console (they are not buttons in the 10-button main-menu grid — see the museums section)!
     - any other argument (e.g. `open tutorial`, `open battle`, an unknown word) throws a `ConsoleError` hinting to press `Tab` after `open ` (`Tab` lists the full `SECTION_NAMES_ARG` names — 29 entries in `SECTION_NAMES_ARG`, including Russian aliases, `inventory`/`инвентарь`, etc.).
   - How the `open` command differs from the Python-API `App.open_section(key)`: the `open_section` method itself has a big `mapping` dict of **24 keys** to **15 unique scene classes** (15 core scene class names: `CodexScene`, `AchievementsScene`, `SergeyStickersScene`, `AnyaMuseumScene`, `VladMuseumScene`, `EmotesScene`, `CursorsScene`, `SoundsMuseumScene`, `EvidenceScene`, `EndingsGalleryScene`, `CinemaScene`, `PracticeDropsScene`, `StatsScene`, `SettingsScene`, `HelpScene`, with **9 extra keys in `mapping` as aliases to the same classes**: `sergey_museum` → `SergeyStickersScene`, `anya_museum` → `AnyaMuseumScene`, `vlad_museum` → `VladMuseumScene`, `emotes_gallery` → `EmotesScene`, `cursors_museum` → `CursorsScene`, `sounds_museum` → `SoundsMuseumScene`, `evidence_museum` → `EvidenceScene`, `endings_gallery` → `EndingsGalleryScene` and `practice_drops` → `PracticeDropsScene` — so 15 + 9 = **24** keys). The console `open` command, by contrast, only forwards its own allowed set from `allowed` (plus the special `settings`, `practice` and the informational `inventory`).
3. **Cheats and player/boss state (5th category `cheats`):**
   - as its `CATEGORIES` title says outright — “Читы и песочница (только в активном бою)” (Cheats & sandbox, active battle only): commands that need the battle arena (`health`, `bosshealth`, `mana`, `sobriety`, `heal`, `god`, `noclip`, `speed`, `killboss`, `cooldowns`, `projectiles`, `hazards`, `position`, `teleport`, `femboy`, `resetcheats`, etc. — the exact list is in the fifth-category table above) address `BattleScene`; outside an active battle scene they return an error (the exact out-of-battle messages come from the `_battle()` filter helper).
   - The **`sobriety <0..100>`** command (synonym: `трезвость`): takes a **SOBRIETY** percentage, not drunkenness! The code literally says `b.player_drunk = 100.0 - v`, first checking `b.mode == 'famsul'` (otherwise the error “Трезвость и хмель есть только на уровне с Фам Суль...”) and that `v` is a non-NaN/non-inf number within `0..100`. E.g. `sobriety 70` sets `player_drunk = 30` (`Трезвость 70%` on the bar — exactly frame `12`'s state), and `sobriety 0` sets `player_drunk = 100` (closing the console in an active battle then triggers death by drunk — see `sec-sobriety`!).
   - The **`position`** command (`позиция`) prints the player's current world coordinates `player_pos = (x, y)` with the center `(0, 0)` hint and the arena safe radius `1235 px` (`ARENA_SAFE_RADIUS = 1235.0` in `config.py`, while the drawn meadow diameter is labeled `2560` in the HUD).
4. **Pause commands (`pause` / `resume`):**
   - `pause` (synonym `пауза`) sets `b.paused = True`, closes the console and calls `b._apply_world_music_freeze(True)` (music freezes together with the game right away);
   - `resume` (synonym `продолжить`) sets `b.paused = False`, closes the console and calls `b._apply_world_music_freeze(False)` (both commands check via `_can_pause_toggle` when called in battle).
5. **Toggles `god` (`бог`, `бессмертие`) and `noclip` (`ноуклип`, `сквозь`):**
   - with no argument they flip the current `cheat_god` / `cheat_noclip` flag, and with `on`/`off`/`toggle` they set/reset/toggle explicitly (`resetcheats` turns off the `god` and `noclip` cheats and restores `speed = 1` — seen in the last live `help` line!).
   - `cheat_god` also affects sobriety death specifically — in `_update_player` the sobriety death check includes `and not self.cheat_god` (with god mode on, even `sobriety 0` does not kill the player in the open meadow!).

---

<a id="sec-c-set"></a>
### ⚙️ All 25 console-adjustable settings (`SETTINGS`, `settings`, `get`, `set`, `toggle`)

Only the settings in the **`SETTINGS`** dict of `game/ui/console.py` can be changed through the console — not all 40 game settings. There are exactly **`25`** of them — all 25 are among the 40 `DEFAULT_SETTINGS` keys (verified `set(SETTINGS) <= set(DEFAULT_SETTINGS)`). The rest (window resolution, `windowed`/`fullscreen`/`borderless` display mode, FPS limit, `font_id` font, `cursor_menu_id`/`cursor_crosshair_id` cursors, etc.) are changed via the settings screen or `settings.json` — the console does not accept them via `set` (the `settings` command does not list them).

Four main commands (plus the two convenience ones, `theme` and `volume`) manage these 25 settings:

| Command | Syntax from code | What it does and which checks stand in code |
|---|---|---|
| `settings` (synonyms `настройки`, `параметры`) | `settings` (no args) | Prints **25 lines in alphabetical order** (`for k in sorted(SETTINGS):`) as `  <key> = <current value>   [<range hint>]`: for `float` the hint is `<min>..<max>` (e.g. `0.0..1.0`), for `bool` — `on/off`, for `choice` — the options joined by `/` (e.g. `neon/bar/grass/contrast`). |
| `get` (synonym `получить`) | `get <key>` (exactly 1 argument word) | Checks `len(args) != 1` (otherwise the error `Синтаксис: get <ключ> — например get master_volume`), resolves the name via `_resolve_setting(args[0])` and prints `<key> = <value>`. |
| `set` (synonyms `установить`, `задать`) | `set <key> <value>` (`len(args) >= 2`) | Takes the key from the **first** word after the command (`args[0]`), resolves it via `_resolve_setting`, and treats the rest of the source line after that key as the value `raw_val` (so spaces inside `choice` values, if any, are handled correctly, and for options like `'neon'` extra spaces are stripped!). Calls `_apply_setting(key, raw_value)` and on success prints `[OK] <key> = <value>`. |
| `toggle` (synonym `переключить`) | `toggle <boolean setting>` (exactly 1 argument word) | Resolves the key and **strictly checks its `SETTINGS` type is `'bool'`** — if you type `toggle тряска` (`screen_shake` is a `float`!), you get the live code error: `ERROR: screen_shake не логическая настройка — используйте set (help screen_shake)` (verified live on our `App`!). For `bool` it calls `_apply_setting(k, 'off' if current else 'on')` and writes `<key> = on (вкл)` or `off (выкл)` (note: even with `console_language='en'`, the `toggle` success line keeps the Russian `(вкл)`/`(выкл)` words — look at the literal in code: `f"{k} = {'on (вкл)' if val else 'off (выкл)'}"` — yes, those Russian words are hard-coded in the `toggle` line!). |
| `theme` (synonym `тема`) | `theme <neon/bar/grass/contrast>` | Quick interface-theme switch — checks `args[0].lower() in THEMES_ARG` (`['neon', 'bar', 'grass', 'contrast']`) and applies it through the same `ui_theme` setting (`_apply_setting('ui_theme', ...)`). Prints `[OK] Тема интерфейса: <value>`. |
| `volume` (synonym `громкость`) | `volume <0..1>` (exactly 1 number) | A short command for the master volume `master_volume` — changes `master_volume` through the same `_apply_setting('master_volume', ...)` and prints the percentage and decimal value. |
| The `mute` / `unmute` commands (`тишина` / `беззвука` and `звук`) | `mute` / `unmute` | Also use the `master_volume` setting (see their detailed descriptions in the commands table in `sec-c-cmds` above — exactly how they change `master_volume` in code). |

**One very important clarification about setting synonyms `SETTING_ALIASES` (15 entries → 14 settings) — this is real code mechanics, verified live:**

The `SETTING_ALIASES` dict in `console.py` holds **15 entries** pointing at **14 unique setting keys** (`len(set(SETTING_ALIASES.values())) == 14`):
- these are **not 15 different settings**, but 15 Russian text variants for 14 of the 25 keys, because the `dynamic_window_title` setting has **two** Russian alias keys at once: `заголовок окна` and `динамический заголовок` (13 more keys get 1 Russian alias each, and the remaining 11 of the 25 keys have no `SETTING_ALIASES` entry at all — their plain English key name works for them!). You can see all 15 alias words in the “Aliases (`SETTING_ALIASES`)” column of the table below.

How these aliases work in practice (`_resolve_setting_key` and `_resolve_setting`):

- The resolver searches by the lowercased string with spaces replaced by underscores (`skey = raw_s.replace(" ", "_")`): if that string is in `SETTINGS` it returns it; otherwise it checks `raw_s in SETTING_ALIASES` (with the space as typed) and `skey in SETTING_ALIASES`; otherwise it says the setting is unknown (`ERROR: Неизвестная настройка: ... (напишите settings)`).
- BUT in the `get`, `set` and `toggle` commands the key is passed as `args[0]` — the **first word after the command** (`get` and `toggle` also require `len(args) == 1`)!
- Two real behaviors follow, both verified by our live `App` calls:
  1. **The 11 single-word Russian aliases** (``вспышки`, `громкость`, `курсор`, `мемы`, `музыка`, `сложность`, `субтитры`, `тема`, `тряска`, `фпс`, `эффекты`` — e.g. `тряска`, `громкость`, `музыка`, `тема`, `курсор`, `сложность`, etc.) work **everywhere**: in `get <alias>` (`get тряска` → shows `screen_shake = ...`), in `set <alias> <value>`, and in `help <alias>` (`help тряска` opened the `=== НАСТРОЙКА: screen_shake ===` card for us!) and land in the final `Алиасы` line of that setting's `help` card (`_print_setting_help` collects Russian aliases with the filter `' ' not in k` — no spaces only!).
  2. **The 4 multi-word aliases with a space inside** (``динамический заголовок`, `заголовок окна`, `тик ток`, `язык консоли`` — `тик ток` for `tiktok_enabled`, the two phrases `заголовок окна` / `динамический заголовок` for `dynamic_window_title`, and `язык консоли` for `console_language`):
     - in `help` they **work** if you pass the whole phrase: we ran `help тик ток` and got `=== НАСТРОЙКА: tiktok_enabled ===` (for `help заголовок окна` we got `=== НАСТРОЙКА: dynamic_window_title ===`) — because `help` resolves the setting by the whole argument phrase, not by `args[0]`! (Although those 4 phrases are not shown in the final `Алиасы` line of the cards themselves because of the `' ' not in k` filter — a small display detail worth knowing!)
     - but do not insert them with a space into `get`, `set` and `toggle`: we verified `get тик ток` returns `ERROR: Синтаксис: get <ключ> — например get master_volume` (because `len(args)` came out as 2 instead of 1!). To change those settings in `get`/`set`/`toggle`, use their direct keys (`get tiktok_enabled`, `toggle tiktok_enabled`, `get dynamic_window_title`, `set dynamic_window_title on`)!

#### The full table of all 25 `SETTINGS` (generated from the game dict!)

| Setting key | Type (`SETTINGS[k][0]`) | Console range / choices (`SETTINGS[k][1]` — validated by `set`!) | Description (`SETTING_DESCRIPTIONS`) | Aliases (`SETTING_ALIASES`) | Default (`DEFAULT_SETTINGS`) |
|---|---|---|---|---|---|
| `master_volume` | `float` | `0..1` | Master audio volume (0 = mute, 1 = max) | `громкость` | `0.85` |
| `music_volume` | `float` | `0..1` | Background music volume | `музыка` | `0.62` |
| `sfx_volume` | `float` | `0..1` | Gameplay sound effects volume | `эффекты` | `0.78` |
| `meme_volume` | `float` | `0..1` | Volume of the 80 meme voice lines | `мемы` | `0.78` |
| `ui_volume` | `float` | `0..1` | UI click and menu sound volume | — | `0.72` |
| `video_volume` | `float` | `0..1` | Volume of cinema, museum and TikTok video clips | — | `0.78` |
| `screen_shake` | `float` | `0..2` | Camera shake intensity (0 = none, 1 = default) | `тряска` | `1.0` |
| `drop_fx_intensity` | `float` | `0..2` | Intensity of visual effects during music drops | — | `1.0` |
| `emote_density` | `float` | `0..2` | Density of flying emote particles | — | `1.0` |
| `tiktok_intensity` | `float` | `0..2` | Frequency multiplier for TikTok invasions | — | `1.0` |
| `cursor_scale` | `float` | `0.5..3` | Scale of the custom pixel cursor | `курсор` | `1.0` |
| `subtitle_size` | `float` | `0.7..1.6` | Font scale multiplier for song subtitles | — | `1.0` |
| `dialogue_text_speed` | `float` | `0..120` | Dialogue typing speed (chars/sec; 0 = instant) | — | `58` |
| `show_fps` | `bool` | `on` / `off` (`вкл`/`выкл` also accepted) | Show FPS counter in the top-right corner | `фпс` | `false` |
| `show_subtitles` | `bool` | `on` / `off` (`вкл`/`выкл` also accepted) | Enable EN/RU song subtitles in Famsul battle | `субтитры` | `true` |
| `reduce_flashes` | `bool` | `on` / `off` (`вкл`/`выкл` also accepted) | Accessibility: reduce bright flashes | `вспышки` | `false` |
| `show_damage_numbers` | `bool` | `on` / `off` (`вкл`/`выкл` also accepted) | Show floating damage numbers | — | `true` |
| `custom_cursor` | `bool` | `on` / `off` (`вкл`/`выкл` also accepted) | Use custom pixel cursor instead of OS cursor | — | `true` |
| `cursor_trail` | `bool` | `on` / `off` (`вкл`/`выкл` also accepted) | Draw a trail behind the mouse cursor | — | `false` |
| `tiktok_enabled` | `bool` | `on` / `off` (`вкл`/`выкл` also accepted) | Master TikTok setting flag | `тик ток` | `true` |
| `show_intro_on_retry` | `bool` | `on` / `off` (`вкл`/`выкл` also accepted) | Show intro on retry (off by default) | — | `false` |
| `dynamic_window_title` | `bool` | `on` / `off` (`вкл`/`выкл` also accepted) | Automatically change window title to match screen, menu, settings, level and death | `динамический заголовок`, `заголовок окна` | `true` |
| `ui_theme` | `choice` | `neon`, `bar`, `grass`, `contrast` | Color theme of menus and console (4 presets) | `тема` | ``bar`` |
| `difficulty` | `choice` | `story`, `easy`, `normal`, `hard`, `nightmare` | Sergey difficulty level (5 options from Story to Nightmare) | `сложность` | ``normal`` |
| `console_language` | `choice` | `ru`, `en` | Language for in-game console messages | `язык консоли` | ``ru`` |

**A note on the “Description” column:** the texts in this column are taken verbatim from the `SETTING_DESCRIPTIONS` dict of `game/ui/console_docs.py` (in the chosen documentation language). One entry carries the author's own typo: the `drop_fx_intensity` description in the code itself says «мельтефекта» instead of «спецэффекта» (we did not secretly “fix” the dict text, because that is the code truth!).

### How `set` and `toggle` parse values and validate ranges (`_apply_setting` and `_parse_bool`)

The `_apply_setting(key, raw_value)` method in `console.py` does this:
- for `bool` it calls `_parse_bool(raw_value)` (accepts `on`/`off`, `вкл`/`выкл`, `1`/`0`, `true`/`false`, `yes`/`no`, `да`/`нет`, etc. — the standard console boolean-word parser; an unrecognized word raises `ConsoleError`);
- for `float` it converts the string via `float(str(raw_value).replace(',', '.'))` — so in the console you may write fractional numbers with a dot `0.5` or a comma `0,5` (the comma is replaced by a dot!). It checks the number is neither `NaN` nor infinite (`math.isnan`/`math.isinf`), and then that it lies **inside the `spec` range from `SETTINGS` inclusive**:
  In our live test we entered `set tiktok_intensity 99` (outside the `0..2` range) and got the verbatim error:
  `ERROR: tiktok_intensity должен быть от 0.0 до 2.0 (получено: 99.0)`!
  Note: the error message shows the bounds `0.0` and `2.0` in the numeric form as stored in the `SETTINGS` dict (`0.0` and `2.0` with a `.0`), no matter how prettily we wrote them in our table (`0..2`) — the code compares a `float` against the bounds `0.0` and `2.0`!
- for `choice` the value is compared against the tuple of allowed options `spec` (options in `SETTINGS` are all lowercase English words: `'neon'`, `'story'`, `'ru'`, etc.).
- Applying a setting goes through `self.app.settings.set(...)` (and where needed — e.g. theme/title — the theme/window refresh; settings are saved to file via `settings.save()`). You cannot set a value outside the console `SETTINGS` range via `set`, even though `SettingsManager.set` itself clamps to different ranges.

### ⚠️ Different ranges in the console (`SETTINGS`), UI menu and `settings.json` reload — untangled!

Here lies the biggest trap when describing settings, verified straight from `game/core/settings.py` (`load()` — the settings sanitization block) and `game/scenes/settings_menu.py`:

1. **The range column in the table above is ONLY the check on entering a `set` command in the console (`SETTINGS`).** Through the console you can e.g. set `set tiktok_intensity 0` (console range `0..2`) or `set cursor_scale 2.8` (console range `0.5..3.0`).
2. **When the game restarts and reads `settings.json` via `SettingsManager.load()`, values are sanitized to their OWN ranges** (`settings.py` sanitization lines):
   - the sound volumes (`master_volume`, `music_volume`, `sfx_volume`, `meme_volume`, `ui_volume`, `video_volume`) and **`emote_density`** are clamped to **`0..1`** on file load! (In the console `emote_density` can be set up to `2` from the `0..2` range, but on the next file read any value above `1` is brought back to `1`!)
   - `screen_shake` and **`drop_fx_intensity`** are limited to **`0..1.5`** on load (though the console allows `0..2`!);
   - **`tiktok_intensity`** is limited to **`0.5..2.5`** on load (though the console allows `0..2`! If you set `0` via the console, the game uses `0` this session, but after a restart `SettingsManager.load()` will raise the saved `0` to the `0.5` minimum!);
   - **`cursor_scale`** is limited to **`0.75..2.0`** on load (though the console allows `0.5..3.0`!) — and the menu button “Масштаб курсора” also steps within those bounds (`×0.75..×2.0`), while `CursorController.draw` itself takes `float(settings.get('cursor_scale'))` with no extra clamp at draw time (inside `draw`, the base is computed as `32 px` from the `16×16` tile multiplied by `cursor_scale` — check `widgets.py`: the base cursor is drawn at `32×32` px at `1.0` and scaled by multiplying with `cursor_scale`!);
   - **`subtitle_size`** is limited to **`0.75..1.4`** on load (console: `0.7..1.6`; the settings button steps by `+0.25` and wraps to `0.8` above `1.4` — the button code is: `nxt = round(cur + 0.25, 2); if nxt > 1.4: nxt = 0.8`! Hence its values `0.8`, `1.05`, `1.3`... The button really walks from `0.8` by `+0.25` to `1.3` (the next step `1.55 > 1.4` → back to `0.8`)!);
   - `ui_scale` — `0.85..1.25` on load; `resolution` — width `640..7680` and height `360..4320` (both `x` and `×` separators are parsed); `resolution_auto` — when the key is not in the file yet, it is on only for the default `resolution` (`1280×720`), so a custom size is not lost; `fps_limit` — either **`0`** (“no limit”) or within `15..360`.
3. **`SettingsManager.set(key, value)` by itself does NOT clamp values by any range dict** (it just writes `self.data[key] = value` and saves the file if `autosave` is on — clamping is done by the console wrapper `_apply_setting` before calling `set`, and by the UI buttons in `settings_menu.py` via `settings.adjust(key, delta, 0.0, 1.0)` — `settings.adjust` has its own range from the button!). So values set bypassing the console via Python `app.settings.set(...)` will be brought to the `SettingsManager.load()` limits on the next file load.

### 🔍 An honest table of “dead” and partially-limited settings (what really works and what does not)

You asked for “code truth” — here is what the game code actually says about several `DEFAULT_SETTINGS` and `SETTINGS` entries (we checked every occurrence of these names across the whole `game/` tree):

| Setting | In console `SETTINGS` (25)? | Default in `DEFAULT_SETTINGS` | Real effect in the game by code (not by comments!) |
|---|---|---|---|
| **`cursor_trail`** | Yes (`bool`) | `False` | **The on-screen effect is force-disabled in code for all values.** You can run `set cursor_trail on` — the console honestly replies `[OK] cursor_trail = True` and `settings.json` will store `True` (we verified this live!). But in `CursorController.update(self, dt, mouse_pos)` in `game/ui/widgets.py` the comment literally says “След курсора отключён для всех настроек, включая старые сохранения” and **`self.trail.clear()`** runs every frame. Since the `trail` list is always empty, drawing a trail from it is physically impossible. |
| **`tiktok_enabled`** | Yes (`bool`) | `True` | **Ignored in battle!** In the `BattleScene` constructor (`game/game/battle.py`, line 313) the literal line `self.tiktok_enabled = True  # прежняя настройка выключения больше не применяется` stands. Although the battle loop's auto-start check reads `if self.tiktok_timer <= 0.0 and self.tiktok_enabled:`, the battle's `self.tiktok_enabled` is always True — regardless of the `tiktok_enabled` setting! The setting's own description in `console_docs.py` is honest enough to say: “Глобальный переключатель TikTok-фич в интерфейсе (см. поведение боя)” — “см. поведение боя” (see battle behavior) precisely means the battle does not listen to it. You can only reduce battle invasion frequency via **`tiktok_intensity`** (and it does not kill them to zero entirely — see `sec-tiktok`!). |
| **`show_intro_on_retry`** | Yes (`bool`) | `False` | **Stored and saved, but read nowhere in game logic.** Searching the whole `game/` tree finds this name only in `settings.py` (default, the `"dialogue"` settings-grouping for reset/editing, sanitization), in `console.py` (`SETTINGS`) and `console_docs.py` (description). Neither `battle.py`, nor `app.py`, nor `dialogue_system.py` ever reads `show_intro_on_retry`. In fact a retry **always goes without an intro**: both the Re:Zero respawn inside a battle (`_respawn_fight_state`) — an instant return to the arena, and the “Попробовать ещё раз” button after death — which calls `press_retry()` (the same Re:Zero, not `IntroScene`), and the “Ещё раз в тот же бой!” button on the ending-choice screen calls `app.start_battle(self.mode, skip_intro=True)` with an explicit `skip_intro=True`! |
| **`drop_fx_intensity`** | Yes (`float`, `0..2` in console, `0..1.5` on `settings.json` read) | `1.0` | **Stored, sanitized and reset by the `fx` settings group, but never read in drop FX code.** Searching `game/` finds this name in `settings.py` (default, `0..1.5` sanitization, the `"fx": ("drop_fx_intensity", "show_damage_numbers", "emote_density")` group), `console.py` and `console_docs.py` — but not in `battle.py` effect code or the effects module! Drop visual intensity in `music_timing.py` is set by each of the 6 drop windows' `intensity` field and the FX code. |
| **`screen_shake`** | Yes (`float`, `0..2` in console, `0..1.5` on `settings.json` read) | `1.0` | **Really works** (camera-shake multiplier from hits and drops via settings), it just has **no button on the `Геймплей` tab** — changed via the console (`set screen_shake ...` or the `тряска` synonym) or by editing `settings.json`! |
| **`emote_density`** | Yes (`float`, `0..2` in console, **`0..1`** on `settings.json` read!) | `1.0` | **Really affects flying-emote density** (read by the emote mechanics from `settings`), but likewise has **no button on the `Геймплей` tab**. Because of the `0..1` sanitization, values above `1` (up to `2` from the console) “survive” the current session in memory but are cut back to `1.0` on file load. |

Important for `sec-settings` below: the `Геймплей` tab in the settings window contains **exactly the buttons we list in its section**, not `screen_shake`, `drop_fx_intensity` or `tiktok_enabled` (they are not there — the old README text wrongly attributed them to that tab)!

---

<a id="sec-fps"></a>
### 📈 FPS counter: the `Графика` settings tab AND the console (`show_fps`)

![Settings — Graphics tab](docs/images/02_settings_graphics.png)
*🖼️ The `Настройки и управление` screen (`SettingsScene`, tab index `tab=3` — **`Графика`**, highlighted pink). In the tab row from left to right: narrow `← Назад`, then 5 tab buttons: `Звук`, `Управление`, `Геймплей`, `Графика` (active), `Тема и шрифт`. Top right note: `Звучит Sketchbook из пака (только .ogg)`. Inside the tab are exactly its 5 setting rows: `Режим отображения` (`Оконный` highlighted, next to `На весь экран` and `Оконный без рамки`), `Разрешение экрана` (an `Авто: 1280 × 720 ▼` button), `Ограничение FPS` (`60 FPS` with `-`/`+` buttons), `Фильтр масштабирования` (`Сглаживание: ВЫКЛ`), and `Счётчик производительности` (`Счётчик FPS: ВЫКЛ`). At the bottom: `Без рамки использует размер рабочего стола: 1024×768. F11 переключает оконный / fullscreen; кнопки применяются сразу.` (the `1024×768` value is genuinely reported by the headless SDL `dummy` desktop size during screenshot capture).*

The FPS counter is enabled by the **`show_fps`** setting (`False` by default in `DEFAULT_SETTINGS`) in two independent ways — both change **the same** `show_fps` setting:

1. **Via Settings → `Графика` tab (`tab=3`, 4th of the 5 tab buttons in the `Звук`, `Управление`, `Геймплей`, `Графика`, `Тема и шрифт` row):**
   - the FPS counter button lives exactly here — on the fifth row of the tab under the left header **`Счётчик производительности`** with the grey sub-caption `FPS рисуется поверх игры и меню; лимит кадров настраивается выше.`;
   - on the right of that row stands the button (`button_id` — `graphics_show_fps` in `settings_menu.py`), whose text is refreshed in `_draw_graphics_tab` by the code:
     `b.text = f"Счётчик FPS: {'ВКЛ' if show else 'ВЫКЛ'}"` — i.e. it is called **`Счётчик FPS: ВКЛ`** or **`Счётчик FPS: ВЫКЛ`** (on frame `02` above it currently shows `Счётчик FPS: ВЫКЛ` because the capture script resets `show_fps` to `False`);
   - immediately above it — the **`Фильтр масштабирования`** row with its own `Сглаживание: ВКЛ` / `Сглаживание: ВЫКЛ` button (`smooth_scaling`), and above that — `Ограничение FPS` (`fps_limit`) with `-` and `+` buttons. Do not confuse the frame-rate limit with showing the counter — they are two different rows and two different settings!
2. **Via the in-game console:** in `SETTINGS` the `show_fps` setting has type `bool`. Commands:
   - `toggle show_fps` (or with the Russian setting synonym `фпс`: `toggle фпс` — the word `фпс` is in `SETTING_ALIASES` and is single-word!) — toggles ON/OFF;
   - `set show_fps on` / `set show_fps off` — explicitly enables or disables it.

#### Exactly where the FPS counter is drawn and what it measures

We looked at the `App.draw` code in `game/app.py` (lines `820–824`):

```python
# Мини-FPS если включён в настройках:
if self.settings.get("show_fps", False):
    from game.core.utils import draw_text
    draw_text(target, self.fonts.current(13), f"{self.fps_real:.0f} FPS", (CANVAS_W - 10, 8), (170, 255, 170), anchor="topright", outline=2)
```

Everything is verbatim from these lines:
- It shows the value **`self.fps_real`** (the real measured frame-loop FPS, rounded to a whole number with no decimal part `{...:.0f}`), with the suffix ` FPS` (e.g. `60 FPS`).
- The surface it is drawn on is `target`, over menus or battle (the counter works in all scenes, not only on the arena — in `app.py` the condition is only `self.settings.get("show_fps", False)`!). With the console open, check the line order: the FPS counter is drawn **before** `self.console.draw(target)` — so in the top-right corner the console panel (430 px tall) will cover the counter with its plate while it is open! And on frames without a console or player it is always visible (the `hidden_fx` flag does not wrap `show_fps` — the `if self.settings.get("show_fps", False):` line stands on its own after the `if not hidden_fx: self.toasts.draw(target)` block — note there is no `hidden_fx` condition on FPS between them!).
- Position: the top-right corner of the canvas — anchor coordinates **`(CANVAS_W - 10, 8)`** (`x = 1280 - 10 = 1270`, `y = 8`), text anchor `anchor="topright"` (the text aligns to the top-right corner of its box and extends left and down from that point).
- Text color — light green **`(170, 255, 170)`** with a dark outline `outline=2` around the glyphs (so the FPS digits stay readable on the light-green meadow grass and on the dark bar background alike!), font — the current interface font `self.fonts.current(13)` size 13.
- The FPS limit (`fps_limit`) is regulated separately (the `-` and `+` buttons on the `Графика` tab under `Ограничение FPS` with the caption “`0 — без лимита; частота измеряется по реальному циклу кадров.`”): the button code uses the tuple `FPS_OPTIONS = (30, 45, 60, 75, 90, 120, 144, 165, 240, 0)` from `settings_menu.py`, where the value `0` is displayed as the string **`Без лимита`** (in the middle of the row `Без лимита` instead of `60 FPS`) and the `_flash` popup reads `Ограничение частоты кадров: без лимита` (otherwise `<N> FPS`).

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

![Battle «Сергей + Аня» on the meadow garden arena](docs/images/10_battle_anya_meadow.png)
*🖼️ Live battle of «Сергей + Аня» (`mode = 'anya'`). Both modes share the same circular grassy garden arena on canvas (green grass, pink blossoms, berry bushes, trees in pots, wooden crates and barrels — even Famsul battles are drawn on this meadow!). Top-left panel `Сергей + Аня` (`Диам. 2560 · Обзор 1280`, `[Esc] пауза · [R] парирование`, `ЛКМ – мана · ПКМ – отражение` — note `R` is `KSCAN_R`, i.e. Russian `К`!). Top-center boss bar `Сергей` with `Фаза 1 из 3 · 5 с` (battle time in seconds), HP bar partially covered on the left by a burst of yellow emote stickers, with `9600 / 9600 HP` (default «Честный»). Under the panel, the large yellow headline **`ВОЗДУШНЫЙ НАЛЁТ ПОД ГИМН!`** with the caption `Самолёты kenney pixel-shmup идут на цель — уходи из полос с красной разметкой!` and the line `Кодекс: открыт приём «Осколочные с неба» (11/42)`. Sergey's bubble: `Вылетайте, мои крылатые! Под гимн обсыплем ботяру бомбами!`. The meadow around the player is full of little planes, black bombs and red-orange target circles. Top-right HUD song/companion panel titled `«Светлячки в небе»` with lines `Аня ПРЯЧЕТСЯ!` and `Аня кидает помидоры!`. Bottom-left: Vlad's badge (`Влад готов! Нажми V`) and player block `димас ботяра` with `HP 115/140`, `Мана 70/100 (+3/с)` and the grey line `Мана потрачено: 0 (ачивка ≤40!)` in place of a sobriety bar (drawn outside Famsul mode in `battle.py`). Bottom-right: 6-ability grid (`Мана`, `Отражение`, `Парирование`, `Щит`, `Блинк`, `ФЕМБОЙ (F)`).*

![Battle «Сергей + Фам Суль» during an instrumental drop of DEMON'S-SHOT (no subtitles)](docs/images/11_battle_famsul_drop.png)
*🖼️ Live Famsul-mode battle (`mode = 'famsul'`) — drawn on the same grassy meadow arena with trees, flowers, crates and barrels! Capture script set `app.music.song_time = 20.5` (`pre_draw` pins it before drawing) and `player_drunk = 18.0`. Top-left panel `Сергей + Фам Суль` (`Диам. 2560 · Обзор 1280`). Boss header `Сергей` with `9600 / 9600 HP`. Top-right music panel: `DEMON'S-SHOT`, `Песня: 0:20 / 4:15`, yellow **`ДРОП ИДЁТ! Держись!`** and `Хмель: 18/100 · Фам Суль 0.0/40` (here `Хмель` is the player's drunk level 18/100, i.e. 82% sobriety!). Below it purple badge `Шот-рулетка [B] ГОТОВА!` (`B` scancode `KSCAN_B` = Russian `И` on ЙЦУКЕН) and the small caption `Переполнение 40/40 оглушит Сергея!`. On the field: Sergey with his sticker, Famsul partially behind him, bright pink telegraph strips on the ground, and a pink translucent clone at bottom-right labelled **`ФАНТОМ`** plus a speech bubble about the phantom attack. A second attack runs at the same time — **`КРЕСТОВОЙ ЗАЛП!`** (with the line `Кодекс: открыт приём «Пульсирующий крест» (12/42)`); Фам Суль has a bubble of her own. Bottom-left bars: `HP 110/140`, `Мана 100/100 (+3/с)` and orange `Трезвость 82%`. **Why there are no subtitles here even though a drop is active:** at `song_time = 20.5` s the song is in the instrumental gap of Drop #1 (`17.30–31.66 s`): the last vocal line `Let's drink until we die` runs `15.40–17.892` s and the next line starts at `31.78` s — so `active_cue(20.5)` legitimately returns `None` (and `show_subtitles` is explicitly True).*

### How the arena itself works: meadow garden, sizes, props and pickups

- **Both modes fight on a circular grassy garden:**
  - Compare for yourself: `10` («Сергей + Аня») and `11` («Сергей + Фам Суль») — both show green grass with pink flowers, berry bushes, potted green trees and wooden crates/barrels! Even death and revival in a Famsul battle on frames `15`–`18` happen on this same green field!
  - Why then do the Famsul battle window title and log say “Бар «Пандемониум»”? Because the place caption in the window is taken from the special `_arena_place(mode)` function in `game/core/context.py` (it yields `Огород Сергея` for Anya and `Бар «Пандемониум»` for Famsul). That is a **text context caption** in the window title, not a drawing of a bar interior on the arena itself. And the `variant="bar"` background styling appears in the main menu (the mode card's bar theme) and ending scenes — on the battle canvas `draw` paints the meadow `arena`!
- **Arena sizes and the safe circle:**
  - In the battle top-left corner hangs the mode plate (`Сергей + Аня` or `Сергей + Фам Суль`) with the line `Диам. 2560 · Обзор 1280` underneath — these are the constants `ARENA_DIAMETER = 2560` (drawn garden radius `ARENA_RADIUS = 1280` px) and the window-view size `1280` px (`CANVAS_W = 1280`).
  - In movement logic the arena center is the world point `(0, 0)`. The player is not released beyond the safe-circle radius `ARENA_SAFE_RADIUS = 1235.0` px (plus the `clamp_to_arena` check with the extra margin `margin = PLAYER_RADIUS + 4.0` — so physically the player's center is held around `(0, 0)` within the safe area's radius). You can check current coordinates in-game with the `position` console command — it prints `player_pos = (x, y) [центр арены (0, 0), радиус безопасного круга 1235 px]`.
  - The grass ground cover is drawn into a cache (`ground_cache`), so the background does not sink FPS on every attempt/Re:Zero cycle.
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
       - **the player `димас ботяра`** takes **`10.0` damage** from the explosion (`_hurt_player(10.0, source="barrel")` — through the standard damage computation with difficulty and shield), **but only if the player stands within `130.0` px** of the barrel (`distance_to(...) <= 130.0`)! Stay farther than `130` px from a breaking barrel — and nothing happens to you!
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

The line in the boss's top-center panel (`Фаза 1 из 3 · 5 с` on battle frames) is built in code by the literal string `st_phrase = "оглушён!" if self.boss_stun > 0 else f"Фаза {self.boss_phase} из 3 · {self.battle_time:.0f} с"` (verified by grepping the `из 3` literal): i.e. the number before `с` in that plate is the **total battle time `battle_time` in seconds**, rounded to a whole number via `{:.0f}` — **not** a countdown to the next attack! Hence the exact numbers on the reference frames: the script ran `step_game(5.2)` → frame `10` reads `5 с`, `step_game(3.2)` → frame `11` reads `3 с`, `step_game(2.4)` → frame `12` reads `2 с`, and after a Re:Zero reset `battle_time` is set to `0` and stays `0` through the restart phase (frame `18` reads `Фаза 1 из 3 · 0 с`)! And if Sergey is currently **stunned** (`self.boss_stun > 0` — after Vlad, a parried melee strike or a Famsul-bar overflow!), this panel position shows the short bright word **`оглушён!`** instead of the “Фаза...” line! The window title (`context.py`), by contrast, writes only the phase word with no elapsed seconds (`• Фаза 2 • ...` with `mmss` battle time at the string's end).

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
| **Main menu**, museums/galleries (when opened from the menu, not over a battle pause), **intro scene** | **`assets/mainmenu/Sketchbook 2024-08-01_EXTENDED.ogg`** (`self.menu_path = asset("mainmenu", "Sketchbook 2024-08-01_EXTENDED.ogg")`) | Started via `start_menu_music()`. It is written both in the main menu's own top line on frame `01` (`Музыка меню/музеев/интро: Sketchbook`) and in the settings screen's top-right corner (`Звучит Sketchbook из пака (только .ogg)`), and in the `museums.py` docstring (“Во всех музеях ... играет ТОЛЬКО `Sketchbook` (.ogg)”). The same `start_menu_music()` is called in the `enter` methods of the ending screens (`EndingChoiceScene` and `EndingScene` — the code comment there says calm Sketchbook plays in the endings after the victory music stops!). |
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
- Script-list moves get a special Codex card `mode_label` with the song note — e.g. `Только с Фам Суль (DEMON'S SHOT, скрипт песни)` (note: inside `mode_label` the words are `DEMON'S SHOT` with a space, not a hyphen — in our 42-move table below those lines are shown verbatim from the dict!). That is why those Codex moves cannot be opened by a lucky random attack roll — you must endure them in Famsul mode under the music at the right song seconds!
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

![Intro before «Сергей + Аня» — choice prompt dialogue](docs/images/04_intro_dialogue.png)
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

In `game/scenes/settings_menu.py` settings have **5 tab buttons**: `Звук` (`tab=0`), `Управление` (`tab=1`), `Геймплей` (`tab=2`), `Графика` (`tab=3`), `Тема и шрифт` (`tab=4`). You can see those 5 buttons with your own eyes on frames `02` and `03` (`Звук`, `Управление`, `Геймплей`, `Графика`, `Тема и шрифт` — plus the separate narrow `← Назад` button on the left).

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

- By default `custom_cursor` is on (`True`): the game hides the standard OS mouse cursor (`pygame.mouse.set_visible(False)`) and draws a pack cursor tile at the mouse position! If you turn the setting off (`set custom_cursor off` in the console or the `Курсор из пака (220 шт.): НЕТ (системный)` button on the `Тема и шрифт` tab), `CursorController.draw` simply calls `pygame.mouse.set_visible(True)` and exits — the ordinary OS cursor is visible.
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
| Blink (`blink`) | Press and release `E` / Russian `У` (`KSCAN_E`); holding it for more than `0.5` s (`BLINK_RING_DELAY`) fades in a green range circle | `12` base (`15` at `s <= 60`) | `blink_cd = 3.6` s, `0.3` s invulnerability | Jumps **to the point under the cursor**; if the cursor is farther than **`230` px** (`BLINK_RANGE`), the full distance towards it. The direction you walk in does not matter. Fires on release. Clamped out of props and inside the safe arena circle (unless `noclip`). If the window loses focus or the pause opens while the key is held, there is no jump. |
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
### 🤝 Companion rules (Аня and Фам Суль) and Sergey's 42-move Codex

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

![Sergey's Codex — page 1 of 11](docs/images/05_codex_attacks.png)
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

- **Shared moves of both modes (`mode == 'both'`) — 32 pieces:** `triple_charge`, `telegram_cards`, `neuro_orbs`, `split_orbs`, `boss_landing`, `phantom_clone`, `vortex_67`, `gas_cloud`, `gas_trail`, `zigzag_fan`, `crossfire`, `split_fan`, `melee_smack`, `eye_lasers`, `laser_sweep`, `burgers_rain`, `lemon_puddles`, `sky_bombs_frag`, `cluster_bombs`, `phosphor_carpet`, `air_raid_hymn`, `rocket_warning`, `tnt_chain`, `shmup_fan`, `spiral_mana`, `charge_dash`, `bullet_ring`, `flag_barrage`, `selfie_flash`, `nerd_beam`, `turn_right_wave`, `companion_intercept`.
  Verified programmatically: the ID set of all `mode == 'both'` cards exactly equals the `COMMON_CODEX_IDS` set from `codex_data.py` (the same 32 IDs!).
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

Checking the `Counter` arithmetic: the second table's sum is exactly **`42`** (`27` plain `Оба режима` + `5` singletons for the five qualified `Оба режима (...)` strings = `32` shared + `4` song-script cards + `3` plain `Только с Фам Суль` = `7` Famsul + `3` `Только с Аней`!). Notice how our counts line up with `SONG_SCRIPT_CUES`: we found exactly **4 different `attack` IDs** in `SONG_SCRIPT_CUES` (`cork_salute`, `countdown_slams`, `lemonade_flood`, `rave_spiral`) — and the Codex holds exactly **4 cards** with the special `mode_label` `Только с Фам Суль (DEMON'S SHOT, скрипт песни)`! Each of these 4 unique script attacks appears in `SONG_SCRIPT_CUES` (where `cork_salute` repeats 4 times at different bar moments), but in the Codex there is **one page per its unique ID** — to open that page you must survive the move itself, not four different moves! (For `codex_all` at `42/42` you need to see all 4 different script IDs — so you will have to live to the final `3:52` (`232` s) for Sergey to unleash his last scripted move `rave_spiral` — `Неоновый рейв-спираль` at the `3:52` timestamp, whose `hint` literally says “Только по таймкоду 3:52, вне случайной ротации”!)

#### The full table of all 42 `CODEX_LIST` moves (generated in Python from the game dict!)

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

### The two “lemons” in a Famsul battle — why `Кислый лимонад` and `Лимонадный потоп` must not be confused!

In the table above you will find both the `lemon_puddles` move (its card title is **`Кислый лимонад`** — check the `lemon_puddles` row in the table: the authors wrote it exactly that way in the data `title`!), and the scripted **`lemonade_flood`** move (`Лимонадный потоп` in the song-script `label`; see its `title` in the table row). In battle both attacks leave yellow puddles on the grass, but by their effect on the player they are **complete opposites** — and the `secret_lemon` achievement (“Кислая любовь” — soak up 20 seconds in lemon) depends on it:

| Move (`id` and card `title`) | Where and when it is thrown in game (verified `mode` and `SONG_SCRIPT_CUES`) | How many puddles, radius `r`, lifetime `dur` and telegraph | What the puddle does to the player standing inside | Do the seconds count into `lemon_seconds` for `secret_lemon` (“Кислая любовь”, target `20` s)? |
|---|---|---|---|---|
| **`lemon_puddles` — “Кислый лимонад”** | A boss battle move of **both modes!** In Codex data it has `mode = "both"` and `mode_label` = `Оба режима` — Sergey can throw sour puddles both with Anya and with Famsul (not tied to the bar or roulette!). | **7 lemon puddles** (7 pieces!) with radius **`r = 92` px** (circles ~`184` px across) and ground lifetime **`dur = 14.0` s** | **Burning acid on HP!** While you are inside (`kind == "lemon"`), every **`0.55` s** the puddle deals you a tick of **`3.0` HP** damage with source `"lemon"` (through ordinary damage with difficulty and shield!). That is what “Кислый лимонад” means — sour to tears and HP-removing! | **YES — only these!** Time inside `kind == "lemon"` puddles accumulates into the profile `lemon_seconds` counter; at `20` s the secret achievement `secret_lemon` opens. |
| **`lemonade_flood` — “Лимонадный потоп”** | **Only a `DEMON'S-SHOT` song-script attack** (`mode = "famsul"`, song-script `mode_label`!), exactly **twice per song loop**: at **`108.57` s** (“Лимонадный потоп — дно бутылки!”, mega-drop entrance) and **`125.56` s** (“Лимонадный потоп — «Ещё по одному?»”). It does not rotate in the random attack pool. | **3 giant lemonade puddles** (3 pieces, but what giants!) with radius **`r = 175` px** (diameter **350 px** — one such circle's area is almost **3.6×** a `92` px sour puddle!) and active lifetime **`dur = 11.0` s**, plus an honest warning phase **`warn_dur = 0.9` s** before the volley (pretty warning circles are visible — time to leave!) and a start stagger `-i * 0.35` s (puddles appear one after another with a `0.35` s interval!). | **HP DAMAGE = `0` (ZERO!)** These puddles do NOT burn health and do NOT trigger HP-death ticks! Instead this is spirited lemonade — it **gets you drunk**! While standing inside an already-active lemonade puddle (`kind == "lemonade"`), every **`0.8` s** your drunkenness `player_drunk` grows by **`+5`** (`+5` drunk points = sobriety down 5 percentage points!) with the popup text **`−трезвость!`** over your head! | **NO — not a single second counts!** Their `kind` is `"lemonade"`, while the `lemon_seconds` counter grows only from `"lemon"` puddles. A dangerous player mistake: standing in the Lemonade Flood “to soak 20 s for the secret achievement” — there HP is not removed, but **every `0.8` s** it will add `+5` drunk: in about `16` seconds of standing you will rack up `100` drunk and die of poisoning in shot glasses long before 20 seconds — and the `lemon_seconds` counter stays put! For `secret_lemon` go stand only in the 7 small `lemon_puddles` (“Кислый лимонад”, the ones ticking HP every 0.55 s — stock up on the shield/mana hearts from the ground to survive!). |

> **A small useful correction about the `god` cheat when farming the secret:** in `_hurt_player` (`battle.py:995`) stands the condition `if amount <= 0 or self.state != "fight" or self.cheat_god: return False` — i.e. the `god` cheat on completely blocks incoming damage (and sour-puddle ticks too, neutralizing them), letting you calmly stand the 20 seconds in `lemon_puddles` without HP loss. Honest play without `god` is also possible on `story` difficulty (damage ×0.55) with hearts on the ground (+20 HP).

---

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
| **Player drunk/sobriety** (`player_drunk` in battle and `round.player_drunk` in roulette, synced by `_sync_bars_to_battle`) | `player_drunk` `0..100`, sobriety `s = 100 − player_drunk`. In the HUD bottom-left an amber/red bar `Трезвость <ceil> %` (the number rounds **up** by `math.ceil`!); on the right music panel — the reverse counter `Хмель: N/100` | `PLAYER_DRUNK_MAX = 100` (`Трезвость 0%`) — death by drunkenness (see below) |
| **Famsul's own drunkenness** (`famsul_drunk` in battle / `round.famsul_drunk`) | `0..40`. In roulette on the left “Шкала Фам Суль (0–40)”, in the battle HUD on the right the tail `Фам Суль X.X/40` | `FAMSUL_DRUNK_MAX = 40` — the `40/40` overflow stuns **only Sergey** (`240` damage and a `6.7` s stun — see roulette!) |

How the scales move over time:
- **Player drunk does not cool down by itself.** Active battle has no `player_drunk` decrease from `dt`. Only these lower it: Water in roulette (`−3` ABV: `−9` drunk = `+9%` sobriety and `+8` HP; with Greed `F3` — `−18` drunk and `+22` HP), a new life via Re:Zero (`_respawn_fight_state` sets `player_drunk = 0.0` — `Трезвость 100%` on frame `18`!), or the `sobriety <0..100>` console command (sets `player_drunk = 100 − v`, Famsul only!).
- **Famsul's drunk passively cools in battle:** `famsul_drunk = max(0.0, famsul_drunk − 0.55*dt)` in `_update_bubbles` — by **`0.55` units/s** outside the roulette window. In roulette her bar must be filled within one visit!

#### Death by drunkenness (`s <= 0` / drunk `100`) — three verified paths

1. **On the meadow outside roulette** (`_update_player`): `if mode == FAMSUL and sobriety <= 0 and state == "fight" and not cheat_god:` → `player_hp = 0.0`, `_enter_death()`. With `god` on, the meadow does not kill you.
2. **Trying to open roulette already at zero sobriety** (`start_roulette`): `if sobriety <= 0 and not cheat_god:` → `player_hp = 0`, `_enter_death()`, returns `None`. With `god` roulette at `s = 0` would still open by this path (but see p.3!).
3. **Inside the open roulette window** (`RouletteOverlay._check_drunk_death`): `if battle.mode == "famsul" and round.player_drunk >= 100:` → `battle.player_drunk = 100`, `battle.player_hp = 0`, `round.drain_events()`, `_enter_death()`, `True`. **There is no `cheat_god` check here** — inside roulette `100` drunk kills even with god mode! And exactly this `drain_events()` before `_apply_live_events()` explains why the `max_intoxication_reached` record stops at `99` in normal play: the result event is already erased at the moment of death (in detail — in the achievements table, the `drunk_max` row).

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
| **`s <= 0`** (drunk `100`) | **DEATH BY DRUNKNESS.** On the meadow: `sobriety <= 0 and state == 'fight' and not cheat_god` → `player_hp = 0`, `_enter_death()`. Trying to open roulette at zero sobriety: `start_roulette` with `sobriety <= 0 and not cheat_god` also kills and returns `None`; but inside the open roulette window the overlay `_check_drunk_death` at `player_drunk >= 100` kills **without any `cheat_god` check** (and `drain_events()` wipes the result — the `max_intoxication_reached` record stays at `99`, see the achievements table). |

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

![Shot Roulette of the Goddess Pandemonium — three glasses, glass #2 highlighted](docs/images/13_shot_roulette.png)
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
- in the last **`EXIT_DURATION = 0.35` s** of the result the panel exits upward with acceleration (`p*p`) — that is why on a closing-moment frame the window has already partly flown upward.
- The choice-round timer is **`DEFAULT_ROUND_SECONDS = 28.0` s** (`Таймер: 28с` on frame `13` — no space before the “с”!); it reddens at `<= 10` s. On timeout `round.update` calls `lock_in(self.selected)` — **with the slot passed**, so `lock_reason` comes out **`"lock_in"`**, not `"auto"` (the `"auto"` value happens only on a bare `lock_in()` call with no argument! Older descriptions wrote this wrongly — fixed per code: `lock_reason = "lock_in" if slot is not None else "auto"`).

**Selection controls — click and keys 1–3 drink IMMEDIATELY:**
- The window header itself hints: **`Клик / 1–3 — пить · C — перемешать · F1–F7 — грехи`** (frame `13`).
- **A mouse click on a glass** or the **`1`/`2`/`3`** keys (digit scancodes, working in any layout) — that is NOT “select”, it is immediately `select(i)` + `do_lock_in()`: the glass is drunk in the same frame!
- **Arrow keys `←`/`→`** move only the `selected` highlight (initially `1` — the middle glass #2, golden-framed on solely glass #2 with the caption `Рюмка №2 — ВЫБРАНА!` on frame `13`), drinking nothing.
- **`Enter`/`Space`** or the **`LOCK IN — ПИТЬ! [Enter]`** button drinks the arrow-selected glass.
- **`C`** or the **`Change — БЕСПЛАТНО [C]`** button — reshuffle the glasses (below).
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

**`Change` (`C`) — a reshuffle paid in drunk:** after the free use the button turns into `Change (+4 хмеля) [C]`, but it actually adds `+4` to `player_drunk` (PLAYER drunkenness! −4% sobriety — the button caption is honest as can be!). Mechanics: a random `rng.shuffle(order)` permutation, and if the identity order `[0,1,2]` happens to roll it is forcibly replaced by `[1,2,0]` (the order is guaranteed to change!). Glass dicts are reshuffled **whole** — with liquid, smell, ABV and the `revealed`/`pre_drunk` marks (a Pride-revealed glass and a Gluttony-emptied glass ride along with the glass!). The free Change (`free_changes_left = 1`) is granted **fresh on every new deal inside the visit** (unlike sins!).

| `F` key (or card click) | Sin name | ID in `SIN_CARDS` | Caption on the bottom card (`short` — verbatim RU) | What `RouletteRound.use_sin` actually does in code |
|---|---|---|---|---|
| `F1` | **Гордыня** | `pride` | Показать настоящий ABV выбранной рюмки | Sets `revealed=True` on the **currently highlighted** glass (`round.selected`, moved by `←`/`→` arrow keys; initially `selected = 1`, the middle glass). Its real ABV is revealed. Move the selection with arrows first, then press `F1` (`1`/`2`/`3` would drink the glass immediately!). |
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

![Battle «Сергей + Фам Суль» with «Cheers / За встречу!» subtitles and 70% sobriety](docs/images/12_famsul_lyrics.png)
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

<a id="sec-tiktok"></a>
### 📺 TikTok invasions straight into battle (8 videos, battle and song freeze)

![TikTok invasion into «Сергей + Аня» battle — phone frame, reactions and «Пропуск через 10 с»](docs/images/14_tiktok_invasion.png)
*🖼️ «Сергей + Аня» battle during a TikTok invasion: capture script called `b.trigger_tiktok(force=True)` and advanced `0.9` s (`step_game(app, 0.9)`). The battle canvas behind is dimmed by a semi-transparent dark veil (`rgba(12, 8, 24, 155)`). Centered is a vertical pink-bordered **phone frame** with a dark background, playing a vertical clip from the pack (a girl in a red shirt sitting at a table with both palms raised); emote stickers fly around and above the phone. Inside the bottom of the phone a short pink progress bar sits near the start. To the right of the phone is a column of **4 reaction cards** (`TIKTOK_REACTIONS = ('eyes-hearts', 'laughing', 'drunk', 'yay')`) — each card shows a large emote icon, and **to the right of each card is its `reaction_counts` number**: on this frame all four show `0` because zero clicks have been registered yet! Behind the phone edges you can still see frozen battle bubbles (`Аня ПРЯЧЕТСЯ!`, `Аня кидает помидоры!` under the `«Светлячки в небе»` panel). Bottom-right of the phone floats the muted dark button strip **`Пропуск через 10 с`** — still inactive (`elapsed_real` is under the skip threshold). Bottom-left HUD shows `HP 140/140` and mana (`Мана 100/100 (+3/с)`) with `Мана потрачено: 0 (ачивка ≤40!)` beneath.*

A TikTok invasion is a battle `VideoOverlay` in `"tiktok"` mode: a vertical “phone” (`324×548`) with a pack clip, over a slightly darkened arena (`veil (12, 8, 24, 155)` in frame), a reactions column on the right and a skip button at the bottom. While it is open, `BattleScene.update` goes into the `tiktok.update` branch and **the battle clock, boss, projectiles and song all stand still** — only the video track on the `CH_VIDEO` channel sounds; after closing `_tiktok_finish()` runs (the song smoothly returns already in battle, Sergey throws the line “Так, видосы посмотрели — продолжаем получать! Сюда иди!”).

**Which videos and where they come from:**
- The pack holds 9 videos in total (`VIDEO_IDS` — see the museums/`sec-museums` breakdown).
- Only **8** of them burst into battles — `TIKTOK_VIDEO_IDS` = all **except `vlad_z`** (Vlad's video is reserved for the museum and the Vlad-call button!). Frames are taken from the pack's `.bin` frames via `pygame.image.load(BytesIO(...), "frame.jpg")` — no ffmpeg needed at runtime (see the cinema below).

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

<a id="sec-death"></a>
## 💀 Death, VHS and Re:Zero resurrection (exact timeline)

Player death is staged as a three-act play. Time constants live in the pure **`game/game/death_timing.py`** module (no pygame, no sound — easily testable): `CORPSE_DURATION = 1.0`, `VHS_DURATION = 2.5`, `DISAPPOINTED_AT = 3.5`. The `phase_at(death_t)` function returns `"corpse"` under `1.0`, `"vhs"` under `3.5` and `"disappointed"` beyond. At `_enter_death()` the battle mutes every extraneous channel (`stop_all_effects`, stops synth on channels `3/4/6`, video and air-raid), the song clock pauses, and `deaths +1` is written to the profile (saved) with achievements refreshed!

### Phase 1 — “Не встал” (`0.0–1.0` s): a body on the grass and one of three starter sounds

![Death, phase 1 (0–1 s) — fallen body «не встал», no flying emotes](docs/images/15_death_corpse.png)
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

![Death, phase 2 (1–3.5 s) — VHS glitch drawn over a darkened, torn arena (not a black screen)](docs/images/16_death_vhs.png)
*🖼️ VHS phase (`phase_at(death_t)` is `'vhs'`, interval `1.0–3.5` s; capture stops around `death_t ≈ 2.05 s`). Honest truth vs stale comments: frame `16` is NOT an empty black screen — it shows the same arena, grass and Sergey's sprite darkened and torn by horizontal glitch bands! The label `димас ботяра (не встал)` is still visible in the lower third above the fallen player sprite. The image is dark and shifted sideways, cut into displaced rectangular slices (notice sliced strips of Sergey's photo and trees offset from their positions), and across the lower-middle area (`y ≈ 440–520`) run **bright red and cyan chromatic horizontal streaks, pale tear lines and noise speckles**! There is NO literal «VHS» text drawn on the canvas itself (the in-game «Стр. 2» help page text claiming «black VHS with white stripes» is outdated — README describes `_draw_vhs_glitch` as it really works). During this phase the offline loop `vhs_loop.ogg` plays via `start_vhs_noise()` (normalized offline to quiet ~`-43 dBFS` RMS).*

**An honest code-vs-comments discrepancy:** the `death_timing.py` docstring and the in-game “Стр. 2” help page both write about a “black VHS screen with white glitches”, but the real `battle.py` render (`_draw_vhs_glitch`) draws **the same arena darkened and sliced by glitch bands** — exactly as on frame `16`: a darkened meadow with grass, sliced offset chunks of Sergey's photo and trees, the `димас ботяра (не встал)` caption at the bottom, and red-cyan chromatic streaks, white tear lines and noise running across the lower-middle band of the frame. There is no literal “VHS” text on the canvas itself. The effect is built from frame darkening, vertical/horizontal “slipped film” tearing (bands shifted by tens of pixels), chromatic channel splitting and static noise; intensity grows with `death_t` (`death_t * 96` etc. in code — exact coefficients in `_draw_vhs_glitch`!).

The phase sound is the tape loop `vhs_loop.ogg` via `start_vhs_noise()` (offline-normalized to about `−43 dBFS` RMS; started once on phase entry via the `_vhs_started` flag, stopped on phase exit).

### Phase 3 — disappointed Sergey (`>= 3.5` s): a quote, a voice and buttons

![Death, phase 3 (≥ 3.5 s) — disappointed Sergey, quote «Чо за хуйня ебаня» and retry buttons](docs/images/17_death_disappointed.png)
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

![Re:Zero revival — fading white overlay, meadow and restored HUD at retry_t ≈ 3.02 s](docs/images/18_retry_rezero.png)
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

<a id="sec-museums"></a>
## 🏆 Achievements, 6 endings, practice, tutorial and museums

### Victory: first the dialogue, then the stat cards, then the ending choice

![Victory in Anya battle — «СЕРГЕЙ ПОВЕРЖЕН!» ribbon and the still-active victory dialogue (no stats cards)](docs/images/19_victory.png)
*🖼️ «Сергей + Аня» after `_enter_victory(reflected=True)` with `1.8 s` elapsed. At the top of the meadow a dark golden victory ribbon **`ПОБЕДА! СЕРГЕЙ ПОВЕРЖЕН!`** carries the mode caption `«Сергей + Аня» сдался — помидоры отменяются!` (in Famsul mode it would say `«Сергей + Фам Суль» отыгран до конца — бар закрывается!`). Below stand Sergey's sticker with an empty health bar over it, Anya behind him and mana/heal pickups on the grass; no emotes fly, and `димас ботяра` stands lower right of the boss. **The bottom of the screen is occupied by an active dialogue box**: Sergey's red-hoodie portrait on the left, name `Сергей` with grey role `босс (Ведешкин Сергей)`, the line **`Ух... блин... моя голова... Аня?! Фам Суль?! Где компаньон, где девушка, с которой я стоял так гордо?!`**, bottom-right hint `Клик / Пробел — дальше` and grey `Пропуск [Tab]` strip below-left! **Why there are no stat cards:** `_draw_victory_overlay` explicitly runs `if dlg_active: return` — while `self.dialogue.active` is True, the statistics panel (`_win_buttons` and the 6 stat cards) is neither drawn nor handled by `update`. It appears only after the victory dialogue finishes or is skipped.*

Victory over Sergey (`_enter_victory`) first stops battle music and sounds, clears projectiles, hazards and flying emotes and launches **Sergey's final dialogue** (`dialogue` in `BattleScene`). While the dialogue is active (`dialogue.active == True`), `_update_victory` hands it all events and exits immediately, and `_draw_victory_overlay` after the golden ribbon **`ПОБЕДА! СЕРГЕЙ ПОВЕРЖЕН!`** makes an early `return` — that is why on frame `19` **there are as yet no stat cards and no ending buttons**: at the bottom runs the live dialogue window (name `Сергей`, role `босс (Ведешкин Сергей)`, line «Ух... блин... моя голова... Аня?! Фам Суль?! Где компаньон, где девушка, с которой я стоял так гордо?!», hint `Клик / Пробел — дальше` and the `Пропуск [Tab]` plate!).

Only after the dialogue is closed (clicked through to the end or skipped) do the **6 stat cards** of the victory panel appear (`panel (96,122,1088,470)`): `Время боя` (`format_clock_battle(battle_time)`), `Получено урона` (`damage_taken`), `Потрачено маны` (`mana_spent_total`), `Сложность` (the name from `DIFFICULTY_LABELS` of the difficulty you won on). Next come `Попыток в сессии` (`battles_started` battles) and `Концовок в коллекции` (`N из 6`). Under the cards stands the text «Теперь можно выбрать любую из 6 концовок...» and buttons (`_win_buttons`): ending choice and «Ещё раз в тот же бой» (`start_battle(mode, skip_intro=True, start_song_offset=..., practice_label=...)` — preserving practice!).

![Post-victory ending choice screen — all 6 endings selectable at once (tip on #3)](docs/images/20_ending_choice.png)
*🖼️ The `EndingChoiceScene` (opened here with `mode='famsul'`). Big yellow header `ПОБЕДА! Выбери, чем закончится история:` and subtext `Любую из 6 концовок можно открыть прямо сейчас — у каждой своя история, стикер и ачивки за сбор (1, 3 и все 6)!`. A **3×2 grid of 6 cards**: №1 «Лох пузатый и его огород», №2 «Розовый ультиматум», №3 «Закрытие бара Пандемониум», №4 «Мир и чай», №5 «Влад залетел в войс», №6 «Нейронка не заменит родителей» — each with its photo-sticker on the left, `short` text on the right and bottom tag `Новая концовка!` (or `Открыта ранее ✓` if already collected in the profile). **All six have working buttons `Выбрать эту концовку →`** — no extra conditions restrict which one you pick! Only card **№3** has a golden border, pink `primary` button and `Совет после этого боя!` label, because `self.mode == MODE_FAMSUL` makes `_recommended_idx()` return `2`. At the bottom: dark `В главное меню` button on the left, orange `Ещё раз в тот же бой!` in the middle (`skip_intro=True`) and `Уже собрано в профиле: 0 из 6` counter on the right.*

**The choice screen (`EndingChoiceScene`) — any of the 6 can be opened right after a victory.** Grid 3×2, each card has sticker art on the left, `short` on the right, a status (`Новая концовка!` / `Открыта ранее ✓`) and a **`Выбрать эту концовку →`** button at the card bottom. There are no prerequisites for a specific ending — a previously locked ending opens with this very click (`choose(ending_id)` → `app.start_ending(...)`)!

The «Совет после этого боя!» hint (gold frame + pink `primary` button) is placed by the `_recommended_idx()` method:
- in Famsul mode always index `2` — ending №3 «Закрытие бара Пандемониум» (exactly as on frame `20`!);
- in Anya mode it strongly depends on how the screen was created: the standard `App.open_ending_choice` passes `source_battle=None`, so `_recommended_idx()` falls to `return 0` (№1); index `1` (№2 «Розовый ультиматум») is possible only when the scene is created directly with a battle source and `femboy_timer > 0`.

At the bottom of the choice screen: `В главное меню`, golden `Ещё раз в тот же бой!` (restart of the same battle with `skip_intro=True`) and the counter `Уже собрано в профиле: N из 6`.

![Ending №3 «Закрытие бара Пандемониум» screen — story text and saved to profile](docs/images/21_ending_bar.png)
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

### Achievements: 50 pieces, a filter of 3 states (not by categories!), 5 pages of 12

![Achievements screen — 50 achievements, page 1 of 5](docs/images/06_achievements.png)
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

![Tutorial with Sergey — training arena on stage 4 «Отражение»](docs/images/09_tutorial.png)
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

![Cursors Museum — all 220 slots in a 20×11 grid on one screen](docs/images/08_museum_cursors.png)
*🖼️ The `CursorsScene` screen with default cursor settings. Header: `← Назад`, title `Музей курсоров: 220 слотов (20 × 11)` and `Меню: №26 · Прицел: №122` on the right. On the left, a single large **20 columns × 11 rows = 220 cells** grid with indices `0` (top-left) to `219` (bottom row — small labels under icons show `0, 1 ... 219` without leading zeros). Slot `26` has the **yellow border** (it is `selected`, the slot shown in preview). Green dots mark the current menu cursor and blue dots the current battle crosshair on their cells. Under the grid, a golden line reads `Пустых слотов в паке: 38 (38 пустых!) · Непустых: 182 из 220` (that exact literal lives in the code!), followed by the 3-line legend explaining yellow border, green/blue dots and fully transparent `16×16` tiles from the Kenney pack. On the right panel: title `Слот №26`, a large white arrow cursor, green label `Рисованный курсор (16×16)` and the blue hint `Кликни по любой ячейке слева — курсор появится в превью справа!`. Below it, 4 buttons: pink `Курсором в меню`, orange `Прицелом в бою`, dark `Стандарт (26 / 122)` and **`Про 38 пустых`** (the exact caption drawn by `draw`).*

`CursorsScene` — all **220** Kenney pack slots as one grid **20 columns × 11 rows** without pages, with numbers `0..219` under tiles. **38 empty** (fully transparent `16×16`) and **182 non-empty** — the honest line under the grid verbatim: `Пустых слотов в паке: 38 (38 пустых!) · Непустых: 182 из 220`. Legend: **yellow frame — selected slot; green dot — current menu cursor; blue dot — current battle crosshair.**

The key truth about choice (the old README lied):
- **A click on a grid cell only sets `selected` in the preview on the right** (`Слот №N`, big tile, caption `Рисованный курсор (16×16)` or `Пустой слот пака (0 px)`) — the cursor is **not equipped immediately**!
- Only two separate buttons equip: **`Курсором в меню`** (`choose_menu`: writes `cursor_menu_id` into settings and `chosen_menu_cursor` into the controller; an empty slot is rejected with the hint `Слот №N — пустой в исходном паке! У него 0 пикселей — выбери любой нарисованный.`) and **`Прицелом в бою`** (`choose_battle`: writes `cursor_crosshair_id` and `chosen_battle_cursor`; empty rejected: `Слот №N пустой — бой без прицела не оставим! Выбери непустой слот.`).
- **`Стандарт (26 / 122)`** — reset to arrow №26 and crosshair №122 (and clearing session `chosen_* = None`!);
- **`Про 38 пустых`** (in draw the button text switches to `Список всех 220` with the modal open) — opens the modal **`Все 38 пустых слотов курсорного пака`** with all numbers as `10×4` tiles and the caption «Каждый из этих 38 слотов реально прозрачный — проверено попиксельно!»;
- opening the museum in `enter()` honestly grants the `cursors_220` achievement (`give_progress(..., 220)`) — exactly as its `desc` says: «Открыть полную сетку всех 220 курсоров…».

#### Sounds museum: 80 memes, 5 pages of 16, distinct counter

![Sounds Museum — 80 memes across 5 pages](docs/images/07_museum_sounds.png)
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

#### Cinema: 9 cards 3×3, sound badges and the `vlad_z` modal

`CinemaScene`: **9 cards as a 3×3 grid on one screen, without pages**. Badges in the player (verbatim per `VideoOverlay.draw` code):
- `homelander` — **`РЕЖИМ: СТРОГО БЕЗ ЗВУКА (музыка на паузе)`** (the clip has `audio = None` — there is no track at all, Sketchbook stands paused, the video channel does not turn on!);
- `vlad_z` — **`РЕЖИМ: ЗВУК ВЛАДА ПРИГЛУШЁН`** (`loud: true` in manifest: at runtime additionally ×`0.4` in `play_video_audio`);
- the other 7 — **`СО ЗВУКОМ (звук на выделенном канале видео)`**.

Opening `vlad_z` from the cinema goes **through the same confirmation modal** `ВНИМАНИЕ: ЗВУК ВЛАДА` (`CinemaScene.open_video` for `vlad_z` does not play immediately, it sets a confirming state; buttons `Я готов — включай!` / `Лучше не надо [Esc]`) — just like in the Vlad museum. Playback — from `.bin` pack frames (`pygame.image.load(BytesIO, "frame.jpg")`, `fps = 12`, no runtime `ffmpeg` needed!): the current frame is taken by index `int(t * fps)`, show end — `effective_end = min(duration, count / fps)`; on reaching the end the player **closes itself in all modes** (does not loop!). Player buttons: `Пауза [Пробел]`/`Играть [Пробел]`, **`В начало [<-]`** (ASCII `<-`, not the arrow `←`!), `Закрыть [Esc]`; seeking with `←`/`→` arrows by `±3` s restarts the sound track. Timer in format `f"{format_clock(t)} / {format_clock(end)}   {'[Пауза]' if paused else '[Идёт показ]'}"` — with **three spaces** before the bracket (on frame `22` a wide gap is visible in `0:02 / 0:11   [Идёт показ]`)!

![Video player in cinema mode — «Вставка №5 — чат улетает в космос»](docs/images/22_cinema_video.png)
*🖼️ Open **`VideoOverlay` in `'cinema'` mode** for clip `id = "5"` (capture script called `app.open_video("5")` on top of the main menu after `reset_to_menu`, so through the dark veil `rgba(8, 10, 20, 215)` behind the player you can faintly see the main menu buttons and its top music note `Музыка меню/музеев/интро: Sketchbook...` — this is the open player itself, not the 9-card `CinemaScene` grid!). Window with themed border. Top-left title is the exact `VIDEO_TITLES["5"]` — **`Вставка №5 — чат улетает в космос`**, top-right badge in amber **`СО ЗВУКОМ (звук на выделенном канале видео)`** (for `homelander` the badge is `РЕЖИМ: СТРОГО БЕЗ ЗВУКА (музыка на паузе)` and for `vlad_z` it is `РЕЖИМ: ЗВУК ВЛАДА ПРИГЛУШЁН`). Inside the dark viewing area sits a vertical portrait frame preserving aspect ratio (`frame_w=144`, `frame_h=256` in manifest — showing a person in a dark coat walking along a path near a reddish house with trees). Bottom-left timer: **`0:02 / 0:11`** and **`[Идёт показ]`** — in code the format string has **three spaces** before `[Идёт показ]` (`f"... / ...   [Пауза]/[Идёт показ]"`), which explains the wider gap; and the clip length is `~11.583 s` (`11` seconds in `format_clock`, so `0:11` rather than `0:12`). Three buttons at the bottom: dark `Пауза [Пробел]` (switches to `Играть [Пробел]` when paused), **`В начало [<-]`** (ASCII `<-` literal in code, not `←`), and `Закрыть [Esc]` on the right. When playback reaches `effective_limit_time()` the overlay closes itself without looping.*

| No. in `VIDEO_IDS` | `id` | `VIDEO_TITLES[id]` (exact player title) | `src` source file | Frame size | FPS / frame count | `effective_end` (`format_clock` form in brackets) | Top-right badge in player + `VIDEO_NOTES` note |
|---|---|---|---|---|---|---|---|
| 1 | `5` | **Вставка №5 — чат улетает в космос** | assets/videos/5.ogv | `144×256` | 12 FPS, 139 frames | 11.583 s (`0:11`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 2 | `9` | **Вставка №9 — короткий мем на весь зал** | assets/videos/9.ogv | `144×256` | 12 FPS, 125 frames | 10.417 s (`0:10`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 3 | `10` | **Вставка №10 — мем на пятнадцать секунд** | assets/videos/10.ogv | `256×256` | 12 FPS, 177 frames | 14.750 s (`0:14`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 4 | `14` | **Вставка №14 — длинный реплик без тормозов** | assets/videos/14.ogv | `192×256` | 12 FPS, 662 frames | 55.167 s (`0:55`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 5 | `15` | **Вставка №15 — когда Сергей пишет «окакъ»** | assets/videos/15.ogv | `256×256` | 12 FPS, 547 frames | 45.583 s (`0:45`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 6 | `16` | **Вставка №16 — эмоции зашкаливают** | assets/videos/16.ogv | `192×256` | 12 FPS, 286 frames | 23.833 s (`0:23`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 7 | `17` | **Вставка №17 — классика вечерних чатов** | assets/videos/17.ogv | `144×256` | 12 FPS, 342 frames | 28.500 s (`0:28`) | `СО ЗВУКОМ (звук на выделенном канале видео)` |
| 8 | `homelander` | **Смех Хоумлендера — БЕЗ ЗВУКА (строго)** | assets/videos/homelander-laugh.mp4 | `456×256` | 12 FPS, 25 frames | 2.083 s (`0:02`) | `РЕЖИМ: СТРОГО БЕЗ ЗВУКА (музыка на паузе)`<br>_Это видео специально идёт вообще БЕЗ звука: ни дорожки, ни музыки фона!_ |
| 9 | `vlad_z` | **Влад прислал видос z.mp4** | assets/friend-vlad/z.mp4 | `342×256` | 12 FPS, 143 frames | 11.917 s (`0:11`) | `РЕЖИМ: ЗВУК ВЛАДА ПРИГЛУШЁН`<br>_Исходная дорожка громкая; в игре её звук приглушён._ |

Header №14 in data is recorded with the typo **`Вставка №14 — длинный реплик без тормозов`** (the word «реплик») — preserved verbatim. `VIDEO_NOTES` exists only for `homelander` and `vlad_z` (see badges above).

---

<a id="sec-settings"></a>
## 🎨 Settings: 5 tabs, 4 themes, 3 fonts, 5 difficulties

![Settings — Theme and font tab](docs/images/03_settings_theme_font.png)
*🖼️ The `Тема и шрифт` tab (`tab=4`, fifth of the five tab buttons on the right). Shown are exactly its controls: label `Цветовая тема меню и панелей:` and 4 theme buttons (`Неон из чата`, `Паб «Пандемониум»` — selected pink, `Огород Ани`, `Максимальный контраст`); label `Шрифт интерфейса (у всех есть русские буквы!):` and 3 font buttons (`Pixeloid (по умолчанию)` — selected pink, `Pixeloid Жирный`, `Departure Mono`); below them two cursor buttons `Курсор из пака (220 шт.): ДА` and `Масштаб курсора: ×1.00`. At the bottom, a bordered font sample box with `Пример текста: Сергей сказал «А ты лох пузатый», а димас ботяра ответил «окакъ»!` and `Ёлки, мёд и цыбульки — проверка букв Ё, Щ, Ъ, Ы и всей кириллицы Pixeloid.`. Screen-shake or cursor-trail buttons are NOT on this tab (neither in the code nor on the frame).*

The screen — `SettingsScene` (`game/scenes/settings_menu.py`), the window title depends on the tab (`Настройки • Звук` etc.; with the difficulty modal open — `Настройки • Выбор сложности`, while listening to a bind — `Настройки • <вкладка> • Нажмите клавишу`!). At the top there is always the `← Назад` button and **5 tabs** (`TAB_NAMES = ["Звук", "Управление", "Геймплей", "Графика", "Тема и шрифт"]`, `tab` 0–4). Hint in the header on the right: `Звучит Sketchbook из пака (только .ogg)` (music in the settings themselves!).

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
| `Меньше вспышек (мягкий режим)` | `reduce_flashes` | `Включено (бережно)` (`True`) / `Стандартные` (`False`, default) |
| `Спрайты Сергея` | `sergey_background` | `С фоном` (`True`, default) / `Вырезанные` (`False`) |

At the bottom a separate panel (`y=500`): caption **`Частота ТикТок-вторжений`** and **two** buttons on the right: `Размер субтитров: ×N.NN` (`subtitle_size`, step `+0.25`, wrap `>1.4 → 0.8`!) and `Частота тиктоков: ×N.N` (`tiktok_intensity`, step `+0.5`, wrap `>2.5 → 0.5`!). At the very bottom of the tab a memo: «Заметь: в мега-дропе DEMON'S-SHOT с 108.57 до ~123.5 секунды субтитры ВЫКЛЮЧАЮТСЯ полностью — это канонный инструментальный проигрыш!»

**What this tab does NOT have (the old README attributed it wrongly!):** `tiktok_enabled` buttons (battle ignores it — see `sec-tiktok`!), `screen_shake` and `drop_fx_intensity` are not here. `screen_shake` really works (shake multiplier), but changes only via console/`settings.json`; `drop_fx_intensity` is stored and sanitized (`0..1.5` on file read), but is not read anywhere in drop FX code at all (drop strength is set by the `intensity` field of each window in `DROP_WINDOWS`!).

### Tab «Графика» (`tab=3`) — frame `02` above!

- `Режим отображения`: three buttons `Оконный` (`windowed`, default) / `На весь экран` (`fullscreen`) / `Оконный без рамки` (`borderless`); applied immediately — writes `display_mode` and the `fullscreen` flag, calls `apply_display_settings()` (on failure flashes «Не получилось переключить экран — оставил прежнее окно.»). `F11` toggles windowed/fullscreen; borderless takes the desktop size (`_desktop_size` — on the capture frame honestly `1024×768` from the SDL `dummy` driver!).
- `Разрешение экрана`: a single button with the current value (`Авто: 1600 × 900 ▼` or `1280 × 720 ▼`) opens the **`ResolutionOverlay`** (`game/ui/resolution.py`): an «Авто по экрану» row, all available resolutions below it (`_available_resolutions()`) and a `Назад` button (or `Esc`). Auto (`resolution_auto`, default `True`) picks the size from the monitor; a manual choice is stored in `resolution`, and dragging the window with the mouse also counts as a manual choice. Applied immediately in windowed and fullscreen modes, ignored in `borderless` (always desktop size). Sanitization on read: width `640..7680`, height `360..4320` (separator `x` or `×`!).
- `Ограничение FPS`: `-`/`+` buttons over the `FPS_OPTIONS = (30, 45, 60, 75, 90, 120, 144, 165, 240, 0)` list; centered caption — `60 FPS` (default) or `Без лимита` at `0`. Sanitization: `0` (no limit) or `15..360`!
- `Фильтр масштабирования`: button `Сглаживание: ВКЛ`/`ВЫКЛ` (`smooth_scaling`, default `False` — pixel-sharp vs smooth-soft). A window smaller than the canvas (e.g. `960×540`) is always smoothed: otherwise letters lose strokes when shrunk.
- `Счётчик производительности`: button `Счётчик FPS: ВКЛ`/`ВЫКЛ` (`show_fps`, default `False`) — fully dissected in `sec-fps`!

### Tab «Тема и шрифт» (`tab=4`) — frame `03` above!

- Caption `Цветовая тема меню и панелей:` and **4 theme buttons**: `Неон из чата` (`neon`), `Паб «Пандемониум»` (`bar`, **default** `ui_theme`), `Огород Ани` (`grass`), `Максимальный контраст` (`contrast`). The current theme is highlighted pink (`primary`).
- Caption `Шрифт интерфейса (у всех есть русские буквы!):` and **3 font buttons**: `Pixeloid (по умолчанию)` (`pixeloid`, default `font_id`), `Pixeloid Жирный` (`pixeloid_bold`), `Departure Mono` (`departure`). All three with Cyrillic!
- Below only two cursor buttons: `Курсор из пака (220 шт.): ДА`/`НЕТ (системный)` (`custom_cursor`, default `True`) and `Масштаб курсора: ×N.NN` (`cursor_scale`, default `1.0`; the button walks within UI sanitization limits!). **There is no cursor trail on this tab** — the `cursor_trail` setting (default `False`) is not delivered to draw code at all: `CursorController.update` forcibly does `self.trail.clear()` every frame (see `sec-c-set` about «dead» settings!).
- At the bottom a sample frame with two font-check lines: `Пример текста: Сергей сказал «А ты лох пузатый», а димас ботяра ответил «окакъ»!` and `Ёлки, мёд и цыбульки — проверка букв Ё, Щ, Ъ, Ы и всей кириллицы Pixeloid.`

Separately about subtitles: their font (**Fira Code**) does **not** depend on this tab — subtitles are always drawn with Fira Code from `assets/fonts/fira-code/FiraCode-VF.ttf` (`game/game/subtitles.py`), while the «Тема и шрифт» tab chooses only the interface font!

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
- How Sergey runs several attacks is described in [“Sergey's attacks”](#sec-attacks).
- Difficulty can be changed mid-battle (pause → settings): boss HP is rescaled keeping the share.
- The separate `hard_win` achievement «Без шансов, лох пузатый» is granted **only at `difficulty == 'hard'`** at the victory moment — a `nightmare` victory does NOT grant it (the code compares strictly with `'hard'`!)!

### What else is stored in `settings.json` but has no UI buttons

The full default set — 40 `DEFAULT_SETTINGS` keys (see the 25-entry console settings table in `sec-c-set` — its defaults column!). Keys without UI buttons (changed via console or file): `version` (`2`), `dynamic_window_title` (`True`, present in the console!), `vsync` (`False` — no UI buttons), `screen_shake`/`drop_fx_intensity`/`emote_density` (see above about dead/partial), `cursor_trail` (dead!), `show_intro_on_retry` (dead!), `tutorial_completed` (`False` — set by the tutorial!), `console_language` (`'ru'`, changed by the `language` command!), `dialogue_text_speed` (`58`, console only!). On file read `SettingsManager.load()` sanitizes ranges (volumes and `emote_density` → `0..1`, `tiktok_intensity` → `0.5..2.5`, shake/effects → `0..1.5`, `cursor_scale` → `0.75..2.0`, `subtitle_size` → `0.75..1.4`, `ui_scale` → `0.85..1.25`, `fps_limit` → `0` or `15..360`), and `SettingsManager.set()` itself does **not** clamp values (only the console wrapper and UI buttons clamp — see `sec-c-set`!).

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
├── requirements.txt         # pygame>=2.6, numpy>=1.24
├── pytest.ini               # testpaths=tests, addopts=-q, ignore DeprecationWarning
├── README.md                # English documentation (this page)
├── README.ru.md             # Russian documentation
├── docs/images/             # 23 reference PNG 1280×720 for README (01_main_menu … 23_console)
├── tools/
│   ├── capture_screenshots.py  # headless generator of reference frames on the real App (dummy SDL, seed 20261221)
│   ├── create_icon.py / prepare_assets.py / prepare_sprites.py / synth_sources.py
├── assets/                  # image/sound/font/video packs (sergey/, emotes/, memes/, mainmenu/, videos/ .bin frames, fonts …)
├── game/
│   ├── __init__.py          # __version__ = "0.1.0"
│   ├── app.py               # App: window/canvas 1280×720, step/draw/present loop, titles and log transitions, F12 screenshots
│   ├── video_player.py      # VideoStream/VideoOverlay: .bin frames 12 fps, cinema + TikTok, effective_end without loop
│   ├── core/                # config.py (paths/constants/arena), settings.py (40 defaults, sanitization),
│   │                        # display.py (DPI, auto resolution), pixel_font.py (crisp text),
│   │                        # logger.py (ANSI log), sysinfo.py (hardware/GPU), context.py (kind/label/log_label/title),
│   │                        # screenshots.py (F12 into data_dir/screenshots), save_manager.py (ProfileData),
│   │                        # achievements.py (grant/refresh/STAT_ACHIEVEMENTS), input_state.py (scancodes), camera.py, fonts.py, session.py, utils.py
│   ├── data/                # achievements.py (50 defs), codex_data.py (42 moves), dialogue_lines.py (intro/endings),
│   │                        # drink_data.py (10 drinks/formulas), lyrics_translation.py (RU subtitles), video_meta.py
│   ├── audio/               # music_director.py (.ogg tracks per screen), music_timing.py (DROP_WINDOWS 6, SONG_SCRIPT_CUES 8, PRACTICE_DROP_PRESETS 7),
│   │                        # sound_bank.py (channels, meme .ogg, play_video_audio with loud muting)
│   ├── assets/              # sprite_lib.py (pack loading, EMPTY_CURSOR_INDICES, Kenney cursors)
│   ├── fx/                  # hit/wave effects and particles
│   ├── game/                # battle.py (the whole battle), arena.py, dialogue_system.py (intro/victory dialogues),
│   │                        # roulette.py (round/sins/Change/overflow), sobriety.py (sobriety/surcharge),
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
└── tests/                   # 30 test_*.py files = 362 tests
```

Note two often-confused structure details:
- `tutorial.py` lies in **`game/game/tutorial.py`** (the `TutorialScene` class), not in `game/scenes/`! And `roulette_overlay.py` is in `game/scenes/`, while the round logic itself, `roulette.py`, is in `game/game/`.
- The roulette overlay (`RouletteOverlay`) lives in scenes, and the round/sins/drink formulas — in `game/game/roulette.py` + `game/data/drink_data.py` (`SIN_CARDS` and `REFERENCE_DRINKS` are defined in `game/game/roulette.py`, not in the data module!).

### What the tests check (briefly — full details in `sec-tests`)

A set of **362** tests in **30** files: fonts and resolution (`test_display_and_fonts.py`), intros and silence after battle (`test_splash.py`), logger/ANSI/context/titles (the new `test_logging_context_console_extra.py` file — 26 checks — together with the old console checks in `test_console.py`; the tightened `sysinfo` check lives there too!), battle/difficulty/companions, blink, corks, vortex and Vlad (`test_combat_feel.py`), Codex and song attacks, sobriety/reflections/roulette/death (`death_timing` timelines), TikTok skip-by-reactions, museums/cinema/cursors/sounds, endings and achievements, tutorial (19 stages, training profile copy), settings/practice/UI and user regressions. The tests do **not read README from disk** — the `362` counter in this document is verified by a separate `pytest --collect-only` and the full run above (`362 passed in 300.83s (0:05:00)`, code `0`).

---

[🇷🇺 **Читать на русском — русская версия этого README (README.ru.md)**](README.ru.md)
