# 💻 In-game developer console (Ё / grave key)

> 🇬🇧/🇷🇺 <a href="console.ru.md">🇷🇺 Русская версия</a> · <a href="../README.md">⬆️ Main README</a>

The full console: hotkeys, autocomplete and search, the rich help, all commands and settings, and the FPS counter.

## 📑 In this file

- [💻 In-game developer console v0.1.0 (key `Ё` / grave)](console.md#sec-console)
- [⌨️ Console hotkeys (`Tab` / `Shift+Tab`, `Ctrl+R` and `Ctrl+S` inside search, `F12`, 200-entry history)](console.md#sec-c-keys)
- [🧭 Rich `help` and message language settings (RU / EN)](console.md#sec-c-help)
- [📋 All 41 canonical commands (in 5 categories, with every RU/EN alias)](console.md#sec-c-cmds)
- [⚙️ All 25 console-adjustable settings (`SETTINGS`, `settings`, `get`, `set`, `toggle`)](console.md#sec-c-set)
- [📈 FPS counter: the `Графика` settings tab AND the console (`show_fps`)](console.md#sec-fps)

---

<a id="sec-console"></a>
## 💻 In-game developer console v0.1.0 (key `Ё` / grave)

![In-game developer console v0.1.0 in battle — `help theme` output and Tab autocomplete hint](images/23_console.png)
*🖼️ Open in-game console (in the capture script it is opened on top of a «Сергей + Аня» battle — behind its bottom edge you can see the green meadow, player HUD `HP 140/140`, `Мана 100/100 (+3/с)` and the 6 ability tiles on the right!). The console panel itself is a dark semi-transparent strip spanning the full `1280 px` width and **`430 px` tall** (`height = min(h, 430)`), with bright cyan borders and accents — because the script ran `theme neon` right before this frame, switching the UI theme to `neon` («Неон из чата»)! Top-left title: **`КОНСОЛЬ v0.1.0  •  ` / Ё — закрыть`**, below it the grey hint line **`help <cmd>  |  Tab — дополнить  |  Ctrl+R — поиск  |  F12 — скриншот`**. The visible log shows the lower portion of the `help theme` card (`Аргументы:` with `- <тема>: Одна из: neon, bar, grass, gruvbox`, `Примеры:` with `> theme neon` and `> тема grass` plus their descriptions, and `Алиасы (синонимы) / Aliases [theme]: theme | тема` — the very top lines scrolled above the 11-line visible window!). Below them: `> theme neon` in cyan (because it starts with `>`), green `[OK] Тема интерфейса: neon` and yellow `Варианты (4): neon, bar, grass, gruvbox` (colored yellow because the string starts with `Варианты`). On the separate suggestion strip below the log: **`Tab — дальше по списку (1 из 4, сейчас: «neon»)  •  Shift+Tab — назад`**. And in the input line at the bottom is **`> theme neon |`**: the script set input to `theme ` and called `autocomplete()` once, which completed `neon` into the input line WITHOUT executing it!*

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

- The panel background is a semi-transparent fill of the current UI theme `(*th["bg"], 240)` (the theme can be switched right in the console with `theme neon`, `theme bar`, `theme grass`, `theme gruvbox` — frame `23` is blue-tinted precisely because the script ran `theme neon`!). A thin theme-colored frame (`2` px) around the panel perimeter.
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
| `nav` | **Меню, разделы и уровни** | Menus, sections & levels | 6 | `menu`, `open`, `start`, `inventory`, `passday`, `passall` |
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
| `theme` | `тема` | `theme <neon\|bar\|grass\|gruvbox>` | Change UI color theme (console included) | `<тема>` — One of: neon, bar, grass, gruvbox |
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
| `passday` | `пройти_день`, `зачёт`, `деньпройден`, `daypass` | `passday <day>` | Credit one story day of «Dimas Botyara's dacha» as passed | `<день>` — Story day number: 1, 2 or 3 (Tab autocompletes) |
| `passall` | `пройти_все`, `зачёт_всех`, `пройти_все_дни` | `passall` | Credit all three story days of «Dimas Botyara's dacha» as passed | — |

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
   - How the `open` command differs from the Python-API `App.open_section(key)`: the `open_section` method itself has a big `mapping` dict of **24 keys** to **15 unique scene classes** (15 core scene class names: `CodexScene`, `AchievementsScene`, `SergeyStickersScene`, `AnyaMuseumScene`, `VladMuseumScene`, `EmotesScene`, `CursorsScene`, `SoundsMuseumScene`, `EvidenceScene`, `EndingsGalleryScene`, `CinemaScene`, `PracticeDropsScene`, `StatsScene`, `SettingsScene`, `HelpScene`, with **9 extra keys in `mapping` as aliases to the same classes**: `sergey_museum` → `SergeyStickersScene`, `anya_museum` → `AnyaMuseumScene`, `vlad_museum` → `VladMuseumScene`, `emotes_gallery` → `EmotesScene`, `cursors_museum` → `CursorsScene`, `sounds_museum` → `SoundsMuseumScene`, `evidence_museum` → `EvidenceScene`, `endings_gallery` → `EndingsGalleryScene` and `practice_drops` → `PracticeDropsScene` — so 15 + 9 = **24** keys). The console `open` command, by gruvbox, only forwards its own allowed set from `allowed` (plus the special `settings`, `practice` and the informational `inventory`).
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
| `settings` (synonyms `настройки`, `параметры`) | `settings` (no args) | Prints **25 lines in alphabetical order** (`for k in sorted(SETTINGS):`) as `  <key> = <current value>   [<range hint>]`: for `float` the hint is `<min>..<max>` (e.g. `0.0..1.0`), for `bool` — `on/off`, for `choice` — the options joined by `/` (e.g. `neon/bar/grass/gruvbox`). |
| `get` (synonym `получить`) | `get <key>` (exactly 1 argument word) | Checks `len(args) != 1` (otherwise the error `Синтаксис: get <ключ> — например get master_volume`), resolves the name via `_resolve_setting(args[0])` and prints `<key> = <value>`. |
| `set` (synonyms `установить`, `задать`) | `set <key> <value>` (`len(args) >= 2`) | Takes the key from the **first** word after the command (`args[0]`), resolves it via `_resolve_setting`, and treats the rest of the source line after that key as the value `raw_val` (so spaces inside `choice` values, if any, are handled correctly, and for options like `'neon'` extra spaces are stripped!). Calls `_apply_setting(key, raw_value)` and on success prints `[OK] <key> = <value>`. |
| `toggle` (synonym `переключить`) | `toggle <boolean setting>` (exactly 1 argument word) | Resolves the key and **strictly checks its `SETTINGS` type is `'bool'`** — if you type `toggle тряска` (`screen_shake` is a `float`!), you get the live code error: `ERROR: screen_shake не логическая настройка — используйте set (help screen_shake)` (verified live on our `App`!). For `bool` it calls `_apply_setting(k, 'off' if current else 'on')` and writes `<key> = on (вкл)` or `off (выкл)` (note: even with `console_language='en'`, the `toggle` success line keeps the Russian `(вкл)`/`(выкл)` words — look at the literal in code: `f"{k} = {'on (вкл)' if val else 'off (выкл)'}"` — yes, those Russian words are hard-coded in the `toggle` line!). |
| `theme` (synonym `тема`) | `theme <neon/bar/grass/gruvbox>` | Quick interface-theme switch — checks `args[0].lower() in THEMES_ARG` (`['neon', 'bar', 'grass', 'gruvbox']`) and applies it through the same `ui_theme` setting (`_apply_setting('ui_theme', ...)`). Prints `[OK] Тема интерфейса: <value>`. |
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
| `ui_theme` | `choice` | `neon`, `bar`, `grass`, `gruvbox` | Color theme of menus and console (4 presets) | `тема` | ``bar`` |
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

![Settings — Graphics tab](images/02_settings_graphics.png)
*🖼️ The `Настройки и управление` screen (`SettingsScene`, tab index `tab=3` — **`Графика`**, highlighted pink). In the tab row from left to right: narrow `← Назад`, then 5 tab buttons: `Звук`, `Управление`, `Геймплей`, `Графика` (active), `Тема`. Top right note: `Звучит Sketchbook из пака (только .ogg)`. Inside the tab are exactly its 5 setting rows: `Режим отображения` (`Оконный` highlighted, next to `На весь экран` and `Оконный без рамки`), `Разрешение экрана` (an `Авто: 1280 × 720 ▼` button), `Ограничение FPS` (`60 FPS` with `-`/`+` buttons), `Фильтр масштабирования` (`Сглаживание: ВЫКЛ`), and `Счётчик производительности` (`Счётчик FPS: ВЫКЛ`). At the bottom: `Без рамки использует размер рабочего стола: 1024×768. F11 переключает оконный / fullscreen; кнопки применяются сразу.` (the `1024×768` value is genuinely reported by the headless SDL `dummy` desktop size during screenshot capture).*

The FPS counter is enabled by the **`show_fps`** setting (`False` by default in `DEFAULT_SETTINGS`) in two independent ways — both change **the same** `show_fps` setting:

1. **Via Settings → `Графика` tab (`tab=3`, 4th of the 5 tab buttons in the `Звук`, `Управление`, `Геймплей`, `Графика`, `Тема` row):**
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
