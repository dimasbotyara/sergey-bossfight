# -*- coding: utf-8 -*-
"""Ввод по скан-кодам: одинаково работает на русской и английской раскладках.

В SDL2 при русской раскладке физическая клавиша W даёт event.key = 'ц' (1094),
а event.scancode остаётся равным pygame.KSCAN_W (=26). Поэтому мы храним
множество зажатых физических скан-кодов, и димас бежит и на WASD, и на ЦФЫВ!
"""
from __future__ import annotations

import pygame

# Обратная таблица: скан-код -> стандартный латинский keycode и подпись для UI
SCANCODE_LABELS: dict[int, tuple[str, str]] = {
    # row 1
    pygame.KSCAN_1: ("1", "1"), pygame.KSCAN_2: ("2", "2"), pygame.KSCAN_3: ("3", "3"),
    pygame.KSCAN_4: ("4", "4"), pygame.KSCAN_5: ("5", "5"), pygame.KSCAN_6: ("6", "6"),
    pygame.KSCAN_7: ("7", "7"), pygame.KSCAN_8: ("8", "8"), pygame.KSCAN_9: ("9", "9"),
    pygame.KSCAN_0: ("0", "0"),
    pygame.KSCAN_MINUS: ("-", "-"), pygame.KSCAN_EQUALS: ("=", "="),
    pygame.KSCAN_BACKSPACE: ("Backspace", "Забой"),
    # Q row
    pygame.KSCAN_TAB: ("Tab", "Таб"), pygame.KSCAN_Q: ("Q", "Й"), pygame.KSCAN_W: ("W", "Ц"),
    pygame.KSCAN_E: ("E", "У"), pygame.KSCAN_R: ("R", "К"), pygame.KSCAN_T: ("T", "Е"),
    pygame.KSCAN_Y: ("Y", "Н"), pygame.KSCAN_U: ("U", "Г"), pygame.KSCAN_I: ("I", "Ш"),
    pygame.KSCAN_O: ("O", "Щ"), pygame.KSCAN_P: ("P", "З"), pygame.KSCAN_LEFTBRACKET: ("[", "Х"),
    pygame.KSCAN_RIGHTBRACKET: ("]", "Ъ"), pygame.KSCAN_BACKSLASH: ("\\", "\\"),
    # A row
    pygame.KSCAN_CAPSLOCK: ("Caps Lock", "Капс"), pygame.KSCAN_A: ("A", "Ф"),
    pygame.KSCAN_S: ("S", "Ы"), pygame.KSCAN_D: ("D", "В"), pygame.KSCAN_F: ("F", "А"),
    pygame.KSCAN_G: ("G", "П"), pygame.KSCAN_H: ("H", "Р"), pygame.KSCAN_J: ("J", "О"),
    pygame.KSCAN_K: ("K", "Л"), pygame.KSCAN_L: ("L", "Д"), pygame.KSCAN_SEMICOLON: (";", "Ж"),
    pygame.KSCAN_APOSTROPHE: ("'", "Э"), pygame.KSCAN_RETURN: ("Enter", "Ввод"),
    # Z row
    pygame.KSCAN_LSHIFT: ("Shift", "Шифт"), pygame.KSCAN_RSHIFT: ("Shift", "Пр. Шифт"),
    pygame.KSCAN_Z: ("Z", "Я"), pygame.KSCAN_X: ("X", "Ч"), pygame.KSCAN_C: ("C", "С"),
    pygame.KSCAN_V: ("V", "М"), pygame.KSCAN_B: ("B", "И"), pygame.KSCAN_N: ("N", "Т"),
    pygame.KSCAN_M: ("M", "Ь"), pygame.KSCAN_COMMA: (",", "Б"), pygame.KSCAN_PERIOD: (".", "Ю"),
    pygame.KSCAN_SLASH: ("/", "/"),
    # controls
    pygame.KSCAN_LCTRL: ("Ctrl", "Лев. Ctrl"), pygame.KSCAN_RCTRL: ("Ctrl", "Прав. Ctrl"),
    pygame.KSCAN_LALT: ("Alt", "Лев. Alt"), pygame.KSCAN_RALT: ("Alt", "Прав. Alt"),
    pygame.KSCAN_SPACE: ("Пробел", "Пробел"),
    pygame.KSCAN_ESCAPE: ("Esc", "Esc"),
    pygame.KSCAN_UP: ("↑", "↑"), pygame.KSCAN_DOWN: ("↓", "↓"),
    pygame.KSCAN_LEFT: ("←", "←"), pygame.KSCAN_RIGHT: ("→", "→"),
    pygame.KSCAN_F1: ("F1", "F1"), pygame.KSCAN_F2: ("F2", "F2"), pygame.KSCAN_F3: ("F3", "F3"),
    pygame.KSCAN_F4: ("F4", "F4"), pygame.KSCAN_F5: ("F5", "F5"), pygame.KSCAN_F6: ("F6", "F6"),
    pygame.KSCAN_F7: ("F7", "F7"), pygame.KSCAN_F8: ("F8", "F8"), pygame.KSCAN_F9: ("F9", "F9"),
    pygame.KSCAN_F10: ("F10", "F10"), pygame.KSCAN_F11: ("F11", "F11"), pygame.KSCAN_F12: ("F12", "F12"),
}

