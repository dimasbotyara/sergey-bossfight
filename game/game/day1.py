# -*- coding: utf-8 -*-
"""День 1 «Дача димаса ботяры» — сюжетная сценка в 2D top-down.

Никаких «визуальных новелл»: игрок сразу в игре, тем же движком, что и бой.

Порядок фаз:

  farm     — участок: инструменты внутри сарая (E у двери — димас сам сходит
             за ними), грядки справа от арены, тазик с водой (только с ведром;
             одно ведро хватает на 2 грядки — придётся сходить за водой ещё раз)
  sergey   — игрок встал на арену → Сергей подходит вплотную с Аней и Фам Суль,
             идёт диалог
  arena2   — цель: встать в центр арены (только после поражения — на повторный бой;
             после диалога бой начинается сразу)
  fight    — НАСТОЯЩИЙ бой из основной игры (те же механики и урон, BattleScene),
             но Сергей слаб: 500 HP и только ближний удар
  win      — реплики после победы
  black    — чёрный экран «прошёл час» → лес
"""
from __future__ import annotations

import math

import pygame

from game.core.camera import Camera
from game.core.config import ARENA_RADIUS, asset
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.data.story_day1 import DAY1_GOALS, SERGEY_ARRIVAL, SERGEY_DEFEAT
from game.game.arena import (ArenaWorld, MeadowLayer, PlotGround, build_plot_decor,
                             build_plot_meadow)
from game.game.dialogue_system import DialogueController
from game.game.house import (basin_rect, bed_rects, draw_basement, draw_basin, draw_beds,
                             draw_fence, draw_house, draw_path, draw_shed, shed_rect)
from game.game.story_sprites import WeakSergeySprites, strong_sergey_surface
from game.scenes.common import BaseScene
from game.ui.widgets import current_theme

# ---------------------------------------------------------------------------
# Спрайты Kenney Tiny Farm (папка Tiles — там тайлы без общих полей!)
# ---------------------------------------------------------------------------
KENNEY = {
    "shovel": 86,       # лопата
    "hoe": 87,          # мотыга
    "bucket_empty": 72,  # пустое ведро
    "bucket_water": 73,  # ведро с водой
    # Помидор 0040–0042, морковь 0004–0006, кукуруза 0028–0030, кабачок 0052–0054:
    "tomato0": 40, "tomato1": 41, "tomato2": 42,
    "carrot0": 4, "carrot1": 5, "carrot2": 6,
    "corn0": 28, "corn1": 29, "corn2": 30,
    "cabbage0": 52, "cabbage1": 53, "cabbage2": 54,
}

# Что растёт на какой грядке (индекс грядки → культура):
CROPS = ("tomato", "carrot", "corn", "cabbage")
CROP_TILES = {
    "tomato": ("tomato0", "tomato1", "tomato2"),
    "carrot": ("carrot0", "carrot1", "carrot2"),
    "corn": ("corn0", "corn1", "corn2"),
    "cabbage": ("cabbage0", "cabbage1", "cabbage2"),
}

TOOLS = (
    dict(id="shovel", name="Лопата", tile="shovel", hint="Вскапывает грядку"),
    dict(id="hoe", name="Мотыга", tile="hoe", hint="Рыхлит грядку"),
    dict(id="bucket", name="Ведро", tile="bucket_empty", hint="Набирает воду в тазике (на 2 грядки)"),
)

# Площадь участка (забор по периметру — арена и дом внутри участка!)
QUEST_PANEL = pygame.Rect(856, 40, 408, 212)   # меню заданий (#13): одна цель, нормальный размер
PLOT_LEFT = -2000.0
PLOT_RIGHT = 2000.0
PLOT_TOP = -1420.0
PLOT_BOTTOM = 2200.0


def _load_kenney_tile(num: int) -> pygame.Surface | None:
    p = asset("kenney_tiny-farm", "Tiles", f"tile_{num:04d}.png")
    if not p.exists():
        return None
    try:
        return pygame.image.load(str(p)).convert_alpha()
    except Exception:
        return None


