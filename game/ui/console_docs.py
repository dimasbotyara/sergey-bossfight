# -*- coding: utf-8 -*-
"""Структурированная справка для внутриигровой консоли (`help`, `help <команда>`).

Каждый текст хранится как пара `(русский, английский)` и выбирается через `GameConsole.tr`,
поэтому язык справки независимо переключается командой `language en` / `язык ru`, а названия
команд и аргументов одинаково принимают и русские, и английские синонимы.

Здесь документируются ВСЕ канонические команды из `ALIASES` (`game/ui/console.py`) — это
проверяется отдельным автотестом. Символы выбраны из поддерживаемых шрифтом Pixeloid (`—`, `•`, `…`, `«»`).
"""
from __future__ import annotations

# Порядок категорий в общем списке `help`:
CATEGORIES: list[tuple[str, str, str]] = [
    ("general", "Основные команды и консоль", "General & console"),
    ("settings", "Настройки, звук и интерфейс", "Settings, audio & UI"),
    ("nav", "Меню, разделы и уровни", "Menus, sections & levels"),
    ("battle", "Бой и состояние игрока", "Battle & player state"),
    ("cheats", "Читы и песочница (только в активном бою)", "Cheats & sandbox (active battle only)"),
]
CAT_TITLES: dict[str, tuple[str, str]] = {cid: (ru, en) for cid, ru, en in CATEGORIES}

