# -*- coding: utf-8 -*-
"""Интерактивная внутриигровая консоль. Никакого eval или доступа к оболочке ОС."""
from __future__ import annotations

import math
import shlex
from collections import deque

import pygame

from game.core.config import UI_THEMES
from game.ui.widgets import current_theme


# Только настройки, изменение которых не требует переинициализации окна/ассетов.
SETTINGS = {
    'master_volume': (0, 1), 'music_volume': (0, 1), 'sfx_volume': (0, 1),
    'meme_volume': (0, 1), 'ui_volume': (0, 1), 'video_volume': (0, 1),
    'screen_shake': (0, 1), 'drop_fx_intensity': (0, 1), 'emote_density': (0, 1),
    'tiktok_intensity': (0, 1), 'cursor_scale': (.5, 3), 'subtitle_size': (.5, 2),
    'dialogue_text_speed': (0, 200),
    'show_fps': bool, 'show_subtitles': bool, 'reduce_flashes': bool,
    'show_damage_numbers': bool, 'custom_cursor': bool, 'cursor_trail': bool,
    'tiktok_enabled': bool, 'show_intro_on_retry': bool,
    'ui_theme': tuple(UI_THEMES), 'difficulty': ('story', 'easy', 'normal', 'hard', 'nightmare'),
    'console_language': ('ru', 'en'),
}
ALIASES = {
    'help': ('help', 'h', '?', 'помощь', 'команды', 'справка'),
    'close': ('close', 'закрыть', 'назад'), 'clear': ('clear', 'cls', 'очистить'),
    'quit': ('quit', 'leave', 'exit', 'q', 'выход', 'выйти'),
    'status': ('status', 'info', 'статус', 'инфо'),
    'settings': ('settings', 'настройки', 'параметры'),
    'get': ('get', 'получить'), 'set': ('set', 'установить', 'задать'),
    'toggle': ('toggle', 'переключить'), 'theme': ('theme', 'тема'),
    'language': ('language', 'lang', 'язык'), 'volume': ('volume', 'vol', 'громкость'),
    'pause': ('pause', 'пауза'), 'resume': ('resume', 'continue', 'продолжить'),
    'menu': ('menu', 'меню'), 'open': ('open', 'открыть'),
    'start': ('start', 'battle', 'бой', 'начать'), 'inventory': ('inventory', 'inv', 'инвентарь'),
    'god': ('god', 'godmode', 'бог', 'бессмертие'),
    'noclip': ('noclip', 'ноуклип', 'сквозь'), 'speed': ('speed', 'скорость'),
    'health': ('health', 'hp', 'здоровье', 'хп'), 'bosshealth': ('bosshealth', 'bosshp', 'боссхп', 'здоровьебосса'),
    'mana': ('mana', 'мана'), 'sobriety': ('sobriety', 'sober', 'трезвость'),
    'heal': ('heal', 'лечить', 'исцелить'), 'resetcheats': ('resetcheats', 'сбросчитов'),
    'mute': ('mute', 'тишина', 'беззвука'), 'unmute': ('unmute', 'звук'),
    'killboss': ('killboss', 'убитьбосса'),
    'cooldowns': ('cooldowns', 'cd', 'откаты'), 'projectiles': ('projectiles', 'снаряды'),
    'hazards': ('hazards', 'опасности'), 'position': ('position', 'pos', 'позиция'),
    'teleport': ('teleport', 'tp', 'тп', 'телепорт'), 'femboy': ('femboy', 'фембой'),
}
LOOKUP = {alias: name for name, aliases in ALIASES.items() for alias in aliases}
SETTING_ALIASES = {'тема': 'ui_theme', 'тряска': 'screen_shake', 'субтитры': 'show_subtitles',
                   'громкость': 'master_volume', 'музыка': 'music_volume', 'эффекты': 'sfx_volume',
                   'вспышки': 'reduce_flashes', 'фпс': 'show_fps', 'тик ток': 'tiktok_enabled'}
