# -*- coding: utf-8 -*-
"""Кинематографичный экран поражения («Сергей разочарован...») с подробной статистикой попытки.

Этот же экран открывается, если игрок СДАЛСЯ (вышел из боя через южный проём):
тогда бейдж сверху — «СДАЛСЯ» вместо «ПОРАЖЕНИЕ · СМЕРТЬ №N» (см. `snap["surrendered"]`).
"""
from __future__ import annotations

import math

try:
    import numpy as np
except ImportError:
    np = None
import pygame

from game.core.config import DIFFICULTY_LABELS, MODE_LABELS
from game.core.utils import draw_round_panel, draw_text, draw_text_lines, wrap_text
from game.data.codex_data import CODEX_MAP
from game.ui.coin_reward import draw_coin_reward_panel
from game.ui.widgets import draw_buttons, fit_font, load_rpg_icon

# Человекочитаемые названия особых источников смерти (всё остальное берём из CODEX_MAP).
# Сюда же попадают «виды» вражеских снарядов и наземных ловушек: без перевода на экране
# смерти появлялись английские слова вроде «Смерть от: Shmup».
SPECIAL_DEATH_CAUSES: dict[str, str] = {
    "blackout": "Отключачка от алкоголя",
    "dozer": "Дозер",
    "ransomware": "Вирус-вымогатель",
    "barrel": "Взрыв бочки",
    "melee": "Ближний удар Сергея",
    "burger": "Бургер Сергея",
    "projectile": "Снаряд Сергея",
    "hazard": "Ловушка на поле",
    "lethal_test": "Смертельный удар",
    # Виды вражеских снарядов (`kind` снаряда, см. `_spawn_enemy_proj`):
    "shmup": "Шутер-веер пуль",
    "orb": "Сфера маны",
    "flag": "Барабан с флагами",
    "neuro": "Нейро-орбы короля нейронки",
    "split_orb": "Разделяшки",
    "cork": "Пробка Пандемониума",
    "head": "Головокружительный спин-шот",
    "bullet": "Снаряд Сергея",
    # Наземные ловушки и взрывы:
    "bomb": "Бомба с неба",
    "fire": "Фосфорный пожар",
    "gas": "Газовая атака",
    "lemon": "Кислый лимонад",
    "rocket": "Ракетная сирена",
    "tnt": "Динамитная цепочка",
}

_VIGNETTE_CACHE: dict[tuple[int, int], pygame.Surface] = {}


def humanize_death_cause(source: str) -> str:
    s = str(source or "").strip()
    if not s:
        return "Ярость Сергея"
    if s in SPECIAL_DEATH_CAUSES:
        return SPECIAL_DEATH_CAUSES[s]
    if s in CODEX_MAP:
        return str(CODEX_MAP[s].get("title") or s)
    low = s.lower()
    if "laser" in low or "beam" in low:
        return "Лазеры из глаз"
    if "drop" in low or "ring" in low:
        return "Дроп песни"
    if "burger" in low:
        return "Бургер Сергея"
    if "charge" in low or "dash" in low:
        return "Рывок Сергея"
    if "melee" in low or "smack" in low:
        return "Ближний удар Сергея"
    if "meteor" in low or "landing" in low:
        return "Приземление Сергея"
    if "poison" in low:
        return "Ядовитое зелье"
    if "dozer" in low:
        return "Дозер"
    if "virus" in low or "ransom" in low:
        return "Вирус-вымогатель"
    if "blackout" in low:
        return "Отключачка от алкоголя"
    if "barrel" in low:
        return "Взрыв бочки"
    if "selfie" in low:
        return "Вспышка селфи"
    return s.replace("_", " ").capitalize()[:34]


def _fmt_time(seconds: float) -> str:
    sec = max(0, int(round(float(seconds))))
    m, s = divmod(sec, 60)
    return f"{m:02d}:{s:02d}"


