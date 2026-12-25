# -*- coding: utf-8 -*-
"""День 1 «Дача димаса ботяры» — сюжетная сценка в 2D top-down.

Никаких «визуальных новелл»: игрок сразу в игре, тем же движком, что и бой.

Порядок фаз:

  farm     — участок: инструменты внутри сарая (E у двери — димас сам сходит
             за ними), грядки справа от арены, тазик с водой (только с ведром)
  sergey   — игрок встал на арену → Сергей плавно приходит снизу с Аней
             и Фам Суль, идёт диалог
  arena2   — цель: встать в центр арены
  fight    — бой со слабым Сергеем (только ближний удар, 500 HP)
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
from game.game.arena import ArenaWorld, PlotGround
from game.game.dialogue_system import DialogueController
from game.game.house import (basin_rect, bed_rects, draw_basement, draw_basin, draw_beds,
                             draw_fence, draw_house, draw_shed, shed_rect)
from game.game.story_sprites import WeakSergeySprites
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
    "grow0": 40,         # помидор: стадия 1
    "grow1": 41,         # помидор: стадия 2
    "grow2": 42,         # помидор: стадия 3
}

TOOLS = (
    dict(id="shovel", name="Лопата", tile="shovel", hint="Вскапывает грядку"),
    dict(id="hoe", name="Мотыга", tile="hoe", hint="Рыхлит грядку"),
    dict(id="bucket", name="Ведро", tile="bucket_empty", hint="Набирает воду в тазике"),
)

# Площадь участка (забор по периметру — арена и дом внутри участка!)
PLOT_LEFT = -2000.0
PLOT_RIGHT = 2000.0
PLOT_TOP = -2000.0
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
        self.growing: dict[int, float] = {}          # грядка -> время посадки
        self.has_water = False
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
        self.black_t = 0.0
        self.done_goals: set[str] = set()
        self._kenney: dict[str, pygame.Surface] = {}
        self._kenney_scaled: dict[tuple[str, int], pygame.Surface] = {}
        # Вся трава участка — той же «запечённой» травой, что и арена:
        self.plot_ground = PlotGround(app.assets, pygame.Rect(int(PLOT_LEFT), int(PLOT_TOP),
                                                              int(PLOT_RIGHT - PLOT_LEFT),
                                                              int(PLOT_BOTTOM - PLOT_TOP)))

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
            dict(id="shovel", pos=pygame.Vector2(gx, gy), taken=True),
            dict(id="hoe", pos=pygame.Vector2(gx + 110, gy + 40), taken=True),
            dict(id="bucket", pos=pygame.Vector2(gx + 220, gy - 30), taken=True),
        ]
        self.held_tool: str | None = None

        # --- цели ---
        self.arena_marker = pygame.Vector2(0.0, -260.0)
        self.fight_marker = pygame.Vector2(0.0, 0.0)

        # --- бой ---
        self.fight_hp = 500.0
        self.fight_max_hp = 500.0
        self.player_hp = 140.0
        self.player_max_hp = 140.0
        self.shots: list[dict] = []
        self.shot_cd = 0.0
        self.sergey_hit_cd = 0.0
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self.invuln = 0.0
        self.hit_flash = 0.0
        self._hurt_cooldown = 0.0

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
        return b

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.phase_t += dt
        if self.dialogue.active:
            self.dialogue.update(dt, inp)
            return

        if self.phase == "black":
            self.black_t += dt
            if self.black_t > 1.8:
                self._go_to_forest()
            return

        if self.phase == "fight":
            self._update_fight(dt, inp)
            return

        if self.phase == "shed":
            self._update_shed(dt)
            self.camera.center += (self.player_pos - self.camera.center) * min(1.0, 7.0 * dt)
            return

        b = self._bindings()
        if inp.action_pressed(b, "interact"):
            self._interact()

        # Движение:
        mv = inp.movement_vector(b)
        self.player_moving = mv.length_squared() > 0.01
        if self.player_moving:
            self.player_pos += mv.normalize() * self.PLAYER_SPEED * dt
        self._keep_inside_plot()
        self._collide()

        # Поворот к курсору:
        wx, wy = self.camera.screen_to_world_xy(*inp.mouse_pos)
        aim = pygame.Vector2(wx - self.player_pos.x, wy - (self.player_pos.y - 28.0))
        if aim.length_squared() > 25.0:
            self.player_aim = aim.normalize()
        if abs(self.player_aim.x) > abs(self.player_aim.y) * 1.15:
            self.player_dir = "right" if self.player_aim.x > 0 else "left"
        else:
            self.player_dir = "down" if self.player_aim.y > 0 else "up"

        # Камера: во время выхода Сергея — между игроком и ним, иначе за игроком.
        if self.phase == "sergey" and self.sergey_moving:
            cam_target = (self.player_pos + self.sergey_pos) * 0.5
        else:
            cam_target = self.player_pos
        self.camera.center += (cam_target - self.camera.center) * min(1.0, 7.0 * dt)

        # Переходы фаз:
        if self.phase == "arena" and self.player_pos.distance_to(self.arena_marker) < 110.0:
            self._complete_goal("arena")
            self._set_phase("sergey")
            self.sergey_pos.update(0.0, ARENA_RADIUS + 120.0)
            self.sergey_moving = True
        elif self.phase == "arena2" and self.player_pos.distance_to(self.fight_marker) < 110.0:
            self._start_fight()
        elif self.phase == "sergey" and self.sergey_moving:
            self._walk_sergey_in(dt)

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
        # Дом / сарай / подвал — прямоугольники
        from game.game.house import basement_rect, house_world_rect
        for rect in (house_world_rect(), shed_rect(), basement_rect()):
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
    def _nearest_ground_tool(self) -> dict | None:
        best, bd = None, self.PICK_RADIUS
        for t in self.ground_tools:
            if t["taken"]:
                continue
            d = self.player_pos.distance_to(t["pos"])
            if d < bd:
                best, bd = t, d
        return best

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
                self._complete_goal("tools")
                self._set_phase("farm")
                self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def _interact(self) -> None:
        """Enter — подобрать инструмент с земли / действие у объекта."""
        # 0) Сарай: если это текущая цель — автопилот
        if self._current_goal() == "tools" and self._near_shed_door():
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
                        break
            gt["taken"] = True
            self.held_tool = gt["id"]
            self.app.sounds.play_synth("ui_click", volume=0.8)
            return
        # 2) Тазик с водой — только когда это текущая цель
        basin = basin_rect()
        if self.player_pos.distance_to(pygame.Vector2(basin.centerx, basin.centery)) < 150.0:
            if self._current_goal() == "water" and self.held_tool == "bucket" and not self.has_water:
                self.has_water = True
                self._complete_goal("water")
                self.app.sounds.play_synth("ui_toggle", volume=0.8)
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
            if (self._current_goal() == "beds" and self.held_tool in ("shovel", "hoe")
                    and best_i not in self.dug):
                self.dug.add(best_i)
                self.growing[best_i] = self.time
                self.app.sounds.play_synth("ui_click", volume=0.8)
                if len(self.dug) >= len(bed_rects()):
                    self._complete_goal("beds")
            else:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            return
        self.app.sounds.play_synth("ui_error", volume=0.35, cooldown=0.2)

    def _current_goal(self) -> str | None:
        """Какая цель сейчас активна (выполнять можно только её)."""
        if self.goal_index < len(self.goal_order):
            return self.goal_order[self.goal_index]
        return None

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

    def _walk_sergey_in(self, dt: float) -> None:
        """Сергей плавно идёт снизу вверх, к центру арены."""
        target = pygame.Vector2(0.0, 260.0)
        d = target - self.sergey_pos
        if d.length() > 20.0:
            self.sergey_pos += d.normalize() * 260.0 * dt
            self.sergey_dir = "up"
            self.sergey_moving = True
            for i, cp in enumerate(self.companions):
                tp = self.sergey_pos + pygame.Vector2(-120 if i == 0 else 120, 110)
                cp["pos"] += (tp - cp["pos"]) * min(1.0, 5.0 * dt)
        else:
            self.sergey_moving = False
            self.sergey_arrived = True
            self._start_dialogue(SERGEY_ARRIVAL)

    def _start_dialogue(self, script, on_done=None) -> None:
        self.dialogue.start(script, on_complete=on_done or self._on_dialogue_done,
                            allow_choices=any(l.get("is_choice_prompt") for l in script))

    def _on_dialogue_done(self, info: dict) -> None:
        if self.phase == "sergey":
            self._set_phase("arena2")
        elif self.phase == "win":
            self._set_phase("black")

    def _go_to_forest(self) -> None:
        from game.game.forest_chase import ForestChaseScene
        self.app.set_scene(ForestChaseScene(self.app, on_done=self.on_done))

    # ------------------------------------------------------------------ бой
    def _start_fight(self) -> None:
        self._set_phase("fight")
        self.app.music.start_story_fight_music()
        self.fight_hp = self.fight_max_hp
        self.player_hp = self.player_max_hp
        self.shots.clear()
        self.shot_cd = 0.0
        self.sergey_hit_cd = 0.0
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self.invuln = 0.0
        self.player_pos.update(0.0, 300.0)
        self.sergey_pos.update(0.0, -300.0)

    def _update_fight(self, dt: float, inp) -> None:
        self.shot_cd = max(0.0, self.shot_cd - dt)
        self.sergey_hit_cd = max(0.0, self.sergey_hit_cd - dt)
        self.dash_cd = max(0.0, self.dash_cd - dt)
        self.invuln = max(0.0, self.invuln - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)

        b = self._bindings()
        mv = inp.movement_vector(b)
        self.player_moving = mv.length_squared() > 0.01
        if inp.action_pressed(b, "dash") and self.dash_cd <= 0:
            self.dash_timer = 0.16
            self.dash_cd = 1.0
            self.invuln = max(self.invuln, 0.25)
            self.app.sounds.play_synth("dash", volume=0.8)
        if self.dash_timer > 0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            d = mv.normalize() if mv.length_squared() > 0.01 else pygame.Vector2(0, -1)
            self.player_pos += d * 900.0 * dt
        elif self.player_moving:
            self.player_pos += mv.normalize() * self.PLAYER_SPEED * 1.1 * dt
        self._keep_inside_plot()

        # Поворот к курсору и стрельба:
        wx, wy = self.camera.screen_to_world_xy(*inp.mouse_pos)
        aim = pygame.Vector2(wx - self.player_pos.x, wy - (self.player_pos.y - 28.0))
        if aim.length_squared() > 25.0:
            self.player_aim = aim.normalize()
        if abs(self.player_aim.x) > abs(self.player_aim.y) * 1.15:
            self.player_dir = "right" if self.player_aim.x > 0 else "left"
        else:
            self.player_dir = "down" if self.player_aim.y > 0 else "up"

        if inp.action_pressed(b, "attack") and self.shot_cd <= 0:
            self.shot_cd = 0.16
            self.shots.append({"pos": self.player_pos + pygame.Vector2(0, -28.0) + self.player_aim * 22.0,
                               "vel": self.player_aim * 1150.0, "life": 1.1})
            self.app.sounds.play_synth("shoot", volume=0.5)

        for sh in list(self.shots):
            sh["pos"] += sh["vel"] * dt
            sh["life"] -= dt
            if sh["life"] <= 0:
                self.shots.remove(sh)
                continue
            if sh["pos"].distance_to(self.sergey_pos + pygame.Vector2(0, -30.0)) < 44.0:
                self.shots.remove(sh)
                self.fight_hp -= 12.0
                self.hit_flash = 0.12
                self.app.sounds.play_synth("hit", volume=0.5)
                if self.fight_hp <= 0:
                    self._win_fight()
                    return

        # Сергей: только ближний удар.
        to_p = self.player_pos - self.sergey_pos
        dist = to_p.length()
        if dist > 1.0:
            self.sergey_dir = "right" if to_p.x > 0 else "left"
            if dist > 70.0:
                self.sergey_pos += to_p.normalize() * 190.0 * dt
                self.sergey_moving = True
            else:
                self.sergey_moving = False
                if self.sergey_hit_cd <= 0 and self.invuln <= 0:
                    self.sergey_hit_cd = 1.05
                    self.player_hp -= 14.0
                    self.hit_flash = 0.18
                    self.app.sounds.play_synth("hurt", volume=0.6)
                    if self.player_hp <= 0:
                        self._start_fight()
                        return
        else:
            self.sergey_moving = False

        # Компаньоны прячутся за Сергеем.
        for i, cp in enumerate(self.companions):
            tp = self.sergey_pos + pygame.Vector2(-110 if i == 0 else 110, 120)
            cp["pos"] += (tp - cp["pos"]) * min(1.0, 6.0 * dt)

        self.camera.center += (self.player_pos - self.camera.center) * min(1.0, 8.0 * dt)

    def _win_fight(self) -> None:
        self._set_phase("win")
        self._start_dialogue(SERGEY_DEFEAT)

    # ------------------------------------------------------------------ отрисовка
    def _draw_plot_fence(self, surf: pygame.Surface) -> None:
        """Железный забор по периметру участка (арена и дом — ВНУТРИ участка)."""
        draw_fence(surf, self.camera, rect=pygame.Rect(int(PLOT_LEFT), int(PLOT_TOP),
                                                       int(PLOT_RIGHT - PLOT_LEFT),
                                                       int(PLOT_BOTTOM - PLOT_TOP)))

    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        cam = self.camera
        cam.setup_surface(surf)
        if self.phase != "fight":
            cam.center += (self.player_pos - cam.center) * 0.12
        # Трава всего участка (та же «запечённая» трава, что и у арены),
        # затем каменный ободок арены поверх неё:
        self.plot_ground.draw(surf, cam)
        self._draw_plot_fence(surf)
        self.arena.draw_ground(surf, cam, clear=False)

        # Постройки участка:
        draw_house(surf, cam, smoke_t=self.time)
        draw_basement(surf, cam, locked=True)
        draw_shed(surf, cam, smoke_t=self.time)
        draw_basin(surf, cam, t=self.time)
        undone = {i for i in range(len(bed_rects())) if i not in self.dug} \
            if self._current_goal() == "beds" else set()
        draw_beds(surf, cam, t=self.time, dug=self.dug, highlight=undone)
        self._draw_grow_overlay(surf)
        self._draw_ground_tools(surf)

        # Пропсы арены + актёры (одной y-сортировкой, как в бою):
        self._draw_actors(surf)
        self._draw_markers(surf)
        self._draw_prompts(surf, th, fm)
        self._draw_goals(surf, th, fm)
        self._draw_hint_bar(surf, th, fm)
        self._draw_held_chip(surf, th, fm)
        if self.phase == "fight":
            self._draw_fight_hud(surf, th, fm)
        if self.phase == "black":
            self._draw_blackout(surf, fm)
        if self.dialogue.active:
            self.dialogue.draw(surf)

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
            img = self.kenney(f"grow{stage}", 2)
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
        for t in self.ground_tools:
            if t["taken"]:
                continue
            spec = next((x for x in TOOLS if x["id"] == t["id"]), None)
            if spec is None:
                continue
            img = self.kenney(spec["tile"], 2)   # 32px — чуть больше ладони игрока
            if img is None:
                continue
            x, y = self.camera.world_to_screen_xy(t["pos"].x, t["pos"].y)
            w, h = int(img.get_width() * z), int(img.get_height() * z)
            if w <= 0 or h <= 0:
                continue
            bob = math.sin(self.time * 3.0 + t["pos"].x * 0.05) * 2.0 * z
            surf.blit(pygame.transform.smoothscale(img, (w, h)), (int(x - w / 2), int(y - h + bob)))
            near = self.player_pos.distance_to(t["pos"]) < self.PICK_RADIUS
            if near:
                # Подсветка предмета, когда рядом:
                pygame.draw.rect(surf, (255, 232, 96), (int(x - w / 2) - 5, int(y - h) - 5, w + 10, h + 10),
                                 max(1, int(2 * z)), border_radius=4)
            # Прыгающая стрелка-подсказка над каждым лежащим предметом:
            arrow_y = int(y - h - 14 + math.sin(self.time * 4.0 + t["pos"].y * 0.03) * 3 * z)
            draw_text(surf, fm.current(15, bold=True), "▼", (x, arrow_y),
                      (255, 232, 96) if near else (255, 244, 180), anchor="midbottom", outline=2)

    # ------------------------------------------------------------------ актёры
    def _draw_actors(self, surf: pygame.Surface) -> None:
        """Пропсы арены + все актёры — одной y-сортировкой (как в бою)."""
        cam = self.camera
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        sw_scr, sh_scr = surf.get_size()
        items: list[tuple[float, str, object]] = []
        # Деревья кольца, внутренние деревья, кусты, ящики, бочки:
        for pr in self.arena.props:
            if not pr.alive:
                continue
            sx, sy = cam.world_to_screen_xy(pr.x, pr.y)
            im = pr.surf
            hw = max(pr.radius + 16, im.get_width() // 2 + 12)
            if sx + hw < 0 or sx - hw > sw_scr:
                continue
            if sy + 12 - im.get_height() > sh_scr:
                continue
            items.append((pr.y, "prop", pr))
        # Игрок (внутри сарая его не видно):
        if not self.player_hidden:
            items.append((self.player_pos.y, "player", None))
        sergey_visible = self.phase in ("sergey", "arena2", "fight", "win")
        if sergey_visible:
            items.append((self.sergey_pos.y, "sergey", None))
            for i, cp in enumerate(self.companions):
                items.append((cp["pos"].y, "comp", i))
        items.sort(key=lambda t: t[0])
        for _y, tag, obj in items:
            if tag == "prop":
                pr = obj  # type: ignore[assignment]
                sx, sy = cam.world_to_screen_xy(pr.x, pr.y)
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
        # Снаряды — поверх всех:
        if self.phase == "fight":
            for sh in self.shots:
                px, py = cam.world_to_screen_xy(sh["pos"].x, sh["pos"].y)
                r = max(3, int(6 * z))
                pygame.draw.circle(surf, (150, 220, 255), (px, py), r)
                pygame.draw.circle(surf, (230, 250, 255), (px, py), max(1, r - 2))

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

    def _draw_sergey(self, surf: pygame.Surface, cam, z: float) -> None:
        sprite = self.sergey_sprites.sprite(self.sergey_dir, self.sergey_moving, self.time)
        sx, sy = cam.world_to_screen_xy(self.sergey_pos.x, self.sergey_pos.y)
        surf.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height()))

    def _draw_player(self, surf: pygame.Surface, cam, z: float) -> None:
        """димас ботяра + инструмент в руке (или все три, когда идёт из сарая)."""
        sprite = self.app.assets.bob_sprite(self.player_dir, self.player_moving, self.time)
        sx, sy = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        surf.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height()))
        if self.phase == "shed" and self._shed_step == 2:
            # Идёт из сарая со всеми инструментами в руках
            for k, spec in enumerate(TOOLS):
                img = self.kenney(spec["tile"], 1)   # 16px — по карману
                if img is not None:
                    iw, ih = int(img.get_width() * z), int(img.get_height() * z)
                    surf.blit(pygame.transform.smoothscale(img, (iw, ih)),
                              (sx + int((7 + k * 10) * z), sy - int(38 * z)))
            return
        if self.held_tool:
            spec = next((x for x in TOOLS if x["id"] == self.held_tool), None)
            if spec:
                tile = spec["tile"]
                if spec["id"] == "bucket" and self.has_water:
                    tile = "bucket_water"
                img = self.kenney(tile, 2)   # 32px — инструмент в руке
                if img is not None:
                    iw, ih = int(img.get_width() * z), int(img.get_height() * z)
                    surf.blit(pygame.transform.smoothscale(img, (iw, ih)),
                              (sx + int(13 * z), sy - int(38 * z)))

    # ------------------------------------------------------------------ маркеры
    def _draw_markers(self, surf: pygame.Surface) -> None:
        cam = self.camera
        sw, sh = surf.get_size()
        targets: list[tuple[pygame.Vector2, str]] = []
        if self.phase == "farm":
            goal = self._current_goal()
            if any(not t["taken"] for t in self.ground_tools):
                text = "Подбери инструменты: подойди к предмету и нажми E"
            elif goal == "tools":
                shed = shed_rect()
                targets.append((pygame.Vector2(shed.centerx, shed.bottom), "Сарай"))
            elif goal == "beds":
                # Метка на ближайшей невспаханной грядке (иначе их четыре — шумно):
                remaining = [i for i in range(len(bed_rects())) if i not in self.dug]
                if remaining:
                    best = min(remaining, key=lambda i: self.player_pos.distance_to(
                        pygame.Vector2(bed_rects()[i].centerx, bed_rects()[i].centery)))
                    bed = bed_rects()[best]
                    targets.append((pygame.Vector2(bed.centerx, bed.centery), "Грядка"))
            elif goal == "water":
                basin = basin_rect()
                targets.append((pygame.Vector2(basin.centerx, basin.centery), "Тазик"))
        elif self.phase == "arena":
            targets.append((self.arena_marker, "Арена"))
        elif self.phase == "arena2":
            targets.append((self.fight_marker, "Встань сюда"))

        pulse = 0.6 + 0.4 * math.sin(self.time * 5.0)
        for pos, label in targets:
            sx, sy = cam.world_to_screen_xy(pos.x, pos.y)
            if 0 <= sx < sw and 0 <= sy < sh:
                r = pygame.Rect(sx - 24, sy - 24, 48, 48)
                glow = pygame.Surface((r.w + 14, r.h + 14), pygame.SRCALPHA)
                pygame.draw.rect(glow, (255, 232, 96, int(85 * pulse)), glow.get_rect(), border_radius=10)
                surf.blit(glow, (r.x - 7, r.y - 7))
                pygame.draw.rect(surf, (255, 232, 96), r, 3, border_radius=8)
                draw_text(surf, self.app.fonts.current(12, bold=True), label, (sx, sy - 30),
                          (255, 232, 96), anchor="midbottom")
            else:
                cx, cy = sw / 2.0, sh / 2.0
                d = pygame.Vector2(sx - cx, sy - cy)
                if d.length_squared() < 1e-6:
                    continue
                d = d.normalize()
                edge = pygame.Vector2(cx + d.x * (sw / 2.0 - 60), cy + d.y * (sh / 2.0 - 60))
                ang = math.degrees(math.atan2(-d.y, d.x))
                arrow = pygame.Surface((32, 32), pygame.SRCALPHA)
                pygame.draw.polygon(arrow, (255, 232, 96), [(28, 16), (6, 4), (6, 28)])
                arrow = pygame.transform.rotate(arrow, ang)
                surf.blit(arrow, (int(edge.x - arrow.get_width() / 2), int(edge.y - arrow.get_height() / 2)))

    # ------------------------------------------------------------------ HUD
    def _draw_goals(self, surf: pygame.Surface, th: dict, fm) -> None:
        """ЗАДАНИЯ: только текущая цель (цели открываются строго по очереди)."""
        if self.phase not in ("farm", "arena"):
            return
        keys = ("tools", "beds", "water", "arena")
        current = self._current_goal()
        done_n = sum(1 for k in keys if k in self.done_goals)
        panel = pygame.Rect(982, 130, 282, 158)
        draw_round_panel(surf, panel, fill=th["panel"], border=th["accent2"], radius=16, width=3, shadow=True)
        draw_text(surf, fm.current(14, bold=True), "ЗАДАНИЯ", (1000, 144), th["accent2"])
        draw_text(surf, fm.current(12, bold=True), f"{done_n}/{len(keys)}", (panel.right - 16, 146),
                  th["muted"], anchor="topright")
        pygame.draw.line(surf, th["accent2"], (1000, 168), (panel.right - 16, 168), 1)
        if current is not None:
            idx = keys.index(current)
            title, desc = DAY1_GOALS[idx]
            draw_text(surf, fm.current(17, bold=True), f"▶ {title}", (1000, 180), (255, 232, 96))
            draw_text_lines(surf, fm.current(12), desc, (1014, 208), 236,
                            color=th["muted"], line_height=17, max_lines=2)
            draw_text(surf, fm.current(11), "Следующее — после этого",
                      (1000, panel.bottom - 4), (110, 118, 136), anchor="bottomleft")
        else:
            draw_text(surf, fm.current(16, bold=True), "Все дела сделаны ✓", (1000, 186), (120, 220, 140))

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
                if self.held_tool:
                    old = next((x for x in TOOLS if x["id"] == self.held_tool), None)
                    old_name = old["name"] if old else "?"
                    return (gt["pos"].x, gt["pos"].y, f"E — обменять: отдать «{old_name}», взять «{spec['name']}»")
                return (gt["pos"].x, gt["pos"].y, f"E — взять «{spec['name']}»")
        goal = self._current_goal()
        if goal == "tools" and self._near_shed_door():
            shed = shed_rect()
            return (shed.centerx, shed.y, "E — войти в сарай")
        if goal == "water":
            basin = basin_rect()
            bp = pygame.Vector2(basin.centerx, basin.centery)
            if self.player_pos.distance_to(bp) < 150.0:
                if self.held_tool == "bucket":
                    if not self.has_water:
                        return (basin.centerx, basin.y, "E — набрать воды в ведро")
                else:
                    return (basin.centerx, basin.y, "Нужно ведро в руках")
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
        self._prompt_panel(surf, sx, sy - 26, text)

    def _draw_hint_bar(self, surf: pygame.Surface, th: dict, fm) -> None:
        """Нижняя строка-подсказка: что делать сейчас по сюжету."""
        text = None
        if self.phase == "farm":
            goal = self._current_goal()
            if goal == "tools":
                text = "Подойди к двери сарая и нажми E — димас сам всё соберёт"
            elif goal == "beds":
                text = "Вскопай грядки справа от арены: лопата/мотыга + E у грядки"
            elif goal == "water":
                text = "Возьми ведро (E у инструментов) и набери воды в тазике у сарая"
            elif goal == "arena":
                text = "Подойди на арену — жёлтый маркер"
        elif self.phase == "arena":
            text = "Подойди на арену — жёлтый маркер"
        elif self.phase == "arena2":
            text = "Встань на жёлтый маркер в центре арены"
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
        if self.phase != "farm":
            return
        spec = next((x for x in TOOLS if x["id"] == self.held_tool), None) if self.held_tool else None
        if spec is not None:
            text = f"В руке: {spec['name']}"
            tile_key = "bucket_water" if (spec["id"] == "bucket" and self.has_water) else spec["tile"]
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

    def _draw_fight_hud(self, surf: pygame.Surface, th: dict, fm) -> None:
        bar = pygame.Rect(240, 22, 800, 34)
        draw_round_panel(surf, bar, fill=(24, 28, 46), border=(200, 90, 120), radius=10, width=2, shadow=True)
        inner = pygame.Rect(bar.x + 4, bar.y + 4, int((bar.w - 8) * max(0.0, self.fight_hp / self.fight_max_hp)), bar.h - 8)
        pygame.draw.rect(surf, (226, 84, 116), inner, border_radius=6)
        draw_text(surf, fm.current(15, bold=True), "Сергей", (bar.centerx, bar.y + 7), (255, 236, 240), anchor="midtop")
        pbar = pygame.Rect(240, 62, 800, 26)
        draw_round_panel(surf, pbar, fill=(24, 28, 46), border=(90, 200, 140), radius=8, width=2)
        pinner = pygame.Rect(pbar.x + 4, pbar.y + 4, int((pbar.w - 8) * max(0.0, self.player_hp / self.player_max_hp)), pbar.h - 8)
        pygame.draw.rect(surf, (110, 226, 150), pinner, border_radius=6)
        draw_text(surf, fm.current(13, bold=True), "димас ботяра", (pbar.x + 10, pbar.y + 5), (230, 255, 240))
        draw_text(surf, fm.current(13), "ЛКМ — выстрел · Space — рывок", (pbar.right - 10, pbar.y + 5), (200, 220, 240), anchor="topright")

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
