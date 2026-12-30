"""Внутриигровая отладочная консоль (клавиша ` / Ё) с развитым UX.

Возможности:
- автодополнение по Tab команд и аргументов (настройки и их значения, разделы меню, уровни, варианты on/off) + подсказки при нескольких совпадениях;
- интерактивный обратный поиск по истории Ctrl+R (Esc сначала выходит из поиска, лишь затем закрывает консоль);
- сохранение истории в файл в папке данных игры (`app.data_dir`), команда `history` и Ctrl+L для очистки лога;
- подробная справка `help <команда>` для ВСЕХ команд (синтаксис, описание, аргументы, примеры, синонимы);
- команды `sysinfo` (`sys` — информация о железе/системе прямо в консоли), `screenshot` (или F12), `title` и `version`/`версия`;
- сохранение прежней паузы игры при закрытии консоли.
"""
from __future__ import annotations

import math
from collections import deque
from pathlib import Path

import pygame

from game import __version__
from game.core.config import difficulty_preset
from game.core.logger import get_logger
from game.core.utils import format_clock
from game.ui.console_docs import CATEGORIES, CAT_TITLES, COMMANDS_DOC, SETTING_DESCRIPTIONS

ALIASES = {
    'help': ['помощь', 'команды', 'справка'],
    'close': ['закрыть', 'назад'],
    'clear': ['очистить', 'cls'],
    'quit': ['выход', 'выйти', 'leave', 'q', 'exit'],
    'status': ['статус', 'инфо', 'info'],
    'settings': ['настройки', 'параметры'],
    'get': ['получить'],
    'set': ['установить', 'задать'],
    'toggle': ['переключить'],
    'theme': ['тема'],
    'language': ['язык'],
    'volume': ['громкость'],
    'pause': ['пауза'],
    'resume': ['продолжить'],
    'menu': ['меню'],
    'open': ['открыть'],
    'start': ['бой', 'начать'],
    'inventory': ['инвентарь'],
    'god': ['бог', 'бессмертие'],
    'noclip': ['ноуклип', 'сквозь'],
    'speed': ['скорость'],
    'health': ['здоровье', 'хп'],
    'bosshealth': ['боссхп', 'здоровьебосса'],
    'mana': ['мана'],
    'sobriety': ['трезвость'],
    'heal': ['лечить', 'исцелить'],
    'resetcheats': ['сбросчитов'],
    'mute': ['тишина', 'беззвука'],
    'unmute': ['звук'],
    'killboss': ['убитьбосса'],
    'cooldowns': ['откаты', 'cd'],
    'projectiles': ['снаряды'],
    'hazards': ['опасности'],
    'position': ['позиция'],
    'teleport': ['тп', 'телепорт', 'tp'],
    'femboy': ['фембой'],
    'playerdmg': ['урон_игрока', 'уронигрока', 'pdmg'],
    'damagetaken': ['урон_по_игроку', 'уронпоигроку', 'dtaken'],
    'bossdmg': ['урон_по_боссу', 'уронпобоссу', 'bdmg'],
    'projspeed': ['скорость_снарядов', 'скоростьснарядов', 'pspeed'],
    'infinitemana': ['бесконечная_мана', 'бесконечнаямана', 'infmana', 'инфмана'],
    # Новые команды повышения UX:
    'history': ['история'],
    'sysinfo': ['sys', 'система', 'железо'],
    'screenshot': ['скриншот', 'снимок'],
    'title': ['заголовок'],
    'version': ['версия'],
    'mapedit': ['редактор', 'карта', 'editor', 'mapeditor'],
    'identify': ['идентификатор', 'тайлы', 'опознать', 'разметить', 'tiles'],
    'wipedata': ['удалить_данные', 'удалитьданные', 'стереть_данные', 'удалить_конфиги', 'удалитьконфиги', 'resetall', 'wipe'],
    'alias': ['назначить', 'алиас'],
    'unalias': ['удалить_алиас', 'убрать_алиас'],
    'print': ['echo', 'вывод', 'печать'],
    'sleep': ['ждать', 'wait'],
    # Команды зачёта прохождения дней сюжета («Дача димаса ботяры»):
    'passday': ['пройти_день', 'зачёт', 'деньпройден', 'daypass'],
    'passall': ['пройти_все', 'зачёт_всех', 'пройти_все_дни'],
}

# Имена для `help <команд>` (обратно-совместимый публичный словарь для внешних вызовов/тестов):
COMMANDS = {k: k for k in ALIASES}
ALIAS_TO_CMD = {k: k for k in ALIASES}
for _cmd, _als in ALIASES.items():
    for _a in _als:
        ALIAS_TO_CMD[_a.lower()] = _cmd

EXTRA_SETTINGS = {
    'dynamic_window_title': ('bool', True),
}

SETTINGS = {
    'master_volume': ('float', (0.0, 1.0)), 'music_volume': ('float', (0.0, 1.0)),
    'sfx_volume': ('float', (0.0, 1.0)), 'meme_volume': ('float', (0.0, 1.0)),
    'ui_volume': ('float', (0.0, 1.0)), 'video_volume': ('float', (0.0, 1.0)),
    'screen_shake': ('float', (0.0, 2.0)), 'drop_fx_intensity': ('float', (0.0, 2.0)),
    'emote_density': ('float', (0.0, 2.0)), 'tiktok_intensity': ('float', (0.0, 2.0)),
    'cursor_scale': ('float', (0.5, 3.0)), 'subtitle_size': ('float', (0.7, 1.6)),
    'dialogue_text_speed': ('float', (0.0, 120.0)),
    'show_fps': ('bool', True), 'show_subtitles': ('bool', True),
    'reduce_flashes': ('bool', True), 'show_damage_numbers': ('bool', True),
    'custom_cursor': ('bool', True), 'cursor_trail': ('bool', True),
    'tiktok_enabled': ('bool', True), 'show_intro_on_retry': ('bool', True),
    'dynamic_window_title': ('bool', True),
    'ui_theme': ('choice', ('neon', 'bar', 'grass', 'gruvbox')),
    'difficulty': ('choice', ('story', 'easy', 'normal', 'hard', 'nightmare')),
    'console_language': ('choice', ('ru', 'en')),
}

SETTING_ALIASES = {
    'тема': 'ui_theme', 'тряска': 'screen_shake', 'субтитры': 'show_subtitles', 'громкость': 'master_volume',
    'музыка': 'music_volume', 'эффекты': 'sfx_volume', 'вспышки': 'reduce_flashes', 'фпс': 'show_fps',
    'тик ток': 'tiktok_enabled', 'мемы': 'meme_volume', 'курсор': 'cursor_scale', 'сложность': 'difficulty',
    'заголовок окна': 'dynamic_window_title', 'динамический заголовок': 'dynamic_window_title', 'язык консоли': 'console_language',
}
SECTIONS = {
    'settings': 'settings', 'настройки': 'settings',
    'codex': 'codex', 'кодекс': 'codex', 'stats': 'stats', 'статистика': 'stats',
    'achievements': 'achievements', 'достижения': 'achievements',
    'sounds': 'sounds', 'звуки': 'sounds', 'cinema': 'cinema', 'кино': 'cinema',
    'cursors': 'cursors', 'курсоры': 'cursors', 'endings': 'endings', 'концовки': 'endings',
    'emotes': 'emotes', 'эмоции': 'emotes', 'anya': 'anya', 'vlad': 'vlad', 'sergey': 'sergey',
    'evidence': 'evidence', 'доказательства': 'evidence', 'инвентарь': 'inventory', 'inventory': 'inventory',
}

MODES_ARG = ['anya', 'famsul']
BOOL_WORDS = ['on', 'off', 'toggle', 'вкл', 'выкл']
THEMES_ARG = ['neon', 'bar', 'grass', 'gruvbox']
LANGS_ARG = ['ru', 'en']
SECTION_NAMES_ARG = [
    'settings', 'настройки', 'codex', 'кодекс', 'stats', 'статистика',
    'achievements', 'достижения', 'sounds', 'звуки', 'cinema', 'кино',
    'cursors', 'курсоры', 'endings', 'концовки', 'emotes', 'эмоции',
    'anya', 'vlad', 'sergey', 'evidence', 'доказательства', 'inventory', 'инвентарь',
]
HELP_TOPIC_EXTRA = ['dynamic_window_title', 'master_volume', 'music_volume', 'difficulty', 'ui_theme', 'show_fps', 'reset']

HISTORY_FILE_NAME = 'console_history.txt'
HISTORY_MAX_ENTRIES = 200
HISTORY_MAX_LINE_LEN = 300
SEARCH_DISPLAY_MAX = 160


class ConsoleError(Exception):
    pass


