# -*- coding: utf-8 -*-
"""Учебный бой с настоящим управлением, но без прогресса и случайных атак."""
from __future__ import annotations

import copy

import pygame

from game.core.achievements import AchievementService
from game.core.input_state import InputState
from game.core.utils import clamp_to_arena, draw_bar, draw_round_panel, draw_text, draw_text_lines
from game.game.battle import BattleScene
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons


# Текст целей описывает механику; названия назначенных клавиш подставляются отдельно.
STAGES = (
    ('Передвижение', 'Пройди немного по арене. Управление можно изменить в настройках.', 'Сергей: «Начнём с движения!»', 'move'),
    ('Рывок', 'Сделай рывок. Во время рывка ты ненадолго неуязвим.', 'Сергей: «Попробуй увернуться!»', 'dash'),
    ('Выстрел маной', 'Наведи курсор на Сергея и попади в него. Мана постепенно восстанавливается.', 'Сергей: «Ну-ка, попади!»', 'attack'),
    ('Отражение', 'Отбей снаряд дугой в сторону курсора. Синяя обводка исчезает через 0,5 секунды — тогда снаряд можно отбить.', 'Сергей: «Верни мне снаряд!»', 'slash'),
    ('Парирование', 'Подожди, пока снаряд подлетит и синяя обводка исчезнет, затем парируй рядом с собой.', 'Сергей: «А теперь парируй!»', 'parry'),
    ('Щит', 'Включи щит: он поглощает часть урона, но тратит ману.', 'Сергей: «Защищайся!»', 'shield'),
    ('Телепорт', 'Используй телепорт, чтобы быстро переместиться и ненадолго стать неуязвимым.', 'Сергей: «Куда пропал?!»', 'blink'),
    ('Особая форма', 'Активируй фембой-прилив: выстрелы станут веером сердечек, а мана восстанавливается быстрее.', 'Сергей: «Вот это превращение!»', 'ult'),
    ('Выстрел в форме', 'Пока действует фембой-прилив, выстрели: вместо одного снаряда полетит веер сердечек.', 'Сергей: «Сразу три?!»', 'ult_attack'),
    ('Зелье маны', 'Подбери синее зелье на земле: оно восстанавливает ману. Красное зелье лечит.', 'Сергей: «Подбирай припасы!»', 'pickup'),
    ('Зелье здоровья', 'Подбери красное зелье: оно восстанавливает 20 здоровья. Здесь здоровье временно снижено только для примера.', 'Сергей: «Не забудь полечиться!»', 'health_pickup'),
    ('Влад в войсе', 'Нажми V или кнопку слева, чтобы позвать Влада. В бою он наносит 120 урона и оглушает Сергея. Перезарядка 28 секунд; здесь урона нет.', 'Сергей: «Только не Влад!»', 'vlad'),
    ('Компаньонки', 'В бою с Аней или Фам Суль не стреляй по компаньонке: Сергей перехватит попадание. У каждой свои механики.', 'Сергей: «Не трогай их!»', 'info'),
    ('Трезвость и видео', 'С Фам Суль следи за трезвостью: вода восстанавливает её и лечит. Тикток ставит бой на паузу; пропуск доступен через 10 секунд.', 'Сергей: «Воду не забывай!»', 'info'),
    ('Готово!', 'Следи за здоровьем, маной и атаками Сергея. Удачи в настоящем бою!', 'Сергей: «Теперь ты готов!»', 'finish'),
)