SECTIONS = {'settings': 'settings', 'настройки': 'settings', 'help': 'help', 'помощь': 'help',
            'codex': 'codex', 'кодекс': 'codex', 'stats': 'stats', 'статистика': 'stats',
            'achievements': 'achievements', 'достижения': 'achievements', 'practice': 'practice',
            'практика': 'practice', 'sounds': 'sounds', 'звуки': 'sounds', 'cinema': 'cinema',
            'кино': 'cinema', 'cursors': 'cursors', 'курсоры': 'cursors', 'endings': 'endings',
            'концовки': 'endings', 'emotes': 'emotes', 'эмоции': 'emotes', 'anya': 'anya',
            'vlad': 'vlad', 'sergey': 'sergey', 'инвентарь': 'inventory', 'inventory': 'inventory'}


class ConsoleError(Exception):
    pass


class GameConsole:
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
        self.log(self.tr('Консоль готова. help — список команд.', 'Console ready. Type help for commands.'))

    def tr(self, ru, en):
        # Игра пока русскоязычная; настройка позволяет явно выбрать язык консоли.
        return en if self.app.settings.get('console_language', 'ru') == 'en' else ru

    def log(self, text):
        for line in str(text).splitlines() or ['']:
            self.lines.append(line)
        self.scroll = 0

    def toggle(self):
        self.is_open = not self.is_open
        self.app.input.clear_all()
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

    def handle_event(self, ev):
        grave = ev.type == pygame.KEYDOWN and (getattr(ev, 'scancode', 0) == getattr(pygame, 'KSCAN_GRAVE', 53)
                    or getattr(ev, 'key', 0) == pygame.K_BACKQUOTE or getattr(ev, 'unicode', '') in ('ё', 'Ё', '`', '~'))
        if grave:
            self.toggle()
            self._suppress_text = self.is_open
            return True
        if not self.is_open:
            return False
        if ev.type == pygame.TEXTINPUT:
            text = ev.text
            if self._suppress_text and text in ('`', '~', 'ё', 'Ё'):
                self._suppress_text = False
                return True
            self._suppress_text = False
            text = ''.join(c for c in text if c.isprintable())[:max(0, 500 - len(self.text))]
            self.text = self.text[:self.caret] + text + self.text[self.caret:]
            self.caret += len(text)
        elif ev.type == pygame.MOUSEWHEEL:
            self.scroll = max(0, min(len(self.lines), self.scroll + ev.y * 3))
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button in (4, 5):
            self.scroll = max(0, min(len(self.lines), self.scroll + (3 if ev.button == 4 else -3)))
        elif ev.type == pygame.KEYDOWN:
            k = ev.key
            if k == pygame.K_ESCAPE:
                self.toggle()
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                line = self.text.strip()
                self.text = ''; self.caret = 0
                if line:
                    self.history.append(line); self.history = self.history[-100:]
                    self.history_index = len(self.history); self.draft = ''
                    self.execute(line)
            elif k == pygame.K_BACKSPACE and self.caret:
                self.text = self.text[:self.caret-1] + self.text[self.caret:]; self.caret -= 1
            elif k == pygame.K_DELETE:
                self.text = self.text[:self.caret] + self.text[self.caret+1:]
            elif k == pygame.K_LEFT: self.caret = max(0, self.caret - 1)
            elif k == pygame.K_RIGHT: self.caret = min(len(self.text), self.caret + 1)
            elif k == pygame.K_HOME: self.caret = 0
            elif k == pygame.K_END: self.caret = len(self.text)
            elif k in (pygame.K_UP, pygame.K_DOWN) and self.history:
                if self.history_index == len(self.history): self.draft = self.text
                self.history_index = max(0, min(len(self.history), self.history_index + (-1 if k == pygame.K_UP else 1)))
                self.text = self.draft if self.history_index == len(self.history) else self.history[self.history_index]
                self.caret = len(self.text)
        # Не пропускаем мышь и клавиатуру в игру, но системные события окна должны обрабатываться.
        return ev.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING,
                           pygame.MOUSEWHEEL, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION)

    def battle(self):
        from game.game.battle import BattleScene
        b = self.app.scene
        if not isinstance(b, BattleScene) or b.state != 'fight':
            raise ConsoleError(self.tr('Команда доступна только во время боя.', 'This command requires an active battle.'))
        return b

    def number(self, value, lo, hi):
        try: n = float(value.replace(',', '.'))
        except (ValueError, AttributeError): raise ConsoleError(self.tr('Нужно число.', 'A number is required.'))
        if not math.isfinite(n) or not lo <= n <= hi:
            raise ConsoleError(self.tr(f'Допустимый диапазон: {lo}..{hi}.', f'Allowed range: {lo}..{hi}.'))
        return n

    def boolean(self, value, current=False):
        if value is None or value.lower() in ('toggle', 'переключить'): return not current
        if value.lower() in ('on', '1', 'true', 'да', 'вкл', 'включить'): return True
        if value.lower() in ('off', '0', 'false', 'нет', 'выкл', 'выключить'): return False
        raise ConsoleError(self.tr('Используйте on/off или вкл/выкл.', 'Use on/off.'))

    def setting(self, key, value=None, toggle=False):
        key = SETTING_ALIASES.get(key.lower(), key.lower())
        if key not in SETTINGS:
            raise ConsoleError(self.tr('Неизвестная настройка. Введите settings.', 'Unknown setting. Type settings.'))
        current = self.app.settings.get(key)
        if toggle and SETTINGS[key] is not bool:
            raise ConsoleError(self.tr('Переключать можно только логические настройки.', 'Only boolean settings can be toggled.'))
        if value is not None or toggle:
            spec = SETTINGS[key]
            if spec is bool: result = self.boolean(value, current)
            elif isinstance(spec[0], str):
                result = value.lower()
                if result not in spec: raise ConsoleError(self.tr('Варианты: ', 'Choices: ') + ', '.join(spec))
            else: result = self.number(value, *spec)
            self.app.settings.set(key, result)
            if key in ('music_volume', 'master_volume'): self.app.music._apply_volume()
            current = result
        self.log(f'{key} = {current}')

    def execute(self, line):
        self.log('> ' + line)
        try:
            args = shlex.split(line)
            if not args: return
            cmd = LOOKUP.get(args.pop(0).lower())
            if cmd is None: raise ConsoleError(self.tr('Неизвестная команда. Введите help.', 'Unknown command. Type help.'))
            self._execute(cmd, args)
        except (ConsoleError, ValueError, IndexError) as e:
            self.log(self.tr('Ошибка: ', 'Error: ') + (str(e) or self.tr('Не хватает аргументов. Введите help.', 'Missing arguments. Type help.')))

    def _execute(self, cmd, args):
        a = self.app
        if cmd == 'help':
            if args:
                name = LOOKUP.get(args[0].lower())
                if name is None: raise ConsoleError(self.tr('Неизвестная команда.', 'Unknown command.'))
                self.log(self.tr('Синонимы: ', 'Aliases: ') + ', '.join(ALIASES[name]))
                return
            self.log(self.tr('Команды (английский / русский; значения в скобках):', 'Commands (English / Russian; arguments in brackets):'))
            for row in (
                'help / помощь   clear / очистить   close / закрыть   quit / leave / q / выход',
                'status / статус   settings / настройки   get / получить <key>',
                'set / задать <key> <value>   toggle / переключить <key>',
                'theme / тема <bar|neon|grass|contrast>   language / язык <ru|en>',
                'volume / громкость <0..1>   pause / пауза   resume / продолжить',
                'menu / меню   open / открыть <section>   start / бой <anya|famsul>',
                'god / бог [on|off]   noclip / ноуклип [on|off]   speed / скорость <0.1..5>',
                'health / хп <n>   bosshealth / боссхп <n>   mana / мана <n>',
                'sobriety / трезвость <0..100>   heal / лечить   killboss / убитьбосса',
                'cooldowns / откаты   projectiles / снаряды   hazards / опасности',
                'resetcheats / сбросчитов   mute / тишина   unmute / звук',
                'position / позиция   teleport / тп <x> <y>   femboy / фембой <seconds>',
                self.tr('open: settings, codex, stats, achievements, practice, sounds, cinema, cursors, endings, emotes.',
                        'open: settings, codex, stats, achievements, practice, sounds, cinema, cursors, endings, emotes.'),
                self.tr('Колесо — прокрутка; ↑/↓ — история. Читы действуют только в текущем бою.',
                        'Mouse wheel scrolls; ↑/↓ browse history. Cheats last for the current battle only.'),
            ): self.log(row)
        elif cmd == 'close': self.toggle()
        elif cmd == 'clear': self.lines.clear(); self.scroll = 0
        elif cmd == 'quit': a.running = False; a.input.quit_requested = True
        elif cmd == 'settings': self.log(' | '.join(SETTINGS))
        elif cmd == 'get': self.setting(args[0])
        elif cmd == 'set': self.setting(args[0], args[1])
        elif cmd == 'toggle': self.setting(args[0], toggle=True)
        elif cmd == 'theme': self.setting('ui_theme', args[0])
        elif cmd == 'language': self.setting('console_language', args[0])
        elif cmd == 'volume': self.setting('master_volume', args[0])
        elif cmd == 'mute':
            current = a.settings.get('master_volume', .85)
            if current > 0: self._volume_before_mute = current
            self.setting('master_volume', '0')
        elif cmd == 'unmute':
            self.setting('master_volume', str(self._volume_before_mute if self._volume_before_mute is not None else .85))
        elif cmd == 'status':
            self.log(self.tr(f'Сцена: {type(a.scene).__name__}; тема: {a.settings.get("ui_theme")}', f'Scene: {type(a.scene).__name__}; theme: {a.settings.get("ui_theme")}'))
            from game.game.battle import BattleScene
            if isinstance(a.scene, BattleScene):
                b = a.scene
                self.log(f'HP {b.player_hp:.1f}/{b.max_player_hp:.1f}; boss {b.boss_hp:.1f}/{b.boss_max_hp:.1f}; mana {b.player_mana:.1f}; sobriety {b.sobriety:.1f}; god {b.cheat_god}; noclip {b.cheat_noclip}; speed {b.cheat_speed:g}')
        elif cmd in ('pause', 'resume'):
            b = self.battle()
            if a.scene_stack or a.video_overlay or b.tiktok or b.roulette:
                raise ConsoleError(self.tr('Сначала закройте текущий экран поверх боя.', 'Close the current overlay first.'))
            b.paused = cmd == 'pause'; self.toggle(); b._apply_world_music_freeze(b.paused)
            self.log(self.tr('Пауза изменена.', 'Pause updated.'))
        elif cmd == 'menu': self.toggle(); a.return_to_main_menu()
        elif cmd == 'start':
            modes = {'anya': 'anya', 'аня': 'anya', 'famsul': 'famsul', 'фамсуль': 'famsul', 'фам': 'famsul'}
            mode = modes.get(args[0].lower())
            if not mode: raise ConsoleError(self.tr('Выберите anya или famsul.', 'Choose anya or famsul.'))
            self.toggle(); a.start_battle(mode)
        elif cmd in ('open', 'inventory'):
            section = 'inventory' if cmd == 'inventory' else SECTIONS.get(args[0].lower())
            if section == 'inventory': raise ConsoleError(self.tr('В игре пока нет инвентаря.', 'The game does not have an inventory yet.'))
            if a.video_overlay is not None: raise ConsoleError(self.tr('Сначала закройте видео.', 'Close the video first.'))
            if not section: raise ConsoleError(self.tr('Неизвестный раздел. Введите help.', 'Unknown section. Type help.'))
            self.toggle()
            if section == 'settings': a.open_settings_overlay()
            elif section == 'practice': a.open_practice_menu()
            else: a.open_section(section)
        else:
            b = self.battle()
            if cmd in ('god', 'noclip'):
                attr = 'cheat_' + cmd
                setattr(b, attr, self.boolean(args[0] if args else None, getattr(b, attr)))
                self.log(f'{cmd} = {getattr(b, attr)}')
            elif cmd == 'resetcheats':
                b.cheat_god = False; b.cheat_noclip = False; b.cheat_speed = 1.0
                self.log(self.tr('Читы сброшены.', 'Cheats reset.'))
            elif cmd == 'speed': b.cheat_speed = self.number(args[0], .1, 5); self.log(f'speed = {b.cheat_speed:g}')
            elif cmd in ('health', 'bosshealth', 'mana', 'sobriety'):
                if cmd == 'sobriety' and b.mode != 'famsul': raise ConsoleError(self.tr('Трезвость доступна только с Фам Суль.', 'Sobriety requires Famsul mode.'))
                attr, maximum = {'health': ('player_hp', b.max_player_hp), 'bosshealth': ('boss_hp', b.boss_max_hp), 'mana': ('player_mana', b.max_player_mana), 'sobriety': ('player_drunk', 100)}[cmd]
                value = self.number(args[0], 0, maximum)
                setattr(b, attr, 100 - value if cmd == 'sobriety' else value)
                self.log(f'{cmd} = {value:g}')
            elif cmd == 'heal': b.player_hp = b.max_player_hp; b.player_mana = b.max_player_mana; self.log(self.tr('Здоровье и мана восстановлены.', 'Health and mana restored.'))
            elif cmd == 'killboss': b.boss_hp = 0; self.log(self.tr('Здоровье босса = 0.', 'Boss health = 0.'))
            elif cmd == 'cooldowns':
                for attr in ('shot_cd', 'slash_cd', 'parry_cd', 'dash_cd', 'blink_cd', 'ult_cd'): setattr(b, attr, 0)
                self.log(self.tr('Откаты сброшены.', 'Cooldowns reset.'))
            elif cmd in ('projectiles', 'hazards'):
                collection = getattr(b, cmd); count = len(collection); collection.clear()
                self.log(self.tr(f'Удалено: {count}.', f'Cleared: {count}.'))
            elif cmd == 'position': self.log(f'x = {b.player_pos.x:.1f}, y = {b.player_pos.y:.1f}')
            elif cmd == 'teleport':
                x, y = self.number(args[0], -5000, 5000), self.number(args[1], -5000, 5000)
                b.player_pos.update(x, y); self.log(f'x = {x:g}, y = {y:g}')
            elif cmd == 'femboy': b.femboy_timer = self.number(args[0], 0, 300); self.log(f'femboy = {b.femboy_timer:g}')

    def draw(self, surf):
        th = current_theme(self.app.settings)
        w, h = surf.get_size(); height = min(h, 430)
        panel = pygame.Surface((w, height), pygame.SRCALPHA)
        panel.fill((*th['bg'], 242)); surf.blit(panel, (0, 0))
        pygame.draw.rect(surf, th['border'], (0, 0, w, height), 2)
        font = self.app.fonts.current(16); title = self.app.fonts.current(19, bold=True)
        surf.blit(title.render(self.tr('КОНСОЛЬ  •  ` / Ё — закрыть', 'CONSOLE  •  ` / Ё — close'), True, th['accent2']), (16, 10))
        pygame.draw.line(surf, th['border'], (12, 39), (w - 12, 39))
        line_h = max(19, font.get_linesize()); available = max(1, (height - 84) // line_h)
        # Wrap by rendered width so long lists stay readable with any selected font.
        wrapped = []
        for raw in self.lines:
            words = raw.split(' '); line = ''
            for word in words:
                candidate = (line + ' ' + word).strip()
                if line and font.size(candidate)[0] > w - 36:
                    wrapped.append(line); line = word
                else: line = candidate
            wrapped.append(line)
        scroll = min(self.scroll, max(0, len(wrapped) - available))
        end = len(wrapped) - scroll
        visible = wrapped[max(0, end - available):end]
        for i, line in enumerate(visible): surf.blit(font.render(line, True, th['text']), (16, 45 + i * line_h))
        pygame.draw.line(surf, th['border'], (12, height - 35), (w - 12, height - 35))
        before = self.text[:self.caret]; after = self.text[self.caret:]
        while before and font.size('> ' + before + '|')[0] > w - 40: before = before[1:]
        shown = '> ' + before + '|' + after
        while shown and font.size(shown)[0] > w - 30: shown = shown[:-1]
        surf.blit(font.render(shown, True, th['accent2']), (16, height - 29))