class GameConsole:
    HISTORY_FILENAME = HISTORY_FILE_NAME

    def __init__(self, app):
        self.app = app
        self.is_open = False
        self.text = ''
        self.caret = 0
        self.lines = deque(maxlen=600)
        self.history = []
        self.history_index = 0
        self.draft = ''
        self.scroll = 0
        self._suppress_text = False
        self._paused_track = None
        self._paused_video = None
        self._volume_before_mute = None
        self.max_history = HISTORY_MAX_ENTRIES
        # Поля автодополнения и поиска:
        self.suggestions = []
        self.suggestion_index = -1
        self._suggestion_prefix = ''
        self.search_mode = False
        self.search_query = ''
        self._search_prev_text = ''
        self._search_prev_caret = 0
        self.user_aliases: dict[str, str] = {}
        # Очередь команд после `sleep <n>; ...` и мульти-алиасов: каждая запись —
        # (текст команды, глубина рекурсии алиасов). Глубина ОБЯЗАТЕЛЬНО едет вместе
        # с записью через очередь: иначе самовызов вида `alias x "x; print 1"`
        # раскручивался бы заново с нуля на каждом проходе очереди и вешал игру
        # в бесконечном `_drain_queue` (очередь ещё и росла призрачными `print`).
        self._cmd_queue: deque[tuple[str, int]] = deque()
        self._sleep_timer: float = 0.0
        self._send_btn_rect: pygame.Rect | None = None
        self._stop_btn_rect: pygame.Rect | None = None
        self.history_loaded = False
        self._load_history()
        self.log(self.tr(
            'Консоль v' + __version__ + ' готова. help — команды, Tab — автодополнение, Ctrl+R — поиск по истории.',
            'Console v' + __version__ + ' ready. help for commands, Tab to autocomplete, Ctrl+R to search history.',
        ))

    # ------------------------------------------------------------------ утилиты
    def tr(self, ru, en):
        return en if self.app.settings.get('console_language', 'ru') == 'en' else ru

    def _help_arg(self, cmd):
        vals = list(ALIASES.get(cmd, [])) if cmd in ALIASES else []
        # Компактный список основных русских синонимов в общем списке:
        rus = [a for a in ALIASES.get(cmd, []) if not a.isascii()]
        return ', '.join(rus[:3]) if rus else ', '.join(vals[:3])

    def _help_overview_lines(self):
        ru = self.app.settings.get('console_language', 'ru') != 'en'
        out = [
            f"=== {self.tr('КОМАНДЫ КОНСОЛИ', 'CONSOLE COMMANDS')} v{__version__} ===",
            self.tr('help / помощь [команда] — подробная справка по синтаксису, аргументам, примерам и синонимам',
                    'help [command] — detailed help with syntax, arguments, examples and aliases'),
            self.tr('Клавиши: Tab — автодополнение (и подсказки), Ctrl+R — поиск в истории, стрелки вверх/вниз — перебор истории,',
                    'Keys: Tab — autocomplete, Ctrl+R — search history, Up/Down — browse history,'),
            self.tr('стрелки влево/вправо и Home/End — курсор в строке, Ctrl+C/V/A — буфер/выделить всё, Esc — закрыть.',
                    'Left/Right and Home/End — move caret, Ctrl+C/V/A — clipboard/select all, Esc — close.'),
            self.tr('F12 — сделать скриншот в любой момент (даже когда консоль открыта).', 'F12 — take a screenshot anytime (even with console open).'),
        ]
        for cid, _ru, _en in CATEGORIES:
            out.append('')
            out.append(f"[{CAT_TITLES[cid][0 if ru else 1]}]")
            for cmd, doc in COMMANDS_DOC.items():
                if doc['cat'] == cid:
                    ru_names = [a for a in ALIASES.get(cmd, []) if not a.isascii() and len(a) <= 13][:2]
                    ru_str = (' (' + ', '.join(ru_names) + ')') if (ru and ru_names) else ''
                    out.append(f"  {cmd}{ru_str} — {doc['short'][0 if ru else 1]}")
        out.append('')
        out.append(self.tr('Всего команд: %d (у каждой есть английское имя и русские синонимы).' % len(ALIASES),
                           'Total commands: %d (each has an English name and Russian aliases).' % len(ALIASES)))
        return out

    def log(self, text):
        for line in str(text).splitlines() or ['']:
            self.lines.append(line)
        self.scroll = 0

    def _wrap_print(self, text, width=112):
        """Переносит длинные строки справки по словам, чтобы всё помещалось в панель консоли."""
        out = []
        for raw in str(text).splitlines():
            s = raw.rstrip()
            if not s:
                out.append('')
                continue
            indent = ''
            stripped = s.lstrip()
            if stripped is not s:
                indent = s[:len(s) - len(stripped)]
            cur = indent
            for word in stripped.split(' '):
                piece = word if cur.strip() == '' else ' ' + word
                if len(cur) + len(piece) > width and cur.strip():
                    out.append(cur.rstrip())
                    cur = indent + '    ' + word
                else:
                    cur += piece
            if cur.strip():
                out.append(cur.rstrip())
        self.log('\n'.join(out))

    def toggle(self):
        self.is_open = not self.is_open
        self.app.input.clear_all()
        self.suggestions = []
        self.suggestion_index = -1
        self._suggestion_prefix = ''
        if not self.is_open and self.search_mode:
            self.stop_search(keep_found=True)
        if self.is_open:
            music = self.app.music
            self._paused_track = (self.app.scene, music.current_track) if music.playing and not music.paused else None
            if self._paused_track:
                music.pause()
            from game.audio.sound_bank import CH_VIDEO
            video = self.app.video_overlay or getattr(self.app.scene, 'tiktok', None)
            self._paused_video = video if video is not None and not video.closed and not video.paused else None
            if self._paused_video and self.app.sounds.available:
                self.app.sounds._chan(CH_VIDEO).pause()
            self.caret = len(self.text)
            pygame.key.start_text_input()
        else:
            pygame.key.stop_text_input()
            from game.audio.sound_bank import CH_VIDEO
            video = self.app.video_overlay or getattr(self.app.scene, 'tiktok', None)
            if self._paused_video is not None and self._paused_video is video and not video.closed and self.app.sounds.available:
                self.app.sounds._chan(CH_VIDEO).unpause()
            self._paused_video = None
            music = self.app.music
            if self._paused_track == (self.app.scene, music.current_track) and music.paused:
                music.resume()
            self._paused_track = None

    def close(self):
        if self.is_open:
            self.toggle()

    # ------------------------------------------------------------------ история на диске
    @property
    def _history_path(self) -> Path:
        data_dir = Path(getattr(self.app, 'data_dir', None) or self.app.settings.path.parent)
        return data_dir / HISTORY_FILE_NAME

    @property
    def history_file(self) -> Path:
        return self._history_path

    def _load_history(self):
        self.history_loaded = True
        self.history = []
        try:
            p = self._history_path
            if p.exists() and p.is_file():
                raw_lines = p.read_text(encoding='utf-8', errors='replace').splitlines()
                for line in raw_lines:
                    s = line.strip()
                    if s and not s.startswith('#'):
                        self._push_history(s, save=False)
        except Exception:
            self.history = []
        self.history_index = len(self.history)

    def _push_history(self, text, save=True):
        s = str(text).strip()[:HISTORY_MAX_LINE_LEN]
        if not s:
            return
        if self.history and self.history[-1] == s:
            self.history_index = len(self.history)
            return
        self.history.append(s)
        if len(self.history) > self.max_history:
            del self.history[:len(self.history) - self.max_history]
        self.history_index = len(self.history)
        if save:
            self.save_history()

    def save_history(self):
        try:
            p = self._history_path
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_suffix('.txt.tmp')
            tmp.write_text('\n'.join(self.history[-self.max_history:]) + ('\n' if self.history else ''), encoding='utf-8')
            tmp.replace(p)
        except Exception:
            pass

    def clear_history(self):
        self.history.clear()
        self.history_index = 0
        self.draft = ''
        try:
            p = self._history_path
            if p.exists():
                p.unlink()
        except Exception:
            pass

    def _history_up(self):
        if self.search_mode:
            self.stop_search(keep_found=False)
        if not self.history:
            return
        if self.history_index == len(self.history):
            self.draft = self.text
        self.history_index = max(0, self.history_index - 1)
        self.text = self.history[self.history_index]
        self.caret = len(self.text)

    def _history_down(self):
        if self.search_mode:
            self.stop_search(keep_found=False)
        if self.history_index >= len(self.history):
            return
        self.history_index += 1
        self.text = self.history[self.history_index] if self.history_index < len(self.history) else self.draft
        self.caret = len(self.text)

    # ------------------------------------------------------------------ поиск Ctrl+R
    def start_search(self):
        if not self.search_mode:
            self.search_mode = True
            self._search_prev_text = self.text
            self._search_prev_caret = self.caret
            self.search_query = ''
            # Если в строке уже что-то набрано — сразу используем это как начальный запрос:
            if self.text.strip():
                self.search_query = self.text
            self._apply_search()

    def stop_search(self, keep_found=True):
        if not self.search_mode:
            return
        self.search_mode = False
        if not keep_found:
            self.text = self._search_prev_text
            self.caret = min(self._search_prev_caret, len(self.text))
        self.suggestions = []
        self.suggestion_index = -1

    def _apply_search(self):
        q = self.search_query.strip().lower()
        if not q:
            self.text = self._search_prev_text
        else:
            found = None
            for h in reversed(self.history):
                if q in h.lower():
                    found = h
                    break
            self.text = found if found is not None else self._search_prev_text
        self.caret = len(self.text)

    # ------------------------------------------------------------------ автодополнение Tab
    def _resolve_setting_key(self, raw: str):
        raw_s = str(raw).strip().lower()
        skey = raw_s.replace(" ", "_")
        if skey in SETTINGS:
            return skey
        if raw_s in SETTING_ALIASES:
            return SETTING_ALIASES[raw_s]
        if skey in SETTING_ALIASES:
            return SETTING_ALIASES[skey]
        return None

    def _setting_value_candidates(self, skey: str):
        kind, spec = SETTINGS[skey]
        if kind == "bool":
            return ["on", "off", "1", "0"]
        if kind == "choice":
            return list(spec)
        if kind == "float":
            lo, hi = spec
            vals = {0.0, 0.25, 0.5, 0.85, 1.0, lo, hi}
            vals = sorted(v for v in vals if lo <= v <= hi)
            return [("%g" % v) for v in vals]
        return []

    def autocomplete(self, backwards=False):
        """Автодополняет команду или текущий аргумент при нажатии Tab (Shift+Tab — в обратную сторону)."""
        if self._comp_active and self.text == self._comp_last_text and self.caret == self._comp_last_caret and self._comp_items:
            n = len(self._comp_items)
            self._comp_index = (self._comp_index + (-1 if backwards else 1)) % n
        else:
            items = self._compute_tab_items()
            if not items:
                self._reset_completion()
                return False
            self._comp_items = items
            self._comp_index = len(items) - 1 if backwards else 0

        label, new_text, new_caret = self._comp_items[self._comp_index]
        self.text = new_text
        self.caret = min(new_caret, len(self.text))
        self._comp_last_text = self.text
        self._comp_last_caret = self.caret
        self._comp_active = True

        labels = [it[0] for it in self._comp_items]
        self.suggestions = labels[:16]
        self.suggestion_index = self._comp_index if self._comp_index < 16 else -1
        if len(labels) > 1:
            more = f" ... (+{len(labels) - 16})" if len(labels) > 16 else ""
            self.log(f"{self.tr('Варианты', 'Matches')} ({len(labels)}): " + ", ".join(labels[:16]) + more)
        return True

    def _compute_tab_items(self):
        """Возвращает список `(label, new_full_text, new_caret)` для позиции каретки."""
        s = self.text[:self.caret]
        tail = self.text[self.caret:]
        trailing_space = s.endswith(" ") or not s
        tokens = s.split()
        cmd_tok = tokens[0] if tokens else ""
        cmd = ALIAS_TO_CMD.get(cmd_tok.lower())

        def _finish(tok_str, ts, label, val):
            if tail:
                sep = "" if tail.startswith(" ") else " "
                nt = s[:ts] + val + sep + tail
                nc = ts + len(val) + (1 if sep else 0)
            else:
                nt = s[:ts] + val + " "
                nc = len(nt)
            return (label, nt, nc)

        # 1) Дополняем само имя команды (первое слово):
        if cmd is None and (not trailing_space or len(tokens) <= 1):
            tok = "" if trailing_space else cmd_tok
            ts = len(s) - len(tok)
            pool = sorted(ALIASES.keys()) + [a for a in sorted(ALIAS_TO_CMD.keys()) if a not in ALIASES]
            items = []
            seen = set()
            for opt in pool:
                if tok and not opt.lower().startswith(tok.lower()):
                    continue
                if opt in seen:
                    continue
                seen.add(opt)
                # Русские синонимы вставляем как русские (приятнее!), английские — как английские:
                ins = ALIAS_TO_CMD.get(opt, opt) if opt.isascii() and opt not in ALIASES else opt
                # Для английского имени вставляем английское каноническое имя, для синонима — синоним или канон:
                ins = opt
                items.append(_finish(tok, ts, opt, ins))
            return items

        # 2) Аргументы команды:
        args_in_s = tokens[1:]
        if trailing_space:
            prev_args = args_in_s
            tok = ""
            ts = len(s)
        else:
            tok = tokens[-1] if args_in_s else ""
            prev_args = args_in_s[:-1] if args_in_s else []
            ts = len(s) - len(tok)
        arg_index = len(prev_args)

        def build(opts, to_canon=None):
            opts_dedup = list(dict.fromkeys(opts))
            matching = [o for o in opts_dedup if not tok or o.lower().startswith(tok.lower())]
            use = matching if matching else opts_dedup
            return [_finish(tok, ts, o, (to_canon(o) if to_canon else o)) for o in use]

        if cmd == "help":
            if arg_index == 0:
                opts = sorted(ALIASES.keys()) + sorted(SETTINGS.keys())
                return build(opts)
            return []
        if cmd == "get":
            if arg_index == 0:
                opts = sorted(SETTINGS.keys()) + [k for k in sorted(SETTING_ALIASES) if " " not in k]
                return build(opts, to_canon=lambda x: SETTING_ALIASES.get(x, x))
            return []
        if cmd == "toggle":
            if arg_index == 0:
                opts = sorted(k for k in SETTINGS if SETTINGS[k][0] == "bool") + ["фпс", "субтитры"]
                tmap = {"фпс": "show_fps", "субтитры": "show_subtitles"}
                return build(opts, to_canon=lambda x: tmap.get(x, x))
            return []
        if cmd == "set":
            if arg_index == 0:
                opts = sorted(SETTINGS.keys()) + ["громкость", "музыка", "эффекты", "фпс", "субтитры", "тема", "сложность", "вспышки"]
                return build(opts, to_canon=lambda x: SETTING_ALIASES.get(x, x))
            if arg_index == 1:
                skey = self._resolve_setting_key(prev_args[0])
                return build(self._setting_value_candidates(skey) if skey else [])
            return []

        simple_maps = {
            "theme": (THEMES_ARG, None),
            "language": (LANGS_ARG, None),
            "open": (SECTION_NAMES_ARG, None),
            "start": (["anya", "famsul", "аня", "фамсуль"], lambda x: {"аня": "anya", "фамсуль": "famsul"}.get(x, x)),
            "god": (BOOL_WORDS, None),
            "noclip": (BOOL_WORDS, None),
            "speed": (["1", "1.5", "2", "3", "5"], None),
            "volume": (["0", "0.25", "0.5", "0.75", "1"], None),
            "mana": (["25", "50", "100"], None),
            "sobriety": (["100", "75", "50", "25", "0"], None),
            "femboy": (["16", "30", "60", "0"], None),
            "history": (["10", "20", "50", "100", "clear"], None),
            "title": (["reset", "auto"], None),
            "screenshot": (["bossfight", "win_screen", "cool_shot"], None),
        }
        if cmd in ("health", "bosshealth"):
            b = self._battle(silent=True)
            if cmd == "health":
                mx = int(getattr(b, "max_player_hp", 140)) if b is not None else 140
                opts = [str(x) for x in sorted({1, 25, 50, mx})]
            else:
                hp = difficulty_preset(self.app.settings.get("difficulty", "normal"))["boss_hp"]
                mx = int(getattr(b, "boss_max_hp", hp)) if b is not None else hp
                opts = [str(x) for x in sorted({0, 500, 1200, mx})]
            return build(opts) if arg_index == 0 else []
        if cmd == "teleport":
            if arg_index == 0:
                return build(["0", "100", "-100", "300", "-300"])
            if arg_index == 1:
                return build(["0", "100", "-100", "150", "-150"])
            return []
        if cmd == "passday":
            if arg_index == 0:
                return build(["1", "2", "3"])
            return []
        if cmd == "passall":
            return []
        if cmd in simple_maps and arg_index == 0:
            opts, mapper = simple_maps[cmd]
            return build(opts, to_canon=mapper)
        return []

    def _battle(self, silent=False):
        b = self.app.scene
        from game.game.battle import BattleScene
        ok = isinstance(b, BattleScene)
        if not ok and silent:
            return None
        if not ok:
            raise ConsoleError(self.tr(
                "Эта команда работает только во время боя (сцена BattleScene). Откройте бой: start anya или start famsul.",
                "This command works only during battle (BattleScene scene). Start one with `start anya` or `start famsul`.",
            ))
        return b

    # ------------------------------------------------------------------ обработка событий
    def handle_event(self, ev):
        grave = ev.type == pygame.KEYDOWN and (getattr(ev, 'scancode', 0) == getattr(pygame, 'KSCAN_GRAVE', 53)
                    or getattr(ev, 'key', 0) == pygame.K_BACKQUOTE or getattr(ev, 'unicode', '') in ('ё', 'Ё', '`', '~'))
        if grave:
            self.toggle()
            self._suppress_text = self.is_open
            return True
        if not self.is_open:
            return False
        self.app.input.clear_all()
        if ev.type == pygame.TEXTINPUT:
            if self._suppress_text:
                self._suppress_text = False
                return True
            txt = getattr(ev, 'text', '')
            mod = getattr(ev, 'mod', 0)
            if txt and not (mod & pygame.KMOD_CTRL):
                # Отбрасываем управляющие символы (кроме обычных печатных):
                clean = ''.join(ch for ch in txt if ch.isprintable())
                if clean:
                    if self.search_mode:
                        self.search_query = (self.search_query + clean)[:160]
                        self._apply_search()
                    else:
                        self._insert_text(clean)
            return True
        if ev.type == pygame.MOUSEBUTTONDOWN and getattr(ev, 'button', 0) == 1:
            pos = getattr(ev, 'pos', None)
            if pos is not None:
                if self.is_busy() and self._stop_btn_rect is not None and self._stop_btn_rect.collidepoint(pos):
                    self.stop_execution()
                    return True
                if self._send_btn_rect is not None and self._send_btn_rect.collidepoint(pos):
                    self.run_current_line()
                    return True
            return True
        if ev.type == pygame.MOUSEWHEEL:
            if self.search_mode:
                return True
            max_scroll = max(0, len(self.lines) - self.visible_lines())
            self.scroll = max(0, min(max_scroll, self.scroll + getattr(ev, 'y', 0)))
            return True
        if ev.type != pygame.KEYDOWN:
            return True

        key = ev.key
        mod = getattr(ev, 'mod', 0) or getattr(pygame.key, 'get_mods', lambda: 0)()

        if key == pygame.K_F12:
            self.take_screenshot()
            return True

        # --- Режим поиска Ctrl+R (сначала обрабатываем его специфичные клавиши) ---
        if self.search_mode:
            if key == pygame.K_ESCAPE:
                # Esc ВЫХОДИТ ИЗ ПОИСКА, но НЕ закрывает саму консоль!
                self.stop_search(keep_found=True)
                self.log(self.tr('Поиск по истории закрыт (консоль остаётся открытой).', 'History search closed (console stays open).'))
                return True
            if key == pygame.K_r and (mod & pygame.KMOD_CTRL):
                # Повторный Ctrl+R ищет СЛЕДУЮЩЕЕ более старое совпадение!
                self._search_older()
                return True
            if key == pygame.K_s and (mod & pygame.KMOD_CTRL):
                self._search_older(backwards_time=False)
                return True
            if key == pygame.K_BACKSPACE:
                self.search_query = self.search_query[:-1]
                self._apply_search()
                return True
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.stop_search(keep_found=True)
                cmd_text = self.text.strip()
                self.text = ''
                self.caret = 0
                if cmd_text:
                    self.execute(cmd_text)
                return True
            if key in (pygame.K_UP, pygame.K_DOWN):
                self.stop_search(keep_found=True)
                self._history_up() if key == pygame.K_UP else self._history_down()
                return True
            if key == pygame.K_TAB:
                self.stop_search(keep_found=True)
                self.autocomplete(backwards=bool(mod & pygame.KMOD_SHIFT))
                return True
            if key == pygame.K_LEFT or key == pygame.K_RIGHT:
                # Переход к редактированию найденной строки — выходим из поиска, оставляя найденное:
                self.stop_search(keep_found=True)
                return True
            return True

        # --- Обычный режим редактирования команд ---
        if key == pygame.K_ESCAPE:
            self.close()
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.run_current_line()
        elif key == pygame.K_TAB:
            self.autocomplete(backwards=bool(mod & pygame.KMOD_SHIFT))
        elif key == pygame.K_r and (mod & pygame.KMOD_CTRL):
            self.start_search()
        elif key == pygame.K_l and (mod & pygame.KMOD_CTRL):
            self.lines.clear()
            self.scroll = 0
        elif key == pygame.K_BACKSPACE:
            if self.caret > 0:
                self.text = self.text[:self.caret - 1] + self.text[self.caret:]
                self.caret -= 1
            self._reset_completion()
        elif key == pygame.K_DELETE:
            self.text = self.text[:self.caret] + self.text[self.caret + 1:]
            self._reset_completion()
        elif key == pygame.K_UP:
            self._history_up()
        elif key == pygame.K_DOWN:
            self._history_down()
        elif key == pygame.K_LEFT:
            self.caret = max(0, self.caret - 1) if not (mod & pygame.KMOD_CTRL) else self._prev_word_pos()
        elif key == pygame.K_RIGHT:
            self.caret = min(len(self.text), self.caret + 1) if not (mod & pygame.KMOD_CTRL) else self._next_word_pos()
        elif key == pygame.K_HOME:
            self.caret = 0
        elif key == pygame.K_END:
            self.caret = len(self.text)
        elif key == pygame.K_u and (mod & pygame.KMOD_CTRL):
            self.text = self.text[self.caret:]
            self.caret = 0
        elif key == pygame.K_w and (mod & pygame.KMOD_CTRL):
            start = self._prev_word_pos()
            self.text = self.text[:start] + self.text[self.caret:]
            self.caret = start
        elif key == pygame.K_a and (mod & pygame.KMOD_CTRL):
            self.caret = len(self.text)
            self._select_all = True
        elif key in (pygame.K_v,) and (mod & pygame.KMOD_CTRL):
            pasted = self._get_clipboard()
            if pasted:
                self._insert_text(' '.join(pasted.splitlines()))
        elif key == pygame.K_c and (mod & pygame.KMOD_CTRL):
            if self.is_busy():
                self.stop_execution()
            elif getattr(self, '_select_all', False):
                self._set_clipboard(self.text)
                self._select_all = False
        return True

    def _reset_completion(self):
        self._comp_active = False
        self._comp_items = []
        self._comp_last_text = ""
        self._comp_last_caret = 0
        self.suggestions = []
        self.suggestion_index = -1

    def _prev_word_pos(self):
        i = self.caret
        while i > 0 and self.text[i - 1] == ' ':
            i -= 1
        while i > 0 and self.text[i - 1] != ' ':
            i -= 1
        return i

    def _next_word_pos(self):
        i = self.caret
        n = len(self.text)
        while i < n and self.text[i] != ' ':
            i += 1
        while i < n and self.text[i] == ' ':
            i += 1
        return i

    def _insert_text(self, s):
        self.text = self.text[:self.caret] + s + self.text[self.caret:]
        self.caret += len(s)
        self._reset_completion()

    def _get_clipboard(self):
        try:
            return pygame.scrap.get_text(pygame.SCRAP_TEXT) or ''
        except Exception:
            return ''

    def _set_clipboard(self, text):
        try:
            pygame.scrap.put_text(pygame.SCRAP_TEXT, text)
        except Exception:
            pass

    def _search_older(self, backwards_time=True):
        q = self.search_query.strip().lower()
        if not q:
            self.log(self.tr('Введите текст запроса после Ctrl+R (или начните печатать).', 'Type something to search after Ctrl+R.'))
            return
        found_list = [h for h in self.history if q in h.lower()]
        if not found_list:
            self.text = self._search_prev_text
            self.caret = len(self.text)
            return
        # Покажем сообщение с количеством совпадений и подставим следующее (по кругу) в зависимости от текущего:
        cur_idx = None
        for i, h in enumerate(found_list):
            if h == self.text:
                cur_idx = i
        if cur_idx is None:
            target = found_list[-1]
        elif backwards_time:
            target = found_list[(cur_idx - 1) % len(found_list)]
        else:
            target = found_list[(cur_idx + 1) % len(found_list)]
        self.text = target
        self.caret = len(self.text)

    def run_current_line(self):
        if self.search_mode:
            self.stop_search(keep_found=True)
        cmd_text = self.text.strip()
        self.text = ''
        self.caret = 0
        self._reset_completion()
        if cmd_text:
            self.execute(cmd_text)

    # ------------------------------------------------------------------ исполнение команд
    @staticmethod
    def _parse_bool(val):
        s = str(val).strip().lower()
        if s in ('1', 'true', 'yes', 'on', 'вкл', 'да', 'истина'):
            return True
        if s in ('0', 'false', 'no', 'off', 'выкл', 'нет', 'ложь'):
            return False
        raise ConsoleError('Нужно on/off, вкл/выкл, да/нет или 1/0 (нужно on или off)')

    def _resolve_setting(self, name: str) -> str:
        raw = name.strip()
        skey = raw.lower().replace(' ', '_')
        if skey in SETTINGS:
            return skey
        if raw.lower() in SETTING_ALIASES:
            return SETTING_ALIASES[raw.lower()]
        if skey in SETTING_ALIASES:
            return SETTING_ALIASES[skey]
        raise ConsoleError(self.tr(f'Неизвестная настройка: {name} (напишите settings)', f'Unknown setting: {name} (type settings)'))

    def _apply_setting(self, key: str, raw_value: str):
        kind, spec = SETTINGS[key]
        if kind == 'bool':
            value = self._parse_bool(raw_value)
        elif kind == 'float':
            try:
                value = float(str(raw_value).replace(',', '.'))
                if math.isnan(value) or math.isinf(value):
                    raise ValueError
            except Exception:
                raise ConsoleError(self.tr(f'{key} ждёт число от {spec[0]} до {spec[1]}', f'{key} expects a number in [{spec[0]}, {spec[1]}]'))
            lo, hi = spec
            if not (lo <= value <= hi):
                raise ConsoleError(self.tr(f'{key} должен быть от {lo} до {hi} (получено: {value})', f'{key} must be between {lo} and {hi} (got {value})'))
        else:
            value = str(raw_value).strip().lower()
            if value not in spec:
                raise ConsoleError(self.tr(f"{key}: допустимо {' / '.join(spec)}", f"{key}: allowed values are {' / '.join(spec)}"))
        self.app.settings.set(key, value)
        self.app.settings.save()
        if key.startswith('dynamic_window_title'):
            pass
        if key == 'dynamic_window_title' and value:
            # При включении сбрасываем ручной оверрайд, чтобы заголовок сразу ожил.
            self.app.window_title_override = None
        if key in ('master_volume', 'music_volume', 'sfx_volume', 'meme_volume', 'ui_volume', 'video_volume'):
            self.app.sounds.apply_volumes()
        self.app.apply_display_settings()
        if hasattr(self.app, 'refresh_window_context'):
            self.app.refresh_window_context(force=True)
        return value

    def _can_pause_toggle(self):
        b = self.app.scene
        from game.game.battle import BattleScene
        if not isinstance(b, BattleScene):
            raise ConsoleError(self.tr('Пауза работает только во время боя.', 'Pause works only during a battle.'))
        if b.state != 'fight':
            raise ConsoleError(self.tr('Бой сейчас не в активной фазе fight (нельзя переключить паузу).', 'Battle is not in active fight state right now.'))
        if b.tiktok is not None and not b.tiktok.closed:
            raise ConsoleError(self.tr('Сейчас идёт TikTok — сначала закройте его.', 'A TikTok video is playing — close it first.'))
        if getattr(b, 'roulette', None) is not None:
            raise ConsoleError(self.tr('Сейчас идёт шот-рулетка — закройте её перед паузой.', 'Shot roulette is active — finish or close it first.'))
        if self.app.scene_stack or self.app.video_overlay is not None:
            raise ConsoleError(self.tr('Поверх боя открыто другое окно — закройте его сначала.', 'Another screen is open over the battle — close it first.'))
        return b

    def is_busy(self) -> bool:
        return self._sleep_timer > 0.0 or bool(self._cmd_queue)

    def stop_execution(self) -> bool:
        if not self.is_busy():
            return False
        self._cmd_queue.clear()
        self._sleep_timer = 0.0
        self.log(self.tr(
            '[STOP] Выполнение команд остановлено (Ctrl+C).',
            '[STOP] Command execution stopped (Ctrl+C).',
        ))
        get_logger().info('[Консоль] Выполнение остановлено пользователем.', tag='CONSOLE')
        return True

    def update(self, dt: float) -> None:
        # ЗАДУМАНО (не баг): `sleep` и очередь команд тикают ТОЛЬКО отсюда, а App
        # вызывает console.update лишь когда консоль ЗАКРЫТА (при открытой консоли
        # App.step выходит раньше и игра стоит на паузе). Поэтому пока консоль
        # открыта таймер `sleep` заморожен и команды после него не выполняются —
        # после закрытия консоли ожидание идёт обычным игровым временем.
        # См. также ранний выход в App.step и справку `help sleep`.
        if self._sleep_timer > 0.0:
            self._sleep_timer -= max(0.0, float(dt))
            if self._sleep_timer <= 0.0:
                self._sleep_timer = 0.0
                self._drain_queue()
        elif self._cmd_queue:
            self._drain_queue()

    @staticmethod
    def _split_commands(line: str) -> list[str]:
        parts: list[str] = []
        buf: list[str] = []
        quote: str | None = None
        for ch in line:
            if quote is not None:
                if ch == quote:
                    quote = None
                buf.append(ch)
            elif ch in ('"', "'"):
                quote = ch
                buf.append(ch)
            elif ch == ';':
                part = ''.join(buf).strip()
                if part:
                    parts.append(part)
                buf.clear()
            else:
                buf.append(ch)
        part = ''.join(buf).strip()
        if part:
            parts.append(part)
        return parts

    def _drain_queue(self) -> None:
        while self._cmd_queue and self._sleep_timer <= 0.0:
            next_cmd, depth = self._cmd_queue.popleft()
            self._execute_single(next_cmd, _alias_depth=depth)

    def execute(self, line):
        text = str(line).strip()
        if not text:
            return
        echo = f"> {text}"
        self.log(echo)
        self._push_history(text, save=True)
        get_logger().info(f"[Консоль] {text}", tag="CONSOLE")
        commands = self._split_commands(text)
        if not commands:
            return
        if len(commands) == 1 and self._sleep_timer <= 0.0 and not self._cmd_queue:
            self._execute_single(commands[0], _alias_depth=0)
            return
        self._cmd_queue.extend((cmd, 0) for cmd in commands)
        if self._sleep_timer <= 0.0:
            self._drain_queue()

    def _execute_single(self, line, _alias_depth=0):
        text = str(line).strip()
        if not text:
            return
        try:
            parts = text.split()
            cmd_raw = parts[0].lower()
            rest = text[len(parts[0]):].lstrip()
            if cmd_raw in self.user_aliases:
                if _alias_depth >= 10:
                    raise ConsoleError(self.tr('Превышена глубина рекурсии алиасов.', 'Alias recursion depth exceeded.'))
                expanded = self.user_aliases[cmd_raw]
                if rest:
                    expanded = f'{expanded} {rest}'
                subcmds = self._split_commands(expanded)
                if len(subcmds) == 1:
                    self._execute_single(subcmds[0], _alias_depth=_alias_depth + 1)
                elif len(subcmds) > 1:
                    # Глубина +1 едет в очередь вместе с каждой подкомандой:
                    # самовызов внутри мульти-алиаса упрётся в лимит глубины выше,
                    # а не закрутит бесконечный цикл в _drain_queue.
                    for sub in reversed(subcmds):
                        self._cmd_queue.appendleft((sub, _alias_depth + 1))
                return
            cmd = ALIAS_TO_CMD.get(cmd_raw, cmd_raw)
            args = parts[1:]
            argstr = text[len(parts[0]):].strip()

            # День 2 сюжета — бой со скриптованной смертью: читы там не работают СОВСЕМ.
            _CHEAT_CMDS = {
                'god', 'noclip', 'speed', 'health', 'bosshealth', 'mana', 'sobriety',
                'heal', 'killboss', 'cooldowns', 'projectiles', 'hazards', 'playerdmg',
                'damagetaken', 'bossdmg', 'projspeed', 'infinitemana', 'teleport', 'femboy',
            }
            if cmd in _CHEAT_CMDS and getattr(self.app.scene, 'scripted_death', False):
                raise ConsoleError(self.tr(
                    'Читы отключены: это смертельный бой Дня 2 по сценарию. Сергей не даст сжульничать.',
                    'Cheats are disabled: this is the scripted Day 2 death fight. Sergey will not allow cheating.'))

            if cmd == 'help':
                if not args:
                    self._wrap_print('\n'.join(self._help_overview_lines()))
                else:
                    self._show_help_for(' '.join(args))
            elif cmd == 'mapedit':
                from game.map_editor import MapEditorScene
                self.close()
                self.log(self.tr('Открываю редактор карт (День 3)…', 'Opening the map editor (Day 3)…'))
                self.app.set_scene(MapEditorScene(self.app))
            elif cmd == 'identify':
                from game.tile_identifier import TileIdentifierScene
                self.close()
                self.log(self.tr('Открываю идентификатор тайлов (День 3)…', 'Opening the tile identifier (Day 3)…'))
                self.app.set_scene(TileIdentifierScene(self.app))
            elif cmd == 'version':
                self.log(f"Сергей Боссфайт v{__version__} / Sergey Bossfight v{__version__} — python {__import__('platform').python_version()}")
            elif cmd == 'close':
                self.close()
            elif cmd == 'clear':
                self.lines.clear()
                self.scroll = 0
            elif cmd == 'history':
                self._cmd_history(args)
            elif cmd == 'sysinfo':
                self._cmd_sysinfo()
            elif cmd == 'title':
                self._cmd_title(argstr)
            elif cmd == 'screenshot':
                self.take_screenshot(argstr or None)
            elif cmd == 'quit':
                self.app.running = False
                self.app.quit_requested = True
                get_logger().warning('Выход из игры инициирован командой консоли quit.', tag='QUIT')
            elif cmd == 'wipedata':
                self._cmd_wipedata()
            elif cmd == 'status':
                s = self.app.scene
                state = getattr(s, 'state', None)
                info = self.tr(f"Версия: v{__version__} | Сцена: {getattr(s, 'name', type(s).__name__)} ({type(s).__name__}) | Тема: {self.app.settings.get('ui_theme')}",
                               f"Version: v{__version__} | Scene: {getattr(s, 'name', type(s).__name__)} ({type(s).__name__}) | Theme: {self.app.settings.get('ui_theme')}")
                self.log(info)
                if state is not None:
                    hp = getattr(s, 'player_hp', 0)
                    mhp = getattr(s, 'max_player_hp', 0)
                    bhp = getattr(s, 'boss_hp', 0)
                    bmhp = getattr(s, 'boss_max_hp', 0)
                    mana = getattr(s, 'player_mana', 0)
                    sob = getattr(s, 'sobriety', 100)
                    t = getattr(s, 'battle_time', 0)
                    ch = []
                    if getattr(s, 'cheat_god', False):
                        ch.append('god')
                    if getattr(s, 'cheat_noclip', False):
                        ch.append('noclip')
                    spd = getattr(s, 'cheat_speed', 1)
                    if spd != 1:
                        ch.append(f'speed={spd:g}')
                    self.log(self.tr(
                        f"Состояние: {state} | Время: {format_clock(t)} | HP: {hp:.0f}/{mhp} | Босс: {bhp:.0f}/{bmhp} | Мана: {mana:.0f} | Трезвость: {sob:.0f}% | Читы: {', '.join(ch) if ch else 'нет'}",
                        f"State: {state} | Time: {format_clock(t)} | HP: {hp:.0f}/{mhp} | Boss: {bhp:.0f}/{bmhp} | Mana: {mana:.0f} | Sobriety: {sob:.0f}% | Cheats: {', '.join(ch) if ch else 'none'}",
                    ))
                else:
                    self.log(self.tr('Сейчас идёт меню/экран (не бой). Команды читов работают только в бою — напишите `start anya` или `start famsul`.',
                                     'Currently in menu/screen (not battle). Cheat commands require battle — use `start anya` or `start famsul`.'))
            elif cmd == 'settings':
                for k in sorted(SETTINGS):
                    kind, spec = SETTINGS[k]
                    hint = f"{spec[0]}..{spec[1]}" if kind == 'float' else ('on/off' if kind == 'bool' else '/'.join(spec))
                    self.log(f"  {k} = {self.app.settings.get(k)}   [{hint}]")
            elif cmd == 'get':
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: get <ключ> — например get master_volume')
                k = self._resolve_setting(args[0])
                self.log(f"{k} = {self.app.settings.get(k)}")
            elif cmd == 'set':
                if len(args) < 2:
                    raise ConsoleError('Синтаксис: set <ключ> <значение> — например set master_volume 0.5')
                k = self._resolve_setting(args[0])
                raw_val = argstr[len(args[0]):].strip()
                val = self._apply_setting(k, raw_val)
                self.log(f"[OK] {k} = {val}")
            elif cmd == 'toggle':
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: toggle <логическая_настройка>, например toggle show_fps')
                k = self._resolve_setting(args[0])
                if SETTINGS[k][0] != 'bool':
                    raise ConsoleError(f'{k} не логическая настройка — используйте set (help {k})')
                val = self._apply_setting(k, 'off' if self.app.settings.get(k) else 'on')
                self.log(f"{k} = {'on (вкл)' if val else 'off (выкл)'}")
            elif cmd == 'theme':
                if len(args) != 1 or args[0].lower() not in THEMES_ARG:
                    raise ConsoleError('Темы: neon (Неон из чата), bar (Паб), grass (Огород), gruvbox (Gruvbox Dark)')
                val = self._apply_setting('ui_theme', args[0])
                self.log(f"[OK] Тема интерфейса: {val}")
            elif cmd == 'language':
                if len(args) != 1 or args[0].lower() not in LANGS_ARG:
                    raise ConsoleError('Язык консоли: language ru или language en')
                self._apply_setting('console_language', args[0])
                self.log('Язык консоли переключён на русский.' if args[0].lower() == 'ru' else 'Console language set to English.')
            elif cmd == 'volume':
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: volume <0..1> — например volume 0.5')
                val = self._apply_setting('master_volume', args[0])
                self.log(f"[OK] Общая громкость: {val:.2f} ({int(round(val * 100))}%)")
            elif cmd == 'mute':
                cur = float(self.app.settings.get('master_volume'))
                if cur > 0:
                    self._volume_before_mute = cur
                if self._volume_before_mute is None:
                    self._volume_before_mute = 0.85
                self._apply_setting('master_volume', '0')
                self.log(f"[OK] Звук выключен (unmute вернёт {self._volume_before_mute:.2f}).")
            elif cmd == 'unmute':
                target = self._volume_before_mute if self._volume_before_mute and self._volume_before_mute > 0 else 0.85
                self._apply_setting('master_volume', f'{target:.4f}')
                self.log(f"[OK] Звук включён: {target:.2f}")
            elif cmd == 'menu':
                self.close()
                self.app.return_to_main_menu()
                self.log('[OK] Переход в главное меню.')
            elif cmd == 'open':
                if len(args) != 1:
                    raise ConsoleError(self.tr('Укажите раздел! Пример: open settings или open codex (Tab покажет список разделов)',
                                               'Specify a section! Example: open settings or open codex (press Tab to list)'))
                sec = SECTIONS.get(args[0].lower(), args[0].lower())
                if sec == 'inventory':
                    self.log(self.tr('В этой игре пока нет инвентаря (нет инвентаря в принципе). Банки маны и сердечки подбираются прямо на поляне.',
                                     'This game has no inventory yet. Grab mana cans and hearts right on the meadow.'))
                    return
                self.close()
                if sec == 'settings':
                    self.app.open_settings_overlay()
                    self.log('[OK] ' + self.tr('Открыты настройки.', 'Settings opened.'))
                else:
                    allowed = {'codex', 'stats', 'achievements', 'sounds', 'cinema', 'cursors', 'endings', 'emotes', 'anya', 'vlad', 'sergey', 'evidence'}
                    if sec not in allowed:
                        raise ConsoleError(self.tr(f'Неизвестный раздел «{args[0]}». Нажмите Tab после `open ` — там все разделы.',
                                                   f'Unknown section "{args[0]}". Press Tab after `open ` to see sections.'))
                    self.app.open_section(sec)
                    self.log(self.tr(f'[OK] Открыт раздел «{sec}».', f'[OK] Opened section "{sec}".'))
            elif cmd == 'inventory':
                self.log(self.tr('В игре пока нет инвентаря. Банки маны и сердечки подбираются сразу при касании на поляне!',
                                 'There is no inventory in this game yet. Mana cans and hearts are picked up on touch right on the meadow!'))
            elif cmd == 'start':
                if len(args) != 1 or args[0].lower() not in ('anya', 'famsul', 'аня', 'фамсуль'):
                    raise ConsoleError('Укажите режим: start anya (Сергей + Аня, дача димаса ботяры) или start famsul (Сергей + Фам Суль, дача димаса ботяры)')
                mode = 'anya' if args[0].lower() in ('anya', 'аня') else 'famsul'
                self.close()
                self.app.start_battle(mode, skip_intro=True)
                self.log(self.tr(f"[OK] Запущен бой: {'Сергей + Аня (дача димаса ботяры)' if mode == 'anya' else 'Сергей + Фам Суль (дача димаса ботяры)'}. Сложность: {self.app.settings.get('difficulty')}",
                                 f"[OK] Battle started: {mode} mode. Difficulty: {self.app.settings.get('difficulty')}"))
            elif cmd == 'pause':
                b = self._can_pause_toggle()
                b.paused = True
                self.close()
                b._apply_world_music_freeze(True)
                self.log('[OK] Игра поставлена на паузу.')
            elif cmd == 'resume':
                b = self._can_pause_toggle()
                b.paused = False
                self.close()
                b._apply_world_music_freeze(False)
                self.log('[OK] Пауза снята, продолжаем бой!')
            elif cmd == 'position':
                b = self._battle()
                x, y = b.player_pos.x, b.player_pos.y
                self.log(f"player_pos = ({x:.1f}, {y:.1f})  [{self.tr('центр арены (0, 0), радиус безопасного круга 1235 px', 'arena center (0, 0), safe radius 1235 px')}]")
            elif cmd in ('god', 'noclip'):
                b = self._battle()
                attr = 'cheat_god' if cmd == 'god' else 'cheat_noclip'
                if not args:
                    new_val = not getattr(b, attr)
                elif args[0].lower() in ('toggle', 'переключить'):
                    new_val = not getattr(b, attr)
                else:
                    new_val = self._parse_bool(args[0])
                setattr(b, attr, new_val)
                self._mark_battle_cheat_used(b)
                self.log(f"[OK] {cmd}: {'ВКЛ (on)' if new_val else 'ВЫКЛ (off)'}" if self.app.settings.get('console_language') != 'en' else f"[OK] {cmd}: {'ON' if new_val else 'OFF'}")
            elif cmd == 'speed':
                b = self._battle()
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: speed <число> — например speed 2')
                try:
                    v = float(args[0].replace(',', '.'))
                    if math.isnan(v) or math.isinf(v):
                        raise ValueError
                except Exception:
                    raise ConsoleError('speed ждёт конечное число')
                b.cheat_speed = v
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] Множитель скорости бега: {b.cheat_speed:g}x (≈{270 * b.cheat_speed:.0f} px/s)')
            elif cmd == 'health':
                b = self._battle()
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: health <число>')
                try:
                    v = float(args[0].replace(',', '.'))
                    if math.isnan(v) or math.isinf(v):
                        raise ValueError
                except Exception:
                    raise ConsoleError('health ждёт конечное число')
                b.player_hp = v
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] HP игрока = {b.player_hp:.0f}/{b.max_player_hp:.0f}')
            elif cmd == 'bosshealth':
                b = self._battle()
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: bosshealth <число>')
                try:
                    v = float(args[0].replace(',', '.'))
                    if math.isnan(v) or math.isinf(v):
                        raise ValueError
                except Exception:
                    raise ConsoleError('bosshealth ждёт конечное число')
                b.boss_hp = v
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] HP Сергея = {b.boss_hp:.0f}/{b.boss_max_hp:.0f}')
            elif cmd == 'mana':
                b = self._battle()
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: mana <число>')
                try:
                    v = float(args[0].replace(',', '.'))
                    if math.isnan(v) or math.isinf(v):
                        raise ValueError
                except Exception:
                    raise ConsoleError('mana ждёт конечное число')
                b.player_mana = v
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] Мана игрока = {b.player_mana:.0f}/{b.max_player_mana:.0f}')
            elif cmd == 'sobriety':
                b = self._battle()
                if getattr(b, 'mode', '') != 'famsul':
                    raise ConsoleError('Трезвость и хмель есть только на уровне с Фам Суль (режим famsul)! Запустите: start famsul')
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: sobriety <число>')
                try:
                    v = float(args[0].replace(',', '.'))
                    if math.isnan(v) or math.isinf(v):
                        raise ValueError
                except Exception:
                    raise ConsoleError('sobriety ждёт конечное число')
                b.player_drunk = 100.0 - v
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] Трезвость Фам Суль = {b.sobriety:.0f}%')
            elif cmd == 'heal':
                b = self._battle()
                b.player_hp = b.max_player_hp
                b.player_mana = b.max_player_mana
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] HP и мана восстановлены полностью ({b.max_player_hp:.0f} HP, {b.max_player_mana:.0f} маны).')
            elif cmd == 'killboss':
                b = self._battle()
                b.boss_hp = 0.0
                self._mark_battle_cheat_used(b)
                self.log('[OK] HP Сергея обнулено — победа на следующем кадре боя!')
            elif cmd == 'cooldowns':
                b = self._battle()
                for cd_name in ('shot_cd', 'slash_cd', 'parry_cd', 'dash_cd', 'blink_cd', 'ult_cd'):
                    if hasattr(b, cd_name):
                        setattr(b, cd_name, 0.0)
                self._mark_battle_cheat_used(b)
                self.log('[OK] Все откаты приёмов сброшены до 0!')
            elif cmd == 'projectiles':
                b = self._battle()
                n = len(b.projectiles)
                b.projectiles.clear()
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] Удалено снарядов: {n}.')
            elif cmd == 'hazards':
                b = self._battle()
                n = len(b.hazards)
                b.hazards.clear()
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] Очищено опасных зон на земле: {n}.')
            elif cmd == 'resetcheats':
                b = self._battle()
                b.cheat_god = False
                b.cheat_noclip = False
                b.cheat_speed = 1.0
                b.cheat_player_dmg_mult = 1.0
                b.cheat_damage_taken_mult = 1.0
                b.cheat_boss_dmg_mult = 1.0
                b.cheat_proj_speed_mult = 1.0
                b.cheat_infinite_mana = False
                self.log('[OK] Все читы сброшены (god=off, noclip=off, speed=1, множители=1, infinitemana=off).')
            elif cmd in ('playerdmg', 'damagetaken', 'bossdmg'):
                b = self._battle()
                if len(args) != 1:
                    raise ConsoleError(f'Синтаксис: {cmd} <число>')
                try:
                    v = float(args[0].replace(',', '.'))
                    if math.isnan(v) or math.isinf(v):
                        raise ValueError
                except Exception:
                    raise ConsoleError(f'{cmd} ждёт конечное число')
                attr_map = {
                    'playerdmg': ('cheat_player_dmg_mult', 'Множитель урона игрока'),
                    'damagetaken': ('cheat_damage_taken_mult', 'Множитель урона по игроку'),
                    'bossdmg': ('cheat_boss_dmg_mult', 'Множитель всего урона по боссу'),
                }
                attr, label = attr_map[cmd]
                setattr(b, attr, v)
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] {label}: {v:g}x')
            elif cmd == 'projspeed':
                b = self._battle()
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: projspeed <число> — например projspeed 0.5')
                try:
                    v = float(args[0].replace(',', '.'))
                    if math.isnan(v) or math.isinf(v):
                        raise ValueError
                except Exception:
                    raise ConsoleError('projspeed ждёт конечное число')
                b.cheat_proj_speed_mult = v
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] Множитель скорости снарядов: {v:g}x')
            elif cmd == 'infinitemana':
                b = self._battle()
                if not args:
                    new_val = not getattr(b, 'cheat_infinite_mana', False)
                elif args[0].lower() in ('toggle', 'переключить'):
                    new_val = not getattr(b, 'cheat_infinite_mana', False)
                else:
                    new_val = self._parse_bool(args[0])
                b.cheat_infinite_mana = new_val
                if new_val:
                    b.player_mana = b.max_player_mana
                self._mark_battle_cheat_used(b)
                self.log(f"[OK] Бесконечная мана: {'ВКЛ (on)' if new_val else 'ВЫКЛ (off)'}")
            elif cmd == 'teleport':
                b = self._battle()
                if len(args) != 2:
                    raise ConsoleError('Синтаксис: teleport <x> <y> — например tp 0 0')
                try:
                    x, y = float(args[0].replace(',', '.')), float(args[1].replace(',', '.'))
                except Exception:
                    raise ConsoleError('Координаты teleport должны быть числами')
                if any(math.isnan(v) or math.isinf(v) for v in (x, y)):
                    raise ConsoleError('Координаты должны быть конечными числами')
                b.player_pos.update(x, y)
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] Игрок перемещён в ({b.player_pos.x:.1f}, {b.player_pos.y:.1f}).')
            elif cmd == 'femboy':
                b = self._battle()
                if len(args) != 1:
                    raise ConsoleError('Синтаксис: femboy <секунды>')
                try:
                    v = float(args[0].replace(',', '.'))
                    if math.isnan(v) or math.isinf(v):
                        raise ValueError
                except Exception:
                    raise ConsoleError('femboy ждёт конечное число секунд')
                if v < 0:
                    raise ConsoleError('femboy: секунды не могут быть отрицательными')
                b.femboy_timer = v
                self._mark_battle_cheat_used(b)
                self.log(f'[OK] Таймер фембой-формы установлен: {b.femboy_timer:g} с.')
            elif cmd == 'alias':
                if not args:
                    if not self.user_aliases:
                        self.log(self.tr('Алиасы не заданы. Пример: alias g god  или  назначить g god', 'No aliases defined. Example: alias g god'))
                    else:
                        for k, val in sorted(self.user_aliases.items()):
                            self.log(f'  {k} = {val}')
                elif len(args) == 1:
                    name = args[0].lower()
                    if name in self.user_aliases:
                        self.log(f'{name} = {self.user_aliases[name]}')
                    else:
                        self.log(self.tr(f'Алиас «{name}» не найден.', f"Alias '{name}' not found."))
                else:
                    name = args[0].lower()
                    value = rest[len(args[0]):].lstrip()
                    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                        value = value[1:-1]
                    self.user_aliases[name] = value
                    self.log(self.tr(f'[OK] Алиас: {name} → {value}', f'[OK] Alias: {name} -> {value}'))
            elif cmd == 'unalias':
                if len(args) != 1:
                    raise ConsoleError(self.tr('Синтаксис: unalias <имя>', 'Syntax: unalias <name>'))
                name = args[0].lower()
                if name in self.user_aliases:
                    del self.user_aliases[name]
                    self.log(self.tr(f'[OK] Алиас «{name}» удалён.', f"[OK] Alias '{name}' removed."))
                else:
                    self.log(self.tr(f'Алиас «{name}» не найден.', f"Alias '{name}' not found."))
            elif cmd == 'print':
                out = rest
                if len(out) >= 2 and out[0] == out[-1] and out[0] in ('"', "'"):
                    out = out[1:-1]
                self.log(out)
            elif cmd == 'sleep':
                if len(args) != 1:
                    raise ConsoleError(self.tr('Синтаксис: sleep <секунды>', 'Syntax: sleep <seconds>'))
                try:
                    v = float(args[0].replace(',', '.'))
                    if math.isnan(v) or math.isinf(v):
                        raise ValueError
                except Exception:
                    raise ConsoleError(self.tr('sleep ждёт конечное число секунд', 'sleep expects a finite number of seconds'))
                if v < 0:
                    raise ConsoleError(self.tr('sleep: секунды не могут быть отрицательными', 'sleep: seconds cannot be negative'))
                if v > 0:
                    self._sleep_timer = v
                    self.log(self.tr(f'[...] Ожидание {v:g} с...', f'[...] Sleeping {v:g}s...'))
            elif cmd == 'passday':
                self._cmd_passday(args)
            elif cmd == 'passall':
                self._cmd_passall(args)
            else:
                raise ConsoleError(self.tr(f'Unknown command «{cmd_raw}» / неизвестная команда. Введите help для списка или нажмите Tab.',
                                           f'Unknown command «{cmd_raw}». Type help for the list or press Tab.'))
        except ConsoleError as e:
            msg = str(e)
            # Требование тестов: при `language en` неизвестная команда содержит 'Unknown command' — уже содержит;
            # убедимся, что сообщение не пустое:
            self.log('ERROR: ' + msg)
            get_logger().warning(f"Команда консоли «{text}» завершилась ошибкой: {msg}", tag='CONSOLE')
        except Exception as e:
            self.log(f"ERROR (exception): {type(e).__name__}: {e}")
            get_logger().error(f"Исключение в консоли при выполнении «{text}»: {type(e).__name__}: {e}", tag='CONSOLE')

    # ------------------------------------------------------------------ команды-обёртки
    def _mark_battle_cheat_used(self, battle) -> None:
        """Блокирует достижения в текущем бою после использования читерской команды."""
        was_locked = bool(getattr(battle, "cheats_used", False))
        battle.cheats_used = True
        if getattr(self.app, "achievements", None) is not None:
            self.app.achievements.lock_for_battle()
        if not was_locked:
            self.log(self.tr(
                "[WARN] Использован чит — достижения отключены до нового боя или возрождения!",
                "[WARN] Cheat used — achievements are disabled until a new battle or retry!",
            ))
            get_logger().warning("Консоль: использован чит — достижения заблокированы на текущий бой.", tag="ACH")

    def _cmd_wipedata(self):
        from game.ui.wipe_confirm import WipeConfirmOverlay
        # Закрываем консоль и показываем модальное окно подтверждения поверх игры.
        if self.is_open:
            self.close()
        self.app.wipe_confirm_overlay = WipeConfirmOverlay(self.app)
        self.app.sounds.play_synth("ui_error", volume=0.75, category="ui")
        self.log(self.tr(
            "[WARN] Открыто окно подтверждения удаления всех данных игры.",
            "[WARN] Opened confirmation overlay to wipe all game data.",
        ))
        get_logger().warning("Консоль: запрошено удаление всех данных игры (открыто подтверждение).", tag="QUIT")

    # ------------------------------------------------------------------ зачёт дней сюжета
    def _story_progress(self):
        """Текущий прогресс сюжета «Дача димаса ботяры» из профиля (с защитой от сломанных данных)."""
        prog = self.app.profile.data.get("story")
        if not isinstance(prog, dict):
            prog = {"day": 1, "done": [], "completed": []}
            self.app.profile.data["story"] = prog
        prog.setdefault("done", [])
        prog.setdefault("completed", [])
        if not isinstance(prog["done"], list):
            prog["done"] = []
        if not isinstance(prog["completed"], list):
            prog["completed"] = []
        return prog

    def _mark_story_day(self, day: int) -> bool:
        """Отметить день сюжета пройденным в профиле (без смены сцены).

        Возвращает True, если день действительно только что был зачтён
        (ранее он не был отмечен), иначе False.
        """
        prog = self._story_progress()
        if day in prog["completed"]:
            return False
        prog["completed"].append(day)
        try:
            prog["day"] = max(int(prog.get("day", 1)), day + 1)
        except (TypeError, ValueError):
            prog["day"] = day + 1
        self.app.profile.save()
        return True

    def _cmd_passday(self, args):
        if len(args) != 1:
            raise ConsoleError(self.tr(
                'Синтаксис: passday <день> — например passday 2 (день 1, 2 или 3)',
                'Syntax: passday <day> — e.g. passday 2 (day 1, 2 or 3)'))
        try:
            day = int(str(args[0]).strip())
        except ValueError:
            raise ConsoleError(self.tr(
                'passday ждёт номер дня (1, 2 или 3)',
                'passday expects a day number (1, 2 or 3)'))
        if day not in (1, 2, 3):
            raise ConsoleError(self.tr(
                f'Недопустимый день «{day}». Дней сюжета всего три: 1, 2, 3.',
                f'Invalid day «{day}». There are only three story days: 1, 2, 3.'))
        if self._mark_story_day(day):
            self.log(self.tr(
                f'[OK] День {day} сюжета зачтён как пройденный. Прогресс сохранён в профиле.',
                f'[OK] Story day {day} credited as passed. Progress saved to the profile.'))
            get_logger().info(f"Консоль: зачёт дня сюжета {day}.", tag="CONSOLE")
        else:
            self.log(self.tr(
                f'День {day} сюжета уже зачтён как пройденный (ничего не менялось).',
                f'Story day {day} is already credited as passed (nothing changed).'))

    def _cmd_passall(self, args):
        if args:
            raise ConsoleError(self.tr(
                'Синтаксис: passall (без аргументов) — зачтить все три дня сюжета',
                'Syntax: passall (no arguments) — credit all three story days'))
        marked = [d for d in (1, 2, 3) if self._mark_story_day(d)]
        if marked:
            self.log(self.tr(
                '[OK] Зачтены дни сюжета: ' + ', '.join(str(d) for d in marked) + '. Прогресс сохранён в профиле.',
                '[OK] Credited story days: ' + ', '.join(str(d) for d in marked) + '. Progress saved to the profile.'))
            get_logger().info(f"Консоль: зачёт дней сюжета {marked}.", tag="CONSOLE")
        else:
            self.log(self.tr(
                'Все три дня сюжета уже зачтены как пройденные (ничего не менялось).',
                'All three story days are already credited as passed (nothing changed).'))

    def _cmd_history(self, args):
        if args and args[0].lower() in ('clear', 'очистить', 'reset'):
            self.clear_history()
            self.log('[OK] ' + self.tr('История команд полностью очищена.', 'Command history cleared.'))
            return
        n = 20
        if args:
            try:
                n = int(args[0])
            except ValueError:
                raise ConsoleError('Синтаксис: history [положительное число] или history clear')
            if n < 1:
                raise ConsoleError('history: число должно быть не меньше 1')
        entries = self.history[-n:]
        self.log(f"{self.tr('История команд', 'Command history')} ({len(entries)} из {len(self.history)})  [{self.tr('файл', 'file')}: {self._history_path}]")
        if not entries:
            self.log(self.tr('Пока пусто — введите несколько команд!', 'Empty so far — run a few commands!'))
            return
        start_idx = len(self.history) - len(entries) + 1
        lines = []
        for offset, h in enumerate(entries):
            num = start_idx + offset
            lines.append(f"  {num:3d}  {h}")
        self._wrap_print('\n'.join(lines), width=108)

    def _cmd_sysinfo(self):
        from game.core.sysinfo import collect_system_info, gpu_summary_text, format_bytes
        info = collect_system_info(self.app)
        cpu = info['cpu']
        gpu = info['gpu']
        ram = info['ram']
        osi = info['os']
        disp = gpu.get('display') or {}
        # Компактная читаемая сводка без обрезаний и посимвольного склеивания версии SDL:
        sdl_raw = info.get('sdl', '')
        if isinstance(sdl_raw, (tuple, list)):
            sdl_txt = '.'.join(str(x) for x in sdl_raw)
        else:
            sdl_txt = str(sdl_raw or '').strip() or '?'
        sess = osi.get('session_type') or ''
        os_txt = f"OS: {osi.get('os_label', '?')}" + (f" [{sess}]" if sess else "")
        wsize = disp.get('window_size') or (1280, 720)
        csize = disp.get('canvas_size') or (1280, 720)
        win_txt = f"{wsize[0]}x{wsize[1]}" if isinstance(wsize, (tuple, list)) and len(wsize) >= 2 else str(wsize)
        canvas_txt = f"{csize[0]}x{csize[1]}" if isinstance(csize, (tuple, list)) and len(csize) >= 2 else str(csize)
        lines = [
            f"CPU: {cpu.get('model', '?')} ({cpu.get('physical_cores', '?')} физ. / {cpu.get('logical_cores', '?')} потоков)",
            f"GPU: {gpu_summary_text(gpu)} | SDL video: {gpu.get('sdl_video_driver', '?')}",
            f"RAM: {format_bytes(ram.get('total_bytes'))} (доступно {format_bytes(ram.get('available_bytes'))})",
            os_txt,
            f"Python {info.get('python')} | {info.get('engine') or 'pygame'} {info.get('pygame')} | SDL {sdl_txt} | numpy {info.get('numpy')}",
            f"Окно: {win_txt} | Холст: {canvas_txt} | Заголовок: {pygame.display.get_caption()[0]!r}",
            f"Папка данных: {self.app.data_dir}",
        ]
        self.log('\n'.join(lines))
        get_logger().info('Запрошена команда sysinfo в консоли: ' + ' | '.join(lines[:5]), tag='SYSINFO')

    def _cmd_title(self, argstr: str):
        if not argstr:
            cur = pygame.display.get_caption()[0]
            auto = bool(self.app.settings.get('dynamic_window_title', True)) and not getattr(self.app, 'window_title_override', None)
            mode_txt = self.tr('автоматический', 'automatic') if auto else self.tr('ручной/зафиксированный', 'manual/overridden')
            self.log(f"{self.tr('Заголовок окна', 'Window title')} ({mode_txt}): {cur!r}")
            return
        val = argstr.strip()
        if val.lower() in ('reset', 'auto', 'сброс', 'авто'):
            self.app.window_title_override = None
            self.app.refresh_window_context(force=True)
            self.log('[OK] ' + self.tr('Ручной заголовок сброшен — снова работает динамический заголовок окна.', 'Manual title cleared — automatic dynamic window title is back on.'))
            return
        clean = ' '.join(val.split())
        self.app.window_title_override = clean[:90]
        self.app.refresh_window_context(force=True)
        self.log(f"[OK] {self.tr('Установлен свой заголовок окна:', 'Custom window title set:')} {pygame.display.get_caption()[0]!r} ({self.tr('вернуть авто — title reset', 'back to auto: title reset')})")

    def take_screenshot(self, name: str | None = None):
        from game.core.screenshots import save_screenshot
        path = save_screenshot(self.app.canvas, data_dir=getattr(self.app, 'data_dir', None), name=name)
        self.log(f"{self.tr('Скриншот сохранён:', 'Screenshot saved:')} {path}")
        get_logger().ok(f"Скриншот сохранён из консоли/F12: {path}", tag='SHOT')
        if hasattr(self.app, '_note_screenshot'):
            self.app._note_screenshot(str(path))
        return path

    # ------------------------------------------------------------------ help <команда>
    def _show_help_for(self, topic: str):
        raw = topic.strip()
        q = raw.lower()
        cmd = ALIAS_TO_CMD.get(q)
        if cmd is None and raw.strip().lower() in ALIASES:
            cmd = raw.strip().lower()
        if cmd is not None and cmd in COMMANDS_DOC:
            doc = COMMANDS_DOC[cmd]
            en = self.app.settings.get("console_language", "ru") == "en"
            k = 1 if en else 0
            out = [
                f"=== {cmd.upper()} — {doc['short'][k]} ===",
                f"{self.tr('Синтаксис', 'Syntax')}: {doc['usage'][k]}",
                "",
                doc["desc"][k],
            ]
            if doc["args"]:
                out.append("")
                out.append(self.tr("Аргументы:", "Arguments:"))
                for sig, ar, aen in doc["args"]:
                    out.append(f"  - {sig}: {aen if en else ar}")
            if doc["examples"]:
                out.append("")
                out.append(self.tr("Примеры:", "Examples:"))
                for ex, exru, exen in doc["examples"]:
                    out.append(f"  > {ex}")
                    out.append(f"      {exen if en else exru}")
            formatted = []
            for block in out:
                formatted.extend(self._format_wrapped_lines(block, width=112))
            self.log("\n".join(formatted))
            # Последняя строка help <cmd> ВСЕГДА содержит каноническое имя и все синонимы (включая 'quit' и 'q'):
            self.log(self._aliases_last_line(cmd))
            return
        # Пробуем как ключ настройки:
        skey = None
        try:
            skey = self._resolve_setting(raw)
        except ConsoleError:
            skey = None
        if skey is not None:
            self._print_setting_help(skey)
            return
        raise ConsoleError(self.tr(
            f"Нет справки для «{raw}». Введите `help` без аргументов — там полный список всех {len(ALIASES)} команд.",
            f'No help found for "{raw}". Run `help` with no arguments for the full list of {len(ALIASES)} commands.',
        ))

    def _aliases_last_line(self, cmd: str) -> str:
        names = [cmd] + [a for a in ALIASES.get(cmd, []) if a not in (cmd,)]
        return f"{self.tr('Алиасы (синонимы)', 'Aliases')} / Aliases [{cmd}]: " + ' | '.join(names)

    def _format_wrapped_lines(self, text: str, width=112) -> list[str]:
        res = []
        for raw_line in str(text).splitlines():
            if len(raw_line) <= width:
                res.append(raw_line)
                continue
            words = raw_line.split(' ')
            cur = ''
            for w in words:
                cand = w if not cur else cur + ' ' + w
                if len(cand) > width and cur:
                    res.append(cur)
                    cur = '  ' + w
                else:
                    cur = cand
            if cur:
                res.append(cur)
        return res

    def _print_setting_help(self, skey: str):
        kind, spec = SETTINGS[skey]
        en = self.app.settings.get('console_language', 'ru') == 'en'
        desc = SETTING_DESCRIPTIONS.get(skey, ('Игровая настройка', 'Game setting'))[1 if en else 0]
        allowed = f'{spec[0]} .. {spec[1]}' if kind == 'float' else ('on/off, вкл/выкл, 1/0, да/нет' if kind == 'bool' else ', '.join(spec))
        rus = [k for k, v in SETTING_ALIASES.items() if v == skey and ' ' not in k]
        lines = [
            f"=== {self.tr('НАСТРОЙКА', 'SETTING')}: {skey} ===",
            f"{self.tr('Описание', 'Description')}: {desc}",
            f"{self.tr('Тип и допустимые значения', 'Type & allowed values')}: {kind} — {allowed}",
            f"{self.tr('Текущее значение', 'Current value')}: {self.app.settings.get(skey)}",
            '',
            self.tr('Как менять:', 'How to change:'),
            f"  > set {skey} <значение>",
            f"  > get {skey}   ({self.tr('показать текущее значение', 'show current value')})",
        ]
        if kind == 'bool':
            lines.append(f"  > toggle {skey}   ({self.tr('переключить вкл/выкл', 'toggle on/off')})")
        self.log('\n'.join(lines))
        self.log(self._aliases_last_line(skey) + (('  |  ' + ', '.join(rus)) if rus else ''))

    # ------------------------------------------------------------------ отрисовка
    def _console_height(self, screen_h: int) -> int:
        return min(screen_h, max(320, int(round(screen_h * 0.65))))

    def visible_lines(self, screen_h: int = 720):
        # Высота панели — 65% экрана (468 px на 720p); лог занимает y=66..height-88.
        height = self._console_height(screen_h)
        line_h = 22
        return max(1, (height - 88 - 66) // line_h)

    def _draw_colored_line(self, surf, font, line: str, x: int, y: int, th: dict) -> None:
        """Раскрашивает строки справки (категории, команды, алиасы, примеры) без изменения raw self.lines."""
        from game.core.native_text import active_overlay_for
        ov = active_overlay_for(surf)
        use_ov = ov is not None and ov.is_vector_font(font)

        def _spans(parts: list[tuple[str, tuple[int, int, int]]]) -> None:
            cx = x
            for txt, col in parts:
                if not txt:
                    continue
                if use_ov:
                    ov.draw_surface_text(font, txt, (cx, y), col)
                    cx += font.size(txt)[0]
                else:
                    im = font.render(txt, True, col)
                    surf.blit(im, (cx, y))
                    cx += im.get_width()

        base = th["text"]
        muted = th.get("muted", (175, 190, 215))
        if line.startswith("==="):
            _spans([(line, (255, 226, 120))])
        elif line.startswith("[") and line.endswith("]") and not line.startswith("[OK]") and not line.startswith("[WARN]"):
            col_cat = (218, 152, 255) if ("чит" in line.lower() or "cheat" in line.lower()) else (118, 228, 255)
            _spans([(line, col_cat)])
        elif line.startswith("  > "):
            _spans([("  > ", (255, 220, 120)), (line[4:], (162, 255, 152))])
        elif line.startswith(">"):
            _spans([(line, th["accent2"])])
        elif line.startswith("ERROR"):
            _spans([(line, (255, 130, 140))])
        elif line.startswith("[WARN]"):
            _spans([("[WARN]", (255, 184, 96)), (line[6:], (255, 224, 178))])
        elif line.startswith("[OK]"):
            _spans([("[OK]", (132, 255, 172)), (line[4:], (198, 255, 216))])
        elif line.startswith("  - ") and ": " in line:
            sig, desc = line[4:].split(": ", 1)
            _spans([("  - ", muted), (sig, (130, 234, 255)), (": ", muted), (desc, base)])
        elif line.startswith("  ") and " — " in line:
            head, desc = line[2:].split(" — ", 1)
            if " (" in head and head.endswith(")"):
                cmd_name, aliases_part = head.split(" (", 1)
                _spans([
                    ("  " + cmd_name, (136, 255, 178)),
                    (" (" + aliases_part, (156, 206, 255)),
                    (" — ", muted),
                    (desc, base),
                ])
            else:
                _spans([("  " + head, (136, 255, 178)), (" — ", muted), (desc, base)])
        elif any(line.startswith(pfx) for pfx in ("Синтаксис:", "Syntax:", "Описание:", "Description:", "Тип и допустимые значения:", "Type & allowed values:", "Текущее значение:", "Current value:")):
            lbl, val = line.split(":", 1)
            _spans([(lbl + ":", (255, 204, 128)), (val, (186, 232, 255))])
        elif line in ("Аргументы:", "Arguments:", "Примеры:", "Examples:", "Как менять:", "How to change:"):
            _spans([(line, (255, 204, 128))])
        elif line.startswith("Алиасы (синонимы)") or line.startswith("Aliases / Aliases"):
            _spans([(line, (214, 168, 255))])
        elif line.startswith("Всего команд:") or line.startswith("Total commands:"):
            _spans([(line, (255, 228, 146))])
        elif line.startswith("Варианты") or line.startswith("Matches"):
            _spans([(line, (255, 226, 130))])
        elif line.startswith(("help / помощь", "help [command]", "Клавиши:", "Keys:", "стрелки ", "Left/Right ", "F12 —")):
            _spans([(line, (176, 214, 245))])
        else:
            _spans([(line, base)])

    def draw(self, surf):
        from game.ui.widgets import current_theme

        th = current_theme(self.app.settings)
        w, h = surf.get_size()
        height = self._console_height(h)
        panel = pygame.Surface((w, height), pygame.SRCALPHA)
        panel.fill((*th["bg"], 240))
        surf.blit(panel, (0, 0))
        pygame.draw.rect(surf, th["border"], (0, 0, w, height), 2)
        from game.core.native_text import active_overlay_for
        ov = active_overlay_for(surf)
        if ov is not None:
            ov.occlude_rect((0, 0, w, height))

        def _cblit(fnt, txt: str, pos: tuple[int, int], col) -> None:
            if ov is not None and ov.is_vector_font(fnt):
                ov.draw_surface_text(fnt, txt, pos, col)
            else:
                surf.blit(fnt.render(txt, True, col), pos)

        font = self.app.fonts.current(16)
        title = self.app.fonts.current(19, bold=True)
        hint_f = self.app.fonts.current(13)
        _cblit(title, self.tr("КОНСОЛЬ v" + __version__ + "  •  ` / Ё — закрыть", "CONSOLE v" + __version__ + "  •  ` / Ё — close"), (16, 10), th["accent2"])
        hint_text = self.tr(
            "help <cmd>  |  Tab — дополнить  |  Ctrl+R — поиск  |  F12 — скриншот",
            "help <cmd>  |  Tab — autocomplete  |  Ctrl+R — search  |  F12 — screenshot",
        )
        _cblit(hint_f, hint_text, (16, 38), th.get("muted", th["text"]))
        pygame.draw.line(surf, th["border"], (12, 60), (w - 12, 60))

        # Переносим длинные строки по ширине шрифта, чтобы справка и таблицы читались любым выбранным шрифтом:
        wrapped = []
        raw_for_wrap = list(self.lines)[-160:]
        for raw in raw_for_wrap:
            s_line = str(raw)
            if font.size(s_line)[0] <= w - 40:
                wrapped.append(s_line)
                continue
            words = s_line.split(" ")
            cur = ""
            for word in words:
                cand = (cur + " " + word).strip()
                if cur and font.size(cand)[0] > w - 40:
                    wrapped.append(cur)
                    cur = "  " + word
                else:
                    cur = cand
            if cur:
                wrapped.append(cur)

        line_h = 22
        log_bottom = height - 88
        available = max(1, (log_bottom - 66) // line_h)
        max_sc = max(0, len(wrapped) - available)
        self.scroll = max(0, min(max_sc, self.scroll))
        scroll = self.scroll
        end = len(wrapped) - scroll
        visible = wrapped[max(0, end - available):end]
        for i, line in enumerate(visible):
            self._draw_colored_line(surf, font, line, 16, 66 + i * line_h, th)

        # Отдельная чистая строка подсказок автодополнения (не пересекается ни с логом, ни с полем ввода!):
        sug_y = height - 68
        if self.suggestions:
            idx = self.suggestion_index if 0 <= self.suggestion_index < len(self.suggestions) else 0
            cur_label = self.suggestions[idx] if self.suggestions else ""
            cnt = len(self._comp_items) if self._comp_items else len(self.suggestions)
            sug_txt = self.tr(
                f"Tab — дальше по списку ({idx + 1} из {cnt}, сейчас: «{cur_label}»)  •  Shift+Tab — назад",
                f"Tab — cycle ({idx + 1} of {cnt}, current: '{cur_label}')  •  Shift+Tab — previous",
            )
            while sug_txt and font.size(sug_txt)[0] > w - 32:
                sug_txt = sug_txt[:-1]
            _cblit(font, sug_txt, (16, sug_y), th["accent2"])
        else:
            hint_status = self.tr(
                f"Команды в истории: {len(self.history)} (сохраняется на диск)  •  Напишите help — все команды по категориям",
                f"History entries: {len(self.history)} (persisted to disk)  •  Type help for all commands",
            )
            while hint_status and hint_f.size(hint_status)[0] > w - 32:
                hint_status = hint_status[:-1]
            _cblit(hint_f, hint_status, (16, sug_y + 2), th.get("muted", th["text"]))

        pygame.draw.line(surf, th["border"], (12, height - 36), (w - 12, height - 36))

        # Кнопки справа от поля ввода: "Отправить" и (только во время работы) "Стоп":
        send_label = self.tr("Отправить", "Send")
        send_w = max(84, hint_f.size(send_label)[0] + 18)
        btn_h = 26
        btn_y = height - 32
        send_rect = pygame.Rect(w - 12 - send_w, btn_y, send_w, btn_h)
        self._send_btn_rect = send_rect
        right_edge = send_rect.left - 8

        if self.is_busy():
            stop_label = self.tr("Стоп", "Stop")
            stop_w = max(62, hint_f.size(stop_label)[0] + 18)
            stop_rect = pygame.Rect(right_edge - stop_w, btn_y, stop_w, btn_h)
            self._stop_btn_rect = stop_rect
            pygame.draw.rect(surf, (135, 38, 42), stop_rect, border_radius=4)
            pygame.draw.rect(surf, (235, 110, 110), stop_rect, 1, border_radius=4)
            st_surf = hint_f.render(stop_label, True, (255, 240, 240))
            surf.blit(st_surf, st_surf.get_rect(center=stop_rect.center))
            right_edge = stop_rect.left - 8
        else:
            self._stop_btn_rect = None

        pygame.draw.rect(surf, th.get("panel", (36, 44, 58)), send_rect, border_radius=4)
        pygame.draw.rect(surf, th["border"], send_rect, 1, border_radius=4)
        sd_surf = hint_f.render(send_label, True, th["text"])
        surf.blit(sd_surf, sd_surf.get_rect(center=send_rect.center))

        input_max_w = max(80, right_edge - 24)
        if self.search_mode:
            before = f"(поиск: {self.search_query})> {self.text[:self.caret]}" if self.app.settings.get("console_language") != "en" else f"(reverse-i-search `{self.search_query}`): {self.text[:self.caret]}"
            after = self.text[self.caret:]
            while before and font.size(before + after + "|")[0] > input_max_w:
                before = before[1:]
            shown = before + "|" + after
            while shown and font.size(shown)[0] > input_max_w:
                shown = shown[:-1]
            _cblit(font, shown, (16, height - 30), (255, 225, 110))
        else:
            before = self.text[:self.caret]
            after = self.text[self.caret:]
            while before and font.size("> " + before + "|")[0] > input_max_w:
                before = before[1:]
            shown = "> " + before + "|" + after
            while shown and font.size(shown)[0] > input_max_w:
                shown = shown[:-1]
            _cblit(font, shown, (16, height - 30), th["accent2"])
