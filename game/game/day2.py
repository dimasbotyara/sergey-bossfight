# -*- coding: utf-8 -*-
"""День 2 «Дача димаса ботяры» — сюжетная сценка в 2D top-down.

Построена копированием Дня 1 (`game/game/day1.py`) с правками под сценарий дня 2:

  bucket   — снова участок и сарай, но димас достаёт ТОЛЬКО ведро
  water    — полив: одно ведро на 2 грядки; воду можно набрать ДВА раза,
             после второго набора тазик пустеет (спрайты 0098+0099 вместо 0110+0111)
  harvest  — сбор урожая руками (E у грядки): растение в руках, максимум 2;
             ведро и растения одновременно в руках держать НЕЛЬЗЯ, растения не выбрасываются
  crates   — у сарая E: растения кладутся в ящики БЕЗ захода внутрь (4 ящика)
  bike     — снова сарай, но теперь внутри 3 секунды — и димас выходит с питбайком
  race     — гонка: E у питбайка, песня «ГАЗЯВА» с 00:10.76 + субтитры (только RU),
             светофор на 5-й секунде, золотые кольца, 3 круга, финиш у сарая;
             питбайк с заносами, на скорости можно вылететь (случайная фраза сверху)
  arena    — Сергей в СИЛЬНОЙ форме уже ждёт на арене (до гонки его не видно);
             диалог → настоящий бой на nightmare ×8 атак с регеном 20/с (смерть по скрипту)
"""
from __future__ import annotations

import math

import pygame

from game.core.camera import Camera
from game.core.config import ARENA_RADIUS, asset
from game.core.utils import (draw_round_panel, draw_text, draw_text_lines, get_smooth_scaled,
                             wrap_text, zoom_scaled)
from game.core.config import asset as _asset
from game.data.story_day2 import (DAY2_GOALS, RACE_CRASH_PHRASES,
                                  SERGEY_DAY2_DIALOGUE)
from game.data.story_day2 import ARENA_GOAL_HINT as _DAY2_ARENA_HINT
from game.game.subtitles import SubtitleRenderer
from game.game.arena import (ArenaWorld, MeadowLayer, PlotGround, build_plot_decor,
                             build_plot_meadow)
from game.game.dialogue_system import DialogueController
from game.game.house import (basin_rect, bed_rects, draw_basement, draw_basin, draw_beds,
                             draw_fence, draw_house, draw_path, draw_shed, shed_rect)
from game.game.story_sprites import WeakSergeySprites, strong_sergey_surface
from game.scenes.common import BaseScene
import random as _random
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
    # Предметы-растения в руках (docs/story-mode-plan.ru.md):
    "tomato_item": 44, "carrot_item": 8, "corn_item": 32, "cabbage_item": 56,
    # Ящики с овощами и пустой ящик:
    "tomato_crate": 47, "carrot_crate": 11, "corn_crate": 35, "cabbage_crate": 59,
    "crate_empty": 76,
}

# Что растёт на какой грядке (индекс грядки → культура):
CROPS = ("tomato", "carrot", "corn", "cabbage")
CROP_TILES = {
    "tomato": ("tomato0", "tomato1", "tomato2"),
    "carrot": ("carrot0", "carrot1", "carrot2"),
    "corn": ("corn0", "corn1", "corn2"),
    "cabbage": ("cabbage0", "cabbage1", "cabbage2"),
}
CROP_ITEM_TILES = {
    "tomato": "tomato_item", "carrot": "carrot_item",
    "corn": "corn_item", "cabbage": "cabbage_item",
}
CROP_CRATE_TILES = {
    "tomato": "tomato_crate", "carrot": "carrot_crate",
    "corn": "corn_crate", "cabbage": "cabbage_crate",
}
CROP_NAMES = {"tomato": "Помидор", "carrot": "Морковка", "corn": "Кукуруза", "cabbage": "Кабачок"}

# День 2: из сарая достаём ТОЛЬКО ведро (лопата/мотыга были в Дне 1).
TOOLS = (
    dict(id="bucket", name="Ведро", tile="bucket_empty", hint="Набирает воду в тазике (на 2 грядки)"),
)

MAX_HELD_CROPS = 2          # в руках помещается максимум 2 растения
CRATES_GOAL = 4             # нужно насобирать 4 ящика
BASIN_MAX_FILLS = 2         # воду из тазика можно набрать ДВА раза, потом тазик пустой

# --- Гонка на питбайке ---
GAZYAVA_START_OFFSET = 10.76   # гонка начинается со строки на 00:10.76
TRAFFIC_LIGHT_AT = 5.0         # светофор на 5-й секунде песни (от нажатия E)
RACE_LAPS = 3
RACE_RING_RADIUS = 118.0       # заехал в золотое кольцо ближе этого — засчитано
BIKE_MAX_SPEED = 650.0
BIKE_ACCEL = 980.0
BIKE_BRAKE = 1500.0
BIKE_REVERSE_MAX = 170.0
BIKE_STEER_RATE = 2.9          # рад/с на полной скорости
BIKE_GRIP = 7.0                # обычное сцепление (коеф. гашения заноса)
BIKE_GRIP_DRIFT = 1.5          # Space — ручник: сцепление слабое, питбайк заносит
BIKE_CRASH_SPEED = 250.0       # столкновение быстрее этого — димас вылетает
BIKE_RADIUS = 30.0
BIKE_TRAIL_MAX = 12000         # защита от бесконечной езды без финиша

_PITBIKE_BASE: pygame.Surface | None = None


