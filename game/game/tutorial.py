# -*- coding: utf-8 -*-
"""Учебный бой с настоящим управлением, но без прогресса и случайных атак."""
from __future__ import annotations

import copy

import pygame

from game.core.achievements import AchievementService
from game.core.input_state import InputState
from game.core.utils import clamp_to_arena, draw_bar, draw_round_panel, draw_text, draw_text_lines, get_smooth_scaled
from game.game.battle import BattleScene
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons


# Минимальное время удержания клавиши блинка (E) на учебных этапах с телепортом.
BLINK_HOLD_REQUIRED = 0.35

# Текст целей описывает механику; названия назначенных клавиш подставляются отдельно.
STAGES = (
    ('Передвижение', 'Пройди немного по арене. Управление можно изменить в настройках.', 'Сергей: «Начнём с движения!»', 'move'),
    ('Рывок', 'Сделай рывок. Во время рывка ты ненадолго неуязвим.', 'Сергей: «Попробуй увернуться!»', 'dash'),
    ('Интерфейс', 'Стрелка показывает, где что находится: здоровье и мана слева внизу, Влад слева, цель справа, реплики внизу по центру, а Сергей — в мире. Нажми «Далее», когда всё рассмотрел.', 'Сергей: «Смотри внимательно!»', 'ui_tour'),
    ('Выстрел маной', 'Наведи курсор на Сергея и попади в него. Мана постепенно восстанавливается.', 'Сергей: «Ну-ка, попади!»', 'attack'),
    ('Отражение', 'Отбей снаряд дугой в сторону курсора. Синяя обводка исчезает через 0,5 секунды — тогда снаряд можно отбить.', 'Сергей: «Верни мне снаряд!»', 'slash'),
    ('Парирование', 'Подожди, пока снаряд подлетит и синяя обводка исчезнет, затем парируй рядом с собой.', 'Сергей: «А теперь парируй!»', 'parry'),
    ('Щит', 'Включи щит и прими им выстрел Сергея. Щит поглощает урон, но тратит ману.', 'Сергей: «Защищайся!»', 'shield'),
    ('Телепорт (удержание)', 'Наведи курсор, ЗАЖМИ E (увидишь круг дальности) и отпусти E: прыгнешь к нему и ненадолго станешь неуязвимым.', 'Сергей: «Куда пропал?!»', 'blink_tap'),
    ('Телепорт (дальность)', 'Наведи курсор ДАЛЕКО, ЗАЖМИ E — круг покажет ренжу, отпусти: прыгнешь на максимальную дальность в его сторону.', 'Сергей: «Далековато!»', 'blink_far'),
    ('Особая форма', 'Активируй фембой-прилив: выстрелы станут веером сердечек, а мана восстанавливается быстрее.', 'Сергей: «Вот это превращение!»', 'ult'),
    ('Выстрел в форме', 'Пока действует фембой-прилив (15 с статично), выстрели: вместо одного снаряда полетит веер сердечек. После выстрела таймер переключится на 3 с.', 'Сергей: «Сразу три?!»', 'ult_attack'),
    ('Зелье маны', 'Подбери синее зелье на земле: оно восстанавливает ману. Красное зелье лечит.', 'Сергей: «Подбирай припасы!»', 'pickup'),
    ('Зелье здоровья', 'Подбери красное зелье: оно восстанавливает 20 здоровья. Здесь здоровье временно снижено только для примера.', 'Сергей: «Не забудь полечиться!»', 'health_pickup'),
    ('Ящики и бочки', 'Ящики ломаются дугой (ПКМ) и снарядами и дают зелья. Бочки взрываются и сильно бьют Сергея (и тебя, если рядом)! Разбей ящик и бочку.', 'Сергей: «Не трогай мои бочки!»', 'props'),
    ('Влад в войсе', 'Нажми V, чтобы позвать Влада. В бою он орёт Сергею в уши 5 секунд: тот оглушён и понемногу теряет 240 здоровья. Перезарядка 28 секунд; здесь урона нет. Дождись, пока Влад договорит.', 'Сергей: «Только не Влад!»', 'vlad'),
    ('Компаньонки', 'В бою с Аней или Фам Суль не стреляй по компаньонке: Сергей перехватит попадание. У каждой свои механики.', 'Сергей: «Не трогай их!»', 'info'),
    ('Трезвость и видео', 'С Фам Суль следи за трезвостью: вода восстанавливает её и лечит. Тикток ставит бой на паузу; в обучении пропуск открывается только реакциями.', 'Сергей: «Воду не забывай!»', 'info'),
    ('Лазеры', 'Все виды лазеров: глазные лучи, двойная зачистка веером, тройной заряд «67 OKAK» и луч очкарика. Сергей целится линиями, затем стреляет. Уходи в сторону от линии! После показа выбери «Далее» или «Попробовать снова».', 'Сергей: «Не стой под прицелом!»', 'practice_laser'),
    ('Бомбы', 'Тени показывают, куда упадут бомбы. Отойди от них или используй рывок! После показа выбери «Далее» или «Попробовать снова».', 'Сергей: «Берегись сверху!»', 'practice_bombs'),
    ('Самолёты', 'Во время авианалёта самолёты сбрасывают бомбы. Следи за тенями и уходи из опасных мест. После показа выбери «Далее» или «Попробовать снова».', 'Сергей: «Вылетаем!»', 'practice_planes'),
    ('Тикток', 'Во время видео бой и его часы стоят. В обучении время не идёт само: нажимай на реакции справа в интерфейсе тиктока, чтобы открыть пропуск (каждая реакция — быстрее).', 'Сергей: «Сначала посмотрим видео!»', 'practice_video'),
    ('Готово!', 'Следи за здоровьем, маной и атаками Сергея. Удачи в настоящем бою!', 'Сергей: «Теперь ты готов!»', 'finish'),
)


