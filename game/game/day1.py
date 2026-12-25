# -*- coding: utf-8 -*-
"""День 1 «Дача димаса ботяры» — сюжетная сценка в 2D top-down.

Никаких «визуальных новелл»: игрок сразу в игре. Порядок фаз:

  farm    — участок: сарай (инструменты), тазик с водой, грядки справа от арены
  sergey  — на арене появляется Сергей с Аней и Фам Суль, диалог
  choice  — выбор ответа (любой ведёт к бою)
  arena   — цель: встать на арену в отмеченной точке
  fight   — бой со слабым Сергеем (только ближний удар, 500 HP)
  win     — реплики после победы
  black   — чёрный экран «прошёл час» → переход в лес (forest_chase)
"""
from __future__ import annotations

import math

import pygame

from game.core.camera import Camera
from game.core.config import ARENA_RADIUS
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.data.story_day1 import DAY1_GOALS, SERGEY_ARRIVAL, SERGEY_DEFEAT
from game.game.arena import ArenaWorld
from game.game.dialogue_system import DialogueController
from game.game.house import (basin_rect, bed_rects, draw_basement, draw_basin, draw_beds, draw_fence,
                             draw_house, draw_shed, shed_rect)
from game.game.story_sprites import WeakSergeySprites
from game.scenes.common import BaseScene
from game.ui.widgets import current_theme

# ---------------------------------------------------------------------------
# Инструменты
# ---------------------------------------------------------------------------
TOOLS = (
    dict(id="shovel", name="Лопата", hint="Вскапывает грядку"),
    dict(id="hoe", name="Мотыга", hint="Рыхлит грядку"),
    dict(id="bucket", name="Ведро (пустое)", hint="Набирает воду в тазике"),
)


def _tool_surface(tool_id: str) -> pygame.Surface:
    """Пиктограмма инструмента (16×16) для руки и подсказки."""
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    if tool_id == "shovel":
        pygame.draw.line(s, (150, 108, 60), (4, 2), (11, 10), 2)
        pygame.draw.polygon(s, (188, 194, 202), [(9, 9), (14, 14), (12, 15), (7, 11)])
    elif tool_id == "hoe":
        pygame.draw.line(s, (150, 108, 60), (3, 13), (11, 3), 2)
        pygame.draw.line(s, (188, 194, 202), (11, 3), (15, 5), 2)
        pygame.draw.line(s, (188, 194, 202), (11, 3), (12, 7), 2)
    else:
        pygame.draw.rect(s, (176, 182, 192), (4, 6, 8, 8), border_radius=2)
        pygame.draw.arc(s, (140, 146, 156), (4, 2, 8, 8), 0, math.pi, 2)
    return s