class TutorialScene(BattleScene):
    name = 'tutorial'

    def __init__(self, app):
        super().__init__(app, mode='anya', auto_music=False)
        self.cheat_god = True
        self.companion_pos.update(100000, 100000)
        self.pickups.clear()
        self.stage = 0
        self.stage_time = 0.0
        self.walked = 0.0
        self.stage_hits = 0
        self.stage_reflections = 0
        self.stage_femboy_shots = 0
        self.stage_vlad_calls = 0
        self._in_slash = False
        self.shot_timer = 1.0
        self.completed = False
        # Игровые методы могут писать статистику: учебная копия не сохраняется и не даёт ачивок.
        self._training_profile = copy.deepcopy(app.profile)
        self._training_profile.autosave = False
        self._training_achievements = AchievementService(self._training_profile)
        self.resume_btn = Button((450, 320, 380, 50), 'Продолжить', self.resume_tutorial, style='primary', button_id='tutorial_resume')
        self.exit_btn = Button((450, 382, 380, 50), 'В главное меню', self.exit_tutorial, style='dark', button_id='tutorial_exit')
        self.next_btn = Button((1000, 450, 250, 46), 'Далее', self._next_stage, style='primary', font_size=16, button_id='tutorial_resume')
        self.finish_btn = Button((1000, 450, 250, 46), 'Завершить обучение', self.finish_tutorial, style='primary', font_size=16, button_id='tutorial_yes')

    def enter(self):
        self.app.sounds.stop_video_audio()
        self.app.music.start_tutorial_music()
        self.app.cursor_ctrl.mode = 'battle'

    def resume_tutorial(self):
        self.paused = False
        self.app.music.resume()

    def exit_tutorial(self):
        self.app.go_main_menu()

    def finish_tutorial(self):
        if self.stage != len(STAGES) - 1:
            return
        self.completed = True
        self.app.settings.set('tutorial_completed', True)
        self.app.go_main_menu()

    def _draw_companion(self, surf):
        pass

    def damage_boss(self, amount, reflected=False, source='player', crit=False, is_intercept=False):
        if amount > 0:
            self.stage_hits += 1
            self.fx.damage_text(self.boss_pos.x, self.boss_pos.y - 150, 'Попадание!', (255, 240, 160))
        return max(0.0, float(amount))

    def trigger_vlad_voice(self, loud=False, *, deal_damage=False):
        called = super().trigger_vlad_voice(loud=loud, deal_damage=False)
        if called and STAGES[self.stage][3] == 'vlad':
            self.stage_vlad_calls += 1
        return called

    def _hurt_player(self, amount, source=''):
        return False

    def try_shoot_mana(self, target_pos=None):
        is_femboy = self.femboy_timer > 0
        result = super().try_shoot_mana(target_pos)
        if result and is_femboy and STAGES[self.stage][3] == 'ult_attack':
            self.stage_femboy_shots += 1
        return result

    def do_slash(self):
        self._in_slash = True
        try:
            return super().do_slash()
        finally:
            self._in_slash = False

    def _reflect_projectile(self, *args, **kwargs):
        result = super()._reflect_projectile(*args, **kwargs)
        action = STAGES[self.stage][3]
        if result and ((action == 'slash' and self._in_slash) or
                       (action == 'parry' and not self._in_slash and self.parry_timer > 0)):
            self.stage_reflections += 1
        return result

    def _next_stage(self):
        self.stage = min(self.stage + 1, len(STAGES) - 1)
        self.stage_time = 0
        self.stage_hits = 0
        self.stage_reflections = 0
        self.stage_femboy_shots = 0
        self.stage_vlad_calls = 0
        self.shot_timer = .8
        # Отбитые снаряды должны оставаться видимыми и долетать до Сергея.
        self.projectiles = [p for p in self.projectiles if p.get('reflected')]
        self.parry_timer = 0
        self.player_mana = self.max_player_mana
        if STAGES[self.stage][3] == 'ult':
            self.femboy_timer = 0
            self.ult_cd = 0
        if STAGES[self.stage][3] == 'ult_attack':
            self.shot_cd = 0
        if STAGES[self.stage][3] == 'vlad':
            self._vlad_cd = 0
        if STAGES[self.stage][3] in ('pickup', 'health_pickup'):
            offset = -self.player_pos.normalize() * 120 if self.player_pos.length_squared() > 1 else pygame.Vector2(120, 0)
            target = clamp_to_arena(self.player_pos + offset, margin=80)
            target = clamp_to_arena(self.arena.push_out(target, 35), margin=80)
            kind = 'heart' if STAGES[self.stage][3] == 'health_pickup' else 'potion'
            self._target_pickup = {'kind': kind, 'x': target.x, 'y': target.y, 't': 0.0}
            self.pickups = [self._target_pickup]
            if kind == 'potion': self.player_mana = 50
            else: self.player_hp = self.max_player_hp - 50

    def _fire_practice_shot(self):
        # Сергей всегда на достаточном расстоянии, чтобы 0,5-секундное окно было честным.
        delta = self.player_pos - self.boss_pos
        if delta.length_squared() < 250 ** 2:
            self.boss_pos = self.player_pos + pygame.Vector2(270, 0)
            delta = self.player_pos - self.boss_pos
        direction = delta.normalize()
        self._spawn_enemy_proj('orb', self.boss_pos.x, self.boss_pos.y, direction.x * 130, direction.y * 130, life=6)

    def update(self, dt, inp):
        dt = max(0.0, min(float(dt), .1))
        if inp.esc_pressed():
            self.paused = not self.paused
            if self.paused: self.app.music.pause()
            else: self.app.music.resume()
        if self.paused:
            handle_buttons([self.resume_btn, self.exit_btn], self.app)
            return
        if STAGES[self.stage][3] == 'info' and handle_buttons([self.next_btn], self.app):
            return
        if self.stage == len(STAGES) - 1 and handle_buttons([self.finish_btn], self.app):
            return
        self.time += dt
        self.battle_time += dt
        self.stage_time += dt
        self.app.music.update(dt)
        self.camera.setup_surface(self.app.canvas)
        stage = STAGES[self.stage][3]
        if stage == 'ult_attack':
            # Дадим время разглядеть форму и попробовать выстрел без ограничения таймером.
            self.femboy_timer = max(self.femboy_timer, 3.0)
        self._vlad_cd = max(0.0, getattr(self, '_vlad_cd', 0.0) - dt)
        self._vlad_active_t = max(0.0, getattr(self, '_vlad_active_t', 0.0) - dt)
        old_pos = self.player_pos.copy()
        before = (self.dash_cd, self.shield_timer, self.blink_cd, self.femboy_timer)
        real_profile, real_achievements = self.app.profile, self.app.achievements
        self.app.profile, self.app.achievements = self._training_profile, self._training_achievements
        try:
            if inp.scancode_pressed(pygame.KSCAN_V):
                self.trigger_vlad_voice()
            if inp.mouse_pressed(1) and self.vlad_badge_rect.collidepoint(inp.mouse_pos):
                self.trigger_vlad_voice()
                inp.pressed_mouse.discard(1)
                inp.held_mouse.discard(1)
            self._update_player(dt, inp)
            if stage in ('slash', 'parry'):
                self.shot_timer -= dt
                if self.shot_timer <= 0:
                    self._fire_practice_shot()
                    self.shot_timer = 2.5
            self._update_projectiles(dt)
            if stage in ('pickup', 'health_pickup'):
                self._update_pickups(dt)
            self.arena.update(dt)
            self.fx.update(dt)
            self.camera.update_shake(dt)
            self.emote_sys.update(dt, (self.player_pos.x, self.player_pos.y))
            self._update_bubbles(dt)
        finally:
            self.app.profile, self.app.achievements = real_profile, real_achievements
        self.camera.follow(self.player_pos * .82 + self.boss_pos * .18 + pygame.Vector2(0, -72), dt, stiffness=5)
        # Урон в обучении отключён, а результат учебного лечения остаётся видимым.
        self.walked += self.player_pos.distance_to(old_pos)
        checks = {
            'move': self.walked >= 100,
            'dash': before[0] <= 0 and self.dash_cd > 0,
            'attack': self.stage_hits > 0,
            'slash': self.stage_reflections > 0,
            'parry': self.stage_reflections > 0,
            'shield': before[1] <= 0 and self.shield_timer > 0,
            'blink': before[2] <= 0 and self.blink_cd > 0,
            'ult': before[3] <= 0 and self.femboy_timer > 0,
            'ult_attack': self.stage_femboy_shots > 0 and self.stage_time >= 1.0,
            'pickup': self._target_pickup not in self.pickups if stage == 'pickup' else False,
            'health_pickup': self._target_pickup not in self.pickups if stage == 'health_pickup' else False,
            'vlad': self.stage_vlad_calls > 0,
        }
        if checks.get(stage, False):
            self._next_stage()

    def draw(self, surf):
        cam = self.camera
        cam.setup_surface(surf)
        self.arena.draw_ground(surf, cam)
        self._draw_pickups(surf)
        self._draw_depth_sorted_actors(surf)
        self._draw_projectiles(surf)
        self.fx.draw_world(surf, cam, self.app.fonts)
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        title, desc, dialogue, action = STAGES[self.stage]
        draw_round_panel(surf, (16, 14, 320, 46), fill=th['panel'], border=th['border'], radius=12, width=2, shadow=True)
        draw_text(surf, fm.current(17, bold=True), 'ОБУЧЕНИЕ · Сергей', (30, 24), th['accent2'])
        hp = pygame.Rect(14, 553, 304, 120)
        draw_round_panel(surf, hp, fill=th['panel'], border=th['border'], radius=12, width=2, shadow=True)
        draw_text(surf, fm.current(14, bold=True), 'димас ботяра · неуязвим', (26, 561), th['text'])
        draw_bar(surf, (26, 586, 280, 22), self.player_hp / self.max_player_hp, (92, 226, 112), (44, 34, 42), radius=5)
        draw_text(surf, fm.current(13, bold=True), f'Здоровье {int(self.player_hp)}/{int(self.max_player_hp)}', (166, 597), (255, 255, 255), anchor='center')
        draw_bar(surf, (26, 620, 280, 22), self.player_mana / self.max_player_mana, (78, 182, 255), (26, 36, 54), radius=5)
        draw_text(surf, fm.current(13, bold=True), f'Мана {int(self.player_mana)}/{int(self.max_player_mana)}', (166, 631), (255, 255, 255), anchor='center')
        self.vlad_badge_rect = pygame.Rect(14, 475, 304, 68)
        draw_round_panel(surf, self.vlad_badge_rect, fill=th['panel'], border=th['accent2'], radius=10, width=2, shadow=True)
        icon = pygame.transform.smoothscale(self.app.assets.vlad_sticker, (50, 50))
        surf.blit(icon, (22, 484))
        cd = max(0, getattr(self, '_vlad_cd', 0))
        label = 'Влад готов! [V] / клик' if cd <= 0 else f'Влад: перезарядка {int(cd + .999)} с'
        draw_text(surf, fm.current(13, bold=True), label, (80, 487), th['accent2'])
        draw_text(surf, fm.current(11), 'Учебный вызов без урона', (80, 514), th['text'])
        panel = pygame.Rect(982, 130, 282, 370)
        draw_round_panel(surf, panel, fill=th['panel'], border=th['accent2'], radius=16, width=3, shadow=True)
        draw_text(surf, fm.current(14, bold=True), f'ЦЕЛЬ  {self.stage + 1}/{len(STAGES)}', (1000, 146), th['accent2'])
        draw_text_lines(surf, fm.current(20, bold=True), title, (1000, 177), 246, color=th['text'], line_height=25, max_lines=2)
        draw_text_lines(surf, fm.current(15), desc, (1000, 230), 246, color=th['text'], line_height=22, max_lines=8)
        binding_action = 'attack' if action == 'ult_attack' else action
        if binding_action in self.app.settings.bindings:
            labels = [InputState.describe_binding(b) for b in self.app.settings.bindings[binding_action]]
            draw_text_lines(surf, fm.current(14, bold=True), 'Кнопка: ' + ', '.join(labels), (1000, 402), 246, color=th['accent2'], line_height=20, max_lines=2)
        elif action == 'move':
            labels = [InputState.describe_binding(self.app.settings.bindings[k][0]) for k in ('up', 'left', 'down', 'right')]
            draw_text_lines(surf, fm.current(13, bold=True), ', '.join(labels), (1000, 402), 246, color=th['accent2'], line_height=20, max_lines=2)
        if action == 'info': draw_buttons(surf, [self.next_btn], self.app)
        if action == 'finish': draw_buttons(surf, [self.finish_btn], self.app)
        draw_round_panel(surf, (290, 610, 640, 64), fill=th['bg'], border=th['border'], radius=12, width=2, shadow=True)
        draw_text_lines(surf, fm.current(17), dialogue, (310, 629), 600, color=th['text'], line_height=22, max_lines=2)
        draw_text(surf, fm.current(13), 'Esc — пауза / выход', (20, 690), th['text'])
        if self.paused:
            veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA); veil.fill((0, 0, 0, 185)); surf.blit(veil, (0, 0))
            draw_round_panel(surf, (405, 230, 470, 240), fill=th['panel'], border=th['accent'], radius=16, width=3, shadow=True)
            draw_text(surf, fm.current(25, bold=True), 'Обучение на паузе', (640, 260), th['text'], anchor='midtop')
            draw_buttons(surf, [self.resume_btn, self.exit_btn], self.app)