# Запись команды:
#   cat, usage=(ru, en), short=(ru, en), desc=(ru, en),
#   args=[(sig, ru, en), ...], examples=[(cmd, ru, en), ...]
COMMANDS_DOC: dict[str, dict] = {
    # ------------------------------------------------------------- ОБЩИЕ
    "help": {
        "cat": "general",
        "usage": ("help [команда | настройка]", "help [command | setting]"),
        "short": ("Список команд по категориям или подробная справка о команде", "Command list by category or detailed help for one command"),
        "desc": (
            "Без аргументов выводит все команды, сгруппированные по категориям, с основными русскими синонимами. "
            "Если указать название команды или любой её синоним (например, hp, тп, бог), покажет подробную карточку: "
            "синтаксис, объяснение аргументов, особенности работы, примеры и полный список синонимов. "
            "Также можно передать имя настройки из списка settings — консоль покажет её допустимые значения и текущее значение.",
            "Without arguments, lists all commands grouped by category with their main Russian aliases. "
            "Pass a command name or any alias (e.g. hp, tp, god) to see a detailed card: syntax, argument descriptions, "
            "behavior notes, examples and every alias. You can also pass a setting key from `settings` to inspect its allowed values and current value.",
        ),
        "args": [
            ("команда", "Имя команды на английском или русском, либо один из синонимов", "Command name in English or Russian, or one of its aliases"),
            ("настройка", "Ключ настройки (например master_volume или difficulty)", "A setting key (e.g. master_volume or difficulty)"),
        ],
        "examples": [
            ("help", "Краткий список всех команд по категориям", "Compact list of all commands grouped by category"),
            ("help teleport", "Подробная справка о телепорте", "Detailed help about teleport"),
            ("помощь бог", "Справка о бессмертии на русском языке", "Russian help for godmode"),
            ("help difficulty", "Диапазон и варианты настройки сложности", "Range and choices of the difficulty setting"),
        ],
    },
    "mapedit": {
        "cat": "general",
        "usage": ("mapedit [редактор | editor]", "mapedit [редактор | editor]"),
        "short": ("Открыть редактор карт (уровни Дня 3): слои, столкновения, диалоги, превью", "Open the map editor (Day 3 levels): layers, collisions, dialogues, preview"),
        "desc": (
            "Открывает встроенный редактор карт. Карты сохраняются в assets/maps/ в JSON. "
            "Внутри: тайлы из kenney-набора, слои, столкновения, спавн, зелья, метка Навального, триггеры "
            "(диалоги, телепорт, бой, звук, музыка) и превью с ходьбой Димаса Ботяры.",
            "Opens the built-in map editor. Maps are saved as JSON in assets/maps/. "
            "Inside: Kenney tiles, layers, collisions, spawn, potions, Navalny marker, triggers "
            "(dialogue, teleport, battle, sound, music) and a preview where Dimas Botyara walks around.",
        ),
        "args": [],
        "examples": [
            ("mapedit", "Открыть редактор карт", "Open the map editor"),
            ("редактор", "То же самое русским синонимом", "Same, via Russian alias"),
        ],
    },
    "identify": {
        "cat": "general",
        "usage": ("identify", "identify"),
        "short": ("Открыть редактор-идентификатор тайлов Дня 3: типы и коллизии для 1078 тайлов kenney", "Open the Day 3 tile identifier editor: types and collisions for 1078 Kenney tiles"),
        "desc": (
            "Открывает встроенный идентификатор тайлов из assets/kenney_1-bit-pack/Tilesheet/colored_packed.png (49×22, 16 px). "
            "Каждому тайлу выдаётся обозначение: стены, декор со столкновениями, декор без столкновений, шрифт, иконки или пол; "
            "коллизия выставляется по типу автоматически и меняется клавишей C. Управление: 1–6 — тип, Enter — следующий тайл, "
            "стрелки — навигация, Tab — следующий неразобранный, G — карта всех тайлов, F — поиск по номеру или имени, S — сохранить, Shift+1–6 — весь ряд, Ctrl+1–6 — вся колонка, X — сброс обозначения, Ctrl+Z/Y — отмена/повтор; в карте: 1–6 — кисть, ПКМ — покрасить клетку, Shift+ПКМ — стереть, U — фильтр неразобранных. "
            "Результат пишется в assets/kenney_1-bit-pack/tile_definitions.json и подгружается при следующем открытии, поэтому работу можно продолжать в несколько подходов. Имена тайлов можно писать прямо в этом JSON (поле name у каждого номера; в файле полная таблица всех 1078 тайлов) и перечитывать файл клавишей R в редакторе.",
            "Opens the built-in identifier for tiles from assets/kenney_1-bit-pack/Tilesheet/colored_packed.png (49×22, 16 px). "
            "Each tile gets a designation: walls, decor (solid), decor (no collision), font, icons or floor; "
            "collision follows the type automatically and can be toggled with C. Controls: 1–6 — type, Enter — next tile, "
            "arrows — navigate, Tab — next unclassified, G — full tile map, F — search by number or name, S — save, Shift+1–6 — whole row, Ctrl+1–6 — whole column, X — clear designation, Ctrl+Z/Y — undo/redo; on the map: 1–6 — brush, RMB — paint a cell, Shift+RMB — erase, U — unclassified filter. "
            "The result is written to assets/kenney_1-bit-pack/tile_definitions.json and reloaded on the next open, so the work can continue across sessions. Tile names can be written directly in this JSON (the name field of each index; the file holds a full table of all 1078 tiles) and reloaded with R in the editor.",
        ),
        "args": [],
        "examples": [
            ("identify", "Открыть идентификатор тайлов", "Open the tile identifier"),
            ("тайлы", "То же самое русским синонимом", "Same, via Russian alias"),
        ],
    },
    "close": {
        "cat": "general",
        "usage": ("close", "close"),
        "short": ("Закрыть консоль и вернуться в игру", "Close the console and return to the game"),
        "desc": (
            "Закрывает панель консоли, возобновляет трек, который играл до её открытия (если сцена не переключилась), "
            "и не трогает уже стоящую игровую паузу. Работает так же, как клавиша Esc или физическая клавиша ` / Ё.",
            "Closes the console panel, resumes the track that was playing before opening it (unless the scene changed), "
            "and never clears an existing in-game pause. Equivalent to pressing Esc or the ` / Ё key.",
        ),
        "args": [],
        "examples": [("close", "Закрыть консоль (можно также Esc или ` / Ё)", "Close console (or press Esc / `)")],
    },
    "clear": {
        "cat": "general",
        "usage": ("clear", "clear"),
        "short": ("Очистить экран консоли (лог), но оставить историю ввода", "Clear console log lines while keeping input history"),
        "desc": (
            "Стирает все выведенные строки в окне консоли и сбрасывает прокрутку. При этом история введённых команд "
            "для стрелок вверх/вниз и поиска по Ctrl+R НЕ удаляется (её можно посмотреть командой history). "
            "Сочетание клавиш Ctrl+L внутри консоли делает то же самое.",
            "Erases all printed log lines and resets scrolling. Your command history for Up/Down arrows and Ctrl+R search "
            "is NOT deleted (view it with the history command). The Ctrl+L keyboard shortcut does the same thing.",
        ),
        "args": [],
        "examples": [("clear", "Очистить лог консоли", "Clear console output"), ("cls", "Короткий синоним clear", "Short alias for clear")],
    },
    "quit": {
        "cat": "general",
        "usage": ("quit", "quit"),
        "short": ("Выйти из игры полностью (с сохранением профиля)", "Quit the whole game (profile and settings are saved)"),
        "desc": (
            "Выставляет флаги завершения приложения (`running = False`, `quit_requested = True`). "
            "Штатный цикл завершается и вызывает `app.quit()`, который сохраняет профиль и настройки на диск. "
            "В отличие от `close`, закрывает именно игру, а не консоль.",
            "Sets the application exit flags (`running = False`, `quit_requested = True`). "
            "The main loop then finishes and calls `app.quit()`, saving your profile and settings. "
            "Unlike `close`, this quits the entire game, not just the console.",
        ),
        "args": [],
        "examples": [("quit", "Выйти из игры", "Quit game"), ("q", "Самый быстрый синоним", "Shortest alias")],
    },
    "history": {
        "cat": "general",
        "usage": ("history [N | clear]", "history [N | clear]"),
        "short": ("Показать историю введённых команд или очистить её", "Show command history or clear it"),
        "desc": (
            "Без параметров показывает последние 20 команд из истории с их порядковыми номерами. Параметр N (от 1 до 200) "
            "задаёт, сколько последних команд вывести. Вариант `history clear` полностью очищает историю и её файл. "
            "История автоматически сохраняется между запусками в файле console_history.txt в папке данных игры (до 200 записей). "
            "Удобнее всего искать в ней клавишами Ctrl+R (интерактивный поиск) или вводом начала команды и стрелкой вверх.",
            "With no arguments, prints the last 20 history entries with their numbers. N (1 to 200) sets how many recent "
            "entries to print. `history clear` wipes the history and its file. History is saved between launches in "
            "console_history.txt in the game data folder (up to 200 entries). Search it quickly with Ctrl+R or type a prefix and press Up.",
        ),
        "args": [
            ("N", "Необязательное число последних команд (1..200, по умолчанию 20)", "Optional number of recent commands (1..200, default 20)"),
            ("clear", "Слово clear/очистить — удалить всю историю", "The word clear/очистить — delete all history"),
        ],
        "examples": [
            ("history", "Последние 20 команд", "Last 20 commands"),
            ("история 50", "Последние 50 команд", "Last 50 commands"),
            ("history clear", "Очистить всю историю ввода", "Clear all input history"),
        ],
    },
    "sysinfo": {
        "cat": "general",
        "usage": ("sysinfo", "sysinfo"),
        "short": ("Показать информацию о процессоре, видеокарте, ОЗУ, ОС и окне", "Show CPU, GPU, RAM, OS and window info in console"),
        "desc": (
            "Собирает и выводит прямо внутриигровую консоль те же сведения, которые игра цветным логом пишет в терминал при запуске: "
            "модель процессора и ядра, видеокарта, объём ОЗУ (всего и доступно), версия ОС и название дистрибутива Linux, "
            "версии Python/pygame/SDL, видеодрайвер SDL, размер окна, FPS, сложность и папка сохранений. Дублируется в терминал.",
            "Collects and prints into the in-game console the same info shown in the colored terminal startup banner: "
            "CPU model and cores, GPU, RAM (total and available), OS version and Linux distro name, Python/pygame/SDL versions, "
            "SDL video driver, window size, FPS, difficulty and save folder path. Also logged to terminal.",
        ),
        "args": [],
        "examples": [("sysinfo", "Показать системную сводку в консоли", "Print system summary in console")],
    },
    "status": {
        "cat": "general",
        "usage": ("status", "status"),
        "short": ("Статус игры: версия, текущий экран, тема и показатели боя", "Game status: version, current scene, theme and battle stats"),
        "desc": (
            "Выводит версию игры, название активной сцены и цветовую тему интерфейса. Если вы сейчас в бою, дополнительно "
            "показывает HP игрока и Сергея, ману, трезвость и активные читы (бог, ноуклип, скорость), а также таймер боя.",
            "Prints the game version, active scene name and UI theme. When you are in a battle, also prints player and boss HP, "
            "mana, sobriety and active cheats (god, noclip, speed) plus battle time.",
        ),
        "args": [],
        "examples": [("status", "Показать текущий статус", "Show current status")],
    },
    "version": {
        "cat": "general",
        "usage": ("version", "version"),
        "short": ("Показать версию игры и Python", "Print game version and Python version"),
        "desc": (
            "Выводит точную версию «Сергей Боссфайт» (значение `game.__version__`) вместе с версией интерпретатора Python. "
            "Версия игры также отображается в заголовке окна, на стартовом баннере в терминале, в команде `python main.py --version` и в README.",
            "Prints the exact Sergey Bossfight version (the `game.__version__` value) together with the Python interpreter version. "
            "The game version also appears in the window title, terminal startup banner, `python main.py --version` and READMEs.",
        ),
        "args": [],
        "examples": [("version", "Показать версию игры", "Print game version"), ("версия", "Русский синоним", "Russian alias")],
    },
    "settings": {
        "cat": "settings",
        "usage": ("settings", "settings"),
        "short": ("Показать все доступные настройки с их значениями и диапазонами", "List all console-changeable settings with current values and ranges"),
        "desc": (
            "Выводит список всех настроек, которые разрешено менять через консоль (такие изменения не требуют пересоздания окна "
            "или перезагрузки текстур), вместе с текущим значением и допустимыми вариантами. Подробности о конкретной настройке: "
            "`help <имя_настройки>`, просмотр одной настройки: `get <ключ>`, изменение: `set <ключ> <значение>`.",
            "Prints every setting that can be safely changed from the console (no window/asset reinitialization needed), "
            "along with its current value and allowed range or choices. Details for a specific setting: `help <setting>`; "
            "inspect one value: `get <key>`; change one: `set <key> <value>`.",
        ),
        "args": [],
        "examples": [("settings", "Список всех настроек", "List all settings")],
    },
    "get": {
        "cat": "settings",
        "usage": ("get <настройка>", "get <setting>"),
        "short": ("Узнать текущее значение одной настройки", "Read the current value of one setting"),
        "desc": (
            "Выводит `ключ = значение` для указанной настройки. Ключ можно писать как английским именем (`master_volume`), "
            "так и русским псевдонимом (`громкость`, `музыка`, `фпс`, `тема`, `субтитры` и т.д.). "
            "Нажатие Tab сразу после `get ` дополняет названия настроек!",
            "Prints `key = value` for the given setting. You can type the English key (`master_volume`) or a Russian nickname "
            "(`громкость`, `музыка`, `фпс`, `тема`, `субтитры`, etc.). Press Tab after `get ` to autocomplete setting names!",
        ),
        "args": [("<настройка>", "Имя настройки из списка settings или русский псевдоним", "Setting key from `settings` or Russian alias")],
        "examples": [("get master_volume", "Показать общую громкость", "Show master volume"), ("получить фпс", "Показать состояние счётчика FPS", "Show FPS counter setting")],
    },
    "set": {
        "cat": "settings",
        "usage": ("set <настройка> <значение>", "set <setting> <value>"),
        "short": ("Изменить значение настройки (сохраняется в settings.json)", "Change a setting value (saved to settings.json)"),
        "desc": (
            "Устанавливает настройку в указанное значение с проверкой допустимого диапазона или списка вариантов. "
            "Логические настройки принимают on/off, вкл/выкл, 1/0, true/false, да/нет. Дробные числа можно писать и через запятую, и через точку. "
            "При ошибке ввода старое значение сохраняется. Изменения сразу применяются и сохраняются на диск. Для настроек изменения разрешены везде — и в меню, и в бою.",
            "Sets a setting to the given value after validating its allowed range or choices. "
            "Boolean settings accept on/off, вкл/выкл, 1/0, true/false, да/нет. Decimal numbers can use either a dot or a comma. "
            "Invalid input keeps the old value. Changes apply immediately and are saved to disk. Available anywhere — in menus and in battle.",
        ),
        "args": [
            ("<настройка>", "Ключ настройки (Tab дополняет!) или его русский псевдоним", "Setting key (Tab autocompletes!) or Russian alias"),
            ("<значение>", "Новое значение в допустимом диапазоне (для чисел) или вариант списка", "New value within allowed range (numbers) or choice"),
        ],
        "examples": [
            ("set master_volume 0.5", "Громкость 50%", "Master volume to 50%"),
            ("задать show_subtitles вкл", "Включить субтитры", "Turn subtitles on"),
            ("set difficulty nightmare", "Поставить сложность «Кошмар»", "Set difficulty to nightmare"),
        ],
    },
    "toggle": {
        "cat": "settings",
        "usage": ("toggle <логическая_настройка>", "toggle <boolean_setting>"),
        "short": ("Переключить логическую настройку (вкл/выкл наоборот)", "Toggle a boolean setting on or off"),
        "desc": (
            "Меняет булеву настройку на противоположную (`True` <-> `False`). Работает ТОЛЬКО для логических настроек "
            "(например `show_fps`, `reduce_flashes`, `custom_cursor`, `dynamic_window_title`); для числовых используйте `set`.",
            "Flips a boolean setting (`True` <-> `False`). Works ONLY for boolean settings "
            "(like `show_fps`, `reduce_flashes`, `custom_cursor`, `dynamic_window_title`); use `set` for numbers.",
        ),
        "args": [("<логическая_настройка>", "Булева настройка, например show_fps или dynamic_window_title", "Boolean setting such as show_fps or dynamic_window_title")],
        "examples": [("toggle show_fps", "Вкл/выкл счётчик FPS в углу", "Toggle the FPS counter"), ("переключить субтитры", "Переключить субтитры", "Toggle subtitles")],
    },
    "theme": {
        "cat": "settings",
        "usage": ("theme <neon|bar|grass|gruvbox>", "theme <neon|bar|grass|gruvbox>"),
        "short": ("Сменить цветовую тему интерфейса (включая саму консоль)", "Change UI color theme (console included)"),
        "desc": (
            "Быстрый способ поменять `ui_theme`. Доступны 4 темы: `neon` («Неон из чата»), `bar` («Паб „Пандемониум“»), "
            "`grass` («Огород Ани») и `gruvbox` («Gruvbox Dark»). Тема сразу меняет цвета меню и консоли.",
            "Shortcut for setting `ui_theme`. Four themes exist: `neon`, `bar`, `grass` and `gruvbox`. "
            "It immediately recolors menus and the console.",
        ),
        "args": [("<тема>", "Одна из: neon, bar, grass, gruvbox", "One of: neon, bar, grass, gruvbox")],
        "examples": [("theme neon", "Включить неоновую тему", "Switch to neon theme"), ("тема grass", "Включить тему «Огород Ани»", "Switch to grass theme")],
    },
    "language": {
        "cat": "settings",
        "usage": ("language <ru|en>", "language <ru|en>"),
        "short": ("Язык ответов внутриигровой консоли (ru или en)", "Language of in-game console messages (ru or en)"),
        "desc": (
            "Переключает язык сообщений консоли (`console_language`): русский (`ru`) или английский (`en`). "
            "Сами команды и синонимы продолжают пониматься на обоих языках независимо от этой настройки. "
            "Основной интерфейс игры остаётся русскоязычным — переводятся именно сообщения консоли.",
            "Switches `console_language` to Russian (`ru`) or English (`en`). Command names and aliases work in both languages "
            "regardless of this setting. Only console messages are translated; the game's main UI stays in Russian.",
        ),
        "args": [("<ru|en>", "ru — русские сообщения, en — английские", "ru — Russian messages, en — English messages")],
        "examples": [("language en", "Переключить консоль на английский", "Switch console to English"), ("язык ru", "Вернуть русский язык консоли", "Back to Russian console")],
    },
    "volume": {
        "cat": "settings",
        "usage": ("volume <0..1>", "volume <0..1>"),
        "short": ("Быстро задать общую громкость (`master_volume`)", "Quickly set master volume (`master_volume`)"),
        "desc": (
            "Сокращение для `set master_volume <значение>`. Значение от `0` (тишина) до `1` (полная громкость), например `0.5` — половина громкости. "
            "Помимо master_volume есть отдельные громкости музыки (`music_volume`), эффектов (`sfx_volume`), мемов (`meme_volume`), интерфейса (`ui_volume`) и видео (`video_volume`).",
            "Shortcut for `set master_volume <value>`. Range from `0` (silent) to `1` (full volume), e.g. `0.5` is half volume. "
            "Separate channels exist too: music_volume, sfx_volume, meme_volume, ui_volume and video_volume.",
        ),
        "args": [("<0..1>", "Уровень громкости от 0 до 1 (дробное число)", "Volume level from 0 to 1")],
        "examples": [("volume 0.5", "Поставить 50% общей громкости", "Set master volume to 50%"), ("громкость 0", "Убрать общую громкость до нуля", "Set master volume to zero")],
    },
    "mute": {
        "cat": "settings",
        "usage": ("mute", "mute"),
        "short": ("Выключить общий звук в 0 (с запоминанием прошлой громкости)", "Mute master volume to 0, remembering the previous level"),
        "desc": (
            "Запоминает текущую `master_volume` и ставит её в `0`. Если громкость уже 0, последняя ненулевая память сохраняется. "
            "Повторить звук можно командой `unmute`, которая вернёт ровно ту громкость, которая была до выключения звука.",
            "Remembers the current `master_volume` and sets it to `0`. Calling mute while already at 0 keeps the stored non-zero value. "
            "Use `unmute` to restore exactly the volume you had before muting.",
        ),
        "args": [],
        "examples": [("mute", "Включить тишину", "Mute audio"), ("unmute", "Вернуть звук", "Unmute audio")],
    },
    "unmute": {
        "cat": "settings",
        "usage": ("unmute", "unmute"),
        "short": ("Вернуть звук после `mute` (или 85%, если звук не глушили)", "Restore master volume after `mute` (or 0.85 if not muted before)"),
        "desc": (
            "Восстанавливает громкость, запомненную командой `mute` (либо значение до первого mute в текущей сессии консоли). "
            "Если `mute` ещё не вызывался, возвращает комфортные 0.85 (85%).",
            "Restores the volume saved by `mute` (or the value before the first mute this session). "
            "If `mute` was never called, restores a default of 0.85 (85%).",
        ),
        "args": [],
        "examples": [("unmute", "Восстановить громкость", "Restore volume")],
    },

    # ------------------------------------------------------------- МЕНЮ И УРОВНИ
    "menu": {
        "cat": "nav",
        "usage": ("menu", "menu"),
        "short": ("Выйти в главное меню (закрыв консоль)", "Return to the main menu (closing console)"),
        "desc": (
            "Закрывает консоль и вызывает `app.return_to_main_menu()` — полную смену сцены на `MainMenuScene` под музыку меню `Sketchbook`. "
            "Текущий бой при этом завершается. Отладочный заголовок окна сразу сменится на «Главное меню».",
            "Closes the console and calls `app.return_to_main_menu()` — replaces the scene with `MainMenuScene` playing the `Sketchbook` menu track. "
            "Any current battle ends. The dynamic window title switches to Main Menu right away.",
        ),
        "args": [],
        "examples": [("menu", "Вернуться в главное меню", "Go to main menu")],
    },
    "open": {
        "cat": "nav",
        "usage": ("open <раздел>", "open <section>"),
        "short": ("Открыть раздел меню: настройки, кодекс, музеи и др.", "Open a menu section: settings, codex, museums, etc."),
        "desc": (
            "Переходит в указанный раздел игры. Особенности: `settings` умеет открываться ПОВЕРХ паузы текущего боя "
            "(бой не пересоздаётся и его музыка не переключается!), остальные разделы открываются как новая базовая сцена — текущий бой завершается. "
            "Раздел инвентаря (`inventory`) честно сообщает, что инвентаря в игре пока нет.",
            "Switches to the requested section. Special behavior: `settings` can open ON TOP OF the current battle's pause "
            "(the battle is not recreated and its music keeps its place!). Other sections replace the base scene and end the current battle. "
            "`inventory` honestly reports that there is no inventory in the game yet.",
        ),
        "args": [
            ("<раздел>", "Короткое имя раздела на русском или английском (Tab покажет все варианты)", "Section name in English or Russian (Tab lists all options)"),
        ],
        "examples": [
            ("open settings", "Открыть настройки (из боя — поверх паузы)", "Open settings (over battle pause when in battle)"),
            ("открыть кодекс", "Открыть Кодекс приёмов Сергея", "Open Sergey's attack codex"),
            ("open cinema", "Открыть мем-кинотеатр (26 видео)", "Open meme cinema (26 videos)"),
        ],
    },
    "inventory": {
        "cat": "nav",
        "usage": ("inventory", "inventory"),
        "short": ("Сообщить, что инвентаря в игре пока нет", "Tell you there is no inventory in the game yet"),
        "desc": (
            "Заглушка на будущее: в «Сергей Боссфайт» предметы подбираются прямо с арены (баночки маны и сердечки здоровья падают с объектов "
            "и появляются на поляне и используются мгновенно при касании), поэтому отдельного окна рюкзака нет. "
            "Команда оставляет консоль открытой и выводит честное пояснение.",
            "Placeholder for future versions: in Sergey Bossfight items are picked up straight off the arena (mana potions and hearts spawn "
            "or drop from crates/barrels and apply on touch), so there is no backpack screen. Keeps the console open with a friendly message.",
        ),
        "args": [],
        "examples": [("inventory", "Проверить наличие инвентаря", "Check for an inventory"), ("инвентарь", "Русский синоним", "Russian alias")],
    },
    "passday": {
        "cat": "nav",
        "usage": ("passday <день>", "passday <day>"),
        "short": ("Зачитить один день сюжета «Дача димаса ботяры» как пройденный", "Credit one story day of «Дimas Botyara's dacha» as passed"),
        "desc": (
            "Сразу отмечает выбранный день сюжета (1, 2 или 3) в профиле как пройденный (`story.completed`) и сохраняет прогресс — "
            "без запуска сценки и смены экрана. Это отладочная команда: она не запускает сам день, не выдаёт достижения за прохождение "
            "и не трогает текущую сцену. Если день уже зачтён — сообщает, что ничего не менялось. Дни сюжета проходятся строго по очереди, "
            "поэтому после зачёта дня N открывает доступ к дню N+1.",
            "Immediately marks the chosen story day (1, 2 or 3) as passed in the profile (`story.completed`) and saves the progress — "
            "without starting the day scene and without switching screens. This is a developer command: it does not launch the day itself, "
            "grants no completion achievements and leaves the current scene untouched. If the day was already credited, it reports nothing changed. "
            "Story days are strictly sequential, so crediting day N unlocks day N+1.",
        ),
        "args": [
            ("<день>", "Номер дня сюжета: 1, 2 или 3 (Tab дополнит)", "Story day number: 1, 2 or 3 (Tab autocompletes)"),
        ],
        "examples": [
            ("passday 1", "Зачитить День 1 сюжета", "Credit story Day 1"),
            ("пройти_день 2", "Зачитить День 2 русским синонимом", "Credit Day 2 via Russian alias"),
            ("зачёт 3", "Зачитить День 3 синонимом", "Credit Day 3 via alias"),
        ],
    },
    "passall": {
        "cat": "nav",
        "usage": ("passall", "passall"),
        "short": ("Зачитить все три дня сюжета «Дача димаса ботяры» как пройденные", "Credit all three story days of «Dimas Botyara's dacha» as passed"),
        "desc": (
            "За один вызов отмечает все три дня сюжета (1, 2, 3) в профиле как пройденные и сохраняет прогресс — без запуска сценок и смены экрана. "
            "Подходит, чтобы сразу открыть экран выбора дней (и магазин после Дня 3) без игрательного прохождения. Это отладочная команда: "
            "не выдаёт достижения и не трогает текущую сцену. Если все дни уже зачтены — сообщает, что ничего не менялось.",
            "In one call marks all three story days (1, 2, 3) as passed in the profile and saves the progress — without starting any day scenes "
            "and without switching screens. Handy to open the day-select screen (and the shop after Day 3) without playing through. "
            "This is a developer command: it grants no achievements and leaves the current scene untouched. If all days were already credited, "
            "it reports nothing changed.",
        ),
        "args": [],
        "examples": [
            ("passall", "Зачитить все три дня сюжета", "Credit all three story days"),
            ("пройти_все", "То же самое русским синонимом", "Same via Russian alias"),
        ],
    },
    "start": {
        "cat": "nav",
        "usage": ("start <anya|famsul>", "start <anya|famsul>"),
        "short": ("Мгновенно начать бой на выбранном уровне (сразу в бой, без интро)", "Start a battle on a chosen level right away (skips intro)"),
        "desc": (
            "Запускает `BattleScene` с `skip_intro=True` — сразу на арену без предбоевого диалога! "
            "Уровни (режимы): `anya` («Сергей + Аня», дача димаса ботяры, трек `fireflies.ogg` — «Светлячки в небе») и `famsul` («Сергей + Фам Суль», "
            "бар «Пандемониум», трек `demons_shot.ogg` — DEMON'S-SHOT со словами и трезвостью). Старый бой и оверлеи при этом аккуратно закрываются.",
            "Starts `BattleScene` with `skip_intro=True` — straight into the arena with no intro dialogue! "
            "Levels (modes): `anya` (Sergey + Anya, Sergey's garden, `fireflies.ogg`) and `famsul` (Sergey + Famsul, Pandemonium bar, "
            "`demons_shot.ogg` with lyrics and sobriety). Any previous battle and overlays are cleaned up properly.",
        ),
        "args": [
            ("<anya|famsul>", "anya (синоним аня) — бой с Аней на даче димаса ботяры; famsul (фамсуль/фам) — бой с Фам Суль на даче димаса ботяры", "anya (аня) — Anya mode at the dacha of димас ботяра; famsul (фамсуль/фам) — Famsul mode at the dacha of димас ботяра"),
        ],
        "examples": [("start anya", "Начать «Сергей + Аня»", "Start Sergey + Anya"), ("бой famsul", "Начать «Сергей + Фам Суль»", "Start Sergey + Famsul")],
    },

    # ------------------------------------------------------------- БОЙ
    "pause": {
        "cat": "battle",
        "usage": ("pause", "pause"),
        "short": ("Поставить бой на паузу и закрыть консоль", "Pause the battle and close console"),
        "desc": (
            "Требует активного боя (`state == 'fight'`) и отсутствия других экранов поверх боя (если открыты видео, рулетка или сцена паузы — "
            "команда попросит сначала закрыть их). Ставит `paused = True`, замораживает часы боя, песни и дропы, ставит музыку на паузу и закрывает консоль. "
            "Вернуться можно кнопкой «Продолжить» в меню паузы или консольной командой `resume` (открыть консоль на паузе можно снова по ` / Ё).",
            "Requires an active battle (`state == 'fight'`) with no overlays on top (if video, roulette or an overlay screen is open, close it first). "
            "Sets `paused = True`, freezes battle/song/drop clocks, pauses battle music and closes the console. Resume with the pause menu button or `resume`.",
        ),
        "args": [],
        "examples": [("pause", "Заморозить бой", "Freeze the battle")],
    },
    "resume": {
        "cat": "battle",
        "usage": ("resume", "resume"),
        "short": ("Снять игровую паузу боя и продолжить игру", "Unpause the battle and continue playing"),
        "desc": (
            "Работает только в активном бою при `state == 'fight'` и если поверх боя не открыты видео, шот-рулетка или экраны стека паузы. "
            "Снимает игровую паузу (`paused = False`), закрывает панель консоли и синхронизирует состояние музыки с ходом боя. "
            "Если нужно просто закрыть консоль, НЕ меняя уже стоящую игровую паузу, нажимайте `Esc`, клавишу ` / Ё или команду `close`.",
            "Works only in an active battle (`state == 'fight'`) with no overlays (video, roulette or pause-stack screens) open on top. "
            "Clears the in-game pause (`paused = False`), closes the console and re-syncs battle music state. "
            "To close only the console WITHOUT changing an existing game pause, press `Esc` or the ` / Ё key, or run `close`.",
        ),
        "args": [],
        "examples": [("resume", "Продолжить бой", "Resume battle"), ("продолжить", "Русский синоним", "Russian alias")],
    },
    "position": {
        "cat": "battle",
        "usage": ("position", "position"),
        "short": ("Показать мировые координаты димаса ботяра (x, y)", "Print Dimas Botyara's world position (x, y)"),
        "desc": (
            "Печатает текущие координаты игрока в мировой системе арены. Центр круглой арены — точка `(0, 0)`; "
            "безопасный радиус круга составляет 1235 пикселей (полный диаметр арены — 2560 мировых пикселей, обзор камеры — диаметр 1280). "
            "Координаты удобно сразу передавать в команду `teleport`.",
            "Prints the player's current world coordinates. The center of the circular arena is `(0, 0)`; safe circle radius is "
            "1235 px (full arena diameter 2560 px, camera view diameter 1280 px). Feed these coordinates to `teleport`.",
        ),
        "args": [],
        "examples": [("position", "Узнать, где я сейчас", "Find where you are"), ("tp 0 0", "Телепорт обратно в центр поляны", "Teleport back to arena center")],
    },

    # ------------------------------------------------------------- ЧИТЫ
    "god": {
        "cat": "cheats",
        "usage": ("god [on|off|toggle]", "god [on|off|toggle]"),
        "short": ("Режим бога (бессмертие): вкл/выкл, по умолчанию переключает", "Godmode (invincibility): turn on/off, toggles if omitted"),
        "desc": (
            "Включает или выключает флаг `cheat_god` текущего боя. В боге игрок не получает урон (`_hurt_player` сразу возвращает False) "
            "и не умирает от опьянения в бою с Фам Суль. Без аргумента просто переключает состояние. "
            "Работает только в активной фазе боя (`state == 'fight'`), а при старте нового боя читы всегда сбрасываются.",
            "Enables or disables `cheat_god` for the current battle. While active, you take no damage and cannot die from intoxication. "
            "Omitting the argument toggles it. Only available during active fight (`state == 'fight'`) and resets on new battles.",
        ),
        "args": [("[on|off]", "Вкл (`on`, `вкл`, `1`, `да`) или выкл (`off`, `выкл`, `0`, `нет`); пусто — переключить", "On (`on`, `1`) or off (`off`, `0`); omitted toggles")],
        "examples": [("god", "Переключить бессмертие", "Toggle godmode"), ("бог вкл", "Включить бессмертие наверняка", "Force godmode on")],
    },
    "noclip": {
        "cat": "cheats",
        "usage": ("noclip [on|off|toggle]", "noclip [on|off|toggle]"),
        "short": ("Режим «призрака» (проход сквозь объекты и границы арены)", "Noclip ghost mode (walk through props and arena bounds)"),
        "desc": (
            "Устанавливает `cheat_noclip` в текущем бою. При включённом ноуклипе при движении игрока не выталкивают ящики, бочки и препятствия арены "
            "и не ограничивают безопасным кругом (функция `push_out` пропускается в движковом коде боя). "
            "Отлично сочетается с `teleport` и `speed`. Сбрасывается новым боем.",
            "Sets `cheat_noclip` for the current battle. With noclip on, player movement skips obstacle push-out and arena boundary clamping. "
            "Pairs nicely with `teleport` and `speed`. Reset by starting a new battle.",
        ),
        "args": [("[on|off]", "Вкл/выкл (если не указано — переключает)", "On/off (toggles when omitted)")],
        "examples": [("noclip on", "Ходить сквозь всё", "Enable noclip"), ("ноуклип", "Переключить ноуклип", "Toggle noclip")],
    },
    "speed": {
        "cat": "cheats",
        "usage": ("speed <0.1..5>", "speed <0.1..5>"),
        "short": ("Множитель скорости бега игрока (от 0.1x до 5x)", "Player movement speed multiplier (0.1x to 5x)"),
        "desc": (
            "Меняет `cheat_speed` — множитель базовой скорости димаса ботяра (базовая скорость равна 270 пикс/с, то есть при `speed 2` "
            "это около 540 пикс/с). Диапазон ограничен от `0.1` до `5.0`, чтобы игрок не терял управление. "
            "Действует только на бег игрока в текущем бою, часы музыки и скорость атак Сергея не ускоряет.",
            "Changes `cheat_speed` — a multiplier on base player speed (base is 270 px/s, so `speed 2` is roughly 540 px/s). "
            "Allowed range is `0.1` to `5.0`. Affects only player movement speed in the current battle, not music or boss timers.",
        ),
        "args": [("<0.1..5>", "Число от 0.1 до 5 (можно с дробной частью через точку или запятую)", "Number between 0.1 and 5")],
        "examples": [("speed 2", "Бегать вдвое быстрее", "Run twice as fast"), ("скорость 1", "Вернуть обычную скорость", "Reset to normal speed")],
    },
    "health": {
        "cat": "cheats",
        "usage": ("health <0..max>", "health <0..max>"),
        "short": ("Установить HP игрока (от 0 до максимума, базовый максимум 140)", "Set player HP (0 to max HP, base max is 140)"),
        "desc": (
            "Присваивает `player_hp` число в диапазоне от `0` до текущего максимального здоровья `max_player_hp` (по умолчанию 140). "
            "Установка `0` оставляет HP равным нулю — реальная проверка смерти и переход на экран смерти сработают на следующем кадре боя. "
            "Если нужно просто вылечиться до полного без учёта числа, используйте удобную `heal`.",
            "Assigns `player_hp` a number from `0` up to `max_player_hp` (default 140). Setting `0` makes HP zero — "
            "the battle update loop handles death on the next frame. Use `heal` to fill health without specifying numbers.",
        ),
        "args": [("<число>", "HP игрока от 0 до максимума (максимум смотрите в `status`)", "Player HP from 0 to max (see max in `status`)")],
        "examples": [("hp 100", "Поставить 100 HP", "Set HP to 100"), ("хп 1", "Оставить 1 HP для хардкора", "Set HP to 1 for a challenge")],
    },
    "bosshealth": {
        "cat": "cheats",
        "usage": ("bosshealth <0..max>", "bosshealth <0..max>"),
        "short": ("Установить HP босса Сергея (максимум зависит от сложности)", "Set boss Sergey's HP (maximum depends on difficulty)"),
        "desc": (
            "Присваивает `boss_hp` значение от `0` до `boss_max_hp` (зависит от сложности: от 2400 на «Прогулке» до 21600 на «Кошмаре»). "
            "При `0` победа над Сергеем наступит автоматически на следующем кадре боя (проверка `boss_hp <= 0` в цикле боя). "
            "Для мгновенной постановки `0` в одно слово есть команда `killboss`.",
            "Sets `boss_hp` from `0` up to `boss_max_hp` (depends on difficulty: 2400 on Story to 21600 on Nightmare). At `0`, victory triggers on the next battle frame. "
            "Use `killboss` as a zero-argument shortcut.",
        ),
        "args": [("<число>", "Здоровье босса от 0 до максимума (максимум смотрите в `status`)", "Boss HP from 0 to max (see max in `status`)")],
        "examples": [("bosshp 1000", "Оставить Сергею 1000 HP", "Leave Sergey at 1000 HP"), ("боссхп 2400", "Поставить Сергею 2400 HP", "Set Sergey to 2400 HP")],
    },
    "mana": {
        "cat": "cheats",
        "usage": ("mana <0..max>", "mana <0..max>"),
        "short": ("Установить ману игрока (0..100 и выше до текущего max)", "Set player mana (0 up to current max mana)"),
        "desc": (
            "Присваивает `player_mana` значение от `0` до `max_player_mana` (базовый максимум — 100 маны). "
            "Напоминание: мана и так пассивно восстанавливается со скоростью +3 единицы в секунду, но чит помогает сразу проверить ульту или щит.",
            "Sets `player_mana` between `0` and `max_player_mana` (base maximum is 100). "
            "Mana naturally regenerates at +3 per second anyway, but this command gives instant mana.",
        ),
        "args": [("<число>", "Количество маны от 0 до max_player_mana", "Mana amount from 0 to max_player_mana")],
        "examples": [("mana 100", "Полная мана для ульты", "Full mana for ult"), ("мана 50", "Поставить 50 маны", "Set mana to 50")],
    },
    "sobriety": {
        "cat": "cheats",
        "usage": ("sobriety <0..100>", "sobriety <0..100>"),
        "short": ("Установить шкалу трезвости 0–100% (только режим Фам Суль)", "Set sobriety 0–100% (Famsul mode only)"),
        "desc": (
            "Команда специально для уровня «Сергей + Фам Суль» (бар «Пандемониум»), где действует хмель! "
            "Устанавливает трезвость в процентах: `100` — полностью трезвый (опьянение `player_drunk` становится 0), `50` — наполовину пьяный, "
            "`0` — полный хмель, который приведёт к смерти на следующем кадре боя, если не включён `god on`! В режиме с Аней команда выдаёт ошибку с подсказкой.",
            "Specifically for the Famsul battle (Pandemonium bar) where intoxication is active. "
            "Sets sobriety percent: `100` — completely sober (`player_drunk` becomes 0), `50` — half drunk, "
            "`0` — completely drunk (fatal next frame unless `god on`!). In Anya mode it prints a hint error.",
        ),
        "args": [("<0..100>", "Процент трезвости: 100 = трезвый, 0 = опьянение 100", "Sobriety percentage: 100 = sober, 0 = blackout drunk")],
        "examples": [("sobriety 100", "Мгновенно протрезветь", "Become 100% sober"), ("трезвость 25", "Установить 25% трезвости", "Set sobriety to 25%")],
    },
    "heal": {
        "cat": "cheats",
        "usage": ("heal", "heal"),
        "short": ("Восстановить HP и ману игрока до полного максимума", "Fully restore player HP and mana"),
        "desc": (
            "В одно нажатие ставит `player_hp = max_player_hp` и `player_mana = max_player_mana`. "
            "Важно: команда лечит здоровье и ману, но НЕ влияет на трезвость и шкалу хмеля Фам Суль — в баре с опьянением используйте ещё и `sobriety 100`.",
            "Instantly sets `player_hp = max_player_hp` and `player_mana = max_player_mana`. "
            "Note: it does not sober you up — in Famsul mode use `sobriety 100` as well if drunk.",
        ),
        "args": [],
        "examples": [("heal", "Полное HP и мана", "Full HP and mana"), ("лечить", "Русский синоним", "Russian alias")],
    },
    "killboss": {
        "cat": "cheats",
        "usage": ("killboss", "killboss"),
        "short": ("Обнулить здоровье Сергея (`boss_hp = 0`) — быстрая победа", "Set boss HP to zero (`boss_hp = 0`) for a quick win"),
        "desc": (
            "Мгновенно ставит `boss_hp` равным `0`. На следующем обновлении боя сработает стандартный механизм победы: "
            "Сергей будет повержен и появится праздничный экран победы с переходом к выбору 6 концовок. "
            "Обратите внимание: такая победа использует обычный путь победы движка.",
            "Instantly sets `boss_hp` to `0`. On the next battle update, the normal victory flow runs and opens the victory panel "
            "leading to choosing one of the 6 endings.",
        ),
        "args": [],
        "examples": [("killboss", "Повергнуть Сергея без боя", "Defeat Sergey instantly"), ("убитьбосса", "Русский синоним", "Russian alias")],
    },
    "cooldowns": {
        "cat": "cheats",
        "usage": ("cooldowns", "cooldowns"),
        "short": ("Сбросить все перезарядки приёмов димаса ботяра в 0", "Reset all Dimas Botyara skill cooldowns to 0"),
        "desc": (
            "Мгновенно обнуляет шесть таймеров перезарядки игрока: выстрел маной (`shot_cd`), мана-дуга/клинок (`slash_cd`), "
            "парирование (`parry_cd`), рывок (`dash_cd`), блинк (`blink_cd`) и ульта «Фембой-прилив» (`ult_cd`). "
            "Позволяет кастовать способности подряд без ожидания!",
            "Instantly zeros six player cooldown timers: mana shot (`shot_cd`), mana blade (`slash_cd`), parry (`parry_cd`), "
            "dash (`dash_cd`), blink (`blink_cd`) and FEMBOY ult (`ult_cd`). Cast skills back-to-back!",
        ),
        "args": [],
        "examples": [("cd", "Сбросить откаты (короткий синоним)", "Reset cooldowns (short alias)")],
    },
    "projectiles": {
        "cat": "cheats",
        "usage": ("projectiles", "projectiles"),
        "short": ("Удалить все летящие снаряды с арены (список `projectiles`)", "Clear all flying projectiles from the arena"),
        "desc": (
            "Очищает список вражеских и прочих снарядов `battle.projectiles` (`collection.clear()`), показывая в логе, сколько штук удалено. "
            "Самих источников атак (Сергея и его таймеры) не выключает — Сергей продолжит пускать новые приёмы! "
            "Для очистки наземных луж/ловушек используйте `hazards`.",
            "Clears the `battle.projectiles` list and reports how many objects were removed. Does not stop Sergey from firing new attacks. "
            "Use `hazards` to clear ground hazards like puddles and zones.",
        ),
        "args": [],
        "examples": [("projectiles", "Разобрать все снаряды с экрана", "Wipe projectiles off screen")],
    },
    "hazards": {
        "cat": "cheats",
        "usage": ("hazards", "hazards"),
        "short": ("Удалить все опасные зоны/лужи на земле (список `hazards`)", "Clear all hazards/puddles on the ground (`hazards`)"),
        "desc": (
            "Очищает список опасных зон арены `battle.hazards` (например кислых луж лимонада и подобных напольных ловушек) и пишет, сколько удалено. "
            "Снаряды в воздухе этим не удаляются — для них есть команда `projectiles`.",
            "Clears `battle.hazards` (dangerous ground zones such as sour lemon puddles) and reports the count. "
            "Airborne bullets are unaffected — use `projectiles` for those.",
        ),
        "args": [],
        "examples": [("hazards", "Убрать опасности с травы", "Clear arena hazards")],
    },
    "resetcheats": {
        "cat": "cheats",
        "usage": ("resetcheats", "resetcheats"),
        "short": ("Выключить все читы (god, noclip, speed = 1)", "Turn off active cheats (god, noclip, speed back to 1)"),
        "desc": (
            "Быстрый «честный режим»: ставит `cheat_god = False`, `cheat_noclip = False` и `cheat_speed = 1.0` в текущем бою. "
            "HP и позиция персонажа при этом не меняются. Работает в активном бою.",
            "One-click fair mode: sets `cheat_god = False`, `cheat_noclip = False` and `cheat_speed = 1.0` in the current battle. "
            "Does not change current HP or position. Requires an active battle.",
        ),
        "args": [],
        "examples": [("resetcheats", "Сбросить читы в один клик", "Reset all cheats")],
    },
    "teleport": {
        "cat": "cheats",
        "usage": ("teleport <x> <y>", "teleport <x> <y>"),
        "short": ("Переместить игрока в мировые координаты (x, y)", "Move player to world coordinates (x, y)"),
        "desc": (
            "Мгновенно обновляет позицию игрока `player_pos` на указанные мировые координаты (`x` и `y` от `-5000` до `5000`). "
            "Центр круглой арены — `(0, 0)`, безопасный радиус — 1235 пикселей (диаметр поляны — 2560 пикселей). "
            "Важно: при выключенном `noclip` на следующем шаге движения движок (`push_out` / `clamp_to_arena`) вернёт персонажа внутрь допустимого круга, "
            "если вы телепортировались за пределы арены. Посмотреть текущие координаты можно командой `position`.",
            "Instantly updates `player_pos` to the given world coordinates (`x` and `y` in `-5000..5000`). "
            "Arena center is `(0, 0)` with a safe radius of 1235 px (full diameter 2560 px). "
            "Note: with `noclip` off, the next movement step clamps you back inside the safe arena circle if you teleported outside it.",
        ),
        "args": [
            ("<x>", "Горизонтальная мировая координата (-5000..5000; 0 — центр)", "World X coordinate (-5000..5000; 0 is center)"),
            ("<y>", "Вертикальная мировая координата (-5000..5000; отрицательная — выше центра)", "World Y coordinate (-5000..5000; negative is up)"),
        ],
        "examples": [("tp 0 0", "В центр поляны", "Teleport to arena center"), ("телепорт 300 -150", "На северо-восток от центра", "Move 300 right and 150 up")],
    },
    "femboy": {
        "cat": "cheats",
        "usage": ("femboy <0..300>", "femboy <0..300>"),
        "short": ("Установить таймер формы «Фембой-прилив» в секундах", "Set FEMBOY form timer (`femboy_timer`) in seconds"),
        "desc": (
            "Задаёт оставшееся время особой формы «Фембой-прилив» (`battle.femboy_timer`) от `0` до `300` секунд (обычная ульта длится 16 с). "
            "В форме фембоя спрайт игрока становится высоким, выстрелы маны превращаются в веер сердечек, а мана восстанавливается заметно быстрее. "
            "`femboy 0` ставит таймер формы в ноль.",
            "Sets remaining time of the FEMBOY surge form (`battle.femboy_timer`) from `0` to `300` seconds (normal ult is 16s). "
            "In femboy form you shoot a fan of hearts and mana regen is boosted. `femboy 0` sets the timer to zero.",
        ),
        "args": [("<секунды>", "Число секунд от 0 до 300 (например 16, 30, 60)", "Seconds from 0 to 300 (e.g. 16, 30, 60)")],
        "examples": [("femboy 30", "30 секунд фембой-формы", "30 seconds of femboy form"), ("фембой 16", "Стандартные 16 секунд ульты", "Standard 16s ult duration")],
    },

    # ------------------------------------------------------------- НОВЫЕ ДОПОЛНИТЕЛЬНЫЕ КОМАНДЫ
    "title": {
        "cat": "general",
        "usage": ("title [текст | reset]", "title [text | reset]"),
        "short": ("Показать, сменить или вернуть автоматический заголовок окна", "Show, override or reset the game window title"),
        "desc": (
            "Без аргументов показывает текущий заголовок окна (через `pygame.display.get_caption()`). "
            "Команда `title <любой текст>` ставит ваш собственный текст в заголовок окна (слова можно писать без кавычек!). "
            "По умолчанию заголовок игры автоматически меняется под ситуацию: настройки с названием вкладки, уровень боя («Сергей + Аня» на даче димаса ботяры "
            "или «Сергей + Фам Суль» в баре «Пандемониум»), пауза, шот-рулетка, тикток, текущий дроп музыки, этап обучения, экран смерти (лежит тушка / VHS / "
            "разочарованный Сергей), возрождение Re:Zero, победа, музеи и кодекс. Чтобы вернуть автоматический режим после ручного текста — `title reset` (или `auto`). "
            "Выключить автоматическую смену заголовка совсем можно командой `toggle dynamic_window_title`.",
            "With no arguments, prints the current window caption. `title <any text>` sets your custom window title (spaces without quotes work!). "
            "By default the game updates the window title dynamically to match what you are doing: settings with the active tab name, the current battle level "
            "(Sergey + Anya on the meadow or Sergey + Famsul in Pandemonium bar), pause, shot roulette, TikTok takeover, active music drop, tutorial stage, "
            "death screen (corpse / VHS / disappointed Sergey), Re:Zero retry, victory, museums and codex. Use `title reset` (or `auto`) to go back to automatic "
            "mode after setting a custom text. To completely disable automatic titles, run `toggle dynamic_window_title`.",
        ),
        "args": [
            ("[текст]", "Ваш текст для заголовка окна (сохраняет версию игры рядом)", "Your custom window title text"),
            ("reset / auto", "Сброс ручного заголовка и возврат к автоматическому", "Reset manual title back to automatic mode"),
        ],
        "examples": [
            ("title", "Узнать текущий заголовок окна", "Print current window title"),
            ("title Привет, это Димас!", "Поставить свой заголовок окна", "Set a custom title"),
            ("title reset", "Вернуть умный автоматический заголовок", "Restore smart automatic titles"),
        ],
    },
    "playerdmg": {
        "cat": "cheats",
        "usage": ("playerdmg <0..10>", "playerdmg <0..10>"),
        "short": ("Множитель урона атак игрока", "Multiplier for player attack damage"),
        "desc": (
            "Умножает урон атак игрока (мана, отражённые снаряды, перехват компаньонки) по Сергею на указанный коэффициент.",
            "Multiplies damage dealt by player attacks (mana, reflected shots, intercepts) to Sergey.",
        ),
        "args": [("множитель", "Число от 0 до 10 (1 — обычно)", "Float from 0 to 10 (1 is normal)")],
        "examples": [("playerdmg 2.5", "Усилить урон игрока в 2.5 раза", "2.5x player damage"), ("урон_игрока 1", "Вернуть обычный урон", "Restore normal damage")],
    },
    "damagetaken": {
        "cat": "cheats",
        "usage": ("damagetaken <0..10>", "damagetaken <0..10>"),
        "short": ("Множитель урона по игроку", "Multiplier for damage taken by player"),
        "desc": (
            "Умножает весь входящий урон по игроку (от атак босса и опасностей) на заданный множитель.",
            "Multiplies all incoming damage taken by the player.",
        ),
        "args": [("множитель", "Число от 0 до 10 (1 — обычно, 0 — без урона)", "Float from 0 to 10 (1 normal, 0 no damage)")],
        "examples": [("damagetaken 0.5", "Получать вдвое меньше урона", "Take half damage"), ("урон_по_игроку 2", "Усложнить бой вдвое", "Take double damage")],
    },
    "bossdmg": {
        "cat": "cheats",
        "usage": ("bossdmg <0..10>", "bossdmg <0..10>"),
        "short": ("Множитель всего урона по боссу", "Multiplier for all damage dealt to boss"),
        "desc": (
            "Умножает вообще любой урон, который получает Сергей (игрок, Влад, бочки, вирус, рулетка).",
            "Multiplies all damage Sergey receives from any source (player, Vlad, barrels, virus, roulette).",
        ),
        "args": [("множитель", "Число от 0 до 10 (1 — обычно)", "Float from 0 to 10 (1 is normal)")],
        "examples": [("bossdmg 3", "Сергей получает втрое больше урона", "Sergey takes 3x damage"), ("урон_по_боссу 1", "Сбросить множитель", "Reset multiplier")],
    },
    "projspeed": {
        "cat": "cheats",
        "usage": ("projspeed <0.1..5>", "projspeed <0.1..5>"),
        "short": ("Множитель скорости вражеских снарядов", "Multiplier for enemy projectile speed"),
        "desc": (
            "Изменяет скорость полёта снарядов Сергея во время боя (полезно для тренировки или хардкора).",
            "Scales enemy projectile flight speed during battle.",
        ),
        "args": [("множитель", "Число от 0.1 до 5 (1 — обычно)", "Float from 0.1 to 5 (1 is normal)")],
        "examples": [("projspeed 0.5", "Замедлить снаряды вдвое", "Half projectile speed"), ("скорость_снарядов 1.5", "Ускорить снаряды на 50%", "50% faster projectiles")],
    },
    "infinitemana": {
        "cat": "cheats",
        "usage": ("infinitemana [on|off]", "infinitemana [on|off]"),
        "short": ("Бесконечная мана на весь бой", "Toggle infinite mana for the battle"),
        "desc": (
            "Всегда держит ману на максимуме и делает стоимость способностей равной 0.",
            "Keeps mana permanently at max and makes all ability mana costs 0.",
        ),
        "args": [("[on|off]", "Явно включить или выключить (без аргумента — переключить)", "Explicitly enable/disable (omit to toggle)")],
        "examples": [("infinitemana on", "Включить бесконечную ману", "Enable infinite mana"), ("бесконечная_мана", "Переключить режим", "Toggle infinite mana")],
    },
    "screenshot": {
        "cat": "general",
        "usage": ("screenshot [имя_файла]", "screenshot [filename]"),
        "short": ("Сохранить скриншот холста 1280×720 в PNG (как F12)", "Save a 1280×720 canvas screenshot to PNG (same as F12)"),
        "desc": (
            "Сохраняет текущий кадр игрового холста в папку `screenshots` внутри каталога данных игры (`~/.local/share/sergey-bossfight/screenshots/` на Linux "
            "по умолчанию или путь из `SERGEY_BOSSFIGHT_DATA_DIR`). Можно указать своё имя без расширения — консоль сама добавит `.png` и не даст выйти за пределы папки "
            "(символы `..` и `/` очищаются). Если файл с таким именем уже есть, добавляется `_2`, `_3` и так далее. "
            "В любой момент (даже при открытой консоли) скриншот снимается клавишей F12! "
            "А для автоматической съёмки всей галереи экранов разом есть отдельный скрипт `python tools/capture_screenshots.py`.",
            "Saves the current 1280x720 game canvas into the `screenshots` subfolder of the game data folder (`~/.local/share/sergey-bossfight/screenshots/` on Linux by default, "
            "or the `SERGEY_BOSSFIGHT_DATA_DIR` override). Optionally pass a base filename — `.png` is added automatically and path traversal (`..`, `/`) is sanitized. "
            "Existing files are never overwritten (`_2`, `_3`... suffixes). Press F12 anytime (even with console open!) to snap one instantly. "
            "For automated gallery capture of many screens at once, run `python tools/capture_screenshots.py`.",
        ),
        "args": [("[имя_файла]", "Необязательное безопасное имя файла (латиница, кириллица, цифры, - и _)", "Optional safe filename (letters, digits, - and _)")],
        "examples": [("screenshot", "Сохранить скрин с автоматическим именем по времени", "Save screenshot with timestamp name"), ("скриншот my_win", "Сохранить как my_win.png", "Save as my_win.png")],
    },
    "wipedata": {
        "cat": "general",
        "usage": ("wipedata", "wipedata"),
        "short": ("Удалить все конфиги и данные игры и выйти (с подтверждением)", "Delete all game configs/data and quit (with confirmation)"),
        "desc": (
            "Закрывает консоль и открывает модальное окно подтверждения. "
            "Само удаление не происходит, пока вы явно не нажмёте «Удалить всё и выйти». "
            "При подтверждении удаляет каталоги настроек, сохранений, достижений, истории консоли и кэша игры, "
            "затем закрывает игру без повторного сохранения файлов.",
            "Closes the console and opens a confirmation modal overlay. "
            "Nothing is deleted until you explicitly click the confirm button. "
            "Once confirmed, removes the game's config, save, achievement, console history, and cache directories, "
            "then quits without re-saving any files.",
        ),
        "args": [],
        "examples": [("wipedata", "Открыть окно подтверждения удаления данных", "Open wipe data confirmation overlay"), ("удалить_данные", "То же на русском", "Same using Russian alias")],
    },
    "alias": {
        "cat": "general",
        "usage": ("alias [<имя> [<команда...>]]", "alias [<name> [<command...>]]"),
        "short": ("Показать, посмотреть или задать свой короткий алиас команды", "List, show or define your own short command alias"),
        "desc": (
            "Без аргументов показывает все пользовательские алиасы этой сессии консоли (или честно говорит, что их ещё нет). "
            "С одним аргументом — только значение этого алиаса. С именем и командой — сохраняет алиас только до конца сессии: "
            "при вводе имени консоль развернёт его в сохранённую команду, а аргументы после имени допишутся в её конец. "
            "Цепочку из нескольких команд (через «;») надо писать в кавычках целиком: alias hi \"print привет; print пока\". "
            "Рекурсивные алиасы ограничены глубиной 10 — консоль остановит цикл с ошибкой, а не зависнет. Удалить алиас: unalias.",
            "With no arguments lists every user alias of this console session (or honestly says there are none yet). "
            "With one argument prints only that alias's value. With a name and a command it stores the alias for this session only: "
            "typing the name expands it to the stored command and appends any following arguments to its end. "
            "A chain of several commands (separated by ';') must be quoted as a whole: alias hi \"print hello; print bye\". "
            "Recursive aliases are capped at depth 10 — the console stops the loop with an error instead of hanging. Remove one with unalias.",
        ),
        "args": [
            ("<имя>", "Короткое имя нового алиаса (вводится вместо целой команды)", "Short name of the new alias (typed instead of the whole command)"),
            ("[команда...]", "Команда или цепочка команд через «;» в кавычках, в которую имя разворачивается", "Command, or a quoted ';'-separated chain, the name expands to"),
        ],
        "examples": [
            ("alias", "Список всех своих алиасов", "List all your aliases"),
            ("alias g god", "Своё короткое имя для команды god", "Short name of your own for godmode"),
            ("alias hi \"print привет; print пока\"", "Алиас-цепочка из двух команд", "Alias chain of two commands"),
        ],
    },
    "unalias": {
        "cat": "general",
        "usage": ("unalias <имя>", "unalias <name>"),
        "short": ("Удалить пользовательский алиас по имени", "Remove a user alias by name"),
        "desc": (
            "Удаляет алиас, ранее заданный командой alias, из текущей сессии консоли. Если такого алиаса нет, "
            "консоль честно сообщает об этом и ничего не меняет. Встроенные команды и их синонимы этой командой не удаляются.",
            "Removes an alias previously defined with the alias command from the current console session. "
            "If there is no such alias, the console honestly says so and changes nothing. Built-in commands and their synonyms are not affected.",
        ),
        "args": [("<имя>", "Имя пользовательского алиаса для удаления", "Name of the user alias to remove")],
        "examples": [
            ("unalias g", "Удалить свой алиас g", "Remove your alias g"),
            ("убрать_алиас hi", "То же на русском", "Same using Russian alias"),
        ],
    },
    "print": {
        "cat": "general",
        "usage": ("print [текст]", "print [text]"),
        "short": ("Напечатать текст прямо в консоль (как echo)", "Print text straight into the console (like echo)"),
        "desc": (
            "Выводит всё, что написано после команды, отдельной строкой в лог консоли. Если весь текст взят в одни кавычки, "
            "внешние кавычки убираются. Без аргументов печатается пустая строка. Удобно для своих алиасов-цепочек и проверки очереди команд после sleep.",
            "Prints everything after the command as its own line in the console log. If the whole text is wrapped in one pair of quotes, "
            "the outer quotes are stripped. With no arguments it prints an empty line. Handy for alias chains and for checking the command queue after sleep.",
        ),
        "args": [("[текст]", "Любой текст одной строкой (можно с пробелами, без кавычек)", "Any single-line text (spaces allowed, quotes optional)")],
        "examples": [
            ("print Привет из консоли!", "Напечатать строку в лог", "Print a line into the log"),
            ("печать \"в кавычках\"", "То же на русском, кавычки снимутся", "Same in Russian, quotes are stripped"),
        ],
    },
    "sleep": {
        "cat": "general",
        "usage": ("sleep <секунды>", "sleep <seconds>"),
        "short": ("Подождать секунды перед следующими командами цепочки", "Wait seconds before the following chained commands"),
        "desc": (
            "Ставит паузу очереди команд: команды после «;» в той же строке выполнятся только после указанного ожидания. "
            "ВАЖНО, так задумано: пока консоль открыта, игра стоит на паузе и этот таймер НЕ тикает — время ожидания идёт, "
            "только когда консоль закрыта и игра снова обновляется (App вызывает console.update вместе со сценой). "
            "То есть «sleep 2; print готово» при открытой консоли дождётся закрытия консоли, а не звонка через 2 секунды на экране. "
            "Отменить ожидание и всю очередь можно клавишей Ctrl+C или кнопкой остановки в консоли. "
            "Отрицательные и не конечные числа отклоняются, 0 — без ожидания.",
            "Pauses the command queue: commands after ';' in the same line run only after the given wait. "
            "IMPORTANT, by design: while the console is open the game itself is paused and this timer does NOT tick — "
            "the wait only advances once the console is closed and the game updates again (App calls console.update together with the scene). "
            "So 'sleep 2; print done' with the console open waits for the console to close, rather than ringing after 2 seconds on screen. "
            "Cancel the wait and the whole queue with Ctrl+C or the console stop button. "
            "Negative and non-finite numbers are rejected; 0 means no wait.",
        ),
        "args": [("<секунды>", "Конечное неотрицательное число секунд (можно с дробной частью)", "Finite non-negative number of seconds (fractions allowed)")],
        "examples": [
            ("sleep 2; print готово", "Подождать 2 с (после закрытия консоли) и напечатать", "Wait 2s (after closing the console) and print"),
            ("wait 0.5", "То же на синоним wait, полсекунды", "Same via the wait synonym, half a second"),
        ],
    },
}