def _fmt_int(val: float | int) -> str:
    return f"{max(0, int(round(float(val)))):,}".replace(",", " ")


def _rank_for_progress(pct: float) -> tuple[str, tuple[int, int, int]]:
    if pct >= 85.0:
        return "НА ВОЛОСКЕ!", (255, 214, 102)
    if pct >= 60.0:
        return "МОЩНЫЙ БОЙ", (255, 168, 120)
    if pct >= 35.0:
        return "ХОРОШИЙ ТЕМП", (142, 224, 255)
    if pct >= 15.0:
        return "РАЗОГРЕВ", (206, 174, 255)
    return "БЫСТРЫЙ ОТЛЁТ", (255, 124, 148)


def _get_vignette(size: tuple[int, int]) -> pygame.Surface:
    cached = _VIGNETTE_CACHE.get(size)
    if cached is not None:
        return cached
    w, h = max(1, int(size[0])), max(1, int(size[1]))
    if np is not None:
        # Плавная радиальная тёмно-вишнёвая виньетка без резких колец и муара:
        ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        dist = np.sqrt((xs * 0.92) ** 2 + (ys * 1.05) ** 2)
        edge = np.clip((dist - 0.15) / 1.15, 0.0, 1.0) ** 1.45
        rgba = np.empty((h, w, 4), dtype=np.uint8)
        rgba[:, :, 0] = np.clip(12 + edge * 28, 0, 255).astype(np.uint8)
        rgba[:, :, 1] = np.clip(8 + (1.0 - edge) * 6, 0, 255).astype(np.uint8)
        rgba[:, :, 2] = np.clip(22 + edge * 10, 0, 255).astype(np.uint8)
        rgba[:, :, 3] = np.clip(172 + edge * 70, 0, 255).astype(np.uint8)
        vig = pygame.image.frombuffer(np.ascontiguousarray(rgba).tobytes(), (w, h), "RGBA")
    else:
        raw = bytearray(w * h * 4)
        for y in range(h):
            yy = (y / max(1, h - 1) * 2.0 - 1.0) * 1.05
            row = y * w * 4
            for x in range(w):
                xx = (x / max(1, w - 1) * 2.0 - 1.0) * 0.92
                edge = min(1.0, max(0.0, (math.hypot(xx, yy) - 0.15) / 1.15)) ** 1.45
                i = row + x * 4
                raw[i] = int(min(255, max(0, 12 + edge * 28)))
                raw[i + 1] = int(min(255, max(0, 8 + (1.0 - edge) * 6)))
                raw[i + 2] = int(min(255, max(0, 22 + edge * 10)))
                raw[i + 3] = int(min(255, max(0, 172 + edge * 70)))
        vig = pygame.image.frombuffer(bytes(raw), (w, h), "RGBA")
    try:
        vig = vig.convert_alpha()
    except pygame.error:
        pass
    if len(_VIGNETTE_CACHE) >= 8:
        _VIGNETTE_CACHE.clear()
    _VIGNETTE_CACHE[size] = vig
    return vig


def _draw_embers(surf: pygame.Surface, t: float, sw: int, sh: int, alpha_mult: float) -> None:
    if alpha_mult <= 0.05:
        return
    colors = (
        (255, 118, 142),
        (255, 182, 128),
        (255, 228, 150),
        (220, 126, 255),
    )
    for i in range(22):
        seed = (i * 73 + 19) % 100
        speed = 24.0 + (i % 5) * 11.0
        base_x = (seed / 100.0) * sw
        sway = math.sin(t * (0.9 + (i % 4) * 0.3) + i * 1.7) * 26.0
        x = int((base_x + sway) % sw)
        y = int(sh - ((t * speed + i * 57) % (sh + 40)) + 20)
        r = 2 if i % 3 else 3
        col = colors[i % len(colors)]
        pygame.draw.circle(surf, col, (x, y), r)