PRACTICE_ATTACKS = {
    'practice_laser': (('eye_lasers', 'laser_sweep', 'triple_charge', 'nerd_beam'), 18.0),
    'practice_bombs': ('sky_bombs_frag', 4.0),
    'practice_planes': ('air_raid_hymn', 7.0),
}
LASER_NAMES = {
    'eye_lasers': 'Глазные лучи',
    'laser_sweep': 'Двойная зачистка веером',
    'triple_charge': 'Тройной заряд «67 OKAK»',
    'nerd_beam': 'Луч очкарика',
}
HINTS = {
    'move': 'Подсказка: используй назначенные клавиши движения.',
    'dash': 'Подсказка: нажми клавишу рывка и двигайся.',
    'ui_tour': 'Подсказка: смотри на стрелку и нажми «Далее», когда всё рассмотрел.',
    'attack': 'Подсказка: наведи курсор на Сергея и стреляй.',
    'slash': 'Подсказка: дождись исчезновения синего контура и отбей снаряд дугой.',
    'parry': 'Подсказка: парируй готовый снаряд рядом с игроком.',
    'shield': 'Подсказка: включи щит и дождись попадания снаряда.',
    'blink_tap': 'Подсказка: наведи курсор, зажми E и подержи (появится круг дальности), затем отпусти.',
    'blink_far': 'Подсказка: наведи курсор подальше, зажми E и подержи — круг покажет ренжу, затем отпусти.',
    'ult': 'Подсказка: активируй особую форму назначенной клавишей.',
    'ult_attack': 'Подсказка: стреляй в форме; таймер статичен до выстрела, затем 3 с.',
    'pickup': 'Подсказка: подойди к синему зелью на земле.',
    'health_pickup': 'Подсказка: подойди к красному зелью на земле.',
    'props': 'Подсказка: подойди и разбей дугой (ПКМ) ящик и бочку.',
    'vlad': 'Подсказка: нажми V (на русской раскладке — «М») и дождись конца войса.',
    'practice_laser': 'Подсказка: двигайся вбок от линий прицела, затем выбери «Далее» или «Попробовать снова».',
    'practice_bombs': 'Подсказка: уходи из тёмных теней, затем выбери «Далее» или «Попробовать снова».',
    'practice_planes': 'Подсказка: следи за самолётами и тенями бомб, затем выбери «Далее» или «Попробовать снова».',
    'practice_video': 'Подсказка: нажми «Посмотреть видео» и жми на реакции справа.',
}


