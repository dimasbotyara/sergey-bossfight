# -*- coding: utf-8 -*-
"""День 1 «Дача димаса ботяры» — сюжетная сценка в 2D top-down.

Никаких «визуальных новелл»: игрок сразу в игре, тем же движком, что и бой.

Порядок фаз:

  farm     — участок: инструменты ЛЕЖАТ на земле у сарая (Enter — подобрать),
             грядки справа от арены, тазик с водой (только с ведром)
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
from game.game.arena import ArenaWorld
from game.game.dialogue_system import DialogueController
from game.game.house import (basin_rect, bed_rects, draw_basement, draw_fence, draw_house,
                             draw_shed, shed_rect)
from game.game.story_sprites import WeakSergeySprites
from game.scenes.common import BaseScene
from game.ui.widgets import current_theme

# ---------------------------------------------------------------------------
# Спрайты Kenney Tiny Farm (папка Tiles — там тайлы без общих полей!)
# ---------------------------------------------------------------------------
KENNEY = {
    "grass": 80,        # трава
    "furrow_dry": 0,    # одиночная вертикальная сухая пашня
    "furrow_wet": 1,    # одиночная вертикальная мокрая пашня
    "plant": 81,        # растение-сорняк
    "shovel": 86,       # лопата
    "hoe": 87,          # мотыга
    "bucket_empty": 72,  # пустое ведро
    "bucket_water": 73,  # ведро с водой
    "basin_start": 110,  # начало деревянного тазика с водой
    "basin_end": 111,    # конец деревянного тазика с водой
    "barrel": 85,        # бочка
    "stump": 79,         # пень
    "sunflower": 83,     # подсолнух
    "stone": 77,         # камни (декор)
    "crate": 76,         # пустой ящик
    "tomato": 44,        # помидор как предмет
    "grow0": 40,         # помидор: стадия 1
    "grow1": 41,         # помидор: стадия 2
    "grow2": 42,         # помидор: стадия 3
    "carrot": 8,         # морковь как предмет
    "cabbage": 56,       # капуста как предмет
}

TOOLS = (
    dict(id="shovel", name="Лопата", tile="shovel", hint="Вскапывает грядку"),
    dict(id="hoe", name="Мотыга", tile="hoe", hint="Рыхлит грядку"),
    dict(id="bucket", name="Ведро", tile="bucket_empty", hint="Набирает воду в тазике"),
)

# Площадь участка (забор по периметру — арена и дом внутри участка!)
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
        self.camera = Camera(view_radius=520.0)
        self.player_pos = pygame.Vector2(0.0, 180.0)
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
        self._grass_cache: dict[int, pygame.Surface] = {}

        # --- Сергей и компаньоны ---
        self.sergey_pos = pygame.Vector2(0.0, ARENA_RADIUS + 420.0)
        self.sergey_dir = "up"
        self.sergey_moving = False
        self.sergey_arrived = False
        self.companions = (
            dict(pos=self.sergey_pos + pygame.Vector2(-120, 90), dir="up", kind="anya"),
            dict(pos=self.sergey_pos + pygame.Vector2(120, 90), dir="up", kind="famsul"),
        )
        self.anya_surf = app.assets.anya_battle
        self.famsul_t = 0.0

        # --- инструменты лежат на земле у сарая ---
        shed = shed_rect()
        gx, gy = shed.x + 120, shed.bottom + 150
        self.ground_tools = [
            dict(id="shovel", pos=pygame.Vector2(gx, gy), taken=False),
            dict(id="hoe", pos=pygame.Vector2(gx + 110, gy + 40), taken=False),
            dict(id="bucket", pos=pygame.Vector2(gx + 220, gy - 30), taken=False),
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
        # 1) Инструмент на земле
        gt = self._nearest_ground_tool()
        if gt is not None:
            # Если что-то уже в руках — возвращаем старое на его место
            if self.held_tool is not None:
                for t in self.ground_tools:
                    if t["id"] == self.held_tool:
                        t["taken"] = False
                        break
            gt["taken"] = True
            self.held_tool = gt["id"]
            self.done_goals.add("tools")
            self.app.sounds.play_synth("ui_click", volume=0.8)
            self._check_farm_done()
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
        # 3) Грядки — только когда это текущая цель
        for i, bed in enumerate(bed_rects()):
            if self.player_pos.distance_to(pygame.Vector2(bed.centerx, bed.centery)) < 150.0:
                if (self._current_goal() == "beds" and self.held_tool in ("shovel", "hoe")
                        and i not in self.dug):
                    self.dug.add(i)
                    self.growing[i] = self.time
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
    def _draw_grass(self, surf: pygame.Surface) -> None:
        """Нормальная трава по всему экрану (плитка из kenney tiny farm)."""
        tile = self.kenney("grass", 4)
        if tile is None:
            tile = self.app.assets.grass_base
        if tile is None:
            surf.fill((64, 108, 52))
            return
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        key = int(round(z * 100))
        scaled = self._grass_cache.get(key)
        if scaled is None:
            scaled = pygame.transform.smoothscale(tile, (max(8, int(tile.get_width() * z)),
                                                        max(8, int(tile.get_height() * z))))
            self._grass_cache[key] = scaled
        sw, sh = surf.get_size()
        step_x, step_y = scaled.get_size()
        wx0, wy0 = self.camera.screen_to_world_xy(0, 0)
        start_x = int(math.floor(wx0 / tile.get_width())) * tile.get_width()
        start_y = int(math.floor(wy0 / tile.get_height())) * tile.get_height()
        sx0, sy0 = self.camera.world_to_screen_xy(start_x, start_y)
        for y in range(sy0 - step_y, sh + step_y, step_y):
            for x in range(sx0 - step_x, sw + step_x, step_x):
                surf.blit(scaled, (x, y))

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
        self._draw_grass(surf)
        self._draw_plot_fence(surf)

        # Арена (круглая трава + деревья кольца + пропсы):
        self.arena.draw_ground(surf, cam)

        # Постройки участка:
        draw_house(surf, cam, smoke_t=self.time)
        draw_basement(surf, cam, locked=True)
        draw_shed(surf, cam, smoke_t=self.time)
        self._draw_basin(surf)
        self._draw_beds(surf)
        self._draw_ground_tools(surf)

        # Актёры:
        self._draw_actors(surf)
        self._draw_markers(surf)
        self._draw_goals(surf, th, fm)
        if self.phase == "fight":
            self._draw_fight_hud(surf, th, fm)
        if self.phase == "black":
            self._draw_blackout(surf, fm)
        if self.dialogue.active:
            self.dialogue.draw(surf)

    # ------------------------------------------------------------------ объекты
    def _draw_basin(self, surf: pygame.Surface) -> None:
        """Деревянный тазик с водой (kenney 0110 + 0111)."""
        basin = basin_rect()
        x, y = self.camera.world_to_screen_xy(basin.x, basin.y)
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        start = self.kenney("basin_start", 4)
        end = self.kenney("basin_end", 4)
        if start is None or end is None:
            return
        w = int(start.get_width() * z)
        h = int(start.get_height() * z)
        if w <= 0 or h <= 0:
            return
        surf.blit(pygame.transform.smoothscale(start, (w, h)), (x, y))
        surf.blit(pygame.transform.smoothscale(end, (w, h)), (x + w, y))

    def _draw_beds(self, surf: pygame.Surface) -> None:
        """Грядки: пока не вскопаны — сорняки; после — сухая пашня."""
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        for i, bed in enumerate(bed_rects()):
            x, y = self.camera.world_to_screen_xy(bed.x, bed.y)
            w = int(bed.w * z)
            h = int(bed.h * z)
            if w <= 0 or h <= 0:
                continue
            if i in self.dug:
                # Вспаханные борозды (kenney 0000)
                tile = self.kenney("furrow_dry", 4)
                tw = int(tile.get_width() * z) if tile else 0
                th_ = int(tile.get_height() * z) if tile else 0
                if tile and tw > 0:
                    for r in range(max(1, h // max(1, th_))):
                        for c in range(max(1, w // max(1, tw))):
                            surf.blit(pygame.transform.smoothscale(tile, (tw, th_)),
                                      (x + c * tw, y + r * th_))
                pygame.draw.rect(surf, (96, 66, 44), (x, y, w, h), max(2, int(3 * z)))
                # На вскопанной грядке растёт помидор (3 стадии)
                planted = self.growing.get(i)
                if planted is not None:
                    age = max(0.0, self.time - planted)
                    stage = 0 if age < 2.5 else (1 if age < 5.0 else 2)
                    img = self.kenney(f"grow{stage}", 3)
                    if img is not None:
                        iw = int(img.get_width() * z)
                        ih = int(img.get_height() * z)
                        for r in range(2):
                            for c in range(3):
                                px = x + int((c + 0.5) * w / 3.0 - iw / 2)
                                py = y + int((r + 0.5) * h / 2.0 - ih / 2)
                                surf.blit(pygame.transform.smoothscale(img, (iw, ih)), (px, py))
            else:
                # Сорняки на невзрванной земле
                pygame.draw.rect(surf, (112, 82, 56), (x, y, w, h), border_radius=max(3, int(6 * z)))
                plant = self.kenney("plant", 3)
                if plant is not None:
                    pw = int(plant.get_width() * z)
                    ph = int(plant.get_height() * z)
                    for r in range(2):
                        for c in range(3):
                            px = x + int((c + 0.5) * w / 3.0 - pw / 2)
                            py = y + int((r + 0.5) * h / 2.0 - ph / 2)
                            surf.blit(pygame.transform.smoothscale(plant, (pw, ph)), (px, py))
                pygame.draw.rect(surf, (76, 52, 34), (x, y, w, h), max(2, int(3 * z)),
                                 border_radius=max(3, int(6 * z)))

    def _draw_ground_tools(self, surf: pygame.Surface) -> None:
        """Инструменты лежат на земле — их надо подобрать (Enter)."""
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        for t in self.ground_tools:
            if t["taken"]:
                continue
            spec = next((x for x in TOOLS if x["id"] == t["id"]), None)
            if spec is None:
                continue
            img = self.kenney(spec["tile"], 3)
            if img is None:
                continue
            x, y = self.camera.world_to_screen_xy(t["pos"].x, t["pos"].y)
            w = int(img.get_width() * z)
            h = int(img.get_height() * z)
            if w <= 0 or h <= 0:
                continue
            bob = math.sin(self.time * 3.0) * 2.0 * z
            surf.blit(pygame.transform.smoothscale(img, (w, h)), (int(x - w / 2), int(y - h + bob)))
            # Подсветка, когда рядом:
            if self.player_pos.distance_to(t["pos"]) < self.PICK_RADIUS:
                pygame.draw.rect(surf, (255, 232, 96), (int(x - w / 2) - 4, int(y - h) - 4, w + 8, h + 8),
                                 max(1, int(2 * z)))

    # ------------------------------------------------------------------ актёры
    def _draw_actors(self, surf: pygame.Surface) -> None:
        cam = self.camera
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        # Игрок (внутри сарая его не видно):
        if self.player_hidden:
            pass
        else:
            self._draw_player(surf, cam, z)
        if self.phase in ("sergey", "arena2", "fight", "win"):
            # Сергей и компаньоны:
            for i, cp in enumerate(self.companions):
                cx, cy = cam.world_to_screen_xy(cp["pos"].x, cp["pos"].y)
                if cp["kind"] == "anya" and self.anya_surf is not None:
                    im = pygame.transform.smoothscale(self.anya_surf,
                                                      (int(self.anya_surf.get_width() * z),
                                                       int(self.anya_surf.get_height() * z)))
                    surf.blit(im, (cx - im.get_width() // 2, cy - im.get_height()))
                else:
                    im = self.app.assets.famsul_sprite_frame(self.famsul_t + i)
                    iw = int(im.get_width() * z)
                    ih = int(im.get_height() * z)
                    surf.blit(pygame.transform.smoothscale(im, (iw, ih)), (cx - iw // 2, cy - ih))
            sprite = self.sergey_sprites.sprite(self.sergey_dir, self.sergey_moving, self.time)
            sx, sy = cam.world_to_screen_xy(self.sergey_pos.x, self.sergey_pos.y)
            surf.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height()))
            if self.phase == "fight":
                for sh in self.shots:
                    px, py = cam.world_to_screen_xy(sh["pos"].x, sh["pos"].y)
                    r = max(3, int(6 * z))
                    pygame.draw.circle(surf, (150, 220, 255), (px, py), r)
                    pygame.draw.circle(surf, (230, 250, 255), (px, py), max(1, r - 2))

    def _draw_player(self, surf: pygame.Surface, cam, z: float) -> None:
        """димас ботяра + инструмент в руке (или все три, когда идёт из сарая)."""
        sprite = self.app.assets.bob_sprite(self.player_dir, self.player_moving, self.time)
        sx, sy = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        surf.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height()))
        if self.phase == "shed" and self._shed_step == 2:
            # Идёт из сарая со всеми инструментами в руках
            for k, spec in enumerate(TOOLS):
                img = self.kenney(spec["tile"], 2)
                if img is not None:
                    iw = int(img.get_width() * z)
                    ih = int(img.get_height() * z)
                    surf.blit(pygame.transform.smoothscale(img, (iw, ih)),
                              (sx + int((10 + k * 14) * z), sy - int(40 * z)))
            return
        if self.held_tool:
            spec = next((x for x in TOOLS if x["id"] == self.held_tool), None)
            if spec:
                img = self.kenney(spec["tile"], 2)
                if img is not None:
                    iw = int(img.get_width() * z)
                    ih = int(img.get_height() * z)
                    surf.blit(pygame.transform.smoothscale(img, (iw, ih)),
                              (sx + int(12 * z), sy - int(40 * z)))

        # Сергей и компаньоны:
        if self.phase in ("sergey", "arena2", "fight", "win"):
            for i, cp in enumerate(self.companions):
                cx, cy = cam.world_to_screen_xy(cp["pos"].x, cp["pos"].y)
                if cp["kind"] == "anya" and self.anya_surf is not None:
                    im = pygame.transform.smoothscale(self.anya_surf,
                                                      (int(self.anya_surf.get_width() * z),
                                                       int(self.anya_surf.get_height() * z)))
                    surf.blit(im, (cx - im.get_width() // 2, cy - im.get_height()))
                else:
                    im = self.app.assets.famsul_sprite_frame(self.famsul_t + i)
                    iw = int(im.get_width() * z)
                    ih = int(im.get_height() * z)
                    surf.blit(pygame.transform.smoothscale(im, (iw, ih)), (cx - iw // 2, cy - ih))
            sprite = self.sergey_sprites.sprite(self.sergey_dir, self.sergey_moving, self.time)
            sx, sy = cam.world_to_screen_xy(self.sergey_pos.x, self.sergey_pos.y)
            surf.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height()))
            if self.phase == "fight":
                for sh in self.shots:
                    px, py = cam.world_to_screen_xy(sh["pos"].x, sh["pos"].y)
                    r = max(3, int(6 * z))
                    pygame.draw.circle(surf, (150, 220, 255), (px, py), r)
                    pygame.draw.circle(surf, (230, 250, 255), (px, py), max(1, r - 2))

    # ------------------------------------------------------------------ маркеры
    def _draw_markers(self, surf: pygame.Surface) -> None:
        cam = self.camera
        sw, sh = surf.get_size()
        targets: list[tuple[pygame.Vector2, str]] = []
        if self.phase == "farm":
            goal = self._current_goal()
            if goal == "tools":
                shed = shed_rect()
                targets.append((pygame.Vector2(shed.centerx, shed.bottom), "Сарай"))
            elif goal == "beds":
                for i, bed in enumerate(bed_rects()):
                    if i not in self.dug:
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
        panel = pygame.Rect(982, 130, 282, 250)
        draw_round_panel(surf, panel, fill=th["panel"], border=th["accent2"], radius=16, width=3, shadow=True)
        draw_text(surf, fm.current(14, bold=True), "ЗАДАНИЯ", (1000, 146), th["accent2"])
        keys = ("tools", "beds", "water", "arena")
        current = self._current_goal()
        y = 178
        for i, ((title, desc), key) in enumerate(zip(DAY1_GOALS, keys)):
            done = key in self.done_goals
            active = key == current
            if done:
                mark, col = "✓", (120, 220, 140)
            elif active:
                mark, col = "▶", (255, 232, 96)
            else:
                mark, col = "○", (110, 118, 136)
            draw_text(surf, fm.current(15, bold=True), f"{mark} {title}", (1000, y), col)
            y += 22
            draw_text_lines(surf, fm.current(12), desc, (1014, y), 230,
                            color=th["muted"] if active else (96, 104, 120),
                            line_height=16, max_lines=2)
            y += 16 * min(2, max(1, (len(desc) // 34) + 1)) + 8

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
