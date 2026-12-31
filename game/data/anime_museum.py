# -*- coding: utf-8 -*-
"""«Суперсекретный музей аниме девочек» — коллекция, которую открывают карты Сергея.

Из кармана оглушённого Сергея с шансом 10% выпадает предмет с иконкой `old-map`
(тайл 767 из `assets/kenney_1-bit-pack/tile_definitions.json`). Игрок подбирает
карту, и как только бой закончится (победа, поражение, сдача или простой выход
в главное меню) — открывается ОДНА случайная картинка-фотография из
`assets/гунбейт/`. Папка `гунбейт/mommy-asmr/` — это аудио-плейлист, её музей
не трогает: берём только файлы-картинки из корня папки.

Модуль намеренно без pygame: чистая логика галереи и профиля (её удобно
тестировать), а иконка и оверлей живут в `game/ui/anime_museum.py`.
"""
from __future__ import annotations

import random
from pathlib import Path

from game.core.config import asset

# Ключ состояния в профиле игрока (см. game/core/save_manager.py):
PROFILE_KEY = "anime_museum"

# Папка галереи и то, что в музее не показываем никогда (аудио-плейлист mommy):
GALLERY_DIR_NAME = "гунбейт"
EXCLUDED_DIR_NAMES = frozenset({"mommy-asmr"})
IMAGE_SUFFIXES = (".webp", ".png", ".jpg", ".jpeg")

# Предмет «карта старого музея»: иконка из пака kenney 1-bit (tile_definitions.json):
ITEM_ID = "old-map"
ITEM_TILE = 767
ICON_SHEET = ("kenney_1-bit-pack", "Tilesheet", "colored-transparent_packed.png")
ICON_TILE_SIZE = 16
ICON_SHEET_COLS = 49

# Шанс, что при стане Сергея из него выпадет карта:
DROP_CHANCE = 0.10

_GALLERY_CACHE: dict[str, list[Path]] = {}


def gallery_dir() -> Path:
    """Папка с фотографиями музея (`assets/гунбейт`)."""
    return asset(GALLERY_DIR_NAME)


def _sort_key(path: Path) -> tuple[int, float, str]:
    """Естественная сортировка: 1.webp, 2.webp, 10.webp (а не 1, 10, 2)."""
    stem = path.stem
    try:
        return (0, float(stem), stem.lower())
    except (TypeError, ValueError):
        return (1, 0.0, stem.lower())


def gallery_images() -> list[Path]:
    """Все картинки музея: файлы из корня `assets/гунбейт`, без `mommy-asmr`.

    Результат кэшируется на процесс: папка ассетов во время игры не меняется.
    """
    root = gallery_dir()
    key = str(root)
    cached = _GALLERY_CACHE.get(key)
    if cached is not None:
        return cached
    images: list[Path] = []
    try:
        for p in root.iterdir():
            if not p.is_file() or p.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            if p.parent.name in EXCLUDED_DIR_NAMES:
                continue
            images.append(p)
    except OSError:
        images = []
    images.sort(key=_sort_key)
    _GALLERY_CACHE[key] = images
    return images


def total_images() -> int:
    return len(gallery_images())


def image_id(path: Path) -> str:
    """Идентификатор картинки для профиля — просто имя файла («12.webp»)."""
    return Path(path).name


def image_path(image_id_value: str) -> Path | None:
    """Путь к картинке по её идентификатору; None — файла нет или он вне галереи."""
    name = str(image_id_value or "").strip()
    if not name or Path(name).name != name:
        return None
    path = gallery_dir() / name
    if path.suffix.lower() not in IMAGE_SUFFIXES:
        return None
    return path if path.is_file() else None


def default_state() -> dict:
    return {"unlocked": [], "maps_found": 0, "maps_used": 0}


def sanitize_state(raw) -> dict:
    """Состояние музея из (возможно битого) профиля: списки и счётчики строго валидны."""
    state = default_state()
    if not isinstance(raw, dict):
        return state
    unlocked = raw.get("unlocked")
    if isinstance(unlocked, list):
        names: list[str] = []
        for item in unlocked:
            if not isinstance(item, str):
                continue
            name = item.strip()
            if name and Path(name).name == name and name not in names:
                names.append(name)
        state["unlocked"] = names
    state["maps_found"] = max(0, _safe_int(raw.get("maps_found")))
    state["maps_used"] = max(0, _safe_int(raw.get("maps_used")))
    return state


def _safe_int(value) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return 0


def state(profile) -> dict:
    """Состояние музея в профиле игрока (создаёт/санитизирует по необходимости)."""
    data = getattr(profile, "data", None)
    if not isinstance(data, dict):
        return default_state()
    raw = data.get(PROFILE_KEY)
    clean = sanitize_state(raw)
    if isinstance(raw, dict) and raw == clean:
        return raw               # живой словарь профиля: правки должны до него доходить
    data[PROFILE_KEY] = clean
    return clean


def unlocked_ids(profile) -> list[str]:
    """Открытые картинки, которые реально есть на диске, в порядке галереи."""
    have = set(state(profile)["unlocked"])
    return [image_id(p) for p in gallery_images() if image_id(p) in have]


def is_unlocked(profile, name: str) -> bool:
    return str(name) in set(state(profile)["unlocked"])


def register_map_found(profile) -> int:
    """Игрок подобрал карту: считаем «Найдено карт» (сохранение профиля — на вызывающем)."""
    st = state(profile)
    st["maps_found"] = int(st.get("maps_found", 0)) + 1
    return st["maps_found"]


def pick_random_image(profile, rng: random.Random | None = None) -> str | None:
    """Случайная ЕЩЁ НЕ открытая картинка музея (или None, если открывать нечего)."""
    have = set(state(profile)["unlocked"])
    pool = [p for p in gallery_images() if image_id(p) not in have]
    if not pool:
        return None
    picker = rng if rng is not None else random
    chosen = pool[picker.randrange(len(pool))]
    return image_id(chosen)


def unlock_random_image(profile, rng: random.Random | None = None, save: bool = True) -> str | None:
    """Разблокировать одну случайную картинку музея по карте из кармана Сергея.

    Возвращает имя файла открытой картинки или None, если открывать больше нечего.
    Профиль сохраняется сразу: карта не должна сгорать при выходе игрока.
    """
    if profile is None or not hasattr(profile, "data"):
        return None
    chosen = pick_random_image(profile, rng=rng)
    if chosen is None:
        return None
    st = state(profile)
    st["unlocked"].append(chosen)
    st["maps_used"] = int(st.get("maps_used", 0)) + 1
    try:
        if save and callable(getattr(profile, "save", None)):
            profile.save()
    except Exception:
        pass
    return chosen


def museum_stats(profile) -> dict:
    """Сводка для интерфейса: сколько карт найдено, сколько картинок открыто."""
    st = state(profile)
    total = total_images()
    opened = unlocked_ids(profile)
    return {
        "found": int(st.get("maps_found", 0)),
        "opened": len(opened),
        "total": total,
        "unlocked": opened,
    }