class StoryDay1Scene(BaseScene):
    name = "story_day1"
    opaque_bg = True

    PLAYER_SPEED = 300.0
    PLAYER_RADIUS = 14.0

    def __init__(self, app, on_done=None) -> None:
        super().__init__(app, title="", on_back=app.go_main_menu)
        self.esc_to_back = False
        self.on_done = on_done
        self.arena = ArenaWorld(app.assets, ground_cache=getattr(app, "_shared_ground_cache", None), path_open=True)
        app._shared_ground_cache = self.arena.ground_cache
        self.camera = Camera(view_radius=560.0)
        self.player_pos = pygame.Vector2(0.0, 200.0)
        self.player_dir = "down"
        self.player_moving = False
        self.tool_index = 0
        self.dug: set[int] = set()
        self.has_water = False
        self.phase = "farm"
        self.sergey_sprites = WeakSergeySprites()
        self.sergey_pos = pygame.Vector2(0.0, ARENA_RADIUS + 260.0)
        self.sergey_dir = "up"
        self.sergey_moving = False
        self.companion_offsets = (pygame.Vector2(-90, 70), pygame.Vector2(90, 70))
        self.dialogue = DialogueController(app)
        self.phase_t = 0.0
        self.black_t = 0.0
        self._tool_cache: dict[str, pygame.Surface] = {}
        self._grass_cache: dict[int, pygame.Surface] = {}
        # Бой:
        self.fight_hp = 500.0
        self.fight_max_hp = 500.0
        self.player_hp = 100.0
        self.shots: list[dict] = []
        self.shot_cd = 0.0
        self.sergey_hit_cd = 0.0
        self.sergey_dash_cd = 0.0
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self.invuln = 0.0
        self.hit_flash = 0.0
        self.arena_marker = pygame.Vector2(0.0, -260.0)   # первая цель: войти в арену
        self.fight_marker = pygame.Vector2(0.0, 0.0)       # вторая цель: встать в центр
        self._pending_phase: str | None = None
        self.done_goals: set[str] = set()

    # ------------------------------------------------------------------ инструменты
    @property
    def tool(self) -> dict:
        return TOOLS[self.tool_index % len(TOOLS)]

    def _tool_icon(self, tool_id: str) -> pygame.Surface:
        icon = self._tool_cache.get(tool_id)
        if icon is None:
            icon = _tool_surface(tool_id)
            self._tool_cache[tool_id] = icon
        return icon

    def _cycle_tool(self) -> None:
        self.tool_index = (self.tool_index + 1) % len(TOOLS)
        self.app.sounds.play_synth("ui_toggle", volume=0.7)

    # ------------------------------------------------------------------ фазы
    def _set_phase(self, phase: str) -> None:
        self.phase = phase
        self.phase_t = 0.0

    def _start_dialogue(self, script, on_done=None) -> None:
        self.dialogue.start(script, on_complete=on_done or self._on_dialogue_done,
                            allow_choices=any(l.get("is_choice_prompt") for l in script))

    def _on_dialogue_done(self, info: dict) -> None:
        if "choice_index" in info:
            # Любой ответ ведёт к одной цели: встать в центр арены.
            self._set_phase("arena2")
            return
        if self.phase == "sergey":
            self._set_phase("arena2")
        elif self.phase == "win":
            self._set_phase("black")

    # ------------------------------------------------------------------ цикл
    def enter(self) -> None:
        self.app.music.start_menu_music()
        self.app.cursor_ctrl.mode = "menu"

    def leave(self) -> None:
        pass

    def update(self, dt: float, inp) -> None:
        self.time += dt
        self.phase_t += dt
        if self.dialogue.active:
            self.dialogue.update(dt, inp)
            return

        if self.phase == "black":
            self.black_t += dt
            if self.black_t > 1.6:
                self._go_to_forest()
            return

        if self.phase in ("fight",):
            self._update_fight(dt, inp)
            return

        # --- обычное перемещение по участку ---
        if inp.action_pressed(self._bindings(), "switch_tool"):
            self._cycle_tool()
        if inp.action_pressed(self._bindings(), "interact"):
            self._interact()

        mv = inp.movement_vector(self._bindings())
        self.player_moving = mv.length_squared() > 0.01
        if self.player_moving:
            self.player_pos += mv.normalize() * self.PLAYER_SPEED * dt
            if abs(mv.x) > abs(mv.y) * 1.15:
                self.player_dir = "right" if mv.x > 0 else "left"
            else:
                self.player_dir = "down" if mv.y > 0 else "up"
        self._keep_inside_plot()

        if self.phase == "arena" and self.player_pos.distance_to(self.arena_marker) < 110.0:
            self.done_goals.add("arena")
            self._start_sergey_arrival()
        elif self.phase == "arena2" and self.player_pos.distance_to(self.fight_marker) < 110.0:
            self._start_fight()

    def _bindings(self) -> dict:
        """Базовые бинды + действия сюжетки (Enter — смена инструмента, E — действие)."""
        from game.core.input_state import default_binding, make_default_bindings
        b = make_default_bindings()
        b["switch_tool"] = [default_binding(pygame.K_RETURN, pygame.KSCAN_RETURN)]
        b["interact"] = [default_binding(pygame.K_e, pygame.KSCAN_E)]
        return b

    def _keep_inside_plot(self) -> None:
        """Участок ограничен забором; в арену можно зайти свободно."""
        from game.game.house import FENCE_X, FENCE_Y_BOTTOM
        self.player_pos.x = max(-FENCE_X + 40.0, min(FENCE_X - 40.0, self.player_pos.x))
        self.player_pos.y = max(-ARENA_RADIUS + 40.0, min(FENCE_Y_BOTTOM - 40.0, self.player_pos.y))

    def _farm_done(self) -> bool:
        """Все полевые дела закрыты — можно идти в арену."""
        return "tools" in self.done_goals and "beds" in self.done_goals and "water" in self.done_goals

    def _check_farm_done(self) -> None:
        if self.phase == "farm" and self._farm_done():
            self._set_phase("arena")

    def _interact(self) -> None:
        """E — действие у ближайшего объекта."""
        p = self.player_pos
        # 1) Сарай: взять инструменты
        shed = shed_rect()
        if p.distance_to(pygame.Vector2(shed.centerx, shed.bottom)) < 170.0:
            self.tool_index = 0
            self.done_goals.add("tools")
            self.app.sounds.play_synth("ui_click", volume=0.8)
            self._check_farm_done()
            return
        # 2) Тазик с водой
        basin = basin_rect()
        if p.distance_to(pygame.Vector2(basin.centerx, basin.centery)) < 150.0:
            if self.tool["id"] == "bucket":
                self.has_water = True
                self.done_goals.add("water")
                self.app.sounds.play_synth("ui_toggle", volume=0.8)
                self._check_farm_done()
            else:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            return
        # 3) Грядки
        for i, bed in enumerate(bed_rects()):
            if p.distance_to(pygame.Vector2(bed.centerx, bed.centery)) < 150.0:
                if self.tool["id"] in ("shovel", "hoe"):
                    self.dug.add(i)
                    if len(self.dug) >= len(bed_rects()):
                        self.done_goals.add("beds")
                        self._check_farm_done()
                    self.app.sounds.play_synth("ui_click", volume=0.8)
                else:
                    self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
                return
        self.app.sounds.play_synth("ui_error", volume=0.35, cooldown=0.2)

    # ------------------------------------------------------------------ сюжет
    def _start_sergey_arrival(self) -> None:
        self._set_phase("sergey")
        self.sergey_pos.update(0.0, ARENA_RADIUS + 200.0)
        self._start_dialogue(SERGEY_ARRIVAL)

    def _go_to_forest(self) -> None:
        from game.game.forest_chase import ForestChaseScene
        self.app.set_scene(ForestChaseScene(self.app, on_done=self.on_done))

    # ------------------------------------------------------------------ бой
    def _start_fight(self) -> None:
        self._set_phase("fight")
        self.fight_hp = self.fight_max_hp
        self.player_hp = 100.0
        self.shots.clear()
        self.shot_cd = 0.0
        self.sergey_hit_cd = 0.0
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self.invuln = 0.0
        self.player_pos.update(0.0, 260.0)
        self.sergey_pos.update(0.0, -420.0)
        self.sergey_dir = "down"

    def _update_fight(self, dt: float, inp) -> None:
        self.shot_cd = max(0.0, self.shot_cd - dt)
        self.sergey_hit_cd = max(0.0, self.sergey_hit_cd - dt)
        self.sergey_dash_cd = max(0.0, self.sergey_dash_cd - dt)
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
        else:
            if self.player_moving:
                self.player_pos += mv.normalize() * self.PLAYER_SPEED * 1.1 * dt
                if abs(mv.x) > abs(mv.y) * 1.15:
                    self.player_dir = "right" if mv.x > 0 else "left"
                else:
                    self.player_dir = "down" if mv.y > 0 else "up"
        self._keep_inside_plot()

        # Стрельба (ЛКМ):
        if inp.action_pressed(b, "attack") and self.shot_cd <= 0:
            self.shot_cd = 0.16
            mx, my = inp.mouse_pos
            wx, wy = self.camera.screen_to_world_xy(mx, my)
            d = pygame.Vector2(wx - self.player_pos.x, wy - (self.player_pos.y - 30.0))
            if d.length_squared() > 1.0:
                d = d.normalize()
            else:
                d = pygame.Vector2(0, -1)
            self.shots.append({"pos": self.player_pos + pygame.Vector2(0, -30.0) + d * 20.0,
                               "vel": d * 1150.0, "life": 1.1})
            self.app.sounds.play_synth("shoot", volume=0.5)

        # Снаряды:
        for sh in list(self.shots):
            sh["pos"] += sh["vel"] * dt
            sh["life"] -= dt
            if sh["life"] <= 0:
                self.shots.remove(sh)
                continue
            if sh["pos"].distance_to(self.sergey_pos + pygame.Vector2(0, -30.0)) < 42.0:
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
            self.sergey_dir = "right" if to_p.x > 0 else "left" if to_p.x < 0 else "down"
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
                        self._lose_fight()
                        return
        else:
            self.sergey_moving = False

        # Камера:
        self.camera.center += (self.player_pos - self.camera.center) * min(1.0, 8.0 * dt)

    def _win_fight(self) -> None:
        self._set_phase("win")
        self._start_dialogue(SERGEY_DEFEAT)

    def _lose_fight(self) -> None:
        # В сюжетке проигрыш просто перезапускает бой.
        self._start_fight()

    # ------------------------------------------------------------------ лес
    # (обрабатывается в forest_chase.py)

    # ------------------------------------------------------------------ отрисовка
    def _draw_grass(self, surf: pygame.Surface) -> None:
        """Трава по всему экрану (плитка 64×64, без швов)."""
        tile = getattr(self.app.assets, "grass_base", None)
        if tile is None:
            surf.fill((64, 108, 52))
            return
        tw, th = tile.get_size()
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        key = int(round(z * 100))
        scaled = self._grass_cache.get(key)
        if scaled is None:
            scaled = pygame.transform.smoothscale(tile, (max(4, int(tw * z)), max(4, int(th * z))))
            self._grass_cache[key] = scaled
        sw, sh = surf.get_size()
        wx0, wy0 = self.camera.screen_to_world_xy(0, 0)
        step_x, step_y = scaled.get_size()
        start_x = int(math.floor(wx0 / tw)) * tw
        start_y = int(math.floor(wy0 / th)) * th
        # Мировая сетка → экранные координаты
        sx0, sy0 = self.camera.world_to_screen_xy(start_x, start_y)
        for y in range(sy0 - step_y, sh + step_y, step_y):
            for x in range(sx0 - step_x, sw + step_x, step_x):
                surf.blit(scaled, (x, y))

    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        cam = self.camera
        cam.setup_surface(surf)
        if self.phase not in ("fight",):
            cam.center += (self.player_pos - cam.center) * 0.12
        self._draw_grass(surf)

        # Арена (круглая трава + пропсы):
        self.arena.draw_ground(surf, cam)

        # Участок:
        draw_fence(surf, cam)
        draw_house(surf, cam, smoke_t=self.time)
        draw_basement(surf, cam, locked=True)
        draw_shed(surf, cam, smoke_t=self.time)
        draw_basin(surf, cam, t=self.time)
        highlight = set()
        if self.phase == "farm" and "beds" not in self.done_goals:
            highlight = {i for i in range(len(bed_rects())) if i not in self.dug}
        draw_beds(surf, cam, t=self.time, dug=self.dug, highlight=highlight)

        # Актёры:
        self._draw_actors(surf)

        # Маркеры целей (жёлтые квадраты + стрелки за экраном):
        self._draw_markers(surf)

        # Панель целей:
        self._draw_goals(surf, th, fm)

        # Подсказка инструмента под курсором:
        self._draw_tool_hint(surf, th, fm)

        if self.phase == "fight":
            self._draw_fight_hud(surf, th, fm)

        if self.phase == "black":
            self._draw_blackout(surf, fm)

        if self.dialogue.active:
            self.dialogue.draw(surf)

    def _draw_actors(self, surf: pygame.Surface) -> None:
        cam = self.camera
        # Игрок:
        sprite = self.app.assets.bob_sprite(self.player_dir, self.player_moving, self.time)
        sx, sy = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        surf.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height()))
        # Инструмент в руке:
        icon = self._tool_icon(self.tool["id"])
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        iw, ih = int(icon.get_width() * 2.2 * z), int(icon.get_height() * 2.2 * z)
        if iw > 0 and ih > 0:
            surf.blit(pygame.transform.smoothscale(icon, (iw, ih)),
                      (sx + int(10 * z), sy - int(34 * z)))

        # Сергей и компаньоны:
        if self.phase in ("sergey", "choice", "arena", "fight", "win"):
            self._draw_sergey(surf, cam)

    def _draw_sergey(self, surf: pygame.Surface, cam) -> None:
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        # Компаньоны прячутся за Сергеем:
        for i, off in enumerate(self.companion_offsets):
            cp = self.sergey_pos + off
            cx, cy = cam.world_to_screen_xy(cp.x, cp.y)
            sprite = self.app.assets.bob_sprite("down", False, self.time + i)
            surf.blit(sprite, (cx - sprite.get_width() // 2, cy - sprite.get_height()))
        # Сергей:
        sprite = self.sergey_sprites.sprite(self.sergey_dir, self.sergey_moving, self.time)
        sx, sy = cam.world_to_screen_xy(self.sergey_pos.x, self.sergey_pos.y)
        surf.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height()))
        # Снаряды:
        if self.phase == "fight":
            for sh in self.shots:
                px, py = cam.world_to_screen_xy(sh["pos"].x, sh["pos"].y)
                r = max(3, int(6 * z))
                pygame.draw.circle(surf, (150, 220, 255), (px, py), r)
                pygame.draw.circle(surf, (230, 250, 255), (px, py), max(1, r - 2))

    def _draw_markers(self, surf: pygame.Surface) -> None:
        """Жёлтые маркеры целей + стрелки, если цель за экраном."""
        cam = self.camera
        sw, sh = surf.get_size()
        targets: list[tuple[pygame.Vector2, str]] = []
        if self.phase == "farm":
            shed = shed_rect()
            targets.append((pygame.Vector2(shed.centerx, shed.bottom), "Сарай"))
            basin = basin_rect()
            targets.append((pygame.Vector2(basin.centerx, basin.centery), "Тазик"))
            for i, bed in enumerate(bed_rects()):
                if i not in self.dug:
                    targets.append((pygame.Vector2(bed.centerx, bed.centery), f"Грядка {i + 1}"))
        elif self.phase == "arena":
            targets.append((self.arena_marker, "Арена"))
        elif self.phase == "arena2":
            targets.append((self.fight_marker, "Встань сюда"))
        elif self.phase == "sergey":
            targets.append((self.sergey_pos, "Сергей"))

        pulse = 0.6 + 0.4 * math.sin(self.time * 5.0)
        for pos, label in targets:
            sx, sy = cam.world_to_screen_xy(pos.x, pos.y)
            if 0 <= sx < sw and 0 <= sy < sh:
                r = pygame.Rect(sx - 26, sy - 26, 52, 52)
                glow = pygame.Surface((r.w + 16, r.h + 16), pygame.SRCALPHA)
                pygame.draw.rect(glow, (255, 232, 96, int(90 * pulse)), glow.get_rect(), border_radius=10)
                surf.blit(glow, (r.x - 8, r.y - 8))
                pygame.draw.rect(surf, (255, 232, 96), r, 3, border_radius=8)
                draw_text(surf, self.app.fonts.current(13, bold=True), label, (sx, sy - 34),
                          (255, 232, 96), anchor="midbottom")
            else:
                # Стрелка на краю экрана:
                cx, cy = sw / 2.0, sh / 2.0
                d = pygame.Vector2(sx - cx, sy - cy)
                if d.length_squared() < 1e-6:
                    continue
                d = d.normalize()
                edge = pygame.Vector2(cx + d.x * (sw / 2.0 - 60), cy + d.y * (sh / 2.0 - 60))
                ang = math.degrees(math.atan2(-d.y, d.x))
                arrow = pygame.Surface((34, 34), pygame.SRCALPHA)
                pygame.draw.polygon(arrow, (255, 232, 96), [(30, 17), (6, 4), (6, 30)])
                arrow = pygame.transform.rotate(arrow, ang)
                surf.blit(arrow, (int(edge.x - arrow.get_width() / 2), int(edge.y - arrow.get_height() / 2)))

    def _draw_goals(self, surf: pygame.Surface, th: dict, fm) -> None:
        panel = pygame.Rect(982, 130, 282, 300)
        draw_round_panel(surf, panel, fill=th["panel"], border=th["accent2"], radius=16, width=3, shadow=True)
        draw_text(surf, fm.current(14, bold=True), "ЗАДАНИЯ · ДЕНЬ 1", (1000, 146), th["accent2"])
        keys = ("tools", "beds", "water", "arena")
        y = 178
        for (title, desc), key in zip(DAY1_GOALS, keys):
            done = key in self.done_goals
            mark = "✓" if done else "○"
            col = (120, 220, 140) if done else th["text"]
            draw_text(surf, fm.current(15, bold=True), f"{mark} {title}", (1000, y), col)
            y += 22
            draw_text_lines(surf, fm.current(12), desc, (1014, y), 230, color=th["muted"], line_height=16, max_lines=3)
            y += 16 * min(3, max(1, (len(desc) // 34) + 1)) + 10

    def _draw_tool_hint(self, surf: pygame.Surface, th: dict, fm) -> None:
        """Подсказка инструмента под курсором (и что он делает)."""
        mx, my = self.app.input.mouse_pos
        tool = self.tool
        label = f"{tool['name']} — {tool['hint']}  (Enter — сменить)"
        f = fm.current(13)
        w = f.size(label)[0] + 20
        r = pygame.Rect(mx + 16, my + 18, w, 26)
        if r.right > surf.get_width():
            r.right = surf.get_width() - 6
        if r.bottom > surf.get_height():
            r.bottom = surf.get_height() - 6
        draw_round_panel(surf, r, fill=(18, 22, 38), border=(120, 200, 255), radius=8, width=2)
        surf.blit(self._tool_icon(tool["id"]), (r.x + 5, r.y + 5))
        draw_text(surf, f, label, (r.x + 26, r.y + 6), (226, 238, 255))

    def _draw_fight_hud(self, surf: pygame.Surface, th: dict, fm) -> None:
        # Полоса здоровья Сергея сверху:
        bar = pygame.Rect(240, 22, 800, 34)
        draw_round_panel(surf, bar, fill=(24, 28, 46), border=(200, 90, 120), radius=10, width=2, shadow=True)
        inner = pygame.Rect(bar.x + 4, bar.y + 4, int((bar.w - 8) * max(0.0, self.fight_hp / self.fight_max_hp)), bar.h - 8)
        pygame.draw.rect(surf, (226, 84, 116), inner, border_radius=6)
        draw_text(surf, fm.current(15, bold=True), "Сергей (слабая форма)", (bar.centerx, bar.y + 7), (255, 236, 240), anchor="midtop")
        # Полоса здоровья димаса:
        pbar = pygame.Rect(240, 62, 800, 26)
        draw_round_panel(surf, pbar, fill=(24, 28, 46), border=(90, 200, 140), radius=8, width=2)
        pinner = pygame.Rect(pbar.x + 4, pbar.y + 4, int((pbar.w - 8) * max(0.0, self.player_hp / 100.0)), pbar.h - 8)
        pygame.draw.rect(surf, (110, 226, 150), pinner, border_radius=6)
        draw_text(surf, fm.current(13, bold=True), "димас ботяра", (pbar.x + 10, pbar.y + 5), (230, 255, 240))
        draw_text(surf, fm.current(13), "ЛКМ — выстрел · Space — рывок", (pbar.right - 10, pbar.y + 5), (200, 220, 240), anchor="topright")

    def _draw_blackout(self, surf: pygame.Surface, fm) -> None:
        a = min(1.0, self.black_t / 0.9)
        veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, int(255 * a)))
        surf.blit(veil, (0, 0))
        if self.black_t > 0.9:
            t = min(1.0, (self.black_t - 0.9) / 0.5)
            txt = pygame.Surface((520, 60), pygame.SRCALPHA)
            f = fm.current(34, bold=True)
            f.render(txt, (260, 12), "прошёл час", (255, 255, 255, int(255 * t)))
            surf.blit(txt, (surf.get_width() // 2 - 260, surf.get_height() // 2 - 30))
