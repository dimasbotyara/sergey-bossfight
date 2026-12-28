# -*- coding: utf-8 -*-
"""Секретный редактор-идентификатор тайлов «Сергей Боссфайт» (День 3).

Открывается ТОЛЬКО из внутриигровой консоли командой
``identify`` / ``идентификатор`` / ``тайлы`` / ``опознать`` / ``tiles``.
В ``help`` выводится (как и ``mapedit``), но в меню игры кнопки нет — зайти можно
только через консоль.

Зачем нужен: в паке kenney 1-bit (``assets/kenney_1-bit-pack/Tilesheet/colored_packed.png``)
целых 1078 тайлов 16×16. Чтобы потом строить локации, каждому тайлу надо дать
«обозначение» — к какому типу он относится и есть ли у него коллизия:

    • стены                       → коллизия ДА
    • декор (со столкновениями)   → коллизия ДА
    • декор (без столкновений)    → коллизия НЕТ
    • шрифт                       → коллизия НЕТ
    • иконки                      → коллизия НЕТ
    • пол                         → коллизия НЕТ

Коллизия автоматически выставляется по выбранному типу, но её можно переключить
вручную (клавиша C) — иногда декор на самом деле должен быть «твёрдым».

Всё сохраняется в ``assets/kenney_1-bit-pack/tile_definitions.json`` (файл в репозитории,
не в .gitignore — прогресс не теряется между запусками и коммитится вместе с игрой).

Имена тайлов живут прямо в этом JSON: ``tiles["<номер>"].name`` — их можно писать
руками в файле (там полная таблица на все 1078 тайлов), а клавиша R перечитает JSON
с диска, не закрывая редактор (если править файл снаружи при открытом редакторе,
он перечитается и сам). Работает и краткая форма: ``"300": "Дверь"``.

Горячие клавиши (режим просмотра одного тайла):
    1–6        выбрать тип текущего тайла (сразу сохраняется)
    Enter      следующий тайл
    ← →        соседний тайл
    ↑ ↓        на ряд вверх/вниз (49 тайлов)
    C          переключить коллизию вручную
    Shift+1–6  применить тип ко всему ряду текущего тайла
    Ctrl+1–6   применить тип ко всей колонке
    X          сбросить тип/коллизию текущего тайла (имя сохраняется)
    Ctrl+Z/Y   отменить / повторить
    Home/End/PgUp/PgDn  первый/последний тайл, ±10 рядов
    (в карте G) 1–6 — кисть, ПКМ — покрасить, Shift+ПКМ — стереть тип, U — фильтр
    S          сохранить
    R          перечитать tile_definitions.json с диска (имена/типы из файла)
    Tab        прыгнуть к следующему НЕ разобранному
    G          карта всех 1078 тайлов
    F          поиск по номеру или имени
    Esc        выход (с автосохранением)
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pygame

from game.core.config import ASSETS_DIR
from game.core.utils import (
    clamp,
    draw_round_panel,
    draw_text,
    draw_text_lines,
)
from game.map_editor import SHEET_COLS, SHEET_ROWS, TILE_SRC, load_tiles
from game.scenes.common import BaseScene, draw_bg
from game.ui.widgets import Button, current_theme, draw_buttons, handle_buttons

# ----------------------------------------------------------------------------\
# Геометрия холста (как везде в игре — 1280×720)
CANVAS_W, CANVAS_H = 1280, 720

# Категории тайлов. Порядок важен: 1..6 соответствует клавишам 1..6.
CATEGORIES: list[dict] = [
    {
        "id": "wall", "ru": "Стены", "en": "Walls", "solid": True,
        "color": (255, 96, 96),
        "desc_ru": "Непроходимые стены.",
        "desc_en": "Solid walls and hard obstacles.",
    },
    {
        "id": "decor_solid", "ru": "Декор (со столкновениями)", "en": "Decor (solid)", "solid": True,
        "color": (255, 178, 84),
        "desc_ru": "Декор, непроходимый.",
        "desc_en": "Decor you cannot walk through.",
    },
    {
        "id": "decor", "ru": "Декор (без столкновений)", "en": "Decor (no collision)", "solid": False,
        "color": (122, 226, 142),
        "desc_ru": "Декор, проходимый.",
        "desc_en": "Decor you can walk through.",
    },
    {
        "id": "font", "ru": "Шрифт", "en": "Font", "solid": False,
        "color": (122, 206, 255),
        "desc_ru": "Знаки шрифта.",
        "desc_en": "Font glyphs and letters.",
    },
    {
        "id": "icon", "ru": "Иконки", "en": "Icons", "solid": False,
        "color": (200, 150, 255),
        "desc_ru": "Пиктограммы и значки.",
        "desc_en": "Pictograms and icons.",
    },
    {
        "id": "floor", "ru": "Пол", "en": "Floor", "solid": False,
        "color": (186, 186, 198),
        "desc_ru": "Проходимый пол / земля.",
        "desc_en": "Walkable floor / ground.",
    },
]
CAT_BY_ID = {c["id"]: c for c in CATEGORIES}

# Файл результата — в репозитории, рядом с ассетом, НЕ в .gitignore.
DEF_PATH = ASSETS_DIR / "kenney_1-bit-pack" / "tile_definitions.json"

# Геометрия карты-сетки всех тайлов:
GRID_CELL = 20
GRID_STEP = 22
GRID_COLS = SHEET_COLS
GRID_ROWS = SHEET_ROWS


def _mix(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def _fit_text(font, text: str, max_w: int) -> str:
    """Обрезает текст под max_w пикселей, добавляя «…» в конце."""
    if font.size(text)[0] <= max_w:
        return text
    while len(text) > 1 and font.size(text + "…")[0] > max_w:
        text = text[:-1]
    return text.rstrip() + "…"


def _hex(c: tuple[int, int, int]) -> str:
    return "#%02X%02X%02X" % c


class TileIdentifierScene(BaseScene):
    name = "tile_identifier"
    esc_to_back = False

    def __init__(self, app) -> None:
        super().__init__(app, title="")
        self.app = app

        self.tiles = load_tiles()
        self.N = len(self.tiles)
        self.defs: dict = self._load_defs()

        # Мини-тайлы для карты; большое превью масштабируется на лету (дёшево):
        self.mini: list[pygame.Surface] = [
            pygame.transform.scale(t, (GRID_CELL, GRID_CELL)) for t in self.tiles
        ]

        # Состояние навигации:
        self.cursor = self._first_unclassified()
        self.grid_cursor = self.cursor

        # Режимы: "focus" | "grid" | "search"
        self.mode = "focus"

        # Ввод имени тайла (для поиска по имени):
        self.editing_name = False
        self.name_draft = ""

        # Поиск:
        self.search_text = ""
        self.search_results: list[int] = []
        self.search_sel = 0
        self.search_scroll = 0

        # Прочее:
        self.message = ""
        self.message_t = 0.0
        self.dirty = False
        self.save_t = 0.0
        self.time = 0.0

        # Кисть карты (ПКМ в режиме G), отмена/повтор, фильтр карты,
        # автоперечитывание JSON при правке файла снаружи:
        self.brush_cat = 0
        self._undo_stack: list[dict] = []
        self._redo_stack: list[dict] = []
        self._celebrated = self._classified_count() >= self.N
        self.grid_unclassified_only = False
        self._painting = False
        self._paint_last: int | None = None
        self._paint_clear = False
        self._file_stamp = self._file_stamp_now()
        self._stamp_t = 0.0

        # Скан-коды цифр 1..6 (работают на любой раскладке) + нампад:
        self.cat_scancodes = [
            (getattr(pygame, f"KSCAN_{i + 1}"), getattr(pygame, f"KSCAN_KP_{i + 1}", getattr(pygame, f"KSCAN_{i + 1}")))
            for i in range(len(CATEGORIES))
        ]

        # Прямоугольники карточек категорий (заполняются в draw, нужны для кликов):
        self.cat_rects: list[tuple[pygame.Rect, int]] = []

        self._build_focus_buttons()
        self._build_grid_buttons()
        self._build_search_buttons()

    # ------------------------------------------------------------------ данные
    def _file_stamp_now(self):
        try:
            st = DEF_PATH.stat()
            return (st.st_mtime_ns, st.st_size)
        except OSError:
            return None

    def _read_tiles(self) -> tuple[dict, str | None]:
        """Читает ``tiles`` из DEF_PATH. Возвращает (tiles, None) или ({}, текст ошибки).

        Имена можно давать прямо в JSON вручную, поэтому загрузчик толерантный:
        ``"300": "Дверь"``, ``{"name"/"label"/"title": ...}``, отдельный раздел
        ``names`` и даже список по индексам — всё подхватится. Тип можно писать
        id-шным (``wall``) или по-русски/английски (``Стены`` / ``Walls``).
        """
        if not DEF_PATH.exists():
            return {}, None
        try:
            with open(DEF_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except Exception as exc:
            return {}, f"{type(exc).__name__}: {exc}"
        if not isinstance(raw, dict):
            return {}, "корень JSON — не объект"

        total = getattr(self, "N", 0) or 1078
        by_label: dict[str, str] = {}
        for c in CATEGORIES:
            by_label[c["id"]] = c["id"]
            by_label[c["ru"].lower()] = c["id"]
            by_label[c["en"].lower()] = c["id"]

        tiles: dict = {}

        def put(idx_raw, value) -> None:
            try:
                idx = int(str(idx_raw).strip().lstrip("#"))
            except (TypeError, ValueError):
                return
            if not 0 <= idx < total:
                return
            entry = tiles.setdefault(str(idx), {"type": None, "solid": None, "name": ""})
            if isinstance(value, str):
                if value.strip():
                    entry["name"] = value.strip()
                return
            if not isinstance(value, dict):
                return
            t = value.get("type")
            if isinstance(t, str) and t.strip():
                entry["type"] = by_label.get(t.strip().lower(), entry["type"])
            if value.get("solid") is not None:
                entry["solid"] = bool(value["solid"])
            for field in ("name", "label", "title"):
                nm = value.get(field)
                if isinstance(nm, str) and nm.strip():
                    entry["name"] = nm.strip()
                    break

        def feed(section) -> None:
            if isinstance(section, dict):
                for k, v in section.items():
                    put(k, v)
            elif isinstance(section, list):
                for i, v in enumerate(section):
                    put(i, v)

        feed(raw.get("tiles", {}) or {})
        feed(raw.get("names"))  # отдельный раздел с именами — поверх tiles

        for entry in tiles.values():
            if entry.get("solid") is None and entry.get("type") in CAT_BY_ID:
                entry["solid"] = CAT_BY_ID[entry["type"]]["solid"]
        return tiles, None

    def _load_defs(self) -> dict:
        tiles, _err = self._read_tiles()
        return {"tiles": tiles}

    def _tiles_table(self) -> dict:
        """Полная таблица на все тайлы: имена можно заполнять прямо в JSON."""
        table: dict = {}
        for i in range(self.N):
            rec = self.defs["tiles"].get(str(i)) or {}
            t = rec.get("type") if rec.get("type") in CAT_BY_ID else None
            solid = rec.get("solid")
            if solid is None and t in CAT_BY_ID:
                solid = CAT_BY_ID[t]["solid"]
            table[str(i)] = {
                "type": t,
                "solid": solid,
                "name": str(rec.get("name") or "").strip(),
            }
        return table

    def _save_defs(self, *, quiet: bool = False) -> None:
        out = {
            "sheet": "kenney_1-bit-pack/Tilesheet/colored_packed.png",
            "tile_size": TILE_SRC,
            "cols": SHEET_COLS,
            "rows": SHEET_ROWS,
            "count": self.N,
            "tile_name_field": 'tiles["<номер тайла>"].name',
            "readme_ru": ("Имена и типы тайлов правятся прямо в этом файле: у каждого номера запись "
                          "{type, solid, name}. Имя — в поле name (или кратко: \"300\": \"Дверь\"). "
                          "В редакторе клавиша R перечитывает файл с диска."),
            "categories": {
                c["id"]: {
                    "label_ru": c["ru"],
                    "label_en": c["en"],
                    "solid": c["solid"],
                    "color": list(c["color"]),
                }
                for c in CATEGORIES
            },
            "tiles": self._tiles_table(),
        }
        try:
            DEF_PATH.parent.mkdir(parents=True, exist_ok=True)
            tmp = DEF_PATH.with_suffix(".json.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False, indent=2)
            tmp.replace(DEF_PATH)
            self.dirty = False
            self.save_t = 0.0
            self._file_stamp = self._file_stamp_now()
            if not quiet:
                self._flash(f"Сохранено: {DEF_PATH.name}")
        except Exception as exc:  # pragma: no cover — защита от недоступного диска
            if not quiet:
                self._flash(f"Ошибка сохранения: {exc}")

    # ----- записи о тайлах -----
    def _rec(self, idx: int) -> dict | None:
        return self.defs["tiles"].get(str(idx))

    def _ensure(self, idx: int) -> dict:
        key = str(idx)
        d = self.defs["tiles"].get(key)
        if d is None:
            d = {"type": None, "solid": None, "name": ""}
            self.defs["tiles"][key] = d
        return d

    def _is_classified(self, idx: int) -> bool:
        d = self._rec(idx)
        return bool(d and d.get("type") is not None)

    def _name_of(self, idx: int) -> str:
        d = self._rec(idx)
        return (d or {}).get("name", "") or ""

    # ----- отмена / повтор -----
    def _snapshot(self) -> None:
        self._undo_stack.append(copy.deepcopy(self.defs["tiles"]))
        if len(self._undo_stack) > 100:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def _undo(self) -> bool:
        if not self._undo_stack:
            self._flash("Нечего отменять (Ctrl+Z)")
            self._sfx("ui_error", 0.5)
            return False
        self._redo_stack.append(copy.deepcopy(self.defs["tiles"]))
        self.defs["tiles"] = self._undo_stack.pop()
        self.editing_name = False
        self._save_defs(quiet=True)
        self._flash("Отменено (Ctrl+Y — повтор)")
        self._sfx("ui_back", 0.6)
        self._maybe_celebrate()
        return True

    def _redo(self) -> bool:
        if not self._redo_stack:
            self._flash("Нечего повторять (Ctrl+Y)")
            self._sfx("ui_error", 0.5)
            return False
        self._undo_stack.append(copy.deepcopy(self.defs["tiles"]))
        self.defs["tiles"] = self._redo_stack.pop()
        self.editing_name = False
        self._save_defs(quiet=True)
        self._flash("Повторено")
        self._sfx("ui_tab", 0.6)
        self._maybe_celebrate()
        return True

    def _maybe_celebrate(self) -> None:
        if self.N and self._classified_count() >= self.N:
            if not self._celebrated:
                self._celebrated = True
                self._flash(f"Все {self.N} тайлов разобраны!")
                self._sfx("ui_tab", 0.9)
        else:
            self._celebrated = False

    # ----- установка типа (без snapshot/save: это делают вызывающие) -----
    def _set_type(self, idx: int, cat_index: int, *, overwrite_solid: bool = False) -> None:
        cat = CATEGORIES[cat_index]
        d = self._ensure(idx)
        d["type"] = cat["id"]
        if overwrite_solid or d.get("solid") is None:
            d["solid"] = cat["solid"]

    def _classify(self, cat_index: int) -> None:
        cat = CATEGORIES[cat_index]
        self._snapshot()
        self._set_type(self.cursor, cat_index, overwrite_solid=False)
        self.brush_cat = cat_index
        self._save_defs(quiet=True)
        self._sfx("ui_tab", 0.7)
        self._flash(f"#{self.cursor}: {cat['ru']}")
        self._maybe_celebrate()

    def _apply_to_indices(self, indices, cat_index: int, label: str) -> None:
        indices = list(indices)
        if not indices:
            return
        cat = CATEGORIES[cat_index]
        self._snapshot()
        for idx in indices:
            self._set_type(idx, cat_index, overwrite_solid=True)
        self.brush_cat = cat_index
        self._save_defs(quiet=True)
        self._sfx("ui_tab", 0.7)
        self._flash(f"{label}: «{cat['ru']}» — {len(indices)} тайлов")
        self._maybe_celebrate()

    def _apply_to_row(self, cat_index: int) -> None:
        row = self.cursor // GRID_COLS
        start = row * GRID_COLS
        self._apply_to_indices(range(start, min(self.N, start + GRID_COLS)), cat_index, f"Ряд {row + 1}")

    def _apply_to_column(self, cat_index: int) -> None:
        col = self.cursor % GRID_COLS
        self._apply_to_indices(range(col, self.N, GRID_COLS), cat_index, f"Колонка {col + 1}")

    def _clear_type(self, idx: int | None = None) -> None:
        """Сбрасывает тип и коллизию (имя тайла сохраняется)."""
        idx = self.cursor if idx is None else idx
        self._snapshot()
        d = self._ensure(idx)
        d["type"] = None
        d["solid"] = None
        self._save_defs(quiet=True)
        self._sfx("ui_click", 0.6)
        if idx == self.cursor:
            self._flash(f"#{idx}: обозначение сброшено (имя сохранено)")
        self._maybe_celebrate()

    def _paint_at(self, idx: int, *, clear: bool = False) -> None:
        """Один мазок кисти без snapshot/save (перетаскивание в карте = одна отмена)."""
        if clear:
            d = self._ensure(idx)
            d["type"] = None
            d["solid"] = None
        else:
            self._set_type(idx, self.brush_cat, overwrite_solid=True)

    def _toggle_solid(self) -> None:
        self._snapshot()
        d = self._ensure(self.cursor)
        if d.get("solid") is None:
            cur = CAT_BY_ID.get(d.get("type")) is not None and CAT_BY_ID[d["type"]]["solid"]
            d["solid"] = not cur
        else:
            d["solid"] = not d["solid"]
        self._save_defs(quiet=True)
        self._sfx("ui_click", 0.7)
        self._flash("Коллизия: " + ("ДА" if d["solid"] else "НЕТ"))

    def _set_name(self, name: str) -> None:
        name = name.strip()
        if self._name_of(self.cursor) == name:
            self._flash("Имя уже такое" if name else "Имя и так пустое")
            return
        self._snapshot()
        d = self._ensure(self.cursor)
        d["name"] = name
        self._save_defs(quiet=True)
        self._sfx("ui_click", 0.6)
        self._flash("Имя сохранено" if name else "Имя очищено")

    # ----- модификаторы и цифры -----
    @staticmethod
    def _ctrl_down(inp) -> bool:
        return inp.scancode_down(pygame.KSCAN_LCTRL) or inp.scancode_down(pygame.KSCAN_RCTRL)

    @staticmethod
    def _shift_down(inp) -> bool:
        return inp.scancode_down(pygame.KSCAN_LSHIFT) or inp.scancode_down(pygame.KSCAN_RSHIFT)

    def _digit_cat(self, inp) -> int | None:
        for i, (main_sc, kp_sc) in enumerate(self.cat_scancodes):
            if inp.scancode_pressed(main_sc) or inp.scancode_pressed(kp_sc):
                return i
        return None

    def _reload_defs(self) -> bool:
        """Перечитаывает JSON с диска (имена/типы, правленные вручную в файле).

        При битой JSON старые данные в памяти НЕ трогаем и файл не перезаписываем.
        """
        if not DEF_PATH.exists():
            self._flash(f"{DEF_PATH.name} не найден — старые данные сохранены")
            self._sfx("ui_error", 0.6)
            return False
        tiles, err = self._read_tiles()
        if err is not None:
            self._flash(f"JSON не перечитан ({err}) — старые данные сохранены")
            self._sfx("ui_error", 0.6)
            return False
        self._snapshot()
        self.defs = {"tiles": tiles}
        self.cursor = clamp(self.cursor, 0, max(0, self.N - 1))
        self.grid_cursor = self.cursor
        self.editing_name = False
        self.name_draft = ""
        self.dirty = False
        self.save_t = 0.0
        self._file_stamp = self._file_stamp_now()
        self._celebrated = self._classified_count() >= self.N
        named = sum(1 for i in range(self.N) if self._name_of(i))
        self._flash(f"JSON перечитан: имён {named}, разобрано {self._classified_count()}/{self.N}")
        self._sfx("ui_tab", 0.6)
        return True

    def _check_external_json(self) -> None:
        """Автоперечитывание: файл правили снаружи (в редакторе/блокноте) при открытом редакторе."""
        if not DEF_PATH.exists():
            return
        stamp = self._file_stamp_now()
        if stamp is None or stamp == self._file_stamp:
            return
        tiles, err = self._read_tiles()
        self._file_stamp = stamp  # даже битый вид не спамит тостами повторно
        if err is not None:
            if not self.editing_name:
                self._flash(f"JSON снаружи сломан ({err}) — данные сохранены")
            return
        self._snapshot()
        self.defs = {"tiles": tiles}
        self.cursor = clamp(self.cursor, 0, max(0, self.N - 1))
        self.grid_cursor = self.cursor
        self.dirty = False
        if self._classified_count() < self.N:
            self._celebrated = False
        if not self.editing_name:
            self._flash("JSON изменён снаружи — перечитан с диска")

    # ----- навигация -----
    def _first_unclassified(self) -> int:
        for i in range(self.N):
            if not self._is_classified(i):
                return i
        return 0

    def _next_unclassified(self, start: int) -> int:
        for off in range(1, self.N + 1):
            i = (start + off) % self.N
            if not self._is_classified(i):
                return i
        return start

    def _prev_unclassified(self, start: int) -> int:
        for off in range(1, self.N + 1):
            i = (start - off) % self.N
            if not self._is_classified(i):
                return i
        return start

    def _move_cursor(self, delta: int) -> None:
        self.cursor = (self.cursor + delta) % self.N
        self.grid_cursor = self.cursor

    def _classified_count(self) -> int:
        return sum(1 for i in range(self.N) if self._is_classified(i))

    def _cat_count(self, cat_id: str) -> int:
        return sum(1 for i in range(self.N) if (self._rec(i) or {}).get("type") == cat_id)

    # ------------------------------------------------------------------ жизнь
    def enter(self) -> None:
        # Редактор — рабочий инструмент, не перебивает музыку сцены под ним.
        pass

    def leave(self) -> None:
        if self.dirty:
            self._save_defs(quiet=True)

    def go_back(self) -> None:
        if self.dirty:
            self._save_defs(quiet=True)
        try:
            counts = ", ".join(f"{c['ru']}: {self._cat_count(c['id'])}" for c in CATEGORIES)
            self.app.console.log(f"Идентификатор: разобрано {self._classified_count()}/{self.N} — {counts}")
        except Exception:
            pass
        self._sfx("ui_back", 0.8)
        self.app.go_main_menu()
        # Вернуться сразу в консоль, откуда пришли:
        if not self.app.console.is_open:
            self.app.console.toggle()

    # ------------------------------------------------------------------ звук
    def _sfx(self, key: str, vol: float = 0.7) -> None:
        try:
            self.app.sounds.play_synth(key, volume=vol)
        except Exception:
            pass

    def _flash(self, msg: str) -> None:
        self.message = msg
        self.message_t = 2.2

    # ------------------------------------------------------------------ кнопки
    def _build_focus_buttons(self) -> None:
        name_btn = Button((24, 500, 272, 36), "Имя…", self._start_name_edit,
                          style="dark", font_size=15, button_id="ti_name")
        reload_btn = Button((24, 592, 272, 36), "Перечитать JSON  (R)",
                            lambda: self._reload_defs(), style="dark", font_size=15,
                            button_id="ti_reload")
        self.name_btn = name_btn
        self.focus_buttons = [
            Button((900, 80, 364, 44), "Следующий неразобранный  (Tab)",
                   lambda: self._jump(self._next_unclassified(self.cursor)),
                   style="accent", font_size=17, button_id="ti_next_unc"),
            Button((900, 132, 364, 44), "Сохранить  (S)",
                   lambda: self._save_defs(), style="primary", font_size=17,
                   button_id="ti_save"),
            Button((900, 184, 364, 44), "Поиск по № / имени  (F)",
                   self._open_search, style="dark", font_size=17, button_id="ti_search"),
            Button((900, 236, 364, 44), "Карта всех тайлов  (G)",
                   self._open_grid, style="dark", font_size=17, button_id="ti_grid"),
            Button((900, 288, 364, 44), "Назад  (Esc)",
                   self.go_back, style="dark", font_size=17, button_id="ti_back"),
            Button((24, 544, 130, 40), "◀ Тайл", lambda: self._move_cursor(-1),
                   style="dark", font_size=16, button_id="ti_prev"),
            Button((162, 544, 130, 40), "Тайл ▶", lambda: self._move_cursor(1),
                   style="dark", font_size=16, button_id="ti_next"),
            name_btn,
            reload_btn,
        ]

    def _build_grid_buttons(self) -> None:
        self.grid_buttons = [
            Button((24, 24, 180, 40), "◀ Назад (G/Esc)", self._close_grid,
                   style="dark", font_size=16, button_id="ti_grid_back"),
        ]

    def _build_search_buttons(self) -> None:
        self.search_buttons = [
            Button((24, 24, 180, 40), "◀ Назад (Esc)", self._close_search,
                   style="dark", font_size=16, button_id="ti_search_back"),
        ]

    # ------------------------------------------------------------------ режимы
    def _open_grid(self) -> None:
        self.grid_cursor = self.cursor
        self.mode = "grid"
        self._sfx("ui_tab", 0.6)

    def _close_grid(self) -> None:
        self.mode = "focus"
        self._sfx("ui_back", 0.6)

    def _open_search(self) -> None:
        self.search_text = ""
        self.search_results = []
        self.search_sel = 0
        self.search_scroll = 0
        self.mode = "search"
        self._sfx("ui_tab", 0.6)

    def _close_search(self) -> None:
        self.mode = "focus"
        self._sfx("ui_back", 0.6)

    def _jump(self, idx: int) -> None:
        self.cursor = idx % self.N
        self.grid_cursor = self.cursor
        self.mode = "focus"

    # ------------------------------------------------------------------ ввод
    def update(self, dt: float, inp) -> None:
        self.time += dt
        if self.message_t > 0:
            self.message_t -= dt
        self.save_t += dt
        if self.dirty and self.save_t > 4.0:
            self._save_defs(quiet=True)
        self._stamp_t += dt
        if self._stamp_t >= 0.5:
            self._stamp_t = 0.0
            self._check_external_json()

        if self.mode == "focus":
            self._update_focus(dt, inp)
        elif self.mode == "grid":
            self._update_grid(dt, inp)
        elif self.mode == "search":
            self._update_search(dt, inp)

    def _update_focus(self, dt: float, inp) -> None:
        # Редактирование имени перехватывает весь ввод:
        if self.editing_name:
            for _key, _sc, uni in inp.key_presses:
                if _key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._set_name(self.name_draft.strip())
                    self.editing_name = False
                    return
                if _key == pygame.K_ESCAPE:
                    self.editing_name = False
                    return
                if _key == pygame.K_BACKSPACE:
                    self.name_draft = self.name_draft[:-1]
                elif uni and uni.isprintable() and uni not in ("\r", "\n", "\t"):
                    if len(self.name_draft) < 48:
                        self.name_draft += uni
            return

        if inp.esc_pressed():
            self.go_back()
            return

        if self._ctrl_down(inp) and inp.scancode_pressed(pygame.KSCAN_Z):
            self._undo()
            return
        if self._ctrl_down(inp) and inp.scancode_pressed(pygame.KSCAN_Y):
            self._redo()
            return

        # Цифры 1..6 (+нампад): тип; Shift+цифра — весь ряд, Ctrl+цифра — вся колонка:
        ci = self._digit_cat(inp)
        if ci is not None:
            if self._shift_down(inp):
                self._apply_to_row(ci)
            elif self._ctrl_down(inp):
                self._apply_to_column(ci)
            else:
                self._classify(ci)
            return

        if inp.enter_pressed() or inp.scancode_pressed(pygame.KSCAN_KP_ENTER):
            self._move_cursor(1)
            return
        if inp.scancode_pressed(pygame.KSCAN_TAB):
            self._jump(self._next_unclassified(self.cursor))
            self._sfx("ui_tab", 0.6)
            return
        if inp.scancode_pressed(pygame.KSCAN_LEFT):
            self._move_cursor(-1)
            return
        if inp.scancode_pressed(pygame.KSCAN_RIGHT):
            self._move_cursor(1)
            return
        if inp.scancode_pressed(pygame.KSCAN_UP):
            self._move_cursor(-GRID_COLS)
            return
        if inp.scancode_pressed(pygame.KSCAN_DOWN):
            self._move_cursor(GRID_COLS)
            return
        if inp.scancode_pressed(pygame.KSCAN_HOME):
            self._jump(0)
            return
        if inp.scancode_pressed(pygame.KSCAN_END):
            self._jump(self.N - 1)
            return
        if inp.scancode_pressed(pygame.KSCAN_PAGEUP):
            self._move_cursor(-10 * GRID_COLS)
            return
        if inp.scancode_pressed(pygame.KSCAN_PAGEDOWN):
            self._move_cursor(10 * GRID_COLS)
            return
        if inp.scancode_pressed(pygame.KSCAN_C):
            self._toggle_solid()
            return
        if inp.scancode_pressed(pygame.KSCAN_X):
            self._clear_type()
            return
        if inp.scancode_pressed(pygame.KSCAN_S):
            self._save_defs()
            return
        if inp.scancode_pressed(pygame.KSCAN_R):
            self._reload_defs()
            return
        if inp.scancode_pressed(pygame.KSCAN_G):
            self._open_grid()
            return
        if inp.scancode_pressed(pygame.KSCAN_F):
            self._open_search()
            return

        # Мышь: кнопки + карточки категорий:
        handle_buttons(self.focus_buttons, self.app)
        if self.mode != "focus":
            return  # кнопка переключила режим (карта/поиск/назад)
        if inp.mouse_pressed(1):
            mx, my = inp.mouse_pos
            for rect, ci in self.cat_rects:
                if rect.collidepoint(mx, my):
                    self._classify(ci)
                    return

    def _update_grid(self, dt: float, inp) -> None:
        if inp.esc_pressed() or inp.scancode_pressed(pygame.KSCAN_G):
            self._close_grid()
            return
        ci = self._digit_cat(inp)
        if ci is not None:
            self.brush_cat = ci
            self._flash(f"Кисть: {CATEGORIES[ci]['ru']} (ПКМ по карте)")
        if inp.scancode_pressed(pygame.KSCAN_U):
            self.grid_unclassified_only = not self.grid_unclassified_only
            self._flash("Карта: только неразобранные" if self.grid_unclassified_only else "Карта: все тайлы")
        gc = self.grid_cursor
        if inp.scancode_pressed(pygame.KSCAN_LEFT):
            gc -= 1
        if inp.scancode_pressed(pygame.KSCAN_RIGHT):
            gc += 1
        if inp.scancode_pressed(pygame.KSCAN_UP):
            gc -= GRID_COLS
        if inp.scancode_pressed(pygame.KSCAN_DOWN):
            gc += GRID_COLS
        if inp.scancode_pressed(pygame.KSCAN_HOME):
            gc = 0
        if inp.scancode_pressed(pygame.KSCAN_END):
            gc = self.N - 1
        if inp.scancode_pressed(pygame.KSCAN_PAGEUP):
            gc -= 10 * GRID_COLS
        if inp.scancode_pressed(pygame.KSCAN_PAGEDOWN):
            gc += 10 * GRID_COLS
        self.grid_cursor = clamp(gc, 0, self.N - 1)
        if inp.enter_pressed() or inp.scancode_pressed(pygame.KSCAN_KP_ENTER):
            self._jump(self.grid_cursor)
            return
        handle_buttons(self.grid_buttons, self.app)
        if self.mode != "grid":
            return
        if inp.mouse_pressed(1):
            idx = self._grid_hit(inp.mouse_pos)
            if idx is not None:
                self._jump(idx)
                return
        # Кисть: ПКМ (с перетаскиванием) красит выбранным типом, Shift+ПКМ стирает тип.
        if inp.mouse_pressed(3):
            self._snapshot()
            self._painting = True
            self._paint_last = None
            self._paint_clear = self._shift_down(inp)
        if self._painting:
            if not inp.mouse_down(3):
                self._painting = False
                self._maybe_celebrate()
            else:
                idx = self._grid_hit(inp.mouse_pos)
                if idx is not None and idx != self._paint_last:
                    self._paint_at(idx, clear=self._paint_clear)
                    self._save_defs(quiet=True)
                    self._paint_last = idx

    def _update_search(self, dt: float, inp) -> None:
        for _key, _sc, uni in inp.key_presses:
            if _key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._search_jump()
                return
            if _key == pygame.K_ESCAPE:
                self._close_search()
                return
            if _key == pygame.K_BACKSPACE:
                self.search_text = self.search_text[:-1]
                self._run_search()
            elif uni and uni.isprintable() and uni not in ("\r", "\n", "\t"):
                self.search_text += uni
                self._run_search()
        if inp.scancode_pressed(pygame.KSCAN_UP):
            self.search_sel = max(0, self.search_sel - 1)
        if inp.scancode_pressed(pygame.KSCAN_DOWN):
            self.search_sel = min(len(self.search_results) - 1, self.search_sel + 1)
        # Скролл держим рядом с выбором (draw только читает):
        _panel, _x0, _y0, _rh, max_vis = self._search_layout()
        self.search_scroll = clamp(self.search_sel - max_vis // 2, 0,
                                   max(0, len(self.search_results) - max_vis))
        handle_buttons(self.search_buttons, self.app)
        if inp.mouse_pressed(1):
            idx = self._search_hit(inp.mouse_pos)
            if idx is not None:
                self._jump(idx)

    # ----- хит-тесты -----
    def _grid_origin(self) -> tuple[int, int]:
        return ((CANVAS_W - GRID_COLS * GRID_STEP) // 2 + 1,
                100)

    def _grid_hit(self, pos) -> int | None:
        gx, gy = self._grid_origin()
        mx, my = pos
        col = (mx - gx) // GRID_STEP
        row = (my - gy) // GRID_STEP
        if not (0 <= col < GRID_COLS and 0 <= row < GRID_ROWS):
            return None
        ox = (mx - gx) - col * GRID_STEP
        oy = (my - gy) - row * GRID_STEP
        if ox > GRID_CELL or oy > GRID_CELL:
            return None
        idx = row * GRID_COLS + col
        return idx if 0 <= idx < self.N else None

    def _search_layout(self) -> tuple[pygame.Rect, int, int, int, int]:
        # Единственный источник координат для _draw_search и _search_hit:
        panel = pygame.Rect(300, 80, 680, 560)
        return panel, panel.x + 20, panel.y + 150, 30, 13

    def _search_hit(self, pos) -> int | None:
        panel, x0, y0, row_h, max_vis = self._search_layout()
        for vis_i, res_i in enumerate(range(self.search_scroll,
                                            min(self.search_scroll + max_vis, len(self.search_results)))):
            ry = y0 + vis_i * row_h
            if pygame.Rect(x0, ry, panel.w - 40, row_h).collidepoint(pos):
                self.search_sel = res_i
                return self.search_results[res_i]
        return None

    # ----- поиск -----
    def _run_search(self) -> None:
        q = self.search_text.strip().lstrip("#").lower()
        res: list[int] = []
        if q:
            if q.isdigit():
                for i in range(self.N):
                    if str(i).startswith(q):
                        res.append(i)
            else:
                for i in range(self.N):
                    rec = self._rec(i)
                    name = (rec or {}).get("name", "") or ""
                    cat = (rec or {}).get("type")
                    catlabel = CAT_BY_ID[cat]["ru"] if cat else ""
                    hay = f"{i} {name} {catlabel}".lower()
                    if q in hay:
                        res.append(i)
        self.search_results = res[:600]
        self.search_sel = 0
        self.search_scroll = 0

    def _search_jump(self) -> None:
        if 0 <= self.search_sel < len(self.search_results):
            self._jump(self.search_results[self.search_sel])

    # ----- редактирование имени -----
    def _start_name_edit(self) -> None:
        self.editing_name = True
        self.name_draft = self._name_of(self.cursor)
        self._sfx("ui_click", 0.5)

    # ================================================================== ОТРИСОВКА
    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        draw_bg(surf, self.app)
        if self.mode == "grid":
            self._draw_grid(surf, th)
        elif self.mode == "search":
            self._draw_search(surf, th)
        else:
            self._draw_focus(surf, th)
        self._draw_toast(surf, th)

    # ----- фокус-режим -----
    def _draw_focus(self, surf, th) -> None:
        fonts = self.app.fonts
        # Шапка:
        draw_round_panel(surf, (0, 0, CANVAS_W, 56), th["panel"], border=th["border"],
                         radius=0, width=2, shadow=False)
        draw_text(surf, fonts.current(22, bold=True), "ИДЕНТИФИКАТОР ТАЙЛОВ", (24, 16), th["accent2"])
        draw_text(surf, fonts.current(14), "kenney_1-bit-pack · colored_packed.png · 16×16",
                  (450, 22), th["muted"])
        cnt = self._classified_count()
        pct = (cnt / self.N * 100.0) if self.N else 0.0
        draw_text(surf, fonts.current(16, bold=True),
                  f"ТАЙЛ #{self.cursor} / {self.N}", (CANVAS_W - 24, 12), th["text"], anchor="topright")
        draw_text(surf, fonts.current(14), f"Разобрано: {cnt} ({pct:.1f}%)",
                  (CANVAS_W - 24, 34), th["muted"], anchor="topright")

        # Левая колонка — превью:
        self._draw_preview(surf, th, 24, 72, 272)

        # Средняя колонка — карточки категорий:
        self._draw_categories(surf, th, 360, 80)

        # Правая колонка — действия и прогресс:
        # Кнопка имени показывает имя текущего тайла (или черновик при редактировании):
        name_btn = self.name_btn
        if self.editing_name:
            caret = "_" if (int(self.time * 2) % 2 == 0) else ""
            name_btn.text = f"Имя: {self.name_draft}{caret}"
        else:
            nm = self._name_of(self.cursor)
            name_btn.text = f"Имя: {nm}" if nm else "Имя… — задать (Enter)"
        draw_buttons(surf, self.focus_buttons, self.app)
        self._draw_stats(surf, th, 900, 352)

        # Подсказки снизу:
        hints1 = "1–6 тип · Enter след. · ←→ сосед · ↑↓ ряд · C коллизия · X сброс · S сохранить"
        hints2 = "Shift+1–6 ряд целиком · Ctrl+1–6 колонка · Ctrl+Z отмена · Tab/G/F/R — далее/карта/поиск/JSON · Esc выход"
        draw_text(surf, fonts.current(14), hints1, (640, 666), th["muted"], anchor="midtop")
        draw_text(surf, fonts.current(14), hints2, (640, 688), th["muted"], anchor="midtop")

    def _draw_preview(self, surf, th, x, y, size) -> None:
        fonts = self.app.fonts
        rect = pygame.Rect(x, y, size, size)
        draw_round_panel(surf, rect, (20, 22, 32), border=th["border"], radius=10, width=2)
        # Фон-шахматка внутри превью (видна сквозь прозрачные пиксели тайла):
        inner = size - 16
        sq = max(1, inner // 8)
        for yy in range(8):
            for xx in range(8):
                col = (44, 46, 56) if (xx + yy) % 2 == 0 else (32, 34, 44)
                pygame.draw.rect(surf, col, (x + 8 + xx * sq, y + 8 + yy * sq,
                                             min(sq, inner - xx * sq), min(sq, inner - yy * sq)))
        big = pygame.transform.scale(self.tiles[self.cursor], (inner, inner))
        surf.blit(big, (x + 8, y + 8))

        idx = self.cursor
        col = idx % GRID_COLS
        row = idx // GRID_COLS
        draw_text(surf, fonts.current(22, bold=True), f"ТАЙЛ #{idx}", (x, y + size + 8), th["text"])
        draw_text(surf, fonts.current(14), f"колонка {col} · ряд {row}", (x, y + size + 38), th["muted"])

        # Имя тайла из JSON — крупно под номером (редактируется кнопкой «Имя…» ниже):
        if self.editing_name:
            caret = "_" if (int(self.time * 2) % 2 == 0) else ""
            name_text, name_col, name_font = f"Имя: {self.name_draft}{caret}", th["accent2"], fonts.current(15, bold=True)
        elif self._name_of(idx):
            name_text, name_col, name_font = f"«{self._name_of(idx)}»", th["accent2"], fonts.current(15, bold=True)
        else:
            name_text, name_col, name_font = "имя не задано", th["muted"], fonts.current(14)
        name_text = _fit_text(name_font, name_text, size)
        draw_text(surf, name_font, name_text, (x, y + size + 60), name_col)

        rec = self._rec(idx)
        cat = CAT_BY_ID.get((rec or {}).get("type")) if rec else None
        if cat:
            chip_col = cat["color"]
            label = cat["ru"]
        else:
            chip_col = th["muted"]
            label = "— не разобран —"
        self._pill(surf, (x, y + size + 84), 272, 30, label, chip_col, th)

        solid = (rec or {}).get("solid")
        if solid is None:
            s_label, s_col = "коллизия: —", th["muted"]
        elif solid:
            s_label, s_col = "коллизия: ДА", (255, 120, 120)
        else:
            s_label, s_col = "коллизия: НЕТ", (130, 230, 160)
        draw_text(surf, fonts.current(16, bold=True), s_label, (x, y + size + 124), s_col)

    def _draw_categories(self, surf, th, x, y) -> None:
        fonts = self.app.fonts
        card_w, card_h = 246, 158
        gap_x, gap_y = 16, 16
        self.cat_rects = []
        cur = self._rec(self.cursor)
        cur_cat = (cur or {}).get("type")
        for i, cat in enumerate(CATEGORIES):
            cx = x + (i % 2) * (card_w + gap_x)
            cy = y + (i // 2) * (card_h + gap_y)
            rect = pygame.Rect(cx, cy, card_w, card_h)
            self.cat_rects.append((rect, i))
            selected = cur_cat == cat["id"]
            hover = rect.collidepoint(self.app.input.mouse_pos)
            base = _mix(th["panel"], cat["color"], 0.10)
            fill = _mix(base, cat["color"], 0.28) if selected else (base if not hover else _mix(base, th["panel_hover"], 0.5))
            border = cat["color"] if (selected or hover) else th["border"]
            draw_round_panel(surf, rect, fill, border=border, radius=12, width=3 if selected else 2)
            # Свотч цвета:
            pygame.draw.circle(surf, cat["color"], (cx + 24, cy + 26), 12)
            # Номер-подсказка клавиши:
            draw_text(surf, fonts.current(13), f"[{i + 1}]", (cx + card_w - 30, cy + 12), th["muted"])
            tsize = 18
            tfont = fonts.current(tsize, bold=True)
            while tsize > 11 and tfont.size(cat["ru"])[0] > card_w - 76:
                tsize -= 1
                tfont = fonts.current(tsize, bold=True)
            draw_text(surf, tfont, cat["ru"], (cx + 44, cy + 14), th["text"])
            draw_text(surf, fonts.current(12), cat["desc_ru"], (cx + 16, cy + 46), th["muted"])
            # Коллизия:
            scol = (255, 140, 140) if cat["solid"] else (130, 230, 160)
            draw_text(surf, fonts.current(14, bold=True),
                      "коллизия: ДА" if cat["solid"] else "коллизия: НЕТ",
                      (cx + 16, cy + 118), scol)
            if selected:
                draw_text(surf, fonts.current(16, bold=True), "✓ выбрано", (cx + card_w - 14, cy + 116),
                          cat["color"], anchor="topright")

    def _draw_stats(self, surf, th, x, y) -> None:
        fonts = self.app.fonts
        panel = pygame.Rect(x, y, 364, 296)
        draw_round_panel(surf, panel, th["panel"], border=th["border"], radius=12, width=2)
        draw_text(surf, fonts.current(16, bold=True), "ПРОГРЕСС", (x + 16, y + 12), th["accent2"])
        cnt = self._classified_count()
        pct = (cnt / self.N * 100.0) if self.N else 0.0
        draw_text(surf, fonts.current(15), f"Разобрано: {cnt} / {self.N}", (x + 16, y + 40), th["text"])
        draw_text(surf, fonts.current(15, bold=True), f"{pct:.1f}%", (x + 348, y + 40), th["accent2"], anchor="topright")
        # Полоса:
        bar_x, bar_y, bar_w, bar_h = x + 16, y + 68, 332, 18
        pygame.draw.rect(surf, (12, 14, 24), (bar_x, bar_y, bar_w, bar_h), border_radius=9)
        fw = max(0, int(bar_w * pct / 100.0))
        if fw > 0:
            pygame.draw.rect(surf, th["accent2"], (bar_x, bar_y, fw, bar_h), border_radius=9)
        left = self.N - cnt
        draw_text(surf, fonts.current(14), f"Осталось разобрать: {left}", (x + 16, y + 96), th["muted"])
        # По категориям:
        yy = y + 126
        for cat in CATEGORIES:
            c = cat["color"]
            pygame.draw.circle(surf, c, (x + 26, yy + 8), 7)
            n = self._cat_count(cat["id"])
            draw_text(surf, fonts.current(14), f"{cat['ru']}", (x + 42, yy), th["text"])
            draw_text(surf, fonts.current(14, bold=True), str(n), (x + 348, yy), c, anchor="topright")
            yy += 26

    # ----- режим карты -----
    def _draw_grid(self, surf, th) -> None:
        fonts = self.app.fonts
        # Затемнение:
        dim = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 170))
        surf.blit(dim, (0, 0))
        draw_buttons(surf, self.grid_buttons, self.app)
        draw_text(surf, fonts.current(22, bold=True), "КАРТА ВСЕХ ТАЙЛОВ", (220, 26), th["accent2"])
        draw_text(surf, fonts.current(14),
                  "клик — открыть · ПКМ — кисть · 1–6 — кисть · стрелки+Enter · U — фильтр · G/Esc",
                  (220, 56), th["muted"])
        gx, gy = self._grid_origin()
        cell_dim = pygame.Surface((GRID_CELL, GRID_CELL), pygame.SRCALPHA)
        cell_dim.fill((10, 12, 20, 155))
        for i in range(self.N):
            r = i // GRID_COLS
            c = i % GRID_COLS
            x = gx + c * GRID_STEP
            y = gy + r * GRID_STEP
            surf.blit(self.mini[i], (x, y))
            rec = self._rec(i)
            if self.grid_unclassified_only and rec and rec.get("type"):
                surf.blit(cell_dim, (x, y))
            if rec and rec.get("type"):
                col = CAT_BY_ID[rec["type"]]["color"]
                pygame.draw.rect(surf, col, (x - 1, y - 1, GRID_CELL + 2, GRID_CELL + 2), 2)
        # Подсветка текущего и курсора:
        for idx, col, w in ((self.cursor, th["accent2"], 3), (self.grid_cursor, (255, 255, 255), 3)):
            r = idx // GRID_COLS
            c = idx % GRID_COLS
            x = gx + c * GRID_STEP
            y = gy + r * GRID_STEP
            pygame.draw.rect(surf, col, (x - 2, y - 2, GRID_CELL + 4, GRID_CELL + 4), w)
        cnt = self._classified_count()
        draw_text(surf, fonts.current(14), f"Курсор: #{self.grid_cursor} · Разобрано: {cnt}/{self.N}",
                  (CANVAS_W - 24, 30), th["text"], anchor="topright")
        brush = CATEGORIES[self.brush_cat]
        draw_text(surf, fonts.current(14, bold=True), f"Кисть: [{self.brush_cat + 1}] {brush['ru']}",
                  (CANVAS_W - 24, 52), brush["color"], anchor="topright")
        # Инфо о тайле под курсором/мышью:
        hover = self._grid_hit(self.app.input.mouse_pos)
        show = hover if hover is not None else self.grid_cursor
        rec_s = self._rec(show)
        cat_s = CAT_BY_ID.get((rec_s or {}).get("type")) if rec_s else None
        info = f"#{show}"
        nm_s = self._name_of(show)
        if nm_s:
            info += f" «{nm_s}»"
        info += " — " + (cat_s["ru"] if cat_s else "не разобран")
        solid_s = (rec_s or {}).get("solid")
        if solid_s is not None:
            info += " · коллизия " + ("ДА" if solid_s else "НЕТ")
        if self.grid_unclassified_only:
            info += " · [фильтр U]"
        info_font = fonts.current(15, bold=True)
        info = _fit_text(info_font, info, 700)
        draw_text(surf, info_font, info, (24, 600), brush["color"] if cat_s else th["text"])

    # ----- режим поиска -----
    def _draw_search(self, surf, th) -> None:
        fonts = self.app.fonts
        dim = pygame.Surface((CANVAS_W, CANVAS_H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 175))
        surf.blit(dim, (0, 0))
        draw_buttons(surf, self.search_buttons, self.app)

        panel, x0, y0, row_h, max_vis = self._search_layout()
        draw_round_panel(surf, panel, th["panel"], border=th["border"], radius=14, width=2)
        draw_text(surf, fonts.current(22, bold=True), "ПОИСК ТАЙЛА", (panel.x + 20, panel.y + 16), th["accent2"])
        draw_text(surf, fonts.current(13),
                  "введите № или имя · ↑↓ выбор · Enter открыть · Esc назад",
                  (panel.x + 20, panel.y + 46), th["muted"])
        # Поле ввода:
        field = pygame.Rect(panel.x + 20, panel.y + 72, panel.w - 40, 40)
        draw_round_panel(surf, field, (14, 16, 26), border=th["accent2"], radius=8, width=2)
        caret = "_" if (int(self.time * 2) % 2 == 0) else ""
        draw_text(surf, fonts.current(18), f"> {self.search_text}{caret}",
                  (field.x + 12, field.y + 10), th["text"])

        if not self.search_text:
            draw_text(surf, fonts.current(15), "Начните вводить номер или имя…",
                      (panel.x + 20, panel.y + 140), th["muted"])
            return

        if not self.search_results:
            draw_text(surf, fonts.current(15), "Ничего не найдено.",
                      (panel.x + 20, panel.y + 140), (255, 150, 150))
            return

        draw_text(surf, fonts.current(14), f"Найдено: {len(self.search_results)} (показано до 600)",
                  (panel.x + 20, panel.y + 122), th["muted"])

        for vis_i, res_i in enumerate(range(self.search_scroll,
                                            min(self.search_scroll + max_vis, len(self.search_results)))):
            idx = self.search_results[res_i]
            ry = y0 + vis_i * row_h
            sel = res_i == self.search_sel
            if sel:
                draw_round_panel(surf, (x0, ry, panel.w - 40, row_h - 2),
                                 _mix(th["panel"], th["accent2"], 0.18),
                                 border=th["accent2"], radius=6, width=1)
            rec = self._rec(idx)
            cat = CAT_BY_ID.get((rec or {}).get("type")) if rec else None
            label = (rec or {}).get("name", "") or "" if rec else ""
            col = cat["color"] if cat else th["muted"]
            line = f"#{idx}"
            if cat:
                line += f"   {cat['ru']}"
            if label:
                line += f"   «{label}»"
            draw_text(surf, fonts.current(15), line, (x0 + 12, ry + 4), col if not sel else th["text"])

    # ----- pill / toast -----
    def _pill(self, surf, pos, w, h, text, col, th) -> None:
        rect = pygame.Rect(pos[0], pos[1], w, h)
        draw_round_panel(surf, rect, _mix((20, 22, 32), col, 0.18), border=col, radius=8, width=2)
        draw_text(surf, self.app.fonts.current(15, bold=True), text,
                  (rect.centerx, rect.centery), col, anchor="center")

    def _draw_toast(self, surf, th) -> None:
        if self.message_t <= 0 or not self.message:
            return
        a = min(1.0, self.message_t / 0.5)
        fonts = self.app.fonts
        txt = self.message
        w = fonts.current(18, bold=True).size(txt)[0] + 48
        x = (CANVAS_W - w) // 2
        y = 614
        s = pygame.Surface((w, 44), pygame.SRCALPHA)
        s.fill((*_mix(th["panel"], th["accent2"], 0.25), int(235 * a)))
        pygame.draw.rect(s, th["accent2"], (0, 0, w, 44), 2, border_radius=10)
        surf.blit(s, (x, y))
        draw_text(surf, fonts.current(18, bold=True), txt, (x + w // 2, y + 22),
                  th["text"], anchor="center")