class TutorialScene(BattleScene):
    name = 'tutorial'

    def __init__(self, app):
        super().__init__(app, mode='anya', auto_music=False)
        self.cheat_god = True
        self.companion_pos.update(100000, 100000)
        self.pickups.clear()
        # В обучении старт с малым здоровьем и маной, чтобы эффект зелий был заметен.
        self.player_hp = 20.0
        self.player_mana = 30.0
        self.stage = 0
        self.stage_time = 0.0
        self.walked = 0.0
        self.stage_hits = 0
        self.stage_reflections = 0
        self.stage_femboy_shots = 0
        self.stage_vlad_calls = 0
        self.stage_shield_blocks = 0
        self._in_slash = False
        self.shot_timer = 1.0
        self.completed = False
        self._demo_next = 0.0
        self._blink_far_dist = 0.0
        self._blink_hold_peak = 0.0
        self._last_blink_hold_dur = 0.0
        self._props_targets: list = []
        self._props_alive_crates_start: set[int] = set()
        self._props_alive_barrels_start: set[int] = set()
        self._stage_picked_mana = False
        self._stage_picked_hp = False
        self._laser_demo_idx = 0
        self._target_pickup = None
        # Игровые методы могут писать статистику: учебная копия не сохраняется и не даёт ачивок.
        self._training_profile = copy.deepcopy(app.profile)
        self._training_profile.autosave = False
        self._training_achievements = AchievementService(self._training_profile)
        self.resume_btn = Button((450, 320, 380, 50), 'Продолжить', self.resume_tutorial, style='primary', button_id='tutorial_resume')
        self.exit_btn = Button((450, 382, 380, 50), 'В главное меню', self.exit_tutorial, style='dark', button_id='tutorial_exit')
        self.next_btn = Button((1000, 430, 250, 32), 'Далее', self._next_stage, style='primary', font_size=15, button_id='tutorial_resume')
        self.retry_btn = Button((1000, 465, 250, 32), 'Попробовать снова', self._retry_stage, style='normal', font_size=15, button_id='tutorial_retry')
        self.video_btn = Button((930, 450, 320, 46), 'Посмотреть видео', self._start_training_video, style='primary', font_size=16, button_id='tutorial_resume')
        self.finish_btn = Button((930, 450, 320, 46), 'Завершить обучение', self.finish_tutorial, style='primary', font_size=16, button_id='tutorial_yes')

    def _proj_speed_mult(self) -> float:
        """Скорость снарядов в обучении не зависит от сложности.

        Демонстрация должна выглядеть одинаково для новичка на «Прогулке» и на «Кошмаре»:
        иначе учебный выстрел Сергея (130 px/s × 0,60 на «Прогулке») не успевает долететь
        до игрока за 3,5 с действия щита, и этап «Щит» залипает.
        """
        return float(getattr(self, "cheat_proj_speed_mult", 1.0))

    def enter(self):
        self.app.sounds.stop_video_audio()
        self.app.music.start_tutorial_music()
        self.app.cursor_ctrl.mode = 'battle'

    def resume_tutorial(self):
        self.paused = False
        self.app.music.resume()
        self.app.sounds.resume_battle_audio()

    def exit_tutorial(self):
        self.app.go_main_menu()

    def finish_tutorial(self):
        if self.stage != len(STAGES) - 1:
            return
        self.completed = True
        self.app.settings.set('tutorial_completed', True)
        self.app.go_main_menu()

    def _start_training_video(self):
        if STAGES[self.stage][3] == 'practice_video' and self.tiktok is None:
            self.trigger_tiktok(force=True, tutorial_mode=True)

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

    def _hurt_player(self, amount, source='', *, tick_invuln=None):
        # `tick_invuln` принимает подпись базового боя (лучи бьют тиками), здесь он не нужен:
        # Учебный урон никогда не снимает здоровье, но демонстрирует работу щита.
        if (amount > 0 and self.shield_timer > 0 and self.shield_hp > 0
                and self.parry_timer <= 0 and self.invuln_timer <= 0):
            self.shield_hp = max(0.0, self.shield_hp - amount)
            self.app.sounds.play_synth('shield', volume=0.8, cooldown=0.15)
            self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 25, color=(110, 230, 255), count=8, speed=150)
            if STAGES[self.stage][3] == 'shield':
                self.stage_shield_blocks += 1
            if self.shield_hp <= 0:
                self.shield_timer = 0.0
        return False

    def try_shoot_mana(self, target_pos=None):
        is_femboy = self.femboy_timer > 0
        result = super().try_shoot_mana(target_pos)
        if result and is_femboy and STAGES[self.stage][3] == 'ult_attack':
            self.stage_femboy_shots += 1
            if self.stage_femboy_shots == 1:
                # После выстрела таймер формы переключается на 3 с и дальше идёт обычным отсчётом.
                self.femboy_timer = 3.0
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

    def _apply_pickup(self, pk: dict) -> None:
        kind = str(pk.get('kind', ''))
        super()._apply_pickup(pk)
        action = STAGES[self.stage][3]
        if action == 'pickup' and kind in ('potion', 'rainbow'):
            self._stage_picked_mana = True
        if action == 'health_pickup' and kind in ('heart', 'rainbow'):
            self._stage_picked_hp = True

    def _update_pickups(self, dt):
        import math as _math
        keep = []
        for pk in self.pickups:
            pk['t'] += dt
            d = _math.hypot(pk['x'] - self.player_pos.x, pk['y'] - self.player_pos.y)
            if d < (62.0 if self.femboy_timer > 0 else 44.0):
                self._apply_pickup(pk)
                continue
            keep.append(pk)
        self.pickups = keep
        self._update_potion_effects(dt)

    def _spawn_props_stage(self):
        """Ставит ящик и бочку рядом с игроком для этапа с реквизитом (ломать можно любые на карте)."""
        from game.game.arena import Prop
        a = self.app.assets
        def _nearby(kind, surf, hp, radius, dx):
            alive = [p for p in self.arena.props if p.kind == kind and p.alive]
            if alive:
                pr = min(alive, key=lambda p: (p.x - self.player_pos.x) ** 2 + (p.y - self.player_pos.y) ** 2)
                pr.hp = float(hp)
                pr.max_hp = float(hp)
                pr.alive = True
                target = clamp_to_arena(self.player_pos + pygame.Vector2(dx, 0), margin=80)
                target = clamp_to_arena(self.arena.push_out(target, 35), margin=80)
                pr.x, pr.y = float(target.x), float(target.y)
                return pr
            target = clamp_to_arena(self.player_pos + pygame.Vector2(dx, 0), margin=80)
            target = clamp_to_arena(self.arena.push_out(target, 35), margin=80)
            pr = Prop(kind, float(target.x), float(target.y), surf, hp=float(hp), solid=True, radius=float(radius))
            self.arena.props.append(pr)
            if kind == 'crate':
                self.arena.crates_list.append(pr)
            else:
                self.arena.barrels_list.append(pr)
            return pr
        crate = _nearby('crate', a.crate_surf, 30.0, 20.0, 130.0)
        barrel = _nearby('barrel', a.barrel_surf, 24.0, 18.0, -130.0)
        self._props_targets = [crate, barrel]
        # Запоминаем все живые ящики и бочки — ломать можно абсолютно любые на карте!
        self._props_alive_crates_start = {id(p) for p in self.arena.props if p.kind == 'crate' and p.alive}
        self._props_alive_barrels_start = {id(p) for p in self.arena.props if p.kind == 'barrel' and p.alive}

    def _clear_demo_field(self):
        self.perf = None
        self._field_attacks.clear()
        self.hazards.clear()
        self.planes.clear()
        self._air_raid_running = False
        self.app.sounds.stop_air_raid_hymn()
        self.boss_stem = 'areyouserious'

    def _retry_stage(self):
        """Повтор текущего демо-этапа: поле чистится, здоровье обновляется."""
        action = STAGES[self.stage][3]
        if action not in PRACTICE_ATTACKS and action != 'ult_attack':
            return
        self._clear_demo_field()
        self.projectiles.clear()
        self.stage_time = 0.0
        self._demo_next = 0.0
        self._laser_demo_idx = 0
        self.stage_hits = 0
        self.stage_reflections = 0
        self.stage_femboy_shots = 0
        self.stage_vlad_calls = 0
        self.stage_shield_blocks = 0
        self.shot_timer = .8
        self.parry_timer = 0
        self.player_hp = self.max_player_hp
        self.player_mana = 30.0
        if action == 'ult_attack':
            self.femboy_timer = 15.0
            self.ult_cd = 0
            self.shot_cd = 0

    def _next_stage(self):
        old_action = STAGES[self.stage][3]
        if old_action in PRACTICE_ATTACKS:
            self._clear_demo_field()
        if old_action == 'props':
            self._props_targets = []
            self._props_alive_crates_start = set()
            self._props_alive_barrels_start = set()
        self.stage = min(self.stage + 1, len(STAGES) - 1)
        self.stage_time = 0
        self._demo_next = 0.0
        self._laser_demo_idx = 0
        self.stage_hits = 0
        self.stage_reflections = 0
        self.stage_femboy_shots = 0
        self.stage_vlad_calls = 0
        self.stage_shield_blocks = 0
        self._stage_picked_mana = False
        self._stage_picked_hp = False
        self.shot_timer = .8
        # Отбитые снаряды должны оставаться видимыми и долетать до Сергея.
        self.projectiles = [p for p in self.projectiles if p.get('reflected')]
        self.parry_timer = 0
        # Ману не доливаем до максимума: в обучении она специально низкая (30),
        # чтобы зелья были заметны. Только подтягиваем до 30, если совсем пусто.
        self.player_mana = min(self.max_player_mana, max(self.player_mana, 30.0))
        self._blink_far_dist = 0.0
        self._blink_hold_peak = 0.0
        self._last_blink_hold_dur = 0.0
        if STAGES[self.stage][3] == 'ult':
            self.femboy_timer = 0
            self.ult_cd = 0
        if STAGES[self.stage][3] == 'ult_attack':
            # Сразу при входе на этап таймер — статичные 15 с (не 16 из обычной формы):
            # до первого выстрела он не отсчитывается, после выстрела станет 3 с.
            self.femboy_timer = 15.0
            self.shot_cd = 0
        if STAGES[self.stage][3] in ('blink_tap', 'blink_far'):
            self.blink_cd = 0
            self._blink_far_dist = 0.0
            self._blink_hold_peak = 0.0
            self._last_blink_hold_dur = 0.0
        if STAGES[self.stage][3] == 'vlad':
            self._vlad_cd = 0
        if STAGES[self.stage][3] in ('pickup', 'health_pickup'):
            offset = -self.player_pos.normalize() * 120 if self.player_pos.length_squared() > 1 else pygame.Vector2(120, 0)
            target = clamp_to_arena(self.player_pos + offset, margin=80)
            target = clamp_to_arena(self.arena.push_out(target, 35), margin=80)
            kind = 'heart' if STAGES[self.stage][3] == 'health_pickup' else 'potion'
            self._target_pickup = {'kind': kind, 'x': target.x, 'y': target.y, 't': 0.0}
            self.pickups.append(self._target_pickup)
            if kind == 'potion':
                self.player_mana = min(self.player_mana, 15.0)
            else:
                self.player_hp = min(self.player_hp, 20.0)
        if STAGES[self.stage][3] == 'props':
            self._spawn_props_stage()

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
        if self.tiktok is not None:
            if self.tiktok.update(dt, inp) or self.tiktok.closed:
                self.tiktok = None
                self.app.sounds.stop_video_audio()
                inp.pressed_mouse.discard(1)
                inp.held_mouse.discard(1)
                self._next_stage()
            return
        if inp.esc_pressed():
            self.paused = not self.paused
            if self.paused:
                self.app.music.pause()
                self.app.sounds.pause_battle_audio()
            else:
                self.app.music.resume()
                self.app.sounds.resume_battle_audio()
        if self.paused:
            handle_buttons([self.resume_btn, self.exit_btn], self.app)
            return
        action = STAGES[self.stage][3]
        can_continue = (
            action in ('info', 'ui_tour')
            or (action in PRACTICE_ATTACKS and self.stage_time >= PRACTICE_ATTACKS[action][1])
            or (action == 'ult_attack' and self.stage_femboy_shots > 0)
        )
        if can_continue and handle_buttons([self.next_btn], self.app):
            # Один клик принадлежит интерфейсу, а не одновременно стрельбе.
            inp.pressed_mouse.discard(1)
            inp.held_mouse.discard(1)
            return
        if can_continue and (action in PRACTICE_ATTACKS or action == 'ult_attack'):
            if handle_buttons([self.retry_btn], self.app):
                inp.pressed_mouse.discard(1)
                inp.held_mouse.discard(1)
                return
        if action == 'practice_video' and handle_buttons([self.video_btn], self.app):
            inp.pressed_mouse.discard(1)
            inp.held_mouse.discard(1)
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
            if self.stage_femboy_shots == 0:
                # Таймер формы статичен на 15 с до выстрела: даём время разглядеть форму.
                self.femboy_timer = 15.0
                # Первый выстрел всегда готов: кулдаун и мана не мешают клику.
                if self.stage_time < 0.5:
                    self.shot_cd = 0
                if self.player_mana < 5.0:
                    self.player_mana = 30.0
            # После выстрела таймер уже 3 с (ставится в try_shoot_mana) и идёт обычным отсчётом.
        self._update_vlad(dt)
        old_pos = self.player_pos.copy()
        before = (self.dash_cd, self.shield_timer, self.blink_cd, self.femboy_timer)
        real_profile, real_achievements = self.app.profile, self.app.achievements
        self.app.profile, self.app.achievements = self._training_profile, self._training_achievements
        try:
            if inp.scancode_pressed(pygame.KSCAN_V):
                self.trigger_vlad_voice()
            hold_before = self._blink_hold
            if hold_before is not None:
                self._blink_hold_peak = max(self._blink_hold_peak, float(hold_before))
            self._update_player(dt, inp)
            if self._blink_hold is not None:
                self._blink_hold_peak = max(self._blink_hold_peak, float(self._blink_hold))
            blink_fired = before[2] <= 0 and self.blink_cd > 0
            if blink_fired:
                self._last_blink_hold_dur = float(self._blink_hold_peak)
                self._blink_hold_peak = 0.0
                self._blink_far_dist = max(self._blink_far_dist, self.player_pos.distance_to(old_pos))
                if stage in ('blink_tap', 'blink_far') and self._last_blink_hold_dur < BLINK_HOLD_REQUIRED:
                    # Быстрый тап не засчитываем: нужно именно зажать E, чтобы увидеть круг дальности!
                    self.blink_cd = 0.0
                    self._blink_far_dist = 0.0
                    self.fx.notice('Зажми E чуть дольше (увидишь круг дальности)!', (255, 224, 110), duration=1.8)
            elif self._blink_hold is None and hold_before is not None:
                self._blink_hold_peak = 0.0
            if stage == 'ult_attack' and self.stage_femboy_shots == 0:
                # Базовый бой успел отнять dt от таймера — возвращаем статичные 15 с:
                # отсчёт начнётся только после первого выстрела (там появятся 3 с).
                self.femboy_timer = 15.0
            if stage in PRACTICE_ATTACKS:
                if self.stage_time >= self._demo_next:
                    att = PRACTICE_ATTACKS[stage][0]
                    if isinstance(att, (tuple, list)):
                        if self._laser_demo_idx < len(att):
                            self.trigger_attack(att[self._laser_demo_idx])
                            self._laser_demo_idx += 1
                        # Все четыре лазера уже показаны — не повторяем последний по кругу.
                        self._demo_next = self.stage_time + 4.5
                    else:
                        self.trigger_attack(att)
                        self._demo_next = self.stage_time + 12.0
                self._tick_performance(dt)
                self._update_planes(dt)
                self._update_hazards(dt)
            if stage in ('slash', 'parry', 'shield'):
                self.shot_timer -= dt
                if self.shot_timer <= 0:
                    self._fire_practice_shot()
                    self.shot_timer = 2.5
            self._update_projectiles(dt)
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
        broken_crate = any(id(p) in self._props_alive_crates_start and not p.alive for p in self.arena.props)
        broken_barrel = any(id(p) in self._props_alive_barrels_start and not p.alive for p in self.arena.props)
        hold_ok = self._last_blink_hold_dur >= BLINK_HOLD_REQUIRED
        checks = {
            'move': self.walked >= 100,
            'dash': before[0] <= 0 and self.dash_cd > 0,
            'attack': self.stage_hits > 0,
            'slash': self.stage_reflections > 0,
            'parry': self.stage_reflections > 0,
            'shield': self.stage_shield_blocks > 0,
            'blink_tap': blink_fired and hold_ok,
            'blink_far': blink_fired and hold_ok and self._blink_far_dist >= 200.0,
            'ult': before[3] <= 0 and self.femboy_timer > 0,
            'pickup': self._stage_picked_mana,
            'health_pickup': self._stage_picked_hp,
            'props': broken_crate and broken_barrel,
            'vlad': self.stage_vlad_calls > 0 and self._vlad_blast_t <= 0.0,
        }
        if checks.get(stage, False):
            self._next_stage()

    def _draw_ui_tour(self, surf):
        """Стрелка тура по интерфейсу: по очереди подсвечивает элементы экрана."""
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        cam = self.camera
        boss_sx, boss_sy = cam.world_to_screen_xy(self.boss_pos.x, self.boss_pos.y - 72)
        steps = [
            (pygame.Rect(14, 553, 304, 120), 'Здоровье и мана — слева внизу'),
            (pygame.Rect(14, 475, 304, 68), 'Влад — зовётся на V'),
            (pygame.Rect(982, 130, 282, 370), 'Цель этапа — справа'),
            (pygame.Rect(290, 610, 640, 64), 'Реплики Сергея — внизу по центру'),
            (pygame.Rect(int(boss_sx) - 50, int(boss_sy) - 70, 100, 140), 'Сергей — в мире, целься в него'),
        ]
        idx = int(self.stage_time // 3.0) % len(steps)
        rect, label = steps[idx]
        col = (255, 220, 90)
        pygame.draw.rect(surf, col, rect, width=3, border_radius=10)
        # Стрелка от центра экрана к цели.
        cx, cy = 640, 330
        tx, ty = rect.center
        pygame.draw.line(surf, col, (cx, cy), (tx, ty), 4)
        import math as _math
        ang = _math.atan2(ty - cy, tx - cx)
        for da in (2.65, -2.65):
            ex = tx - 22 * _math.cos(ang + da)
            ey = ty - 22 * _math.sin(ang + da)
            pygame.draw.line(surf, col, (tx, ty), (int(ex), int(ey)), 4)
        # Подпись у стрелки.
        lx = (cx + tx) // 2
        ly = (cy + ty) // 2 - 34
        draw_text(surf, fm.current(16, bold=True), label, (lx, ly), col, anchor='center', outline=2)
        draw_text(surf, fm.current(13), f'Элемент {idx + 1}/{len(steps)} — смотри на стрелку', (640, 560), th['text'], anchor='center', outline=2)

    def draw(self, surf):
        cam = self.camera
        cam.setup_surface(surf)
        a_grass = getattr(self.app.assets, "grass_base", None)
        if a_grass is None:
            a_grass = (getattr(self.app.assets, "grass_chunks", [None]) or [None])[0]
        from game.game.arena import draw_grass_everywhere
        if not hasattr(self, "_grass_tile_cache"):
            self._grass_tile_cache = {}
        draw_grass_everywhere(surf, cam, a_grass, self._grass_tile_cache)
        self.arena.draw_ground(surf, cam, clear=False)
        # Цветы и трава — тем же слоем, что в бою и сюжетке (обучение на той же лужайке):
        self.arena.meadow_layer.draw(surf, cam, self.time)
        self._draw_ground_hazards(surf)
        self.fx.draw_ground_fx(surf, cam)
        self._draw_blink_range(surf)
        self._draw_pickups(surf)
        self._draw_depth_sorted_actors(surf)
        self._draw_beams_and_telegraphs(surf)
        self._draw_projectiles(surf)
        self._draw_hazard_bodies(surf)
        self._draw_planes(surf)
        self._draw_vlad_waves(surf)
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
        icon = get_smooth_scaled(self.app.assets.vlad_sticker, (50, 50))
        surf.blit(icon, (22, 484))
        cd = max(0, getattr(self, '_vlad_cd', 0))
        label = 'Влад готов! Нажми V' if cd <= 0 else f'Влад: перезарядка {int(cd + .999)} с'
        draw_text(surf, fm.current(13, bold=True), label, (80, 487), th['accent2'])
        draw_text(surf, fm.current(11), 'Учебный вызов без урона', (80, 514), th['text'])
        panel = pygame.Rect(982, 130, 282, 370)
        draw_round_panel(surf, panel, fill=th['panel'], border=th['accent2'], radius=16, width=3, shadow=True)
        draw_text(surf, fm.current(14, bold=True), f'ЦЕЛЬ  {self.stage + 1}/{len(STAGES)}', (1000, 146), th['accent2'])
        draw_text_lines(surf, fm.current(20, bold=True), title, (1000, 177), 246, color=th['text'], line_height=25, max_lines=2)
        draw_text_lines(surf, fm.current(15), desc, (1000, 230), 246, color=th['text'], line_height=22, max_lines=8)
        if action == 'practice_laser' and self._laser_demo_idx > 0:
            cur = PRACTICE_ATTACKS['practice_laser'][0][min(self._laser_demo_idx - 1, 3)]
            draw_text(surf, fm.current(14, bold=True), f'Сейчас: {LASER_NAMES.get(cur, cur)}', (1000, 378), (255, 220, 110), outline=1)
        binding_action = 'attack' if action == 'ult_attack' else ('blink' if action in ('blink_tap', 'blink_far') else action)
        if binding_action in self.app.settings.bindings:
            labels = [InputState.describe_binding(b) for b in self.app.settings.bindings[binding_action]]
            draw_text_lines(surf, fm.current(14, bold=True), 'Кнопка: ' + ', '.join(labels), (1000, 402), 246, color=th['accent2'], line_height=20, max_lines=2)
        elif action == 'move':
            labels = [InputState.describe_binding(self.app.settings.bindings[k][0]) for k in ('up', 'left', 'down', 'right')]
            draw_text_lines(surf, fm.current(13, bold=True), ', '.join(labels), (1000, 402), 246, color=th['accent2'], line_height=20, max_lines=2)
        can_continue = (
            action in ('info', 'ui_tour')
            or (action in PRACTICE_ATTACKS and self.stage_time >= PRACTICE_ATTACKS[action][1])
            or (action == 'ult_attack' and self.stage_femboy_shots > 0)
        )
        if can_continue:
            if action in PRACTICE_ATTACKS or action == 'ult_attack':
                draw_buttons(surf, [self.next_btn, self.retry_btn], self.app)
            else:
                draw_buttons(surf, [self.next_btn], self.app)
        if action == 'practice_video': draw_buttons(surf, [self.video_btn], self.app)
        if action == 'finish': draw_buttons(surf, [self.finish_btn], self.app)
        draw_round_panel(surf, (290, 610, 640, 64), fill=th['bg'], border=th['border'], radius=12, width=2, shadow=True)
        if self.stage_time >= 12.0 and action in HINTS:
            dialogue = HINTS[action]
        draw_text_lines(surf, fm.current(17), dialogue, (310, 622), 600, color=th['text'], line_height=22, max_lines=2)
        draw_text(surf, fm.current(13), 'Esc — пауза / выход', (20, 690), th['text'])
        if action == 'ui_tour':
            self._draw_ui_tour(surf)
        if self.paused:
            from game.ui.modal_anim import draw_modal_veil
            draw_modal_veil(surf, 185, 1.0, color=(0, 0, 0))
            draw_round_panel(surf, (405, 230, 470, 240), fill=th['panel'], border=th['accent'], radius=16, width=3, shadow=True)
            draw_text(surf, fm.current(25, bold=True), 'Обучение на паузе', (640, 260), th['text'], anchor='midtop')
            draw_buttons(surf, [self.resume_btn, self.exit_btn], self.app)
        if self.tiktok is not None:
            self.tiktok.draw(surf)