KEYCODE_FALLBACK_TO_SCAN: dict[int, int] = {}


def _build_fallback() -> None:
    mapping = {
        "A": pygame.K_a, "B": pygame.K_b, "C": pygame.K_c, "D": pygame.K_d,
        "E": pygame.K_e, "F": pygame.K_f, "G": pygame.K_g, "H": pygame.K_h,
        "I": pygame.K_i, "J": pygame.K_j, "K": pygame.K_k, "L": pygame.K_l,
        "M": pygame.K_m, "N": pygame.K_n, "O": pygame.K_o, "P": pygame.K_p,
        "Q": pygame.K_q, "R": pygame.K_r, "S": pygame.K_s, "T": pygame.K_t,
        "U": pygame.K_u, "V": pygame.K_v, "W": pygame.K_w, "X": pygame.K_x,
        "Y": pygame.K_y, "Z": pygame.K_z, "SPACE": pygame.K_SPACE, "ESCAPE": pygame.K_ESCAPE,
        "RETURN": pygame.K_RETURN, "UP": pygame.K_UP, "DOWN": pygame.K_DOWN,
        "LEFT": pygame.K_LEFT, "RIGHT": pygame.K_RIGHT, "LSHIFT": pygame.K_LSHIFT,
        "RSHIFT": pygame.K_RSHIFT, "LCTRL": pygame.K_LCTRL, "TAB": pygame.K_TAB,
    }
    for name, key in mapping.items():
        sc = getattr(pygame, f"KSCAN_{name}", None)
        if sc is not None:
            KEYCODE_FALLBACK_TO_SCAN[key] = sc
    for digit in range(10):
        key = getattr(pygame, f"K_{digit}", None)
        sc = getattr(pygame, f"KSCAN_{digit}", None)
        if key is not None and sc is not None:
            KEYCODE_FALLBACK_TO_SCAN[key] = sc


_build_fallback()

MOUSE_LABELS = {
    1: "ЛКМ",
    2: "СКМ",
    3: "ПКМ",
    4: "Колесо вверх",
    5: "Колесо вниз",
    6: "Боковая 1",
    7: "Боковая 2",
}

# Подписи игровых действий для настроек управления.
# Отдельного действия «dig» здесь намеренно нет: у «Подкопа» нет своей
# клавиши (отдельная привязка G убрана) — он активируется только клавишей
# слота гардероба, куда его положили.
ACTION_LABELS = {
    "up": "Движение вверх",
    "down": "Движение вниз",
    "left": "Движение влево",
    "right": "Движение вправо",
    "dash": "Рывок (неуязвимость)",
    "attack": "Стрельба маной",
    "slash": "Дуга маны / отражение",
    "parry": "Парирование (Parry) удара",
    "shield": "Пузырь-щит",
    "blink": "Телепорт-подкол",
    "ult": "Ульта «Фембой-прилив»",
}


def default_binding(keycode: int, scancode: int, kind: str = "key", mouse_button: int = 0) -> dict:
    if kind == "mouse":
        return {"kind": "mouse", "button": mouse_button}
    return {"kind": "key", "key": int(keycode), "scancode": int(scancode)}


def make_default_bindings() -> dict[str, list[dict]]:
    kb = lambda k, sc: default_binding(k, sc)
    return {
        "up": [kb(pygame.K_w, pygame.KSCAN_W), kb(pygame.K_UP, pygame.KSCAN_UP)],
        "down": [kb(pygame.K_s, pygame.KSCAN_S), kb(pygame.K_DOWN, pygame.KSCAN_DOWN)],
        "left": [kb(pygame.K_a, pygame.KSCAN_A), kb(pygame.K_LEFT, pygame.KSCAN_LEFT)],
        "right": [kb(pygame.K_d, pygame.KSCAN_D), kb(pygame.K_RIGHT, pygame.KSCAN_RIGHT)],
        "dash": [kb(pygame.K_SPACE, pygame.KSCAN_SPACE), kb(pygame.K_LSHIFT, pygame.KSCAN_LSHIFT)],
        "attack": [default_binding(0, 0, "mouse", 1)],
        "slash": [default_binding(0, 0, "mouse", 3)],
        "parry": [kb(pygame.K_r, pygame.KSCAN_R)],
        "shield": [kb(pygame.K_q, pygame.KSCAN_Q)],
        "blink": [kb(pygame.K_e, pygame.KSCAN_E)],
        "ult": [kb(pygame.K_f, pygame.KSCAN_F)],
        # Отдельного бинда под «Подкоп» нет и не должно быть: dig работает
        # только по клавише своего слота (см. ABILITY_SLOT_ACTIONS).
    }