def _draw_framed_portrait(
    surf: pygame.Surface,
    rect: pygame.Rect,
    battle,
    t: float,
) -> None:
    """Портрет разочарованного Сергея в аккуратной рамке с мягким свечением."""
    draw_round_panel(surf, rect, fill=(18, 11, 26), border=(255, 134, 162), radius=14, width=2, shadow=False)
    inner = rect.inflate(-10, -10)

    a = battle.app.assets
    stem = battle.boss_stem if battle.boss_stem in getattr(a, "sergey_big", {}) else "areyouserious"
    src = getattr(a, "sergey_big", {}).get(stem)
    if src is None:
        src = getattr(a, "sergey", {}).get(battle.boss_stem) or getattr(a, "sergey", {}).get("areyouserious")

    # Мягкое радиальное свечение внутри рамки за портретом (без обрезанных краёв):
    glow = pygame.Surface((inner.w, inner.h), pygame.SRCALPHA)
    pulse = 0.86 + 0.14 * math.sin(t * 2.2)
    gw, gh = inner.w, inner.h
    if np is not None:
        gys = np.linspace(-1.0, 1.0, gh, dtype=np.float32)[:, None]
        gxs = np.linspace(-1.0, 1.0, gw, dtype=np.float32)[None, :]
        gd = np.clip(1.0 - np.sqrt((gxs * 1.15) ** 2 + (gys * 1.05) ** 2), 0.0, 1.0) ** 1.8
        grgba = np.zeros((gh, gw, 4), dtype=np.uint8)
        grgba[:, :, 0] = 212
        grgba[:, :, 1] = 66
        grgba[:, :, 2] = 108
        grgba[:, :, 3] = np.clip(gd * (88.0 * pulse), 0, 255).astype(np.uint8)
        glow = pygame.image.frombuffer(np.ascontiguousarray(grgba).tobytes(), (gw, gh), "RGBA")
        try:
            glow = glow.convert_alpha()
        except pygame.error:
            pass
        surf.blit(glow, inner.topleft)
    # Без NumPy мягкое свечение просто пропускается — портрет и рамка остаются.

    if src is not None:
        iw, ih = src.get_size()
        if iw > 0 and ih > 0:
            # Режим contain (без обрезки лица!), с небольшим отступом:
            scale = min(inner.w / float(iw), inner.h / float(ih))
            tw = max(1, int(round(iw * scale)))
            th = max(1, int(round(ih * scale)))
            scaled = pygame.transform.smoothscale(src, (tw, th))
            dst = scaled.get_rect(center=inner.center)
            surf.blit(scaled, dst)
            # Тонкая кайма вокруг самого фото, если оно непрозрачное (прямоугольное):
            if src.get_masks()[3] == 0:
                pygame.draw.rect(surf, (255, 198, 174), dst, width=1, border_radius=4)

    # Небольшие декоративные уголки рамки:
    c_col = (255, 208, 152)
    ln = 14
    for cx, cy, sx, sy in (
        (rect.x + 5, rect.y + 5, 1, 1),
        (rect.right - 5, rect.y + 5, -1, 1),
        (rect.x + 5, rect.bottom - 5, 1, -1),
        (rect.right - 5, rect.bottom - 5, -1, -1),
    ):
        pygame.draw.line(surf, c_col, (cx, cy), (cx + sx * ln, cy), 2)
        pygame.draw.line(surf, c_col, (cx, cy), (cx, cy + sy * ln), 2)


