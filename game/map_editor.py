# -*- coding: utf-8 -*-
"""Секретный продвинутый редактор карт «Сергей Боссфайт» (День 3).

Открывается ТОЛЬКО из внутриигровой консоли (``mapedit`` / ``редактор`` / ``карта`` / ``editor``).
В ``help`` не выводится.

Возможности
  * Слои: несколько слоёв тайлов, у каждого видимость, замок, порядок и флаг «над объектами».
  * Сетка и свободная расстановка: с привязкой (F) тайлы ставятся по клеткам; без неё —
    свободные спрайты где угодно (масштаб, поворот, проходимость).
  * Палитра и тайлы карты — из colored_packed.png (49×22 по 16 px); прозрачный
    colored-transparent_packed.png — ТОЛЬКО для иконок/объектов на карте (load_tile_icons).
  * Проходимость каждой клетки (стена) и solid-спрайты.
  * Спавн, здоровье при появлении (полное / как было / фиксированное), начальная музыка карты.
  * Маркер Алексея Навального (assets/navalniy), зелья (7 видов как в бою).
  * Триггеры: диалог (несколько реплик: собеседник, портрет из файлов игры, текст), телепорт,
    бой, звук, смена музыки; размер, одноразовость, запуск при входе или по E.
  * Превью: ходьба, камера, закреплённая у краёв карты, диалоги по очереди, звук/музыка, телепорт.
  * JSON в assets/maps/ (формат version 3).
"""
from __future__ import annotations

import copy
import json
import math
import random
from pathlib import Path

import pygame

from game.core.config import (
    ASSETS_DIR,
    PLAYER_MANA_REGEN,
    PLAYER_MAX_HP,
    PLAYER_MAX_MANA,
    PLAYER_RADIUS,
    PLAYER_SPEED,
    SPEAKER_ANYA,
    SPEAKER_FAMSUL,
    SPEAKER_PLAYER,
    SPEAKER_SAINT,
    SPEAKER_SERGEY,
)
from game.core.utils import clamp, draw_bar, draw_round_panel, draw_text, wrap_text
from game.scenes.common import BaseScene
from game.game.dialogue_system import DialogueController
from game.ui.widgets import current_theme

# ----------------------------------------------------------------------------
# Геометрия экрана (холст 1280×720)
# ----------------------------------------------------------------------------
CANVAS_W, CANVAS_H = 1280, 720
HEADER_H = 56                            # шапка: файл, размер, превью, справка
OPTS_H = 72                              # панель опций: строка инструмента + ориентация следующей клетки
TOPBAR_H = HEADER_H + OPTS_H             # 96 — всё, что сверху
RAIL_W = 76                              # левая панель инструментов
PALETTE_X, PALETTE_W = RAIL_W, 212
MAP_X = PALETTE_X + PALETTE_W            # 288
MAP_W = 700
VIEW_Y = TOPBAR_H                        # 96
VIEW_H = CANVAS_H - VIEW_Y               # 624
INSPECTOR_X = MAP_X + MAP_W              # 988
INSPECTOR_W = CANVAS_W - INSPECTOR_X     # 292
STATUS_H = 24
WORLD_TILE = 64.0                        # мировых пикселей в тайле игры (Димас 64 px = ровно 1 тайл, как в бою)
BRUSH_SIZES = [1, 2, 3, 4, 5, 7]
BRUSH_SHAPES = [("square", "Квадрат"), ("circle", "Круг")]

# Тайлы: основной лист непрозрачный (colored_packed.png). Прозрачный лист
# (colored-transparent_packed.png) нужен ТОЛЬКО для иконок/объектов (тайлы
# категорий icon/decor/decor_solid/font), чтобы они лежали поверх пола без
# тёмного квадрата. В палитре, инспекторе и идентификаторе тайлов — всегда
# непрозрачная версия, иначе пол/стены не разобрать.
TILE_SHEET = "colored_packed.png"
TILE_SHEET_TRANSPARENT = "colored-transparent_packed.png"
GLYPH_TILE_TYPES = {"icon", "decor", "decor_solid", "font"}
TILE_SRC = 16
TILE_GAP = 0
SHEET_COLS, SHEET_ROWS = 49, 22
N_TILES = SHEET_COLS * SHEET_ROWS

MAPS_DIR = ASSETS_DIR / "maps"
FORMAT_ID = "sergey-bossfight-map"
FORMAT_VERSION = 3
AUDIO_EXTS = (".ogg", ".mp3", ".wav")
IMAGE_EXTS = (".png", ".jpg", ".jpeg")
MAP_MIN, MAP_MAX = 8, 512
MIN_TILE_PX, MAX_TILE_PX = 6, 64       # пределы зума редактора (колесо над картой)
SCROLLBAR_THICK = 14                   # толщина ползунков по краям области карты
MAX_LAYERS = 12
MAX_DIALOG_LINES = 20

TOOLS = [
    ("pencil", "Кисть", "B"),
    ("eraser", "Ластик", "E"),
    ("fill", "Заливка", "G"),
    ("rect", "Прямоуг.", "R"),
    ("picker", "Пипетка", "I"),
    ("select", "Выбор", "V"),
    ("spawn", "Спавн", "P"),
    ("navalniy", "Навальн.", "N"),
    ("trigger", "Триггер", "T"),
    ("wall", "Стены", "C"),
    ("potion", "Зелье", "O"),
    ("coin", "Монета", "U"),
    ("exit", "Выход", "X"),
]
TOOL_KEYS = {
    pygame.KSCAN_B: "pencil", pygame.KSCAN_E: "eraser", pygame.KSCAN_G: "fill",
    pygame.KSCAN_R: "rect", pygame.KSCAN_I: "picker", pygame.KSCAN_V: "select",
    pygame.KSCAN_P: "spawn", pygame.KSCAN_N: "navalniy", pygame.KSCAN_T: "trigger",
    pygame.KSCAN_C: "wall", pygame.KSCAN_O: "potion",
    pygame.KSCAN_U: "coin", pygame.KSCAN_X: "exit",
}
COIN_VALUES = [5, 10, 15, 25]
COIN_TILE = 237                    # тайл «coins» — иконка монеты (прозрачный лист)

TRIGGER_TYPES = ["dialog", "teleport", "battle", "sound", "music"]
TRIGGER_LABELS = {"dialog": "Диалог", "teleport": "Телепорт", "battle": "Бой",
                  "sound": "Звук", "music": "Музыка"}
TRIGGER_COLORS = {"dialog": (255, 220, 120), "teleport": (120, 200, 255), "battle": (255, 110, 130),
                  "sound": (150, 255, 160), "music": (220, 150, 255)}
BATTLE_MODES = ["menu", "anya", "famsul"]
ACTIVATE_MODES = ["enter", "interact"]

SPAWN_HP_MODES = [("full", "Полное"), ("keep", "Как было"), ("fixed", "Фикс.")]
POTION_KINDS = [
    ("potion", "Мана +26", "M", (80, 170, 255)),
    ("heart", "Здоровье: HP +20", "H", (240, 70, 90)),
    ("poison", "Отравление", "P", (110, 230, 110)),
    ("rainbow", "Радужное", "R", (255, 200, 110)),
    ("speed", "Скорость ×1.45", "S", (70, 150, 255)),
    ("vlad", "Влад: призыв", "V", (86, 236, 220)),
    ("teleport", "Блинк без КД", "T", (190, 96, 255)),
]
POTION_INFO = {k: (label, letter, col) for k, label, letter, col in POTION_KINDS}
NAVALNIY_ASSETS = ["1", "2", "3"]
NAVALNIY_NAME = "Алексей Навальный"

# Собеседники из игры (config.SPEAKER_*) + Навальный; цвет имени — как в диалогах игры
SPEAKERS = [SPEAKER_SERGEY, SPEAKER_PLAYER, SPEAKER_ANYA, SPEAKER_FAMSUL, SPEAKER_SAINT, NAVALNIY_NAME]
NAME_COLORS = {
    SPEAKER_SERGEY: (255, 118, 132),
    SPEAKER_PLAYER: (75, 215, 255),
    SPEAKER_ANYA: (255, 160, 210),
    SPEAKER_FAMSUL: (244, 110, 186),
    SPEAKER_SAINT: (255, 246, 170),
    NAVALNIY_NAME: (140, 220, 160),
}

# ----------------------------------------------------------------------------
# Ассеты (ленивая загрузка с кэшем на уровне модуля)
# ----------------------------------------------------------------------------
_TILES_CACHE: list[pygame.Surface] | None = None
_ICON_TILES_CACHE: list[pygame.Surface] | None = None
_MAP_TILES_CACHE: list[pygame.Surface] | None = None
_TILE_TYPES_CACHE: dict[int, str] | None = None
_NAVALNIY_CACHE: dict[str, pygame.Surface | None] | None = None
_IMG_CACHE: dict[str, pygame.Surface | None] = {}
_SPRITE_CACHE: dict = {}


def _load_sheet_tiles(filename: str) -> list[pygame.Surface]:
    tiles: list[pygame.Surface] = []
    path = ASSETS_DIR / "kenney_1-bit-pack" / "Tilesheet" / filename
    try:
        sheet = pygame.image.load(str(path)).convert_alpha()
    except (pygame.error, FileNotFoundError):
        sheet = None
    for r in range(SHEET_ROWS):
        for c in range(SHEET_COLS):
            x = c * (TILE_SRC + TILE_GAP)
            y = r * (TILE_SRC + TILE_GAP)
            sub = pygame.Surface((TILE_SRC, TILE_SRC), pygame.SRCALPHA)
            if sheet is not None:
                try:
                    sub = sheet.subsurface(pygame.Rect(x, y, TILE_SRC, TILE_SRC)).convert_alpha()
                except pygame.error:
                    pass
            tiles.append(sub)
    return tiles


def load_tiles() -> list[pygame.Surface]:
    """Непрозрачные тайлы (colored_packed.png): палитра, инспектор, идентификатор.

    Пол и стены здесь — настоящие плотные квадраты; именно этот список
    показывает «идентификатор тайлов» из консоли.
    """
    global _TILES_CACHE
    if _TILES_CACHE is None:
        _TILES_CACHE = _load_sheet_tiles(TILE_SHEET)
    return _TILES_CACHE


def load_tile_icons() -> list[pygame.Surface]:
    """Прозрачные тайлы (colored-transparent_packed.png) — ТОЛЬКО для иконок.

    Этим листом рисуются иконки/объекты поверх пола (монета №237 в HUD,
    свободные спрайты-объекты), а НЕ карта целиком.
    """
    global _ICON_TILES_CACHE
    if _ICON_TILES_CACHE is None:
        _ICON_TILES_CACHE = _load_sheet_tiles(TILE_SHEET_TRANSPARENT)
    return _ICON_TILES_CACHE


def _tile_types() -> dict[int, str]:
    """Категории тайлов из tile_definitions.json: {номер: type} (кэш на процесс)."""
    global _TILE_TYPES_CACHE
    if _TILE_TYPES_CACHE is not None:
        return _TILE_TYPES_CACHE
    out: dict[int, str] = {}
    path = ASSETS_DIR / "kenney_1-bit-pack" / "tile_definitions.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        for k, v in (raw.get("tiles") or {}).items():
            if isinstance(v, dict) and v.get("type"):
                try:
                    out[int(k)] = str(v["type"])
                except (TypeError, ValueError):
                    pass
    except (OSError, ValueError):
        out = {}
    _TILE_TYPES_CACHE = out
    return out


def load_map_tiles() -> list[pygame.Surface]:
    """Тайлы для отрисовки карты: пол/стены — непрозрачные, иконки/объекты — прозрачные.

    Один в один правило «colored-transparent только для иконок»: тайлы
    категорий icon/decor/decor_solid/font берутся прозрачной версией, всё
    остальное (floor/wall/неразабранные) — из colored_packed.png.
    """
    global _MAP_TILES_CACHE
    if _MAP_TILES_CACHE is None:
        types = _tile_types()
        icons = load_tile_icons()
        _MAP_TILES_CACHE = [
            icons[i] if types.get(i) in GLYPH_TILE_TYPES else t
            for i, t in enumerate(load_tiles())
        ]
    return _MAP_TILES_CACHE


def load_navalniy() -> dict[str, pygame.Surface | None]:
    global _NAVALNIY_CACHE
    if _NAVALNIY_CACHE is not None:
        return _NAVALNIY_CACHE
    out: dict[str, pygame.Surface | None] = {}
    folder = ASSETS_DIR / "navalniy"
    for a in NAVALNIY_ASSETS:
        p = folder / f"{a}.png"
        surf = None
        if p.exists():
            try:
                surf = pygame.image.load(str(p)).convert_alpha()
            except pygame.error:
                surf = None
        out[a] = surf
    _NAVALNIY_CACHE = out
    return out


def load_image(rel: str) -> pygame.Surface | None:
    """Картинка из assets/ (портреты собеседников). Кэшируется."""
    if not rel:
        return None
    if rel not in _IMG_CACHE:
        surf = None
        p = ASSETS_DIR / rel
        if p.exists():
            try:
                surf = pygame.image.load(str(p)).convert_alpha()
            except pygame.error:
                surf = None
        _IMG_CACHE[rel] = surf
    return _IMG_CACHE[rel]


def _list_under_assets(exts: tuple[str, ...]) -> list[str]:
    out: list[str] = []
    if ASSETS_DIR.exists():
        for p in ASSETS_DIR.rglob("*"):
            if p.suffix.lower() in exts and p.is_file():
                out.append(p.relative_to(ASSETS_DIR).as_posix())
    return sorted(out, key=lambda s: s.lower())


def list_audio_files() -> list[str]:
    return _list_under_assets(AUDIO_EXTS)


def list_image_files() -> list[str]:
    return _list_under_assets(IMAGE_EXTS)


PLAYER_PORTRAIT = "@player"                    # портрет Димаса Ботяры (игрока): строится из спрайтов игры, файла нет


def list_portrait_files() -> list[str]:
    """Портреты, которые реально используются в диалогах игры (не все картинки assets/)."""
    out = []
    for rel in list_image_files():
        name = rel.rsplit("/", 1)[-1].lower()
        if rel.startswith("navalniy/") or rel.startswith("SAINT-TRIPPLE-T/"):
            out.append(rel)
        elif rel.startswith("processed/") and ("_cut" in name or "portrait" in name) and (
                rel.startswith("processed/sergey/") or rel.startswith("processed/anya/")):
            out.append(rel)
    return out


def portrait_surface(app, rel: str) -> pygame.Surface | None:
    """Портрет для показа: файл из assets/ или портрет игрока из спрайтов игры."""
    if rel == PLAYER_PORTRAIT:
        assets = getattr(app, "assets", None)
        if assets is None:
            return None
        img = getattr(assets, "bob_big_portrait", None)
        if img is None:
            try:
                img = assets.bob_idle.get("down")
            except AttributeError:
                img = None
        return img
    return load_image(rel)


def list_map_files() -> list[str]:
    MAPS_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(p.name for p in MAPS_DIR.glob("*.json"))


def tile_name(m: dict, idx: int) -> str:
    if idx < 0:
        return "пусто"
    return m.get("tile_names", {}).get(str(idx), "") or f"тайл {idx}"


# ----------------------------------------------------------------------------
# Модель данных карты (version 3)
# ----------------------------------------------------------------------------
def _grid(w: int, h: int, fill: int) -> list[list[int]]:
    return [[fill] * w for _ in range(h)]


def default_layer(w: int, h: int, name: str = "Слой 1", tiles=None) -> dict:
    return {
        "name": name,
        "visible": True,
        "locked": False,
        "above": False,              # True — рисуется поверх игрока и объектов
        "tiles": tiles if tiles is not None else _grid(w, h, -1),
        "tile_orient": {},           # редкие повёрнутые клетки: "x,y" -> [rot, flip_x, flip_y]
        "sprites": [],               # свободные спрайты: {tile, x, y, scale, rot, solid}
    }


def default_map(w: int = 40, h: int = 23) -> dict:
    return {
        "format": FORMAT_ID,
        "version": FORMAT_VERSION,
        "name": "Локация Дня 3",
        "tile_sheet": "kenney_1-bit-pack/Tilesheet/colored_packed.png",
        "tile_size": TILE_SRC,
        "tile_gap": TILE_GAP,
        "sheet_cols": SHEET_COLS,
        "sheet_rows": SHEET_ROWS,
        "width": w,
        "height": h,
        "layers": [default_layer(w, h, "Земля")],
        "collision": _grid(w, h, 0),
        "tile_names": {},
        "spawn": {"x": 5, "y": 5},
        "spawn_hp": {"mode": "keep", "value": PLAYER_MAX_HP},
        "start_music": {"file": "", "loop": True, "stop_on_other": False},
        "tile_solid": {},
        "navalniy": [],
        "potions": [],
        "triggers": [],
        # Поля Дня 3 (подвал): монеты и выход. В редакторе не правятся, но
        # проходят сквозь загрузку/сохранение карты без потерь.
        "coins": [],
        "exit": None,
    }


def _blank_line() -> dict:
    return {"name": "", "portrait": "", "text": ""}


def _norm_line(x) -> dict:
    """Реплика диалога: старый формат (строка) или {name, portrait, text}.

    Необязательные поля `think` (мысль — подпись «(думает)») и `mood`
    (настроение говорящего для портрета) сохраняются, если заданы."""
    if isinstance(x, dict):
        line = {"name": str(x.get("name", "") or ""),
                "portrait": str(x.get("portrait", "") or ""),
                "text": str(x.get("text", "") or "")}
        if x.get("think"):
            line["think"] = True
        if x.get("mood"):
            line["mood"] = str(x.get("mood"))
        return line
    return {"name": "", "portrait": "", "text": str(x)}


def make_trigger(ttype: str, x: int, y: int, w: int, h: int) -> dict:
    t = {"type": ttype, "x": x, "y": y, "w": w, "h": h, "once": False, "activate": "enter"}
    return _fill_trigger_defaults(t)


def _fill_trigger_defaults(t: dict) -> dict:
    if t.get("type") not in TRIGGER_TYPES:
        t["type"] = "dialog"
    t["once"] = bool(t.get("once", False))
    t["activate"] = t.get("activate") if t.get("activate") in ACTIVATE_MODES else "enter"
    kind = t["type"]
    if kind == "dialog":
        if "lines" not in t:
            t["lines"] = [{"name": SPEAKER_SERGEY, "portrait": "", "text": "Привет, это День 3!"},
                          {"name": SPEAKER_PLAYER, "portrait": "", "text": "Здесь будет твой диалог."}]
        t["lines"] = [_norm_line(l) for l in t["lines"]]
    elif kind == "teleport":
        t.setdefault("target", "")
        t.setdefault("tx", t.get("x", 0))
        t.setdefault("ty", t.get("y", 0))
    elif kind == "battle":
        t.setdefault("mode", "famsul")
    elif kind in ("sound", "music"):
        t.setdefault("file", "")
        t.setdefault("loop", kind == "music")
        t.setdefault("stop_on_other", False)
    return t


def _clean_grid(src, w: int, h: int, fill: int, boolean: bool = False) -> list[list[int]]:
    out = _grid(w, h, fill)
    for y in range(h):
        for x in range(w):
            try:
                v = src[y][x]
                out[y][x] = (1 if int(v) else 0) if boolean else int(v)
            except (IndexError, TypeError, ValueError, KeyError):
                pass
    if not boolean:
        for y in range(h):
            for x in range(w):
                if not (-1 <= out[y][x] < N_TILES):
                    out[y][x] = -1
    return out


def normalize_sprite(s: dict, w: int, h: int) -> dict:
    return {
        "tile": int(clamp(int(s.get("tile", 0)), 0, N_TILES - 1)),
        "x": float(clamp(float(s.get("x", 0.0)), 0.0, float(w))),
        "y": float(clamp(float(s.get("y", 0.0)), 0.0, float(h))),
        "scale": float(clamp(float(s.get("scale", 1.0)), 0.1, 30.0)),
        "rot": float(s.get("rot", 0.0)) % 360.0,
        "flip_x": bool(s.get("flip_x", s.get("mirror_x", False))),
        "flip_y": bool(s.get("flip_y", s.get("mirror_y", False))),
        "solid": bool(s.get("solid", False)),
    }


def _orient_key(x: int, y: int) -> str:
    return f"{x},{y}"


def _parse_orient_entry(v):
    """Запись ориентации клетки -> (rot, flip_x, flip_y) или None, если обычная клетка."""
    try:
        if isinstance(v, dict):
            rot = float(v.get("rot", 0.0)) % 360.0
            fx = bool(v.get("flip_x", v.get("mirror_x", False)))
            fy = bool(v.get("flip_y", v.get("mirror_y", False)))
        else:
            rot = float(v[0]) % 360.0
            fx = bool(v[1]) if len(v) > 1 else False
            fy = bool(v[2]) if len(v) > 2 else False
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    if not rot and not fx and not fy:
        return None
    return (round(rot, 1), fx, fy)


def _clean_tile_orient(src, w: int, h: int) -> dict:
    """Приводит сохранённую карту ориентаций клеток к виду {"x,y": [rot, fx, fy]}."""
    out = {}
    if not isinstance(src, dict):
        return out
    for k, v in src.items():
        try:
            xs, ys = str(k).split(",", 1)
            x, y = int(xs), int(ys)
        except (TypeError, ValueError):
            continue
        ent = _parse_orient_entry(v)
        if ent is not None and 0 <= x < w and 0 <= y < h:
            out[_orient_key(x, y)] = [ent[0], ent[1], ent[2]]
    return out


def _cell_orient(L: dict, x: int, y: int):
    """Ориентация конкретной клетки слоя: (rot, flip_x, flip_y), по умолчанию (0, False, False)."""
    ent = _parse_orient_entry((L.get("tile_orient") or {}).get(_orient_key(x, y)))
    return ent if ent is not None else (0.0, False, False)


def _set_cell_orient(L: dict, x: int, y: int, rot: float, flip_x: bool, flip_y: bool) -> None:
    """Поставить ориентацию одной клетки; обычная ориентация удаляет запись."""
    orient = L.setdefault("tile_orient", {})
    key = _orient_key(x, y)
    rot = round(float(rot), 1) % 360.0
    if not rot and not flip_x and not flip_y:
        orient.pop(key, None)
    else:
        orient[key] = [rot, bool(flip_x), bool(flip_y)]


def normalize_map(data: dict) -> dict:
    """Приводит загруженный JSON (v1, v2 или v3) к полной структуре v3."""
    w = int(clamp(int(data.get("width", 40)), MAP_MIN, MAP_MAX))
    h = int(clamp(int(data.get("height", 23)), MAP_MIN, MAP_MAX))
    m = default_map(w, h)
    m["name"] = str(data.get("name", m["name"]))
    m["collision"] = _clean_grid(data.get("collision") or [], w, h, 0, boolean=True)

    src_layers = data.get("layers")
    layers: list[dict] = []
    if isinstance(src_layers, list) and src_layers:
        for L in src_layers[:MAX_LAYERS]:
            layers.append({
                "name": str(L.get("name", "Слой"))[:24],
                "visible": bool(L.get("visible", True)),
                "locked": bool(L.get("locked", False)),
                "above": bool(L.get("above", False)),
                "tiles": _clean_grid(L.get("tiles") or [], w, h, -1),
                "tile_orient": _clean_tile_orient(L.get("tile_orient"), w, h),
                "sprites": [normalize_sprite(s, w, h) for s in (L.get("sprites") or [])],
            })
    elif data.get("tiles") is not None:      # v1 / v2: один слой тайлов
        layers = [default_layer(w, h, "Слой 1", tiles=_clean_grid(data.get("tiles") or [], w, h, -1))]
    else:
        layers = [default_layer(w, h, "Земля")]
    m["layers"] = layers

    m["tile_names"] = {str(k): str(v) for k, v in (data.get("tile_names") or {}).items()}
    sp = data.get("spawn") or {}
    m["spawn"] = {"x": clamp(int(sp.get("x", 5)), 0, w - 1), "y": clamp(int(sp.get("y", 5)), 0, h - 1)}
    hp = data.get("spawn_hp") or {}
    mode = hp.get("mode", "keep")
    m["spawn_hp"] = {"mode": mode if mode in ("full", "keep", "fixed") else "keep",
                     "value": int(clamp(int(hp.get("value", PLAYER_MAX_HP)), 1, PLAYER_MAX_HP))}
    sm = data.get("start_music") or {}
    m["start_music"] = {"file": str(sm.get("file", "") or ""), "loop": bool(sm.get("loop", True)),
                        "stop_on_other": bool(sm.get("stop_on_other", False))}

    ts = {}
    for k, v in (data.get("tile_solid") or {}).items():
        try:
            i = int(k)
        except (TypeError, ValueError):
            continue
        if v and 0 <= i < N_TILES:
            ts[str(i)] = True
    m["tile_solid"] = ts
    m["navalniy"] = []
    for nv in data.get("navalniy") or []:
        asset = str(nv.get("asset", "1"))
        m["navalniy"].append({"x": clamp(int(nv.get("x", 0)), 0, w - 1),
                              "y": clamp(int(nv.get("y", 0)), 0, h - 1),
                              "asset": asset if asset in NAVALNIY_ASSETS else "1",
                              "name": str(nv.get("name", NAVALNIY_NAME))})
    m["potions"] = []
    for pt in data.get("potions") or []:
        kind = pt.get("kind", "heart")
        if kind not in POTION_INFO:
            kind = "heart"
        m["potions"].append({"kind": kind, "x": clamp(int(pt.get("x", 0)), 0, w - 1),
                             "y": clamp(int(pt.get("y", 0)), 0, h - 1)})
    m["triggers"] = []
    for tr in data.get("triggers") or []:
        t = dict(tr)
        t["x"] = clamp(int(t.get("x", 0)), 0, w - 1)
        t["y"] = clamp(int(t.get("y", 0)), 0, h - 1)
        t["w"] = int(clamp(int(t.get("w", 1)), 1, w - t["x"]))
        t["h"] = int(clamp(int(t.get("h", 1)), 1, h - t["y"]))
        m["triggers"].append(_fill_trigger_defaults(t))

    # --- Поля Дня 3 (подвал больницы): монеты и прямоугольник выхода. ---
    # Не редактируются в редакторе, но сохраняются при пересохранении карты
    # (`_dump_map_text` пишет весь словарь), поэтому проходят сквозь normalize.
    m["coins"] = []
    for cn in data.get("coins") or []:
        m["coins"].append({"x": clamp(int(cn.get("x", 0)), 0, w - 1),
                           "y": clamp(int(cn.get("y", 0)), 0, h - 1),
                           "value": int(clamp(int(cn.get("value", 5)), 1, 999))})
    ex = data.get("exit")
    if isinstance(ex, dict):
        m["exit"] = {"x": clamp(int(ex.get("x", 0)), 0, w - 1),
                     "y": clamp(int(ex.get("y", 0)), 0, h - 1),
                     "w": int(clamp(int(ex.get("w", 1)), 1, w - int(ex.get("x", 0)))),
                     "h": int(clamp(int(ex.get("h", 1)), 1, h - int(ex.get("y", 0))))}
    else:
        m["exit"] = None
    return m