class InputState:
    """Единый кадровый ввод для игры и тестов."""

    def __init__(self) -> None:
        self.held_scancodes: set[int] = set()
        self.pressed_scancodes: set[int] = set()
        self.released_scancodes: set[int] = set()
        self.held_keycodes: set[int] = set()
        self.pressed_keycodes: set[int] = set()
        self.held_mouse: set[int] = set()
        self.pressed_mouse: set[int] = set()
        self.released_mouse: set[int] = set()
        self.mouse_pos: tuple[int, int] = (0, 0)
        self.window_mouse_pos: tuple[int, int] = (0, 0)
        self.wheel_y: int = 0
        self.key_presses: list[tuple[int, int, str]] = []  # (key, scancode, unicode)
        self.quit_requested: bool = False

    def begin_frame(self) -> None:
        self.pressed_scancodes.clear()
        self.released_scancodes.clear()
        self.pressed_mouse.clear()
        self.released_mouse.clear()
        self.wheel_y = 0
        self.key_presses.clear()
        self.pressed_keycodes.clear()

    def clear_all(self) -> None:
        self.held_scancodes.clear()
        self.held_keycodes.clear()
        self.held_mouse.clear()
        self.begin_frame()

    def feed_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.quit_requested = True
        elif event.type == pygame.KEYDOWN:
            key = getattr(event, "key", 0)
            sc = getattr(event, "scancode", 0)
            if not sc:
                sc = KEYCODE_FALLBACK_TO_SCAN.get(key, 0)
            uni = getattr(event, "unicode", "") or ""
            if sc and sc not in self.held_scancodes:
                self.pressed_scancodes.add(sc)
            if sc:
                self.held_scancodes.add(sc)
            self.held_keycodes.add(key)
            self.pressed_keycodes.add(key)
            self.key_presses.append((key, sc, uni))
        elif event.type == pygame.KEYUP:
            key = getattr(event, "key", 0)
            sc = getattr(event, "scancode", 0) or KEYCODE_FALLBACK_TO_SCAN.get(key, 0)
            if sc:
                self.held_scancodes.discard(sc)
                self.released_scancodes.add(sc)
            self.held_keycodes.discard(key)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            b = getattr(event, "button", 1)
            self.held_mouse.add(b)
            self.pressed_mouse.add(b)
        elif event.type == pygame.MOUSEBUTTONUP:
            b = getattr(event, "button", 1)
            self.held_mouse.discard(b)
            self.released_mouse.add(b)
        elif event.type == pygame.MOUSEWHEEL:
            self.wheel_y += int(getattr(event, "y", 0))
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.clear_all()
        elif event.type == pygame.MOUSEMOTION:
            self.window_mouse_pos = tuple(getattr(event, "pos", self.window_mouse_pos))

    # --- Базовые проверки ---
    def scancode_down(self, sc: int) -> bool:
        return sc in self.held_scancodes

    def scancode_pressed(self, sc: int) -> bool:
        return sc in self.pressed_scancodes

    def mouse_down(self, button: int) -> bool:
        return button in self.held_mouse

    def mouse_pressed(self, button: int = 1) -> bool:
        return button in self.pressed_mouse

    def mouse_released(self, button: int) -> bool:
        return button in self.released_mouse

    def esc_pressed(self) -> bool:
        return pygame.KSCAN_ESCAPE in self.pressed_scancodes

    def enter_pressed(self) -> bool:
        return (
            pygame.KSCAN_RETURN in self.pressed_scancodes
            or pygame.K_RETURN in self.pressed_keycodes
        )

    def space_pressed(self) -> bool:
        return pygame.KSCAN_SPACE in self.pressed_scancodes

    # --- Проверки игровых действий через бинды ---
    def _binding_down(self, b: dict, pressed_only: bool) -> bool:
        if b.get("kind") == "mouse":
            btn = int(b.get("button", 1))
            return btn in (self.pressed_mouse if pressed_only else self.held_mouse)
        sc = int(b.get("scancode", 0))
        key = int(b.get("key", 0))
        pool = self.pressed_scancodes if pressed_only else self.held_scancodes
        if sc and sc in pool:
            return True
        if not sc and key:
            fb = KEYCODE_FALLBACK_TO_SCAN.get(key, 0)
            if fb and fb in pool:
                return True
        return False

    def action_down(self, bindings: dict, action: str) -> bool:
        return any(self._binding_down(b, False) for b in bindings.get(action, []))

    def action_pressed(self, bindings: dict, action: str) -> bool:
        return any(self._binding_down(b, True) for b in bindings.get(action, []))

    def _binding_released(self, b: dict) -> bool:
        if b.get("kind") == "mouse":
            return int(b.get("button", 1)) in self.released_mouse
        sc = int(b.get("scancode", 0)) or KEYCODE_FALLBACK_TO_SCAN.get(int(b.get("key", 0)), 0)
        return sc in self.released_scancodes

    def action_released(self, bindings: dict, action: str) -> bool:
        return any(self._binding_released(b) for b in bindings.get(action, []))

    def movement_vector(self, bindings: dict) -> pygame.Vector2:
        vx = float(self.action_down(bindings, "right")) - float(self.action_down(bindings, "left"))
        vy = float(self.action_down(bindings, "down")) - float(self.action_down(bindings, "up"))
        v = pygame.Vector2(vx, vy)
        if v.length_squared() > 1.0:
            v = v.normalize()
        return v

    # --- Описания биндов для настроек ---
    @staticmethod
    def describe_binding(b: dict, compact: bool = False) -> str:
        if b.get("kind") == "mouse":
            label = MOUSE_LABELS.get(int(b.get("button", 1)), f"Мышь {b.get('button')}")
            return label
        sc = int(b.get("scancode", 0))
        pair = SCANCODE_LABELS.get(sc)
        if pair:
            en, ru = pair
            if en == ru or compact:
                return en
            return f"{en} / {ru}"
        return "Клавиша"