def build_pitbike_surface() -> pygame.Surface:
    """Текстура питбайка, нарисованная КОДОМ строго СВЕРХУ (front — вверх, 72×112).

    Это проекция top-down, а не вид сбоку: колесо стоит ВЕРТИКАЛЬНО в
    плоскости езды (спереди-назад) и перпендикулярно земле, поэтому сверху
    оно видно ребром — УЗКОЙ вытянутой капсулой вдоль направления движения
    (длина — диаметр колеса, ширина — ширина шины, ступица — тонкая
    поперечная планка оси). Круглое колесо со спицами и ступицей — это вид
    сбоку, и на экране такой байк выглядел просто лежащим плашмя на земле.

    Повороты — обычным `pygame.transform.rotate` по курсу езды (кэш на сцене),
    поэтому байк поворачивает за направлением движения, а не за курсором.
    """
    global _PITBIKE_BASE
    if _PITBIKE_BASE is not None:
        return _PITBIKE_BASE
    s = pygame.Surface((72, 112), pygame.SRCALPHA)
    CX = 36  # центр байка по X (front — вверх, -Y)
    tire = (27, 25, 29)
    tire_edge = (13, 11, 15)
    knob = (92, 82, 72)
    knob_dark = (58, 52, 48)
    red = (214, 48, 38)
    dark_red = (158, 30, 26)
    bright_red = (240, 88, 56)
    outline_red = (112, 20, 20)
    metal = (172, 176, 184)
    metal_dark = (96, 100, 108)
    metal_light = (228, 232, 238)
    seat_col = (46, 34, 28)
    plastic = (198, 42, 34)  # щитки/панели чуть темнее бака — детали не сливаются

    def poly(points, fill, outline=None, width=2):
        pygame.draw.polygon(s, fill, points)
        if outline is not None and width:
            pygame.draw.polygon(s, outline, points, width)

    def capsule(rect, fill, outline=None):
        pygame.draw.ellipse(s, fill, rect)
        if outline is not None:
            pygame.draw.ellipse(s, outline, rect, 2)

    def line(a, b, color, width=1):
        pygame.draw.line(s, color, a, b, width)

    # --- Колёса ВЕРТИКАЛЬНО, ребром к зрителю (top-down) -------------------
    # Переднее: центр (36, 18), заднее: центр (36, 93). Шина — вытянутая
    # капсула вдоль езды: длинная по Y и узкая по X. Никаких кругов/спиц.
    for x, y, w, h in ((27, 3, 18, 30), (26, 76, 20, 34)):
        capsule((x, y, w, h), tire, tire_edge)
        # Ребро протектора вдоль обоих краёв шины (вдоль езды, не радиально).
        line((x + 2, y + 6), (x + 2, y + h - 6), knob, 1)
        line((x + w - 2, y + 6), (x + w - 2, y + h - 6), knob, 1)
        # Шевронные шашки и боковые грунтозацепы поперёк шины.
        for yy in range(y + 4, y + h - 3, 5):
            line((x + 2, yy + 2), (CX, yy), knob, 1)
            line((CX, yy), (x + w - 2, yy + 2), knob, 1)
            pygame.draw.rect(s, knob_dark, (x + 1, yy, 5, 2))
            pygame.draw.rect(s, knob_dark, (x + w - 6, yy + 2, 5, 2))
        # Ось колеса: ступица видна сверху ребром — поперечная планка.
        line((x + 1, y + h // 2), (x + w - 1, y + h // 2), metal_dark, 3)

    # Маятник (swingarm) с обеих сторон задней шины + цепь слева.
    for side in (-1, 1):
        line((CX + side * 11, 72), (CX + side * 6, 93), metal_dark, 5)
        line((CX + side * 11, 72), (CX + side * 6, 93), (128, 132, 140), 3)
    line((CX - 12, 73), (CX - 7, 91), (48, 46, 50), 2)

    # Двигатель: сверху виден только боками из-под бака/сиденья + рёбра.
    pygame.draw.rect(s, (150, 154, 162), (24, 58, 24, 20), border_radius=5)
    pygame.draw.rect(s, metal_dark, (24, 58, 24, 20), 2, border_radius=5)
    for yy in (63, 67, 71, 75):
        line((27, yy), (45, yy), metal_dark, 1)
    # Подножки торчат ВБОК от двигателя (в top-down — поперечные планки).
    poly([(15, 70), (28, 68), (28, 73), (16, 75)], (34, 34, 38), (16, 16, 18), 1)
    poly([(57, 70), (44, 68), (44, 73), (56, 75)], (34, 34, 38), (16, 16, 18), 1)
    line((17, 70), (27, 69), metal, 1)
    line((55, 70), (45, 69), metal, 1)

    # Крылья над колёсами: сверху это ЦЕНТРАЛЬНАЯ полоса поверх шины,
    # шина выглядывает по бокам и концами спереди/сзади крыла.
    poly([(36, 12), (41, 17), (41, 25), (36, 28), (31, 25), (31, 17)],
         red, outline_red)
    line((34, 15), (34, 24), bright_red, 2)
    poly([(36, 99), (42, 93), (42, 85), (36, 82), (30, 85), (30, 93)],
         red, outline_red)
    line((33, 86), (33, 96), bright_red, 2)
    # Номерной щиток спереди — тоже ребром: тонкая поперечная планка на
    # вилке перед рулём, а не белый квадрат «на камеру».
    pygame.draw.rect(s, (238, 238, 240), (30, 23, 12, 4), border_radius=2)
    pygame.draw.rect(s, metal_dark, (30, 23, 12, 4), 1, border_radius=2)

    # Перья передней вилки: две ТОНКИЕ трубки от оси к траверсе по краям
    # шины (толстые серебристые колонки только закрывали бы чёрную шину).
    for x_axle, x_top in ((29, 31), (43, 41)):
        line((x_axle, 18), (x_top, 34), metal_dark, 3)
        line((x_axle, 18), (x_top, 34), metal, 1)

    # Радиаторные щитки (пластик мотокросса): крылья расходятся к баку.
    poly([(31, 34), (16, 46), (17, 60), (28, 62), (30, 48)], plastic, outline_red)
    poly([(41, 34), (56, 46), (55, 60), (44, 62), (42, 48)], plastic, outline_red)
    line((19, 49), (20, 58), bright_red, 2)
    line((53, 49), (52, 58), bright_red, 2)
    for bx, by in ((24, 53), (23, 57), (48, 53), (49, 57)):
        pygame.draw.circle(s, dark_red, (bx, by), 1)
    for bx, by in ((27, 42), (45, 42)):
        pygame.draw.circle(s, metal_dark, (bx, by), 1)

    # Боковые панели под сиденьем (задний пластик по бокам сиденья).
    poly([(29, 68), (21, 78), (22, 93), (28, 97), (30, 84)], plastic, outline_red)
    poly([(43, 68), (51, 78), (50, 93), (44, 97), (42, 84)], plastic, outline_red)
    pygame.draw.circle(s, dark_red, (25, 85), 1)
    pygame.draw.circle(s, dark_red, (47, 85), 1)

    # Выхлоп справа: труба от двигателя назад + глушитель капсулой вдоль
    # езды на правом борту, чёрный наконечник — поперечной полосой у края.
    line((45, 62), (51, 78), metal_dark, 7)
    line((45, 62), (51, 78), (196, 200, 206), 4)
    line((51, 78), (51, 86), metal_dark, 7)
    line((51, 78), (51, 86), (196, 200, 206), 4)
    capsule((46, 80, 11, 28), (184, 188, 196), metal_dark)
    line((50, 85), (50, 101), metal_light, 2)
    line((47, 103), (56, 103), metal_dark, 3)
    capsule((48, 105, 7, 3), (70, 74, 80))

    # Сиденье: длинная узкая лента от бака к заднему крылу (бак накроет
    # её передний конец, когда будет нарисован ниже).
    poly([(30, 56), (42, 56), (40, 92), (32, 92)], seat_col, (24, 18, 16))
    for yy, x0, x1 in ((72, 31, 41), (84, 32, 40)):
        line((x0, yy), (x1, yy), (92, 64, 46), 1)

    # Топливный бак: сверху видна его широкая «крышка» каплей от руля
    # к сиденью; крышка бензобака смотрит ВВЕРХ — кружок тут уместен.
    poly([(36, 28), (48, 40), (47, 63), (36, 68), (25, 63), (24, 40)],
         red, outline_red)
    line((31, 38), (30, 56), (246, 120, 70), 2)
    line((42, 42), (41, 55), dark_red, 1)
    pygame.draw.circle(s, (130, 30, 24), (36, 44), 3)
    pygame.draw.circle(s, (80, 18, 16), (36, 44), 3, 1)

    # Траверса + руль ПОВЕРХ бака спереди: поперечная труба с изгибом
    # назад к ручкам (вверху кадра «назад» — это вниз, +Y по байку).
    pygame.draw.rect(s, metal_dark, (29, 32, 14, 4), border_radius=2)
    line((20, 34), (52, 34), (64, 64, 70), 4)
    line((20, 34), (13, 40), (64, 64, 70), 4)
    line((52, 34), (59, 40), (64, 64, 70), 4)
    line((12, 41), (20, 35), (24, 22, 26), 6)   # ручки (грипсы)
    line((60, 41), (52, 35), (24, 22, 26), 6)
    pygame.draw.circle(s, (24, 22, 26), (12, 41), 3)
    pygame.draw.circle(s, (24, 22, 26), (60, 41), 3)
    pygame.draw.circle(s, metal_dark, (36, 34), 2)
    pygame.draw.circle(s, metal_light, (36, 34), 1)
    _PITBIKE_BASE = s
    return s


def _race_ring_points() -> list[pygame.Vector2]:
    """Золотые кольца гонки по порядку: большой прямоугольный круг вокруг арены.

    Старт/финиш — у сарая. Порядок: ЮВ-угол → СВ → СЗ → ЮЗ → обратно к сараю.
    """
    shed = shed_rect()
    start = pygame.Vector2(shed.centerx, shed.bottom + 190.0)
    return [
        pygame.Vector2(1600.0, 1980.0),    # юго-восток (низ участка)
        pygame.Vector2(1740.0, -1320.0),   # северо-восток (восточная сторона, мимо грядок)
        pygame.Vector2(-1740.0, -1320.0),  # северо-запад (север, над ареной)
        pygame.Vector2(-1740.0, 1980.0),   # юго-запад (западная сторона)
        start,                             # финиш у сарая
    ]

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


class StoryDay2Scene(BaseScene):
    # Описание цели «Встать на арену»: и в панели заданий, и в нижней строке-подсказке.
    ARENA_GOAL_HINT = _DAY2_ARENA_HINT
    name = "story_day2"
    opaque_bg = True

    PLAYER_SPEED = 320.0
    PLAYER_RADIUS = 16.0
    PICK_RADIUS = 110.0

    def __init__(self, app, on_done=None) -> None:
        super().__init__(app, title="Сюжет — день 2", on_back=app.go_main_menu)
        self.esc_to_back = False
        self.on_done = on_done
        self._day_completed = False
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
        # День 2: грядки ещё со вчера вскопаны, растения уже выросли (3-я стадия).
        # Осталось полить (вода кончится в тазике) и собрать урожай.
        _n_beds = len(bed_rects())
        self.dug: set[int] = set(range(_n_beds))
        self.watered: set[int] = set()               # какие грядки уже политы
        self.water_charges = 0                       # воды в ведре (одно ведро = 2 грядки)
        self.basin_fills = 0                         # сколько раз набирали воду (2 = тазик пуст)
        self.basin_empty = False                     # тазик опустел после 2-го набора
        self.growing: dict[int, float] = {i: -100.0 for i in range(_n_beds)}
        self.harvested: set[int] = set()             # грядки, с которых урожай уже собран
        self.held_crops: list[str] = []              # растения в руках (макс. 2, ведро с ними не держат!)
        self.crates_filled = 0                       # ящиков у сарая собрано (цель — 4)
        self.deposited_crops: list[str] = []         # что уже лежит в ящиках (для спрайтов)
        self.phase = "farm"
        # Цели выполняются СТРОГО по очереди — следующая открывается только после текущей.
        self.goal_order = ("bucket", "water", "harvest", "crates", "bike", "race", "arena")
        self.goal_index = 0
        self._shed_step = 0
        self._shed_t = 0.0
        self._shed_mode = "bucket"       # "bucket" — достаём ведро (2 с внутри), "bike" — питбайк (3 с)
        self._shed_inside_dur = 2.0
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

        # --- Сергей в СИЛЬНОЙ форме ЖДЁТ на арене, но до конца гонки его НЕ видно:
        # он появляется только когда димас паркует питбайк у сарая после гонки. ---
        self.sergey_present = False
        self.sergey_pos = pygame.Vector2(0.0, -420.0)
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
            dict(id="bucket", pos=pygame.Vector2(gx + 110, gy), taken=True, charges=0),
        ]
        self.held_tool: str | None = None

        # --- Питбайк и гонка ---
        self.bike_available = False
        self.bike_pos = pygame.Vector2(gx + 110.0, gy + 210.0)
        self.bike_vel = pygame.Vector2(0.0, 0.0)
        self.bike_heading = math.pi / 2.0    # 0 = север; стартуем лицом на восток к первому кольцу
        self.mounted = False
        self.race_active = False
        self.countdown_t = 0.0
        self.race_time = 0.0
        self.race_lap = 1
        self.race_rings = _race_ring_points()
        self.ring_index = 0
        self.ejected = False
        self.eject_t = 0.0
        self.eject_vel = pygame.Vector2(0.0, 0.0)
        self.eject_spin = 0.0
        self.crash_phrase = ""
        self.crash_phrase_t = 0.0
        self.finish_banner_t = 0.0
        self._bike_rot_cache: dict = {}
        # Следы колёс остаются на траве до конца дня. Храним мировые отрезки,
        # чтобы камера могла свободно двигаться, а след не «прилипал» к экрану.
        self.bike_trails: list[dict] = []
        self._last_trail_point: pygame.Vector2 | None = None
        self._trail_layer: pygame.Surface | None = None
        self._trail_visible: list[dict] = []
        self._rng = _random.Random()
        # Субтитры «ГАЗЯВЫ» — ТОЛЬКО по-русски, уважают show_subtitles/subtitle_size.
        # Файла может не быть в сборке — рендерер тогда просто пуст (без падений).
        self.race_subtitles = SubtitleRenderer(
            app.fonts, app.settings, _asset("music", "ГАЗЯВА.txt"), single_line=True,
            loop_duration=getattr(app.music, "gazyava_duration", None))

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
        self.camera.update_zoom(dt, inp)
        if self.paused:
            self._update_pause(dt, inp)
            return
        if self.dialogue.active:
            # Пока идёт разговор, димас стоит: иначе флаг `player_moving`, оставшийся с
            # последнего кадра (например, после сюжетного боя), крутит анимацию ходьбы на месте.
            self.player_moving = False
            if self.phase == "sergey":
                self._face_sergey()
            self.dialogue.update(dt, inp)
            return

        if inp.esc_pressed():
            self._open_pause()
            return

        if self.finish_banner_t > 0.0:
            self.finish_banner_t = max(0.0, self.finish_banner_t - dt)

        if self.phase == "black":
            self.black_t += dt
            if self.black_t > 1.6:
                self._complete_day()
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

        # --- Гонка: питбайк едет сам (курсор тут ни при чём — направление по движению) ---
        if self.phase in ("race", "race_countdown"):
            self._update_race(dt, inp, b)
            focus = self.bike_pos if (self.mounted or self.ejected) else self.player_pos
            self.camera.center += (focus - self.camera.center) * min(1.0, 6.0 * dt)
            return

        # Движение: (во время сближения Сергея — игрок НЕ двигается)
        can_move = self.phase != "sergey"
        mv = inp.movement_vector(b) if can_move else pygame.Vector2()
        self.player_moving = mv.length_squared() > 0.01
        if self.player_moving:
            self.player_pos += mv.normalize() * self.PLAYER_SPEED * dt
        self._keep_inside_plot()
        self._collide()

        # Поворот к курсору... но В КАТСЦЕНЕ (Сергей подходит и говорит) димас
        # смотрит именно на Сергея, а не крутится курсором или спиной к нему.
        if self.phase == "sergey":
            self._face_sergey()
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
                # Сергей уже ЖДЁТ на арене в сильной форме — просто подходит к димасу.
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
            ["day2_pause_resume", "day2_pause_restart", "day2_pause_settings", "day2_pause_menu"])
        self.app.sounds.play_synth("ui_back", volume=0.8)

    def _close_pause(self) -> None:
        self.paused = False
        self.app.music.resume()

    def _restart_day(self) -> None:
        from game.game.day2 import StoryDay2Scene
        self.app.set_scene(StoryDay2Scene(self.app, on_done=self.on_done))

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

    def _collide(self, pos: pygame.Vector2 | None = None, radius: float | None = None) -> bool:
        """Твёрдые объекты: деревья кольца, дом, сарай, подвал, забор, бочки.

        Работает с произвольной точкой (игрок или питбайк); возвращает True,
        если точку хоть раз вытолкнуло — для гонки это сигнал столкновения.
        """
        if pos is None:
            pos = self.player_pos
        r = self.PLAYER_RADIUS if radius is None else float(radius)
        hit = False
        for pr in self.arena.props:
            if not pr.solid:
                continue
            d = pos - pygame.Vector2(pr.x, pr.y)
            dist = d.length()
            need = r + pr.radius
            if 0.0 < dist < need:
                pos.update(pr.x, pr.y)
                pos += d.normalize() * need
                hit = True
        # Дом / сарай / подвал / тазик — прямоугольники
        from game.game.house import basement_rect, house_world_rect
        for rect in (house_world_rect(), shed_rect(), basement_rect(), basin_rect()):
            rr = rect.inflate(r, r)
            if rr.collidepoint(pos):
                hit = True
                # Выталкиваем по ближайшей стороне
                dx_l = pos.x - rr.left
                dx_r = rr.right - pos.x
                dy_t = pos.y - rr.top
                dy_b = rr.bottom - pos.y
                m = min(dx_l, dx_r, dy_t, dy_b)
                if m == dx_l:
                    pos.x = rr.left
                elif m == dx_r:
                    pos.x = rr.right
                elif m == dy_t:
                    pos.y = rr.top
                else:
                    pos.y = rr.bottom
        return hit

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
        """Ведро ещё в сарае (димас его ещё не выносил)? (имя — как в Дне 1)"""
        return all(t["taken"] for t in self.ground_tools)

    def _bucket_in_shed(self) -> bool:
        return self._tools_in_shed()

    def _ground_bucket(self) -> dict | None:
        """Ведро, лежащее на земле (не в сарае и не в руках)."""
        return next((t for t in self.ground_tools
                     if t["id"] == "bucket" and not t["taken"]), None)

    def _hands_empty_for_bucket(self) -> bool:
        """Ведро можно взять, только если руки реально пусты (без растений!)."""
        return self.held_tool is None and not self.held_crops

    def _tool_name(self, tid: str) -> str:
        spec = next((x for x in TOOLS if x["id"] == tid), None)
        return spec["name"] if spec is not None else "предмет"

    def _near_shed_door(self) -> bool:
        shed = shed_rect()
        door = pygame.Vector2(shed.centerx, shed.bottom)
        return self.player_pos.distance_to(door) < 260.0

    def _start_shed_autopilot(self, mode: str = "bucket") -> None:
        """Димас сам заходит в сарай и возвращается с добычей. Потом управление обратно.

        `mode="bucket"`: внутри 2 секунды, выходит только с ведром.
        `mode="bike"`: внутри 3 секунды, выходит с питбайком и оставляет его у сарая.
        """
        self._shed_mode = mode
        self._shed_inside_dur = 3.0 if mode == "bike" else 2.0
        self._set_phase("shed")
        self._shed_step = 0
        self._shed_t = 0.0
        self.player_hidden = False
        self.app.sounds.play_synth("ui_click", volume=0.7)

    def _update_shed(self, dt: float) -> None:
        """Автопилот: вход → внутри (2 с ведро / 3 с питбайк) → выход → добыча на земле."""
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
            if self._shed_t > float(getattr(self, "_shed_inside_dur", 2.0)):
                self.player_hidden = False
                self._shed_step = 2
                self._shed_t = 0.0
        elif self._shed_step == 2:
            # Выходим из сарая и идём к земле (с питбайком — ведём его к месту парковки)
            if getattr(self, "_shed_mode", "bucket") == "bike":
                target = pygame.Vector2(gx + 110.0, gy + 210.0)
            else:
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
            # Добыча — на землю перед сараем
            self.player_moving = False
            if self._shed_t > 0.6:
                if getattr(self, "_shed_mode", "bucket") == "bike":
                    shed = shed_rect()
                    self.bike_pos.update(shed.x + 230.0, shed.bottom + 360.0)
                    self.bike_vel.update(0.0, 0.0)
                    self.bike_heading = math.pi / 2.0
                    self.bike_available = True
                    self._set_phase("farm")
                    # Цель «питбайк» закрыта самой добычей; дальше — гонка (E у байка).
                    self._complete_goal("bike")
                else:
                    for t in self.ground_tools:
                        t["taken"] = False
                    # Цель «ведро» закроется, когда игрок реально его подберёт.
                    self._set_phase("farm")
                self.app.sounds.play_synth("ui_toggle", volume=0.8)

    def _interact(self) -> None:
        """E — действие у объекта. Порядок проверок важен (руки — строго по правилам)."""
        goal = self._current_goal()

        # 0) Гонка: сесть на питбайк / начать гонку / пересесть после вылета.
        # Пока димас едет или ещё летит после вылета, наземные действия
        # (подбор ведра, грядки, сарай) заблокированы. После завершения
        # вылета он снова на земле, и обычные взаимодействия возвращаются.
        if self.mounted or self.phase == "race_countdown" or self.ejected:
            return
        if self.phase == "race":
            if self.player_pos.distance_to(self.bike_pos) < 140.0:
                self.mounted = True
                self.player_moving = False
                self._last_trail_point = pygame.Vector2(self.bike_pos)
                self.app.sounds.play_synth("ui_click", volume=0.8)
                return
        if self.phase == "farm" and self.bike_available and goal == "race":
            if self.player_pos.distance_to(self.bike_pos) < 140.0:
                self._start_race()
                return

        # 1) Сарай: урожай в ящики (БЕЗ входа внутрь) — приоритетнее всего у сарая.
        if self.held_crops and self._near_shed_door():
            self._deposit_crops()
            return
        # 2) Сарай: автопилот за ведром (цель «bucket»).
        if goal == "bucket" and self._bucket_in_shed() and self._near_shed_door():
            self._start_shed_autopilot("bucket")
            return
        # 3) Сарай: автопилот за питбайком (цель «bike», ящики уже полны).
        if goal == "bike" and self.crates_filled >= CRATES_GOAL \
                and not self.held_crops and self._near_shed_door():
            self._start_shed_autopilot("bike")
            return

        beds_all = bed_rects()
        _best_i0, _best_d0 = None, 150.0
        for _i, _bed in enumerate(beds_all):
            _d = self.player_pos.distance_to(pygame.Vector2(_bed.centerx, _bed.centery))
            if _d < _best_d0:
                _best_i0, _best_d0 = _i, _d

        # 4) Ведро на земле — ТОЛЬКО пустыми руками и без растений в руках.
        #    (Баг «растение + предмет в руках» конструктивно невозможен.)
        #    Нюанс: ведро, брошенное у грядки (G перед сбором), не должно перехватывать
        #    E у самой грядки — выигрывает БЛИЖАЙШИЙ объект.
        gt = self._nearest_ground_tool()
        _bed_wins = (_best_i0 is not None and goal in ("water", "harvest")
                     and (gt is None or _best_d0 < self.player_pos.distance_to(gt["pos"])))
        if gt is not None and not _bed_wins:
            if not self._hands_empty_for_bucket():
                self.app.sounds.play_synth("ui_error", volume=0.5, cooldown=0.2)
                return
            gt["taken"] = True
            self.held_tool = gt["id"]
            self.water_charges = int(gt.get("charges", 0)) if gt["id"] == "bucket" else 0
            self.app.sounds.play_synth("ui_click", volume=0.8)
            if goal == "bucket":
                self._complete_goal("bucket")
            return

        beds = bed_rects()
        # 5) Тазик с водой (День 2: воду можно набрать ДВА раза; после 2-го — пустой).
        basin = basin_rect()
        if self.player_pos.distance_to(pygame.Vector2(basin.centerx, basin.centery)) < 150.0:
            if goal == "water" and self.held_tool == "bucket" and not self.basin_empty \
                    and self.water_charges < 2:
                self.water_charges = 2
                self.basin_fills += 1
                if self.basin_fills >= BASIN_MAX_FILLS:
                    self.basin_empty = True   # второй набор — и в тазике пусто (спрайты 0098+0099)
                self.app.sounds.play_synth("ui_toggle", volume=0.8)
            else:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            return

        # 6) Грядки: полив (цель «water») / сбор урожая (цель «harvest»).
        best_i, best_d = None, 150.0
        for i, bed in enumerate(beds):
            d = self.player_pos.distance_to(pygame.Vector2(bed.centerx, bed.centery))
            if d < best_d:
                best_i, best_d = i, d
        if best_i is not None:
            if goal == "water":
                if self.held_tool == "bucket" and self.water_charges > 0 \
                        and best_i in self.dug and best_i not in self.watered:
                    self.watered.add(best_i)
                    self.water_charges -= 1
                    self.app.sounds.play_synth("ui_toggle", volume=0.7)
                    if len(self.watered) >= len(beds):
                        self._complete_goal("water")
                else:
                    self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
                return
            if goal == "harvest":
                # Руки: ведро держать нельзя (положи G), больше 2 растений — тоже нельзя.
                if self.held_tool is not None or len(self.held_crops) >= MAX_HELD_CROPS:
                    self.app.sounds.play_synth("ui_error", volume=0.5, cooldown=0.2)
                    return
                if best_i in self.harvested:
                    self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
                    return
                self.harvested.add(best_i)
                self.held_crops.append(CROPS[best_i % len(CROPS)])
                self.app.sounds.play_synth("ui_click", volume=0.8)
                if len(self.harvested) >= len(beds):
                    self._complete_goal("harvest")
                return
            self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            return
        self.app.sounds.play_synth("ui_error", volume=0.35, cooldown=0.2)

    def _deposit_crops(self) -> None:
        """Сложить растения в ящики у сарая (димас НЕ заходит внутрь)."""
        n = len(self.held_crops)
        if n <= 0:
            return
        self.deposited_crops.extend(self.held_crops)
        self.held_crops = []
        self.crates_filled = min(CRATES_GOAL, self.crates_filled + n)
        self.app.sounds.play_synth("ui_toggle", volume=0.85)
        if self.crates_filled >= CRATES_GOAL and self._current_goal() == "crates":
            self._complete_goal("crates")

    def _drop_held(self) -> None:
        """G — выложить ВЕДРО на землю. Растения из рук выкинуть НЕЛЬЗЯ."""
        if self.mounted or self.phase == "race_countdown" or self.ejected:
            return  # во время езды и вылета руки заняты, ничего на землю не выкладываем
        if self.held_crops:
            # Урожай не выкидывается: только в ящики у сарая.
            self.app.sounds.play_synth("ui_error", volume=0.45, cooldown=0.2)
            return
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
        """Текущий ШАГ сюжета Дня 2 — «куда идти» и «что делать» одним словарём (как в Дне 1).

        Ключи: `pos` — куда указывать, `label` — подпись у стрелки, `reach` — радиус
        «достаёшь», `step`/`steps` — номер шага внутри цели, `title`/`hint` — текст.
        """
        goal = self._current_goal()
        if goal is None:
            return None
        beds_n = len(bed_rects())
        shed = shed_rect()
        door_pos = pygame.Vector2(shed.centerx, shed.bottom)

        if goal == "bucket":
            if self._bucket_in_shed():
                return dict(key="shed", step=1, steps=2, title="Сходи в сарай",
                            hint="Подойди к двери сарая и нажми E — димас сам сходит за ведром",
                            pos=door_pos, label="Сарай", reach=260.0)
            bucket = self._ground_bucket()
            if bucket is not None:
                return dict(key="pick_bucket", step=2, steps=2, title="Возьми ведро",
                            hint="Подбери ведро с земли (E) — оно одно, ничего больше брать не надо",
                            pos=pygame.Vector2(bucket["pos"]), label="Ведро",
                            reach=float(self.PICK_RADIUS))
            return None

        if goal == "water":
            if self.held_tool != "bucket":
                bucket = self._ground_bucket()
                return dict(key="pick_bucket", step=1, steps=3, title="Возьми ведро",
                            hint="Подбери ведро с земли (E)",
                            pos=pygame.Vector2(bucket["pos"]) if bucket is not None else None,
                            label="Ведро", reach=float(self.PICK_RADIUS))
            if self.water_charges <= 0:
                basin = basin_rect()
                left = "" if self.basin_empty else f" (наборов в тазике осталось: {max(0, BASIN_MAX_FILLS - self.basin_fills)})"
                return dict(key="fill", step=2, steps=3, title="Набери воды в тазике",
                            hint=f"Подойди к тазику и нажми E — одного ведра хватает на 2 грядки{left}",
                            pos=pygame.Vector2(basin.centerx, basin.centery),
                            label="Тазик", reach=150.0)
            pos = self._nearest_bed_pos([i for i in range(beds_n) if i not in self.watered])
            return dict(key="water", step=3, steps=3, title="Полей грядки",
                        hint=f"Полей грядки: {len(self.watered)}/{beds_n} — в ведре вода ещё на {self.water_charges}",
                        pos=pos, label="Грядка", reach=150.0)

        if goal == "harvest":
            if self.held_tool is not None:
                bucket = self._ground_bucket()
                return dict(key="drop_bucket", step=1, steps=3, title="Положи ведро",
                            hint="Руки нужны под урожай: положи ведро на землю (G)",
                            pos=pygame.Vector2(bucket["pos"]) if bucket is not None else pygame.Vector2(self.player_pos),
                            label="Ведро", reach=float(self.PICK_RADIUS))
            if len(self.held_crops) >= MAX_HELD_CROPS:
                return dict(key="deposit", step=2, steps=3, title="Отнеси к сараю",
                            hint=f"Руки полны ({MAX_HELD_CROPS} растения) — к сараю и нажми E: сложишь в ящики",
                            pos=door_pos, label="Сарай", reach=260.0)
            pos = self._nearest_bed_pos([i for i in range(beds_n) if i not in self.harvested])
            return dict(key="harvest", step=3, steps=3, title="Собери урожай",
                        hint=f"Собери урожай: {len(self.harvested)}/{beds_n} — подойди к грядке и нажми E (в руках макс. {MAX_HELD_CROPS})",
                        pos=pos, label="Грядка", reach=150.0)

        if goal == "crates":
            return dict(key="deposit", step=1, steps=1, title="Сложи в ящики",
                        hint=f"Ящиков собрано: {self.crates_filled}/{CRATES_GOAL} — у сарая нажми E",
                        pos=door_pos, label="Сарай", reach=260.0)

        if goal == "bike":
            return dict(key="shed_bike", step=1, steps=1, title="Достань питбайк",
                        hint="Ящики полны! Подойди к сараю и нажми E — димас сходит за питбайком",
                        pos=door_pos, label="Сарай", reach=260.0)

        if goal == "race":
            if self.phase in ("race", "race_countdown"):
                nxt = self.race_rings[self.ring_index] if self.race_rings else self.bike_pos
                return dict(key="ring", step=1, steps=1, title=f"Гонка · круг {self.race_lap}/{RACE_LAPS}",
                            hint="Проезжай золотые кольца по порядку. 3 круга — и финиш у сарая! Space — занос",
                            pos=pygame.Vector2(nxt), label="Кольцо", reach=140.0)
            return dict(key="mount_bike", step=1, steps=1, title="На питбайк — и гонка!",
                        hint="Подойди к питбайку и нажми E, чтобы начать гонку. W — газ, S — тормоз, A/D — руль, Space — занос",
                        pos=pygame.Vector2(self.bike_pos), label="Питбайк", reach=140.0)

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

    # ------------------------------------------------------------------ гонка
    def _bike_heading_vec(self) -> pygame.Vector2:
        """Вектор направления питбайка: heading=0 — север (вверх)."""
        return pygame.Vector2(math.sin(self.bike_heading), -math.cos(self.bike_heading))

    def _start_race(self) -> None:
        """E у питбайка: посадка, песня «ГАЗЯВА» с 00:10.76 и обратный отсчёт.

        До светофорa (5-я секунда) байк заблокирован; зелёный — и можно ехать.
        """
        self._set_phase("race_countdown")
        self.countdown_t = 0.0
        self.mounted = True
        self.ejected = False
        self.race_active = True
        self.race_time = 0.0
        self.race_lap = 1
        self.ring_index = 0
        self.bike_vel.update(0.0, 0.0)
        self._last_trail_point = None
        self.player_pos.update(self.bike_pos.x, self.bike_pos.y)
        self.player_moving = False
        self.app.music.start_gazyava_music()
        self.app.sounds.play_synth("ui_toggle", volume=0.9)

    def _update_race(self, dt: float, inp, bindings: dict) -> None:
        """Гонка: отсчёт → езда с заносами → кольца/круги; вылет при столкновении."""
        self.app.music.update(dt)
        if self.crash_phrase_t > 0.0:
            self.crash_phrase_t = max(0.0, self.crash_phrase_t - dt)

        if self.phase == "race_countdown":
            self.countdown_t += dt
            self.player_pos.update(self.bike_pos.x, self.bike_pos.y)
            if self.countdown_t >= TRAFFIC_LIGHT_AT:
                self._set_phase("race")
                self.app.sounds.play_synth("ui_toggle", volume=1.0)
            return

        self.race_time += dt
        if self.ejected:
            self._update_eject(dt)
            self._slide_bike(dt)
            return

        if self.mounted:
            self._update_bike(dt, inp)
            self.player_pos.update(self.bike_pos.x, self.bike_pos.y)
            if not self.ejected:
                self._check_rings()
            return

        # На земле после вылета: идём к байку пешком и садимся снова (E — в _interact).
        self._slide_bike(dt)
        mv = inp.movement_vector(bindings)
        self.player_moving = mv.length_squared() > 0.01
        if self.player_moving:
            self.player_pos += mv.normalize() * self.PLAYER_SPEED * dt
            self.player_aim = mv.normalize()
            self.player_dir = ("right" if self.player_aim.x > 0 else "left") \
                if abs(self.player_aim.x) > abs(self.player_aim.y) * 1.15 \
                else ("down" if self.player_aim.y > 0 else "up")
        self._keep_inside_plot()
        self._collide()

    def _update_bike(self, dt: float, inp) -> None:
        """Физика питбайка: газ/тормоз/руль, занос на Space, столкновения — в вылет."""
        fwd = self._bike_heading_vec()
        speed_fwd = self.bike_vel.dot(fwd)

        # Клавиши: WASD/стрелки — через scancode (раскладка не важна).
        up = inp.scancode_down(pygame.KSCAN_W) or inp.scancode_down(pygame.KSCAN_UP)
        down = inp.scancode_down(pygame.KSCAN_S) or inp.scancode_down(pygame.KSCAN_DOWN)
        left = inp.scancode_down(pygame.KSCAN_A) or inp.scancode_down(pygame.KSCAN_LEFT)
        right = inp.scancode_down(pygame.KSCAN_D) or inp.scancode_down(pygame.KSCAN_RIGHT)
        # Shift здесь зарезервирован для отдаления камеры; занос — только Space.
        drift = inp.scancode_down(pygame.KSCAN_SPACE)

        if up:
            speed_fwd = min(BIKE_MAX_SPEED, speed_fwd + BIKE_ACCEL * dt)
        if down:
            if speed_fwd > 20.0:
                speed_fwd = max(0.0, speed_fwd - BIKE_BRAKE * dt)
            else:
                speed_fwd = max(-BIKE_REVERSE_MAX, speed_fwd - BIKE_ACCEL * 0.55 * dt)
        if not up and not down:
            speed_fwd *= math.exp(-0.7 * dt)   # накат с сопротивлением

        # Руль: на месте байк не крутится, на скорости — тем резче.
        steer = (1.0 if right else 0.0) - (1.0 if left else 0.0)
        grip_speed = min(1.0, abs(speed_fwd) / 220.0)
        if steer != 0.0 and grip_speed > 0.02:
            turn = BIKE_STEER_RATE * steer * grip_speed * dt * (1.0 if speed_fwd >= 0 else -1.0)
            self.bike_heading += turn * (1.55 if drift else 1.0)
            fwd = self._bike_heading_vec()

        # Скорость: продольная — как задумано, поперечная гасится сцеплением (заносы!)
        lat = self.bike_vel - fwd * speed_fwd
        grip = BIKE_GRIP_DRIFT if drift else BIKE_GRIP
        lat *= math.exp(-grip * dt)
        self.bike_vel = fwd * speed_fwd + lat

        old_pos = pygame.Vector2(self.bike_pos)
        speed_before = self.bike_vel.length()
        self.bike_pos += self.bike_vel * dt

        # Столкновение: границы участка или твёрдые объекты.
        hit_bounds = False
        cx = max(PLOT_LEFT + 34.0, min(PLOT_RIGHT - 34.0, self.bike_pos.x))
        cy = max(PLOT_TOP + 34.0, min(PLOT_BOTTOM - 34.0, self.bike_pos.y))
        if cx != self.bike_pos.x or cy != self.bike_pos.y:
            hit_bounds = True
            self.bike_pos.update(cx, cy)
        hit_solid = self._collide(self.bike_pos, radius=BIKE_RADIUS)
        self._record_bike_trail(old_pos, self.bike_pos, drift=drift, speed=speed_before)
        if (hit_bounds or hit_solid) and speed_before > BIKE_CRASH_SPEED:
            self._eject_from_bike()
            return
        if hit_bounds or hit_solid:
            # Тихое касание на малой скорости: просто теряем ход.
            self.bike_vel *= 0.25
        _ = old_pos

        # Игрок на байке смотрит по ходу езды (не по курсору!)
        self.player_aim = fwd
        if abs(fwd.x) > abs(fwd.y) * 1.15:
            self.player_dir = "right" if fwd.x > 0 else "left"
        else:
            self.player_dir = "down" if fwd.y > 0 else "up"
        self.player_moving = speed_before > 30.0

    def _record_bike_trail(self, old_pos: pygame.Vector2, new_pos: pygame.Vector2,
                           *, drift: bool, speed: float) -> None:
        """Оставляет два следа заднего колеса на траве во время езды и заноса."""
        if speed < 35.0 or old_pos.distance_to(new_pos) < 2.0:
            return
        # Не плодим отрезки на каждом кадре: достаточно точки каждые ~10 px.
        if self._last_trail_point is not None \
                and self._last_trail_point.distance_to(new_pos) < 10.0:
            return
        # Начинаем отрезок от предыдущей записанной точки, а не от последнего
        # кадра: иначе на скорости между отметками остаются пропуски.
        trail_start = self._last_trail_point if self._last_trail_point is not None else old_pos
        self._last_trail_point = pygame.Vector2(new_pos)
        fwd = self._bike_heading_vec()
        side = pygame.Vector2(-fwd.y, fwd.x)
        rear_offset = 32.0
        for lateral in (-6.0, 6.0):
            a = trail_start - fwd * rear_offset + side * lateral
            b = new_pos - fwd * rear_offset + side * lateral
            self.bike_trails.append({"a": a, "b": b, "drift": bool(drift)})
        # Запаса хватает примерно на 60 тыс. px пути (больше трёх кругов);
        # ограничение нужно только как защита от бесконечной езды без финиша.
        if len(self.bike_trails) > BIKE_TRAIL_MAX:
            del self.bike_trails[:-BIKE_TRAIL_MAX]

    def _slide_bike(self, dt: float) -> None:
        """Брошенный байк катится до остановки (после вылета)."""
        if self.bike_vel.length_squared() < 25.0:
            self.bike_vel.update(0.0, 0.0)
            return
        old_pos = pygame.Vector2(self.bike_pos)
        speed_before = self.bike_vel.length()
        self.bike_pos += self.bike_vel * dt
        self.bike_vel *= math.exp(-2.2 * dt)
        self.bike_pos.x = max(PLOT_LEFT + 34.0, min(PLOT_RIGHT - 34.0, self.bike_pos.x))
        self.bike_pos.y = max(PLOT_TOP + 34.0, min(PLOT_BOTTOM - 34.0, self.bike_pos.y))
        self._collide(self.bike_pos, radius=BIKE_RADIUS)
        self._record_bike_trail(old_pos, self.bike_pos, drift=False, speed=speed_before)

    def _eject_from_bike(self) -> None:
        """Столкновение на скорости: димас вылетает, байк остаётся, сверху — случайная фраза."""
        self.mounted = False
        self.ejected = True
        self.eject_t = 0.0
        self.eject_spin = 0.0
        self.eject_vel = self.bike_vel * 0.72
        self._eject_pos = pygame.Vector2(self.bike_pos)
        self.bike_vel = self.bike_vel * 0.22
        self.crash_phrase = self._rng.choice(RACE_CRASH_PHRASES)
        self.crash_phrase_t = 3.2
        self.player_moving = False
        self.app.sounds.play_synth("sonic_boom", volume=0.8)

    def _update_eject(self, dt: float) -> None:
        self.eject_t += dt
        self.eject_spin += 560.0 * dt
        pos = getattr(self, "_eject_pos", self.player_pos)
        pos += self.eject_vel * dt
        self.eject_vel *= math.exp(-2.4 * dt)
        pos.x = max(PLOT_LEFT + 34.0, min(PLOT_RIGHT - 34.0, pos.x))
        pos.y = max(PLOT_TOP + 34.0, min(PLOT_BOTTOM - 34.0, pos.y))
        self.player_pos.update(pos.x, pos.y)
        self.player_moving = False
        if self.eject_t >= 0.85:
            self.ejected = False
            self.player_dir = "down"

    def _check_rings(self) -> None:
        """Кольцо засчитано, если проезжаем его на байке в нужном порядке."""
        if not self.race_rings or self.ring_index >= len(self.race_rings):
            return
        ring = self.race_rings[self.ring_index]
        if self.bike_pos.distance_to(ring) > RACE_RING_RADIUS:
            return
        self.ring_index += 1
        self.app.sounds.play_synth("ui_toggle", volume=0.7)
        if self.ring_index >= len(self.race_rings):
            # Круг пройден (последнее кольцо — старт у сарая)
            if self.race_lap >= RACE_LAPS:
                self._finish_race()
            else:
                self.race_lap += 1
                self.ring_index = 0

    def _finish_race(self) -> None:
        """3 круга проехали: паркуемся у сарая, музыка гаснет — и на арене появляется Сергей."""
        self.mounted = False
        self.ejected = False
        self.race_active = False
        self.bike_vel.update(0.0, 0.0)
        self.player_pos.update(self.bike_pos.x, self.bike_pos.y + 56.0)
        self.player_dir = "down"
        self.player_moving = False
        self.finish_banner_t = 4.5
        self.app.music.stop()
        self.app.music.start_story_calm_music(restart=True)
        self.app.sounds.play_synth("ui_toggle", volume=1.0)
        # Сергей в сильной форме уже на арене — с этого момента его ВИДНО.
        self.sergey_present = True
        self.sergey_pos.update(0.0, -420.0)
        self.sergey_dir = "down"
        self.companions[0]["pos"] = self.sergey_pos + pygame.Vector2(-110, 90)
        self.companions[1]["pos"] = self.sergey_pos + pygame.Vector2(110, 90)
        self._complete_goal("race")   # следующая цель «арена» сама включит фазу арены

    # ------------------------------------------------------------------ фазы
    def _set_phase(self, phase: str) -> None:
        self.phase = phase
        self.phase_t = 0.0
        # В фазах без свободного управления (разговор с Сергеем, победа, затемнение)
        # игрок стоит: анимация ходьбы не должна тянуться из предыдущей фазы.
        if phase in ("sergey", "win", "black", "shed", "race", "race_countdown"):
            self.player_moving = False

    def _face_sergey(self) -> None:
        """Во время разговора димас смотрит на Сергея, а не спиной к нему."""
        to_sergey = self.sergey_pos - self.player_pos
        if to_sergey.length_squared() < 1.0:
            return
        self.player_aim = to_sergey.normalize()
        if abs(self.player_aim.x) > abs(self.player_aim.y) * 1.15:
            self.player_dir = "right" if self.player_aim.x > 0 else "left"
        else:
            self.player_dir = "down" if self.player_aim.y > 0 else "up"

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
            self._face_sergey()
            self._start_dialogue(SERGEY_DAY2_DIALOGUE)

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
    def _complete_day(self) -> None:
        """День 2 завершён (смерть димаса по сценарию) — отмечаем пройденным и к выбору дня."""
        if self._day_completed:
            return
        self._day_completed = True
        if self.on_done is not None:
            cb = self.on_done
            self.on_done = None
            cb(2)
        else:
            self.app.story_day_completed(2)

    # ------------------------------------------------------------------ бой
    def _start_fight(self) -> None:
        """Настоящий бой Дня 2: параметры nightmare, 8 атак разом, реген 20/с,
        читы и зона сдачи отключены (см. BattleScene.scripted_death). Шансов нет."""
        self.app.start_story_fight(self, day=2)

    def on_story_fight_return(self, result: str) -> None:
        """Возврат из настоящего боя обратно на участок."""
        self.player_moving = False
        self.player_dir = "down"
        if result == "scripted_death":
            # Смерть по сценарию: ачивка на РЕАЛЬНЫЙ профиль (сюжетный бой живёт
            # в изолированной копии и тут уже заменён обратно настоящим).
            # До этого момента в бою уже сыграли труп + VHS (без экрана смерти) —
            # теперь отмечаем день пройденным и открываем выбор дня.
            # black остаётся внутренней меткой завершения сценки.
            try:
                self.app.achievements.grant("day2_scripted_death")
            except Exception:
                pass
            self._set_phase("black")
            self.black_t = 0.0
            self._complete_day()
            return
        elif result == "win":
            # Чудесная победа (не по сценарию) — тоже закрываем день, без «смертельной» ачивки.
            self._set_phase("black")
            self.black_t = 0.0
        else:
            # «abort» (пауза → на участок): Сергей ждёт, маркер в центре арены — заново в бой.
            self._set_phase("arena2")
            self.sergey_present = True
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
        self._draw_bike_trails(surf, cam, float(getattr(cam, "zoom", 1.0)) or 1.0)
        self._draw_plot_fence(surf, edges="back")
        self.arena.draw_ring(surf, cam)

        # Подсветка только БЛИЖАЙШЕЙ грядки (никогда не двух сразу):
        hilite: set[int] = set()
        cur = self._current_goal()
        if cur == "water":
            remaining = [i for i in range(len(bed_rects())) if i not in self.watered]
        elif cur == "harvest":
            remaining = [i for i in range(len(bed_rects())) if i not in self.harvested]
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
        self._draw_crates(surf)
        if self.phase in ("race", "race_countdown") or self.bike_available:
            self._draw_race_rings(surf, fm)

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
        if self.phase in ("race", "race_countdown"):
            self._draw_race_hud(surf, th, fm)
            # Субтитры песни — как в настоящем бою с Фам Суль (настройки те же!).
            self.race_subtitles.render_to(surf, self.app.music.song_time, bottom_margin=74)
        if self.crash_phrase_t > 0.0 and self.crash_phrase:
            self._draw_crash_phrase(surf, fm)
        if self.finish_banner_t > 0.0:
            self._draw_finish_banner(surf, fm)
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
            if i not in self.dug or i in self.harvested:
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
                    surf.blit(get_smooth_scaled(img, (iw, ih)), (px, py))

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
        # Жёлтой стрелкой подсвечивается только САМА цель шага (яркая над нужным предметом, бледная над остальными):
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
            surf.blit(get_smooth_scaled(img, (w, h)), (int(x - w / 2), int(y - h + bob)))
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
        # Питбайк — под игроком (тот же y; сортировка стабильна — байк нарисуется первым):
        if self.bike_available or self.phase in ("race", "race_countdown"):
            items.append((self.bike_pos.y, "bike", None))
        # Игрок (внутри сарая его не видно):
        if not self.player_hidden:
            items.append((self.player_pos.y, "player", None))
        # Сергей виден только после финиша гонки (парковка у сарая) — до того его на арене НЕТ.
        sergey_visible = bool(getattr(self, "sergey_present", False)) \
            and self.phase in ("arena", "sergey", "arena2")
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
                draw_basin(surf, cam, t=self.time, water=not self.basin_empty)
                continue
            if tag == "prop":
                pr, sx, sy = obj  # type: ignore[misc]
                # Пропсы (деревья, кусты, ящики, бочки) — в масштабе камеры: при
                # Shift-отдалении они уменьшаются вместе с землёй, а не раздуваются.
                rx = (pr.radius + 10) * z
                ry = max(2, int(rx * 0.4))
                pygame.draw.ellipse(surf, (34, 72, 34),
                                    (int(sx - rx), int(sy + 2 * z - ry), int(rx * 2), int(ry * 2)))
                im = zoom_scaled(pr.surf, z)
                r = im.get_rect(midbottom=(sx, int(round(sy + 12 * z))))
                surf.blit(im, r)
            elif tag == "bike":
                self._draw_bike_actor(surf, cam, z)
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
            im = get_smooth_scaled(self.anya_surf,
                                   (int(self.anya_surf.get_width() * z),
                                    int(self.anya_surf.get_height() * z)))
            surf.blit(im, (cx - im.get_width() // 2, cy - im.get_height()))
        else:
            im = self.app.assets.famsul_sprite_frame(self.famsul_t + i)
            iw, ih = int(im.get_width() * z), int(im.get_height() * z)
            surf.blit(get_smooth_scaled(im, (iw, ih)), (cx - iw // 2, cy - ih))

    def _draw_sergey(self, surf: pygame.Surface, cam, z: float) -> None:
        """Сергей в СИЛЬНОЙ форме (День 2): обычный боевой стикер из `assets/sergey/`
        (как в настоящем бою), а НЕ слабые пиксельки из `assets/sergey/weak/`.
        Стикер фронтальный — как у босса в бою; покачивание как в бою."""
        sx, sy = cam.world_to_screen_xy(self.sergey_pos.x, self.sergey_pos.y)
        pulse = 0.72 + 0.28 * math.sin(self.time * 5.0)
        aura_r = int(102 * z * (0.9 + 0.18 * pulse))
        aura = pygame.Surface((aura_r * 2, aura_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(aura, (255, 70, 60, int(72 * pulse)), (aura_r, aura_r), aura_r)
        pygame.draw.circle(aura, (255, 150, 70, int(105 * pulse)), (aura_r, aura_r), int(aura_r * 0.62))
        surf.blit(aura, (int(sx - aura_r), int(sy - aura_r - 34 * z)))
        im0 = strong_sergey_surface(self.app)
        if im0 is None:  # стикеры не загрузились — откат на слабый лист крупнее
            sprite = self.sergey_sprites.sprite(self.sergey_dir, self.sergey_moving, self.time)
            big = get_smooth_scaled(
                sprite, (max(1, int(sprite.get_width() * 1.22 * z)),
                         max(1, int(sprite.get_height() * 1.22 * z))))
            surf.blit(big, (sx - big.get_width() // 2, sy - big.get_height()))
            return
        bob = math.sin(self.time * 5.0) * (4.0 if self.sergey_moving else 1.5) * z
        w = max(1, int(round(im0.get_width() * z)))
        h = max(1, int(round(im0.get_height() * z)))
        im = get_smooth_scaled(im0, (w, h))
        surf.blit(im, (int(round(sx - w / 2)), int(round(sy - h + bob))))

    def _held_surfaces(self, z: float) -> list[pygame.Surface]:
        """Предметы в руках: ведро ИЛИ до 2 растений (одновременно — никогда)."""
        if self.held_tool:
            img = self._held_item_surface(z)
            return [img] if img is not None else []
        out = []
        for crop in self.held_crops[:MAX_HELD_CROPS]:
            img0 = self.kenney(CROP_ITEM_TILES[crop], 2)
            if img0 is not None:
                out.append(get_smooth_scaled(
                    img0, (max(1, int(img0.get_width() * z)), max(1, int(img0.get_height() * z)))))
        return out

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
        return get_smooth_scaled(img, (max(1, int(img.get_width() * z)),
                                       max(1, int(img.get_height() * z))))

    def _draw_player(self, surf: pygame.Surface, cam, z: float) -> None:
        """димас ботяра + предмет(ы) в руке по правилу слоёв (как в Дне 1).

        На питбайке игрок рисуется сидящим на байке (спрайт по курсу езды);
        в вылете — вращается в воздухе над тенью.
        """
        # Спрайт димаса — в мировом масштабе камеры (иначе Shift-отдаление растягивало
        # только землю и координаты, а сам игрок оставался в натуральную величину).
        sprite = zoom_scaled(
            self.app.assets.bob_sprite(self.player_dir, self.player_moving, self.time), z)
        sx, sy = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)

        if self.ejected:
            # Вылет: тень на земле, сам димас — в воздухе и крутится.
            sh_r = max(6, int(20 * z))
            pygame.draw.ellipse(surf, (30, 60, 30, 140), (int(sx - sh_r), int(sy - 4), sh_r * 2, max(4, int(9 * z))))
            hop = int(math.sin(min(1.0, self.eject_t / 0.85) * math.pi) * 42 * z)
            spun = pygame.transform.rotate(sprite, float(getattr(self, "eject_spin", 0.0)))
            surf.blit(spun, (int(sx - spun.get_width() // 2), int(sy - spun.get_height() - hop)))
            return

        if self.mounted or self.phase == "race_countdown":
            # Сидя на байке: спрайт по направлению езды, чуть выше центра байка.
            surf.blit(sprite, (sx - sprite.get_width() // 2,
                               sy - int(sprite.get_height() * 0.72)))
            return

        spr_x = sx - sprite.get_width() // 2
        spr_y = sy - sprite.get_height()

        if self.phase == "shed" and self._shed_step == 2:
            # Идёт из сарая: с ведром — ведро в руках, с питбайком — байк ведём рядом.
            surf.blit(sprite, (spr_x, spr_y))
            held = self._held_surfaces(z)
            if held:
                iw, ih = held[0].get_size()
                surf.blit(held[0], (sx + int(7 * z), sy - int(38 * z)))
            return

        held_list = self._held_surfaces(z)
        if held_list and self.player_dir == "up":
            # Предметы внутри спрайта, но НИЖЕ игрока по слою (рисуется первым):
            for k, held in enumerate(held_list):
                iw, ih = held.get_size()
                off = (k - (len(held_list) - 1) / 2.0) * (iw + 4)
                surf.blit(held, (int(sx + off - iw // 2), spr_y + int(sprite.get_height() * 0.52) - ih // 2))
            surf.blit(sprite, (spr_x, spr_y))
            return
        # Сначала игрок:
        surf.blit(sprite, (spr_x, spr_y))
        for k, held in enumerate(held_list):
            iw, ih = held.get_size()
            if self.player_dir == "down":
                off = (k - (len(held_list) - 1) / 2.0) * (iw + 4)
                surf.blit(held, (int(sx + off - iw // 2), spr_y + int(sprite.get_height() * 0.40) - ih // 2))
            elif self.player_dir == "left":
                surf.blit(held, (spr_x - iw + 6, spr_y + int(sprite.get_height() * 0.38) - k * (ih + 2)))
            else:  # right — предметы справа и отзеркалены:
                surf.blit(pygame.transform.flip(held, True, False),
                          (spr_x + sprite.get_width() - 6, spr_y + int(sprite.get_height() * 0.38) - k * (ih + 2)))

    # ------------------------------------------------------------------ гонка: объекты
    def _bike_surface(self, z: float) -> pygame.Surface:
        """Питбайк, повёрнутый по курсу езды (кэш по углу/зуму)."""
        deg = -math.degrees(self.bike_heading)   # pygame.rotate: + — против часовой
        bucket = int(round(deg / 3.0)) * 3
        key = (bucket, round(float(z), 3))
        img = self._bike_rot_cache.get(key)
        if img is None:
            base = build_pitbike_surface()
            w = max(1, int(base.get_width() * 1.15 * z))
            h = max(1, int(base.get_height() * 1.15 * z))
            scaled = get_smooth_scaled(base, (w, h))
            img = pygame.transform.rotate(scaled, float(bucket))
            if len(self._bike_rot_cache) > 180:
                self._bike_rot_cache.clear()
            self._bike_rot_cache[key] = img
        return img

    def _draw_bike_trails(self, surf: pygame.Surface, cam, z: float) -> None:
        """Тёмные следы колёс поверх травы, но под актёрами и постройками.

        Следы хранятся в мировых координатах и остаются после финиша. Раньше каждый
        кадр преобразовывали и рисовали ВСЕ сохранённые отрезки, включая тысячи
        отрезков за экраном. После трёх кругов это было основным источником просадки
        FPS именно при выходе из гонки. Сначала отсекаем отрезки по мировому прямоугольнику
        камеры: преобразование координат и ``pygame.draw.line`` нужны только для видимых.
        """
        if not self.bike_trails:
            return
        sw, sh = surf.get_size()
        z = float(z) or 1.0
        # Запас 80 экранных пикселей такой же, как у старой screen-space проверки,
        # но считается в мировых единицах, чтобы отбросить отрезки ДО преобразования.
        projection_z = float(getattr(cam, "zoom", z)) or z
        margin = 80.0 / max(abs(projection_z), 0.01)
        wx0, wy0 = cam.screen_to_world_xy(0, 0)
        wx1, wy1 = cam.screen_to_world_xy(sw, sh)
        x0, x1 = min(wx0, wx1) - margin, max(wx0, wx1) + margin
        y0, y1 = min(wy0, wy1) - margin, max(wy0, wy1) + margin
        # Переиспользуем список: при большом количестве видимых отрезков не нужно
        # заново аллоцировать 12 тыс. ссылок каждый кадр.
        visible = self._trail_visible
        visible.clear()
        for tr in self.bike_trails:
            a, b = tr["a"], tr["b"]
            if max(a.x, b.x) < x0 or min(a.x, b.x) > x1 \
                    or max(a.y, b.y) < y0 or min(a.y, b.y) > y1:
                continue
            visible.append(tr)
        if not visible:
            return

        # Полноэкранный SRCALPHA-буфер нужен для корректного alpha-blend следов.
        # Переиспользуем его: создание и очистка полноэкранной поверхности каждый кадр
        # заметны на слабом железе, особенно после долгого заезда.
        layer = self._trail_layer
        if layer is None or layer.get_size() != (sw, sh) or not (layer.get_flags() & pygame.SRCALPHA):
            layer = pygame.Surface((sw, sh), pygame.SRCALPHA)
            self._trail_layer = layer
        else:
            layer.fill((0, 0, 0, 0))
        for tr in visible:
            a, b = tr["a"], tr["b"]
            ax, ay = cam.world_to_screen_xy(a.x, a.y)
            bx, by = cam.world_to_screen_xy(b.x, b.y)
            drifting = bool(tr.get("drift"))
            # Тёмно-зелёный след заметен на траве, но не похож на дорогу.
            color = (40, 52, 34, 135 if drifting else 82)
            width = max(2, int((7 if drifting else 4) * z))
            pygame.draw.line(layer, color, (ax, ay), (bx, by), width)
        surf.blit(layer, (0, 0))

    def _draw_bike_actor(self, surf: pygame.Surface, cam, z: float) -> None:
        img = self._bike_surface(z)
        sx, sy = cam.world_to_screen_xy(self.bike_pos.x, self.bike_pos.y)
        # Тень под байком — капсулой ВДОЛЬ курса езды (между пятнами контакта
        # колёс), а не горизонтальным эллипсом при любом повороте: так байк
        # «стоит» на земле, а не парит/лежит поперёк тени.
        fwd = self._bike_heading_vec()
        cx, cy = sx + 5 * z, sy + 7 * z
        front = (cx + fwd.x * 44 * z, cy + fwd.y * 44 * z)
        rear = (cx - fwd.x * 43 * z, cy - fwd.y * 43 * z)
        layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        sw = max(4, int(20 * z))
        pygame.draw.line(layer, (30, 60, 30, 115), rear, front, sw)
        pygame.draw.circle(layer, (30, 60, 30, 115), (int(front[0]), int(front[1])), sw // 2)
        pygame.draw.circle(layer, (30, 60, 30, 115), (int(rear[0]), int(rear[1])), sw // 2)
        surf.blit(layer, (0, 0))
        surf.blit(img, (int(sx - img.get_width() // 2), int(sy - img.get_height() // 2)))

    def _draw_crates(self, surf: pygame.Surface) -> None:
        """Ящики у сарая: заполненные — со спрайтами овощей, пустые — полупрозрачный 0076."""
        z = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        shed = shed_rect()
        base_x = float(shed.centerx + 150)
        base_y = float(shed.bottom + 70)
        for i in range(CRATES_GOAL):
            key = CROP_CRATE_TILES[self.deposited_crops[i]] if i < len(self.deposited_crops) else "crate_empty"
            img = self.kenney(key, 3)
            if img is None:
                continue
            w, h = int(img.get_width() * z), int(img.get_height() * z)
            x, y = self.camera.world_to_screen_xy(base_x + i * 56.0, base_y)
            if x + w < 0 or x - w > surf.get_width() or y + h < 0 or y - h > surf.get_height():
                continue
            draw_img = get_smooth_scaled(img, (max(1, w), max(1, h)))
            if i >= len(self.deposited_crops):
                draw_img = draw_img.copy()
                draw_img.set_alpha(110)
            surf.blit(draw_img, (int(x - w // 2), int(y - h)))

    def _draw_race_rings(self, surf: pygame.Surface, fm) -> None:
        """Золотые кольца гонки на земле + пунктир трассы между ними."""
        cam = self.camera
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        if not self.race_rings:
            return
        pts = [cam.world_to_screen_xy(r.x, r.y) for r in self.race_rings]
        # Трасса: замкнутая линия через кольца (полупрозрачная разметка).
        line_surf = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        for i in range(len(pts)):
            a = pts[i]
            b = pts[(i + 1) % len(pts)]
            pygame.draw.line(line_surf, (255, 214, 110, 52), a, b, max(2, int(7 * z)))
        surf.blit(line_surf, (0, 0))
        for i, ring in enumerate(self.race_rings):
            sx, sy = pts[i]
            is_next = self.phase in ("race", "race_countdown") and i == self.ring_index
            pulse = 0.75 + 0.25 * math.sin(self.time * 6.0) if is_next else 1.0
            rx = int((58 if is_next else 48) * z * pulse)
            ry = max(4, int(rx * 0.42))
            col = (255, 205, 45) if is_next else (232, 180, 60)
            wdt = max(2, int(9 * z * (1.15 if is_next else 1.0)))
            pygame.draw.ellipse(surf, col, (int(sx - rx), int(sy - ry), rx * 2, ry * 2), wdt)
            pygame.draw.ellipse(surf, (255, 240, 170), (int(sx - rx), int(sy - ry), rx * 2, ry * 2),
                                max(1, wdt // 3))
            if i == len(self.race_rings) - 1:   # старт/финиш у сарая
                draw_text(surf, fm.current(13, bold=True), "СТАРТ", (sx, sy - ry - 10),
                          (255, 232, 120), anchor="midbottom", outline=2)

    # ------------------------------------------------------------------ гонка: HUD
    def _draw_traffic_light(self, surf: pygame.Surface, fm) -> None:
        """Светофор сверху по центру: появляется на 5-й секунде, зелёный — старт."""
        t = self.countdown_t
        if self.phase == "race_countdown" and t < TRAFFIC_LIGHT_AT - 1.0:
            left = max(0, int(math.ceil(TRAFFIC_LIGHT_AT - t)))
            draw_text(surf, fm.current(26, bold=True), f"Старт через {left}…",
                      (640, 66), (255, 232, 96), anchor="midtop", outline=3)
            return
        cx, cy = 640, 118
        box = pygame.Rect(cx - 34, cy - 74, 68, 148)
        panel = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, (14, 14, 18, 242), panel.get_rect(), border_radius=16)
        pygame.draw.rect(panel, (210, 214, 224), panel.get_rect(), 3, border_radius=16)
        if self.phase == "race_countdown":
            red_on = t >= TRAFFIC_LIGHT_AT - 1.0
            yellow_on = t >= TRAFFIC_LIGHT_AT - 0.45
            green_on = t >= TRAFFIC_LIGHT_AT
        else:
            red_on = yellow_on = False
            green_on = True
        for i, (on, col) in enumerate(((red_on, (255, 52, 52)), (yellow_on, (255, 200, 40)),
                                       (green_on, (60, 255, 110)))):
            cyy = 34 + i * 46
            pygame.draw.circle(panel, col if on else (52, 52, 58), (34, cyy), 17)
            if on:
                glow = pygame.Surface((52, 52), pygame.SRCALPHA)
                pygame.draw.circle(glow, col + (90,), (26, 26), 26)
                panel.blit(glow, (8, cyy - 26))
        surf.blit(panel, box.topleft)

    def _draw_race_hud(self, surf: pygame.Surface, th: dict, fm) -> None:
        # Панель слева сверху: круг/кольцо/время/место (участник один — место всегда 1-е).
        panel = pygame.Rect(16, 14, 330, 104)
        draw_round_panel(surf, panel, fill=th["panel"], border=(255, 205, 45), radius=14, width=3, shadow=True)
        mins = int(self.race_time // 60)
        secs = float(self.race_time - mins * 60)
        nxt = min(self.ring_index + 1, len(self.race_rings))
        draw_text(surf, fm.current(19, bold=True),
                  f"ГОНКА · круг {self.race_lap}/{RACE_LAPS}", (panel.x + 18, panel.y + 12), (255, 205, 45))
        draw_text(surf, fm.current(15),
                  f"Кольцо: {nxt}/{len(self.race_rings)} · Место: 1/1", (panel.x + 18, panel.y + 42), th["text"])
        draw_text(surf, fm.current(15), f"Время: {mins}:{secs:04.1f}",
                  (panel.x + 18, panel.y + 68), th["muted"])
        # Спидометр справа внизу.
        kmh = int(round(self.bike_vel.length() * 0.22))
        speed_panel = pygame.Rect(surf.get_width() - 168, surf.get_height() - 86, 152, 56)
        draw_round_panel(surf, speed_panel, fill=th["panel"], border=th["accent2"], radius=12, width=2, shadow=True)
        draw_text(surf, fm.current(20, bold=True), f"{kmh} км/ч",
                  (speed_panel.centerx, speed_panel.y + 9), (255, 232, 96), anchor="midtop")
        if self.phase == "race_countdown" or (self.race_active and self.race_time < 1.5):
            # Светофор: на 5-й секунде загорается зелёный — держится ещё 1.5 с и гаснет.
            self._draw_traffic_light(surf, fm)

    def _draw_crash_phrase(self, surf: pygame.Surface, fm) -> None:
        """Случайная фраза димаса над головой после вылета с питбайка."""
        sx, sy = self.camera.world_to_screen_xy(self.player_pos.x, self.player_pos.y - 95)
        self._prompt_panel(surf, sx, sy, self.crash_phrase, accent=(255, 170, 120))

    def _draw_finish_banner(self, surf: pygame.Surface, fm) -> None:
        sw, sh = surf.get_size()
        draw_text(surf, fm.current(24, bold=True),
                  "ФИНИШ! 1 место из 1 участника",
                  (sw // 2 - 60, 116), (255, 232, 96), anchor="midtop", outline=3)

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
        elif self.phase in ("race", "race_countdown"):
            if self.race_rings and self.ring_index < len(self.race_rings):
                targets.append((self.race_rings[self.ring_index], "Кольцо", 140.0, False))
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
        if self.phase not in ("farm", "arena", "race", "race_countdown"):
            return
        keys = self.goal_order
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
            title, desc = DAY2_GOALS[idx]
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
        goal = self._current_goal()
        shed = shed_rect()

        # Гонка: пересесть на байк / старт гонки. Во время езды и вылета
        # подсказок о предметах нет; после вылета они снова доступны.
        if self.mounted or self.phase == "race_countdown" or self.ejected:
            return None
        if self.phase == "race":
            if self.player_pos.distance_to(self.bike_pos) < 140.0:
                return (self.bike_pos.x, self.bike_pos.y, "E — сесть на питбайк")
        if self.phase == "farm" and self.bike_available and goal == "race":
            if self.player_pos.distance_to(self.bike_pos) < 140.0:
                return (self.bike_pos.x, self.bike_pos.y, "E — начать гонку!")
            return None

        # Сарай: в ящики / за ведром / за питбайком.
        if self._near_shed_door():
            if self.held_crops:
                return (shed.centerx, shed.bottom,
                        f"E — сложить в ящики ({len(self.held_crops)} раст.)")
            if goal == "bucket" and self._bucket_in_shed():
                return (shed.centerx, shed.y, "E — войти в сарай")
            if goal == "bike" and self.crates_filled >= CRATES_GOAL:
                return (shed.centerx, shed.y, "E — войти в сарай за питбайком")

        # Ведро на земле (но грядка вплотную — приоритет у неё, как в _interact).
        gt = self._nearest_ground_tool()
        _near_bed = None
        if goal in ("water", "harvest"):
            for _i, _bed in enumerate(bed_rects()):
                _bp = pygame.Vector2(_bed.centerx, _bed.centery)
                _bd = self.player_pos.distance_to(_bp)
                if _bd < 150.0 and (_near_bed is None or _bd < _near_bed[1]):
                    _near_bed = (_i, _bd)
            if _near_bed is not None and (gt is None or _near_bed[1] <= self.player_pos.distance_to(gt["pos"])):
                _skip_bucket_prompt = True
            else:
                _skip_bucket_prompt = False
        else:
            _skip_bucket_prompt = False
        if gt is not None and not _skip_bucket_prompt:
            if self.held_crops:
                return (gt["pos"].x, gt["pos"].y, "Сначала отнеси урожай к сараю")
            if self.held_tool is not None:
                return (gt["pos"].x, gt["pos"].y, "Ведро уже в руках")
            return (gt["pos"].x, gt["pos"].y, "E — взять ведро")

        # Тазик.
        basin = basin_rect()
        bp = pygame.Vector2(basin.centerx, basin.centery)
        if self.player_pos.distance_to(bp) < 150.0 and goal == "water":
            if self.basin_empty:
                return (basin.centerx, basin.y, "Тазик пуст — воды больше нет")
            if self.held_tool == "bucket":
                if self.water_charges < 2:
                    return (basin.centerx, basin.y, "E — набрать воды в ведро (на 2 грядки)")
                return (basin.centerx, basin.y, "В ведре уже полная вода")
            return (basin.centerx, basin.y, "Нужно ведро в руках")

        # Грядки.
        if goal == "water":
            for i, bed in enumerate(bed_rects()):
                if i in self.watered:
                    continue
                bp2 = pygame.Vector2(bed.centerx, bed.centery)
                if self.player_pos.distance_to(bp2) < 150.0:
                    if self.held_tool == "bucket":
                        if self.water_charges > 0:
                            return (bed.centerx, bed.y, "E — полить грядку")
                        return (bed.centerx, bed.y, "В ведре пусто — сходи к тазику")
                    return (bed.centerx, bed.y, "Нужно ведро с водой в руках")
        if goal == "harvest":
            for i, bed in enumerate(bed_rects()):
                if i in self.harvested:
                    continue
                bp2 = pygame.Vector2(bed.centerx, bed.centery)
                if self.player_pos.distance_to(bp2) < 150.0:
                    if self.held_tool is not None:
                        return (bed.centerx, bed.y, "Положи ведро (G) — руки нужны под урожай")
                    if len(self.held_crops) >= MAX_HELD_CROPS:
                        return (bed.centerx, bed.y, "Руки полны — отнеси урожай к сараю (E)")
                    return (bed.centerx, bed.y, "E — собрать растение")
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
            task = self._current_task()
            return str(task["hint"]) if task is not None else None
        if self.phase == "race_countdown":
            return "Гонка начнётся на зелёный свет светофора…"
        if self.phase == "race":
            if self.ejected:
                return "Вылетел! Подойди к питбайку и нажми E, чтобы сесть снова"
            if not self.mounted:
                return "Подойди к питбайку и нажми E, чтобы сесть снова"
            nxt = min(self.ring_index + 1, len(self.race_rings))
            return f"Круг {self.race_lap}/{RACE_LAPS} · кольцо {nxt}/{len(self.race_rings)} · Space — занос"
        if self.phase == "arena":
            return "Руки должны быть пусты: положи предмет (G)" if self.held_tool else self.ARENA_GOAL_HINT
        if self.phase == "arena2":
            return "Встань на жёлтый маркер в центре арены"
        return None

    def _draw_hint_bar(self, surf: pygame.Surface, th: dict, fm) -> None:
        """Нижняя строка-подсказка: справа от чипа «в руках» (длинные подсказки дня —
        гонка/урожай — переносятся в 2 строки, а не налезают на чип слева)."""
        text = self._hint_bar_text()
        if not text:
            return
        font = fm.current(14)
        sw, sh = surf.get_size()
        x0 = 372
        avail = max(240, sw - x0 - 16)
        lines = wrap_text(font, text, avail - 32)[:2]
        lh = font.get_height() + 3
        pad_y = 8
        h = lh * len(lines) + pad_y * 2
        panel = pygame.Surface((avail, h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (16, 20, 34, 190), panel.get_rect(), border_radius=10)
        pygame.draw.rect(panel, (90, 100, 130), panel.get_rect(), 1, border_radius=10)
        y = pad_y
        for ln in lines:
            img = font.render(ln, True, (232, 238, 252))
            panel.blit(img, ((avail - img.get_width()) // 2, y))
            y += lh
        surf.blit(panel, (x0, sh - h - 22))

    def _draw_held_chip(self, surf: pygame.Surface, th: dict, fm) -> None:
        """Слева внизу: что в руках (ведро ИЛИ до 2 растений — и ничего больше)."""
        if self.phase in ("black", "shed"):
            return
        icons: list[pygame.Surface] = []
        if self.mounted or self.phase == "race_countdown":
            text = "На питбайке!"
            accent = (255, 205, 120)
        elif self.held_crops:
            names = " + ".join(CROP_NAMES.get(c, c) for c in self.held_crops)
            text = f"В руках: {names} ({len(self.held_crops)}/{MAX_HELD_CROPS})"
            accent = (160, 255, 170)
            for c in self.held_crops:
                img = self.kenney(CROP_ITEM_TILES[c], 1)
                if img is not None:
                    icons.append(img)
        else:
            spec = next((x for x in TOOLS if x["id"] == self.held_tool), None) if self.held_tool else None
            if spec is not None:
                text = f"В руке: {spec['name']}" + (f" ({self.water_charges})" if spec["id"] == "bucket" and self.water_charges > 0 else "")
                tile_key = "bucket_water" if (spec["id"] == "bucket" and self.water_charges > 0) else spec["tile"]
                img = self.kenney(tile_key, 1)
                if img is not None:
                    icons.append(img)
                accent = (255, 232, 96)
            else:
                text = "Руки пусты"
                accent = (200, 208, 224)
        img = fm.current(14, bold=True).render(text, True, accent)
        icons_w = sum(i.get_width() + 4 for i in icons)
        pad_x, pad_y = 12, 8
        w = img.get_width() + pad_x * 2 + icons_w
        h = max([img.get_height()] + [i.get_height() for i in icons]) + pad_y * 2
        sh = surf.get_height()
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (16, 20, 34, 205), panel.get_rect(), border_radius=10)
        pygame.draw.rect(panel, (90, 100, 130), panel.get_rect(), 1, border_radius=10)
        tx = pad_x
        for icon in icons:
            panel.blit(icon, (tx, (h - icon.get_height()) // 2))
            tx += icon.get_width() + 4
        panel.blit(img, (tx, (h - img.get_height()) // 2))
        surf.blit(panel, (16, sh - h - 22))

    def _draw_blackout(self, surf: pygame.Surface, fm) -> None:
        a = min(1.0, self.black_t / 0.9)
        veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, int(255 * a)))
        surf.blit(veil, (0, 0))
        # В Дне 2 чёрный экран — просто затемнение после смерти по сценарию (без подписи).