class StoryDay1Scene(BaseScene):
    # Описание цели «Встать на арену»: и в панели заданий, и в нижней строке-подсказке.
    ARENA_GOAL_HINT = "Подойти на арену на жёлтый маркер и наслаждаться спокойным днём"
    name = "story_day1"
    opaque_bg = True

    PLAYER_SPEED = 320.0
    PLAYER_RADIUS = 16.0
    PICK_RADIUS = 110.0

    def __init__(self, app, on_done=None) -> None:
        super().__init__(app, title="", on_back=app.go_main_menu)
        self.esc_to_back = False
        self.on_done = on_done
        self.arena = ArenaWorld(app.assets, ground_cache=getattr(app, "_shared_ground_cache", None),
                                path_open=True)
        app._shared_ground_cache = self.arena.ground_cache
        self.camera = Camera(view_radius=640.0)
        # Стартуем на дорожке между южными воротами арены и домом.
        self.player_pos = pygame.Vector2(0.0, ARENA_RADIUS + 150.0)
        self.camera.center = pygame.Vector2(self.player_pos)
        self.player_dir = "down"
        self.player_moving = False
        self.player_aim = pygame.Vector2(0, -1)
        self.dug: set[int] = set()
        self.watered: set[int] = set()               # какие грядки уже политы
        self.water_charges = 0                       # воды в ведре (одно ведро = 2 грядки)
        self.growing: dict[int, float] = {}          # грядка -> время посадки
        self.phase = "farm"
        # Цели выполняются СТРОГО по очереди — следующая открывается только после текущей.
        self.goal_order = ("tools", "beds", "water", "arena")
        self.goal_index = 0
        self._shed_step = 0
        self._shed_t = 0.0
        self.player_hidden = False
        self.phase_t = 0.0
        self.time = 0.0
        self.sergey_sprites = WeakSergeySprites()
        self.dialogue = DialogueController(app)
        self.dialogue.suppress_achievements = True
        self.black_t = 0.0
        self.done_goals: set[str] = set()
        self._kenney: dict[str, pygame.Surface] = {}
        self._kenney_scaled: dict[tuple[str, int], pygame.Surface] = {}
        # Вся трава участка — той же «запечённой» травой, что и арена:
        self.plot_ground = PlotGround(app.assets, pygame.Rect(int(PLOT_LEFT), int(PLOT_TOP),
                                                              int(PLOT_RIGHT - PLOT_LEFT),
                                                              int(PLOT_BOTTOM - PLOT_TOP)))
        # Декор участка ВНЕ круга арены (кусты/деревья) — только визуал, без коллизий:
        from game.game.house import (house_world_rect, basement_rect, shed_rect as _shed_r,
                                     basin_rect as _basin_r, PATH_TOP, PATH_BOTTOM)
        beds = bed_rects()
        avoid = tuple([house_world_rect().inflate(160, 160),
                       basement_rect().inflate(120, 120),
                       _shed_r().inflate(140, 140),
                       _basin_r().inflate(120, 120),
                       pygame.Rect(int(-110), int(PATH_TOP - 40), 220, int(PATH_BOTTOM - PATH_TOP) + 80)]
                      + [b.inflate(90, 90) for b in beds])
        plot_rect = pygame.Rect(int(PLOT_LEFT), int(PLOT_TOP),
                                int(PLOT_RIGHT - PLOT_LEFT), int(PLOT_BOTTOM - PLOT_TOP))
        self._plot_decor = build_plot_decor(plot_rect, app.assets, avoid=avoid)
        # Цветы и трава по всей лужайке участка — своим слоем (как на арене и в лесу):
        self._plot_meadow = MeadowLayer(build_plot_meadow(plot_rect, avoid=avoid))

        # --- Сергей и компаньоны (стартуют вместе, на дорожке у ворот арены) ---
        self.sergey_pos = pygame.Vector2(0.0, ARENA_RADIUS + 120.0)
        self.sergey_dir = "up"
        self.sergey_moving = False
        self.sergey_arrived = False
        self.companions = (
            dict(pos=self.sergey_pos + pygame.Vector2(-120, 110), dir="up", kind="anya"),
            dict(pos=self.sergey_pos + pygame.Vector2(120, 110), dir="up", kind="famsul"),
        )
        self.anya_surf = app.assets.anya_battle
        self.famsul_t = 0.0

        # --- инструменты лежат ВНУТРИ сарая: сначала квест "сходить в сарай" ---
        shed = shed_rect()
        gx, gy = shed.x + 120, shed.bottom + 150
        self.ground_tools = [
            dict(id="shovel", pos=pygame.Vector2(gx, gy), taken=True, charges=0),
            dict(id="hoe", pos=pygame.Vector2(gx + 110, gy + 40), taken=True, charges=0),
            dict(id="bucket", pos=pygame.Vector2(gx + 220, gy - 30), taken=True, charges=0),
        ]
        self.held_tool: str | None = None

        # --- цели ---
        self.arena_marker = pygame.Vector2(0.0, -260.0)
        self.fight_marker = pygame.Vector2(0.0, 0.0)

        # --- пауза (Esc) ---
        self.paused = False
        self._pause_buttons = []
        self._pause_anim_t = 1.0
        self._pause_anim_dur = 0.24
        self._pause_volume_row = None

    # ------------------------------------------------------------------ Kenney
    def kenney(self, key: str, scale: int = 3) -> pygame.Surface | None:
        ck = (key, scale)
        img = self._kenney_scaled.get(ck)
        if img is None:
            base = self._kenney.get(key)
            if base is None:
                base = _load_kenney_tile(KENNEY[key])
                if base is None:
                    return None
                self._kenney[key] = base
            if scale == 1:
                img = base
            else:
                img = pygame.transform.scale(base, (base.get_width() * scale, base.get_height() * scale))
            self._kenney_scaled[ck] = img
        return img

    # ------------------------------------------------------------------ цикл
    def enter(self) -> None:
        self.app.music.start_story_calm_music()
        self.app.cursor_ctrl.mode = "menu"

    def leave(self) -> None:
        pass

    def _bindings(self) -> dict:
        from game.core.input_state import default_binding, make_default_bindings
        b = make_default_bindings()
        b["interact"] = [default_binding(pygame.K_e, pygame.KSCAN_E),
                         default_binding(pygame.K_RETURN, pygame.KSCAN_RETURN)]
        b["drop"] = [default_binding(pygame.K_g, pygame.KSCAN_G)]
        return b

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.phase_t += dt
        if self.paused:
            self._update_pause(dt, inp)
            return
        if self.dialogue.active:
            # Пока идёт разговор, димас стоит: иначе флаг `player_moving`, оставшийся с
            # последнего кадра (например, после сюжетного боя), крутит анимацию ходьбы на месте.
            self.player_moving = False
            self.dialogue.update(dt, inp)
            return

        if inp.esc_pressed():
            self._open_pause()
            return

        if self.phase == "black":
            self.black_t += dt
            if self.black_t > 1.8:
                self._go_to_forest()
            return

        if self.phase == "shed":
            self._update_shed(dt)
            self.camera.center += (self.player_pos - self.camera.center) * min(1.0, 7.0 * dt)
            return

        b = self._bindings()
        if inp.action_pressed(b, "interact"):
            self._interact()
        if inp.action_pressed(b, "drop"):
            self._drop_held()

        # Движение: (во время сближения Сергея — игрок НЕ двигается)
        can_move = self.phase != "sergey"
        mv = inp.movement_vector(b) if can_move else pygame.Vector2()
        self.player_moving = mv.length_squared() > 0.01
        if self.player_moving:
            self.player_pos += mv.normalize() * self.PLAYER_SPEED * dt
        self._keep_inside_plot()
        self._collide()

        # Поворот к курсору... но В КАТСЦЕНЕ (Сергей подходит и говорит) димас смотрит
        # ТОЛЬКО ВНИЗ, в землю: раньше игрок мог крутить его курсором в это время.
        if self.phase == "sergey":
            self.player_aim.update(0.0, 1.0)
            self.player_dir = "down"
        else:
            wx, wy = self.camera.screen_to_world_xy(*inp.mouse_pos)
            aim = pygame.Vector2(wx - self.player_pos.x, wy - (self.player_pos.y - 28.0))
            if aim.length_squared() > 25.0:
                self.player_aim = aim.normalize()
            if abs(self.player_aim.x) > abs(self.player_aim.y) * 1.15:
                self.player_dir = "right" if self.player_aim.x > 0 else "left"
            else:
                self.player_dir = "down" if self.player_aim.y > 0 else "up"

        # Камера: во время сближения Сергея — экран переключается НА НЕГО (без тряски):
        if self.phase == "sergey" and self.sergey_moving:
            cam_target = self.sergey_pos
            self.camera.center += (cam_target - self.camera.center) * min(1.0, 5.0 * dt)
        else:
            cam_target = self.player_pos
            self.camera.center += (cam_target - self.camera.center) * min(1.0, 7.0 * dt)

        # Переходы фаз:
        if self.phase == "arena" and self.player_pos.distance_to(self.arena_marker) < 110.0:
            if self.held_tool is not None:
                pass  # нельзя зайти на арену с предметом — сначала положи его (G)
            else:
                self._complete_goal("arena")
                self._set_phase("sergey")
                self.sergey_pos.update(0.0, ARENA_RADIUS + 120.0)
                self.sergey_moving = True
                # Экран сразу переключается на Сергея:
                self.camera.center = pygame.Vector2(self.sergey_pos)
        elif self.phase == "arena2" and self.player_pos.distance_to(self.fight_marker) < 110.0:
            if self.held_tool is None:
                self._start_fight()
        elif self.phase == "sergey" and self.sergey_moving:
            self._walk_sergey_in(dt)

    # ------------------------------------------------------------------ пауза
    def _pause_volume(self):
        from game.ui.pause_menu import PauseVolume
        vol = self._pause_volume_row
        if vol is None:
            vol = PauseVolume(self.app)
            self._pause_volume_row = vol
        return vol

    def _open_pause(self) -> None:
        if self.paused:
            return
        self.paused = True
        self._pause_anim_t = 0.0
        self.app.music.pause()
        from game.ui.pause_menu import make_pause_buttons
        self._pause_buttons = make_pause_buttons(
            [self._close_pause, self._restart_day, self._open_settings_from_pause, self.app.go_main_menu],
            ["Продолжить  [Esc]", "Начать день заново", "Настройки", "В главное меню"],
            ["day1_pause_resume", "day1_pause_restart", "day1_pause_settings", "day1_pause_menu"])
        self.app.sounds.play_synth("ui_back", volume=0.8)

    def _close_pause(self) -> None:
        self.paused = False
        self.app.music.resume()

    def _restart_day(self) -> None:
        from game.game.day1 import StoryDay1Scene
        self.app.set_scene(StoryDay1Scene(self.app, on_done=self.on_done))

    def _open_settings_from_pause(self) -> None:
        self.paused = True
        self.app.open_settings_overlay(origin=self)

    def _update_pause(self, dt: float, inp) -> None:
        from game.ui.widgets import handle_buttons
        if inp.esc_pressed():
            self._close_pause()
            return
        self._pause_anim_t = min(self._pause_anim_dur + 1.0, float(getattr(self, "_pause_anim_t", 0.0)) + dt)
        handle_buttons(self._pause_buttons, self.app)
        self._pause_volume().handle()

    def _draw_pause(self, surf: pygame.Surface) -> None:
        from game.ui.pause_menu import draw_pause_overlay
        draw_pause_overlay(surf, self.app, self._pause_buttons, self._pause_volume(),
                           title="ПАУЗА", footnote="Во время паузы время стоит.",
                           anim_t=getattr(self, "_pause_anim_t", 1.0),
                           anim_dur=getattr(self, "_pause_anim_dur", 0.24))

    # ------------------------------------------------------------------ коллизии
    def _keep_inside_plot(self) -> None:
        self.player_pos.x = max(PLOT_LEFT + 30.0, min(PLOT_RIGHT - 30.0, self.player_pos.x))
        self.player_pos.y = max(PLOT_TOP + 30.0, min(PLOT_BOTTOM - 30.0, self.player_pos.y))

    def _collide(self) -> None:
        """Твёрдые объекты: деревья кольца, дом, сарай, подвал, забор, бочки."""
        r = self.PLAYER_RADIUS
        for pr in self.arena.props:
            if not pr.solid:
                continue
            d = self.player_pos - pygame.Vector2(pr.x, pr.y)
            dist = d.length()
            need = r + pr.radius
            if 0.0 < dist < need:
                self.player_pos = pygame.Vector2(pr.x, pr.y) + d.normalize() * need
        # Дом / сарай / подвал / тазик — прямоугольники
        from game.game.house import basement_rect, house_world_rect
        for rect in (house_world_rect(), shed_rect(), basement_rect(), basin_rect()):
            rr = rect.inflate(r, r)
            if rr.collidepoint(self.player_pos):
                # Выталкиваем по ближайшей стороне
                dx_l = self.player_pos.x - rr.left
                dx_r = rr.right - self.player_pos.x
                dy_t = self.player_pos.y - rr.top
                dy_b = rr.bottom - self.player_pos.y
                m = min(dx_l, dx_r, dy_t, dy_b)
                if m == dx_l:
                    self.player_pos.x = rr.left
                elif m == dx_r:
                    self.player_pos.x = rr.right
                elif m == dy_t:
                    self.player_pos.y = rr.top
                else:
                    self.player_pos.y = rr.bottom

    # ------------------------------------------------------------------ действия
    def _nearest_free_tool(self, ids: tuple[str, ...] | None = None,
                           max_dist: float = float("inf")) -> dict | None:
        """Ближайший инструмент, ЛЕЖАЩИЙ на земле (можно ограничить видом и дистанцией)."""
        best, bd = None, max_dist
        for t in self.ground_tools:
            if t["taken"]:
                continue
            if ids is not None and t["id"] not in ids:
                continue
            d = self.player_pos.distance_to(t["pos"])
            if d < bd:
                best, bd = t, d
        return best

    def _nearest_ground_tool(self) -> dict | None:
        """Инструмент, который можно подобрать прямо сейчас (в радиусе подбора)."""
        return self._nearest_free_tool(max_dist=self.PICK_RADIUS)

    def _tools_in_shed(self) -> bool:
        """Инструменты ещё в сарае (димас их ещё не выносил)?"""
        return all(t["taken"] for t in self.ground_tools)

    def _tool_name(self, tid: str) -> str:
        spec = next((x for x in TOOLS if x["id"] == tid), None)
        return spec["name"] if spec is not None else "предмет"

    def _near_shed_door(self) -> bool:
        shed = shed_rect()
        door = pygame.Vector2(shed.centerx, shed.bottom)
        return self.player_pos.distance_to(door) < 260.0

    def _start_shed_autopilot(self) -> None:
        """Димас сам заходит в сарай, 2 секунды его нет, выходит со всеми
        инструментами и раскладывает их на земле. Потом управление возвращается."""
        self._set_phase("shed")
        self._shed_step = 0
        self._shed_t = 0.0
        self.player_hidden = False
        self.app.sounds.play_synth("ui_click", volume=0.7)

    def _update_shed(self, dt: float) -> None:
        """Автопилот: вход → 2 секунды внутри → выход с инструментами → раскладка."""
        shed = shed_rect()
        door = pygame.Vector2(shed.centerx, shed.bottom)
        gx = shed.x + 120.0
        gy = shed.bottom + 150.0
        self._shed_t += dt
        if self._shed_step == 0:
            # Идём к двери
            d = door - self.player_pos
            if d.length() > 8.0:
                self.player_pos += d.normalize() * 300.0 * dt
                self.player_dir = "up" if d.y < 0 else "down"
                self.player_moving = True
            else:
                self.player_moving = False
                self._shed_step = 1
                self._shed_t = 0.0
        elif self._shed_step == 1:
            # Внутри сарая — игрока не видно
            self.player_hidden = True
            self.player_moving = False
            if self._shed_t > 2.0:
                self.player_hidden = False
                self._shed_step = 2
                self._shed_t = 0.0
        elif self._shed_step == 2:
            # Выходим из сарая и идём к земле
            target = pygame.Vector2(gx + 110.0, gy)
            d = target - self.player_pos
            if d.length() > 8.0:
                self.player_pos += d.normalize() * 300.0 * dt
                self.player_dir = "down" if d.y > 0 else "up"
                self.player_moving = True
            else:
                self.player_moving = False
                self._shed_step = 3
                self._shed_t = 0.0
        elif self._shed_step == 3:
            # Раскладываем инструменты на земле
            self.player_moving = False
            if self._shed_t > 0.6:
                for t in self.ground_tools:
                    t["taken"] = False
                # Цель «инструменты» закроется, когда игрок реально подберёт предмет
                # (промежуточный шаг «Возьми инструмент» со стрелкой на него).
                self._set_phase("farm")
                self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def _interact(self) -> None:
        """Enter — подобрать инструмент с земли / действие у объекта."""
        # 0) Сарай: если это текущая цель и инструменты ещё внутри — автопилот
        if self._current_goal() == "tools" and self._tools_in_shed() and self._near_shed_door():
            self._start_shed_autopilot()
            return
        # 1) Инструмент на земле (строго ОДИН предмет в руках за раз)
        gt = self._nearest_ground_tool()
        if gt is not None:
            # Если рука занята — обмениваемся: старое возвращается на землю одним действием.
            if self.held_tool is not None:
                for t in self.ground_tools:
                    if t["id"] == self.held_tool:
                        t["taken"] = False
                        t["charges"] = self.water_charges
                        break
            gt["taken"] = True
            self.held_tool = gt["id"]
            self.water_charges = int(gt.get("charges", 0)) if gt["id"] == "bucket" else 0
            if self.held_tool != "bucket":
                self.water_charges = 0
            self.app.sounds.play_synth("ui_click", volume=0.8)
            # Цель «взять инструменты» закрывается именно ПОДБОРОМ предмета:
            # до этого игрок видел шаг «Возьми инструмент» со стрелкой на предмет.
            if self._current_goal() == "tools":
                self._complete_goal("tools")
            return
        # 2) Тазик с водой — только когда это текущая цель (ведро льётся на 2 грядки)
        basin = basin_rect()
        if self.player_pos.distance_to(pygame.Vector2(basin.centerx, basin.centery)) < 150.0:
            if self._current_goal() == "water" and self.held_tool == "bucket":
                if self.water_charges < 2:
                    self.water_charges = 2
                    self.app.sounds.play_synth("ui_toggle", volume=0.8)
                else:
                    self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            else:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            return
        # 3) Грядки — только когда это текущая цель (берём БЛИЖАЙШУЮ грядку:
        #    у соседних грядок круги взаимодействия перекрываются!)
        best_i, best_d = None, 150.0
        for i, bed in enumerate(bed_rects()):
            d = self.player_pos.distance_to(pygame.Vector2(bed.centerx, bed.centery))
            if d < best_d:
                best_i, best_d = i, d
        if best_i is not None:
            goal = self._current_goal()
            if goal == "beds":
                if self.held_tool in ("shovel", "hoe") and best_i not in self.dug:
                    self.dug.add(best_i)
                    self.growing[best_i] = self.time
                    self.app.sounds.play_synth("ui_click", volume=0.8)
                    if len(self.dug) >= len(bed_rects()):
                        self._complete_goal("beds")
                else:
                    self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            elif goal == "water":
                if self.held_tool == "bucket" and self.water_charges > 0 and best_i in self.dug and best_i not in self.watered:
                    self.watered.add(best_i)
                    self.water_charges -= 1
                    self.app.sounds.play_synth("ui_toggle", volume=0.7)
                    if len(self.watered) >= len(bed_rects()):
                        self._complete_goal("water")
                else:
                    self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            else:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            return
        self.app.sounds.play_synth("ui_error", volume=0.35, cooldown=0.2)

    def _drop_held(self) -> None:
        """G — выложить предмет из руки на землю (перед игроком)."""
        if self.held_tool is None:
            return
        drop_pos = self.player_pos + self.player_aim * 40.0
        for t in self.ground_tools:
            if t["id"] == self.held_tool:
                t["taken"] = False
                t["charges"] = self.water_charges if t["id"] == "bucket" else 0
                t["pos"] = pygame.Vector2(drop_pos)
                break
        self.held_tool = None
        self.water_charges = 0
        self.app.sounds.play_synth("ui_click", volume=0.7)

    def _current_goal(self) -> str | None:
        """Какая цель сейчас активна (выполнять можно только её)."""
        if self.goal_index < len(self.goal_order):
            return self.goal_order[self.goal_index]
        return None

    # Какая подзадача сейчас: куда указывать стрелкой и что писать в подсказке.
    def _current_task(self) -> dict | None:
        """Текущий ШАГ сюжета — «куда идти» и «что делать» одним словарём.

        Цели (`goal_order`) крупные, а между ними есть промежуточные шаги: подобрать
        инструмент, взять ведро, набрать воды в тазике. Раньше стрелка сразу вела к
        грядке/тазику, хотя без инструмента в руках E там только пищит — теперь каждый
        шаг показывается отдельно, стрелкой на конкретный предмет.

        Ключи: `pos` — куда указывать, `label` — подпись у стрелки, `reach` — радиус
        «достаёшь», `step`/`steps` — номер шага внутри цели, `title`/`hint` — текст.
        """
        goal = self._current_goal()
        if goal is None:
            return None
        beds = len(bed_rects())

        if goal == "tools":
            if self._tools_in_shed():
                shed = shed_rect()
                return dict(key="shed", step=1, steps=2, title="Сходи в сарай",
                            hint="Подойди к двери сарая и нажми E — димас сам всё соберёт",
                            pos=pygame.Vector2(shed.centerx, shed.bottom), label="Сарай", reach=260.0)
            gt = self._nearest_free_tool()
            if gt is not None:
                return dict(key="pick", step=2, steps=2, title="Возьми инструмент",
                            hint="Подбери ЛЮБОЙ инструмент с земли (E) — лопату, мотыгу или ведро",
                            pos=pygame.Vector2(gt["pos"]), label=self._tool_name(gt["id"]),
                            reach=float(self.PICK_RADIUS))
            return None

        if goal == "beds":
            if self.held_tool not in ("shovel", "hoe"):
                gt = self._nearest_free_tool(("shovel", "hoe"))
                if gt is not None:
                    return dict(key="pick_tool", step=1, steps=2, title="Возьми лопату или мотыгу",
                                hint="Грядку не вскопать голыми руками: подбери инструмент с земли (E)",
                                pos=pygame.Vector2(gt["pos"]), label=self._tool_name(gt["id"]),
                                reach=float(self.PICK_RADIUS))
            pos = self._nearest_bed_pos([i for i in range(beds) if i not in self.dug])
            return dict(key="dig", step=2, steps=2, title="Вскопай грядки",
                        hint=f"Вскопай все грядки: {len(self.dug)}/{beds} — подойди и нажми E",
                        pos=pos, label="Грядка", reach=150.0)

        if goal == "water":
            if self.held_tool != "bucket":
                bucket = next((t for t in self.ground_tools
                               if t["id"] == "bucket" and not t["taken"]), None)
                return dict(key="pick_bucket", step=1, steps=3, title="Возьми ведро",
                            hint="Подбери ведро с земли (E) — инструмент из руки вернётся на землю",
                            pos=pygame.Vector2(bucket["pos"]) if bucket is not None else None,
                            label="Ведро", reach=float(self.PICK_RADIUS))
            if self.water_charges <= 0:
                basin = basin_rect()
                return dict(key="fill", step=2, steps=3, title="Набери воды в тазике",
                            hint="Подойди к тазику и нажми E — одного ведра хватает на 2 грядки",
                            pos=pygame.Vector2(basin.centerx, basin.centery),
                            label="Тазик", reach=150.0)
            pos = self._nearest_bed_pos([i for i in range(beds)
                                         if i in self.dug and i not in self.watered])
            return dict(key="water", step=3, steps=3, title="Полей грядки",
                        hint=f"Полей грядки: {len(self.watered)}/{beds} — в ведре вода ещё на две",
                        pos=pos, label="Грядка", reach=150.0)

        if goal == "arena":
            if self.held_tool is not None:
                return dict(key="arena", step=1, steps=1, title="Встань на арену",
                            hint="Руки должны быть пусты: положи предмет (G)",
                            pos=pygame.Vector2(self.arena_marker), label="Арена", reach=200.0)
            return dict(key="arena", step=1, steps=1, title="Встань на арену",
                        hint=self.ARENA_GOAL_HINT,
                        pos=pygame.Vector2(self.arena_marker), label="Арена", reach=200.0)
        return None

    def _nearest_bed_pos(self, idxs: list[int]) -> pygame.Vector2 | None:
        """Центр ближайшей грядки из списка (стрелка ведёт к самой удобной)."""
        if not idxs:
            return None
        beds = bed_rects()
        i = min(idxs, key=lambda k: self.player_pos.distance_to(
            pygame.Vector2(beds[k].centerx, beds[k].centery)))
        return pygame.Vector2(beds[i].centerx, beds[i].centery)

    def _complete_goal(self, key: str) -> None:
        """Закрыть цель — только если она сейчас активна."""
        if key != self._current_goal():
            self.app.sounds.play_synth("ui_error", volume=0.35, cooldown=0.2)
            return
        self.done_goals.add(key)
        self.goal_index += 1
        # Следующая цель — «встать на арену»: включаем фазу с жёлтой меткой.
        if self._current_goal() == "arena":
            self._set_phase("arena")

    # ------------------------------------------------------------------ фазы
    def _set_phase(self, phase: str) -> None:
        self.phase = phase
        self.phase_t = 0.0
        # В фазах без свободного управления (разговор с Сергеем, победа, затемнение)
        # игрок стоит: анимация ходьбы не должна тянуться из предыдущей фазы.
        if phase in ("sergey", "win", "black", "shed"):
            self.player_moving = False

    def _walk_sergey_in(self, dt: float) -> None:
        """Сергей идёт снизу ВПЛОТНУЮ к игроку (экран переключён на него)."""
        d = self.player_pos - self.sergey_pos
        dist = d.length()
        if dist > 62.0:                    # встаёт очень близко к игроку
            self.sergey_pos += d.normalize() * 285.0 * dt
            self.sergey_dir = "right" if d.x > 0 else "left"
            if abs(d.y) >= abs(d.x):
                self.sergey_dir = "up" if d.y < 0 else "down"
            self.sergey_moving = True
            # Компаньонки идут позади него:
            back = d.normalize() * -120.0
            perp = pygame.Vector2(-d.y, d.x)
            perp = perp.normalize() if perp.length_squared() > 1e-6 else pygame.Vector2(1, 0)
            for i, cp in enumerate(self.companions):
                tp = self.sergey_pos + back + perp * (-85 if i == 0 else 85)
                cp["pos"] += (tp - cp["pos"]) * min(1.0, 5.0 * dt)
        else:
            self.sergey_moving = False
            self.sergey_arrived = True
            self.sergey_dir = "up" if self.player_pos.y < self.sergey_pos.y else "down"
            self._start_dialogue(SERGEY_ARRIVAL)

    def _start_dialogue(self, script, on_done=None) -> None:
        self.dialogue.start(script, on_complete=on_done or self._on_dialogue_done,
                            allow_choices=any(l.get("is_choice_prompt") for l in script))

    def _on_dialogue_done(self, info: dict) -> None:
        if self.phase == "sergey":
            # Договорились — и сразу БОЙ: после диалога никуда идти не нужно.
            # (Маркер в центре арены остаётся только для повторной попытки после поражения.)
            if self.held_tool is None:
                self._start_fight()
            else:
                self._set_phase("arena2")
        elif self.phase == "win":
            self._set_phase("black")

    def _go_to_forest(self) -> None:
        from game.game.forest_chase import ForestChaseScene
        self.app.set_scene(ForestChaseScene(self.app, on_done=self.on_done))

    # ------------------------------------------------------------------ бой
    def _start_fight(self) -> None:
        """Настоящий бой: тот же BattleScene, что и в основной игре (те же механики и урон),
        только Сергей слаб — 500 HP и исключительно ближний удар."""
        self.app.start_story_fight(self)

    def on_story_fight_return(self, result: str) -> None:
        """Возврат из настоящего боя (StoryFightScene) обратно на участок."""
        # Из боя приходит «залипший» флаг ходьбы (последней в бою была ходьба) —
        # сбрасываем его, чтобы димас вернулся на участок СТОЯ, а не шагающим на месте.
        self.player_moving = False
        self.player_dir = "down"
        if result == "win":
            self._set_phase("win")
            self._start_dialogue(SERGEY_DEFEAT)
        else:
            self._set_phase("arena2")
            self.player_pos.update(0.0, 300.0)
            self.camera.center = pygame.Vector2(self.player_pos)

    # ------------------------------------------------------------------ отрисовка
    def _draw_plot_fence(self, surf: pygame.Surface, *, edges: str = "all") -> None:
        """Железный забор по периметру участка (арена и дом — ВНУТРИ участка)."""
        draw_fence(surf, self.camera, rect=pygame.Rect(int(PLOT_LEFT), int(PLOT_TOP),
                                                       int(PLOT_RIGHT - PLOT_LEFT),
                                                       int(PLOT_BOTTOM - PLOT_TOP)),
                   edges=edges)

    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        cam = self.camera
        cam.setup_surface(surf)
        # Камера обновляется в update() — второй лерп в draw() вёл к «дрожанию».
        # Трава всего участка (та же «запечённая» трава, что и у арены),
        # дорожку кладём под всех актёров (она полупрозрачная!),
        # затем ВЕРХНЯЯ сторона забора (только она — слоем ниже игрока, #11)
        # и ободок арены (без полной запеканки):
        self.plot_ground.draw(surf, cam)
        draw_path(surf, cam)
        # Цветы и трава: сначала луг участка, затем луг арены — оба под актёрами и постройками:
        self._plot_meadow.draw(surf, cam, self.time)
        self.arena.meadow_layer.draw(surf, cam, self.time)
        self._draw_plot_fence(surf, edges="back")
        self.arena.draw_ring(surf, cam)

        # Подсветка только БЛИЖАЙШЕЙ грядки (никогда не двух сразу):
        hilite: set[int] = set()
        cur = self._current_goal()
        if cur == "beds":
            done = self.dug
            remaining = [i for i in range(len(bed_rects())) if i not in done]
        elif cur == "water":
            remaining = [i for i in range(len(bed_rects())) if i in self.dug and i not in self.watered]
        else:
            remaining = []
        if remaining:
            nearest = min(remaining, key=lambda i: self.player_pos.distance_to(
                pygame.Vector2(bed_rects()[i].centerx, bed_rects()[i].centery)))
            _bp = pygame.Vector2(bed_rects()[nearest].centerx, bed_rects()[nearest].centery)
            if self.player_pos.distance_to(_bp) <= 150.0:   # подсветка только если реально достаёшь
                hilite.add(nearest)
        draw_beds(surf, cam, t=self.time, dug=self.dug, highlight=hilite, watered=self.watered)
        self._draw_grow_overlay(surf)
        self._draw_ground_tools(surf)

        # Пропсы арены + актёры (одной y-сортировкой, как в бою):
        self._draw_actors(surf)
        # Ближняя сторона забора и бока — ПОВЕРХ актёров (слоем ниже игрока только верхняя!, #11):
        self._draw_plot_fence(surf, edges="front")
        self._draw_markers(surf)
        self._draw_goals(surf, th, fm)
        # Плашка-подсказка «E — …» — ПОСЛЕ целей: вместе с плашкой поверх панели,
        # иначе длинная строка (обмен) уходила под ЗАДАНИЯ и обрезалась:
        self._draw_prompts(surf, th, fm)
        self._draw_hint_bar(surf, th, fm)
        self._draw_held_chip(surf, th, fm)
        if self.phase == "black":
            self._draw_blackout(surf, fm)
        if self.dialogue.active:
            self.dialogue.draw(surf)
        if self.paused:
            self._draw_pause(surf)

    # ------------------------------------------------------------------ объекты
    def _draw_grow_overlay(self, surf: pygame.Surface) -> None:
        """Помидоры на уже вскопанных грядках (3 стадии роста)."""
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        for i, bed in enumerate(bed_rects()):
            if i not in self.dug:
                continue
            planted = self.growing.get(i)
            if planted is None:
                continue
            age = max(0.0, self.time - planted)
            stage = 0 if age < 2.5 else (1 if age < 5.0 else 2)
            crop = CROPS[i % len(CROPS)]
            img = self.kenney(CROP_TILES[crop][stage], 2)
            if img is None:
                continue
            x, y = self.camera.world_to_screen_xy(bed.x, bed.y)
            w, h = int(bed.w * z), int(bed.h * z)
            iw, ih = int(img.get_width() * z), int(img.get_height() * z)
            for r in range(2):
                for c in range(3):
                    px = x + int((c + 0.5) * w / 3.0 - iw / 2)
                    py = y + int((r + 0.5) * h / 2.0 - ih / 2)
                    surf.blit(pygame.transform.smoothscale(img, (iw, ih)), (px, py))

    def _draw_ground_tools(self, surf: pygame.Surface) -> None:
        """Инструменты, лежащие на траве у сарая (появляются после похода в сарай)."""
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        fm = self.app.fonts
        # Стрелочки ▼ появляются над теми предметами, которые просит ТЕКУЩИЙ ШАГ:
        # «Возьми инструмент» — над всеми, «Возьми ведро» — только над ведром и т.д.
        task = self._current_task()
        pick_ids = {"pick": ("shovel", "hoe", "bucket"),
                    "pick_tool": ("shovel", "hoe"),
                    "pick_bucket": ("bucket",)}.get(task.get("key") if task is not None else "")
        show = pick_ids is not None
        task_pos = task.get("pos") if (show and task is not None) else None
        # Жёлтым светится только САМА цель шага (никогда не два сразу):
        nearest_tool = next((t for t in self.ground_tools
                             if show and task_pos is not None and t["pos"] == task_pos), None)
        for t in self.ground_tools:
            if t["taken"]:
                continue
            spec = next((x for x in TOOLS if x["id"] == t["id"]), None)
            if spec is None:
                continue
            img = self.kenney(spec["tile"], 2)   # 32px — чуть больше ладони игрока
            if img is None:
                continue
            if spec["id"] == "bucket" and t.get("charges", 0) > 0:
                img = self.kenney("bucket_water", 2) or img
            x, y = self.camera.world_to_screen_xy(t["pos"].x, t["pos"].y)
            w, h = int(img.get_width() * z), int(img.get_height() * z)
            if w <= 0 or h <= 0:
                continue
            bob = math.sin(self.time * 3.0 + t["pos"].x * 0.05) * 2.0 * z
            surf.blit(pygame.transform.smoothscale(img, (w, h)), (int(x - w / 2), int(y - h + bob)))
            near = (show and t["id"] in pick_ids
                    and self.player_pos.distance_to(t["pos"]) < self.PICK_RADIUS)
            if near:
                # Подсветка предмета, когда рядом:
                pygame.draw.rect(surf, (255, 232, 96), (int(x - w / 2) - 5, int(y - h) - 5, w + 10, h + 10),
                                 max(1, int(2 * z)), border_radius=4)
            if show and t["id"] in pick_ids:
                # Прыгающая стрелка-подсказка: яркая над предметом текущего шага, бледная — над остальными:
                arrow_y = int(y - h - 14 + math.sin(self.time * 4.0 + t["pos"].y * 0.03) * 3 * z)
                bright = task_pos is not None and t["pos"] == task_pos
                draw_text(surf, fm.current(15, bold=True), "▼", (x, arrow_y),
                          (255, 232, 96) if bright else (255, 244, 180), anchor="midbottom", outline=2)

    # ------------------------------------------------------------------ актёры
    def _draw_actors(self, surf: pygame.Surface) -> None:
        """Пропсы арены + все актёры — одной y-сортировкой (как в бою)."""
        cam = self.camera
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        sw_scr, sh_scr = surf.get_size()
        items: list[tuple[float, str, object]] = []
        # Постройки участка — в ТОЙ ЖЕ y-сортировке (передняя кромка = нижний край):
        # дом/сарай перекрывают всё, что за ними (деревья кольца у ворот), и сами
        # перекрываются всем, что спереди.
        from game.game.house import house_world_rect, shed_rect as _shed_r, basement_rect as _base_r, basin_rect as _basin_r
        items.append((house_world_rect().bottom, "house", None))
        items.append((_base_r().bottom, "basement", None))
        items.append((_shed_r().bottom, "shed", None))
        items.append((_basin_r().bottom, "basin", None))
        # Деревья кольца, внутренние деревья, кусты, ящики, бочки:
        for pr in list(self.arena.props) + list(self._plot_decor):
            if not pr.alive:
                continue
            if getattr(pr, "no_draw", False):
                continue
            sx, sy = cam.world_to_screen_xy(pr.x, pr.y)
            im = pr.surf
            hw = max(pr.radius + 16, im.get_width() // 2 + 12)
            if sx + hw < 0 or sx - hw > sw_scr:
                continue
            if sy + 12 - im.get_height() > sh_scr:
                continue
            # Экранные координаты считаем ОДИН раз и тащим в сортировку: иначе каждый
            # пропс (а тут их тысячи — деревья, кусты, цветы, трава) пересчитывался дважды.
            items.append((pr.y, "prop", (pr, sx, sy)))
        # Игрок (внутри сарая его не видно):
        if not self.player_hidden:
            items.append((self.player_pos.y, "player", None))
        sergey_visible = self.phase in ("sergey", "arena2", "win", "black")  # black: уходит под вуаль уже сильным
        if sergey_visible:
            items.append((self.sergey_pos.y, "sergey", None))
            for i, cp in enumerate(self.companions):
                items.append((cp["pos"].y, "comp", i))
        items.sort(key=lambda t: t[0])
        for _y, tag, obj in items:
            if tag == "house":
                draw_house(surf, cam, smoke_t=self.time, with_path=False)
                continue
            if tag == "basement":
                draw_basement(surf, cam, locked=True)
                continue
            if tag == "shed":
                draw_shed(surf, cam, smoke_t=self.time)
                continue
            if tag == "basin":
                draw_basin(surf, cam, t=self.time)
                continue
            if tag == "prop":
                pr, sx, sy = obj  # type: ignore[misc]
                rx = pr.radius + 10
                ry = max(4, int(rx * 0.4))
                pygame.draw.ellipse(surf, (34, 72, 34),
                                    (int(sx - rx), int(sy + 2 - ry), int(rx * 2), int(ry * 2)))
                r = pr.surf.get_rect(midbottom=(sx, sy + 12))
                surf.blit(pr.surf, r)
            elif tag == "player":
                self._draw_player(surf, cam, z)
            elif tag == "sergey":
                self._draw_sergey(surf, cam, z)
            elif tag == "comp":
                self._draw_companion(surf, cam, z, int(obj))
        # (Снаряды в бою рисует сам BattleScene — его там вызываем напрямую.)

    def _draw_companion(self, surf: pygame.Surface, cam, z: float, i: int) -> None:
        cp = self.companions[i]
        cx, cy = cam.world_to_screen_xy(cp["pos"].x, cp["pos"].y)
        if cp["kind"] == "anya" and self.anya_surf is not None:
            im = pygame.transform.smoothscale(self.anya_surf,
                                              (int(self.anya_surf.get_width() * z),
                                               int(self.anya_surf.get_height() * z)))
            surf.blit(im, (cx - im.get_width() // 2, cy - im.get_height()))
        else:
            im = self.app.assets.famsul_sprite_frame(self.famsul_t + i)
            iw, ih = int(im.get_width() * z), int(im.get_height() * z)
            surf.blit(pygame.transform.smoothscale(im, (iw, ih)), (cx - iw // 2, cy - ih))

    def _sergey_strong_now(self) -> bool:
        """Финальные секунды концовки Дня 1: последняя реплика победного диалога
        (и уходящий в чёрный экран кадр) Сергей уже в СИЛЬНОЙ форме — обычный
        боевой стикер, как в настоящем бою. До этого момента он слабый (weak)."""
        if self.phase == "black":
            return True
        if self.phase != "win":
            return False
        dlg = self.dialogue
        if not dlg.active:
            return False
        script = getattr(dlg, "script", None) or []
        if not script or dlg.line_index < len(script) - 1:
            return False
        return float(getattr(dlg, "visible_chars", 0.0)) >= float(getattr(dlg, "current_full_len", 0) or 0)

    def _draw_sergey(self, surf: pygame.Surface, cam, z: float) -> None:
        sx, sy = cam.world_to_screen_xy(self.sergey_pos.x, self.sergey_pos.y)
        if self._sergey_strong_now():
            # Сильная форма концовки: боевой стикер из assets/sergey (как в бою).
            im0 = strong_sergey_surface(self.app)
            if im0 is not None:
                bob = math.sin(self.time * 5.0) * 1.5 * z
                w = max(1, int(round(im0.get_width() * z)))
                h = max(1, int(round(im0.get_height() * z)))
                im = pygame.transform.smoothscale(im0, (w, h)) if (w, h) != im0.get_size() else im0
                surf.blit(im, (int(round(sx - w / 2)), int(round(sy - h + bob))))
                return
        sprite = self.sergey_sprites.sprite(self.sergey_dir, self.sergey_moving, self.time)
        surf.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height()))

    def _held_item_surface(self, z: float):
        spec = next((x for x in TOOLS if x["id"] == self.held_tool), None)
        if spec is None:
            return None
        tile = spec["tile"]
        if spec["id"] == "bucket" and self.water_charges > 0:
            tile = "bucket_water"
        img = self.kenney(tile, 2)   # 32px — инструмент в руке
        if img is None:
            return None
        return pygame.transform.smoothscale(img, (max(1, int(img.get_width() * z)),
                                                  max(1, int(img.get_height() * z))))

    def _draw_player(self, surf: pygame.Surface, cam, z: float) -> None:
        """димас ботяра + предмет в руке по правилу слоёв:

        смотрит вперёд (вверх) → предмет внутри спрайта, НО ниже игрока (рисуется раньше);
        смотрит вниз           → предмет внутри спрайта, НО выше игрока (рисуется позже);
        смотрит влево          → предмет слева от игрока;
        смотрит вправо         → предмет справа от игрока и отзеркален.
        """
        sprite = self.app.assets.bob_sprite(self.player_dir, self.player_moving, self.time)
        sx, sy = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        spr_x = sx - sprite.get_width() // 2
        spr_y = sy - sprite.get_height()

        if self.phase == "shed" and self._shed_step == 2:
            # Идёт из сарая со всеми инструментами в руках
            surf.blit(sprite, (spr_x, spr_y))
            for k, spec in enumerate(TOOLS):
                img = self.kenney(spec["tile"], 1)   # 16px — по карману
                if img is not None:
                    iw, ih = int(img.get_width() * z), int(img.get_height() * z)
                    surf.blit(pygame.transform.smoothscale(img, (iw, ih)),
                              (sx + int((7 + k * 10) * z), sy - int(38 * z)))
            return

        held = self._held_item_surface(z) if self.held_tool else None
        if held is not None and self.player_dir == "up":
            # Предмет внутри спрайта, но НИЖЕ игрока по слою (рисуется первым):
            iw, ih = held.get_size()
            surf.blit(held, (sx - iw // 2, spr_y + int(sprite.get_height() * 0.52) - ih // 2))
            surf.blit(sprite, (spr_x, spr_y))
            return
        # Сначала игрок:
        surf.blit(sprite, (spr_x, spr_y))
        if held is not None:
            iw, ih = held.get_size()
            if self.player_dir == "down":
                # Предмет внутри спрайта, но ВЫШЕ игрока (накладываем поверх):
                surf.blit(held, (sx - iw // 2, spr_y + int(sprite.get_height() * 0.40) - ih // 2))
            elif self.player_dir == "left":
                surf.blit(held, (spr_x - iw + 6, spr_y + int(sprite.get_height() * 0.38)))
            else:  # right — предмет справа и отзеркален:
                surf.blit(pygame.transform.flip(held, True, False),
                          (spr_x + sprite.get_width() - 6, spr_y + int(sprite.get_height() * 0.38)))

    # ------------------------------------------------------------------ маркеры
    def _draw_markers(self, surf: pygame.Surface) -> None:
        """Маркер ТЕКУЩЕГО ШАГА цели (`_current_task`): в радиусе взаимодействия — жёлтая
        рамка, дальше — маленькая стрелочка ▼ над предметом, если предмет за экраном —
        edge-стрелка. Никаких «всегда на инструменты»: у шага свой предмет."""
        cam = self.camera
        sw, sh = surf.get_size()
        # (pos, подпись|None, радиус, тихий) — «тихий» = над предметом уже есть своя
        # стрелочка ▼ (`_draw_ground_tools`), поэтому большая стрелка/подпись не нужна.
        targets: list[tuple[pygame.Vector2, str | None, float, bool]] = []
        if self.phase == "farm":
            # Стрелка ведёт на ПРЕДМЕТ текущего шага (сарай → инструмент → грядка → ведро → тазик):
            task = self._current_task()
            if task is not None and task.get("pos") is not None:
                quiet = task.get("key") in ("pick", "pick_tool", "pick_bucket")
                targets.append((pygame.Vector2(task["pos"]), task.get("label"),
                                float(task.get("reach", 150.0)), quiet))
        elif self.phase == "arena":
            targets.append((self.arena_marker, "Арена", 200.0, False))
        elif self.phase == "arena2":
            targets.append((self.fight_marker, "Встань сюда", 150.0, False))

        pulse = 0.6 + 0.4 * math.sin(self.time * 5.0)
        for pos, label, reach, quiet in targets:
            sx, sy = cam.world_to_screen_xy(pos.x, pos.y)
            dist = self.player_pos.distance_to(pos)
            in_reach = dist <= reach
            if 0 <= sx < sw and 0 <= sy < sh:
                if in_reach:
                    # Подсветка только если реально достаёшь до цели:
                    r = pygame.Rect(sx - 24, sy - 24, 48, 48)
                    glow = pygame.Surface((r.w + 14, r.h + 14), pygame.SRCALPHA)
                    pygame.draw.rect(glow, (255, 232, 96, int(85 * pulse)), glow.get_rect(), border_radius=10)
                    surf.blit(glow, (r.x - 7, r.y - 7))
                    pygame.draw.rect(surf, (255, 232, 96), r, 3, border_radius=8)
                    if label and not quiet:
                        draw_text(surf, self.app.fonts.current(12, bold=True), label, (sx, sy - 30),
                                  (255, 232, 96), anchor="midbottom")
                elif not quiet:
                    # Далеко — маленькая стрелочка ▼ над целью, без «подсветки»:
                    bob = math.sin(self.time * 4.0) * 4.0
                    draw_text(surf, self.app.fonts.current(17, bold=True), "▼", (sx, sy - 46 + bob),
                              (255, 232, 96), anchor="midbottom", outline=2)
            else:
                cx, cy = sw / 2.0, sh / 2.0
                d = pygame.Vector2(sx - cx, sy - cy)
                if d.length_squared() < 1e-6:
                    continue
                d = d.normalize()
                edge = pygame.Vector2(cx + d.x * (sw / 2.0 - 110), cy + d.y * (sh / 2.0 - 110))
                # Не даём стрелке залезть ВНУТРЬ панели заданий (иначе она там застревает):
                # сначала пробуем опустить стрелку ПОД панель — так она продолжает
                # показывать в сторону цели, а не съезжает вбок на полэкрана.
                if QUEST_PANEL.inflate(16, 16).collidepoint(edge.x, edge.y):
                    below = QUEST_PANEL.bottom + 30
                    if below <= sh - 24:
                        edge.y = below
                    else:
                        edge.x = QUEST_PANEL.left - 24
                ang = math.degrees(math.atan2(-d.y, d.x))
                arrow = pygame.Surface((32, 32), pygame.SRCALPHA)
                pygame.draw.polygon(arrow, (255, 232, 96), [(28, 16), (6, 4), (6, 28)])
                arrow = pygame.transform.rotate(arrow, ang)
                surf.blit(arrow, (int(edge.x - arrow.get_width() / 2), int(edge.y - arrow.get_height() / 2)))
                if label:
                    draw_text(surf, self.app.fonts.current(11, bold=True), label,
                              (int(edge.x), int(edge.y) + 20), (255, 232, 96), anchor="midtop", outline=2)

    # ------------------------------------------------------------------ HUD
    def _draw_goals(self, surf: pygame.Surface, th: dict, fm) -> None:
        """ЗАДАНИЯ: СТРОГО текущая цель, нормальный размер — описание целиком, без «…»."""
        if self.phase not in ("farm", "arena"):
            return
        keys = ("tools", "beds", "water", "arena")
        current = self._current_goal()
        done_n = sum(1 for k in keys if k in self.done_goals)
        panel = pygame.Rect(QUEST_PANEL)
        draw_round_panel(surf, panel, fill=th["panel"], border=th["accent2"], radius=16, width=3, shadow=True)
        pad = 22
        draw_text(surf, fm.current(21, bold=True), "ЗАДАНИЯ", (panel.x + pad, panel.y + 14), th["accent2"])
        draw_text(surf, fm.current(15, bold=True), f"{done_n}/{len(keys)}", (panel.right - pad, panel.y + 16),
                  th["muted"], anchor="topright")
        pygame.draw.line(surf, th["accent2"], (panel.x + pad, panel.y + 50), (panel.right - pad, panel.y + 50), 2)
        if current is not None:
            idx = keys.index(current)
            title, desc = DAY1_GOALS[idx]
            draw_text(surf, fm.current(21, bold=True), f"▶ {title}", (panel.x + pad, panel.y + 64),
                      (255, 232, 96))
            task = self._current_task()
            if task is None:
                draw_text_lines(surf, fm.current(15), desc, (panel.x + pad, panel.y + 102),
                                panel.w - pad * 2, color=th["muted"], line_height=21, max_lines=4)
            else:
                y = panel.y + 102
                if task["steps"] > 1:
                    # Промежуточный шаг цели: «шаг 2/3 · Возьми ведро», под ним — живая подсказка.
                    draw_text(surf, fm.current(17, bold=True),
                              f"шаг {task['step']}/{task['steps']} · {task['title']}",
                              (panel.x + pad, y), (255, 232, 96))
                    y += 28
                draw_text_lines(surf, fm.current(14), str(task["hint"]), (panel.x + pad, y),
                                panel.w - pad * 2, color=th["muted"], line_height=19, max_lines=4)
        else:
            draw_text(surf, fm.current(19, bold=True), "Все дела сделаны ✓", (panel.x + pad, panel.y + 76),
                      (120, 220, 140))

    # ------------------------------------------------------------------ подсказки
    def _prompt_panel(self, surf: pygame.Surface, sx: int, sy: int, text: str,
                      accent=(255, 232, 96)) -> None:
        """Плавающая плашка с подсказкой (над объектом), не выходит за экран."""
        fm = self.app.fonts
        img = fm.current(15, bold=True).render(text, True, accent)
        pad_x, pad_y = 14, 8
        w, h = img.get_width() + pad_x * 2, img.get_height() + pad_y * 2
        x = max(8, min(surf.get_width() - w - 8, int(sx - w / 2)))
        y = max(8, min(surf.get_height() - h - 8, int(sy - h / 2)))
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (16, 20, 34, 224), panel.get_rect(), border_radius=10)
        pygame.draw.rect(panel, accent, panel.get_rect(), 2, border_radius=10)
        panel.blit(img, (pad_x, pad_y))
        surf.blit(panel, (x, y))

    def _prompt_state(self):
        """Что сейчас можно сделать (E) напротив того, что рядом."""
        if self.phase != "farm":
            return None
        # Предмет на земле в радиусе подбора — важнее всего:
        gt = self._nearest_ground_tool()
        if gt is not None:
            spec = next((x for x in TOOLS if x["id"] == gt["id"]), None)
            if spec is not None:
                # Название предмета ОСТАВЛЯЕМ в плашке «E — …» — убрана только надпись над предметом:
                if self.held_tool:
                    old = next((x for x in TOOLS if x["id"] == self.held_tool), None)
                    old_name = old["name"] if old else "?"
                    return (gt["pos"].x, gt["pos"].y, f"E — обменять: отдать «{old_name}», взять «{spec['name']}»")
                return (gt["pos"].x, gt["pos"].y, f"E — взять «{spec['name']}»")
        goal = self._current_goal()
        if goal == "tools" and self._tools_in_shed() and self._near_shed_door():
            shed = shed_rect()
            return (shed.centerx, shed.y, "E — войти в сарай")
        if goal == "water":
            basin = basin_rect()
            bp = pygame.Vector2(basin.centerx, basin.centery)
            if self.player_pos.distance_to(bp) < 150.0:
                if self.held_tool == "bucket":
                    if self.water_charges < 2:
                        return (basin.centerx, basin.y, "E — набрать воды в ведро (на 2 грядки)")
                    return (basin.centerx, basin.y, "В ведре уже полная вода")
                return (basin.centerx, basin.y, "Нужно ведро в руках")
            for i, bed in enumerate(bed_rects()):
                if i not in self.dug or i in self.watered:
                    continue
                bp = pygame.Vector2(bed.centerx, bed.centery)
                if self.player_pos.distance_to(bp) < 150.0:
                    if self.held_tool == "bucket":
                        if self.water_charges > 0:
                            return (bed.centerx, bed.y, "E — полить грядку")
                        return (bed.centerx, bed.y, "В ведре пусто — сходи к тазику")
                    return (bed.centerx, bed.y, "Нужно ведро с водой в руках")
        if goal == "beds":
            for i, bed in enumerate(bed_rects()):
                if i in self.dug:
                    continue
                bp = pygame.Vector2(bed.centerx, bed.centery)
                if self.player_pos.distance_to(bp) < 150.0:
                    if self.held_tool in ("shovel", "hoe"):
                        return (bed.centerx, bed.y, "E — вскопать грядку")
                    return (bed.centerx, bed.y, "Нужна лопата или мотыга в руках")
        return None

    def _draw_prompts(self, surf: pygame.Surface, th: dict, fm) -> None:
        st = self._prompt_state()
        if st is None:
            return
        wx, wy, text = st
        sx, sy = self.camera.world_to_screen_xy(wx, wy)
        # Плашка парит ВЫШЕ предмета и его подсветки — не закрывает сам предмет:
        self._prompt_panel(surf, sx, sy - 128, text)

    def _hint_bar_text(self) -> str | None:
        """Текст нижней строки-подсказки (вынесен отдельно — его проверяют тесты)."""
        if self.phase == "farm":
            # Подсказка нижней строки = подсказка ТЕКУЩЕГО ШАГА (та же, что в панели заданий):
            task = self._current_task()
            return str(task["hint"]) if task is not None else None
        if self.phase == "arena":
            return "Руки должны быть пусты: положи предмет (G)" if self.held_tool else self.ARENA_GOAL_HINT
        if self.phase == "arena2":
            return "Встань на жёлтый маркер в центре арены"
        return None

    def _draw_hint_bar(self, surf: pygame.Surface, th: dict, fm) -> None:
        """Нижняя строка-подсказка: что делать сейчас по сюжету."""
        text = self._hint_bar_text()
        if not text:
            return
        img = fm.current(14).render(text, True, (232, 238, 252))
        pad_x, pad_y = 16, 8
        w, h = img.get_width() + pad_x * 2, img.get_height() + pad_y * 2
        sw, sh = surf.get_size()
        x, y = (sw - w) // 2, sh - h - 22
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (16, 20, 34, 190), panel.get_rect(), border_radius=10)
        pygame.draw.rect(panel, (90, 100, 130), panel.get_rect(), 1, border_radius=10)
        panel.blit(img, (pad_x, pad_y))
        surf.blit(panel, (x, y))

    def _draw_held_chip(self, surf: pygame.Surface, th: dict, fm) -> None:
        """Слева внизу: пусто ли в руках сейчас (один предмет за раз)."""
        if self.phase in ("black", "shed"):
            return
        spec = next((x for x in TOOLS if x["id"] == self.held_tool), None) if self.held_tool else None
        if spec is not None:
            text = f"В руке: {spec['name']}"
            if spec["id"] == "bucket":
                tile_key = "bucket_water" if self.water_charges > 0 else spec["tile"]
                if self.water_charges > 0:
                    text = f"В руке: Ведро ({self.water_charges})"
            else:
                tile_key = spec["tile"]
            accent = (255, 232, 96)
        else:
            text = "Руки пусты"
            tile_key = None
            accent = (200, 208, 224)
        img = fm.current(14, bold=True).render(text, True, accent)
        icon = self.kenney(tile_key, 1) if tile_key else None
        icon_w = (icon.get_width() + 8) if icon else 0
        pad_x, pad_y = 12, 8
        w, h = img.get_width() + pad_x * 2 + icon_w, max(img.get_height(), 16) + pad_y * 2
        sh = surf.get_height()
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (16, 20, 34, 205), panel.get_rect(), border_radius=10)
        pygame.draw.rect(panel, (90, 100, 130), panel.get_rect(), 1, border_radius=10)
        tx = pad_x
        if icon is not None:
            panel.blit(icon, (pad_x, (h - icon.get_height()) // 2))
            tx += icon_w
        panel.blit(img, (tx, (h - img.get_height()) // 2))
        surf.blit(panel, (16, sh - h - 22))

    def _draw_blackout(self, surf: pygame.Surface, fm) -> None:
        a = min(1.0, self.black_t / 0.9)
        veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, int(255 * a)))
        surf.blit(veil, (0, 0))
        if self.black_t > 0.9:
            f = fm.current(34, bold=True)
            alpha = int(255 * min(1.0, (self.black_t - 0.9) / 0.5))
            img = f.render("прошёл час", True, (255, 255, 255))
            img.set_alpha(alpha)
            surf.blit(img, (surf.get_width() // 2 - img.get_width() // 2, surf.get_height() // 2 - 20))