def _draw_stat_card(
    surf: pygame.Surface,
    rect: pygame.Rect,
    icon_name: str,
    accent: tuple[int, int, int],
    label: str,
    value: str,
    sub: str,
    fm,
) -> None:
    draw_round_panel(surf, rect, fill=(24, 15, 34), border=(92, 58, 96), radius=12, width=1, shadow=False)
    # Тонкая цветная полоска акцента слева:
    bar = pygame.Rect(rect.x + 6, rect.y + 10, 4, rect.h - 20)
    pygame.draw.rect(surf, accent, bar, border_radius=2)

    ic = load_rpg_icon(icon_name, 26)
    ib = pygame.Rect(rect.x + 18, rect.y + 14, 34, 34)
    pygame.draw.rect(surf, (38, 22, 48), ib, border_radius=8)
    pygame.draw.rect(surf, accent, ib, width=1, border_radius=8)
    if ic is not None:
        surf.blit(ic, ic.get_rect(center=ib.center))

    tx = ib.right + 10
    max_tw = max(40, rect.right - tx - 10)
    draw_text(surf, fit_font(fm, label, 11, max_tw), label, (tx, rect.y + 12), (186, 174, 206))
    draw_text(surf, fit_font(fm, value, 20, max_tw, bold=True), value, (tx, rect.y + 28), (255, 244, 248))
    if sub:
        draw_text(surf, fit_font(fm, sub, 11, rect.w - 30), sub, (rect.x + 18, rect.bottom - 20), accent)