def _dump_grid(grid, ind: str) -> str:
    rows = ",\n".join(f"{ind}  {json.dumps(r)}" for r in grid)
    return "[\n" + rows + f"\n{ind}]"


def _dump_layers(layers) -> str:
    parts = []
    for L in layers:
        lines = ["    {"]
        for k in ("name", "visible", "locked", "above", "sprites"):
            lines.append(f'      {json.dumps(k)}: {json.dumps(L[k], ensure_ascii=False)},')
        if L.get("tile_orient"):
            lines.append(f'      "tile_orient": {json.dumps(L["tile_orient"], ensure_ascii=False)},')
        lines.append(f'      "tiles": {_dump_grid(L["tiles"], "      ")}')
        lines.append("    }")
        parts.append("\n".join(lines))
    return "[\n" + ",\n".join(parts) + "\n  ]"


def _dump_map_text(m: dict) -> str:
    """JSON с компактными строками сеток (читаемый diff при коммите)."""
    items = list(m.items())
    out = ["{"]
    for i, (k, v) in enumerate(items):
        if k == "layers":
            body = _dump_layers(v)
        elif k == "collision":
            body = _dump_grid(v, "  ")
        else:
            body = json.dumps(v, ensure_ascii=False)
        out.append(f"  {json.dumps(k, ensure_ascii=False)}: {body}" + ("," if i < len(items) - 1 else ""))
    out.append("}")
    return "\n".join(out) + "\n"


def _safe_filename(name: str) -> str:
    s = "".join(ch if (ch.isalnum() or ch in "-_") else "_" for ch in name.strip())
    return (s or "map")[:60] + ".json"


def _line_cells(a: tuple, b: tuple) -> list[tuple[int, int]]:
    """Клетки отрезка a→b (Брезенхем), включая обе крайние."""
    x0, y0 = a
    x1, y1 = b
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    out = []
    while True:
        out.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy
    return out


def top_tile(m: dict, x: int, y: int, visible_only: bool = False) -> int:
    """Самый верхний тайл клетки (по слоям сверху вниз), -1 если пусто."""
    for L in reversed(m["layers"]):
        if visible_only and not L["visible"]:
            continue
        v = L["tiles"][y][x]
        if v >= 0:
            return v
    return -1


def cell_blocked(m: dict, x: int, y: int, visible_only: bool = False) -> bool:
    """Клетка непроходима: стена, нарисованная вручную, или непроходимый тайл.

    Столкновения считаются НЕ только по вышестоящему (верхнему видимому) слою:
    клетка заблокирована, если непроходимый тайл стоит на ЛЮБОМ слое (включая
    нижний «Земля», слой 1). Иначе лестница/декор поверх стены пропускала бы
    игрока сквозь стену под ней. При `visible_only` скрытые слои не учитываются.
    """
    if m["collision"][y][x]:
        return True
    solid = m.get("tile_solid", {})
    for L in m["layers"]:
        if visible_only and not L.get("visible", True):
            continue
        v = L["tiles"][y][x]
        if v >= 0 and bool(solid.get(str(v))):
            return True
    return False


def shop_door_cells(m: dict, radius: int = 10) -> set[tuple[int, int]]:
    """Дверные клетки магазина Навального: тайл 445 рядом с меткой Навального.

    Это только геометрия дверей. Сцена Дня 3 сама скрывает их до диалога
    с Навальным и управляет проходимостью; превью редактора может использовать
    те же клетки для своей отладочной логики.
    """
    out: set[tuple[int, int]] = set()
    # двери на месте триггера музыки — вход в магазин (проход в стене магазина)
    for t in m.get("triggers") or []:
        if t.get("type") != "music":
            continue
        for y in range(int(t["y"]), int(t["y"]) + int(t["h"])):
            for x in range(int(t["x"]), int(t["x"]) + int(t["w"])):
                if 0 <= x < m["width"] and 0 <= y < m["height"] \
                        and top_tile(m, x, y, visible_only=True) == 445:
                    out.add((x, y))
    for nv in m.get("navalniy") or []:
        x0 = max(0, int(nv["x"]) - radius)
        x1 = min(m["width"] - 1, int(nv["x"]) + radius)
        y0 = max(0, int(nv["y"]) - radius)
        y1 = min(m["height"] - 1, int(nv["y"]) + radius)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if top_tile(m, x, y, visible_only=True) == 445:
                    out.add((x, y))
    return out


_PLAYER_SCALE_CACHE: dict = {}


def player_frame(app, facing: str = "down", moving: bool = False, t: float = 0.0,
                 blood_ratio: float | None = None):
    """Кадр спрайта игрока (Димас Ботяра) из ассетов игры: бег или стойка.

    blood_ratio (0..1, доля оставшегося HP) — как в бою: кадры с ранами
    по мере потери здоровья (настройка show_blood — у вызывающего)."""
    assets = getattr(app, "assets", None)
    if assets is None:
        return None
    if blood_ratio is not None:
        bob_sprite = getattr(assets, "bob_sprite", None)
        if bob_sprite is not None:
            try:
                return bob_sprite(facing, moving, t, blood_ratio=blood_ratio)
            except Exception:
                pass
    if moving:
        frames = (getattr(assets, "bob_run", None) or {}).get(facing) or []
        if frames:
            return frames[int(t * 10) % len(frames)]
    idle = getattr(assets, "bob_idle", None) or {}
    return idle.get(facing) or idle.get("down")


def scaled_player(img, h: int):
    """Кадр игрока, масштабированный по высоте (кэш).

    Пиксель-арт Димаса (16×32 → рост в тайл) увеличивается ТОЛЬКО nearest-neighbor:
    `smoothscale` размывал спрайт до «мыла». В кэше рядом с готовой поверхностью
    хранится ссылка на исходный кадр: ключ по `id()` без ссылки мог отдать картинку
    чужого кадра, если Python переиспользовал id (кровь «залипала» после лечения).
    """
    key = (id(img), h)
    cached = _PLAYER_SCALE_CACHE.get(key)
    if cached is not None and cached[0] is img:
        return cached[1]
    if len(_PLAYER_SCALE_CACHE) > 300:
        _PLAYER_SCALE_CACHE.clear()
    w = max(1, int(img.get_width() * h / max(1, img.get_height())))
    _PLAYER_SCALE_CACHE[key] = (img, pygame.transform.scale(img, (w, h)))
    return _PLAYER_SCALE_CACHE[key][1]


