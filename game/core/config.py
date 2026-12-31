# -*- coding: utf-8 -*-
"""Общие константы проекта «Сергей: Боссфайт из чата».

Все пути к исходным ассетам строятся от корня репозитория, а пользовательские
сохранения, кэш музыки и скриншоты живут в отдельной папке данных пользователя,
чтобы игре не требовалось право на запись в папку игры.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from game import __version__ as GAME_VERSION

# ---------------------------------------------------------------------------
# Пути и ресурсы
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parents[2]
ASSETS_DIR = ROOT_DIR / "assets"


def resource_path(*parts: str) -> Path:
    """Путь к файлу проекта (также совместим с PyInstaller --onefile)."""
    base = Path(getattr(sys, "_MEIPASS", ROOT_DIR))
    return base.joinpath(*parts)


def asset(*parts: str) -> Path:
    return resource_path("assets", *parts)


def get_data_dir() -> Path:
    """Папка сохранений и кэша игры.

    В тестах переопределяется переменной окружения SERGEY_BOSSFIGHT_DATA_DIR.
    """
    override = os.environ.get("SERGEY_BOSSFIGHT_DATA_DIR")
    if override:
        p = Path(override).expanduser()
    elif sys.platform.startswith("win"):
        base = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or Path.home())
        p = base / "SergeyBossfight"
    elif sys.platform == "darwin":
        p = Path.home() / "Library" / "Application Support" / "SergeyBossfight"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
        p = base / "sergey-bossfight"
    # Не сохраняем данные рядом с программой: в сборке это может быть временный каталог.
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_config_dir() -> Path:
    override = os.environ.get("SERGEY_BOSSFIGHT_DATA_DIR")
    if override:
        p = Path(override).expanduser()
    elif sys.platform.startswith("win"):
        p = Path(os.environ.get("APPDATA") or Path.home()) / "SergeyBossfight"
    elif sys.platform == "darwin":
        p = Path.home() / "Library" / "Application Support" / "SergeyBossfight"
    else:
        p = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "sergey-bossfight"
    p.mkdir(parents=True, exist_ok=True)
    return p


# ---------------------------------------------------------------------------
# Разрешение, частота кадров и геометрия мира
# ---------------------------------------------------------------------------
CANVAS_W = 1280
CANVAS_H = 720
FPS = 60
FRAME_DT = 1.0 / FPS

# Размеры арены и обзора камеры по условию автора:
# камера видит круг диаметром 1280 мировых пикселей (радиус обзора 640),
# а круглая арена имеет диаметр 2560 — ровно в ДВА раза больше диаметра обзора!
CAMERA_VIEW_RADIUS = 640
CAMERA_VIEW_DIAMETER = CAMERA_VIEW_RADIUS * 2  # 1280
ARENA_RADIUS = CAMERA_VIEW_DIAMETER  # радиус арены = 1280, диаметр = 2560 (в 2 раза больше 1280!)
ARENA_DIAMETER = ARENA_RADIUS * 2
ARENA_SAFE_RADIUS = 1235.0  # радиус безопасного игрового круга внутри ободка

# Параметры персонажа игрока
PLAYER_MAX_HP = 140
# Базовый множитель урона вражеских снарядов, лучей и атак по игроку
# (применяется до множителя сложности из DIFFICULTY_PRESETS).
ENEMY_DAMAGE_BASE_MULT = 0.60
PLAYER_MAX_MANA = 100
PLAYER_MANA_REGEN = 3.0  # пассивный прирост маны: ровно 3 в секунду!
PLAYER_SPEED = 270.0
# Блинк (E): зажал E — после `BLINK_RING_DELAY` виден круг дальности, отпустил E —
# прыжок в сторону курсора, но не дальше `BLINK_RANGE`; курсор дальше — точка на
# максимальном ренже, ближайшая к курсору. Тап (нажал-отпустил) прыгает сразу.
# Направление ходьбы не важно. Без маны — прыжок на полдальности.
BLINK_RANGE = 230.0
BLINK_RING_DELAY = 0.5
PLAYER_RADIUS = 12.0  # коллизия отличается от декоративной высоты спрайта
# ОБЯЗАТЕЛЬНЫЙ цвет монеток Дня 3 и магазина Навального: #e6482e (красный).
# Монетки везде — на земле, в счётчике монет и в магазине — красятся только
# этим цветом (иконка тайла перекрашивается в него с сохранением теней).
# Не менять на золотой (#f4b41b) или любой другой без прямого указания автора
# этой идеи — у владельца под красный цвет монет есть отдельная задумка.
COIN_RED = (230, 72, 46)  # #e6482e
# --- Красные монеты за бой (см. game/core/coin_rewards.py) ---
# Единый баланс живёт в профиле: те же монеты собирает День 3 и тратит магазин
# Навального. Боевые выплаты специально МНОГО больше наземных монет Дня 3
# (вся земля Дня 3 — 115 монет, а одна победа даёт тысячи).
COIN_MIN_PCT = 10.0            # меньше стольких % сноса HP Сергея — 0 монет («пустая» попытка)
COIN_MIN_REWARD = 250          # минимум за ПЕРВЫЙ выход на 10%+ (повтор платится по ставке ниже)
COIN_PROGRESS_PER_PCT = 25     # монет за 1% сноса HP до множителя сложности (100% = 2500)
COIN_REPEAT_FRACTION = 0.20    # уже оплаченный прогресс при повторе: только 20% (анти-фарм смертями)
COIN_DIFFICULTY_MULTIPLIERS = {
    "story": 1.0, "easy": 1.1, "normal": 1.25, "hard": 1.45, "nightmare": 1.7,
}
COIN_WIN_BONUSES = {
    "story": 600, "easy": 900, "normal": 1300, "hard": 1900, "nightmare": 2600,
}
# Анти-фарм серия: короткие смерти/сдачи (<45 с, прогресс <20% и без роста
# больше чем на 2 п.п. к уже оплаченному) подряд. Со второй такой попытки
# выплата полностью удерживается и помечается как попытка абуза.
COIN_FARM_MAX_TIME = 45.0
COIN_FARM_MAX_PCT = 20.0
COIN_FARM_PROGRESS_SLACK = 2.0
COIN_FARM_STREAK_LIMIT = 2

# --- Шахматы с Алексеем Навальным (магазин, см. game/game/chess_match.py) ---
# ОБЯЗАТЕЛЬНЫЕ цвета полей доски: белые #b4b4b4, чёрные #7c7c7c.
CHESS_SQUARE_LIGHT = (180, 180, 180)  # #b4b4b4
CHESS_SQUARE_DARK = (124, 124, 124)   # #7c7c7c
# Награды за партию (платит Алексей Навальный из своего кармана):
# победа — по выбранной на доске сложности (win_reward в CHESS_DIFFICULTIES;
# на «Нормально» — как победа над Сергеем на «Прогулке»), поражение и
# ничья/пат — гораздо меньше и от сложности НЕ зависят. Сдача/выход из
# партии не платится.
CHESS_DRAW_REWARD = 100
CHESS_LOSS_REWARD = 100
# Сложность шахмат выбирается НА ДОСКЕ (кнопки в правой колонке) и хранится
# в профиле: глубина поиска стокфиша, шанс случайного «зевка» (иногда
# поддаётся) и выплата за ПОБЕДУ. Поражение и ничья от сложности НЕ зависят —
# всегда CHESS_LOSS_REWARD / CHESS_DRAW_REWARD. Глубина 0 = движок не ищет
# вовсе (ходит запасной слабый игрок), 1..2 — поиск на этот потолок.
CHESS_ENGINE_ELO = 400        # базовый Skill Level хендшейка (уровень «Нормально»)
CHESS_DIFFICULTIES = {
    "easy":   {"label": "Легко",     "depth": 0, "blunder": 0.30, "win_reward": 300},
    "normal": {"label": "Нормально", "depth": 1, "blunder": 0.20, "win_reward": COIN_WIN_BONUSES["story"]},
    "hard":   {"label": "Сложно",    "depth": 2, "blunder": 0.08, "win_reward": 1200},
}
CHESS_DEFAULT_DIFFICULTY = "normal"
PLAYER_DRAW_HEIGHT = 64  # высота Боба на арене в мировых пикселях
PLAYER_FEMBOY_HEIGHT = 92  # чуть выше обычного персонажа (64 px)
DASH_DISTANCE = 190.0
DASH_IFRAME = 0.27
DASH_COOLDOWN = 1.25

# Ульта «Фембой-прилив»
FEMBOY_DURATION = 16.0

# Параметры босса
BOSS_RADIUS = 44.0
BOSS_DRAW_SIZE = (92, 148)

# Параметры компаньонов
COMPANION_HIDE_DISTANCE = 275.0   # ближе этого расстояния игрока компаньон прячется за Сергея
COMPANION_SAFE_DISTANCE = 330.0   # дальше этого — спокойно выходит обратно
COMPANION_FOLLOW_OFFSET = 105.0   # дистанция визуального стояния рядом с Сергеем

# Разговорные имена (игрок ВСЕГДА строчными!)
SPEAKER_PLAYER = "димас ботяра"
SPEAKER_SERGEY = "Сергей"
SPEAKER_ANYA = "Аня"
SPEAKER_FAMSUL = "Фам Суль"
SPEAKER_SAINT = "Святой Тун Тун Тун Сахур"
SPEAKER_NAVALNIY = "Алексей Навальный"

# Режимы боя и сложность
MODE_ANYA = "anya"
MODE_FAMSUL = "famsul"
MODE_LABELS = {
    MODE_ANYA: "Сергей + Аня",
    MODE_FAMSUL: "Сергей + Фам Суль",
}
MODE_MUSIC_RU = {
    MODE_ANYA: "Музыка: «Светлячки в небе» (луп)",
    MODE_FAMSUL: "Музыка: «Выстрел демона» (со словами и переводом, луп)",
}

DIFFICULTIES = ("story", "easy", "normal", "hard", "nightmare")
DIFFICULTY_LABELS = {
    "story": "Прогулка",
    "easy": "Мягкая «окакъ»",
    "normal": "Честный «67»",
    "hard": "Хардкор «лох пузатый»",
    "nightmare": "Кошмар",
}
DIFFICULTY_DESCRIPTIONS = {
    "story": "HP Сергея 2400 · урон ×0,40 · снаряды ×0,60 · по одной атаке. Самый щадящий.",
    "easy": "HP Сергея 4800 · урон ×0,55 · снаряды ×0,72 · по одной атаке.",
    "normal": "HP Сергея 9600 · урон и снаряды ×1,00 · 2 атаки разом.",
    "hard": "HP Сергея 14400 · урон ×1,22 · снаряды ×1,18 · 2 атаки разом. Победа даёт отдельную ачивку.",
    "nightmare": "HP Сергея 21600 · урон ×1,50 · снаряды ×1,32 · 3 атаки разом. Максимальный вызов.",
}
# Числа сложности: HP Сергея, множители урона по игроку и скорости вражеских снарядов
# и сколько своих атак Сергей кастует одновременно.
DIFFICULTY_PRESETS = {
    "story":     {"boss_hp": 2400,  "damage": 0.40, "projectile_speed": 0.60, "attacks": 1},
    "easy":      {"boss_hp": 4800,  "damage": 0.55, "projectile_speed": 0.72, "attacks": 1},
    "normal":    {"boss_hp": 9600,  "damage": 1.00, "projectile_speed": 1.00, "attacks": 2},
    "hard":      {"boss_hp": 14400, "damage": 1.22, "projectile_speed": 1.18, "attacks": 2},
    "nightmare": {"boss_hp": 21600, "damage": 1.50, "projectile_speed": 1.32, "attacks": 3},
}


def difficulty_preset(key: str) -> dict:
    """Числа выбранной сложности; незнакомый ключ считается «Честным 67»."""
    return DIFFICULTY_PRESETS.get(key, DIFFICULTY_PRESETS["normal"])


# Варианты шрифта в настройках. Pixeloid — по умолчанию!
# Жирные начертания НЕ выбираются отдельно: они подставляются автоматически для заголовков
# (см. FONT_BOLD_FACE и FontManager.current(bold=True)).
FONT_OPTIONS = {
    "pixeloid": {
        "name": "Pixeloid (по умолчанию)",
        "path": ("fonts", "pixeloid", "PixeloidSans.ttf"),
        "desc": "Мягкий пиксельный шрифт с полной поддержкой русского языка.",
    },
    "fira_code": {
        "name": "Fira Code",
        "path": ("fonts", "fira-code", "FiraCode-Medium.ttf"),
        "desc": "Чёткий моноширинный шрифт с кириллицей и лигатурами.",
    },
}

# Все файлы шрифтов по внутреннему id (включая жирные, которые не показываются в настройках).
FONT_FACES = {
    "pixeloid": FONT_OPTIONS["pixeloid"]["path"],
    "fira_code": FONT_OPTIONS["fira_code"]["path"],
    "pixeloid_bold": ("fonts", "pixeloid", "PixeloidSans-Bold.ttf"),
    "fira_code_bold": ("fonts", "fira-code", "FiraCode-Bold.ttf"),
}

# Какое начертание использовать для заголовков выбранного шрифта.
FONT_BOLD_FACE = {
    "pixeloid": "pixeloid_bold",
    "fira_code": "fira_code_bold",
}

# Темы интерфейса для меню (юзер доверил стиль нам — даём выбор в настройках!)
UI_THEMES = {
    "neon": {
        "name": "Неон из чата",
        "bg": (15, 18, 33),
        "panel": (27, 31, 52),
        "panel_hover": (43, 49, 82),
        "border": (83, 202, 255),
        "accent": (255, 92, 205),
        "accent2": (72, 214, 255),
        "text": (240, 245, 255),
        "muted": (166, 179, 209),
    },
    "bar": {
        "name": "Пандемониум",
        "bg": (24, 14, 24),
        "panel": (45, 25, 40),
        "panel_hover": (68, 35, 58),
        "border": (236, 118, 163),
        "accent": (247, 87, 134),
        "accent2": (255, 194, 92),
        "text": (255, 240, 240),
        "muted": (211, 176, 192),
    },
    "grass": {
        "name": "Огород Ани",
        "bg": (16, 31, 24),
        "panel": (28, 52, 38),
        "panel_hover": (43, 77, 52),
        "border": (139, 228, 110),
        "accent": (255, 175, 68),
        "accent2": (119, 229, 132),
        "text": (238, 252, 233),
        "muted": (173, 206, 174),
    },
    # Gruvbox Dark (medium) — точные цвета из официальной палитры morhetz/gruvbox (colors/gruvbox.vim):
    # bg0 #282828, bg1 #3c3836, bg2 #504945, bg4 #7c6f64, fg1 #ebdbb2, fg4 #a89984,
    # bright orange #fe8019, bright blue #83a598.
    "gruvbox": {
        "name": "Gruvbox Dark",
        "bg": (0x28, 0x28, 0x28),
        "panel": (0x3c, 0x38, 0x36),
        "panel_hover": (0x50, 0x49, 0x45),
        "border": (0x7c, 0x6f, 0x64),
        "accent": (0xfe, 0x80, 0x19),
        "accent2": (0x83, 0xa5, 0x98),
        "text": (0xeb, 0xdb, 0xb2),
        "muted": (0xa8, 0x99, 0x84),
    },
}

APP_TITLE = f"Сергей Боссфайт v{GAME_VERSION}"
WINDOW_TITLE_BASE = f"Сергей Боссфайт v{GAME_VERSION}"
SAVE_VERSION = 1