def _draw_pill(
    surf: pygame.Surface,
    x: int,
    y: int,
    text: str,
    border_col: tuple[int, int, int],
    fill_col: tuple[int, int, int],
    text_col: tuple[int, int, int],
    fm,
    font_size: int = 12,
    pad_x: int = 12,
    height: int = 26,
    max_w: int = 340,
) -> pygame.Rect:
    f = fit_font(fm, text, font_size, max(30, max_w - pad_x * 2), bold=True)
    tw = f.size(text)[0]
    w = min(max_w, tw + pad_x * 2)
    r = pygame.Rect(x, y, w, height)
    draw_round_panel(surf, r, fill=fill_col, border=border_col, radius=height // 2, width=1, shadow=False)
    draw_text(surf, f, text, r.center, text_col, anchor="center")
    return r


def build_death_snapshot(battle) -> dict:
    """Снимок статистики текущей попытки в момент смерти игрока."""
    boss_max = max(1.0, float(getattr(battle, "boss_max_hp", 1.0) or 1.0))
    boss_hp = max(0.0, float(getattr(battle, "boss_hp", 0.0) or 0.0))
    dmg_dealt = max(0.0, boss_max - boss_hp)
    pct_dealt = max(0.0, min(100.0, (dmg_dealt / boss_max) * 100.0))

    prof = battle.app.profile
    base = getattr(battle, "_run_stats_base", None) or {}

    def delta(key: str) -> int:
        try:
            cur = float(prof.stat(key))
            old = float(base.get(key, 0.0))
            return max(0, int(round(cur - old)))
        except Exception:
            return 0

    # «Лучший прогресс» — рекорд ТОЛЬКО за выбранную сложность (и режим), а не за всё время:
    # на «Прогулке» лёгкая попытка не должна затирать рекорд «Кошмара».
    diff_key = str(battle.app.settings.get("difficulty", "normal"))
    try:
        prev_best = prof.best_progress(battle.mode, diff_key)
        is_new_best = bool(prof.record_best_progress(battle.mode, diff_key, pct_dealt)) and dmg_dealt > 0.0
    except Exception:
        prev_best, is_new_best = 0.0, False
    best_pct = max(prev_best, pct_dealt)

    diff_name = str(DIFFICULTY_LABELS.get(diff_key, DIFFICULTY_LABELS["normal"]))
    mode_name = MODE_LABELS.get(battle.mode, str(battle.mode))
    cause_raw = str(getattr(battle, "_death_cause", "") or "")
    drinks_total = delta("drinks_won") + delta("drinks_lost")

    return {
        "mode_name": mode_name,
        "difficulty_name": diff_name,
        "boss_hp": boss_hp,
        "boss_max_hp": boss_max,
        "boss_phase": max(1, min(3, int(getattr(battle, "boss_phase", 1) or 1))),
        "damage_dealt": dmg_dealt,
        "pct_dealt": pct_dealt,
        "best_pct": best_pct,
        "is_new_best": is_new_best,
        "damage_taken": max(0.0, float(getattr(battle, "damage_taken", 0.0) or 0.0)),
        "battle_time": max(0.0, float(getattr(battle, "battle_time", 0.0) or 0.0)),
        "parry_count": max(0, int(getattr(battle, "parry_count", 0) or 0)),
        "reflect_count": max(0, int(getattr(battle, "reflect_count", 0) or 0)),
        "mana_spent": max(0.0, float(getattr(battle, "mana_spent_total", 0.0) or 0.0)),
        "shots_fired": delta("shots_fired"),
        "melee_swings": delta("melee_swings"),
        "ults": delta("femboy_ults"),
        "potions": delta("potions_collected"),
        "drinks": drinks_total,
        "burgers_dodged": delta("burgers_dodged"),
        # Сдача (выход через южный проём): экран тот же, но бейдж — «СДАЛСЯ»,
        # счётчик смертей не растёт (это не смерть), причина — «Сдался».
        "surrendered": bool(getattr(battle, "_death_surrendered", False)),
        "deaths_total": (int(prof.stat("deaths")) if getattr(battle, "_death_surrendered", False)
                         else max(1, int(prof.stat("deaths")))),
        "cause_label": ("Сдался" if getattr(battle, "_death_surrendered", False)
                        else humanize_death_cause(cause_raw)),
        # Награда красными монетами за эту попытку (считает BattleScene в момент смерти).
        "coin_reward": getattr(battle, "_coin_reward", None),
    }


def draw_disappointed_death_screen(surf: pygame.Surface, battle, elapsed_since_reveal: float) -> None:
    """Отрисовывает обновлённый экран смерти (фаза `disappointed`)."""
    sw, sh = surf.get_size()
    fm = battle.app.fonts
    snap = getattr(battle, "_death_snapshot", None) or build_death_snapshot(battle)
    quote = battle.rng_disappointed_quote()

    # Плавное появление элементов при смене фазы VHS -> экран смерти:
    p = max(0.0, min(1.0, float(elapsed_since_reveal) / 0.36))
    eased = 1.0 - (1.0 - p) ** 3

    # 1. Атмосферная виньетка + плавающие искры-пепелинки:
    vig = _get_vignette((sw, sh))
    surf.blit(vig, (0, 0))
    _draw_embers(surf, battle.time, sw, sh, eased)

    # Небольшой мягкий сдвиг панелей снизу вверх на входе:
    lift = int(round((1.0 - eased) * 18))

    # 2. ВЕРХНЯЯ ШАПКА:
    skull = load_rpg_icon("skull", 34)
    title_txt = "Сергей разочарован..."
    title_f = fm.current(34, bold=True)
    title_w = title_f.size(title_txt)[0]
    row_w = title_w + (46 if skull is not None else 0)
    rx = sw // 2 - row_w // 2
    ty = 18 + lift
    if skull is not None:
        surf.blit(skull, (rx, ty + 4))
        rx += 46
    draw_text(surf, title_f, title_txt, (rx, ty), (255, 152, 178), shadow=True)

    sub_txt = f"{snap['mode_name']}  ·  Сложность: {snap['difficulty_name']}  ·  Фаза {snap['boss_phase']}/3"
    draw_text(surf, fit_font(fm, sub_txt, 14, 780), sub_txt, (sw // 2, ty + 48), (236, 224, 248), anchor="midtop", shadow=True)

    # Декоративная линия под шапкой:
    line_y = 92 + lift
    pygame.draw.line(surf, (108, 56, 86), (58, line_y), (sw - 58, line_y), 2)
    pygame.draw.line(surf, (255, 128, 158), (sw // 2 - 140, line_y), (sw // 2 + 140, line_y), 2)

    # Высота карточек: плашка награды монетами требует двух строк текста
    # (заголовок + «за что дали»), а нижние кнопки опущены ниже карточек.
    # Вместе с расширением карточек на 48 px вниз всё помещается без наложений.
    card_h_total = 492

    # 3. ЛЕВАЯ КАРТОЧКА — Портрет и фирменная цитата Сергея:
    left_card = pygame.Rect(58, 112 + lift, 424, card_h_total)
    draw_round_panel(surf, left_card, fill=(28, 15, 34), border=(216, 98, 134), radius=18, width=2, shadow=True)

    # Верхний бейдж: «ПОРАЖЕНИЕ · СМЕРТЬ №N», а если игрок сдался — просто «СДАЛСЯ»:
    if snap.get("surrendered"):
        death_badge = "СДАЛСЯ"
    else:
        death_badge = f"ПОРАЖЕНИЕ  ·  СМЕРТЬ №{snap['deaths_total']}"
    bf = fit_font(fm, death_badge, 12, left_card.w - 40, bold=True)
    bw = bf.size(death_badge)[0] + 28
    br = pygame.Rect(left_card.centerx - bw // 2, left_card.y + 16, bw, 26)
    draw_round_panel(surf, br, fill=(68, 20, 36), border=(255, 110, 136), radius=13, width=1, shadow=False)
    draw_text(surf, bf, death_badge, br.center, (255, 198, 210), anchor="center")

    # Портрет Сергея в стильной рамке:
    port_rect = pygame.Rect(left_card.x + 28, br.bottom + 14, left_card.w - 56, 264)
    _draw_framed_portrait(surf, port_rect, battle, battle.time)

    # Блок цитаты Сергея (вытянут вместе с карточкой, чтобы низ не пустовал):
    quote_rect = pygame.Rect(left_card.x + 20, port_rect.bottom + 14, left_card.w - 40,
                             left_card.bottom - (port_rect.bottom + 14) - 26)
    draw_round_panel(surf, quote_rect, fill=(20, 12, 28), border=(255, 178, 140), radius=12, width=1, shadow=False)
    q_full = f"«{quote}»"
    qf = fit_font(fm, q_full, 15, quote_rect.w - 24, bold=True)
    q_lines = wrap_text(qf, q_full, quote_rect.w - 24)
    if len(q_lines) > 2:
        qf = fit_font(fm, q_full, 13, quote_rect.w - 24, bold=True)
        q_lines = wrap_text(qf, q_full, quote_rect.w - 24)
    # Рисуем каждую строку цитаты по центру + сохраняем полную строку для проверки в тестах:
    if len(q_lines) == 1:
        draw_text(surf, qf, q_full, (quote_rect.centerx, quote_rect.y + 30), (255, 224, 172), anchor="center")
    else:
        draw_text_lines(
            surf,
            qf,
            q_full,
            (quote_rect.centerx, quote_rect.y + 14),
            quote_rect.w - 24,
            (255, 224, 172),
            max_lines=2,
            line_gap=4,
            anchor="midtop",
        )
    cause_line = f"— причина: {snap['cause_label']}"
    draw_text(
        surf,
        fit_font(fm, cause_line, 11, quote_rect.w - 24),
        cause_line,
        (quote_rect.centerx, quote_rect.bottom - 18),
        (196, 178, 206),
        anchor="center",
    )

    # 4. ПРАВАЯ ПАНЕЛЬ — Итоги попытки и статистика:
    right_card = pygame.Rect(508, 112 + lift, 714, card_h_total)
    draw_round_panel(surf, right_card, fill=(28, 16, 36), border=(164, 96, 146), radius=18, width=2, shadow=True)

    # Заголовок и ранг прогресса:
    draw_text(surf, fm.current(19, bold=True), "ИТОГИ ПОПЫТКИ", (right_card.x + 26, right_card.y + 20), (255, 240, 248))
    rank_txt, rank_col = _rank_for_progress(snap["pct_dealt"])
    rf = fm.current(12, bold=True)
    rw = rf.size(rank_txt)[0] + 24
    rr = pygame.Rect(right_card.right - 26 - rw, right_card.y + 18, rw, 26)
    draw_round_panel(surf, rr, fill=(44, 22, 46), border=rank_col, radius=13, width=1, shadow=False)
    draw_text(surf, rf, rank_txt, rr.center, rank_col, anchor="center")

    # Главный блок — шкала HP Сергея с отметками фаз:
    hp_box = pygame.Rect(right_card.x + 24, right_card.y + 60, right_card.w - 48, 92)
    draw_round_panel(surf, hp_box, fill=(20, 11, 28), border=(106, 62, 108), radius=14, width=1, shadow=False)

    pct_target = float(snap["pct_dealt"])
    bar_anim = 1.0 - (1.0 - max(0.0, min(1.0, float(elapsed_since_reveal) / 0.55))) ** 3
    pct_shown = pct_target * bar_anim

    draw_text(surf, fm.current(12, bold=True), "СНЕСЕНО HP СЕРГЕЯ", (hp_box.x + 18, hp_box.y + 12), (206, 190, 224))
    hp_left_txt = f"Осталось: {_fmt_int(snap['boss_hp'])} / {_fmt_int(snap['boss_max_hp'])} HP"
    draw_text(surf, fit_font(fm, hp_left_txt, 12, 340), hp_left_txt, (hp_box.right - 18, hp_box.y + 12), (255, 190, 202), anchor="topright")

    pct_txt = f"{pct_shown:.1f}%"
    draw_text(surf, fm.current(22, bold=True), pct_txt, (hp_box.x + 18, hp_box.y + 34), rank_col)

    bar_r = pygame.Rect(hp_box.x + 126, hp_box.y + 42, hp_box.w - 144, 24)
    # Фон полосы:
    pygame.draw.rect(surf, (46, 22, 40), bar_r, border_radius=12)
    # Заливка нанесённого урона боссу с мягким полупрозрачным бликом сверху:
    fill_w = int(round(bar_r.w * max(0.0, min(1.0, pct_shown / 100.0))))
    if fill_w > 0:
        fill_r = pygame.Rect(bar_r.x, bar_r.y, max(10, fill_w), bar_r.h)
        pygame.draw.rect(surf, rank_col, fill_r, border_radius=12)
        hl_w = max(4, fill_r.w - 10)
        hl_s = pygame.Surface((hl_w, 7), pygame.SRCALPHA)
        pygame.draw.rect(hl_s, (255, 255, 255, 78), hl_s.get_rect(), border_radius=4)
        surf.blit(hl_s, (fill_r.x + 5, fill_r.y + 3))
    # Маркеры фаз 2 (33% урона) и 3 (66% урона):
    for frac_m, lbl_m in ((1.0 / 3.0, "Ф2"), (2.0 / 3.0, "Ф3")):
        mx = bar_r.x + int(round(bar_r.w * frac_m))
        pygame.draw.line(surf, (255, 240, 250), (mx, bar_r.y - 3), (mx, bar_r.bottom + 3), 2)
        draw_text(surf, fm.current(10, bold=True), lbl_m, (mx, bar_r.bottom + 4), (176, 162, 198), anchor="midtop")
    pygame.draw.rect(surf, (224, 152, 184), bar_r, width=2, border_radius=12)

    # Сетка 3×2 карточек ключевых метрик:
    grid_x = right_card.x + 24
    grid_y = hp_box.bottom + 18
    gap_x, gap_y = 14, 14
    card_w = (right_card.w - 48 - gap_x * 2) // 3
    # Карточки чуть ниже прежних (98), чтобы над нижними бейджами поместилась
    # плашка награды красными монетами за попытку.
    card_h = 76

    shots = snap["shots_fired"]
    ults = snap["ults"]
    drinks = snap["drinks"]
    potions = snap["potions"]
    items = [
        (
            "clock",
            (132, 224, 255),
            "Время боя",
            _fmt_time(snap["battle_time"]),
            f"Фаза смерти: {snap['boss_phase']}/3",
        ),
        (
            "sword_hit",
            (255, 196, 108),
            "Нанесено урона",
            _fmt_int(snap["damage_dealt"]),
            f"{snap['pct_dealt']:.1f}% от HP босса",
        ),
        (
            "heart_delete",
            (255, 118, 142),
            "Получено урона",
            _fmt_int(snap["damage_taken"]),
            f"Смертей всего: {snap['deaths_total']}",
        ),
        (
            "shield",
            (126, 240, 178),
            "Парирования",
            str(snap["parry_count"]),
            f"Отражено снарядов: {snap['reflect_count']}",
        ),
        (
            "script_lightning",
            (188, 158, 255),
            "Выстрелы / Ульты",
            f"{shots} / {ults}",
            f"Ударов мечом: {snap['melee_swings']}",
        ),
        (
            "potion",
            (255, 156, 214),
            "Зелья / Напитки",
            f"{potions} / {drinks}",
            f"Маны потрачено: {_fmt_int(snap['mana_spent'])}",
        ),
    ]
    for idx, (ic_name, acc, lbl, val, sub) in enumerate(items):
        col = idx % 3
        row = idx // 3
        cr = pygame.Rect(grid_x + col * (card_w + gap_x), grid_y + row * (card_h + gap_y), card_w, card_h)
        _draw_stat_card(surf, cr, ic_name, acc, lbl, val, sub, fm)

    # Плашка красных монет за попытку: итог и строка «за что».
    # 70 px — две строки пиксельного шрифта (22+22) с отступами и рамкой;
    # раньше высота была 42 px и строки накладывались друг на друга.
    coin_reward = snap.get("coin_reward") if isinstance(snap, dict) else None
    if isinstance(coin_reward, dict):
        coin_rect = pygame.Rect(grid_x, grid_y + 2 * (card_h + gap_y) + 8,
                                  right_card.w - 48, 70)
        draw_coin_reward_panel(surf, coin_rect, coin_reward, fm, max_lines=1)

    # Нижняя строка бейджей с рекордом и доп. фактами:
    pill_y = right_card.bottom - 48
    px = right_card.x + 24
    best_lbl = (
        f"НОВЫЙ РЕКОРД: {snap['best_pct']:.1f}%!"
        if snap["is_new_best"]
        else f"Лучший прогресс: {snap['best_pct']:.1f}%"
    )
    p_best = _draw_pill(
        surf,
        px,
        pill_y,
        best_lbl,
        (255, 214, 102) if snap["is_new_best"] else (120, 180, 224),
        (56, 40, 18) if snap["is_new_best"] else (24, 34, 52),
        (255, 232, 148) if snap["is_new_best"] else (186, 224, 255),
        fm,
        max_w=270,
    )
    px = p_best.right + 12
    cause_pill_text = ("Сдался: вышел с арены" if snap.get("surrendered")
                       else f"Смерть от: {snap['cause_label']}")
    p_cause = _draw_pill(
        surf,
        px,
        pill_y,
        cause_pill_text,
        (255, 118, 142),
        (52, 20, 32),
        (255, 204, 214),
        fm,
        max_w=max(140, right_card.right - 24 - px),
    )
    if snap["burgers_dodged"] > 0 and right_card.right - 24 - (p_cause.right + 12) >= 130:
        _draw_pill(
            surf,
            p_cause.right + 12,
            pill_y,
            f"Бургеров: {snap['burgers_dodged']}",
            (255, 182, 110),
            (46, 30, 18),
            (255, 220, 174),
            fm,
            max_w=right_card.right - 24 - (p_cause.right + 12),
        )

    # 5. НИЖНИЕ КНОПКИ:
    draw_buttons(surf, battle._death_buttons, battle.app)