def draw_player(surf, app, cx: float, cy: float, tp: int, facing="down", moving=False, t=0.0,
                blood_ratio: float | None = None) -> None:
    """Димас Ботяра стоит ногами у низа клетки; рост — ровно 1 тайл (64 px при WORLD_TILE=64).

    blood_ratio — доля HP для кровавых кадров как в бою (None — без крови)."""
    img = player_frame(app, facing, moving, t, blood_ratio=blood_ratio)
    if img is None:
        pygame.draw.circle(surf, (255, 205, 90), (int(cx), int(cy)), max(4, tp // 3))
        return
    h = max(8, int(tp))
    im = scaled_player(img, h)
    surf.blit(im, im.get_rect(midbottom=(int(cx), int(cy + tp / 2))))


def _tp_int(tile_px: float) -> int:
    return max(4, int(round(tile_px)))


def clamp_cam(c: float, map_px: float, view_px: float) -> float:
    """Камера по одной оси: карта больше вида → закреплена краями; меньше → центрирована."""
    if map_px <= view_px:
        return (map_px - view_px) / 2.0
    return clamp(c, 0.0, map_px - view_px)


def _scaled_tiles(cache: dict, tiles: list[pygame.Surface], tp: int) -> list[pygame.Surface]:
    if tp not in cache:
        if len(cache) > 6:
            cache.clear()
        cache[tp] = [pygame.transform.scale(t, (tp, tp)) for t in tiles]
    return cache[tp]


_TILE_ORIENT_CACHE: dict = {}


def _oriented_scaled(base, rot: float, flip_x: bool, flip_y: bool):
    """Отмасштабированный тайл с ориентацией конкретной клетки (кэш)."""
    key = (id(base), round(float(rot), 1), bool(flip_x), bool(flip_y))
    img = _TILE_ORIENT_CACHE.get(key)
    if img is None:
        if len(_TILE_ORIENT_CACHE) > 400:
            _TILE_ORIENT_CACHE.clear()
        img = _orient_surface(base, flip_x, flip_y, rot)
        _TILE_ORIENT_CACHE[key] = img
    return img


def _draw_tile(surf, scaled, tp: int, ox: float, oy: float, cx: int, cy: int,
               idx: int, orient=None) -> None:
    """Отрисовать одну клетку карты с её ориентацией.

    Отдельная функция нужна сценам, которые сортируют объекты по Y вместе с
    актёрами: нельзя просто отрисовать весь слой до или после игрока.
    """
    ent = _parse_orient_entry(orient.get(_orient_key(cx, cy))) if orient else None
    if ent is None:
        surf.blit(scaled[idx], (int(ox + cx * tp), int(oy + cy * tp)))
    else:
        img = _oriented_scaled(scaled[idx], ent[0], ent[1], ent[2])
        surf.blit(img, img.get_rect(center=(int(ox + cx * tp + tp / 2),
                                            int(oy + cy * tp + tp / 2))))


def _blit_tiles(surf, grid, scaled, tp, ox, oy, view: pygame.Rect, w, h, orient=None, skip=None,
                predicate=None) -> None:
    c0 = max(0, int((view.left - ox) // tp))
    c1 = min(w, int((view.right - ox) // tp) + 1)
    r0 = max(0, int((view.top - oy) // tp))
    r1 = min(h, int((view.bottom - oy) // tp) + 1)
    for ry in range(r0, r1):
        row = grid[ry]
        for cx in range(c0, c1):
            if skip and (cx, ry) in skip:
                continue
            idx = row[cx]
            if 0 <= idx < len(scaled) and (predicate is None or predicate(cx, ry, idx)):
                _draw_tile(surf, scaled, tp, ox, oy, cx, ry, idx, orient)


def _sprite_corners(sp: dict) -> list[tuple[float, float]]:
    """Углы спрайта в координатах тайлов (с учётом поворота)."""
    h = sp["scale"] / 2.0
    r = math.radians(sp["rot"])
    c, s = math.cos(r), math.sin(r)
    out = []
    for lx, ly in ((-h, -h), (h, -h), (h, h), (-h, h)):
        out.append((sp["x"] + c * lx + s * ly, sp["y"] - s * lx + c * ly))
    return out


def _point_in_sprite(sp: dict, px: float, py: float) -> bool:
    dx = px - sp["x"]
    dy = py - sp["y"]
    r = math.radians(sp["rot"])
    c, s = math.cos(r), math.sin(r)
    lx = c * dx - s * dy
    ly = s * dx + c * dy
    h = sp["scale"] / 2.0
    return abs(lx) <= h and abs(ly) <= h


def _orient_surface(img, flip_x: bool = False, flip_y: bool = False, rot: float = 0.0):
        """Зеркало (↔/↕) и поворот поверхности — общий вид для спрайтов на карте,
        призрака расстановки, превью в палитре и инспекторе."""
        out = img
        if flip_x or flip_y:
            out = pygame.transform.flip(out, bool(flip_x), bool(flip_y))
        r = round(float(rot), 1) % 360.0
        if r:
            out = pygame.transform.rotate(out, r)
        return out


def _draw_sprite(surf, tiles, sp: dict, tp: int, ox: float, oy: float) -> None:
    size = max(2, int(round(sp["scale"] * tp)))
    rot = round(float(sp.get("rot", 0.0)), 1) % 360.0
    fx = bool(sp.get("flip_x", sp.get("mirror_x", False)))
    fy = bool(sp.get("flip_y", sp.get("mirror_y", False)))
    key = (sp["tile"], size, rot, fx, fy)
    img = _SPRITE_CACHE.get(key)
    if img is None:
        if len(_SPRITE_CACHE) > 400:
            _SPRITE_CACHE.clear()
        base = pygame.transform.scale(tiles[sp["tile"]], (size, size))
        img = _orient_surface(base, fx, fy, rot)
        _SPRITE_CACHE[key] = img
    cx = ox + sp["x"] * tp
    cy = oy + sp["y"] * tp
    surf.blit(img, img.get_rect(center=(int(cx), int(cy))))


def _draw_layer(surf, L: dict, tiles, scaled, tp, ox, oy, view: pygame.Rect, w, h, skip=None) -> None:
    _blit_tiles(surf, L["tiles"], scaled, tp, ox, oy, view, w, h, orient=L.get("tile_orient"), skip=skip)
    for sp in L["sprites"]:
        _draw_sprite(surf, tiles, sp, tp, ox, oy)


def _solid_boxes(m: dict) -> list[tuple[float, float, float, float]]:
    """Прямоугольники solid-спрайтов (описывающий прямоугольник, в тайлах)."""
    out = []
    for L in m["layers"]:
        for sp in L["sprites"]:
            if not sp["solid"]:
                continue
            h = sp["scale"] / 2.0
            r = math.radians(sp["rot"])
            half = h * (abs(math.cos(r)) + abs(math.sin(r)))
            out.append((sp["x"] - half, sp["y"] - half, sp["x"] + half, sp["y"] + half))
    return out


_POTION_SCALE_CACHE: dict = {}


def _potion_source(app, kind: str):
    """Настоящий спрайт зелья из ассетов игры (как в бою и Дне 3), не кружок."""
    a = getattr(app, "assets", None)
    if a is None:
        return None
    surf_map = {
        "heart": getattr(a, "health_potion_surf", None),
        "potion": getattr(a, "potion_surf", None),
        "rainbow": getattr(a, "rainbow_potion_surf", None),
        "poison": getattr(a, "poison_potion_surf", None),
        "speed": getattr(a, "speed_potion_surf", None),
        "vlad": getattr(a, "vlad_potion_surf", None),
        "teleport": getattr(a, "teleport_potion_surf", None),
    }
    return surf_map.get(kind) or getattr(a, "potion_surf", None)


def _potion_image(app, kind: str, target_h: int):
    """Спрайт зелья, отмасштабированный под высоту target_h (кэш)."""
    src = _potion_source(app, kind)
    if src is None:
        return None
    target_h = max(2, int(target_h))
    key = (id(src), target_h)
    im = _POTION_SCALE_CACHE.get(key)
    if im is None:
        if len(_POTION_SCALE_CACHE) > 128:
            _POTION_SCALE_CACHE.clear()
        sc = target_h / max(1, src.get_height())
        im = pygame.transform.smoothscale(src, (max(1, int(src.get_width() * sc)), target_h))
        _POTION_SCALE_CACHE[key] = im
    return im


def _draw_potion(surf, app, kind: str, cx: float, cy: float, tp: int, t: float = 0.0) -> None:
    """Зелье на земле — ровно как в Дне 3/бою: тень-эллипс на земле,
    настоящая бутылка пружинит над ней (высота 0.55 тайла)."""
    bob = math.sin(t * 4.0 + cx * 0.05 + cy * 0.05) * (tp * 0.06)
    pygame.draw.ellipse(surf, (40, 34, 46),
                        pygame.Rect(int(cx - tp * 0.24), int(cy + tp * 0.18 - tp * 0.10),
                                    int(tp * 0.48), int(tp * 0.20)))
    im = _potion_image(app, kind, max(16, int(tp * 0.55)))
    if im is not None:
        surf.blit(im, im.get_rect(midbottom=(int(cx), int(cy + tp * 0.18 - bob))))
    else:
        _label, _letter, col = POTION_INFO.get(kind, POTION_INFO["heart"])
        pygame.draw.circle(surf, col, (int(cx), int(cy - bob)), max(4, tp // 6))


def _draw_coin_game(surf, icons, cx: float, cy: float, tp: int, t: float = 0.0) -> None:
    """Монета на земле — ровно как в Дне 3: тень + иконка №237 с пружинкой."""
    bob = math.sin(t * 5.0 + cx * 0.07) * (tp * 0.05)
    r = max(4, int(tp * 0.16))
    pygame.draw.ellipse(surf, (40, 34, 46),
                        pygame.Rect(int(cx - r * 0.95), int(cy + r * 0.75 - r * 0.42),
                                    int(r * 1.9), int(r * 0.84)))
    icon = icons[COIN_TILE] if icons and 0 <= COIN_TILE < len(icons) else None
    if icon is not None:
        size = max(12, int(tp * 0.52))
        im = pygame.transform.smoothscale(icon, (size, size))
        surf.blit(im, im.get_rect(center=(int(cx), int(cy - bob))))
    else:
        pygame.draw.circle(surf, (244, 180, 27), (int(cx), int(cy - bob)), r)


def _draw_coin_tile(surf, cx: float, cy: float, size: int) -> None:
    """Иконка монеты — тайл №237 из ПРОЗРАЧНОГО листа (только для иконок)."""
    icons = load_tile_icons()
    icon = icons[COIN_TILE] if 0 <= COIN_TILE < len(icons) else None
    if icon is not None:
        im = pygame.transform.smoothscale(icon, (max(2, size), max(2, size)))
        surf.blit(im, im.get_rect(center=(int(cx), int(cy))))
    else:
        pygame.draw.circle(surf, (244, 180, 27), (int(cx), int(cy)), max(2, size // 2))


def _draw_nav(surf, img, tp, sx, sy) -> None:
    if img is None:
        return
    nh = int(tp * 2)
    nw = int(nh * img.get_width() / max(1, img.get_height()))
    surf.blit(pygame.transform.smoothscale(img, (max(tp, nw), nh)), (int(sx), int(sy - nh + tp)))


def _fit(font, text: str, max_w: int) -> str:
    if font.size(text)[0] <= max_w:
        return text
    while text and font.size(text + "…")[0] > max_w:
        text = text[:-1]
    return text + "…"


# ----------------------------------------------------------------------------
# Виджеты: текстовое поле и кнопка
# ----------------------------------------------------------------------------
class _Field:
    def __init__(self, label, value, rect, numeric=False, int_=False, maxlen=60):
        self.label = label
        self.value = str(value)
        self.rect = rect
        self.numeric = numeric
        self.int_ = int_
        self.maxlen = maxlen
        self.focused = False

    def feed(self, inp) -> bool:
        """Клавиши, когда поле в фокусе. True — значение изменилось."""
        if not self.focused:
            return False
        changed = False
        for key, _sc, uni in inp.key_presses:
            if key == pygame.K_BACKSPACE:
                if self.value:
                    self.value = self.value[:-1]
                    changed = True
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE, pygame.K_TAB):
                self.focused = False
            elif uni and uni.isprintable():
                if len(self.value) < self.maxlen:
                    if self.numeric and uni not in "0123456789-.":
                        continue
                    self.value += uni
                    changed = True
        return changed

    def number(self, default=0):
        try:
            return int(self.value) if self.int_ else float(self.value)
        except ValueError:
            return default

    def draw(self, surf, th, fonts):
        x, y, w, h = self.rect
        col = th["accent2"] if self.focused else th["border"]
        draw_round_panel(surf, (x, y, w, h), th["panel"], col, 6, 1)
        if self.label:
            draw_text(surf, fonts.current(11), self.label, (x + 2, y - 14), th["muted"])
        f = fonts.current(14)
        shown = _fit(f, self.value if (self.focused or self.value) else "—", w - 12)
        draw_text(surf, f, shown, (x + 6, y + (h - f.size(shown)[1]) // 2), th["text"])
        if self.focused and (pygame.time.get_ticks() // 500) % 2 == 0:
            tw = f.size(shown)[0]
            pygame.draw.line(surf, th["text"], (x + 7 + tw, y + 5), (x + 7 + tw, y + h - 5), 1)


def _btn(surf, fonts, th, rect, label, active=False, danger=False, hover=False, size=13, dim=False):
    bg = th["panel_hover"] if (active or hover) else th["panel"]
    border = th["accent"] if active else ((230, 90, 90) if danger else th["border"])
    draw_round_panel(surf, rect, bg, border, 6, 1)
    f = fonts.current(size)
    txt = _fit(f, label, rect.w - 8)
    col = th["muted"] if dim else th["text"]
    draw_text(surf, f, txt, rect.center, col, anchor="center")


# ----------------------------------------------------------------------------
# Модальные окна
# ----------------------------------------------------------------------------
class _Modal:
    W, H = 560, 420

    def __init__(self, title: str, callback) -> None:
        self.title = title
        self.callback = callback
        self.done = False
        self.result = None
        self.rect = pygame.Rect((CANVAS_W - self.W) // 2, (CANVAS_H - self.H) // 2, self.W, self.H)

    def finish(self, result) -> None:
        self.result = result
        self.done = True

    def cancel(self) -> None:
        self.finish(None)

    def _header(self, surf, th, fonts):
        draw_round_panel(surf, self.rect, th["bg"], th["accent"], 10, 2)
        draw_text(surf, fonts.current(18), self.title, (self.rect.x + 16, self.rect.y + 12), th["text"])

    def update(self, inp, mpos) -> None:
        if inp.mouse_pressed(1) and pygame.Rect(self.rect.right - 34, self.rect.y + 8, 26, 26).collidepoint(mpos):
            self.cancel()


class _TextModal(_Modal):
    W, H = 520, 210

    def __init__(self, title, default, hint, callback):
        super().__init__(title, callback)
        self.value = default
        self.hint = hint
        self.ok_rect = pygame.Rect(self.rect.right - 236, self.rect.bottom - 52, 110, 36)
        self.cancel_rect = pygame.Rect(self.rect.right - 118, self.rect.bottom - 52, 110, 36)

    def update(self, inp, mpos):
        super().update(inp, mpos)
        if self.done:
            return
        for key, _sc, uni in inp.key_presses:
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.finish(self.value.strip() or None)
                return
            if key == pygame.K_ESCAPE:
                self.cancel()
                return
            if key == pygame.K_BACKSPACE:
                self.value = self.value[:-1]
            elif uni and uni.isprintable() and len(self.value) < 60:
                self.value += uni
        if inp.mouse_pressed(1):
            if self.ok_rect.collidepoint(mpos):
                self.finish(self.value.strip() or None)
            elif self.cancel_rect.collidepoint(mpos):
                self.cancel()

    def draw(self, surf, th, fonts):
        self._header(surf, th, fonts)
        draw_text(surf, fonts.current(12), self.hint, (self.rect.x + 16, self.rect.y + 44), th["muted"])
        box = pygame.Rect(self.rect.x + 16, self.rect.y + 70, self.rect.w - 32, 36)
        draw_round_panel(surf, box, th["panel"], th["accent2"], 6, 1)
        draw_text(surf, fonts.current(16), self.value + ("|" if (pygame.time.get_ticks() // 500) % 2 == 0 else ""),
                  (box.x + 10, box.centery - 9), th["text"])
        _btn(surf, fonts, th, self.ok_rect, "Сохранить", active=True)
        _btn(surf, fonts, th, self.cancel_rect, "Отмена")


class _PickModal(_Modal):
    """Выбор из списка с поиском (печатайте, чтобы отфильтровать)."""
    W, H = 600, 540
    ROW = 24
    VISIBLE = 17

    def __init__(self, title, options, callback, none_label: str | None = None):
        super().__init__(title, callback)
        self.options = list(options)           # [(value, label)]
        self.none_label = none_label           # если задано — строка «нет» (value "")
        self.query = ""
        self.scroll = 0
        self.sel = 0

    def _rows(self):
        """Видимые строки: «нет» (только без поиска) + отфильтрованные варианты."""
        q = self.query.lower()
        rows: list[tuple[str, str]] = []
        if self.none_label is not None and not q:
            rows.append(("", self.none_label))
        rows.extend((v, l) for v, l in self.options if q in l.lower() or q in v.lower())
        return rows

    def _list_rect(self):
        return pygame.Rect(self.rect.x + 16, self.rect.y + 92, self.rect.w - 32, self.VISIBLE * self.ROW)

    def update(self, inp, mpos):
        super().update(inp, mpos)
        if self.done:
            return
        rows = self._rows()
        total = len(rows)
        for key, _sc, uni in inp.key_presses:
            if key == pygame.K_ESCAPE:
                self.cancel()
                return
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if 0 <= self.sel < total:
                    self.finish(rows[self.sel][0])
                return
            if key == pygame.K_UP:
                self.sel = max(0, self.sel - 1)
            elif key == pygame.K_DOWN:
                self.sel = min(max(0, total - 1), self.sel + 1)
            elif key == pygame.K_BACKSPACE:
                self.query = self.query[:-1]
                self.sel = 0
                self.scroll = 0
            elif uni and uni.isprintable() and len(self.query) < 40:
                self.query += uni
                self.sel = 0
                self.scroll = 0
        if inp.wheel_y:
            self.scroll = int(clamp(self.scroll - inp.wheel_y, 0, max(0, total - self.VISIBLE)))
        if self.sel < self.scroll:
            self.scroll = self.sel
        if self.sel >= self.scroll + self.VISIBLE:
            self.scroll = self.sel - self.VISIBLE + 1
        if inp.mouse_pressed(1) and self._list_rect().collidepoint(mpos):
            i = self.scroll + (mpos[1] - self._list_rect().y) // self.ROW
            if 0 <= i < total:
                self.finish(rows[i][0])

    def draw(self, surf, th, fonts):
        self._header(surf, th, fonts)
        rows = self._rows()
        box = pygame.Rect(self.rect.x + 16, self.rect.y + 44, self.rect.w - 32, 36)
        draw_round_panel(surf, box, th["panel"], th["accent2"], 6, 1)
        draw_text(surf, fonts.current(15), ("Поиск: " + self.query) + ("|" if (pygame.time.get_ticks() // 500) % 2 == 0 else ""),
                  (box.x + 10, box.centery - 9), th["text"])
        draw_text(surf, fonts.current(11), f"Найдено: {len(rows)}   ↑↓ выбор, Enter — ок, Esc — отмена",
                  (self.rect.x + 16, self.rect.y + 82), th["muted"])
        lr = self._list_rect()
        surf.set_clip(lr)
        mpos = pygame.mouse.get_pos()
        for i in range(self.scroll, min(len(rows), self.scroll + self.VISIBLE)):
            y = lr.y + (i - self.scroll) * self.ROW
            r = pygame.Rect(lr.x, y, lr.w, self.ROW - 2)
            _btn(surf, fonts, th, r, rows[i][1], active=(i == self.sel), hover=r.collidepoint(mpos), size=12)
        surf.set_clip(None)
        if not rows:
            draw_text(surf, fonts.current(14), "Ничего не найдено", (lr.x + 8, lr.y + 8), th["muted"])
        if len(rows) > self.VISIBLE:
            bar_h = max(20, int(lr.h * self.VISIBLE / len(rows)))
            bar_y = lr.y + int((lr.h - bar_h) * (self.scroll / max(1, len(rows) - self.VISIBLE)))
            pygame.draw.rect(surf, th["accent2"], (lr.right + 4, bar_y, 4, bar_h))


class _DialogModal(_Modal):
    """Редактор диалога: несколько реплик по очереди, у каждой собеседник, портрет и текст."""
    W, H = 800, 580
    LIST_ROWS = 10

    def __init__(self, title, lines, callback, app=None):
        super().__init__(title, callback)
        self.app = app
        self.lines = [_norm_line(l) for l in lines] or [_blank_line()]
        self.cur = 0
        self.lscroll = 0
        self.child: _Modal | None = None
        x0 = self.rect.x + 316
        self.f_name = _Field("Собеседник (пусто — ремарка без имени)", "",
                             pygame.Rect(x0, self.rect.y + 92, 300, 26), maxlen=40)
        self.f_text = _Field("Текст реплики", "", pygame.Rect(x0, self.rect.y + 218, 438, 26), maxlen=200)
        self._sync()

    # --- данные
    def _sync(self) -> None:
        ln = self.lines[self.cur]
        self.f_name.value = ln["name"]
        self.f_text.value = ln["text"]
        self.f_name.focused = False
        self.f_text.focused = False
        self.lscroll = min(self.lscroll, max(0, self.cur))
        if self.cur >= self.lscroll + self.LIST_ROWS:
            self.lscroll = self.cur - self.LIST_ROWS + 1

    def _go(self, i: int) -> None:
        self.cur = int(clamp(i, 0, len(self.lines) - 1))
        self._sync()

    def _action(self, bid: str) -> None:
        if bid == "prev":
            self._go(self.cur - 1)
        elif bid == "next":
            self._go(self.cur + 1)
        elif bid == "add" and len(self.lines) < MAX_DIALOG_LINES:
            self.lines.insert(self.cur + 1, _blank_line())
            self._go(self.cur + 1)
        elif bid == "del":
            if len(self.lines) > 1:
                self.lines.pop(self.cur)
                self._go(min(self.cur, len(self.lines) - 1))
            else:
                self.lines[0] = _blank_line()
                self._sync()
        elif bid in ("up", "down"):
            j = self.cur - 1 if bid == "up" else self.cur + 1
            if 0 <= j < len(self.lines):
                self.lines[self.cur], self.lines[j] = self.lines[j], self.lines[self.cur]
                self._go(j)
        elif bid == "speaker":
            self.child = _PickModal("Собеседник из игры", [(n, n) for n in SPEAKERS], self._set_speaker,
                                    none_label="— без имени (ремарка) —")
        elif bid == "portrait":
            opts = [(PLAYER_PORTRAIT, "Димас Ботяра — спрайт игрока")] + [(f, f) for f in list_portrait_files()]
            self.child = _PickModal("Портрет из файлов игры", opts, self._set_portrait,
                                    none_label="— без портрета —")
        elif bid == "done":
            self.finish([{"name": l["name"].strip(), "portrait": l["portrait"], "text": l["text"].strip()}
                         for l in self.lines if l["text"].strip()])
        elif bid == "cancel":
            self.cancel()

    def _set_speaker(self, res) -> None:
        if res is not None:
            self.lines[self.cur]["name"] = res
            self._sync()

    def _set_portrait(self, res) -> None:
        if res is not None:
            self.lines[self.cur]["portrait"] = res
            self._sync()

    # --- геометрия
    def _buttons(self) -> list[tuple]:
        r = self.rect
        x0 = r.x + 316
        y = r.y
        return [
            ("speaker", pygame.Rect(x0 + 308, y + 92, 130, 26), "Из списка…", False, False),
            ("portrait", pygame.Rect(x0, y + 134, 300, 26),
             "Портрет: " + self._portrait_label(self.lines[self.cur]["portrait"])[:34], False, False),
            ("prev", pygame.Rect(x0, y + 256, 106, 28), "< Пред.", False, False),
            ("next", pygame.Rect(x0 + 112, y + 256, 106, 28), "След. >", False, False),
            ("add", pygame.Rect(x0 + 224, y + 256, 106, 28), "+ Добавить", False, False),
            ("del", pygame.Rect(x0 + 336, y + 256, 102, 28), "Удалить", False, True),
            ("up", pygame.Rect(x0, y + 292, 106, 28), "Выше", False, False),
            ("down", pygame.Rect(x0 + 112, y + 292, 106, 28), "Ниже", False, False),
            ("done", pygame.Rect(r.right - 130, r.bottom - 46, 114, 34), "Готово", True, False),
            ("cancel", pygame.Rect(r.right - 252, r.bottom - 46, 114, 34), "Отмена", False, False),
        ]

    @staticmethod
    def _portrait_label(rel: str) -> str:
        if not rel:
            return "нет"
        if rel == PLAYER_PORTRAIT:
            return "Димас Ботяра"
        return rel.rsplit("/", 1)[-1]

    def _list_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x + 16, self.rect.y + 52, 276, self.LIST_ROWS * 30)

    def _thumb_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x + 316 + 308, self.rect.y + 124, 130, 84)

    # --- ввод
    def update(self, inp, mpos):
        if self.child is not None:
            self.child.update(inp, mpos)
            if self.child.done:
                cb, res = self.child.callback, self.child.result
                self.child = None
                cb(res)
            return
        was_focus = self.f_name.focused or self.f_text.focused
        if self.f_name.feed(inp):
            self.lines[self.cur]["name"] = self.f_name.value
        if self.f_text.feed(inp):
            self.lines[self.cur]["text"] = self.f_text.value
        for key, _sc, _u in inp.key_presses:
            if key == pygame.K_ESCAPE and not was_focus:
                self.cancel()
                return
            if key == pygame.K_UP and not was_focus:
                self._go(self.cur - 1)
            elif key == pygame.K_DOWN and not was_focus:
                self._go(self.cur + 1)
        if inp.wheel_y and self._list_rect().collidepoint(mpos):
            self.lscroll = int(clamp(self.lscroll - inp.wheel_y, 0, max(0, len(self.lines) - self.LIST_ROWS)))
        if inp.mouse_pressed(1):
            if self.f_name.rect.collidepoint(mpos) or self.f_text.rect.collidepoint(mpos):
                self.f_name.focused = self.f_name.rect.collidepoint(mpos)
                self.f_text.focused = self.f_text.rect.collidepoint(mpos)
                return
            self.f_name.focused = False
            self.f_text.focused = False
            for bid, rect, *_rest in self._buttons():
                if rect.collidepoint(mpos):
                    self._action(bid)
                    return
            lr = self._list_rect()
            if lr.collidepoint(mpos):
                i = self.lscroll + (mpos[1] - lr.y) // 30
                if 0 <= i < len(self.lines):
                    self._go(i)
                return
            if pygame.Rect(self.rect.right - 34, self.rect.y + 8, 26, 26).collidepoint(mpos):
                self.cancel()

    # --- рисование
    def draw(self, surf, th, fonts):
        self._header(surf, th, fonts)
        r = self.rect
        x0 = r.x + 316
        mouse = pygame.mouse.get_pos()
        # список реплик
        lr = self._list_rect()
        surf.set_clip(lr)
        for i in range(self.lscroll, min(len(self.lines), self.lscroll + self.LIST_ROWS)):
            ln = self.lines[i]
            rr = pygame.Rect(lr.x, lr.y + (i - self.lscroll) * 30, lr.w, 28)
            label = f"{i + 1}. {ln['name'] or '—'}: {ln['text']}"
            _btn(surf, fonts, th, rr, label, active=(i == self.cur), hover=rr.collidepoint(mouse), size=12)
        surf.set_clip(None)
        draw_text(surf, fonts.current(12), f"Реплика {self.cur + 1} из {len(self.lines)}", (x0, r.y + 52), th["text"])
        # собеседник и портрет
        self.f_name.draw(surf, th, fonts)
        for bid, rect, label, active, danger in self._buttons():
            if bid in ("prev", "next", "add", "del", "up", "down", "done", "cancel"):
                continue
            _btn(surf, fonts, th, rect, label, active=active, danger=danger, hover=rect.collidepoint(mouse), size=12)
        tr = self._thumb_rect()
        draw_round_panel(surf, tr, th["panel"], th["border"], 6, 1)
        img = portrait_surface(self.app, self.lines[self.cur]["portrait"])
        if img is not None:
            k = min((tr.w - 8) / img.get_width(), (tr.h - 8) / img.get_height())
            iw, ih = max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))
            surf.blit(pygame.transform.smoothscale(img, (iw, ih)), (tr.centerx - iw // 2, tr.centery - ih // 2))
        else:
            draw_text(surf, fonts.current(11), "нет портрета", tr.center, th["muted"], anchor="center")
        self.f_text.draw(surf, th, fonts)
        # кнопки навигации
        for bid, rect, label, active, danger in self._buttons():
            if bid in ("prev", "next", "add", "del", "up", "down", "done", "cancel"):
                _btn(surf, fonts, th, rect, label, active=active, danger=danger, hover=rect.collidepoint(mouse), size=12)
        # предпросмотр реплики
        box = pygame.Rect(x0, r.y + 330, 438, 110)
        draw_round_panel(surf, box, th["panel"], th["border"], 8, 1)
        ln = self.lines[self.cur]
        col = NAME_COLORS.get(ln["name"], th["text"])
        draw_text(surf, fonts.current(14), ln["name"] or "(ремарка)", (box.x + 12, box.y + 8), col)
        f = fonts.current(14)
        yy = box.y + 32
        for wline in wrap_text(f, ln["text"] or "…", box.w - 24)[:4]:
            draw_text(surf, f, wline, (box.x + 12, yy), th["text"])
            yy += 19
        # кнопки внизу
        for bid, rect, label, active, danger in self._buttons():
            if bid in ("done", "cancel"):
                _btn(surf, fonts, th, rect, label, active=active, hover=rect.collidepoint(mouse), size=13)
        if self.child is not None:
            dim = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 120))
            surf.blit(dim, (0, 0))
            self.child.draw(surf, th, fonts)


# ----------------------------------------------------------------------------
# Редактор карт
# ----------------------------------------------------------------------------
class MapEditorScene(BaseScene):
    name = "map_editor"
    esc_to_back = False

    def __init__(self, app) -> None:
        super().__init__(app, title="")
        self.app = app
        self.tiles = load_tiles()          # непрозрачные: палитра/инспектор
        self.map_tiles = load_map_tiles()  # карта: иконки/объекты — прозрачные
        self.navalniy = load_navalniy()
        self.map = default_map()
        self.tool = "pencil"
        self.cur_tile = 0
        self.trigger_type = "dialog"
        self.potion_kind = "heart"
        self.coin_value = 10
        self.active_layer = 0
        self.snap = True                      # привязка к сетке (F)
        self.new_scale = 1.0                  # масштаб новых свободных спрайтов
        self.new_rot = 0.0                    # их поворот (градусы)
        self.new_flip_x = False               # зеркало ↔ новых спрайтов
        self.new_flip_y = False               # зеркало ↕ новых спрайтов
        self.ins_tab = "props"                # "props" | "layers" | "coll"
        # Площадь кисти: форма и размер (в клетках). Для каждого инструмента свои.
        self.area = {"brush": {"shape": "square", "size": 1},
                     "eraser": {"shape": "square", "size": 3},
                     "wall": {"shape": "square", "size": 1}}
        self.wall_mode = "paint"              # "paint" — ставить стену, "erase" — убрать
        self.show_coll = True                 # оверлей столкновений на карте

        self.tile_px = 24.0
        self.cam_ox = 0.0
        self.cam_oy = 0.0
        self._scaled_cache: dict = {}
        self._pal_cache: dict = {}
        self.pal_scroll = 0
        self.show_grid = True
        self.help_open = False

        self.selected: tuple | None = None    # ("tile",i) ("spawn",) ("nav",i) ("trig",i) ("potion",i) ("sprite",li,si)
        self.drag: dict | None = None
        self.painting = False
        self._last_paint: tuple | None = None
        self._last_sprite: tuple | None = None
        self.pan_last: tuple | None = None
        self._pan_start: tuple | None = None   # ((mx,my),(cam_ox,cam_oy)) — начало панорамы
        self._scroll_drag: dict | None = None  # {"axis": "x"|"y", "grab": int} — тянем ползунок
        self.space_down = False
        self.undo_stack: list = []

        self.fields: dict[str, _Field] = {}
        self.ibuttons: list[dict] = []
        self.ilabels: list[tuple] = []
        self.iimages: list[tuple] = []
        self.modal = None
        self.toasts: list[list] = []
        self.hover: tuple | None = None
        self.topbuttons: list[dict] = []
        self._build_topbar()
        self._center_camera()
        self._rebuild_inspector()

    # ------------------------------------------------------------------ данные
    @property
    def layers(self) -> list[dict]:
        return self.map["layers"]

    def _active(self) -> dict:
        self.active_layer = int(clamp(self.active_layer, 0, len(self.layers) - 1))
        return self.layers[self.active_layer]

    def _snapshot(self) -> None:
        self.undo_stack.append(copy.deepcopy(self.map))
        if len(self.undo_stack) > 60:
            self.undo_stack.pop(0)

    def undo(self) -> None:
        if not self.undo_stack:
            self.push_toast("Отменять пока нечего")
            return
        self.map = self.undo_stack.pop()
        self.selected = None
        self._rebuild_inspector()
        self.push_toast("Отменено")

    def new_map(self) -> None:
        self._snapshot()
        self.map = default_map()
        self.active_layer = 0
        self.selected = None
        self._center_camera()
        self._rebuild_inspector()
        self.push_toast("Новая карта создана (Ctrl+Z — отмена)")

    def resize_map(self, nw: int, nh: int) -> None:
        nw = int(clamp(nw, MAP_MIN, MAP_MAX))
        nh = int(clamp(nh, MAP_MIN, MAP_MAX))
        if (nw, nh) == (self.map["width"], self.map["height"]):
            return
        self._snapshot()
        m = self.map

        def grow(grid, fill):
            return [[(grid[y][x] if (y < len(grid) and x < len(grid[y])) else fill) for x in range(nw)]
                    for y in range(nh)]
        for L in m["layers"]:
            L["tiles"] = grow(L["tiles"], -1)
            if L.get("tile_orient"):
                _kept = {}
                for _k, _v in L["tile_orient"].items():
                    try:
                        _kx, _ky = (int(t) for t in _k.split(","))
                    except (TypeError, ValueError):
                        continue
                    if 0 <= _kx < nw and 0 <= _ky < nh:
                        _kept[_k] = _v
                L["tile_orient"] = _kept
        m["collision"] = grow(m["collision"], 0)
        m["width"], m["height"] = nw, nh
        m["spawn"]["x"] = clamp(m["spawn"]["x"], 0, nw - 1)
        m["spawn"]["y"] = clamp(m["spawn"]["y"], 0, nh - 1)
        m["navalniy"] = [n for n in m["navalniy"] if n["x"] < nw and n["y"] < nh]
        m["potions"] = [p for p in m["potions"] if p["x"] < nw and p["y"] < nh]
        m["coins"] = [c for c in (m.get("coins") or []) if c["x"] < nw and c["y"] < nh]
        if m.get("exit"):
            ex = m["exit"]
            if ex["x"] >= nw or ex["y"] >= nh:
                m["exit"] = None
            else:
                ex["w"] = min(ex["w"], nw - ex["x"])
                ex["h"] = min(ex["h"], nh - ex["y"])
        for t in m["triggers"]:
            t["x"] = min(t["x"], nw - 1)
            t["y"] = min(t["y"], nh - 1)
            t["w"] = min(t["w"], nw - t["x"])
            t["h"] = min(t["h"], nh - t["y"])
        self.selected = None
        self._center_camera()
        self._rebuild_inspector()

    # ------------------------------------------------------------------ UI: верхняя панель
    def _build_topbar(self) -> None:
        """Все кнопки верхней части: шапка, левая панель инструментов, панель опций.
        Пересобирается каждый кадр (состояние кнопок зависит от инструмента и настроек)."""
        btns: list[dict] = []
        labels: list[tuple] = []
        # ---- шапка
        y = 12
        h = 32
        x = 262
        for lab, bid, w in (("Новая", "act:Новая", 70), ("Открыть", "act:Открыть", 98),
                            ("Сохранить", "act:Сохранить", 122)):
            btns.append({"id": bid, "rect": pygame.Rect(x, y, w, h), "label": lab})
            x += w + 6
        x += 14
        labels.append(("Ш", (x + 3, 9), 11, "muted"))
        labels.append(("В", (x + 99, 9), 11, "muted"))
        for axis, base in (("w", x), ("h", x + 96)):
            btns.append({"id": f"{axis}-", "rect": pygame.Rect(base, y, 26, h), "label": "−"})
            btns.append({"id": f"{axis}+", "rect": pygame.Rect(base + 66, y, 26, h), "label": "+"})
        labels.append((str(self.map["width"]), (x + 46, y + h // 2), 14, "accent"))
        labels.append((str(self.map["height"]), (x + 142, y + h // 2), 14, "accent"))
        self._size_x = x
        # справа: превью, справка, меню
        rx = CANVAS_W - 12
        for lab, bid, w, accent in (("В меню", "act:В меню", 90, False), ("Справка", "act:Справка", 100, False),
                                    ("▶ Превью", "act:Превью", 124, True)):
            rx -= w
            btns.append({"id": bid, "rect": pygame.Rect(rx, y, w, h), "label": lab, "accent": accent})
            rx -= 6
        self._title_max_w = rx - 262 - 12
        # ---- левая панель инструментов (высота делится на все инструменты,
        #      чтобы Монета/Выход не уезжали за экран)
        _n = len(TOOLS)
        _step = max(34, (CANVAS_H - HEADER_H - 12) // _n)
        for i, (tid, lab, key) in enumerate(TOOLS):
            btns.append({"id": "tool:" + tid,
                         "rect": pygame.Rect(6, HEADER_H + 6 + i * _step, RAIL_W - 12, _step - 6),
                         "label": lab, "tool": tid, "key": key})
        # ---- панель опций (меняется от инструмента)
        ox, oy, oh = RAIL_W + 10, HEADER_H + 6, 28
        ox0 = ox
        akey = self._area_key()
        if self.tool == "pencil" and not self.snap:
            # свободный спрайт: поворот/зеркало/масштаб того, что будет поставлено
            labels.append(("Новый:", (ox, oy + 7), 12, "muted"))
            ox += 72
            for bid, lab, wb in (("nrot:-90", "−90°", 64), ("nrot:+90", "+90°", 64),
                                 ("nflip:x", "<->", 44), ("nflip:y", "^v", 44)):
                btns.append({"id": bid, "rect": pygame.Rect(ox, oy, wb, oh), "label": lab,
                             "active": (bid == "nflip:x" and self.new_flip_x)
                             or (bid == "nflip:y" and self.new_flip_y)})
                ox += wb + 4
            ox += 6
            labels.append((f"×{self.new_scale:g}", (ox, oy + 7), 12, "muted"))
            ox += 40
            for bid, lab, wb in (("nscale:0.8", "×0.8", 52), ("nscale:1.25", "×1.25", 64)):
                btns.append({"id": bid, "rect": pygame.Rect(ox, oy, wb, oh), "label": lab})
                ox += wb + 4
        elif self.tool in ("pencil", "eraser", "wall"):
            labels.append(("Форма", (ox, oy + 7), 12, "muted"))
            ox += 64
            a = self.area[akey]
            for shape, lab in BRUSH_SHAPES:
                w = 84
                btns.append({"id": f"shape:{shape}", "rect": pygame.Rect(ox, oy, w, oh), "label": lab,
                             "active": a["shape"] == shape})
                ox += w + 4
            ox += 10
            labels.append(("Размер", (ox, oy + 7), 12, "muted"))
            ox += 74
            for sz in BRUSH_SIZES:
                w = 30
                btns.append({"id": f"size:{sz}", "rect": pygame.Rect(ox, oy, w, oh), "label": str(sz),
                             "active": a["size"] == sz})
                ox += w + 4
            if self.tool == "wall":
                ox += 10
                labels.append(("Режим", (ox, oy + 7), 12, "muted"))
                ox += 56
                for mode, lab in (("paint", "Ставить"), ("erase", "Убрать")):
                    btns.append({"id": f"wallmode:{mode}", "rect": pygame.Rect(ox, oy, 90, oh), "label": lab,
                                 "active": self.wall_mode == mode, "danger": mode == "erase"})
                    ox += 94
        else:
            hint = {"fill": "Заливка: клик по клетке заливает похожие тайлы активного слоя",
                    "rect": "Прямоугольник: протяните мышью", "picker": "Пипетка: клик — взять тайл",
                    "select": "Выбор: перетаскивайте объекты, угол триггера — размер",
                    "spawn": "Спавн: клик ставит точку появления игрока",
                    "navalniy": "Навальный: клик ставит метку", "trigger": "Триггер: протяните прямоугольник",
                    "coin": "Монета: клик ставит монету выбранного номинала",
                    "exit": "Выход: протяните прямоугольник (клик — 3×3)",
                    "potion": "Зелье: клик ставит выбранный вид"}.get(self.tool, "")
            labels.append((hint, (ox, oy + 7), 12, "muted"))
        # ---- вторая строка: ориентация следующей поставленной клетки
        if self.tool in ("pencil", "fill", "rect") and (self.snap or self.tool in ("fill", "rect")):
            oy2 = HEADER_H + 38
            labels.append(("След. клетка:", (ox0, oy2 + 5), 12, "muted"))
            bx = ox0 + 142
            for bid2, lab2, wb2 in (("nrot:-90", "−90°", 56), ("nrot:+90", "+90°", 56),
                                    ("nflip:x", "<->", 44), ("nflip:y", "^v", 44), ("norient0", "0°", 40)):
                btns.append({"id": bid2, "rect": pygame.Rect(bx, oy2, wb2, 26), "label": lab2,
                             "active": (bid2 == "nflip:x" and self.new_flip_x)
                             or (bid2 == "nflip:y" and self.new_flip_y)})
                bx += wb2 + 4
        # ---- переключатели справа
        rx = INSPECTOR_X - 10
        for oid, lab, active, w in (("opt:coll", "Столкн.", self.show_coll, 96),
                                    ("opt:snap", "Привязка", self.snap, 118),
                                    ("opt:grid", "Сетка", self.show_grid, 80)):
            rx -= w
            btns.append({"id": oid, "rect": pygame.Rect(rx, oy, w, oh), "label": lab, "active": active})
            rx -= 6
        self.topbuttons = btns
        self.toplabels = labels

    def _area_key(self) -> str:
        return {"pencil": "brush", "eraser": "eraser", "wall": "wall"}.get(self.tool, "brush")

    def _area_cells(self, tile, key: str) -> list[tuple[int, int]]:
        """Клетки, которые накрывает кисть/ластик площадью size×size в форме square|circle."""
        tx, ty = tile
        a = self.area[key]
        size = a["size"]
        lo = -(size // 2) if size % 2 else -(size // 2 - 1)
        hi = size // 2
        c0 = 0.0 if size % 2 else 0.5
        r2 = (size / 2 - 0.2) ** 2
        out = []
        for dy in range(lo, hi + 1):
            for dx in range(lo, hi + 1):
                if a["shape"] == "circle" and (dx - c0) ** 2 + (dy - c0) ** 2 > r2:
                    continue
                x, y = tx + dx, ty + dy
                if self._tile_ok(x, y):
                    out.append((x, y))
        return out

    def _center_camera(self) -> None:
        tp = self.tile_px
        self.cam_ox = clamp_cam(0.0, self.map["width"] * tp, MAP_W)
        self.cam_oy = clamp_cam(0.0, self.map["height"] * tp, VIEW_H)
        self._clamp_camera()

    def _clamp_camera(self) -> None:
        tp = self.tile_px
        self.cam_ox = clamp_cam(self.cam_ox, self.map["width"] * tp, MAP_W)
        self.cam_oy = clamp_cam(self.cam_oy, self.map["height"] * tp, VIEW_H)

    # ----- область карты и ползунки (слайдеры) по её краям -----
    def _map_view_rect(self) -> pygame.Rect:
        return pygame.Rect(MAP_X, VIEW_Y, MAP_W, VIEW_H - STATUS_H)

    def _scroll_max_cam(self, axis: str) -> float:
        """Максимальное смещение камеры по оси (диапазон ползунка), как в _clamp_camera."""
        if axis == "x":
            return max(0.0, self.map["width"] * self.tile_px - MAP_W)
        return max(0.0, self.map["height"] * self.tile_px - VIEW_H)

    def _scrollbars(self) -> dict:
        """{"x": (track, thumb)|None, "y": ...} — полоски внизу/справа области карты.

        Ползунок есть только когда карта по этой оси шире видимой области.
        Длина бегунка пропорциональна видимой доле карты.
        """
        view = self._map_view_rect()
        mw = self.map["width"] * self.tile_px
        mh = self.map["height"] * self.tile_px
        need_x = mw > view.w + 0.5
        need_y = mh > view.h + 0.5
        out: dict = {"x": None, "y": None}
        th, mg = SCROLLBAR_THICK, 3
        if need_x:
            tw = view.w - 2 * mg - (th + mg if need_y else 0)
            track = pygame.Rect(view.x + mg, view.bottom - th - mg, max(28, tw), th)
            tl = int(clamp(track.w * view.w / mw, 28, track.w))
            max_cam = self._scroll_max_cam("x") or 1.0
            ratio = clamp(self.cam_ox / max_cam, 0.0, 1.0)
            thumb = pygame.Rect(track.x + int(round((track.w - tl) * ratio)), track.y + 2, tl, th - 4)
            out["x"] = (track, thumb)
        if need_y:
            th_len = view.h - 2 * mg - (th + mg if need_x else 0)
            track = pygame.Rect(view.right - th - mg, view.y + mg, th, max(28, th_len))
            tl = int(clamp(track.h * view.h / mh, 28, track.h))
            max_cam = self._scroll_max_cam("y") or 1.0
            ratio = clamp(self.cam_oy / max_cam, 0.0, 1.0)
            thumb = pygame.Rect(track.x + 2, track.y + int(round((track.h - tl) * ratio)), th - 4, tl)
            out["y"] = (track, thumb)
        return out

    def _scrollbar_at(self, mpos):
        for axis, pair in self._scrollbars().items():
            if pair is not None and pair[0].collidepoint(mpos):
                return axis, pair[0], pair[1]
        return None

    def _scroll_to(self, axis: str, mpos, grab: int) -> None:
        """Поставить камеру по позиции мыши на ползунке (шаг — целый тайл)."""
        pair = self._scrollbars().get(axis)
        if pair is None:
            self._scroll_drag = None
            return
        track, thumb = pair
        coord = mpos[0] if axis == "x" else mpos[1]
        start = track.x if axis == "x" else track.y
        thumb_len = thumb.w if axis == "x" else thumb.h
        travel = (track.w if axis == "x" else track.h) - thumb_len
        pos = clamp(coord - grab, start, start + max(0, travel))
        ratio = 0.0 if travel <= 0 else (pos - start) / travel
        val = ratio * self._scroll_max_cam(axis)
        tp = _tp_int(self.tile_px)
        if tp > 0:
            val = round(val / tp) * tp
        if axis == "x":
            self.cam_ox = float(val)
        else:
            self.cam_oy = float(val)
        self._clamp_camera()

    def _scrollbar_press(self, mpos) -> bool:
        """Нажали по ползунку: начать перетаскивание (клик по дорожке — прыжок к месту)."""
        hit = self._scrollbar_at(mpos)
        if hit is None:
            return False
        axis, _track, thumb = hit
        coord = mpos[0] if axis == "x" else mpos[1]
        tpos = thumb.x if axis == "x" else thumb.y
        thumb_len = thumb.w if axis == "x" else thumb.h
        grab = (coord - tpos) if thumb.collidepoint(mpos) else thumb_len // 2
        self._scroll_drag = {"axis": axis, "grab": int(grab)}
        self.painting = False
        self.drag = None
        self._pan_start = None
        self._scroll_to(axis, mpos, int(grab))
        return True

    # ------------------------------------------------------------------ геометрия
    def screen_to_tile(self, sx, sy):
        tx = int(math.floor((sx - MAP_X + self.cam_ox) / self.tile_px))
        ty = int(math.floor((sy - VIEW_Y + self.cam_oy) / self.tile_px))
        return tx, ty

    def screen_to_tile_f(self, sx, sy) -> tuple[float, float]:
        return ((sx - MAP_X + self.cam_ox) / self.tile_px, (sy - VIEW_Y + self.cam_oy) / self.tile_px)

    def tile_to_screen(self, tx, ty):
        return (MAP_X + tx * self.tile_px - self.cam_ox, VIEW_Y + ty * self.tile_px - self.cam_oy)

    def _in_map_view(self, mpos) -> bool:
        return MAP_X <= mpos[0] < MAP_X + MAP_W and VIEW_Y <= mpos[1] < CANVAS_H - STATUS_H

    def _in_palette(self, mpos) -> bool:
        return PALETTE_X <= mpos[0] < PALETTE_X + PALETTE_W and VIEW_Y <= mpos[1] < CANVAS_H

    def _in_inspector(self, mpos) -> bool:
        return mpos[0] >= INSPECTOR_X and mpos[1] >= VIEW_Y

    def _tile_ok(self, tx, ty) -> bool:
        return 0 <= tx < self.map["width"] and 0 <= ty < self.map["height"]

    def tile_at(self, mpos):
        if not self._in_map_view(mpos):
            return None
        tx, ty = self.screen_to_tile(*mpos)
        return (tx, ty) if self._tile_ok(tx, ty) else None

    def _in_map_bounds_f(self, fx, fy) -> bool:
        return 0 <= fx < self.map["width"] and 0 <= fy < self.map["height"]

    def push_toast(self, msg: str) -> None:
        self.toasts.append([msg, 2.6])
        if len(self.toasts) > 4:
            self.toasts.pop(0)

    def _editable(self) -> bool:
        L = self._active()
        if not L["visible"]:
            self.push_toast("Активный слой скрыт — включите «Вид»")
            return False
        if L["locked"]:
            self.push_toast("Активный слой закрыт — откройте замок")
            return False
        return True

    # ------------------------------------------------------------------ выбор и инспектор
    def _select(self, sel) -> None:
        self.selected = sel
        self._rebuild_inspector()

    # подэлементы инспектора
    def _L(self, text, x, y, size=12, col="muted"):
        self.ilabels.append((text, (x, y), size, col))

    def _B(self, bid, rect, text, active=False, danger=False):
        self.ibuttons.append({"id": bid, "rect": pygame.Rect(rect), "label": text,
                              "active": active, "danger": danger})

    def _F(self, name, lab, value, rect, numeric=False, int_=False, maxlen=60):
        self.fields[name] = _Field(lab, value, pygame.Rect(rect), numeric=numeric, int_=int_, maxlen=maxlen)

    def _rebuild_inspector(self) -> None:
        self.fields = {}
        self.ibuttons = []
        self.ilabels = []
        self.iimages = []
        x = INSPECTOR_X + 12
        w = INSPECTOR_W - 24
        y = VIEW_Y + 8
        tabw = (w - 8) // 3
        for k, (tid, lab) in enumerate((("props", "Карта"), ("layers", "Слои"), ("coll", "Столкн."))):
            self._B("tab:" + tid, (x + k * (tabw + 4), y, tabw, 26), lab, active=(self.ins_tab == tid))
        y += 38
        if self.ins_tab == "layers":
            self._build_layers_tab(x, y, w)
            return
        if self.ins_tab == "coll":
            self._build_coll_tab(x, y, w)
            return
        sel = self.selected
        if sel is not None and not self._selection_valid(sel):
            self.selected = None
            sel = None
        if sel is None:
            self._build_map_props(x, y, w)
        elif sel[0] == "tile":
            self._build_tile_props(sel[1], x, y, w)
        elif sel[0] == "spawn":
            self._build_spawn_props(x, y, w)
        elif sel[0] == "nav":
            self._build_nav_props(sel[1], x, y, w)
        elif sel[0] == "potion":
            self._build_potion_props(sel[1], x, y, w)
        elif sel[0] == "coin":
            self._build_coin_props(sel[1], x, y, w)
        elif sel[0] == "exit":
            self._build_exit_props(x, y, w)
        elif sel[0] == "trig":
            self._build_trig_props(sel[1], x, y, w)
        elif sel[0] == "sprite":
            self._build_sprite_props(sel[1], sel[2], x, y, w)
        elif sel[0] == "cell":
            self._build_cell_props(sel[1], sel[2], sel[3], x, y, w)

    def _build_coll_tab(self, x, y, w) -> None:
        m = self.map
        walls = sum(sum(r) for r in m["collision"])
        solid_tiles = sum(1 for r in range(m["height"]) for c in range(m["width"])
                          if m.get("tile_solid") and top_tile(m, c, r) >= 0
                          and m["tile_solid"].get(str(top_tile(m, c, r))))
        self._L("Столкновения", x, y, 17, "text")
        y += 28
        for line in ("Игрок не проходит через клетки, помеченные стеной,",
                     "через непроходимые тайлы и через solid-спрайты.",
                     "Стены ставит инструмент «Стены» (C) — форма и",
                     "размер кисти в панели сверху, режим «Ставить/Убрать»."):
            self._L(line, x, y, 10)
            y += 14
        y += 8
        self._B("coll.show", (x, y, w, 26), "Показать на карте: " + ("да" if self.show_coll else "нет"),
                active=self.show_coll)
        y += 32
        self._B("coll.tool", (x, y, w, 26), "Выбрать инструмент «Стены»", active=(self.tool == "wall"))
        y += 40
        self._L(f"Стен нарисовано вручную: {walls} клеток", x, y, 12, "text")
        y += 18
        self._L(f"Клеток под непроходимыми тайлами: {solid_tiles}", x, y, 12)
        y += 18
        self._L(f"Solid-спрайтов: {sum(1 for L in self.layers for sp in L['sprites'] if sp['solid'])}", x, y, 12)
        y += 26
        self._B("coll.perim", (x, y, w, 26), "Обвести периметр карты стенами")
        y += 32
        self._B("coll.clear", (x, y, w, 26), "Очистить все стены вручную", danger=True)
        y += 40
        self._L("Непроходимый ТАЙЛ настраивается в инспекторе тайла:", x, y, 10, "text")
        y += 14
        self._L("выберите тайл в палитре (клик) → «Непроходимый».", x, y, 10)
        y += 14
        self._L("Красный оверлей — стены вручную, оранжевый — тайлы.", x, y, 10)

    def _selection_valid(self, sel) -> bool:
        m = self.map
        if sel[0] == "nav":
            return sel[1] < len(m["navalniy"])
        if sel[0] == "potion":
            return sel[1] < len(m["potions"])
        if sel[0] == "coin":
            return sel[1] < len(m.get("coins") or [])
        if sel[0] == "exit":
            return m.get("exit") is not None
        if sel[0] == "trig":
            return sel[1] < len(m["triggers"])
        if sel[0] == "sprite":
            return sel[1] < len(self.layers) and sel[2] < len(self.layers[sel[1]]["sprites"])
        if sel[0] == "cell":
            return (sel[1] < len(self.layers) and 0 <= sel[2] < m["width"]
                    and 0 <= sel[3] < m["height"])
        return True

    def _build_map_props(self, x, y, w) -> None:
        m = self.map
        self._L("Настройки карты", x, y, 17, "text")
        y += 30
        self._L("Имя карты", x, y, 11)
        self._F("map.name", "", m["name"], (x, y + 4, w, 26), maxlen=60)
        y += 44
        self._L(f"Размер: {m['width']}×{m['height']} (макс {MAP_MAX}×{MAP_MAX})", x, y, 12)
        y += 20
        bw = (w - 12) // 4
        for k, (pw, ph, plab) in enumerate(((40, 23, "40×23"), (100, 100, "100²"),
                                            (200, 200, "200²"), (512, 512, "512²"))):
            self._B(f"map.sz:{pw}x{ph}", (x + k * (bw + 4), y, bw, 26), plab,
                    active=(m["width"] == pw and m["height"] == ph))
        y += 30
        for k, (bid, lab) in enumerate((("map.w:-10", "Ш −10"), ("map.w:+10", "Ш +10"),
                                        ("map.h:-10", "В −10"), ("map.h:+10", "В +10"))):
            self._B(bid, (x + k * (bw + 4), y, bw, 26), lab)
        y += 36
        self._L("Начальная музыка карты", x, y, 12, "text")
        y += 20
        mf = m["start_music"]["file"]
        self._B("music.pick", (x, y, w, 26), mf if mf else "— нет (без музыки) —")
        y += 32
        sm = m["start_music"]
        self._B("music.loop", (x, y, 126, 26), "Луп: " + ("вкл" if sm["loop"] else "выкл"), active=sm["loop"])
        self._B("music.stop", (x + w - 126, y, 126, 26), "Стоп: " + ("да" if sm["stop_on_other"] else "нет"),
                active=sm["stop_on_other"])
        y += 36
        self._L("Здоровье при появлении игрока", x, y, 12, "text")
        y += 20
        mode = m["spawn_hp"]["mode"]
        bw = (w - 8) // 3
        for i, (mid, mlab) in enumerate(SPAWN_HP_MODES):
            self._B("hp.mode:" + mid, (x + i * (bw + 4), y, bw, 26), mlab, active=(mode == mid))
        y += 32
        self._L("«Как было» — HP после телепорта; стартовая карта — полное.", x, y, 10)
        y += 14
        if mode == "fixed":
            self._F("map.hp", f"HP при появлении (1–{PLAYER_MAX_HP})", m["spawn_hp"]["value"],
                    (x, y + 14, 110, 26), numeric=True, int_=True)
            y += 48
        if self.tool == "potion":
            self._L("Вид нового зелья (клик по карте ставит):", x, y, 12, "text")
            y += 20
            for kid, klab, letter, _col in POTION_KINDS:
                self.iimages.append((("potion", kid), pygame.Rect(x, y, 24, 24)))
                self._B("potion.new:" + kid, (x + 30, y, w - 30, 24), f"[{letter}] {klab}", active=(self.potion_kind == kid))
                y += 27
            y += 4
        if self.tool == "coin":
            self._L("Номинал новой монеты (клик по карте ставит):", x, y, 12, "text")
            y += 20
            bw = (w - 3 * 4) // 4
            for k, v in enumerate(COIN_VALUES):
                self._B(f"coin.new:{v}", (x + k * (bw + 4), y, bw, 26), str(v),
                        active=(self.coin_value == v))
            y += 34
        if self.tool == "exit":
            ex = m.get("exit")
            self._L("Выход из подвала (инструмент X):", x, y, 12, "text")
            y += 18
            self._L("Протяните ЛКМ по карте — получится прямоугольник.", x, y, 10)
            y += 14
            self._L("Обычный клик поставит выход 3×3.", x, y, 10)
            y += 14
            _ex_label = "нет" if ex is None else f"({ex['x']}, {ex['y']}) {ex['w']}×{ex['h']}"
            self._L(f"Сейчас: {_ex_label}", x, y, 11, "text")
            y += 20
        walls = sum(sum(r) for r in m["collision"])
        sprites = sum(len(L["sprites"]) for L in self.layers)
        self._L(f"Слоёв: {len(self.layers)}   Стен: {walls}   Спрайтов: {sprites}", x, y, 12)
        y += 18
        self._L(f"Триггеров: {len(m['triggers'])}   Зелий: {len(m['potions'])}   Навальный: {len(m['navalniy'])}", x, y, 12)
        y += 18
        self._L(f"Монет: {len(m.get('coins') or [])}   Выход: {'есть' if m.get('exit') else 'нет'}", x, y, 12)
        y += 22
        self._L("Колесо — зум · СКМ / Space+ЛКМ — панорама по тайлам · ползунки по краям карты", x, y, 10)
        y += 13
        self._L("[ ] — слой · F — привязка к сетке · Ctrl+Z — отмена", x, y, 10)
        y += 13
        self._L("Del — удалить выбранное · H — справка", x, y, 10)

    def _build_tile_props(self, idx: int, x, y, w) -> None:
        self._L(f"Тайл №{idx}", x, y, 17, "text")
        y += 30
        self.iimages.append((idx, pygame.Rect(x, y, 96, 96)))
        self._L(f"Ряд {idx // SHEET_COLS}, колонка {idx % SHEET_COLS} на листе", x, y + 104, 11)
        y += 128
        self._L("Обозначение тайла (имя в редакторе)", x, y, 12, "text")
        self._F("tile.name", "", self.map["tile_names"].get(str(idx), ""), (x, y + 4, w, 26), maxlen=40)
        y += 44
        solid = bool(self.map.get("tile_solid", {}).get(str(idx)))
        self._L("Столкновения", x, y, 12, "text")
        y += 18
        self._B("tile.solid", (x, y, w, 26), "Непроходимый тайл: " + ("да" if solid else "нет"), active=solid)
        y += 32
        self._L("Игрок не пройдёт через клетки с этим тайлом,", x, y, 10)
        y += 13
        self._L("если выше по слоям нет другого тайла.", x, y, 10)
        y += 20
        self._L("Кликните по карте кистью, чтобы поставить тайл.", x, y, 10)

    def _build_spawn_props(self, x, y, w) -> None:
        sp = self.map["spawn"]
        self._L("Спавн игрока", x, y, 17, "text")
        y += 30
        self._L(f"Позиция: ({sp['x']}, {sp['y']})", x, y, 14, "text")
        y += 26
        self._L("Переставить: инструмент «Спавн» (P) и клик", x, y, 10)
        y += 13
        self._L("по новой клетке. Здоровье — в свойствах карты.", x, y, 10)
        y += 20
        self._L("Если спавн стоит в стене — игрок не сможет уйти.", x, y, 10)

    def _build_nav_props(self, i: int, x, y, w) -> None:
        nv = self.map["navalniy"][i]
        self._L("Алексей Навальный (метка)", x, y, 16, "text")
        y += 28
        img = self.navalniy.get(nv["asset"])
        if img is not None:
            ih = 110
            iw = int(ih * img.get_width() / max(1, img.get_height()))
            self.iimages.append((nv["asset"], pygame.Rect(x, y, min(iw, w), ih)))
        self._L(f"Клетка: ({nv['x']}, {nv['y']})", x, y + 116, 12)
        y += 140
        self._L("Вид персонажа", x, y, 12, "text")
        y += 20
        bw = (w - 8) // 3
        for k, a in enumerate(NAVALNIY_ASSETS):
            self._B(f"nav.asset:{a}", (x + k * (bw + 4), y, bw, 26), f"Вид {a}", active=(nv["asset"] == a))
        y += 40
        self._F("nav.name", "Имя", nv["name"], (x, y + 14, w, 26), maxlen=30)
        y += 56
        self._B("nav.delete", (x, y, w, 26), "Удалить метку", danger=True)

    def _build_potion_props(self, i: int, x, y, w) -> None:
        pt = self.map["potions"][i]
        self._L("Зелье", x, y, 17, "text")
        y += 30
        self._L(f"Клетка: ({pt['x']}, {pt['y']})", x, y, 12)
        y += 22
        self._L("Вид зелья (клик — сменить):", x, y, 12, "text")
        y += 20
        for kid, klab, letter, _col in POTION_KINDS:
            self.iimages.append((("potion", kid), pygame.Rect(x, y, 24, 24)))
            self._B("potion.kind:" + kid, (x + 30, y, w - 30, 24), f"[{letter}] {klab}", active=(pt["kind"] == kid))
            y += 27
        y += 8
        self._B("potion.delete", (x, y, w, 26), "Удалить зелье", danger=True)

    def _build_coin_props(self, i: int, x, y, w) -> None:
        c = self.map["coins"][i]
        self._L("Монета", x, y, 17, "text")
        y += 30
        self._L(f"Клетка: ({c['x']}, {c['y']})", x, y, 12)
        y += 22
        self._L("Номинал (клик — сменить):", x, y, 12, "text")
        y += 20
        bw = (w - 3 * 4) // 4
        for k, v in enumerate(COIN_VALUES):
            self._B(f"coin.val:{v}", (x + k * (bw + 4), y, bw, 26), str(v),
                    active=(int(c.get("value", 10)) == v))
        y += 34
        self._F("coin.value", "Свой номинал", int(c.get("value", 10)), (x, y + 14, 140, 26),
                numeric=True, int_=True)
        y += 56
        self._B("coin.delete", (x, y, w, 26), "Удалить монету", danger=True)

    def _build_exit_props(self, x, y, w) -> None:
        ex = self.map.get("exit")
        self._L("Выход из подвала", x, y, 17, "text")
        y += 30
        if ex is None:
            self._L("Выход не поставлен.", x, y, 12)
            return
        self._F("exit.x", "X (клетка)", ex["x"], (x, y + 14, 120, 26), numeric=True, int_=True)
        self._F("exit.y", "Y (клетка)", ex["y"], (x + w - 120, y + 14, 120, 26), numeric=True, int_=True)
        y += 56
        for dim, dlab in (("w", "Ширина"), ("h", "Высота")):
            self._L(f"{dlab}: {ex[dim]}", x, y, 12, "text")
            y += 18
            fw = w - 4 * 42 - 8
            self._B(f"exit.dim:{dim}:-5", (x, y, 38, 26), "-5")
            self._B(f"exit.dim:{dim}:-1", (x + 42, y, 38, 26), "-1")
            self._F(f"exit.{dim}", "", ex[dim], (x + 84, y, fw, 26), numeric=True, int_=True)
            self._B(f"exit.dim:{dim}:+1", (x + 84 + fw + 4, y, 38, 26), "+1")
            self._B(f"exit.dim:{dim}:+5", (x + 84 + fw + 46, y, 38, 26), "+5")
            y += 34
        self._L("Размер тянется также инструментом «Выход» (X).", x, y, 10)
        y += 16
        self._B("exit.delete", (x, y, w, 26), "Убрать выход", danger=True)

    def _build_trig_props(self, i: int, x, y, w) -> None:
        t = self.map["triggers"][i]
        self._L(f"Триггер: {TRIGGER_LABELS[t['type']]}", x, y, 17, "text")
        y += 30
        tw = (w - 2 * 3) // 3
        for k, tt in enumerate(TRIGGER_TYPES):
            r_, c_ = divmod(k, 3)
            self._B("trig.type:" + tt, (x + c_ * (tw + 3), y + r_ * 30, tw, 26), TRIGGER_LABELS[tt],
                    active=(t["type"] == tt))
        y += 64
        self._L("Запуск", x, y, 12, "text")
        y += 18
        aw = (w - 4) // 2
        self._B("trig.act:enter", (x, y, aw, 26), "Вход в зону", active=(t["activate"] == "enter"))
        self._B("trig.act:interact", (x + aw + 4, y, aw, 26), "Клавиша E", active=(t["activate"] == "interact"))
        y += 32
        self._B("trig.once", (x, y, w, 26), "Одноразовый: " + ("да" if t["once"] else "нет"), active=t["once"])
        y += 36
        self._F("trig.x", "X (клетка)", t["x"], (x, y + 14, 120, 26), numeric=True, int_=True)
        self._F("trig.y", "Y (клетка)", t["y"], (x + w - 120, y + 14, 120, 26), numeric=True, int_=True)
        y += 50
        for dim, dlab in (("w", "Ширина"), ("h", "Высота")):
            self._L(f"{dlab}: {t[dim]}", x, y, 12, "text")
            y += 18
            fw = w - 4 * 42 - 8
            self._B(f"trig.dim:{dim}:-5", (x, y, 38, 26), "-5")
            self._B(f"trig.dim:{dim}:-1", (x + 42, y, 38, 26), "-1")
            self._F(f"trig.{dim}", "", t[dim], (x + 84, y, fw, 26), numeric=True, int_=True)
            self._B(f"trig.dim:{dim}:+1", (x + 84 + fw + 4, y, 38, 26), "+1")
            self._B(f"trig.dim:{dim}:+5", (x + 84 + fw + 46, y, 38, 26), "+5")
            y += 34
        ttype = t["type"]
        if ttype == "dialog":
            n = len(t.get("lines", []))
            self._B("trig.lines", (x, y, w, 26), f"Диалог: {n} реплик — открыть редактор…")
            y += 34
        elif ttype == "teleport":
            self._B("trig.target", (x, y, w, 26), "Карта: " + (t.get("target") or "— не выбрана —"))
            y += 34
            self._F("trig.tx", "Целевая X", t["tx"], (x, y + 14, 120, 26), numeric=True, int_=True)
            self._F("trig.ty", "Целевая Y", t["ty"], (x + w - 120, y + 14, 120, 26), numeric=True, int_=True)
            y += 50
        elif ttype == "battle":
            self._L("Режим боя", x, y, 12, "text")
            y += 18
            mw = (w - 8) // 3
            for k, mode in enumerate(BATTLE_MODES):
                self._B("trig.mode:" + mode, (x + k * (mw + 4), y, mw, 26), mode, active=(t.get("mode") == mode))
            y += 34
        elif ttype in ("sound", "music"):
            self._B("trig.file", (x, y, w, 26), "Файл: " + (t.get("file") or "— не выбран —"))
            y += 34
            hw = (w - 4) // 2
            self._B("trig.loop", (x, y, hw, 26), "Луп: " + ("да" if t.get("loop") else "нет"), active=t.get("loop"))
            self._B("trig.stop", (x + hw + 4, y, hw, 26),
                    "Стоп: " + ("да" if t.get("stop_on_other") else "нет"), active=t.get("stop_on_other"))
            y += 34
            self._L("Стоп — прервать, если начнётся другой звук/музыка", x, y, 10)
            y += 16
        y += 8
        self._B("trig.delete", (x, y, w, 26), "Удалить триггер", danger=True)

    def _turn_cell(self, li, cx, cy, drot=0.0, flip=None, reset=False) -> None:
        """Повернуть/зеркалить одну уже поставленную клетку слоя li."""
        if not (0 <= li < len(self.layers) and 0 <= cx < self.map["width"]
                and 0 <= cy < self.map["height"]):
            return
        self._snapshot()
        L = self.layers[li]
        if reset:
            _set_cell_orient(L, cx, cy, 0.0, False, False)
        else:
            rot, fx, fy = _cell_orient(L, cx, cy)
            if flip == "x":
                fx = not fx
            elif flip == "y":
                fy = not fy
            _set_cell_orient(L, cx, cy, (rot + float(drot)) % 360.0, fx, fy)
        self._rebuild_inspector()

    def _rotate_cell_key(self, drot: float) -> None:
        """Клавиши ,/. при выбранной клетке: крутим только её."""
        sel = self.selected
        if sel and sel[0] == "cell":
            self._turn_cell(sel[1], sel[2], sel[3], drot=drot)

    def _rotate_selected_sprite_key(self, drot: float) -> None:
        """Клавиши ,/. при выбранном свободном спрайте: крутим только его."""
        sel = self.selected
        if not sel or sel[0] != "sprite":
            return
        li, si = sel[1], sel[2]
        if 0 <= li < len(self.layers) and si < len(self.layers[li]["sprites"]):
            self._snapshot()
            sp = self.layers[li]["sprites"][si]
            sp["rot"] = (float(sp.get("rot", 0.0)) + drot) % 360.0
            self._rebuild_inspector()

    def _build_cell_props(self, li: int, cx: int, cy: int, x, y, w) -> None:
        L = self.layers[li]
        idx = L["tiles"][cy][cx]
        rot, fx, fy = _cell_orient(L, cx, cy)
        self._L(f"Клетка ({cx}, {cy})", x, y, 17, "text")
        y += 28
        self._L(f"Слой: {L['name']}", x, y, 11)
        y += 18
        self._L(f"Тайл {idx}: {tile_name(self.map, idx)}" if idx >= 0 else "Клетка пустая", x, y, 11)
        y += 24
        _otxt = f"Поворот: {rot:g}°" + (" <->" if fx else "") + (" ^v" if fy else "")
        self._L(_otxt, x, y, 12, "text")
        y += 20
        bw = (w - 3 * 4) // 4
        for k, (bid, lab) in enumerate((("cell.rot:-90", "−90°"), ("cell.rot:90", "+90°"),
                                        ("cell.rot:180", "180°"), ("cell.rot0", "0°"))):
            self._B(bid, (x + k * (bw + 4), y, bw, 26), lab)
        y += 34
        hw = (w - 4) // 2
        self._B("cell.flipx", (x, y, hw, 26), "<-> " + ("вкл" if fx else "выкл"), active=fx)
        self._B("cell.flipy", (x + hw + 4, y, hw, 26), "^v " + ("вкл" if fy else "выкл"), active=fy)
        y += 40
        for line in ("Вращает только эту клетку (,/. — на 90°).",
                     "Следующая клетка крутится кнопками",
                     "«След. клетка» в панели опций."):
            self._L(line, x, y, 10)
            y += 14

    def _build_sprite_props(self, li: int, si: int, x, y, w) -> None:
        L = self.layers[li]
        sp = L["sprites"][si]
        self._L("Свободный спрайт", x, y, 17, "text")
        y += 28
        self._L(f"Тайл {sp['tile']}: {tile_name(self.map, sp['tile'])}"[:40], x, y, 11)
        y += 16
        self._L(f"Слой: {L['name']}", x, y, 11)
        y += 22
        self._L("Масштаб (тайлов) и поворот (градусов)", x, y, 12, "text")
        y += 18
        self._F("spr.scale", "Масштаб", round(sp["scale"], 3), (x, y + 14, 120, 26), numeric=True)
        self._F("spr.rot", "Поворот", round(sp["rot"], 2), (x + w - 120, y + 14, 120, 26), numeric=True)
        y += 50
        bw = (w - 3 * 4) // 4
        for k, (bid, lab) in enumerate((("spr.scale:0.8", "×0.8"), ("spr.scale:1.25", "×1.25"),
                                        ("spr.rot:-90", "−90°"), ("spr.rot:90", "+90°"))):
            self._B(bid, (x + k * (bw + 4), y, bw, 26), lab)
        y += 34
        for k, (bid, lab) in enumerate((("spr.rot:-45", "−45°"), ("spr.rot:45", "+45°"),
                                        ("spr.rot:180", "180°"), ("spr.rot0", "0°"))):
            self._B(bid, (x + k * (bw + 4), y, bw, 26), lab)
        y += 34
        self._L("Зеркало спрайта:", x, y, 12, "text")
        y += 18
        hw = (w - 4) // 2
        self._B("spr.flipx", (x, y, hw, 26),
                "<-> " + ("вкл" if sp.get("flip_x") else "выкл"), active=bool(sp.get("flip_x")))
        self._B("spr.flipy", (x + hw + 4, y, hw, 26),
                "^v " + ("вкл" if sp.get("flip_y") else "выкл"), active=bool(sp.get("flip_y")))
        y += 34
        self._F("spr.x", "X (тайлы)", round(sp["x"], 3), (x, y + 14, 120, 26), numeric=True)
        self._F("spr.y", "Y (тайлы)", round(sp["y"], 3), (x + w - 120, y + 14, 120, 26), numeric=True)
        y += 50
        self._B("spr.solid", (x, y, w, 26), "Проходимость: " + ("непроходим" if sp["solid"] else "проходим"),
                active=sp["solid"])
        y += 34
        self._L("Непроходимый спрайт блокирует игрока по прямоугольнику", x, y, 10)
        y += 16
        self._B("spr.delete", (x, y + 8, w, 26), "Удалить спрайт", danger=True)

    def _build_layers_tab(self, x, y, w) -> None:
        self._L("Слои карты (снизу вверх)", x, y, 16, "text")
        y += 28
        half = (w - 4) // 2
        for i, L in enumerate(self.layers):
            active = (i == self.active_layer)
            label = ("> " if active else "") + L["name"] + f" · {len(L['sprites'])}sp"
            self._B(f"layer.sel:{i}", (x, y, w - 130, 26), label, active=active)
            self._B(f"layer.vis:{i}", (x + w - 126, y, 60, 26), "Вид" if L["visible"] else "Скр.",
                    active=L["visible"])
            self._B(f"layer.lock:{i}", (x + w - 62, y, 62, 26), "Замок" if L["locked"] else "Откр.",
                    active=L["locked"], danger=L["locked"])
            y += 30
        y += 6
        self._B("layer.add", (x, y, half, 26), "+ Слой")
        self._B("layer.del", (x + half + 4, y, half, 26), "Удалить", danger=True)
        y += 32
        self._B("layer.up", (x, y, half, 26), "Выше")
        self._B("layer.down", (x + half + 4, y, half, 26), "Ниже")
        y += 36
        L = self._active()
        self._F("layer.name", "Имя активного слоя", L["name"], (x, y + 14, w, 26), maxlen=24)
        y += 50
        self._B("layer.above", (x, y, w, 26), "Над объектами: " + ("да" if L["above"] else "нет"), active=L["above"])
        y += 34
        self._B("snap.toggle", (x, y, w, 26),
                "Привязка к сетке: " + ("ВКЛ" if self.snap else "ВЫКЛ — свободно"), active=self.snap)
        y += 40
        for line in ("Рисование — в активный слой (выделен).",
                     "Закрытый/скрытый слой нельзя рисовать.",
                     "[ и ] — переключить слой, F — привязка.",
                     "Привязка ВЫКЛ: кисть ставит спрайты где",
                     "угодно (колесо над картой — зум, Ctrl+Z).",
                     "Заливка/прямоугольник работают по клеткам."):
            self._L(line, x, y, 10)
            y += 14

    # ------------------------------------------------------------------ данные объектов
    def _trig_at(self, tx, ty):
        for i in range(len(self.map["triggers"]) - 1, -1, -1):
            t = self.map["triggers"][i]
            if t["x"] <= tx < t["x"] + t["w"] and t["y"] <= ty < t["y"] + t["h"]:
                return i
        return None

    def _nav_at(self, tx, ty):
        for i, n in enumerate(self.map["navalniy"]):
            if n["x"] == tx and n["y"] == ty:
                return i
        return None

    def _potion_at(self, tx, ty):
        for i, p in enumerate(self.map["potions"]):
            if p["x"] == tx and p["y"] == ty:
                return i
        return None

    def _coin_at(self, tx, ty):
        for i, c in enumerate(self.map.get("coins") or []):
            if c["x"] == tx and c["y"] == ty:
                return i
        return None

    def _exit_at(self, tx, ty):
        ex = self.map.get("exit")
        if ex and ex["x"] <= tx < ex["x"] + ex["w"] and ex["y"] <= ty < ex["y"] + ex["h"]:
            return ex
        return None

    def _sprite_at(self, fx: float, fy: float):
        """Самый верхний видимый спрайт под точкой (тайлы). → (li, si) или None."""
        for li in range(len(self.layers) - 1, -1, -1):
            L = self.layers[li]
            if not L["visible"]:
                continue
            for si in range(len(L["sprites"]) - 1, -1, -1):
                if _point_in_sprite(L["sprites"][si], fx, fy):
                    return (li, si)
        return None

    def _delete_selected(self) -> None:
        sel = self.selected
        if sel is None:
            return
        m = self.map
        if sel[0] == "trig":
            target = m["triggers"]
            idx = sel[1]
        elif sel[0] == "nav":
            target = m["navalniy"]
            idx = sel[1]
        elif sel[0] == "potion":
            target = m["potions"]
            idx = sel[1]
        elif sel[0] == "coin":
            target = m["coins"]
            idx = sel[1]
        elif sel[0] == "exit":
            self._snapshot()
            m["exit"] = None
            self.push_toast("Выход убран")
            self._select(None)
            return
        elif sel[0] == "sprite":
            if self.layers[sel[1]]["locked"]:
                self.push_toast("Слой закрыт — спрайт не удалить")
                return
            target = self.layers[sel[1]]["sprites"]
            idx = sel[2]
        else:
            return
        self._snapshot()
        del target[idx]
        self.push_toast("Удалено")
        self._select(None)

    def _set_trig_dim(self, i: int, dim: str, delta: int) -> None:
        t = self.map["triggers"][i]
        mx = self.map["width"] - t["x"] if dim == "w" else self.map["height"] - t["y"]
        t[dim] = int(clamp(t[dim] + delta, 1, mx))

    def _set_trig_type(self, i: int, ttype: str) -> None:
        t = self.map["triggers"][i]
        keep = {k: t[k] for k in ("x", "y", "w", "h", "once", "activate") if k in t}
        t.clear()
        t.update(keep)
        t["type"] = ttype
        _fill_trigger_defaults(t)
        self.trigger_type = ttype

    # ------------------------------------------------------------------ поля инспектора
    def _on_field(self, name: str, fld: _Field) -> None:
        val = fld.value
        m = self.map
        if name == "map.name":
            m["name"] = val[:60] or m["name"]
        elif name == "map.hp":
            m["spawn_hp"]["value"] = int(clamp(fld.number(PLAYER_MAX_HP), 1, PLAYER_MAX_HP))
        elif name == "tile.name":
            if self.selected and self.selected[0] == "tile":
                key = str(self.selected[1])
                if val.strip():
                    m["tile_names"][key] = val
                else:
                    m["tile_names"].pop(key, None)
        elif name == "nav.name":
            if self.selected and self.selected[0] == "nav" and self.selected[1] < len(m["navalniy"]):
                m["navalniy"][self.selected[1]]["name"] = val or NAVALNIY_NAME
        elif name == "layer.name":
            self._active()["name"] = val[:24] or self._active()["name"]
        elif name.startswith("trig.") and self.selected and self.selected[0] == "trig":
            t = m["triggers"][self.selected[1]]
            key = name[5:]
            if key in ("x", "y"):
                t[key] = int(clamp(fld.number(t[key]), 0, (m["width"] if key == "x" else m["height"]) - 1))
                t["w"] = min(t["w"], m["width"] - t["x"])
                t["h"] = min(t["h"], m["height"] - t["y"])
            elif key in ("w", "h"):
                mx = m["width"] - t["x"] if key == "w" else m["height"] - t["y"]
                t[key] = int(clamp(fld.number(t[key]), 1, mx))
            elif key in ("tx", "ty"):
                t[key] = int(clamp(fld.number(t[key]), 0, (m["width"] if key == "tx" else m["height"]) - 1))
        elif name == "coin.value" and self.selected and self.selected[0] == "coin" \
                and self.selected[1] < len(m.get("coins") or []):
            c = m["coins"][self.selected[1]]
            c["value"] = int(clamp(fld.number(c.get("value", 10)), 1, 9999))
        elif name.startswith("exit.") and m.get("exit"):
            ex = m["exit"]
            key = name[5:]
            if key in ("x", "y"):
                ex[key] = int(clamp(fld.number(ex[key]), 0,
                                    (m["width"] if key == "x" else m["height"]) - 1))
                ex["w"] = min(ex["w"], m["width"] - ex["x"])
                ex["h"] = min(ex["h"], m["height"] - ex["y"])
            elif key in ("w", "h"):
                mx = m["width"] - ex["x"] if key == "w" else m["height"] - ex["y"]
                ex[key] = int(clamp(fld.number(ex[key]), 1, mx))
        elif name.startswith("spr.") and self.selected and self.selected[0] == "sprite":
            L = self.layers[self.selected[1]]
            if self.selected[2] >= len(L["sprites"]):
                return
            sp = L["sprites"][self.selected[2]]
            key = name[4:]
            if key == "scale":
                sp["scale"] = float(clamp(fld.number(sp["scale"]), 0.1, 30.0))
            elif key == "rot":
                sp["rot"] = float(fld.number(sp["rot"])) % 360.0
            elif key == "x":
                sp["x"] = float(clamp(fld.number(sp["x"]), 0.0, float(m["width"])))
            elif key == "y":
                sp["y"] = float(clamp(fld.number(sp["y"]), 0.0, float(m["height"])))

    # ------------------------------------------------------------------ кнопки
    def _on_button(self, bid: str) -> None:
        """Верхняя панель: шапка, инструменты, опции кисти и переключатели."""
        if bid.startswith("act:"):
            act = bid[4:]
            if act == "Новая":
                self.new_map()
            elif act == "Открыть":
                self._open_load_modal()
            elif act == "Сохранить":
                self._open_save_modal()
            elif act == "Превью":
                self.app.set_scene(MapPreviewScene(self.app, self.map, self))
            elif act == "Справка":
                self.help_open = not self.help_open
            elif act == "В меню":
                self.app.go_main_menu()
            return
        if bid.startswith("tool:"):
            self.tool = bid[5:]
            self._rebuild_inspector()
            return
        if bid.startswith("shape:"):
            self.area[self._area_key()]["shape"] = bid[6:]
            return
        if bid.startswith("size:"):
            self.area[self._area_key()]["size"] = int(bid[5:])
            return
        if bid.startswith("nrot:"):
            self.new_rot = (self.new_rot + float(bid[5:])) % 360.0
            return
        if bid == "nflip:x":
            self.new_flip_x = not self.new_flip_x
            return
        if bid == "nflip:y":
            self.new_flip_y = not self.new_flip_y
            return
        if bid == "norient0":
            self.new_rot = 0.0
            self.new_flip_x = False
            self.new_flip_y = False
            return
        if bid.startswith("nscale:"):
            self.new_scale = float(clamp(self.new_scale * float(bid[7:]), 0.1, 30.0))
            return
        if bid.startswith("wallmode:"):
            self.wall_mode = bid[9:]
            return
        if bid == "opt:coll":
            self.show_coll = not self.show_coll
        elif bid == "opt:snap":
            self.snap = not self.snap
            self.push_toast("Привязка к сетке: " + ("вкл" if self.snap else "выкл — свободная расстановка"))
            self._rebuild_inspector()
        elif bid == "opt:grid":
            self.show_grid = not self.show_grid
        elif bid == "w-":
            self.resize_map(self.map["width"] - 1, self.map["height"])
        elif bid == "w+":
            self.resize_map(self.map["width"] + 1, self.map["height"])
        elif bid == "h-":
            self.resize_map(self.map["width"], self.map["height"] - 1)
        elif bid == "h+":
            self.resize_map(self.map["width"], self.map["height"] + 1)

    def _inspector_action(self, bid: str) -> None:
        m = self.map
        if bid.startswith(("coll.", "tile.solid")):
            self._coll_action(bid)
            return
        if bid.startswith("cell."):
            if self.selected and self.selected[0] == "cell":
                _li, _cx, _cy = self.selected[1], self.selected[2], self.selected[3]
                if bid.startswith("cell.rot:"):
                    self._turn_cell(_li, _cx, _cy, drot=float(bid.split(":")[1]))
                elif bid == "cell.rot0":
                    self._turn_cell(_li, _cx, _cy, reset=True)
                elif bid == "cell.flipx":
                    self._turn_cell(_li, _cx, _cy, flip="x")
                elif bid == "cell.flipy":
                    self._turn_cell(_li, _cx, _cy, flip="y")
            return
        if bid == "tab:props" or bid == "tab:layers":
            self.ins_tab = bid[4:]
            self._rebuild_inspector()
            return
        if bid == "snap.toggle":
            self.snap = not self.snap
            self.push_toast("Привязка к сетке: " + ("вкл" if self.snap else "выкл — свободная расстановка"))
            self._rebuild_inspector()
            return
        if bid.startswith("map.sz:"):
            pw, ph = bid[7:].split("x")
            self.resize_map(int(pw), int(ph))
            return
        if bid.startswith(("map.w:", "map.h:")):
            delta = int(bid[6:])
            if bid[4] == "w":
                self.resize_map(m["width"] + delta, m["height"])
            else:
                self.resize_map(m["width"], m["height"] + delta)
            return
        if bid.startswith("layer."):
            self._layer_action(bid)
            return
        if bid == "music.pick":
            self.modal = _PickModal("Начальная музыка карты", [(f, f) for f in list_audio_files()],
                                    self._on_music_picked, none_label="— нет (без музыки) —")
        elif bid == "music.loop":
            m["start_music"]["loop"] = not m["start_music"]["loop"]
            self._rebuild_inspector()
        elif bid == "music.stop":
            m["start_music"]["stop_on_other"] = not m["start_music"]["stop_on_other"]
            self._rebuild_inspector()
        elif bid.startswith("hp.mode:"):
            m["spawn_hp"]["mode"] = bid.split(":", 1)[1]
            self._rebuild_inspector()
        elif bid.startswith("potion.new:"):
            self.potion_kind = bid.split(":", 1)[1]
            self._rebuild_inspector()
        elif bid.startswith("potion.kind:") and self.selected and self.selected[0] == "potion":
            self._snapshot()
            m["potions"][self.selected[1]]["kind"] = bid.split(":", 1)[1]
            self._rebuild_inspector()
        elif bid == "potion.delete":
            self._delete_selected()
        elif bid.startswith("coin.new:"):
            self.coin_value = int(bid.split(":", 1)[1])
            self._rebuild_inspector()
        elif bid.startswith("coin.val:") and self.selected and self.selected[0] == "coin":
            self._snapshot()
            m["coins"][self.selected[1]]["value"] = int(bid.split(":", 1)[1])
            self._rebuild_inspector()
        elif bid == "coin.delete":
            self._delete_selected()
        elif bid.startswith("exit.dim:") and m.get("exit"):
            _p, dim, delta = bid.split(":")
            mx = m["width"] - m["exit"]["x"] if dim == "w" else m["height"] - m["exit"]["y"]
            m["exit"][dim] = int(clamp(m["exit"][dim] + int(delta), 1, mx))
            self._rebuild_inspector()
        elif bid == "exit.delete":
            self._delete_selected()
        elif bid.startswith("nav.asset:") and self.selected and self.selected[0] == "nav":
            m["navalniy"][self.selected[1]]["asset"] = bid.split(":", 1)[1]
            self._rebuild_inspector()
        elif bid == "nav.delete":
            self._delete_selected()
        elif bid.startswith("spr.") and self.selected and self.selected[0] == "sprite":
            self._sprite_action(bid)
        elif bid.startswith("trig.") and self.selected and self.selected[0] == "trig":
            self._trig_action(bid)

    def _coll_action(self, bid: str) -> None:
        m = self.map
        if bid == "coll.show":
            self.show_coll = not self.show_coll
        elif bid == "coll.tool":
            self.tool = "wall"
        elif bid == "coll.perim":
            self._snapshot()
            w, h = m["width"], m["height"]
            for x in range(w):
                m["collision"][0][x] = 1
                m["collision"][h - 1][x] = 1
            for y in range(h):
                m["collision"][y][0] = 1
                m["collision"][y][w - 1] = 1
            self.push_toast("Периметр обведён стенами")
        elif bid == "coll.clear":
            self._snapshot()
            for row in m["collision"]:
                for x in range(len(row)):
                    row[x] = 0
            self.push_toast("Стены вручную очищены")
        elif bid == "tile.solid" and self.selected and self.selected[0] == "tile":
            key = str(self.selected[1])
            ts = m.setdefault("tile_solid", {})
            if ts.get(key):
                ts.pop(key, None)
            else:
                ts[key] = True
        self._rebuild_inspector()

    def _layer_action(self, bid: str) -> None:
        layers = self.layers
        if bid.startswith("layer.sel:"):
            self.active_layer = int(bid.split(":")[1])
        elif bid.startswith("layer.vis:"):
            L = layers[int(bid.split(":")[1])]
            L["visible"] = not L["visible"]
        elif bid.startswith("layer.lock:"):
            L = layers[int(bid.split(":")[1])]
            L["locked"] = not L["locked"]
        elif bid == "layer.add":
            if len(layers) < MAX_LAYERS:
                self._snapshot()
                layers.append(default_layer(self.map["width"], self.map["height"], f"Слой {len(layers) + 1}"))
                self.active_layer = len(layers) - 1
            else:
                self.push_toast(f"Максимум слоёв: {MAX_LAYERS}")
        elif bid == "layer.del":
            if len(layers) > 1:
                self._snapshot()
                layers.pop(self.active_layer)
                self.active_layer = clamp(self.active_layer, 0, len(layers) - 1)
                self.selected = None
            else:
                self.push_toast("Нельзя удалить последний слой")
        elif bid in ("layer.up", "layer.down"):
            i = self.active_layer
            j = i + 1 if bid == "layer.up" else i - 1
            if 0 <= j < len(layers):
                self._snapshot()
                layers[i], layers[j] = layers[j], layers[i]
                self.active_layer = j
                self.selected = None
        elif bid == "layer.above":
            L = self._active()
            L["above"] = not L["above"]
        self._rebuild_inspector()

    def _sprite_action(self, bid: str) -> None:
        li, si = self.selected[1], self.selected[2]
        sp = self.layers[li]["sprites"][si]
        if bid.startswith("spr.scale:"):
            self._snapshot()
            sp["scale"] = float(clamp(sp["scale"] * float(bid.split(":")[1]), 0.1, 30.0))
        elif bid.startswith("spr.rot:"):
            self._snapshot()
            sp["rot"] = (float(sp.get("rot", 0.0)) + float(bid.split(":")[1])) % 360.0
        elif bid == "spr.rot0":
            self._snapshot()
            sp["rot"] = 0.0
        elif bid == "spr.flipx":
            self._snapshot()
            sp["flip_x"] = not bool(sp.get("flip_x", False))
        elif bid == "spr.flipy":
            self._snapshot()
            sp["flip_y"] = not bool(sp.get("flip_y", False))
        elif bid == "spr.solid":
            sp["solid"] = not sp["solid"]
        elif bid == "spr.delete":
            self._delete_selected()
            return
        self._rebuild_inspector()

    def _trig_action(self, bid: str) -> None:
        m = self.map
        i = self.selected[1]
        if bid.startswith("trig.type:"):
            self._set_trig_type(i, bid.split(":", 1)[1])
            self._rebuild_inspector()
        elif bid.startswith("trig.act:"):
            m["triggers"][i]["activate"] = bid.split(":", 1)[1]
            self._rebuild_inspector()
        elif bid == "trig.once":
            m["triggers"][i]["once"] = not m["triggers"][i]["once"]
            self._rebuild_inspector()
        elif bid.startswith("trig.dim:"):
            _, dim, delta = bid.split(":")
            self._set_trig_dim(i, dim, int(delta))
            self._rebuild_inspector()
        elif bid == "trig.lines":
            self.modal = _DialogModal("Диалог: собеседники, портреты и реплики по очереди",
                                      m["triggers"][i].get("lines", []),
                                      lambda res, i=i: self._on_lines(i, res), app=self.app)
        elif bid == "trig.target":
            self.modal = _PickModal("Карта для телепорта", [(f, f) for f in list_map_files()],
                                    lambda res, i=i: self._on_target(i, res), none_label="— не выбрана —")
        elif bid.startswith("trig.mode:"):
            m["triggers"][i]["mode"] = bid.split(":", 1)[1]
            self._rebuild_inspector()
        elif bid == "trig.file":
            t = m["triggers"][i]
            self.modal = _PickModal("Аудиофайл (" + ("звук" if t["type"] == "sound" else "музыка") + ")",
                                    [(f, f) for f in list_audio_files()],
                                    lambda res, i=i: self._on_file(i, res), none_label="— не выбран —")
        elif bid == "trig.loop":
            m["triggers"][i]["loop"] = not m["triggers"][i].get("loop", False)
            self._rebuild_inspector()
        elif bid == "trig.stop":
            m["triggers"][i]["stop_on_other"] = not m["triggers"][i].get("stop_on_other", False)
            self._rebuild_inspector()
        elif bid == "trig.delete":
            self._delete_selected()

    def _on_music_picked(self, res) -> None:
        if res is None:
            return
        self._snapshot()
        self.map["start_music"]["file"] = res
        self._rebuild_inspector()

    def _on_lines(self, i, res) -> None:
        if res is None or i >= len(self.map["triggers"]):
            return
        self._snapshot()
        self.map["triggers"][i]["lines"] = res
        self._rebuild_inspector()
        self.push_toast(f"Диалог: {len(res)} реплик")

    def _on_target(self, i, res) -> None:
        if res is None or i >= len(self.map["triggers"]):
            return
        self.map["triggers"][i]["target"] = res
        self._rebuild_inspector()

    def _on_file(self, i, res) -> None:
        if res is None or i >= len(self.map["triggers"]):
            return
        self.map["triggers"][i]["file"] = res
        self._rebuild_inspector()

    # ------------------------------------------------------------------ сохранение/загрузка
    def _open_save_modal(self) -> None:
        default = Path(_safe_filename(self.map["name"])).stem
        self.modal = _TextModal("Сохранить карту", default,
                                "Имя файла (без .json). Сохранится в assets/maps/", self._do_save)

    def _do_save(self, name) -> None:
        if not name:
            return
        MAPS_DIR.mkdir(parents=True, exist_ok=True)
        path = MAPS_DIR / _safe_filename(name)
        out = dict(self.map)
        out["format"] = FORMAT_ID
        out["version"] = FORMAT_VERSION
        try:
            path.write_text(_dump_map_text(out), encoding="utf-8")
        except OSError as exc:
            self.push_toast(f"Ошибка сохранения: {exc}")
            return
        self.push_toast(f"Сохранено: assets/maps/{path.name}")

    def _open_load_modal(self) -> None:
        files = list_map_files()
        self.modal = _PickModal("Открыть карту", [(f, f) for f in files], self._do_load)
        if not files:
            self.push_toast("В assets/maps/ пока нет сохранённых карт")

    def _do_load(self, name) -> None:
        if not name:
            return
        path = MAPS_DIR / name
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            self.push_toast(f"Не удалось открыть: {exc}")
            return
        self._snapshot()
        self.map = normalize_map(data)
        self.active_layer = 0
        self.selected = None
        self._center_camera()
        self._rebuild_inspector()
        self.push_toast(f"Открыта карта: {name}")

    # ============================ UPDATE ============================
    def update(self, dt, inp) -> None:
        self.time += dt
        mpos = tuple(inp.mouse_pos)
        self.hover = self.tile_at(mpos)
        self._build_topbar()
        self.space_down = inp.scancode_down(pygame.KSCAN_SPACE)
        ctrl = inp.scancode_down(pygame.KSCAN_LCTRL) or inp.scancode_down(pygame.KSCAN_RCTRL)

        if self.modal is not None:
            self.modal.update(inp, mpos)
            if self.modal.done:
                cb, res = self.modal.callback, self.modal.result
                self.modal = None
                cb(res)
            self._tick_toasts(dt)
            return

        focus = any(f.focused for f in self.fields.values())
        if inp.scancode_pressed(pygame.KSCAN_ESCAPE):
            if focus:
                for f in self.fields.values():
                    f.focused = False
            elif self.help_open:
                self.help_open = False
            elif self.drag is not None:
                self.drag = None
            elif self.selected is not None:
                self._select(None)
            else:
                self.app.go_main_menu()
                return

        if not focus:
            for sc, tool in TOOL_KEYS.items():
                if inp.scancode_pressed(sc) and not ctrl and self.tool != tool:
                    self.tool = tool
                    self._rebuild_inspector()
            if inp.scancode_pressed(pygame.KSCAN_H):
                self.help_open = not self.help_open
            if inp.scancode_pressed(pygame.KSCAN_F) and not ctrl:
                self.snap = not self.snap
                self.push_toast("Привязка к сетке: " + ("вкл" if self.snap else "выкл — свободно"))
                self._rebuild_inspector()
            _rot_key = 0
            if inp.scancode_pressed(pygame.KSCAN_COMMA):
                _rot_key = -90
            if inp.scancode_pressed(pygame.KSCAN_PERIOD):
                _rot_key = 90
            if _rot_key:
                if self.tool == "select" and self.selected and self.selected[0] == "cell":
                    self._rotate_cell_key(_rot_key)
                elif self.tool == "select" and self.selected and self.selected[0] == "sprite":
                    self._rotate_selected_sprite_key(_rot_key)
                elif self.tool in ("pencil", "fill", "rect"):
                    self.new_rot = (self.new_rot + _rot_key) % 360.0
            if inp.scancode_pressed(pygame.KSCAN_LEFTBRACKET):
                self.active_layer = max(0, self.active_layer - 1)
                self._rebuild_inspector()
            if inp.scancode_pressed(pygame.KSCAN_RIGHTBRACKET):
                self.active_layer = min(len(self.layers) - 1, self.active_layer + 1)
                self._rebuild_inspector()
            if inp.scancode_pressed(pygame.KSCAN_DELETE):
                self._delete_selected()
            if ctrl and inp.scancode_pressed(pygame.KSCAN_Z):
                self.undo()
            if ctrl and inp.scancode_pressed(pygame.KSCAN_S):
                self._open_save_modal()
                self._tick_toasts(dt)
                return

        for name, fld in list(self.fields.items()):
            if fld.feed(inp):
                self._on_field(name, fld)

        if inp.wheel_y:
            if self._in_palette(mpos):
                self.pal_scroll = int(clamp(self.pal_scroll - inp.wheel_y, 0, self._pal_max_scroll()))
            elif self._in_map_view(mpos):
                self._zoom(mpos, inp.wheel_y)

        if inp.mouse_pressed(1):
            hit_field = None
            for f in self.fields.values():
                if f.rect.collidepoint(mpos):
                    hit_field = f
                    break
            for f in self.fields.values():
                f.focused = False
            if hit_field is not None:
                hit_field.focused = True
            elif self._scrollbar_press(mpos):
                pass
            elif self._click_topbar(mpos):
                pass
            elif self._click_inspector(mpos):
                pass
            elif self._in_palette(mpos):
                self._palette_click(mpos)
            elif self._in_map_view(mpos) and not self.space_down:
                self._map_press(mpos, inp)

        # перетаскивание ползунка (слайдера) по краю области карты
        if self._scroll_drag is not None:
            if inp.mouse_down(1):
                self._scroll_to(self._scroll_drag["axis"], mpos, self._scroll_drag["grab"])
            else:
                self._scroll_drag = None

        # Панорама средней кнопкой мыши (СКМ; в pygame это кнопка 2, а 3 — правая),
        # правой кнопкой или Space+ЛКМ. Камера движется по целым тайлам:
        # сдвиг мыши округляется до клеток от точки начала тяги.
        pan_held = (inp.mouse_down(2) or inp.mouse_down(3)
                    or (self.space_down and inp.mouse_down(1)))
        if pan_held and self._scroll_drag is None and (self._pan_start is not None or self._in_map_view(mpos)):
            if self._pan_start is None:
                self._pan_start = (tuple(mpos), (self.cam_ox, self.cam_oy))
                self.painting = False
            (sx, sy), (cox, coy) = self._pan_start
            tp = _tp_int(self.tile_px)
            if tp > 0:
                self.cam_ox = cox - round((mpos[0] - sx) / tp) * tp
                self.cam_oy = coy - round((mpos[1] - sy) / tp) * tp
            self.pan_last = mpos
            self._clamp_camera()
        else:
            self._pan_start = None
            self.pan_last = None

        if self.painting:
            self._continue_paint(mpos, inp)
        if self.drag is not None:
            if inp.mouse_down(1):
                self._drag_update(mpos)
            else:
                self._drag_end(mpos)

        self._clamp_camera()
        self._tick_toasts(dt)

    def _continue_paint(self, mpos, inp) -> None:
        if not inp.mouse_down(1):
            self.painting = False
            self._last_paint = None
            return
        tf = self.screen_to_tile_f(*mpos)
        if not self.snap and self.tool in ("pencil", "eraser") and self._in_map_view(mpos):
            if self.tool == "pencil":
                last = self._last_sprite
                spacing = max(0.25, 0.6 * self.new_scale)
                if last is None or math.hypot(tf[0] - last[0], tf[1] - last[1]) >= spacing:
                    self._place_sprite(tf)
            else:
                self._erase_sprites_at(tf)
            return
        if self.hover is not None and self.hover != self._last_paint:
            prev = self._last_paint or self.hover
            for cell in _line_cells(prev, self.hover):
                self._paint_at(cell, inp)

    def _tick_toasts(self, dt) -> None:
        self.toasts = [[t, tt - dt] for (t, tt) in self.toasts if tt - dt > 0]

    def _click_topbar(self, mpos) -> bool:
        for b in self.topbuttons:
            if b["rect"].collidepoint(mpos):
                self._on_button(b["id"])
                return True
        return False

    def _click_inspector(self, mpos) -> bool:
        if not self._in_inspector(mpos):
            return False
        for b in self.ibuttons:
            if b["rect"].collidepoint(mpos):
                self._inspector_action(b["id"])
                return True
        for key, rect in self.iimages:
            if rect.collidepoint(mpos) and isinstance(key, str) and self.selected and self.selected[0] == "nav":
                self.map["navalniy"][self.selected[1]]["asset"] = key
                self._rebuild_inspector()
                return True
        return True

    # ----- зум -----
    def _zoom(self, mpos, wheel) -> None:
        old = self.tile_px
        factor = 1.12 if wheel > 0 else 1 / 1.12
        new = clamp(old * factor, MIN_TILE_PX, MAX_TILE_PX)
        if abs(new - old) < 1e-6:
            return
        wx = (mpos[0] - MAP_X + self.cam_ox) / old
        wy = (mpos[1] - VIEW_Y + self.cam_oy) / old
        self.tile_px = new
        self.cam_ox = wx * new - (mpos[0] - MAP_X)
        self.cam_oy = wy * new - (mpos[1] - VIEW_Y)
        self._clamp_camera()

    # ----- палитра -----
    def _brush_transform(self):
        """Ориентация следующей поставленной клетки/спрайта: (rot, flip_x, flip_y)."""
        return (round(float(self.new_rot), 1) % 360.0, bool(self.new_flip_x), bool(self.new_flip_y))

    def _pal_cell(self):
        return 30

    def _pal_cols(self):
        return max(1, (PALETTE_W - 16) // self._pal_cell())

    def _pal_max_scroll(self):
        rows = math.ceil(N_TILES / self._pal_cols())
        vis = (CANVAS_H - VIEW_Y - 8) // self._pal_cell()
        return max(0, rows - vis)

    def _palette_click(self, mpos) -> None:
        if mpos[1] < VIEW_Y:
            return
        cell = self._pal_cell()
        cols = self._pal_cols()
        lx = mpos[0] - (PALETTE_X + 8)
        ly = mpos[1] - (VIEW_Y + 8 - self.pal_scroll * cell)
        if lx < 0 or ly < 0:
            return
        c, r = lx // cell, ly // cell
        if c >= cols:
            return
        idx = int(r * cols + c)
        if 0 <= idx < N_TILES:
            self.cur_tile = idx
            self.tool = "pencil"
            self._select(("tile", idx))

    # ----- карта: нажатие -----
    def _map_press(self, mpos, inp) -> None:
        tf = self.screen_to_tile_f(*mpos)
        tile = self.tile_at(mpos)
        if tile is None:
            return
        tx, ty = tile
        tool = self.tool
        m = self.map

        if tool == "picker":
            hit = self._sprite_at(*tf) if not self.snap else None
            if hit is not None:
                _sp = self.layers[hit[0]]["sprites"][hit[1]]
                self.cur_tile = _sp["tile"]
                self.new_rot = float(_sp.get("rot", 0.0)) % 360.0
                self.new_flip_x = bool(_sp.get("flip_x", False))
                self.new_flip_y = bool(_sp.get("flip_y", False))
            else:
                idx = -1
                for L in reversed(self.layers):
                    if L["visible"] and L["tiles"][ty][tx] >= 0:
                        idx = L["tiles"][ty][tx]
                        self.new_rot, self.new_flip_x, self.new_flip_y = _cell_orient(L, tx, ty)
                        break
                if idx < 0:
                    return
                self.cur_tile = idx
            self._select(("tile", self.cur_tile))
            return

        if tool == "spawn":
            self._snapshot()
            m["spawn"] = {"x": tx, "y": ty}
            if m["collision"][ty][tx]:
                self.push_toast("Внимание: спавн стоит в стене")
            self._select(("spawn",))
            self.push_toast(f"Спавн → ({tx}, {ty})")
            return

        if tool == "navalniy":
            self._snapshot()
            m["navalniy"].append({"x": tx, "y": ty, "asset": "1", "name": NAVALNIY_NAME})
            self._select(("nav", len(m["navalniy"]) - 1))
            self.push_toast("Метка Навального — выберите вид в инспекторе")
            return

        if tool == "potion":
            pi = self._potion_at(tx, ty)
            if pi is not None:
                self._select(("potion", pi))
            else:
                self._snapshot()
                m["potions"].append({"kind": self.potion_kind, "x": tx, "y": ty})
                self._select(("potion", len(m["potions"]) - 1))
            return

        if tool == "coin":
            ci = self._coin_at(tx, ty)
            if ci is not None:
                self._select(("coin", ci))
            else:
                self._snapshot()
                m["coins"].append({"x": tx, "y": ty, "value": int(self.coin_value)})
                self._select(("coin", len(m["coins"]) - 1))
            return

        if tool == "exit":
            self.drag = {"kind": "exit_new", "start": (tx, ty), "cur": (tx, ty)}
            return

        if tool == "trigger":
            self.drag = {"kind": "trig_new", "start": (tx, ty), "cur": (tx, ty)}
            return

        if tool == "select":
            self._select_press(mpos, tf, tx, ty)
            return

        if tool in ("pencil", "eraser"):
            if not self._editable():
                return
            self._snapshot()
            if not self.snap:
                if tool == "pencil":
                    self._place_sprite(tf)
                else:
                    self._erase_sprites_at(tf)
                self.painting = True
                return
            self._paint_at((tx, ty), inp)
            self.painting = True
            return

        if tool == "wall":
            self._snapshot()
            self._paint_at((tx, ty), inp)
            self.painting = True
            return

        if tool == "fill":
            if not self._editable():
                return
            self._snapshot()
            self._flood_fill(tx, ty, self.cur_tile)
        elif tool == "rect":
            if not self._editable():
                return
            self.drag = {"kind": "rect", "start": (tx, ty), "cur": (tx, ty)}

    def _place_sprite(self, tf) -> None:
        if not self._in_map_bounds_f(*tf) or not self._editable():
            return
        L = self._active()
        L["sprites"].append({"tile": self.cur_tile, "x": round(tf[0], 3), "y": round(tf[1], 3),
                             "scale": self.new_scale, "rot": round(float(self.new_rot), 1) % 360.0,
                             "flip_x": bool(self.new_flip_x), "flip_y": bool(self.new_flip_y),
                             "solid": False})
        self._last_sprite = tf

    def _erase_sprites_at(self, tf) -> None:
        """Ластик в свободном режиме: удаляет спрайты внутри площади (квадрат или круг)."""
        L = self._active()
        if L["locked"]:
            return
        a = self.area["eraser"]
        half = a["size"] / 2.0
        circle = a["shape"] == "circle"
        for si in range(len(L["sprites"]) - 1, -1, -1):
            sp = L["sprites"][si]
            dx, dy = sp["x"] - tf[0], sp["y"] - tf[1]
            if (circle and math.hypot(dx, dy) <= half) or (not circle and abs(dx) <= half and abs(dy) <= half):
                del L["sprites"][si]

    def _paint_at(self, tile, inp=None) -> None:
        if self.tool not in ("pencil", "eraser", "wall"):
            return
        self._last_paint = tile
        m = self.map
        if self.tool == "wall":
            shift = bool(inp is not None and (inp.scancode_down(pygame.KSCAN_LSHIFT)
                                              or inp.scancode_down(pygame.KSCAN_RSHIFT)))
            erase = shift or self.wall_mode == "erase"
            for x, y in self._area_cells(tile, "wall"):
                m["collision"][y][x] = 0 if erase else 1
            return
        L = self._active()
        if L["locked"] or not L["visible"]:
            return
        val = self.cur_tile if self.tool == "pencil" else -1
        for x, y in self._area_cells(tile, self._area_key()):
            L["tiles"][y][x] = val
            if self.tool == "pencil":
                _r, _fx, _fy = self._brush_transform()
                _set_cell_orient(L, x, y, _r, _fx, _fy)
            else:
                _set_cell_orient(L, x, y, 0.0, False, False)

    def _flood_fill(self, tx, ty, val) -> None:
        L = self._active()
        tiles = L["tiles"]
        _br, _bfx, _bfy = self._brush_transform()
        target = tiles[ty][tx]
        if target == val:
            return
        w, h = self.map["width"], self.map["height"]
        stack = [(tx, ty)]
        seen = set()
        while stack:
            x, y = stack.pop()
            if (x, y) in seen or not (0 <= x < w and 0 <= y < h) or tiles[y][x] != target:
                continue
            seen.add((x, y))
            tiles[y][x] = val
            _set_cell_orient(L, x, y, _br, _bfx, _bfy)
            stack.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))

    # ----- выбор/перенос/растяжка -----
    def _select_press(self, mpos, tf, tx, ty) -> None:
        m = self.map
        if self.selected and self.selected[0] == "trig" and self.selected[1] < len(m["triggers"]):
            t = m["triggers"][self.selected[1]]
            rx, ry = self.tile_to_screen(t["x"] + t["w"], t["y"] + t["h"])
            if abs(mpos[0] - rx) <= 10 and abs(mpos[1] - ry) <= 10:
                self.drag = {"kind": "trig_resize", "i": self.selected[1]}
                return
        ti = self._trig_at(tx, ty)
        if ti is not None:
            t = m["triggers"][ti]
            self._select(("trig", ti))
            self.drag = {"kind": "obj_move", "obj": "trig", "i": ti, "off": (tx - t["x"], ty - t["y"])}
            return
        ni = self._nav_at(tx, ty)
        if ni is not None:
            self._select(("nav", ni))
            self.drag = {"kind": "obj_move", "obj": "nav", "i": ni, "off": (0, 0)}
            return
        pi = self._potion_at(tx, ty)
        if pi is not None:
            self._select(("potion", pi))
            self.drag = {"kind": "obj_move", "obj": "potion", "i": pi, "off": (0, 0)}
            return
        ci = self._coin_at(tx, ty)
        if ci is not None:
            self._select(("coin", ci))
            self.drag = {"kind": "obj_move", "obj": "coin", "i": ci, "off": (0, 0)}
            return
        ex = self._exit_at(tx, ty)
        if ex is not None:
            self._select(("exit",))
            self.drag = {"kind": "obj_move", "obj": "exit", "i": None,
                         "off": (tx - ex["x"], ty - ex["y"])}
            return
        if (m["spawn"]["x"], m["spawn"]["y"]) == (tx, ty):
            self._select(("spawn",))
            self.drag = {"kind": "obj_move", "obj": "spawn", "i": None, "off": (0, 0)}
            return
        hit = self._sprite_at(*tf)
        if hit is not None:
            li, si = hit
            sp = self.layers[li]["sprites"][si]
            self._select(("sprite", li, si))
            if not self.layers[li]["locked"]:
                self.drag = {"kind": "obj_move", "obj": "sprite", "li": li, "si": si,
                             "off": (tf[0] - sp["x"], tf[1] - sp["y"])}
            return
        for li in range(len(self.layers) - 1, -1, -1):
            L = self.layers[li]
            if L["visible"] and L["tiles"][ty][tx] >= 0:
                self._select(("cell", li, tx, ty))
                return
        self._select(None)

    def _drag_update(self, mpos) -> None:
        d = self.drag
        if d["kind"] in ("rect", "trig_new", "exit_new"):
            tile = self.tile_at(mpos)
            if tile is not None:
                d["cur"] = tile
            return
        tf = self.screen_to_tile_f(*mpos)
        tile = self.tile_at(mpos)
        m = self.map
        if d["kind"] == "trig_resize":
            if tile is None:
                return
            t = m["triggers"][d["i"]]
            t["w"] = int(clamp(tile[0] - t["x"] + 1, 1, m["width"] - t["x"]))
            t["h"] = int(clamp(tile[1] - t["y"] + 1, 1, m["height"] - t["y"]))
            return
        if d["kind"] == "obj_move":
            if d["obj"] == "sprite":
                L = self.layers[d["li"]]
                if d["si"] >= len(L["sprites"]):
                    return
                sp = L["sprites"][d["si"]]
                nx = tf[0] - d["off"][0]
                ny = tf[1] - d["off"][1]
                if self.snap:
                    nx = math.floor(nx) + 0.5
                    ny = math.floor(ny) + 0.5
                sp["x"] = float(clamp(nx, 0.0, float(m["width"])))
                sp["y"] = float(clamp(ny, 0.0, float(m["height"])))
                return
            if tile is None:
                return
            tx, ty = tile
            ox, oy = d["off"]
            if d["obj"] == "trig":
                t = m["triggers"][d["i"]]
                t["x"] = int(clamp(tx - ox, 0, m["width"] - t["w"]))
                t["y"] = int(clamp(ty - oy, 0, m["height"] - t["h"]))
            elif d["obj"] == "nav":
                m["navalniy"][d["i"]]["x"], m["navalniy"][d["i"]]["y"] = tx, ty
            elif d["obj"] == "potion":
                m["potions"][d["i"]]["x"], m["potions"][d["i"]]["y"] = tx, ty
            elif d["obj"] == "coin":
                m["coins"][d["i"]]["x"], m["coins"][d["i"]]["y"] = tx, ty
            elif d["obj"] == "exit":
                ex = m.get("exit")
                if ex is not None:
                    ex["x"] = int(clamp(tx - ox, 0, m["width"] - ex["w"]))
                    ex["y"] = int(clamp(ty - oy, 0, m["height"] - ex["h"]))
            elif d["obj"] == "spawn":
                m["spawn"] = {"x": tx, "y": ty}

    def _drag_end(self, mpos) -> None:
        d = self.drag
        self.drag = None
        if d is None:
            return
        if d["kind"] == "rect":
            x, y, w, h = self._norm_rect(d["start"], d["cur"])
            self._snapshot()
            L = self._active()
            if not L["locked"]:
                _br, _bfx, _bfy = self._brush_transform()
                for yy in range(y, y + h):
                    for xx in range(x, x + w):
                        L["tiles"][yy][xx] = self.cur_tile
                        _set_cell_orient(L, xx, yy, _br, _bfx, _bfy)
        elif d["kind"] == "trig_new":
            x, y, w, h = self._norm_rect(d["start"], d["cur"])
            self._snapshot()
            self.map["triggers"].append(make_trigger(self.trigger_type, x, y, w, h))
            self._select(("trig", len(self.map["triggers"]) - 1))
            self.push_toast(f"Триггер «{TRIGGER_LABELS[self.trigger_type]}» добавлен")
        elif d["kind"] == "exit_new":
            x, y, w, h = self._norm_rect(d["start"], d["cur"])
            if w == 1 and h == 1:
                w, h = 3, 3
                x = min(x, max(0, self.map["width"] - w))
                y = min(y, max(0, self.map["height"] - h))
            self._snapshot()
            self.map["exit"] = {"x": x, "y": y, "w": w, "h": h}
            self._select(("exit",))
            self.push_toast("Выход из подвала поставлен")
        elif d["kind"] in ("trig_resize", "obj_move"):
            self._rebuild_inspector()

    def _norm_rect(self, a, b):
        x0, y0 = a
        x1, y1 = b
        return (min(x0, x1), min(y0, y1), abs(x1 - x0) + 1, abs(y1 - y0) + 1)

    # ============================ DRAW ============================
    def draw(self, surf) -> None:
        th = current_theme(self.app.settings)
        tp = _tp_int(self.tile_px)
        self._scaled = _scaled_tiles(self._scaled_cache, self.map_tiles, tp)
        surf.fill(th["bg"])
        self._draw_topbar(surf, th)
        self._draw_palette(surf, th)
        self._draw_map(surf, th)
        self._draw_inspector(surf, th)
        self._draw_status(surf, th)
        self._draw_toasts(surf, th)
        if self.help_open:
            self._draw_help(surf, th)
        if self.modal is not None:
            dim = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 150))
            surf.blit(dim, (0, 0))
            self.modal.draw(surf, th, self.app.fonts)

    def _draw_topbar(self, surf, th) -> None:
        fonts = self.app.fonts
        mouse = pygame.mouse.get_pos()
        # фон шапки и панели опций
        pygame.draw.rect(surf, th["panel"], (0, 0, CANVAS_W, HEADER_H))
        pygame.draw.rect(surf, th["bg"], (0, HEADER_H, CANVAS_W, OPTS_H))
        pygame.draw.line(surf, th["border"], (0, TOPBAR_H - 1), (CANVAS_W, TOPBAR_H - 1), 1)
        pygame.draw.line(surf, th["accent"], (0, HEADER_H - 1), (CANVAS_W, HEADER_H - 1), 1)
        # заголовок: название и размер карты
        draw_text(surf, fonts.current(16), "Редактор карт", (14, 9), th["accent2"])
        sub = f"{self.map['name']} · {self.map['width']}×{self.map['height']}"
        ft = fonts.current(12)
        draw_text(surf, ft, _fit(ft, sub, 236), (14, 32), th["muted"])
        # подписи
        for text, pos, size, col in self.toplabels:
            cc = th["accent2"] if col == "accent" else (th["text"] if col == "text" else th["muted"])
            anchor = "center" if col == "accent" else "topleft"
            draw_text(surf, fonts.current(size), text, pos, cc, anchor=anchor)
        # левая панель инструментов: фон и подпись
        pygame.draw.rect(surf, th["panel"], (0, HEADER_H, RAIL_W, CANVAS_H - HEADER_H))
        pygame.draw.line(surf, th["border"], (RAIL_W - 1, HEADER_H), (RAIL_W - 1, CANVAS_H), 1)
        for b in self.topbuttons:
            hover = b["rect"].collidepoint(mouse)
            if "tool" in b:
                _btn(surf, fonts, th, b["rect"], b["label"], active=(self.tool == b["tool"]),
                     hover=hover, size=11)
                draw_text(surf, fonts.current(10), b["key"], (b["rect"].right - 5, b["rect"].bottom - 3),
                          th["muted"], anchor="bottomright")
            elif b.get("accent"):
                _btn(surf, fonts, th, b["rect"], b["label"], active=True, hover=hover, size=13)
            else:
                _btn(surf, fonts, th, b["rect"], b["label"], active=bool(b.get("active")),
                     danger=bool(b.get("danger")), hover=hover, size=12)

    def _draw_palette(self, surf, th) -> None:
        pygame.draw.rect(surf, th["panel"], (PALETTE_X, VIEW_Y, PALETTE_W, CANVAS_H - VIEW_Y))
        pygame.draw.line(surf, th["border"], (PALETTE_X + PALETTE_W - 1, VIEW_Y),
                         (PALETTE_X + PALETTE_W - 1, CANVAS_H), 1)
        cell = self._pal_cell()
        cols = self._pal_cols()
        x0 = PALETTE_X + 8
        y0 = VIEW_Y + 8 - self.pal_scroll * cell
        thumbs = _scaled_tiles(self._pal_cache, self.tiles, cell - 6)
        clip = pygame.Rect(PALETTE_X, VIEW_Y, PALETTE_W, CANVAS_H - VIEW_Y)
        surf.set_clip(clip)
        first_row = max(0, self.pal_scroll)
        last_row = first_row + (CANVAS_H - VIEW_Y) // cell + 2
        for r in range(first_row, last_row):
            for c in range(cols):
                idx = r * cols + c
                if idx >= N_TILES:
                    break
                x = x0 + c * cell
                y = y0 + r * cell
                pygame.draw.rect(surf, (20, 22, 32), (x, y, cell - 2, cell - 2))
                surf.blit(thumbs[idx], (x + 2, y + 2))
                if idx == self.cur_tile:
                    pygame.draw.rect(surf, th["accent"], (x, y, cell - 2, cell - 2), 2)
                elif self.map["tile_names"].get(str(idx)):
                    pygame.draw.rect(surf, th["accent2"], (x, y, cell - 2, cell - 2), 1)
        surf.set_clip(None)
        hint = self.cur_tile
        mx, my = pygame.mouse.get_pos()
        if self._in_palette((mx, my)):
            lx, ly = mx - x0, my - y0
            if lx >= 0 and ly >= 0 and lx // cell < cols:
                idx = int((ly // cell) * cols + lx // cell)
                if 0 <= idx < N_TILES:
                    hint = idx
        _pf = self.app.fonts.current(11)
        draw_text(surf, _pf, _fit(_pf, f"Палитра: {hint} · {tile_name(self.map, hint)}", PALETTE_W - 16),
                  (PALETTE_X + 8, CANVAS_H - 18), th["muted"])

    def _draw_map(self, surf, th) -> None:
        view = self._map_view_rect()
        surf.fill((10, 12, 20), view)
        surf.set_clip(view)
        m = self.map
        tp = _tp_int(self.tile_px)
        w, h = m["width"], m["height"]
        ox = MAP_X - self.cam_ox
        oy = VIEW_Y - self.cam_oy
        pf = self.app.fonts.current(11)
        c0 = max(0, int((view.left - ox) // tp))
        c1 = min(w, int((view.right - ox) // tp) + 1)
        r0 = max(0, int((view.top - oy) // tp))
        r1 = min(h, int((view.bottom - oy) // tp) + 1)
        # слои под объектами
        for L in self.layers:
            if L["visible"] and not L["above"]:
                _draw_layer(surf, L, self.map_tiles, self._scaled, tp, ox, oy, view, w, h)
        # сетка: видна на любом зуме (в т.ч. минимальном), пока не выключена
        # кнопкой «Сетка»; с привязкой (snap) не связана. На мелком зуме
        # клетка маленькая — линию делаем плотнее, иначе она сливается с тайлами.
        if self.show_grid:
            alpha = 52 if tp < 10 else 22
            layer = pygame.Surface((view.w, view.h), pygame.SRCALPHA)
            for cx in range(c0, c1 + 1):
                x = int(ox + cx * tp) - MAP_X
                pygame.draw.line(layer, (255, 255, 255, alpha), (x, 0), (x, view.h))
            for ry in range(r0, r1 + 1):
                y = int(oy + ry * tp) - VIEW_Y
                pygame.draw.line(layer, (255, 255, 255, alpha), (0, y), (view.w, y))
            surf.blit(layer, view.topleft)
        # столкновения: стены вручную — красные, непроходимые тайлы — оранжевые
        if self.show_coll:
            wall_s = pygame.Surface((tp, tp), pygame.SRCALPHA)
            wall_s.fill((230, 40, 60, 110))
            solid_s = pygame.Surface((tp, tp), pygame.SRCALPHA)
            solid_s.fill((255, 150, 40, 70))
            for ry in range(r0, r1):
                for cx in range(c0, c1):
                    px_, py_ = int(ox + cx * tp), int(oy + ry * tp)
                    if m["collision"][ry][cx]:
                        surf.blit(wall_s, (px_, py_))
                        pygame.draw.line(surf, (255, 90, 110), (px_, py_), (px_ + tp - 1, py_ + tp - 1), 1)
                        pygame.draw.line(surf, (255, 90, 110), (px_ + tp - 1, py_), (px_, py_ + tp - 1), 1)
                    elif cell_blocked(m, cx, ry):
                        surf.blit(solid_s, (px_, py_))
        # спавн: спрайт Димаса на точке появления
        sp = m["spawn"]
        sx, sy = ox + sp["x"] * tp + tp / 2, oy + sp["y"] * tp + tp / 2
        pygame.draw.rect(surf, (60, 230, 110), (int(ox + sp["x"] * tp), int(oy + sp["y"] * tp), tp, tp), 1)
        draw_player(surf, self.app, sx, sy, tp)
        # зелья
        for p in m["potions"]:
            _draw_potion(surf, self.app, p["kind"], ox + p["x"] * tp + tp / 2, oy + p["y"] * tp + tp / 2, tp, t=self.time)
        # монеты (иконка тайла №237) и выход из подвала
        for c in m.get("coins") or []:
            cx_, cy_ = ox + c["x"] * tp + tp / 2, oy + c["y"] * tp + tp / 2
            _draw_coin_tile(surf, cx_, cy_, max(10, int(tp * 0.6)))
            if tp >= 30:
                draw_text(surf, pf, str(int(c.get("value", 10))), (cx_, cy_ + tp * 0.32),
                          (255, 220, 110), anchor="midtop")
        ex = m.get("exit")
        if ex:
            gx, gy = ox + ex["x"] * tp, oy + ex["y"] * tp
            gw, gh = ex["w"] * tp, ex["h"] * tp
            fill = pygame.Surface((max(1, int(gw)), max(1, int(gh))), pygame.SRCALPHA)
            fill.fill((255, 210, 90, 55))
            surf.blit(fill, (int(gx), int(gy)))
            pygame.draw.rect(surf, (255, 210, 90), (int(gx), int(gy), int(gw), int(gh)), 2)
            if gw >= 44 and gh >= 20:
                draw_text(surf, pf, "ВЫХОД", (int(gx) + int(gw) // 2, int(gy) + 3),
                          (255, 220, 120), anchor="midtop")
        # Навальный
        for n in m["navalniy"]:
            _draw_nav(surf, self.navalniy.get(n["asset"]), tp, ox + n["x"] * tp, oy + n["y"] * tp)
            if tp >= 14:
                draw_text(surf, pf, n["name"][:8], (ox + n["x"] * tp + tp / 2, oy + n["y"] * tp + tp + 2),
                          th["text"], anchor="midtop")
        # триггеры
        for i, t in enumerate(m["triggers"]):
            col = TRIGGER_COLORS.get(t["type"], (255, 255, 255))
            gx, gy = ox + t["x"] * tp, oy + t["y"] * tp
            gw, gh = t["w"] * tp, t["h"] * tp
            fill = pygame.Surface((max(1, int(gw)), max(1, int(gh))), pygame.SRCALPHA)
            fill.fill((*col, 55))
            surf.blit(fill, (int(gx), int(gy)))
            pygame.draw.rect(surf, col, (int(gx), int(gy), int(gw), int(gh)), 2)
            tag = TRIGGER_LABELS[t["type"]]
            tag += " · E" if t.get("activate") == "interact" else ""
            tag += " · 1×" if t.get("once") else ""
            draw_text(surf, pf, _fit(pf, tag, max(20, int(gw) - 6)), (int(gx) + 3, int(gy) + 3), col)
            if self.selected == ("trig", i):
                pygame.draw.rect(surf, (255, 255, 255), (int(gx) - 1, int(gy) - 1, int(gw) + 2, int(gh) + 2), 1)
                pygame.draw.rect(surf, (255, 255, 255), (int(gx + gw) - 6, int(gy + gh) - 6, 10, 10))
        # слои над объектами
        for L in self.layers:
            if L["visible"] and L["above"]:
                _draw_layer(surf, L, self.map_tiles, self._scaled, tp, ox, oy, view, w, h)
        # контуры спрайтов: solid — красным, выбранный — жёлтым
        for li, L in enumerate(self.layers):
            if not L["visible"]:
                continue
            for si, sp_ in enumerate(L["sprites"]):
                pts = [(ox + x * tp, oy + y * tp) for x, y in _sprite_corners(sp_)]
                if sp_["solid"]:
                    pygame.draw.polygon(surf, (230, 60, 80), pts, 1)
                if self.selected == ("sprite", li, si):
                    pygame.draw.polygon(surf, (255, 240, 120), pts, 2)
        # выбранная клетка (поворот/зеркало — в инспекторе справа)
        if self.selected and self.selected[0] == "cell":
            _li, _cx, _cy = self.selected[1], self.selected[2], self.selected[3]
            if 0 <= _li < len(self.layers) and 0 <= _cx < w and 0 <= _cy < h:
                pygame.draw.rect(surf, (255, 240, 120),
                                 (int(ox + _cx * tp), int(oy + _cy * tp), int(tp), int(tp)), 2)
        # площадь кисти/ластика под курсором
        if self.hover is not None and self.tool in ("pencil", "eraser", "wall") and self.drag is None:
            if not (self.tool != "wall" and not self.snap):
                col = {"pencil": (255, 255, 255), "eraser": (255, 170, 120), "wall": (230, 60, 80)}[self.tool]
                for cx, cy in self._area_cells(self.hover, self._area_key()):
                    pygame.draw.rect(surf, col, (int(ox + cx * tp), int(oy + cy * tp), tp, tp), 1)
        # призрак следующей клетки: повёрнутый тайл под курсором (привязка вкл)
        if (self.snap and self.tool == "pencil" and self.hover is not None and self.drag is None
                and 0 <= self.cur_tile < len(self._scaled)):
            _gr, _gfx, _gfy = self._brush_transform()
            if _gr or _gfx or _gfy:
                _hx, _hy = self.hover
                _gimg = _oriented_scaled(self._scaled[self.cur_tile], _gr, _gfx, _gfy).copy()
                _gimg.set_alpha(150)
                surf.blit(_gimg, _gimg.get_rect(center=(int(ox + _hx * tp + tp / 2), int(oy + _hy * tp + tp / 2))))
        # призрак свободного спрайта
        if not self.snap and self.tool == "pencil" and self._in_map_view(pygame.mouse.get_pos()) and self.drag is None:
            gf = self.screen_to_tile_f(*pygame.mouse.get_pos())
            ghost = {"tile": self.cur_tile, "x": gf[0], "y": gf[1], "scale": self.new_scale,
                     "rot": round(float(self.new_rot), 1) % 360.0,
                     "flip_x": bool(self.new_flip_x), "flip_y": bool(self.new_flip_y)}
            ghost_surf = pygame.Surface((view.w, view.h), pygame.SRCALPHA)
            _draw_sprite(ghost_surf, self.map_tiles, ghost, tp, ox - MAP_X, oy - VIEW_Y)
            ghost_surf.set_alpha(150)
            surf.blit(ghost_surf, view.topleft)
        # предпросмотр прямоугольника
        if self.drag is not None and self.drag["kind"] in ("rect", "trig_new", "exit_new"):
            x, y, rw, rh = self._norm_rect(self.drag["start"], self.drag["cur"])
            col = ((255, 255, 255) if self.drag["kind"] == "rect"
                   else (255, 210, 90) if self.drag["kind"] == "exit_new"
                   else TRIGGER_COLORS[self.trigger_type])
            if self.drag["kind"] == "rect" and 0 <= self.cur_tile < len(self._scaled):
                _rr, _rfx, _rfy = self._brush_transform()
                _timg = _oriented_scaled(self._scaled[self.cur_tile], _rr, _rfx, _rfy)
                _c0 = max(x, int((view.left - ox) // tp)); _c1 = min(x + rw, int((view.right - ox) // tp) + 1)
                _r0 = max(y, int((view.top - oy) // tp)); _r1 = min(y + rh, int((view.bottom - oy) // tp) + 1)
                for _yy in range(_r0, _r1):
                    for _xx in range(_c0, _c1):
                        surf.blit(_timg, _timg.get_rect(center=(int(ox + _xx * tp + tp / 2), int(oy + _yy * tp + tp / 2))))
            pygame.draw.rect(surf, col, (int(ox + x * tp), int(oy + y * tp), int(rw * tp), int(rh * tp)), 2)
        surf.set_clip(None)
        pygame.draw.rect(surf, th["border"], view, 1)
        self._draw_scrollbars(surf, th)

    def _draw_scrollbars(self, surf, th) -> None:
        """Ползунки (слайдеры) внизу и справа области карты: дорожка + бегунок."""
        bars = self._scrollbars()
        if bars["x"] is None and bars["y"] is None:
            return
        mouse = pygame.mouse.get_pos()
        for axis, pair in bars.items():
            if pair is None:
                continue
            track, thumb = pair
            active = bool(self._scroll_drag) and self._scroll_drag.get("axis") == axis
            hot = active or thumb.collidepoint(mouse) or track.collidepoint(mouse)
            draw_round_panel(surf, track, (13, 15, 24, 205), th["border"], 6, 1, shadow=False)
            fill = th["accent"] if hot else (104, 114, 144)
            draw_round_panel(surf, thumb, fill, th["accent2"] if hot else (150, 160, 190), 6, 1, shadow=False)
        if bars["x"] is not None and bars["y"] is not None:
            view = self._map_view_rect()
            corner = pygame.Rect(view.right - SCROLLBAR_THICK - 3, view.bottom - SCROLLBAR_THICK - 3,
                                 SCROLLBAR_THICK, SCROLLBAR_THICK)
            draw_round_panel(surf, corner, (13, 15, 24, 205), th["border"], 4, 1, shadow=False)

    def _draw_status(self, surf, th) -> None:
        bar = pygame.Rect(MAP_X, CANVAS_H - STATUS_H, MAP_W, STATUS_H)
        pygame.draw.rect(surf, th["panel"], bar)
        L = self._active()
        tool_label = next((lab for tid, lab, _k in TOOLS if tid == self.tool), self.tool)
        parts = [f"{tool_label}", f"Слой: {L['name']}" + (" [скрыт]" if not L["visible"] else "")
                 + (" [закр.]" if L["locked"] else ""),
                 f"сетка {'вкл' if self.show_grid else 'выкл'} / привязка {'вкл' if self.snap else 'выкл'}",
                 f"зум {int(self.tile_px)}px"]
        if self.tool in ("pencil", "fill", "rect") and (self.new_rot % 360 or self.new_flip_x or self.new_flip_y):
            _r = round(float(self.new_rot), 1) % 360.0
            _txt = f"нов.: {_r:g}°" + ("<->" if self.new_flip_x else "") + ("^v" if self.new_flip_y else "")
            if not self.snap:
                _txt += f" ×{self.new_scale:g}"
            parts.append(_txt)
        if self.hover is not None:
            hx, hy = self.hover
            idx = -1
            for LL in reversed(self.layers):
                if LL["visible"] and LL["tiles"][hy][hx] >= 0:
                    idx = LL["tiles"][hy][hx]
                    break
            parts.append(f"({hx}, {hy})")
            parts.append(f"тайл {idx}: {tile_name(self.map, idx)}" if idx >= 0 else "пусто")
            parts.append("стена" if self.map["collision"][hy][hx] else "проходимо")
        text = _fit(self.app.fonts.current(12), "  ·  ".join(parts), bar.w - 12)
        draw_text(surf, self.app.fonts.current(12), text, (bar.x + 8, bar.centery - 8), th["text"])

    def _draw_inspector(self, surf, th) -> None:
        panel = pygame.Rect(INSPECTOR_X, VIEW_Y, INSPECTOR_W, CANVAS_H - VIEW_Y)
        pygame.draw.rect(surf, th["panel"], panel)
        pygame.draw.line(surf, th["border"], (INSPECTOR_X, VIEW_Y), (INSPECTOR_X, CANVAS_H), 1)
        fonts = self.app.fonts
        mouse = pygame.mouse.get_pos()
        for text, pos, size, col in self.ilabels:
            cc = th["text"] if col == "text" else th["muted"]
            lf = fonts.current(size)
            draw_text(surf, lf, _fit(lf, text, INSPECTOR_W - 24), pos, cc)
        for key, rect in self.iimages:
            if isinstance(key, str):
                img = self.navalniy.get(key)
                if img is not None:
                    surf.blit(pygame.transform.smoothscale(img, rect.size), rect.topleft)
                    pygame.draw.rect(surf, th["border"], rect, 1)
            elif isinstance(key, tuple) and key and key[0] == "potion":
                pygame.draw.rect(surf, (20, 22, 32), rect)
                _pim = _potion_image(self.app, key[1], rect.h)
                if _pim is not None:
                    surf.blit(_pim, _pim.get_rect(center=rect.center))
                pygame.draw.rect(surf, th["border"], rect, 1)
            else:
                pygame.draw.rect(surf, (20, 22, 32), rect.inflate(4, 4))
                surf.blit(pygame.transform.scale(self.tiles[key], rect.size), rect.topleft)
                pygame.draw.rect(surf, th["border"], rect, 1)
        for f in self.fields.values():
            f.draw(surf, th, fonts)
        for b in self.ibuttons:
            _btn(surf, fonts, th, b["rect"], b["label"], active=b["active"], danger=b["danger"],
                 hover=b["rect"].collidepoint(mouse), size=12)

    def _draw_toasts(self, surf, th) -> None:
        f = self.app.fonts.current(13)
        for i, (msg, _tt) in enumerate(self.toasts[-3:]):
            r = pygame.Rect(MAP_X + 12, CANVAS_H - 64 - i * 28, MAP_W - 24, 24)
            draw_round_panel(surf, r, th["panel"], th["accent2"], 8, 1)
            draw_text(surf, f, _fit(f, msg, r.w - 16), (r.x + 8, r.centery - 8), th["text"])

    def _draw_help(self, surf, th) -> None:
        overlay = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        surf.blit(overlay, (0, 0))
        lines = [
            "СПРАВКА — РЕДАКТОР КАРТ (День 3)",
            "",
            "Инструменты: B Кисть · E Ластик · G Заливка · R Прямоугольник · I Пипетка",
            "   V Выбор (перенос, угол — размер) · P Спавн · N Навальный · T Триггер",
            "   C Стена (проходимость клетки) · O Зелье · U Монета · X Выход (протянуть)",
            "Монеты ставятся кликом (номинал 5/10/15/25 или свой — в инспекторе).",
            "Слои: [ и ] — переключить активный слой. Вкладка «Слои» в инспекторе:",
            "   вид, замок, порядок, «над объектами», имя.",
            "Сетка: кнопка «Сетка» — линии клеток на любом зуме. F — привязка вкл/выкл.",
            "   С привязкой тайлы ложатся по клеткам. Без привязки кисть ставит свободные",
            "   спрайты где угодно (масштаб, поворот, проходимость — в инспекторе спрайта).",
            "Новый спрайт без привязки: поворот, зеркало и масштаб — кнопки в панели опций",
            "   (клавиши ,/. — поворот на 90°). Палитра слева не поворачивается.",
            "Поворот клетки: клавиши ,/. и кнопки «След. клетка» в панели опций;",
            "   уже поставленную клетку можно крутить — инструмент «Выбор», клик по клетке.",
            "Выбранный спрайт: поворот кнопками и зеркало — в его инспекторе.",
            "Диалог: кнопка в триггере. Реплики по очереди: собеседник из игры, портрет",
            "   из файлов игры (картинки в assets/), текст. Превью: E / Пробел / клик — дальше.",
            "Ctrl+Z — отмена (до 60 шагов). Ctrl+S — сохранить. Del — удалить выбранное.",
            "Зум: колесо над картой. Панорама по тайлам: средняя кнопка мыши (СКМ),",
            "   правая кнопка или Space+ЛКМ. По краям области карты — ползунки (слайдеры).",
            "Превью: ходьба как в игре (масштаб 64px, взгляд за курсором), E — действие, G — подсветка, Esc — назад.",
            "",
            "Esc — снять выделение; повторно — выход в главное меню.  H — закрыть справку.",
        ]
        fnt = self.app.fonts.current(14)
        yy = 60
        for ln in lines:
            draw_text(surf, fnt, ln, (60, yy), th["text"])
            yy += 25

    # ------------------------------------------------------------------ жизненный цикл
    def enter(self) -> None:
        # Редактор не запускает меню-музыку: это рабочий инструмент.
        self._center_camera()

    def leave(self) -> None:
        self.modal = None
        self.drag = None


# ----------------------------------------------------------------------------
# Превью карты: ходьба, коллизии, триггеры, диалоги, звук/музыка, зелья, телепорт
# ----------------------------------------------------------------------------
def _game_consts() -> dict:
    """Числа зелий и бафов из боя игры (те же, что в battle.py)."""
    from game.game import battle as b
    return {"POISON_TOTAL_DMG": b.POISON_TOTAL_DMG, "POISON_TICK_SEC": b.POISON_TICK_SEC,
            "POISON_TICK_DMG": b.POISON_TICK_DMG, "RAINBOW_TICK_SEC": b.RAINBOW_TICK_SEC,
            "RAINBOW_TICKS": b.RAINBOW_TICKS, "RAINBOW_HP_MIN": b.RAINBOW_HP_MIN,
            "RAINBOW_HP_MAX": b.RAINBOW_HP_MAX, "SPEED_POTION_MULT": b.SPEED_POTION_MULT,
            "SPEED_POTION_DURATION": b.SPEED_POTION_DURATION}


_GAME_SPEAKERS = {SPEAKER_SERGEY, SPEAKER_PLAYER, SPEAKER_ANYA, SPEAKER_FAMSUL, SPEAKER_SAINT}
_PLACEHOLDER_CACHE: dict = {}


def _placeholder_portrait(who: str) -> pygame.Surface:
    """Силуэт для собеседника без портрета (чтобы окно диалога не пустело)."""
    if who not in _PLACEHOLDER_CACHE:
        surf = pygame.Surface((256, 256), pygame.SRCALPHA)
        surf.fill((28, 30, 44, 255))
        col = NAME_COLORS.get(who, (150, 160, 190))
        pygame.draw.circle(surf, col, (128, 96), 52)
        pygame.draw.ellipse(surf, col, (56, 158, 144, 150))
        _PLACEHOLDER_CACHE[who] = surf
    return _PLACEHOLDER_CACHE[who]


class _MapDialogue(DialogueController):
    """Настоящий контроллер диалогов игры (печать, звуки, эмоции, пропуск).
    Отличие только в портретах: картинки из assets/ карты и силуэт, если портрета нет."""

    def _get_portrait(self, who: str, mood: str):
        line = self.current_line or {}
        rel = line.get("portrait", "")
        if rel:
            img = portrait_surface(self.app, rel)
            if img is not None:
                return img, NAME_COLORS.get(who, (255, 255, 255))
        if who in _GAME_SPEAKERS:
            return super()._get_portrait(who, mood)
        return _placeholder_portrait(who), NAME_COLORS.get(who, (235, 235, 245))


class MapPreviewScene(BaseScene):
    """Превью карты — точь-в-точь как настоящая игра (День 3): тайл 64px,
    те же спрайты/зелья/монеты/Навальный/HUD, взгляд за курсором, настоящие
    диалоги, таймеры зелий как в бою, телепорт с переносом HP.
    Подсветка триггеров/стен/выхода для отладки — клавиша G (по умолчанию выкл)."""
    name = "map_preview"
    esc_to_back = False

    def __init__(self, app, map_data, editor) -> None:
        super().__init__(app, title="")
        self.app = app
        self.editor = editor
        self.tiles = load_tiles()
        self.map_tiles = load_map_tiles()
        self.tile_icons = load_tile_icons()
        self.navalniy = load_navalniy()
        self.tile_px = float(WORLD_TILE)
        self._scaled_cache: dict = {}
        self.toasts: list[list] = []
        self.dialog_ctrl = _MapDialogue(app)
        self.rng = random.Random()
        self.hp = float(PLAYER_MAX_HP)
        self.mana = float(PLAYER_MAX_MANA)
        self.speed_timer = 0.0
        self.poison_left = 0.0
        self.poison_tick = 0.0
        self.rain_ticks = 0
        self.rain_tick = 0.0
        self.rain_hp = 0.0
        self.rain_mana = 0.0
        self.carry_hp: float | None = None
        self.facing = "down"
        self.moving = False
        self.anim_t = 0.0
        self.map: dict = {}
        self.solid_boxes: list = []
        self.fired: set[int] = set()
        self.inside: set[int] = set()
        self.picked: set[int] = set()
        self.picked_coins: set[int] = set()
        self.coins = 0
        self.floaters: list = []
        self.debug_overlay = False
        self.sounds: list[dict] = []
        self.music: dict | None = None
        self.navalniy_visible = False
        self._open_door_cells: set = set()
        self._door_cells: set = set()
        self.px = 0.0
        self.py = 0.0
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.prompt = ""
        self._load_map(map_data, arrived_by_teleport=False, start_audio=False)

    # ------------------------------------------------------------------ загрузка карты
    def _load_map(self, data: dict, *, arrived_by_teleport: bool, at: tuple | None = None,
                  start_audio: bool = True) -> None:
        self._stop_audio()
        self.dialog_ctrl.stop()
        self.map = data
        self.solid_boxes = _solid_boxes(data)
        self.navalniy_visible = False
        self._open_door_cells = set()
        self._door_cells = shop_door_cells(data)
        self.fired = set()
        self.inside = set()
        self.picked = set()
        self.picked_coins = set()
        self.coins = 0
        self.floaters = []
        self.prompt = ""
        self.speed_timer = 0.0
        self.poison_left = self.rain_ticks = 0
        self.facing, self.moving = "down", False
        sp = self.map["spawn"]
        ax, ay = at if at is not None else (sp["x"], sp["y"])
        self.px = clamp(ax, 0, self.map["width"] - 1) + 0.5
        self.py = clamp(ay, 0, self.map["height"] - 1) + 0.5
        hp_cfg = self.map["spawn_hp"]
        if hp_cfg["mode"] == "fixed":
            self.hp = float(hp_cfg["value"])
        elif hp_cfg["mode"] == "keep" and arrived_by_teleport and self.carry_hp is not None:
            self.hp = float(clamp(self.carry_hp, 1, PLAYER_MAX_HP))
        else:
            self.hp = float(PLAYER_MAX_HP)
        self.carry_hp = None
        self._snap_camera()
        if start_audio:
            self._start_start_music()

    def _snap_camera(self) -> None:
        self.cam_x, self.cam_y = self._cam_target(self._tp())

    def _tp(self) -> int:
        return _tp_int(self.tile_px)

    def _cam_target(self, tp: int) -> tuple[float, float]:
        mw = self.map["width"] * tp
        mh = self.map["height"] * tp
        tx = self.px * tp - CANVAS_W / 2
        ty = self.py * tp - CANVAS_H / 2
        return clamp_cam(tx, mw, CANVAS_W), clamp_cam(ty, mh, CANVAS_H)

    # ------------------------------------------------------------------ аудио (pygame.mixer)
    def _start_start_music(self) -> None:
        sm = self.map.get("start_music") or {}
        if sm.get("file"):
            self._start_audio("music", -1, {"file": sm["file"], "loop": sm.get("loop", True),
                                            "stop_on_other": sm.get("stop_on_other", False)})

    def _stop_audio(self) -> None:
        for s in self.sounds:
            try:
                s["ch"].stop()
            except (pygame.error, AttributeError):
                pass
        self.sounds = []
        if pygame.mixer.get_init():
            try:
                pygame.mixer.music.stop()
            except pygame.error:
                pass
        self.music = None

    def _start_audio(self, kind: str, src: int, data: dict) -> None:
        rel = data.get("file", "")
        path = ASSETS_DIR / rel if rel else None
        if path is None or not path.exists():
            self.push_toast(f"Файл не найден: {rel or '(пусто)'}")
            return
        if not pygame.mixer.get_init():
            self.push_toast("Звук недоступен (mixer не запущен)")
            return
        # новый звук/музыка останавливает помеченные «стоп»
        for s in list(self.sounds):
            if s["stop_on_other"]:
                s["ch"].stop()
                self.sounds.remove(s)
        if self.music is not None and self.music["stop_on_other"] and kind == "sound":
            self._stop_music()
        try:
            if kind == "music":
                pygame.mixer.music.load(str(path))
                pygame.mixer.music.play(loops=-1 if data.get("loop", True) else 0)
                self.music = {"file": rel, "loop": data.get("loop", True),
                              "stop_on_other": data.get("stop_on_other", False), "src": src}
            else:
                snd = pygame.mixer.Sound(str(path))
                ch = snd.play(loops=-1 if data.get("loop", False) else 0)
                if ch is None:
                    self.push_toast("Нет свободного канала для звука")
                    return
                self.sounds.append({"src": src, "snd": snd, "ch": ch,
                                    "stop_on_other": data.get("stop_on_other", False)})
        except pygame.error as exc:
            self.push_toast(f"Не удалось проиграть «{rel}»: {exc}")

    def _stop_music(self) -> None:
        self.music = None
        try:
            pygame.mixer.music.stop()
        except pygame.error:
            pass

    # ------------------------------------------------------------------ жизненный цикл
    def enter(self) -> None:
        try:
            self.app.music.stop()
        except AttributeError:
            pass
        self._start_start_music()

    def leave(self) -> None:
        self._stop_audio()
        self.dialog_ctrl.stop()

    def push_toast(self, msg: str, t: float = 3.0) -> None:
        self.toasts.append([msg, t])
        if len(self.toasts) > 4:
            self.toasts.pop(0)

    # ------------------------------------------------------------------ коллизии
    def _blocked(self, x: float, y: float) -> bool:
        r = PLAYER_RADIUS / WORLD_TILE
        m = self.map
        for cx in (x - r, x + r - 1e-4):
            for cy in (y - r, y + r - 1e-4):
                tx, ty = int(math.floor(cx)), int(math.floor(cy))
                if not (0 <= tx < m["width"] and 0 <= ty < m["height"]):
                    return True
                if (tx, ty) in self._open_door_cells:
                    continue
                if (tx, ty) in self._door_cells:
                    # В превью двери магазина тоже управляются динамически:
                    # до триггера музыки они закрыты, после — открыты.
                    return True
                if cell_blocked(m, tx, ty, visible_only=True):
                    return True
        for bx0, by0, bx1, by1 in self.solid_boxes:
            if x + r > bx0 and x - r < bx1 and y + r > by0 and y - r < by1:
                return True
        return False

    def _try_move(self, mx: float, my: float) -> None:
        if mx and not self._blocked(self.px + mx, self.py):
            self.px += mx
        if my and not self._blocked(self.px, self.py + my):
            self.py += my

    def _face_cursor(self, inp) -> None:
        """Димас смотрит туда, где курсор (как в Дне 1/2/3): направление спрайта
        по вектору от игрока к мыши, с тем же порогом 1.15, что в игре."""
        mpos = getattr(inp, "mouse_pos", None)
        if mpos is None:
            xy = getattr(inp, "mouse_pos_xy", None)
            if xy is None:
                return
            try:
                mpos = xy()
            except Exception:
                return
        mx, my = float(mpos[0]), float(mpos[1])
        tx, ty = self._cam_target(self._tp())
        wx = (tx + mx) / WORLD_TILE
        wy = (ty + my) / WORLD_TILE
        ax, ay = wx - self.px, wy - self.py
        if ax * ax + ay * ay <= 0.003:
            return
        if abs(ax) > abs(ay) * 1.15:
            self.facing = "right" if ax > 0 else "left"
        else:
            self.facing = "down" if ay > 0 else "up"

    # ------------------------------------------------------------------ обновление
    def update(self, dt, inp) -> None:
        self.time += dt
        if self.dialog_ctrl.active:
            # диалог — настоящий контроллер игры: Space/Enter/клик дальше, Esc — пропуск всех реплик
            self.dialog_ctrl.update(dt, inp)
            self._tick_status(dt)
            self._frame_tail(dt)
            return
        if inp.scancode_pressed(pygame.KSCAN_ESCAPE):
            self._back_to_editor()
            return
        if inp.scancode_pressed(pygame.KSCAN_G):
            self.debug_overlay = not self.debug_overlay
            self.push_toast("Подсветка триггеров/выхода в превью: "
                            + ("вкл" if self.debug_overlay else "выкл — как в игре"))

        dx = dy = 0.0
        if inp.scancode_down(pygame.KSCAN_W) or inp.scancode_down(pygame.KSCAN_UP):
            dy -= 1
        if inp.scancode_down(pygame.KSCAN_S) or inp.scancode_down(pygame.KSCAN_DOWN):
            dy += 1
        if inp.scancode_down(pygame.KSCAN_A) or inp.scancode_down(pygame.KSCAN_LEFT):
            dx -= 1
        if inp.scancode_down(pygame.KSCAN_D) or inp.scancode_down(pygame.KSCAN_RIGHT):
            dx += 1
        self.moving = bool(dx or dy)
        if self.moving:
            if dx and (abs(dx) >= abs(dy)):
                self.facing = "right" if dx > 0 else "left"
            else:
                self.facing = "down" if dy > 0 else "up"
            self.anim_t += dt
        self._face_cursor(inp)
        if dx and dy:
            dx *= 0.7071
            dy *= 0.7071
        mult = _game_consts()["SPEED_POTION_MULT"] if self.speed_timer > 0 else 1.0
        step = PLAYER_SPEED / WORLD_TILE * mult * dt   # 270 px/с игры → тайлов/с
        if dx:
            self._try_move(dx * step, 0.0)
        if dy:
            self._try_move(0.0, dy * step)

        self._tick_status(dt)

        ptx, pty = int(math.floor(self.px)), int(math.floor(self.py))
        for i, p in enumerate(self.map["potions"]):
            if i not in self.picked and p["x"] == ptx and p["y"] == pty:
                self.picked.add(i)
                self._apply_potion(p["kind"])
        for i, c in enumerate(self.map.get("coins") or []):
            if i not in self.picked_coins and c["x"] == ptx and c["y"] == pty:
                self.picked_coins.add(i)
                self.coins += int(c.get("value", 5))
                self._floater(f"+{int(c.get('value', 5))}", (255, 214, 90))
                try:
                    self.app.sounds.play_synth("coin", volume=0.7)
                except Exception:
                    pass

        self.prompt = ""
        now_inside: set[int] = set()
        for i, t in enumerate(self.map["triggers"]):
            _ex = 1.0 if t.get("type") == "music" else 0.0
            if t["x"] - _ex <= self.px < t["x"] + t["w"] + _ex \
                    and t["y"] - _ex <= self.py < t["y"] + t["h"] + _ex:
                now_inside.add(i)
        entered = now_inside - self.inside
        self.inside = now_inside
        for i in sorted(entered):
            t = self.map["triggers"][i]
            if t.get("activate", "enter") == "enter" and not (t.get("once") and i in self.fired):
                if self._fire(i):
                    return
        interact_ids = [i for i in sorted(now_inside)
                        if self.map["triggers"][i].get("activate") == "interact"
                        and not (self.map["triggers"][i].get("once") and i in self.fired)]
        if interact_ids:
            t = self.map["triggers"][interact_ids[0]]
            self.prompt = "[E] взаимодействие"
            if inp.scancode_pressed(pygame.KSCAN_E):
                if self._fire(interact_ids[0]):
                    return
        self._frame_tail(dt)

    def _tick_status(self, dt: float) -> None:
        """Регенерация маны и таймеры зелий — как в бою (яд тикает по 5 HP, не убивает)."""
        c = _game_consts()
        if self.speed_timer > 0:
            self.speed_timer = max(0.0, self.speed_timer - dt)
        self.mana = min(PLAYER_MAX_MANA, self.mana + PLAYER_MANA_REGEN * dt)
        if self.poison_left > 0:
            self.poison_tick -= dt
            if self.poison_tick <= 0:
                self.poison_tick += c["POISON_TICK_SEC"]
                dmg = min(c["POISON_TICK_DMG"], self.poison_left)
                self.poison_left = max(0.0, self.poison_left - dmg)
                self.hp = max(1.0, self.hp - dmg)
        if self.rain_ticks > 0:
            self.rain_tick -= dt
            if self.rain_tick <= 0:
                self.rain_tick += c["RAINBOW_TICK_SEC"]
                self.rain_ticks -= 1
                self.hp = min(PLAYER_MAX_HP, self.hp + self.rain_hp / c["RAINBOW_TICKS"])
                self.mana = min(PLAYER_MAX_MANA, self.mana + self.rain_mana / c["RAINBOW_TICKS"])

    def _frame_tail(self, dt: float) -> None:
        self.sounds = [s for s in self.sounds if s["ch"].get_busy()]
        tp = self._tp()
        tx, ty = self._cam_target(tp)
        k = 1.0 - math.exp(-9.0 * max(0.0, dt))
        self.cam_x += (tx - self.cam_x) * k
        self.cam_y += (ty - self.cam_y) * k
        if abs(tx - self.cam_x) < 0.5:
            self.cam_x = tx
        if abs(ty - self.cam_y) < 0.5:
            self.cam_y = ty
        mw, mh = self.map["width"] * tp, self.map["height"] * tp
        self.cam_x = clamp_cam(self.cam_x, mw, CANVAS_W)
        self.cam_y = clamp_cam(self.cam_y, mh, CANVAS_H)
        self.toasts = [[t, tt - dt] for (t, tt) in self.toasts if tt - dt > 0]
        alive = []
        for fl in self.floaters:
            fl[4] -= dt
            fl[3] -= dt * 0.9
            if fl[4] > 0:
                alive.append(fl)
        self.floaters = alive

    def _floater(self, text: str, color) -> None:
        """Всплывающая надпись над игроком (подбор зелья/монеты — как в Дне 3)."""
        self.floaters.append([text, color, self.px, self.py - 1.1, 1.25])
        if len(self.floaters) > 6:
            self.floaters.pop(0)

    def _back_to_editor(self) -> None:
        self._stop_audio()
        self.dialog_ctrl.stop()
        self.app.set_scene(self.editor)

    # ------------------------------------------------------------------ триггеры
    def _fire(self, i: int) -> bool:
        """Срабатывание триггера. True — сцена сменила карту (дальше кадр не обрабатываем)."""
        t = self.map["triggers"][i]
        if t.get("once"):
            self.fired.add(i)
        kind = t["type"]
        if kind == "dialog":
            lines = [l for l in t.get("lines", []) if l.get("text")]
            if not lines:
                self.push_toast("Диалог пуст")
            else:
                after = t.get("after", "")
                if after == "shop" and not self.navalniy_visible:
                    return False
                on_done = None
                if after == "shop":
                    on_done = lambda info: self.push_toast("В игре: после диалога откроется магазин Навального")
                elif after == "exit":
                    on_done = lambda info: self.push_toast("В игре: выход из подвала — День 3 пройден")
                self._start_dialog(lines, on_complete=on_done)
        elif kind == "teleport":
            target = t.get("target", "")
            if not target:
                self.push_toast("Телепорт без карты — выберите карту в инспекторе")
                return False
            return self._teleport(target, int(t.get("tx", 0)), int(t.get("ty", 0)))
        elif kind == "battle":
            self.push_toast("Бой в превью не запускается — проверьте его в самой игре")
        elif kind == "sound":
            self._start_audio("sound", i, t)
        elif kind == "music":
            self._start_audio("music", i, t)
            if not self.navalniy_visible:
                self.navalniy_visible = True
                self._open_door_cells |= self._door_cells
                self.push_toast("Дверь магазина открыта — Навальный на месте!")
        return False

    def _start_dialog(self, lines: list[dict], on_complete=None) -> None:
        # Как в Дне 3: пробрасываем выбор/ветки/эмоции; контроллер
        # нормализует формат и скипает к ближайшему выбору, а не в конец.
        script = []
        for ln in lines:
            if not ln.get("text"):
                continue
            out = {"who": ln.get("who") or ln.get("name", ""), "text": ln.get("text", ""),
                   "mood": ln.get("mood", "default"),
                   "emotes": list(ln.get("emotes") or []),
                   "think": bool(ln.get("think", False)),
                   "portrait": ln.get("portrait", "")}
            if ln.get("is_choice_prompt"):
                out["is_choice_prompt"] = True
                out["choices"] = list(ln.get("choices") or [])
            branches = ln.get("choice_branches") or ln.get("branches")
            if branches is not None:
                out["choice_branches"] = [
                    [dict(b) for b in branch] if isinstance(branch, (list, tuple)) else []
                    for branch in branches]
            script.append(out)
        self.dialog_ctrl.start(script, on_complete=on_complete, allow_skip=True,
                               allow_choices=any(l.get("is_choice_prompt") for l in script))

    def _teleport(self, target: str, tx: int, ty: int) -> bool:
        path = MAPS_DIR / target
        if not path.exists():
            self.push_toast(f"Карта «{target}» не найдена в assets/maps/")
            return False
        try:
            data = normalize_map(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            self.push_toast(f"Ошибка загрузки «{target}»: {exc}")
            return False
        self.carry_hp = self.hp
        self._load_map(data, arrived_by_teleport=True, at=(tx, ty))
        self.push_toast(f"ТЕЛЕПОРТ → {target} ({tx}, {ty})")
        return True

    # ------------------------------------------------------------------ зелья (числа из боя)
    def _apply_potion(self, kind: str) -> None:
        """Подбор как в Дне 3: всплывающая надпись над игроком и звук зелья;
        длинные пояснения — только про яд/радугу, плашек с названиями нет."""
        c = _game_consts()

        def _sfx(key="potion", vol=0.9):
            try:
                self.app.sounds.play_synth(key, volume=vol)
            except Exception:
                pass

        if kind == "potion":
            self.mana = min(PLAYER_MAX_MANA, self.mana + 26)
            self._floater("+мана", (100, 225, 255))
            _sfx()
        elif kind == "heart":
            self.hp = min(PLAYER_MAX_HP, self.hp + 20)
            self._floater("+HP", (120, 255, 140))
            _sfx(vol=0.8)
        elif kind == "poison":
            self.poison_left = c["POISON_TOTAL_DMG"]
            self.poison_tick = c["POISON_TICK_SEC"]
            self._floater("ОТРАВЛЕНИЕ!", (104, 244, 108))
            self.push_toast("Выпил зелье отравления! (-5 HP каждые 0.5 с, не убивает)")
            _sfx("hurt", 0.65)
        elif kind == "rainbow":
            total = self.rng.randint(c["RAINBOW_HP_MIN"], c["RAINBOW_HP_MAX"])
            self.rain_hp = float(total)
            self.rain_mana = float(max(0, total - 10))
            self.rain_ticks = c["RAINBOW_TICKS"]
            self.rain_tick = c["RAINBOW_TICK_SEC"]
            self._floater(f"РАДУГА +{total} HP / +{int(self.rain_mana)} маны", (255, 226, 110))
            self.push_toast(f"Радужное зелье! +{total} HP и +{int(self.rain_mana)} маны постепенно")
            _sfx(vol=1.0)
        elif kind == "speed":
            self.speed_timer = c["SPEED_POTION_DURATION"]
            self._floater(f"СКОРОСТЬ! ({int(c['SPEED_POTION_DURATION'])} с)", (104, 168, 255))
            _sfx()
        elif kind == "vlad":
            self.push_toast("Зелье Влада: призыв работает только в бою")
            _sfx()
        elif kind == "teleport":
            self.push_toast("Блинк без перезарядки работает только в бою")
            _sfx()

    # ------------------------------------------------------------------ рисование

    def draw(self, surf) -> None:
        """Мир — точь-в-точь как в настоящей игре (День 3): тайл 64px, основание
        пола под прозрачными тайлами, настоящие зелья/монеты/Навальный/игрок,
        слои «над объектами» сверху. Затемнение стен, контуры триггеров и
        выхода — только отладочная подсветка по клавише G (по умолчанию выкл)."""
        th = current_theme(self.app.settings)
        tp = self._tp()
        scaled = _scaled_tiles(self._scaled_cache, self.map_tiles, tp)
        surf.fill((8, 10, 18))
        m = self.map
        view = pygame.Rect(0, 0, CANVAS_W, CANVAS_H)
        ox = -self.cam_x
        oy = -self.cam_y
        w, h = m["width"], m["height"]
        # непрозрачное основание под прозрачными иконками/тайлами пола — как в Дне 3
        surf.fill((71, 45, 60), pygame.Rect(int(ox), int(oy), int(w * tp) + 2, int(h * tp) + 2))
        for L in m["layers"]:
            if L["visible"] and not L["above"]:
                _draw_layer(surf, L, self.map_tiles, scaled, tp, ox, oy, view, w, h, skip=self._open_door_cells)
        if self.debug_overlay:
            shade = pygame.Surface((tp, tp), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 120))
            c0 = max(0, int((-ox) // tp))
            c1 = min(w, int((CANVAS_W - ox) // tp) + 1)
            r0 = max(0, int((-oy) // tp))
            r1 = min(h, int((CANVAS_H - oy) // tp) + 1)
            for ry in range(r0, r1):
                for cx in range(c0, c1):
                    if cell_blocked(m, cx, ry, visible_only=True):
                        surf.blit(shade, (int(ox + cx * tp), int(oy + ry * tp)))
        # зелья — настоящие спрайты с тенью и пружинкой, как в Дне 3
        for i, p in enumerate(m["potions"]):
            if i not in self.picked:
                _draw_potion(surf, self.app, p["kind"], ox + p["x"] * tp + tp / 2,
                             oy + p["y"] * tp + tp / 2, tp, t=self.time)
        # монеты — как в Дне 3: тень + иконка №237
        for i, c in enumerate(m.get("coins") or []):
            if i not in self.picked_coins:
                _draw_coin_game(surf, self.tile_icons, ox + c["x"] * tp + tp / 2,
                                oy + c["y"] * tp + tp / 2, tp, t=self.time)
        # Алексей Навальный — виден только после триггера музыки (вход в магазин), как в Дне 3
        if self.navalniy_visible:
            for n in m["navalniy"]:
                self._draw_navalniy(surf, n, ox, oy, tp)
        # Димас Ботяра — спрайт игры, бег/стойка по направлению;
        # кровь по доле HP — как в бою (настройка show_blood).
        _blood = None
        try:
            if bool(self.app.settings.get("show_blood", False)):
                _blood = clamp(self.hp / PLAYER_MAX_HP, 0.0, 1.0)
        except Exception:
            _blood = None
        draw_player(surf, self.app, ox + self.px * tp, oy + self.py * tp, tp,
                    facing=self.facing, moving=self.moving, t=self.anim_t,
                    blood_ratio=_blood)
        for L in m["layers"]:
            if L["visible"] and L["above"]:
                _draw_layer(surf, L, self.map_tiles, scaled, tp, ox, oy, view, w, h, skip=self._open_door_cells)
        if self.debug_overlay:
            pf = self.app.fonts.current(11)
            ex = m.get("exit")
            if ex:
                gx, gy = ox + ex["x"] * tp, oy + ex["y"] * tp
                pygame.draw.rect(surf, (255, 210, 90),
                                 (int(gx), int(gy), int(ex["w"] * tp), int(ex["h"] * tp)), 2)
                draw_text(surf, pf, "ВЫХОД", (int(gx) + int(ex["w"] * tp) // 2, int(gy) + 3),
                          (255, 220, 120), anchor="midtop")
            for i, t in enumerate(m["triggers"]):
                col = TRIGGER_COLORS.get(t["type"], (255, 255, 255))
                gx, gy = ox + t["x"] * tp, oy + t["y"] * tp
                gw, gh = t["w"] * tp, t["h"] * tp
                dim = i in self.fired
                pygame.draw.rect(surf, col if not dim else (90, 90, 90),
                                 (int(gx), int(gy), int(gw), int(gh)), 1)
        self._draw_floaters(surf, ox, oy, tp)
        if self.prompt and not self.dialog_ctrl.active:
            self._draw_prompt(surf, th)
        self._draw_hud(surf, th)
        self._draw_coin_counter(surf, th)
        if self.dialog_ctrl.active:
            self.dialog_ctrl.draw(surf)
        else:
            self._draw_hint_bar(surf, th)
        f = self.app.fonts.current(13)
        base = 150 if self.dialog_ctrl.active else 0
        for i, (msg, _tt) in enumerate(self.toasts[-3:]):
            rr = pygame.Rect(CANVAS_W // 2 - 380, 120 + i * 30 + base // 2, 760, 26)
            draw_round_panel(surf, rr, th["panel"], th["accent2"], 8, 1)
            draw_text(surf, f, _fit(f, msg, rr.w - 16), rr.center, th["text"], anchor="center")

    def _draw_navalniy(self, surf, n: dict, ox, oy, tp: int) -> None:
        """Как в Дне 3 (_draw_nav_real): ростом с игрока, полное имя снизу."""
        img = self.navalniy.get(n.get("asset"))
        cx = ox + n["x"] * tp + tp / 2
        by = oy + n["y"] * tp + tp      # низ — у нижней границы клетки
        if img is None:
            return
        nh = int(tp * 1.15)
        nw = int(nh * img.get_width() / max(1, img.get_height()))
        im = pygame.transform.smoothscale(img, (max(tp // 2, nw), nh))
        surf.blit(im, im.get_rect(midbottom=(int(cx), int(by))))
        pf = self.app.fonts.current(11)
        draw_text(surf, pf, n.get("name") or "", (cx, by + 6),
                  (240, 244, 255), anchor="midtop", outline=1, outline_color=(12, 14, 24))

    def _draw_floaters(self, surf, ox, oy, tp: int) -> None:
        """Всплывающие надписи подборов над игроком (как в Дне 3)."""
        if not self.floaters:
            return
        font = self.app.fonts.current(15, bold=True)
        for text, color, wx, wy, ttl in self.floaters:
            sx = int(ox + wx * tp)
            sy = int(oy + wy * tp)
            draw_text(surf, font, text, (sx, sy), color, anchor="midbottom",
                      outline=2, outline_color=(12, 14, 24))

    def _prompt_panel(self, surf, sx, sy, text, accent=(255, 232, 96)) -> None:
        """Плавающая плашка-подсказка над объектом (как в Дне 3)."""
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

    def _draw_prompt(self, surf, th) -> None:
        cx = -self.cam_x + self.px * self._tp()
        cy = -self.cam_y + self.py * self._tp()
        self._prompt_panel(surf, int(cx), int(cy - self._tp() * 1.15), self.prompt)

    def _draw_hint_bar(self, surf, th) -> None:
        """Нижняя строка-подсказка управления — панелью как в Дне 3,
        между боевым HUD слева и счётчиком монет справа."""
        fm = self.app.fonts
        font = fm.current(14)
        sw, sh = surf.get_size()
        x0 = 332                       # справа от плашки HP/маны (14+304+14)
        right_limit = sw - 216         # слева от счётчика монет справа внизу
        avail = max(240, right_limit - x0)
        text = "WASD / стрелки — ходьба · E — действие · Esc — в редактор"
        text = _fit(font, text, avail - 32)
        img = font.render(text, True, (232, 238, 252))
        pad_x, pad_y = 18, 8
        w = max(avail, img.get_width() + pad_x * 2)
        h = img.get_height() + pad_y * 2
        x = x0 + (avail - min(w, avail)) // 2 if w <= avail else x0
        w = min(w, avail)
        y = sh - h - 14
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(panel, (16, 20, 34, 200), panel.get_rect(), border_radius=10)
        pygame.draw.rect(panel, (90, 100, 130), panel.get_rect(), 1, border_radius=10)
        panel.blit(img, ((w - img.get_width()) // 2, pad_y))
        surf.blit(panel, (x, y))


    def _draw_hud(self, surf, th) -> None:
        """Плашка игрока — в точности боевой HUD игры, левый нижний угол:
        Rect(14, sh-156, 304, 142), имя + HP + Мана (+3/с), третья строка —
        только активные эффекты. Монеты — справа внизу, как в Дне 3."""
        fm = self.app.fonts
        _sw, sh = surf.get_size()
        panel = pygame.Rect(14, sh - 156, 304, 142)
        draw_round_panel(surf, panel, fill=(22, 30, 40), border=(120, 224, 255), radius=12, width=2, shadow=True)
        draw_text(surf, fm.current(14, bold=True), "димас ботяра", (panel.x + 12, panel.y + 7),
                  (200, 240, 255))
        hp_frac = clamp(self.hp / PLAYER_MAX_HP, 0, 1)
        mana_frac = clamp(self.mana / PLAYER_MAX_MANA, 0, 1)
        draw_bar(surf, (panel.x + 12, panel.y + 30, panel.w - 24, 22), hp_frac,
                 (92, 226, 112), (44, 34, 42), border=(210, 255, 216), radius=5)
        draw_text(surf, fm.current(14, bold=True), f"HP {int(math.ceil(self.hp))}/{int(PLAYER_MAX_HP)}",
                  (panel.centerx, panel.y + 41), (255, 255, 255), anchor="center", outline=1)
        regen = int(PLAYER_MANA_REGEN) if float(PLAYER_MANA_REGEN).is_integer() else PLAYER_MANA_REGEN
        draw_bar(surf, (panel.x + 12, panel.y + 60, panel.w - 24, 22), mana_frac,
                 (78, 182, 255), (26, 36, 54), border=(180, 235, 255), radius=5)
        draw_text(surf, fm.current(13, bold=True), f"Мана {int(self.mana)}/{int(PLAYER_MAX_MANA)} (+{regen}/с)",
                  (panel.centerx, panel.y + 70), (255, 255, 255), anchor="center", outline=1)
        # Третья строка боевой плашки — только активные эффекты зелий (не счётчик!)
        effects = []
        if self.speed_timer > 0:
            effects.append(f"Скорость {self.speed_timer:.1f}с")
        if self.poison_left > 0:
            effects.append(f"Яд −{int(math.ceil(self.poison_left))}")
        if self.rain_ticks > 0:
            effects.append(f"Радуга +{int(math.ceil(self.rain_hp))}/+{int(math.ceil(self.rain_mana))}")
        if effects:
            ef = fm.current(12)
            draw_text(surf, ef, _fit(ef, "  ·  ".join(effects), panel.w - 24),
                      (panel.x + 12, panel.y + 90), (210, 222, 246))
        self._draw_exit_panel(surf, th)

    def _draw_coin_counter(self, surf, th) -> None:
        """Монеты — правый нижний угол: плашка с иконкой тайла №237 (coins), как в Дне 3."""
        fm = self.app.fonts
        font = fm.current(19, bold=True)
        label = str(int(self.coins))
        icon_h = 40
        tw = font.size(label)[0]
        w = 12 + icon_h + 10 + tw + 14
        h = 52
        sw, sh = surf.get_size()
        panel = pygame.Rect(sw - w - 14, sh - h - 14, w, h)
        draw_round_panel(surf, panel, fill=(22, 30, 40), border=(255, 210, 90), radius=12, width=2, shadow=True)
        icon = self.tile_icons[COIN_TILE] if 0 <= COIN_TILE < len(self.tile_icons) else None
        ix = panel.x + 12 + icon_h // 2
        if icon is not None:
            im = pygame.transform.smoothscale(icon, (icon_h, icon_h))
            surf.blit(im, im.get_rect(center=(ix, panel.centery)))
        else:
            pygame.draw.circle(surf, (244, 180, 27), (ix, panel.centery), 12)
        draw_text(surf, font, label, (panel.x + 12 + icon_h + 10, panel.centery),
                  (255, 214, 90), anchor="midleft")

    def _draw_exit_panel(self, surf, th) -> None:
        """Панель «ЗАДАНИЯ» справа вверху — как в Дне 3, но цель превью одна:
        выход из подвала (показывается, только если выход на карте есть)."""
        ex = self.map.get("exit")
        if not ex:
            return
        panel = pygame.Rect(856, 40, 408, 212)
        draw_round_panel(surf, panel, fill=th["panel"], border=th["accent2"], radius=16,
                         width=3, shadow=True)
        pad = 22
        draw_text(surf, self.app.fonts.current(21, bold=True), "ЗАДАНИЯ",
                  (panel.x + pad, panel.y + 14), th["accent2"])
        draw_text(surf, self.app.fonts.current(15, bold=True), "0/1",
                  (panel.right - pad, panel.y + 16), th["muted"], anchor="topright")
        pygame.draw.line(surf, th["accent2"], (panel.x + pad, panel.y + 50),
                         (panel.right - pad, panel.y + 50), 2)
        draw_text(surf, self.app.fonts.current(21, bold=True), "▶ Выход из подвала",
                  (panel.x + pad, panel.y + 64), (255, 232, 96))
        draw_text(surf, self.app.fonts.current(15), _fit(self.app.fonts.current(15), "Дойди до выхода из подвала.", panel.w - pad * 2),
                  (panel.x + pad, panel.y + 102), th["muted"])
        cx = ex["x"] + ex["w"] / 2.0
        cy = ex["y"] + ex["h"] / 2.0
        d = math.hypot(self.px - cx, self.py - cy)
        draw_text(surf, self.app.fonts.current(14, bold=True), f"до выхода ≈ {int(d)} тайлов",
                  (panel.x + pad, panel.y + 148), (150, 220, 160))