# Понятные описания всех настроек из словаря `SETTINGS` (используются в `help <ключ>` и `settings`):
SETTING_DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "master_volume": ("Общая громкость игры (0 — тишина, 1 — максимум)", "Master audio volume (0 = mute, 1 = max)"),
    "music_volume": ("Громкость музыкальных треков (.ogg)", "Background music volume"),
    "sfx_volume": ("Громкость игровых звуковых эффектов (выстрелы, удары, щит)", "Gameplay sound effects volume"),
    "meme_volume": ("Громкость 80 мем-звуков босса и реакций", "Volume of the 80 meme voice lines"),
    "ui_volume": ("Громкость кнопок и звуков интерфейса", "UI click and menu sound volume"),
    "video_volume": ("Громкость видеовставок в кинотеатре, музее и TikTok", "Volume of cinema, museum and TikTok video clips"),
    "screen_shake": ("Сила тряски камеры от ударов и дропов (0 — без тряски, 1 — обычная)", "Camera shake intensity (0 = none, 1 = default)"),
    "drop_fx_intensity": ("Интенсивность мельтефекта и эффектов на музыкальных дропах", "Intensity of visual effects during music drops"),
    "emote_density": ("Плотность вылетающих эмоций-частиц", "Density of flying emote particles"),
    "tiktok_intensity": ("Множитель частоты TikTok-вторжений (больше — чаще врываются)", "Frequency multiplier for TikTok invasions"),
    "cursor_scale": ("Размер пиксельного курсора мыши (0.5x .. 3x)", "Scale of the custom pixel cursor"),
    "subtitle_size": ("Множитель размера субтитров песни Фам Суль", "Font scale multiplier for song subtitles"),
    "dialogue_text_speed": ("Скорость печати реплик в диалогах (символов в секунду; 0 — мгновенно)", "Dialogue typing speed (chars/sec; 0 = instant)"),
    "show_fps": ("Показывать счётчик FPS в правом верхнем углу экрана", "Show FPS counter in the top-right corner"),
    "show_subtitles": ("Включить субтитры песни DEMON'S-SHOT (EN/RU) в бою с Фам Суль", "Enable EN/RU song subtitles in Famsul battle"),
    "reduce_flashes": ("Бережный режим «меньше вспышек» (снижает яркие вспышки)", "Accessibility: reduce bright flashes"),
    "show_damage_numbers": ("Показывать всплывающие цифры нанесённого урона", "Show floating damage numbers"),
    "custom_cursor": ("Использовать свой пиксельный курсор из пака Kenney вместо системного", "Use custom pixel cursor instead of OS cursor"),
    "cursor_trail": ("Рисовать красивый шлейф за движением курсора", "Draw a trail behind the mouse cursor"),
    "tiktok_enabled": ("Глобальный переключатель TikTok-фич в интерфейсе (см. поведение боя)", "Master TikTok setting flag"),
    "show_intro_on_retry": ("Показывать ли интро при повторной попытке (по умолчанию нет)", "Show intro on retry (off by default)"),
    "dynamic_window_title": ("Динамически менять заголовок окна под экран, меню, настройки, уровень и смерть", "Automatically change window title to match screen, menu, settings, level and death"),
    "ui_theme": ("Цветовая тема меню и консоли (4 темы на выбор)", "Color theme of menus and console (4 presets)"),
    "difficulty": ("Уровень сложности Сергея (от Прогулки до Кошмара — 5 вариантов)", "Sergey difficulty level (5 options from Story to Nightmare)"),
    "console_language": ("Язык сообщений внутриигровой консоли (русский или английский)", "Language for in-game console messages"),
}