def binding_icon_info(b: dict) -> tuple[str, int]:
    """Возвращает (тип иконки, код) для отрисовки Kenney prompt.

    type = 'prompt' -> индекс тайла 16x16 в kenney_input-prompts-pixel;
    type = 'wide'   -> индекс первого тайла широкой клавиши;
    type = 'mouse'  -> индекс тайла кнопки мыши;
    type = 'text'   -> код символа/текстовой стрелки.
    """
    if b.get("kind") == "mouse":
        return ("prompt", {1: 77, 2: 79, 3: 78}.get(int(b.get("button", 1)), 76))
    sc = int(b.get("scancode", 0))
    prompt_map = {
        pygame.KSCAN_Q: 85, pygame.KSCAN_W: 86, pygame.KSCAN_E: 87, pygame.KSCAN_R: 88,
        pygame.KSCAN_T: 89, pygame.KSCAN_Y: 90, pygame.KSCAN_U: 91, pygame.KSCAN_I: 92,
        pygame.KSCAN_O: 93, pygame.KSCAN_P: 94,
        pygame.KSCAN_A: 120, pygame.KSCAN_S: 121, pygame.KSCAN_D: 122, pygame.KSCAN_F: 123,
        pygame.KSCAN_G: 124, pygame.KSCAN_H: 125, pygame.KSCAN_J: 126, pygame.KSCAN_K: 127,
        pygame.KSCAN_L: 128,
        pygame.KSCAN_Z: 155, pygame.KSCAN_X: 156, pygame.KSCAN_C: 157, pygame.KSCAN_V: 158,
        pygame.KSCAN_B: 159, pygame.KSCAN_N: 160, pygame.KSCAN_M: 161,
        pygame.KSCAN_1: 51, pygame.KSCAN_2: 52, pygame.KSCAN_3: 53, pygame.KSCAN_4: 54,
        pygame.KSCAN_5: 55, pygame.KSCAN_6: 56, pygame.KSCAN_7: 57, pygame.KSCAN_8: 58,
        pygame.KSCAN_9: 59, pygame.KSCAN_0: 60,
        pygame.KSCAN_ESCAPE: 289,
    }
    if sc in prompt_map:
        return ("prompt", prompt_map[sc])
    wide_map = {
        pygame.KSCAN_SPACE: ("wide", 235, 3),
        pygame.KSCAN_LSHIFT: ("wide", 255, 2), pygame.KSCAN_RSHIFT: ("wide", 255, 2),
        pygame.KSCAN_LCTRL: ("wide", 221, 2), pygame.KSCAN_RCTRL: ("wide", 221, 2),
        pygame.KSCAN_TAB: ("wide", 189, 2), pygame.KSCAN_CAPSLOCK: ("wide", 223, 2),
    }
    if sc in wide_map:
        t, start, n = wide_map[sc]
        return (t, start * 100 + n)
    arrows = {
        pygame.KSCAN_UP: "↑", pygame.KSCAN_DOWN: "↓", pygame.KSCAN_LEFT: "←", pygame.KSCAN_RIGHT: "→",
    }
    if sc in arrows:
        return ("arrow", {"↑": 1, "↓": 2, "←": 3, "→": 4}[arrows[sc]])
    return ("text", sc)
