# -*- coding: utf-8 -*-
"""Основная сцена боя «Сергей Боссфайт».

Реализует два режима:
  * `MODE_ANYA`   — босс Сергей + компаньонка Аня (кидает помидоры); музыка боя `fireflies.ogg`,
                    авианалёт самолётами из `kenney_pixel-shmup` под гимн `air_raid_hymn`.
  * `MODE_FAMSUL` — босс Сергей + Фам Суль (снаряды — вращающиеся головы листа `famsul_head`);
                    музыка `demons_shot.ogg` (126 BPM), субтитры EN/RU, дропы из `music_timing.py`,
                    мега-дроп 108.57–123.50 строго БЕЗ субтитров с радужным вихрем эмоций вокруг димаса,
                    финальный дроп после 218.59 с (3:38.59),
                    шот-рулетка (таймер босса или клавиша `B`).

Общие гарантии по ТЗ:
- Арена травяная круглая Ø2560 (`ARENA_RADIUS = 1280`), камера с обзором Ø1280 (`CAMERA_VIEW_RADIUS = 640`).
- Игрок — «димас ботяра» (всегда строчными), 140 HP, 100 маны, пассивный реген маны 3/с,
  ульта фембоя на 16 с (спрайт ~142px против ~46px у Боба — в разы больше и сильнее, розовая аура).
- Босс Сергей: HP и число атак разом зависят от сложности (`DIFFICULTY_PRESETS`), ходит по арене и атакует стикерами Сергея. Лазеры берутся строго из точек глаз
  стикеров `lasers` / `lasers2` через `assets.sergey_eye_positions(stem, img.get_rect(midbottom=...))`.
- 43 уникальных атак кодекса (`profile.discover_attack(id)` при реальном применении).
- Парирование (`parry`, по умолчанию клавиша `R`) отражает снаряды (`reflected=True` — добивание
  отражённым открывает `reflect_kill`) и ближний удар. При промахе ближнего удара Сергея звучит
  `parry-ultrakill` (+20% шанс дополнительно `deko-ono-ne-regaet`), растут статы промахов/парирований.
- Компаньонка стоит рядом с Сергеем, при приближении игрока прячется за его спину (рисуется ПОД/ЗА
  спрайтом Сергея). Удар или клик по ней НЕ наносит ей урона — курсор мгновенно становится «запретом»
  (`tile_0015`, индекс 15 в паке), а Сергей перехватывает удар на себя (звук, эмоции-частицы, реплика защиты).
- 23-й кодекс и шот-рулетка: в режиме Фам Суль рулетка вызывается ТОЛЬКО сама (по авто-таймеру);
  вручную (клавиша/кнопка) её открыть нельзя.
"""
from __future__ import annotations

import colorsys
import os
import json
import math
import random
from collections import OrderedDict
from typing import Optional

import pygame

from game.core.native_text import active_overlay_for

from game.assets.sprite_lib import ensure_srcalpha
from game.core.config import (
    ARENA_RADIUS,
    ARENA_SAFE_RADIUS,
    BLINK_RANGE,
    BLINK_RING_DELAY,
    BOSS_RADIUS,
    CAMERA_VIEW_RADIUS,
    COMPANION_FOLLOW_OFFSET,
    COMPANION_HIDE_DISTANCE,
    COMPANION_SAFE_DISTANCE,
    DIFFICULTY_LABELS,
    ENEMY_DAMAGE_BASE_MULT,
    FEMBOY_DURATION,
    MODE_ANYA,
    MODE_FAMSUL,
    PLAYER_MANA_REGEN,
    PLAYER_MAX_HP,
    PLAYER_MAX_MANA,
    PLAYER_RADIUS,
    PLAYER_SPEED,
    difficulty_preset,
    asset,
)
from game.core.utils import (
    apply_alpha_cached,
    apply_alpha_safe,
    clamp,
    clamp_to_arena,
    draw_bar,
    draw_round_panel,
    draw_text,
    draw_text_lines,
    get_glow_surface,
    get_smooth_scaled,
    point_segment_distance,
    zoom_scaled,
)
from game.core.camera import Camera
from game.core.coin_rewards import award_battle_coin_reward, compute_coin_reward
from game.fx.finisher import FinisherState, MENU_ANIM_DURATION, MENU_ANIM_SLIDE
from game.data import anime_museum as anime_museum_data
from game.data.loadout import (ABILITY_BY_ID, ABILITY_SLOT_ACTIONS,
                               ABILITY_SLOT_COUNT, DIG_MAX_DURATION,
                               derive_stats as derive_loadout_stats,
                               loadout_state)
from game.data.codex_data import ALL_CODEX_IDS, CODEX_MAP, COMMON_CODEX_IDS
from game.data.dialogue_lines import (
    COMPANION_ATTACK_LINES_ANYA,
    COMPANION_ATTACK_LINES_FAMSUL,
    DRINK_LOSE_REACT,
    DRINK_WIN_REACT,
    FEMBOY_REACT_SERGEY,
    HIDE_LINES_ANYA,
    HIDE_LINES_FAMSUL,
    PROTECT_LINES_ANYA,
    PROTECT_LINES_FAMSUL,
    SERGEY_MISS_BANNER,
    SERGEY_TAUNTS_PHASE2,
    SERGEY_TAUNTS_PHASE3,
    TIKTOK_LINES,
    VICTORY_RUNAWAY_ANYA,
    VICTORY_RUNAWAY_FAMSUL,
    VICTORY_FINALE_SCRIPT,
)
from game.audio.music_timing import (
    DEMONS_DURATION,
    FIREFLIES_DURATION,
    SONG_SCRIPT_CUES,
    in_drop,
)
from game.fx.fx_manager import FXManager
from game.fx.spell_visuals import (
    draw_dash_corridor,
    draw_ellipse_reticle,
    draw_energy_beam,
    draw_neuro_orb,
    draw_spark_star,
    draw_split_orb,
    get_flame_sprite,
    get_orb_sprite,
    get_puddle_sprite,
    get_tnt_sprite,
)
from game.game.arena import ArenaWorld, draw_grass_everywhere, prop_zoom_image
from game.game.house import (draw_basement, draw_basin, draw_fence, draw_house,
                             draw_path, draw_shed)
from game.game.death_timing import (
    DISAPPOINTED_AT,
    control_returned,
    phase_at,
    retry_timeline,
    retry_ui_alpha_at,
    retry_ui_glow_at,
    white_alpha_at,
)
from game.game.sergey_voice import (
    VOICE_ALIEN_GAMBIT,
    VOICE_FEMBOY_ABILKA,
    VOICE_HITBOXES,
    VOICE_NEURO_ORBS,
    VOICE_TARAN_SVO,
    VOICE_VORTEX_67,
    SergeyVoiceDirector,
)
from game.game.subtitles import SubtitleRenderer
from game.scenes.roulette_overlay import RouletteOverlay
from game.game.sobriety import BLACKOUT_GRACE, BLACKOUT_SLOW_MULT, mana_surcharge, sobriety
from game.ui.anime_museum import MUSEUM_ACCENT, old_map_icon
from game.ui.modal_anim import ease_out_cubic
from game.ui.speech_bubble import bubble_lines, bubble_size, draw_bubble
from game.ui.coin_reward import draw_coin_reward_panel
from game.ui.widgets import Button, draw_buttons, handle_buttons
from game.video_player import VideoOverlay, TIKTOK_VIDEO_IDS, choose_tiktok_video, load_video_manifest
from game.game.dialogue_system import DialogueController
from game.data.dialogue_lines import DRINK_CHALLENGE_REACT

_GROUND_ELLIPSE_CACHE: OrderedDict[tuple, pygame.Surface] = OrderedDict()
_FIT_FONT_V_CACHE: OrderedDict[tuple, int] = OrderedDict()
_ABILITY_ICON_CACHE: dict[tuple[int, int], pygame.Surface] = {}


def _ability_icon(tile_id: int, size: int) -> pygame.Surface | None:
    """Пиксельная иконка способности из kenney 1-bit (кэш по номеру тайла и размеру)."""
    key = (int(tile_id), int(size))
    im = _ABILITY_ICON_CACHE.get(key)
    if im is not None:
        return im
    try:
        from game.map_editor import load_tile_icons
        tiles = load_tile_icons()
        if 0 <= key[0] < len(tiles):
            im = pygame.transform.scale(tiles[key[0]], (size, size))
            _ABILITY_ICON_CACHE[key] = im
            return im
    except (ImportError, OSError, pygame.error, ValueError):
        pass
    return None


def _draw_pixel_cd_bar(surf: pygame.Surface, rect: pygame.Rect, frac: float,
                       color: tuple[int, int, int]) -> None:
    """Пиксельный сегментированный прогрессбар перезарядки (тёмная дорожка + блоки)."""
    pygame.draw.rect(surf, (12, 16, 30), rect)
    seg, gap = 4, 2
    count = max(1, (rect.w + gap) // (seg + gap))
    filled = int(round(clamp(frac, 0.0, 1.0) * count))
    for i in range(filled):
        x = rect.x + i * (seg + gap)
        pygame.draw.rect(surf, color, (x, rect.y + 1, min(seg, rect.right - x), rect.h - 2))


# Мягкие тени кругов на земле — рисуем плоскими эллипсами (псевдо-3D вид сверху):
def draw_ground_ellipse(surf: pygame.Surface, sx: int, sy: int, rx: int, ry: int, col, border=None, bw: int = 2) -> None:
    rx_i = int(rx)
    ry_i = int(ry)
    col_k = tuple(col) if isinstance(col, (tuple, list)) else tuple(pygame.Color(col))
    border_k = None if border is None else (tuple(border) if isinstance(border, (tuple, list)) else tuple(pygame.Color(border)))
    bw_i = int(bw) if border_k is not None else 0
    key = (rx_i, ry_i, col_k, border_k, bw_i)
    tmp = _GROUND_ELLIPSE_CACHE.get(key)
    if tmp is None:
        tmp = pygame.Surface((max(4, rx_i * 2 + 8), max(4, ry_i * 2 + 8)), pygame.SRCALPHA)
        pygame.draw.ellipse(tmp, col_k, (4, 4, max(2, rx_i * 2), max(2, ry_i * 2)))
        if border_k is not None:
            pygame.draw.ellipse(tmp, border_k, (4, 4, max(2, rx_i * 2), max(2, ry_i * 2)), width=bw_i)
        if len(_GROUND_ELLIPSE_CACHE) >= 512:
            _GROUND_ELLIPSE_CACHE.popitem(last=False)
        _GROUND_ELLIPSE_CACHE[key] = tmp
    else:
        _GROUND_ELLIPSE_CACHE.move_to_end(key)
    surf.blit(tmp, (int(sx - tmp.get_width() // 2), int(sy - tmp.get_height() // 2)))


def draw_mini_flag(surf: pygame.Surface, rect: pygame.Rect) -> None:
    """Настоящий флаг Израиля в миниатюре: белое полотнище, две синие полосы
    с отступами и звезда Давида (ДВА треугольника — раньше тут был просто «плюс»!)."""
    x, y, w, h = rect
    blue = (27, 94, 190)
    pygame.draw.rect(surf, (250, 252, 255), (x, y, w, h), border_radius=2)
    stripe_h = max(2, int(round(h * 0.145)))
    inset = max(2, int(round(h * 0.135)))
    pygame.draw.rect(surf, blue, (x, y + inset, w, stripe_h))
    pygame.draw.rect(surf, blue, (x, y + h - inset - stripe_h, w, stripe_h))
    cx, cy = x + w / 2.0, y + h / 2.0
    r_out = max(3.0, h * 0.24)
    for rot in (-90.0, 90.0):
        pts = [(cx + r_out * math.cos(math.radians(rot + 120.0 * k)),
                cy + r_out * math.sin(math.radians(rot + 120.0 * k))) for k in range(3)]
        pygame.draw.lines(surf, blue, True, pts, 1)
    pygame.draw.rect(surf, (120, 140, 170), (x, y, w, h), width=1, border_radius=2)



def fit_font_v(fm, text, size, max_w, bold=False):
    fid = fm.settings.get("font_id", "pixeloid") if getattr(fm, "settings", None) is not None else "pixeloid"
    bsize = int(size)
    key = (fid, text, bsize, int(max_w), bool(bold))
    cached = _FIT_FONT_V_CACHE.get(key)
    if cached is not None:
        _FIT_FONT_V_CACHE.move_to_end(key)
        return fm.current(cached, bold=bold)
    cur = bsize
    f = fm.current(cur, bold=bold)
    while cur > 11 and f.size(text)[0] > max_w:
        cur -= 1
        f = fm.current(cur, bold=bold)
    if len(_FIT_FONT_V_CACHE) >= 2048:
        _FIT_FONT_V_CACHE.popitem(last=False)
    _FIT_FONT_V_CACHE[key] = cur
    return f


# Фирменные дословные фразы Сергея из чата и игровых диалогов, которыми он комментирует падение игрока:
DISAPPOINTED_QUOTES: tuple[str, ...] = (
    "А ты лох пузатый",
    "окакъ",
    "Попался, пузатый!",
    "Лох! Ахахах, Сергей — 1, димас ботяра — 0.",
    "Вот тебе от короля нейронки... нет, стоп, я не он!",
    "Чо за хуйня ебаня",
)


def format_clock_battle(sec):
    s = max(0, int(sec))
    return f"{s // 60}:{s % 60:02d}"


# Мем «я очень устал, босс» (assets/memes/ia-ochen-ustal-boss_dTX7QDU.mp3 -> готовый .ogg).
# Выпадает ПОСЛЕ VHS (в фазе разочарованного Сергея) со 2-й попытки текущего захода
# из меню и максимум один раз за заход — счётчики живут в `app.session`.
USTAL_MEME_STEM = "ia-ochen-ustal-boss_dTX7QDU"
USTAL_MEME_CHANCE = 0.30

REFLECT_MIN_AGE = 0.5
MAX_REFLECTIONS_PER_ACTION = 8


# Атаки, идущие разом, не должны мешать друг другу. Эти бьют лучами из глаз Сергея:
EYE_BEAM_ATTACKS = ("eye_lasers", "laser_sweep", "triple_charge")
BEAM_ATTACKS = EYE_BEAM_ATTACKS + ("nerd_beam",)
# эти двигают его самого:
MOVING_ATTACKS = frozenset({"melee_smack", "charge_dash", "boss_landing", "companion_intercept"})
# а у этих предупреждение привязано к месту, где он стоит:
ANCHORED_ATTACKS = frozenset(BEAM_ATTACKS) | {"selfie_flash", "turn_right_wave"}
# Пауза между стартами двух атак, чтобы предупреждения читались по очереди.
ATTACK_GAP = 0.5
# Ближний бой Сергея поверх лимита: подошёл вплотную — он замахивается ладошкой
# даже при занятом слоте/идущей атаке, но только после честного замаха (windup),
# чтобы из красного сектора можно было уйти. Кулдаун — против спама в упор.
MELEE_PROXIMITY_RANGE = 205.0
MELEE_PROXIMITY_COOLDOWN = 2.4

# Пробки после рикошета подруливают к игроку: доворот не больше `CORK_MAX_TURN` радиан,
# промах вбок — до `CORK_AIM_SPREAD` радиусов попадания (иногда мимо, но рядом). Если край
# арены ближе `CORK_AIM_MIN_DIST` к игроку, отскок обычный: увернуться всё равно не успеть.
CORK_MAX_TURN = 1.6
CORK_AIM_SPREAD = 2.2
CORK_AIM_MIN_DIST = 220.0

# Влад: пока он орёт в войс, из его стикера в Сергея летят красные звуковые волны, а урон
# снимается равномерно всё время оглушения, а не одним ударом.
VLAD_STUN = 5.0
VLAD_CHARGE_MULT = 0.5  # бонусный заряд от зелья Влада действует в 2 раза слабее (×0.5 к стану и урону)
# «Дозер»: редчайшая атака (ролл в _cast_next_attack, максимум DOZER_MAX_PER_BATTLE за бой).
DOZER_CHANCE = 0.05               # шанс подменить очередную атаку Дозером
DOZER_MAX_PER_BATTLE = 2          # верхняя граница случайного лимита (1 или 2) на круг песни
DOZER_MIN_INTERVAL = 30.0         # минимальный интервал между Дозерами (не сбрасывается при повторе песни!)
# Шахматы: редкая атака, как Дозер (тот же шанс броска), но не больше CHESS_MAX_PER_LOOP на круг песни.
CHESS_CHANCE = DOZER_CHANCE
CHESS_MAX_PER_LOOP = 2
# «Электрический стул»: ливень с молниями. Шанс и лимит — те же, что у Дозера.
CHAIR_CHANCE = DOZER_CHANCE
CHAIR_MAX_PER_LOOP = DOZER_MAX_PER_BATTLE
CHAIR_DURATION = 10.0
CHAIR_STRIKE_EVERY = 0.15         # каждые столько секунд на траве появляется новая метка
CHAIR_WARN = 0.8                  # от метки до удара молнии
CHAIR_BOLT_LIFE = 0.24            # сколько видна сама молния
CHAIR_RADIUS = 72.0
CHAIR_DAMAGE = 18.0
# «Снег летом»: белые метки, секунда подготовки под зацикленный stun, залп снегом.
SNOW_PREP = 1.0
SNOW_FLIGHT = 0.3                 # полёт снежков до меток
SNOW_DURATION = 5.0
SNOW_PUDDLES = 9
SNOW_RADIUS = 98.0
SNOW_DPS = 5.0
SNOW_SLOW_MULT = 0.5
DOZER_EYES_AT = 1.5               # через сколько секунд после появления Дозер открывает глаза
DOZER_OPEN_DUR = 1.0              # открытая фаза: всё это время нельзя двигаться/колдовать
DOZER_DEATH_DELAY = 0.6           # приговор за движение срабатывает через 0.6 с — осознать ошибку
DOZER_SWAY_PERIOD = 0.25          # каждые 0.25 с наклон меняется на новый случайный
DOZER_ROT_STEP = 5                # заранее подготовленные наклоны: -25..25 с шагом 5
DOZER_ROT_ANGLES = tuple(range(-25, 26, DOZER_ROT_STEP))
# Вирус-вымогатель: редчайшая атака (ролл 1% с каста в `_cast_next_attack`, не раньше
# VIRUS_MIN_TIME секунд боя, максимум 1 раз за бой).
# Сергей «шифрует файлы» игрока: за VIRUS_TIME секунд нужно набрать VIRUS_GOAL золота
# монетами с арены (обычная монетка +2, гора монет +5; монет на карте с запасом),
# пока Сергей продолжает атаковать. Успел — 100 урона и стан Сергею + окно «СПАСИБО»;
# не успел — файлы удалены и СМЕРТЬ игрока от вируса.
VIRUS_CHANCE = 0.01             # шанс подменить очередную атаку вирусом (в 5 раз реже Дозера)
VIRUS_MIN_TIME = 60.0           # вирус не приходит в первую минуту боя
VIRUS_MAX_PER_BATTLE = 1
VIRUS_CAST_DURATION = 1.6       # сколько Сергей «кастует» вирус (perf атаки)
VIRUS_TIME = 30.0               # секунд на сбор золота
VIRUS_GOAL = 25                 # сколько золота (очков) нужно набрать за вирус
VIRUS_SINGLE_VALUE = 2          # обычная монетка
VIRUS_PILE_VALUE = 5            # гора монет (куча) целиком, одним подбором
VIRUS_SINGLES = 36              # одиночных монет на карте
VIRUS_PILES = 12                # гор монет на карте
VIRUS_COIN_RADIUS = 44.0        # радиус подбора одиночной монеты (в фембой-форме +18)
VIRUS_BOSS_DAMAGE = 100.0

# Редкие зелья из ящиков (падают с шансом RARE_POTION_DROP_CHANCE, равновероятно):
RARE_POTIONS = ("poison", "rainbow", "speed", "vlad", "teleport")
RARE_POTION_DROP_CHANCE = 0.20
POISON_TOTAL_DMG = 30.0
POISON_TICK_SEC = 0.5
POISON_TICK_DMG = 5.0
RAINBOW_TICK_SEC = 0.5
RAINBOW_TICKS = 6
RAINBOW_HP_MIN = 30
RAINBOW_HP_MAX = 50
SPEED_POTION_MULT = 1.45
SPEED_POTION_DURATION = 8.0
TELEPORT_NO_CD_DURATION = 10.0
VIRUS_BOSS_STUN = 3.0
VIRUS_THANKS_DURATION = 2.0     # окно «СПАСИБО» после успеха
VIRUS_FAIL_DURATION = 1.2       # окно «ВРЕМЯ ВЫШЛО!» после провала, потом смерть
# Пьяный призрачный след (при трезвости <= 40): копии игрока остаются позади при движении.
GHOST_TRAIL_LIFE = 1.0             # секунд живёт каждая копия-призрак
GHOST_TRAIL_SPAWN = 0.08           # интервал появления копий при движении (плотность ленты)
GHOST_TRAIL_MAX = 14               # максимум копий в трейле одновременно
GHOST_TRAIL_ALPHA = 150            # пиковая альфа свежей копии (дальше — линейный фейд в 0)
VLAD_DAMAGE = 240.0
VLAD_WAVE_SPEED = 560.0      # px/с
VLAD_WAVE_GAP = 62.0         # px между гребнями

# Вихрь «67»: предупреждение, потом активная воронка и взрыв всех, кто остался в круге.
# Тянет сильнее, чем игрок бегает (270): выйти можно только рывком и блинком вместе.
VORTEX_WARN = 1.0
VORTEX_ACTIVE = 2.8
VORTEX_RADIUS = 340.0
VORTEX_PULL_EDGE = 290.0     # тяга у края круга, px/с
VORTEX_PULL_CORE = 360.0     # и у самого центра
VORTEX_PULL_RAMP = 0.35      # за столько секунд воронка набирает силу
VORTEX_OUTER = 140.0         # сразу за кругом тяга слабая и гаснет
VORTEX_OUTER_PULL = 150.0

# Эти атаки разом расставляют всё на поле и дальше идут сами. Пока расставленное летит
# и взрывается, атака занимает своё место так же, как и обычная (секунды).
FIELD_ATTACK_SECONDS = {
    "burgers_rain": 2.4, "lemon_puddles": 1.2, "sky_bombs_frag": 1.8, "cluster_bombs": 2.2,
    "phosphor_carpet": 2.0, "air_raid_hymn": 4.0, "rocket_warning": 2.6, "tnt_chain": 2.4,
    "gas_cloud": 2.0, "gas_trail": 2.2, "telegram_cards": 2.0, "vortex_67": VORTEX_WARN + VORTEX_ACTIVE,
}


def attacks_clash(a: str, b: str) -> bool:
    """Нельзя ли двум атакам идти одновременно."""
    if a == b:
        return True
    if a in MOVING_ATTACKS:
        return b in MOVING_ATTACKS or b in ANCHORED_ATTACKS
    if b in MOVING_ATTACKS:
        return a in ANCHORED_ATTACKS
    return a in BEAM_ATTACKS and b in BEAM_ATTACKS

def _snapshot_native(surf: pygame.Surface):
    ov = active_overlay_for(surf)
    if ov is None or ov.surf is None:
        return None
    return (ov.surf.copy(), bool(ov.used))


def _restore_native_snapshot(surf: pygame.Surface, snap) -> None:
    ov = active_overlay_for(surf)
    if ov is None or ov.surf is None or snap is None or ov.surf.get_size() != snap[0].get_size():
        return
    ov.surf.fill((0, 0, 0, 0))
    ov.surf.blit(snap[0], (0, 0), special_flags=pygame.BLEND_RGBA_ADD)  # точная копия нативного текста
    ov.used = snap[1]


class BattleScene:
    cursor_mode = "battle"

    def __init__(
        self,
        app,
        mode: str = MODE_ANYA,
        start_song_offset: float = 0.0,
        intro_info: Optional[dict] = None,
        auto_music: bool = True,
    ) -> None:
        self.app = app
        self.mode = mode if mode in (MODE_ANYA, MODE_FAMSUL) else MODE_ANYA
        self.start_song_offset = float(start_song_offset)
        self.intro_info = dict(intro_info or {})
        self.intro_polite = bool(self.intro_info.get("choice_index") == 2)
        self.auto_music = auto_music

        self.rng = random.Random()
        # Голосовые фразы Сергея (assets/sergey/*.mp3 -> офлайн .ogg): отдельный RNG,
        # чтобы их броски (20% смерть / 10% «ботиночок» / 30% аура) не двигали общий
        # генератор сцены и шанс-мемы на `_meme_rng`. Директор здесь же бросает
        # 10% «помечен ли этот бой» на «ботиночную» фразу за суммарные 40 урона.
        self._sergey_voice_rng = random.Random()
        self._sergey_voices = SergeyVoiceDirector(self._sergey_voice_rng)
        self.time = 0.0                 # общее время жизни сцены (для анимаций и мерцаний UI)
        self.battle_time = 0.0          # ЧАСЫ БОЯ — замораживаются в паузе, шот-рулетке, ТикТоке и смерти!
        self.boss_clock = 0.0           # ЧАСЫ БОССА — синхронны с battle_time (отдельное поле для ясности тестов)

        # --- Игрок: димас ботяра ---
        self.player_pos = pygame.Vector2(0.0, 175.0)
        self.cheat_god = False
        self.cheat_noclip = False
        self.cheat_speed = 1.0
        self.cheat_player_dmg_mult = 1.0
        self.cheat_damage_taken_mult = 1.0
        self.cheat_boss_dmg_mult = 1.0
        self.cheat_proj_speed_mult = 1.0
        self.cheat_infinite_mana = False
        self.cheats_used = False
        if getattr(app, "achievements", None) is not None:
            app.achievements.unlock_battle_lock()
        # Снаряжение из гардероба (game/data/loadout.py): купленные улучшения
        # и расставленные способности. На свежем профиле это стартовые
        # способности в родных слотах и ноль улучшений — бой как раньше.
        self.loadout = loadout_state(getattr(app, "profile", None))
        self._loadout_stats = derive_loadout_stats(self.loadout)
        self.player_hp = float(PLAYER_MAX_HP) + float(self._loadout_stats["max_hp_bonus"])
        self.max_player_hp = self.player_hp
        self.max_player_mana = float(PLAYER_MAX_MANA) + float(self._loadout_stats.get("max_mana_bonus", 0.0))
        self.player_mana = self.max_player_mana
        self._phoenix_used = False   # «Перо феникса»: воскрешение раз за попытку
        self._regen_hp_acc = 0.0     # «Тёплое сердце»: накопленная регенерация HP
        self._shield_heal_acc = 0.0  # «Лечение от щита»: накопленное +HP/с под щитом
        self._last_stand_timer = 0.0    # «Предсмертный рывок»: ×2 урона после спасения
        self._last_stand_used = False
        # «Двойной рывок»: независимые таймеры перезарядки каждого заряда (0 = готов).
        self._dash_charge_timers: list[float] = []
        # «Блинк-возврат»: точка старта и окно возврата (2 с).
        self._blink_return_pos: pygame.Vector2 | None = None
        self._blink_return_timer = 0.0
        # Блок 2: «Секундная пауза» и «Машина времени» (без новых слотов/клавиш).
        self._time_stop_timer = 0.0
        self._time_stop_cd = 0.0
        self._time_machine_cd = 0.0
        self._time_snapshots: list[tuple[float, pygame.Vector2, float]] = [
            (0.0, self.player_pos.copy(), self.player_hp)]
        # «Подкоп Алексея Навального» (способность с базой «dig»):
        self.dig_cd = 0.0            # перезарядка подкопа (50 с)
        self._dig_enter_t = 0.0      # сколько ещё секунд «зарываемся» (корень 1.5 с)
        self.dig_timer = 0.0         # сколько ещё секунд сидим в яме (до 15 с)
        self._dig_hp_acc = 0.0       # накопитель +HP/с в яме
        self._dig_pass_acc = 0.0     # накопитель урона «сквозь Сергея» для цифры урона
        self.player_drunk = 0.0
        self._blackout_t: float | None = None   # отключачка: осталось секунд при трезвости 0 (None — не активна)
        self._drunk_velocity = pygame.Vector2()
        self._ghost_trail = []
        self._ghost_timer = 0.0
        self.famsul_drunk = 0.0                     # в режиме Фам Суль сохраняется часть хмеля между раундами
        self.player_dir = "up"
        self.player_moving = False
        self.ejected = False
        self.eject_t = 0.0
        self.eject_spin = 0.0
        self.eject_vel = pygame.Vector2(0.0, 0.0)
        self._eject_pos = pygame.Vector2(self.player_pos)
        self.mana_spent_total = 0.0
        self.damage_taken = 0.0
        # Урон Сергею за ТЕКУЩУЮ попытку (для карточки победы): только фактически
        # снятые HP (без оверкилла последнего удара), сброс — при респавне.
        # Накопительная статистика профиля `damage_dealt` сюда не примешивается.
        self.damage_dealt = 0.0
        self._aura_achievement_done = False   # ачивка «Ощутил ауру» уже проверена в этом бою

        self.shot_cd = 0.0
        self.slash_cd = 0.0
        self.parry_cd = 0.0
        self.parry_timer = 0.0
        self._parry_reflections_left = 0
        self.parry_flash = 0.0
        self.parry_count = 0
        self.reflect_count = 0
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self.dash_dir = pygame.Vector2(0, -1)
        self.blink_cd = 0.0
        self._blink_hold: float | None = None   # сколько держат кнопку блинка (None — не держат)
        self.shield_timer = 0.0
        self.shield_hp = 0.0
        self.invuln_timer = 0.0
        self.hurt_flash = 0.0
        self.blind_flash = 0.0                      # вспышка после селфи Сергея
        self._beam_tick_t = 0.0                     # накопитель честного DPS лазеров (тики раз в 0.25 с, а не каждый кадр!)
        self._beam_last_hit_t = -99.0               # защита от дребезга/спама при мгновенном первом тике веерного луча
        self._boss_z = 0.0                          # высота прыжки Сергея (приземление), рисуется только визуально
        self._stun_nod_t = 0.0                      # таймер кивков головой в стане
        self._drop_groove_last = 0.0              # бит песни, на который попал последний "грув дропа"
        self._groove_notes: list[dict] = []         # летящие нотки-иконки из rpgiab (music.png), красятся в палитру дропа
        self._groove_ring_t0 = -10.0                # момент последнего бита (раскрывающееся кольцо на земле)

        self.femboy_timer = 0.0
        self.femboy_time_left_total = 0.0
        self.ult_cd = 0.0
        self.femboy_aura_phase = 0.0

        # --- Босс Сергей ---
        self.boss_pos = pygame.Vector2(150.0, -5.0)
        # Сложность фиксируем в момент старта боя: награда монетами считается
        # по ней, даже если игрок позже крутит настройки в консоли.
        self.battle_difficulty = str(app.settings.get("difficulty", "normal"))
        self.boss_max_hp = float(difficulty_preset(self.battle_difficulty)["boss_hp"])
        self.boss_hp = self.boss_max_hp
        self.boss_stem = "areyouserious"            # один из чистых 11 стикеров SERGEY_BODY_STICKERS
        self.boss_idle_stems = ["areyouserious", "nerd", "ohhiunderstanditnow", "shocked", "tryingnottolaugh", "areyouserious"]
        self.boss_stun = 0.0
        self._stun_source = ""   # чем оглушён Сергей: «алкоголь» / «Влад» / «парирование» (подпись в HUD)
        self._death_cause = ""   # источник смертельного удара (для VHS-экрана смерти: «dozer»)
        self._chair_count = 0    # сколько раз «Электрический стул» уже был за текущий круг песни
        self._snow_tick_t = 0.0  # накопленное время в снегу (урон — раз в секунду)
        self._snow_prep_sound = None  # (канал, звук) зацикленного stun на подготовке снега
        self._dozer_count = 0    # сколько раз Дозер уже приходил за текущий круг песни
        self._dozer_limit = int(self.rng.choice((1, 2)))  # случайный лимит Дозера на круг песни (1 или 2)
        self._dozer_cooldown_left = 0.0  # скрытый интервал 30 с между Дозерами (переживает повтор песни!)
        self._post_tiktok_grace = 0.0    # короткая защита ввода после закрытия ТикТока
        self._wait_attack_release = False
        self._virus_count = 0    # сколько раз вирус-вымогатель уже приходил за текущий круг песни (максимум 1)
        self._song_loop_idx = 0
        self._song_loop_prev_raw: float | None = None
        self._virus: dict | None = None   # {"t_left", "collected", "phase", "phase_t"} или None
        self._virus_coins: list[dict] = []  # монеты: {"x", "y", "t", "pile", "value", "r"}
        self.boss_attack_cd = 2.6
        # Сюжет: день 1 — слабый melee-only Сергей; день 2 — скриптованная смерть
        # (настоящий бой: параметры nightmare, 8 атак разом, реген, без читов/сдачи).
        self.story_day = 1
        self.scripted_death = False
        self.boss_regen_per_sec = 0.0
        self._field_attacks: list[dict] = []   # расставленные на поле атаки: {"id", "left"}
        self._vortex_blast_t = -10.0           # `time` последнего взрыва вихря по игроку
        self.boss_phase = 1
        self.boss_target_sticker_t = 0.0
        self.perfs: list[dict] = []                 # идущие сейчас атаки-представления Сергея
        self.last_attacks: list[str] = []           # последние 4 атаки — не повторять подряд
        self.perf_cooldowns: dict[str, float] = {}  # у каждой атаки свой короткий кулдаун, чтобы все 23 выпадали в бою
        self._melee_proximity_cd = 0.0  # кулдаун ближнего удара «в упор» поверх лимита атак
        self.miss_banners_cd = 0.0

        # --- Компаньонка (Аня или Фам Суль — у них обеих НЕТ HP урона, она всегда невредима!) ---
        self.companion_name = "Аня" if self.mode == MODE_ANYA else "Фам Суль"
        self.companion_pos = pygame.Vector2(55.0, -2.0)
        self.companion_hp = 100.0                   # Постоянное поле — никогда не уменьшается (она не получает урона!)
        self.companion_max_hp = 100.0
        self.companion_hiding = False
        self.anya_rush: dict | None = None
        self.comp_side_sign = -1.0
        self.comp_attack_cd = 5.5
        self.comp_hide_say_cd = 0.0
        self.comp_emote_cd = 3.0
        self.comp_intercept_cd = 0.0
        self.comp_total_intercepts_here = 0
        self.roulette_streak = 0
        self.famsul_overflow_count = 0

        # --- Сущности поля боя ---
        self.projectiles: list[dict] = []
        self.hazards: list[dict] = []
        self.planes: list[dict] = []
        self.pickups: list[dict] = []
        # «Суперсекретный музей аниме девочек»: карта старого музея, которая с шансом
        # 10% выпадает из кармана оглушённого Сергея (`_maybe_drop_anime_map`).
        self.anime_maps: list[dict] = []    # лежащие на земле карты: {x, y, t}
        self.anime_map_carried = False      # карта подобрана — сработает в конце боя
        self._anime_unlock_done = False     # разблокировка уже сработала в этой попытке
        self._anime_last_unlock = ""        # какую картинку открыла последняя карта
        self.afterimages: list[tuple[pygame.Surface, float, float, float]] = []
        self.bubbles: dict[str, dict] = {}          # speaker_name -> {text, life, max_life, emotes}
        self.emote_pick_cd = 0.0

        # Мир и системы эффектов
        shared_gc = getattr(app, "_shared_ground_cache", None)
        self.arena = ArenaWorld(app.assets, ground_cache=shared_gc)
        self._grass_tile_cache: dict = {}   # бесшовная трава за пределами круга арены (#2)
        app._shared_ground_cache = self.arena.ground_cache
        self.camera = Camera(view_radius=CAMERA_VIEW_RADIUS)
        self.camera.center.update(self.player_pos.x + 24.0, self.player_pos.y - 100.0)
        self.fx = FXManager(app.settings)
        self.emote_sys = app.emote_sys
        self.subtitles = SubtitleRenderer(app.fonts, app.settings) if self.mode == MODE_FAMSUL else None

        # Лазеры и звуковые сигналы:
        self._laser_zones: list[dict] = []  # заполняется каждый кадр для отрисовки и тестов {x1,y1,x2,y2,eyes:..., active:bool}
        self._air_raid_running = False
        self._vlad_banner_t = 0.0
        self._vlad_cd = 0.0
        self._vlad_extra_charges = 0
        self._vlad_active_t = 0.0
        self._vlad_right_active_t = 0.0
        self._vlad_right_blast_t = 0.0
        self._vlad_right_blast_dur = VLAD_STUN
        self._last_vlad_right_rect: pygame.Rect | None = None
        # Эффекты редких зелий из ящиков:
        self._poison_dmg_left = 0.0
        self._poison_tick_t = 0.0
        self._rainbow_hp_left = 0.0
        self._rainbow_mana_left = 0.0
        self._rainbow_ticks_left = 0
        self._rainbow_tick_t = 0.0
        self._speed_potion_timer = 0.0
        self._blink_no_cd_timer = 0.0
        self._vlad_blast_t = 0.0      # пока > 0, Влад орёт: волны летят в Сергея
        self._vlad_dmg_left = 0.0
        self._vlad_dps = VLAD_DAMAGE / VLAD_STUN
        self._vlad_dmg_shown = 0.0    # накоплено для всплывающей цифры урона
        self.vlad_called = False
        # Приглашение больше не запускает автоматический приход.
        app.session.vlad_ready_for_battle = False

        # Субтитры/дропы/финал:
        self._was_in_drop = False
        self.drop_finale_done = False
        self.drop_vortex_timer = 0.0
        self.drop_rainbow_ring_t = 0.0
        # Скриптовые атаки по таймингу DEMON'S SHOT (только Фам Суль): позиция песни прошлого кадра.
        self._song_script_prev: float | None = None
        self._song_script_fired: set[tuple[int, float]] = set()
        self._song_script_loop_seen: int = 0

        # ТикТок-вторжения и шот-рулетка:
        self.tiktok_enabled = True  # прежняя настройка выключения больше не применяется
        self.tiktok_timer = self.rng.uniform(38.0, 52.0)
        self.tiktok_shown_this_round = False   # лимит: максимум ОДИН ТикТок за раунд (попытку)
        self.tiktok = None
        self.roulette = None
        self.roulette_key_cd = 0.0
        self.roulette_auto_timer = 32.0  # Первая шот-рулетка Фам Суль приходит ~через 32 с боя!
        # Карты трюка «Проверка» копятся внутри ОДНОГО боя; при смерти сгорают (см. _enter_death/_respawn_fight_state).
        self.check_trick_cards = 0
        self._music_paused_by_world = False
        self._music_started_once = False

        # Статистика пивного списка фраз:
        self._taunt_cd = 14.0
        self._prev_shield_hp = 0.0

        # Состояния сцены: 'fight' | 'dead' | 'retry' | 'victory'
        self.state = "fight"
        self.paused = False
        self._pause_anim_t = 0.0
        self._pause_anim_dur = 0.24
        self.death_t = 0.0
        self.death_variant = 0
        self.disapp_key = "disapp_mimimi"
        # Подтверждение сдачи: игрок вышел в зону сдачи (южный проём) — сначала
        # спрашиваем «Вы уверены, что хотите сдаться?», а не выкидываем из боя сразу.
        self.surrender_ask = False
        self._surrender_buttons: list[Button] = []
        self._surrender_panel: Optional[pygame.Rect] = None
        self._surrender_veil: Optional[pygame.Surface] = None
        self._zone_hint_t = 0.0             # плавное появление красного хитбокса зоны сдачи (0..1)
        self._zone_hint_surfs: dict[tuple[int, int, int], pygame.Surface] = {}
        self._death_surrendered = False     # текущий экран смерти — «СДАЛСЯ», а не «ПОРАЖЕНИЕ»
        self._death_quote: Optional[str] = None
        self._sergey_death_spec = None      # выпавшая фраза Сергея после смерти (20%), если была
        self._death_snapshot: Optional[dict] = None
        self._coin_reward: Optional[dict] = None  # награда текущей попытки (считается один раз на смерть/победу)
        self._run_stats_base: dict[str, float] = self._snapshot_run_stats_base()
        self._vhs_started = False
        self._disapp_started = False
        self._death_hush = False
        self._ustal_meme_ch = None          # канал мема «я очень устал, босс» (если выпал)
        self._meme_rng = random.Random()    # броски «шансовых» мемов — отдельно от `self.rng`
        self.retry_tl: Optional[dict] = None
        self.retry_t = 0.0
        self.retry_rezero_started = False
        self.retry_saliut_started = False
        self._pending_saliut = None
        self.retry_music_started = False
        self.retry_respawned = False
        self.victory_t = 0.0
        self._enter_victory_done = False
        # Эффект добивания Сергея после победы (см. game/fx/finisher.py).
        # `finisher_song_choice` можно задать заранее (None = случайная из двух песен).
        self.finisher: Optional[FinisherState] = None
        self.finisher_song_choice: Optional[str] = None
        self._victory_menu_visible = False

        # Кэши для быстрого рендера пиксельных снарядов и вращающихся голов:
        self._bullet_surf_cache: dict[tuple[int, int], pygame.Surface] = {}
        self._ship_rot_cache: dict[tuple[int, int], pygame.Surface] = {}
        self._cork_rot_cache: dict[tuple[bool, int], pygame.Surface] = {}
        self._head_spin_surf: list[pygame.Surface] = []
        hb = app.assets.famsul_head_base
        for k in range(24):
            # Fallback без головы обязан быть SRCALPHA (иначе — чёрный квадрат 24×24):
            self._head_spin_surf.append(
                ensure_srcalpha(pygame.transform.rotate(hb, k * 15.0)) if hb is not None
                else pygame.Surface((24, 24), pygame.SRCALPHA))

        # Кнопки интерфейса (пауза, смерть, победа):
        self._pause_buttons: list[Button] = []
        self._death_buttons: list[Button] = []
        self._win_buttons: list[Button] = []
        self.vlad_badge_rect = pygame.Rect(18, 478, 236, 76)
        # Кнопки шот-рулетки в HUD больше нет: рулетка открывается ТОЛЬКО сама
        # (по авто-таймеру), вручную её не вызвать. Поле оставлено для совместимости.
        self.roulette_btn_rect = None

        # Стартовые баночки и сердечки на арене, чтобы игрок мог восполнять ману сразу:
        self._spawn_initial_pickups()

    # ------------------------------------------------------------------
    # Свойства для удобной проверки из тестов и кода сцен
    # ------------------------------------------------------------------
    @property
    def hp(self) -> float:
        return self.player_hp

    @hp.setter
    def hp(self, v: float) -> None:
        self.player_hp = float(v)

    @property
    def mana(self) -> float:
        return self.player_mana

    @mana.setter
    def mana(self, v: float) -> None:
        self.player_mana = float(v)

    @property
    def boss_sticker(self) -> str:
        return self.boss_stem

    @property
    def cursor_forbidden(self) -> bool:
        return self.app.cursor_ctrl.override_id == self.app.cursor_ctrl.FORBIDDEN and self.app.cursor_ctrl.override_timer > 0.0

    def world_paused(self) -> bool:
        return (
            self.paused
            or self.tiktok is not None
            or self.roulette is not None
            or self.state in ("dead", "victory")
        )

    # ------------------------------------------------------------------
    # Жизненный цикл сцены
    # ------------------------------------------------------------------
    def enter(self) -> None:
        # Уходим от любых звуков прошлой попытки и начинаем настоящий бой — здесь меню-трек ОБРЫВАЕТСЯ!
        self._set_memes_muted(False)   # мемы снова разрешены (мьют был только на добивании прошлой победы)
        self.app.sounds.stop_vhs_noise()
        self.app.sounds.stop_rezero()
        self.app.sounds.stop_video_audio()
        if self.auto_music and not self._music_started_once:
            self.app.music.start_battle_music(self.mode, start_offset=self.start_song_offset)
            self._music_started_once = True
        if not getattr(self, "story_mode", False):
            self.app.profile.add_stat("battles_started", 1, save=True)
            self.app.session.battles_started_this_session += 1
            self.app.achievements.refresh(silent=False)

    def leave(self) -> None:
        # Выход из боя в главное меню (пауза → «В главное меню», сюжет)
        # тоже завершает попытку: карта музея не должна сгорать впустую.
        self.flush_anime_museum_unlock("выход в меню")
        self.app.sounds.echo_enabled = False
        if self.tiktok is not None:
            try:
                self.tiktok.close("scene_leave")
            except Exception:
                pass
            self.tiktok = None
        self.roulette = None
        self.emote_sys.clear()
        # Чёрно-белый эффект добивания живёт только пока открыто меню победы
        # в этой сцене: при любом выходе из боя (меню/реплей) сбрасываем его.
        self.finisher = None
        self._victory_menu_visible = False
        # Смерть, Re:Zero, салют, VHS, гимн, видео, мемы, эхо — ничего из боя не должно доигрывать в меню:
        self._set_memes_muted(False)   # в меню мемы снова можно слушать (музей звуков и пр.)
        self.app.sounds.stop_battle_audio()
        self.app.music.stop()

    # ------------------------------------------------------------------
    # Кодекс, реплики и эмоции
    # ------------------------------------------------------------------
    def discover(self, att_id: str) -> bool:
        """Записывает атаку в профиль ТОЛЬКО когда атака реально применена в бою."""
        if att_id not in ALL_CODEX_IDS:
            return False
        is_new = self.app.profile.discover_attack(att_id)
        cnt = len(self.app.profile.data["discovered_attacks"])
        self.app.achievements.set_metric("codex_10", cnt)
        self.app.achievements.set_metric("codex_all", cnt)
        if is_new:
            self.fx.notice(f"Кодекс: открыт приём «{CODEX_MAP[att_id]['title']}» ({cnt}/{len(ALL_CODEX_IDS)})", (255, 228, 118), duration=2.2)
        return is_new

    def say(self, who: str, text: str, emotes=None, life: float = 4.2) -> None:
        self.bubbles[who] = {"text": text, "life": life, "max_life": life, "emotes": list(emotes or [])}

    def _set_memes_muted(self, muted: bool) -> None:
        """Выключить/включить мем-звуки боя (на добивании мемы молчат).

        Заглушки звуков в тестах метода могут не иметь — тогда тихо пропускаем.
        """
        fn = getattr(getattr(self.app, "sounds", None), "set_memes_muted", None)
        if fn is not None:
            fn(bool(muted))

    def _play_sergey_voice(self, spec_or_key, *, volume: float = 1.0, cooldown: float = 0.0):
        """Проиграть голосовую фразу Сергея по спецификации/ключу (тихо None у заглушек звуков в тестах)."""
        # На финальной анимации добивания фразы (мем-тракт) не звучат вообще.
        if self.state == "victory" and getattr(self, "finisher", None) is not None:
            return None
        fn = getattr(getattr(self.app, "sounds", None), "play_sergey_voice", None)
        if fn is None:
            return None
        key = getattr(spec_or_key, "key", spec_or_key)
        return fn(str(key), volume=volume, cooldown=cooldown)

    def _spawn_boss_emotes(self, emotes, count: int = 7) -> None:
        names = [e for e in (emotes or []) if e in self.app.assets.emotes]
        if not names:
            names = ["laughing", "evil"]
        self.emote_sys.emit(names, self.boss_pos.x, self.boss_pos.y - 145, count=count, spread_x=32, spread_y=12,
                           speed=160, up_bias=-130, life=2.1, scale=0.95, grav=130, world_space=True)

    def _spawn_player_emotes(self, emotes, count: int = 8) -> None:
        names = [e for e in (emotes or ["wink", "laughing"]) if e in self.app.assets.emotes] or ["wink"]
        self.emote_sys.emit(names, self.player_pos.x, self.player_pos.y - (120 if self.femboy_timer > 0 else 50), count=count,
                           spread_x=28, spread_y=12, speed=170, up_bias=-140, life=2.0, scale=1.0, grav=120, world_space=True)

    # ------------------------------------------------------------------
    # Основной апдейт сцены (разделён на слои фризов, как требует ТЗ)
    # ------------------------------------------------------------------
    def update(self, dt: float, inp) -> None:
        was_alive = self.state != "dead"
        self._update_state(dt, inp)
        if was_alive and self.state == "dead":
            # Смерть приходит посреди кадра, и остаток кадра мог успеть что-то запустить.
            self._clear_hostile_field()
        if self.state in ("dead", "victory"):
            # На экранах смерти и победы эмоций нет: ни долетающих из боя, ни от реплик диалога.
            self.emote_sys.clear()

    def _update_state(self, dt: float, inp) -> None:
        dt = max(0.0, float(dt))
        self.time += dt
        self.camera.setup_surface(self.app.canvas)
        if not (self.state == "victory" and getattr(self, "finisher", None) is not None):
            # Во время добивания камера сама отдаляется и держит фокус на Сергее.
            self.camera.update_zoom(dt, inp)
        self._sync_difficulty()

        # Обновление звуковой плавности в сцене боя:
        self.app.sounds.echo_enabled = self.state == "fight" and self.sobriety <= 30 and not self.paused and self.roulette is None and self.tiktok is None
        self.app.sounds.update(dt)

        if self.state == "dead":
            self._update_death(dt, inp)
            self.emote_sys.update(dt, (self.player_pos.x, self.player_pos.y - 30))
            self.fx.update(dt)
            if self.app.scene is self:
                self._apply_world_music_freeze(True)
            return

        if self.state == "retry":
            self._update_retry(dt, inp)
            self.emote_sys.update(dt, (self.player_pos.x, self.player_pos.y - 30))
            self.fx.update(dt)
            self.camera.update_shake(dt)
            return

        if self.state == "victory":
            self._update_victory(dt, inp)
            self.emote_sys.update(dt, (self.player_pos.x, self.player_pos.y - 40))
            self.fx.update(dt)
            return

        # Если сейчас ТикТок-вторжение — его `update` работает по СВОЕМУ времени, а часы боя и босса НЕ идут!
        if self.tiktok is not None:
            closed_now = self.tiktok.update(dt, inp)
            if self.tiktok.closed or closed_now:
                self.tiktok = None
                self._tiktok_finish()
                self._apply_world_music_freeze(True)
            else:
                # Канал CH_VIDEO (звук тиктока) НЕ паузим вместе с боем!
                self._apply_world_music_freeze(True, keep_video=True)
            self.emote_sys.update(dt, (self.player_pos.x, self.player_pos.y))
            return

        # Шот-рулетка: мини-игра идёт, бой и Сергей стоят!
        if self.roulette is not None:
            overlay = self.roulette
            done = overlay.update(dt, inp)
            if self.roulette is overlay and (overlay.closed or done):
                self.roulette = None
            self.emote_sys.update(dt)
            self._apply_world_music_freeze(self.roulette is not None)
            return

        # Подтверждение сдачи: мир замирает, работает только само окошко:
        if self.surrender_ask:
            self._update_surrender_confirm(inp)
            self.emote_sys.update(0.0, (self.player_pos.x, self.player_pos.y))
            self._apply_world_music_freeze(True)
            return

        # Пауза по Esc:
        if inp.esc_pressed():
            self.paused = not self.paused
            if self.paused:
                self._pause_anim_t = 0.0
            self.app.sounds.play_synth("ui_back" if self.paused else "ui_click", volume=0.8)

        if self.paused:
            self._pause_anim_t = min(self._pause_anim_dur + 1.0, float(getattr(self, "_pause_anim_t", 0.0)) + dt)
            self._update_pause_buttons()
            # Эмоции стоят вместе с кэшем мира (см. `_world_freeze_active`): иначе летящие кубики двигаются на паузе.
            self.emote_sys.update(0.0 if self._world_freeze_active() else dt, (self.player_pos.x, self.player_pos.y))
            self._apply_world_music_freeze(True)
            return

        # --- НАСТОЯЩИЙ ХОД БОЯ (battle_time, boss_clock, песня, босс, снаряды идут ТОЛЬКО здесь!) ---
        self.state = "fight"
        self._update_zone_hint(dt)
        self.battle_time += dt
        self.boss_clock = self.battle_time
        self.app.music.update(dt)
        self._apply_world_music_freeze(False)

        # Стат `battle_seconds` (для ачивки 600 сек) — раз в секунду:
        if int(self.battle_time) != int(self.battle_time - dt):
            self.app.profile.add_stat("battle_seconds", 1, save=False)
        # Скрытый интервал Дозера (30 с) тикает независимо от круга песни:
        self._dozer_cooldown_left = max(0.0, float(getattr(self, "_dozer_cooldown_left", 0.0)) - dt)
        self._post_tiktok_grace = max(0.0, float(getattr(self, "_post_tiktok_grace", 0.0)) - dt)
        if getattr(self, "_wait_attack_release", False) and not inp.action_down(self._bindings(), "attack"):
            self._wait_attack_release = False
        # Сброс лимитов редких атак (Дозер, вирус-вымогатель) при переходе песни на новый круг:
        self._check_song_loop_reset()
        # Время под музыкой Фам Суль до финального дропа 218.59с (после 3:38!):
        self._update_music_drops(dt)
        # Скриптовые атаки ровно по таймингу песни (только DEMON'S SHOT):
        self._update_song_script(dt)

        # Таймер ТикТок-вторжений (только в активном бою, отсчёт заморожен во время просмотра):
        # В сюжетном бою вторжений нет вовсе — там только ближний удар Сергея.
        if not getattr(self, "story_mode", False):
            self.tiktok_timer -= dt
            if self.tiktok_timer <= 0.0 and self.tiktok_enabled:
                self.trigger_tiktok()

        # Шот-рулетку вручную открыть НЕЛЬЗЯ (клавиша B и кнопка в HUD убраны):
        # она появляется только сама — по авто-таймеру ниже. Кулдаун выводим в ноль
        # вхолостую, чтобы старые проверки готовности не врали.
        self.roulette_key_cd = max(0.0, self.roulette_key_cd - dt)

        if self.mode == MODE_FAMSUL and self.state == "fight":
            self.roulette_auto_timer -= dt
            if self.roulette_auto_timer <= 0.0:
                self.start_roulette(by_player=False)

        # Хоткей V — Влад прилетает в войс:
        if inp.scancode_pressed(pygame.KSCAN_V):
            self.trigger_vlad_voice(loud=True)

        # Прямой клик мышью по компаньонке:
        self._handle_direct_mouse_interactions(inp)

        # Слои симуляции боя:
        self._update_player(dt, inp)
        if self.state != "fight":
            return
        self._update_companion(dt)
        self._update_boss(dt)
        self._sync_snow_prep_sound()
        if self.state != "fight":
            return
        self._update_vlad(dt)
        if self.state != "fight":
            return
        self._update_projectiles(dt)
        if self.state != "fight":
            return
        self._update_hazards(dt)
        if self.state != "fight":
            return
        self._update_planes(dt)
        if self.state != "fight":
            return
        self._update_pickups(dt)
        self._update_virus(dt)
        self.arena.update(dt)
        self.fx.update(dt)
        self.camera.update_shake(dt)
        self.emote_sys.update(dt, (self.player_pos.x, self.player_pos.y - (50 if self.femboy_timer <= 0 else 95)))
        self._update_bubbles(dt)
        self._apply_world_music_freeze(False)

        # Камера следует за димасом с лёгким уклоном в сторону Сергея и плавает при сильном опьянении:
        # Лёгкий уклон к Сергею (18%) + смещение камеры на 72px вверх, чтобы оба героя и его голова не уходили под верхний HUD:
        mid_target = self.player_pos * 0.82 + self.boss_pos * 0.18 + pygame.Vector2(0.0, -72.0)
        self.camera.follow(mid_target, dt, stiffness=5.0)
        if self.sobriety <= 65:
            w = (self.player_drunk - 30.0) / 70.0
            self.camera.drift.update(math.sin(self.time * 2.1) * 34.0 * w, math.cos(self.time * 1.6) * 26.0 * w)
        else:
            self.camera.drift *= max(0.0, 1.0 - 3.0 * dt)
        if self.mode == MODE_FAMSUL and in_drop(self._song_pos()):
            strength = float(self.app.settings.get("screen_shake", 1.0))
            self.camera.drift.x += math.sin(self.time * 2.3) * 1.8 * strength
            self.camera.drift.y += math.cos(self.time * 1.9) * 1.2 * strength

        if self.player_hp <= 0.0 and self.state == "fight":
            self._enter_death()
        if self.boss_hp <= 0.0 and self.state == "fight":
            self._enter_victory()

    def _apply_world_music_freeze(self, freeze: bool, *, keep_video: bool = False) -> None:
        if self.app.scene is not self:
            return
        md = self.app.music
        if freeze:
            if not md.paused:
                md.pause()
            self._music_paused_by_world = True
            self.app.sounds.pause_battle_audio(keep_video=keep_video)
        else:
            # Возвращаем музыку только если её поставили на паузу наши заморозки боя!
            if self._music_paused_by_world and self.state == "fight" and md.playing and md.paused:
                md.resume()
            self._music_paused_by_world = False
            if self.state == "fight":
                self.app.sounds.resume_battle_audio()

    def _update_bubbles(self, dt: float) -> None:
        self._lemon_sign_t = max(0.0, getattr(self, "_lemon_sign_t", 0.0) - dt)
        if self.mode == MODE_FAMSUL:
            self.famsul_drunk = max(0.0, self.famsul_drunk - 0.55 * dt)
        for k in list(self.bubbles.keys()):
            self.bubbles[k]["life"] -= dt
            if self.bubbles[k]["life"] <= 0:
                del self.bubbles[k]
        self._taunt_cd = max(0.0, self._taunt_cd - dt)
        if self._taunt_cd <= 0.0 and self.boss_stun <= 0 and "Сергей" not in self.bubbles:
            self._taunt_cd = self.rng.uniform(16.0, 25.0)
            pool = SERGEY_TAUNTS_PHASE3 if self.boss_phase == 3 else SERGEY_TAUNTS_PHASE2  # фаза 1 своей озвучки не имеет — говорим фазовым-2
            txt, em = self.rng.choice(pool)
            self.say("Сергей", txt, em, life=4.5)
            self._spawn_boss_emotes(em, count=5)

    # ------------------------------------------------------------------
    # Плеерская часть: димас ботяра
    # ------------------------------------------------------------------
    @property
    def sobriety(self) -> float:
        return sobriety(self.mode, self.player_drunk)

    def _ability_cost(self, base: float) -> float:
        if getattr(self, "cheat_infinite_mana", False):
            return 0.0
        # «Руна экономии» из гардероба удешевляет всё (надбавка за хмель вкл.).
        mult = float((getattr(self, "_loadout_stats", None) or {}).get("mana_cost_mult", 1.0))
        return (base + mana_surcharge(self.sobriety)) * mult

    def _spend_ability(self, base: float) -> bool:
        cost = self._ability_cost(base)
        if self.player_mana < cost:
            return False
        self.player_mana -= cost
        self.mana_spent_total += cost
        return True

    # --- Снаряжение: слоты способностей гардероба -------------------------
    def _slot_ability(self, slot: int) -> dict | None:
        """Определение способности в слоте гардероба (или None — пустой слот)."""
        slots = (getattr(self, "loadout", None) or {}).get("ability_slots") or []
        if not (0 <= int(slot) < len(slots)):
            return None
        aid = slots[int(slot)]
        return ABILITY_BY_ID.get(aid) if isinstance(aid, str) else None

    def _slot_base(self, slot: int) -> str | None:
        """База способности слота: рывок/дуга/парир/щит/блинк выполняет именно
        она, в какой бы слот гардероба её ни перетащили."""
        ab = self._slot_ability(slot)
        return ab["base"] if ab else None

    def _ability_params(self, base: str) -> dict:
        """Боевые параметры базы с учётом лучшей надетой версии (см. loadout)."""
        stats = getattr(self, "_loadout_stats", None) or {}
        return (stats.get("ability_params") or {}).get(base, {})

    def _adrenaline_active(self) -> bool:
        """«Адреналин»: HP < 40% от максимума."""
        st = getattr(self, "_loadout_stats", None) or {}
        if not st.get("adrenaline"):
            return False
        return self.player_hp < float(st.get("adrenaline_hp_threshold", 0.40)) * self.max_player_hp

    def _cd_scale(self) -> float:
        """Множитель откатов способностей («Адреналин»: −20% при HP < 40%)."""
        if self._adrenaline_active():
            return float((getattr(self, "_loadout_stats", None) or {}).get("adrenaline_cd_mult", 0.80))
        return 1.0

    def _dash_ready(self) -> bool:
        """Доступен ли рывок (с учётом 2 зарядов «Двойного рывка»)."""
        p = self._ability_params("dash")
        charges = int(p.get("charges", 1))
        if charges <= 1:
            return self.dash_cd <= 0.0
        if not self._dash_charge_timers:
            self._dash_charge_timers = [0.0] * charges
        return min(self._dash_charge_timers) <= 0.0

    def _tick_dash_charges(self, dt: float) -> None:
        """Независимый откат каждого заряда «Двойного рывка»."""
        p = self._ability_params("dash")
        charges = int(p.get("charges", 1))
        if charges <= 1:
            return
        if len(self._dash_charge_timers) != charges:
            self._dash_charge_timers = [0.0] * charges
        for i, t in enumerate(self._dash_charge_timers):
            if t > 0.0:
                self._dash_charge_timers[i] = max(0.0, t - dt)
        self.dash_cd = min(self._dash_charge_timers)

    def _tick_blackout(self, dt: float) -> bool:
        """Трезвость 0: запускает/тикает отключачку. Добил босса в срок — победа отменяет смерть.

        Возвращает True, если бой только что закончился (отключачка или спасение победой)."""
        if self.sobriety <= 0:
            if self._blackout_t is None:
                self._blackout_t = BLACKOUT_GRACE
        elif self._blackout_t is not None:
            self._blackout_t = None   # протрезвел (вода/сброс) — отключачка отменена
            return False
        if self._blackout_t is None:
            return False
        self._blackout_t -= dt
        if self._blackout_t > 0.0:
            return False
        self._blackout_t = None
        if self.boss_hp <= 0.0:
            self._enter_victory()
        else:
            self._death_cause = "blackout"
            self.player_hp = 0.0
            self._enter_death()
        return True

    def _facing_direction(self) -> pygame.Vector2:
        if self.sobriety <= 45:
            # Четыре стороны по часовой стрелке, шаг каждые 0,3 секунды.
            return (pygame.Vector2(0, -1), pygame.Vector2(1, 0),
                    pygame.Vector2(0, 1), pygame.Vector2(-1, 0))[int(self.battle_time / 0.3) % 4]
        pos = pygame.Vector2(self.mouse_world_pos()) - self.player_pos
        return pos.normalize() if pos.length_squared() > 1 else pygame.Vector2(0, -1)

    def _bindings(self) -> dict:
        return self.app.settings.bindings

    def mouse_world_pos(self) -> tuple[float, float]:
        mx, my = self.app.input.mouse_pos
        return self.camera.screen_to_world_xy(mx, my)

    # Ширина проёма в южной кромке арены (мировые единицы, по x) и точка «выхода».
    SOUTH_GAP_HALF_W = 190.0
    SURRENDER_Y = ARENA_SAFE_RADIUS + 70.0

    def _in_south_gap(self) -> bool:
        """Игрок стоит в проёме южной кромки (между вырванными деревьями)."""
        return abs(self.player_pos.x) < self.SOUTH_GAP_HALF_W and self.player_pos.y > ARENA_SAFE_RADIUS - 220.0

    def _check_surrender_zone(self) -> None:
        """Игрок вошёл в зону сдачи (южный проём) — спрашиваем подтверждение.

        Раньше выход из арены сразу выбрасывал из боя: одно неверное движение — и
        бой потерян. Теперь сначала появляется окошко «Вы уверены, что хотите сдаться?».
        """
        if self.state != "fight" or self.paused or self.surrender_ask:
            return
        if getattr(self, "scripted_death", False):
            return  # День 2: зона сдачи отключена — сдаться нельзя.
        if abs(self.player_pos.x) > self.SOUTH_GAP_HALF_W + 60.0:
            return
        if self.player_pos.y < self.SURRENDER_Y:
            return
        self._open_surrender_confirm()

    # ---------------------------------------------------- подтверждение сдачи
    # Насколько отодвинуть игрока от зоны сдачи, если он выбрал «Нет»:
    SURRENDER_BACKSTEP = 170.0
    # Зона сдачи (красный полупрозрачный хитбокс): показываем, когда игрок рядом.
    ZONE_HINT_MARGIN = 60.0          # запас по x: зона срабатывает на |x| <= SOUTH_GAP_HALF_W + это
    ZONE_HINT_DEPTH = 240.0          # глубина видимой полосы на юг от SURRENDER_Y
    ZONE_HINT_SHOW_DIST = 300.0      # ближе этого расстояния до полосы хитбокс проявляется

    def _open_surrender_confirm(self) -> None:
        """Показать окошко «Вы уверены, что хотите сдаться?» (мир замирает)."""
        if self.surrender_ask or self.state != "fight":
            return
        if getattr(self, "scripted_death", False):
            return  # День 2: сдача по сценарию невозможна.
        self.surrender_ask = True
        sw, sh = self.app.canvas.get_size()
        panel = pygame.Rect(0, 0, min(720, sw - 80), 276)
        panel.center = (sw // 2, sh // 2 + 10)
        self._surrender_panel = panel
        btn_w, btn_h = (panel.w - 84) // 2, 58
        self._surrender_buttons = [
            Button((panel.x + 28, panel.bottom - 84, btn_w, btn_h), "Да, сдаться",
                   self.confirm_surrender, style="danger", font_size=20,
                   button_id="surrender_yes", icon="delete"),
            Button((panel.right - 28 - btn_w, panel.bottom - 84, btn_w, btn_h), "Нет, продолжаю бой",
                   self.cancel_surrender, style="primary", font_size=20,
                   button_id="surrender_no", icon="arrow_play"),
        ]
        try:
            self.app.sounds.play_synth("ui_back", volume=0.9)
        except Exception:
            pass

    def _update_surrender_confirm(self, inp) -> None:
        """Ввод в окошке подтверждения: Y/Enter — сдаться, N/Esc — продолжить бой."""
        if inp.esc_pressed() or inp.scancode_pressed(pygame.KSCAN_N):
            self.cancel_surrender()
            return
        if inp.scancode_pressed(pygame.KSCAN_Y) or inp.enter_pressed():
            self.confirm_surrender()
            return
        handle_buttons(self._surrender_buttons, self.app)

    def confirm_surrender(self) -> None:
        """«Да»: открываем экран смерти, но с бейджем «СДАЛСЯ» вместо «ПОРАЖЕНИЕ»."""
        if not self.surrender_ask:
            return
        self.surrender_ask = False
        self._surrender_buttons = []
        self._enter_death(surrendered=True)

    def cancel_surrender(self) -> None:
        """«Нет»: телепортируем игрока вперёд от зоны сдачи — второй раз она не сработает."""
        if not self.surrender_ask:
            return
        self.surrender_ask = False
        self._surrender_buttons = []
        # Отодвигаем от зоны сдачи (она на юге): обратно в арену, на безопасную дистанцию.
        self.player_pos.update(
            max(-(self.SOUTH_GAP_HALF_W - 40.0), min(self.SOUTH_GAP_HALF_W - 40.0, self.player_pos.x)),
            min(self.player_pos.y, self.SURRENDER_Y - self.SURRENDER_BACKSTEP),
        )
        # Камеру ставим сразу на новое место — иначе она «доезжает» с юга и димас
        # секунду бежит по кадру к центру.
        self.camera.center.update(self.player_pos.x + 24.0, self.player_pos.y - 100.0)
        self.app.sounds.play_synth("ui_click", volume=0.9)

    def _surrender_zone_rect(self) -> pygame.Rect:
        """Мировой прямоугольник зоны сдачи — ровно та область, где срабатывает подтверждение.

        Срабатывание: `|x| <= SOUTH_GAP_HALF_W + 60` и `y >= SURRENDER_Y`; вниз зона уходит
        дальше, но игрок до подтверждения просто не успевает — рисуем честную полосу.
        """
        half = int(self.SOUTH_GAP_HALF_W + self.ZONE_HINT_MARGIN)
        return pygame.Rect(-half, int(self.SURRENDER_Y), half * 2, int(self.ZONE_HINT_DEPTH))

    def _update_zone_hint(self, dt: float) -> None:
        """Красный полупрозрачный хитбокс зоны сдачи: подошёл — проявился, отошёл — растаял."""
        if self.state != "fight" or getattr(self, "scripted_death", False):
            target = 0.0
        else:
            r = self._surrender_zone_rect()
            px, py = float(self.player_pos.x), float(self.player_pos.y)
            dx = max(r.left - px, 0.0, px - r.right)
            dy = max(r.top - py, 0.0, py - r.bottom)
            near = (dx * dx + dy * dy) ** 0.5 <= self.ZONE_HINT_SHOW_DIST
            target = 1.0 if near else 0.0
        # Линейно, ровно за 0.25 с: появление и исчезновение предсказуемы (и не «липнут» в 0.02).
        step = max(0.0, float(dt)) * 4.0
        if self._zone_hint_t < target:
            self._zone_hint_t = min(target, self._zone_hint_t + step)
        else:
            self._zone_hint_t = max(target, self._zone_hint_t - step)

    ZONE_HINT_LEVELS = 5      # ступеней прозрачности: 6 готовых поверхностей вместо set_alpha каждый кадр

    def _zone_hint_surface(self, w: int, h: int, level: int) -> pygame.Surface:
        """Готовая полупрозрачная плитка хитбокса (кэш по размеру и уровню прозрачности)."""
        key = (w, h, level)
        cache = self._zone_hint_surfs
        tile = cache.get(key)
        if tile is None:
            if len(cache) > 4 * (self.ZONE_HINT_LEVELS + 1):
                cache.clear()
            k = level / float(self.ZONE_HINT_LEVELS)
            tile = pygame.Surface((w, h), pygame.SRCALPHA)
            tile.fill((255, 40, 60, int(72 * k)))
            # Диагональная штриховка — сразу читается как «хитбокс», а не как тень на траве:
            for x in range(-h, w, 42):
                pygame.draw.line(tile, (255, 122, 132, int(96 * k)), (x, h), (x + h, 0), 2)
            pygame.draw.rect(tile, (255, 96, 112, int(215 * k)), tile.get_rect(), 4, border_radius=10)
            cache[key] = tile
        return tile

    def _draw_surrender_zone_hint(self, surf: pygame.Surface) -> None:
        """Полупрозрачный красный хитбокс зоны сдачи на земле (под актёрами)."""
        a = self._zone_hint_t
        if a <= 0.01 or self.state != "fight":
            return
        cam = self.camera
        r = self._surrender_zone_rect()
        x0, y0 = cam.world_to_screen_xy(r.left, r.top)
        x1, y1 = cam.world_to_screen_xy(r.right, r.bottom)
        w, h = max(5, x1 - x0), max(5, y1 - y0)
        # Мягкая пульсация, чтобы зона читалась как «опасная», а не как декор:
        pulse = 0.78 + 0.22 * math.sin(self.time * 4.2)
        level = int(round(min(1.0, a * pulse) * self.ZONE_HINT_LEVELS))
        if level <= 0:
            return
        surf.blit(self._zone_hint_surface(w, h, level), (x0, y0))

    def _draw_surrender_confirm(self, surf: pygame.Surface) -> None:
        """Окошко подтверждения сдачи поверх замершего боя."""
        sw, sh = surf.get_size()
        veil = self._surrender_veil
        if veil is None or veil.get_size() != (sw, sh):
            veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
            veil.fill((12, 8, 18, 176))
            self._surrender_veil = veil
        surf.blit(veil, (0, 0))
        fm = self.app.fonts
        panel = self._surrender_panel
        if panel is None or panel.right > sw or panel.bottom > sh:
            panel = pygame.Rect(0, 0, min(720, sw - 80), 276)
            panel.center = (sw // 2, sh // 2 + 10)
            self._surrender_panel = panel
        draw_round_panel(surf, panel, fill=(30, 18, 28), border=(255, 132, 150), radius=18, width=3, shadow=True)
        draw_text(surf, fm.current(24, bold=True), "Вы уверены, что хотите сдаться?",
                  (panel.centerx, panel.y + 26), (255, 198, 210), anchor="midtop", shadow=True)
        draw_text_lines(
            surf, fm.current(15),
            "Ты вышел из арены через южный проём — это выход из боя. Если сдашься, "
            "бой сразу закончится, а Сергей останется доволен.",
            (panel.x + 36, panel.y + 74), panel.w - 72,
            color=(238, 226, 232), line_height=22, max_lines=3,
        )
        draw_text(surf, fm.current(12), "Y / Enter — сдаться   ·   Esc / N — продолжаю бой",
                  (panel.centerx, panel.y + 156), (198, 176, 190), anchor="midtop")
        draw_buttons(surf, self._surrender_buttons, self.app)

    def _update_player(self, dt: float, inp) -> None:
        # Отключачка: трезвость 0 — не мгновенная смерть, а последние BLACKOUT_GRACE секунд
        # боя (скорость ×BLACKOUT_SLOW_MULT, тикает в `_tick_blackout`). Бар в этот момент закрыт:
        # пока рулетка открыта, бой стоит, и отключачка стартует сразу после её закрытия.
        if self.mode == MODE_FAMSUL and self.state == "fight":
            if self.cheat_god:
                self._blackout_t = None   # режим бога мгновенно снимает активную отключачку
            elif self._tick_blackout(dt):
                return   # отключачка сработала: бой окончен (смерть или победа в последний момент)
        self._update_dig(dt)
        if getattr(self, "cheat_infinite_mana", False):
            self.player_mana = self.max_player_mana
        else:
            fem_dt = min(max(0.0, self.femboy_timer), max(0.0, dt))
            # «Мана-источник» / «Мана-турбина» ускоряют только пассивный реген, не фембой-долю.
            regen_mult = float((getattr(self, "_loadout_stats", None) or {}).get("mana_regen_mult", 1.0))
            # «Щит-батарея»: ×1.3 к регену маны, пока щит жив.
            if self.shield_timer > 0 and self.shield_hp > 0 and self._ability_params("shield").get("battery"):
                regen_mult *= 1.3
            mana_gain = ((dt - fem_dt) * PLAYER_MANA_REGEN * regen_mult
                         + fem_dt * (self.max_player_mana * 0.10))
            if self.dig_timer > 0.0:
                # Пока сидим в яме, пассивного регена нет: подкоп сам тянет ману
                # (−2/с), иначе правило «кончилась мана — вылезаем» не работало бы.
                mana_gain = 0.0
            self.player_mana = min(self.max_player_mana, self.player_mana + mana_gain)
        # «Тёплое сердце»: аккуратная регенерация HP целыми единицами.
        _regen = float((getattr(self, "_loadout_stats", None) or {}).get("regen_hp_per_sec", 0.0))
        if _regen > 0 and self.state == "fight" and self.player_hp > 0:
            self._regen_hp_acc = float(getattr(self, "_regen_hp_acc", 0.0)) + _regen * dt
            _whole = int(self._regen_hp_acc)
            if _whole:
                self._regen_hp_acc -= _whole
                self.player_hp = min(self.max_player_hp, self.player_hp + _whole)
        # «Лечение от щита»: +2 HP/с, пока пузырь активен.
        _shield_heal = float((getattr(self, "_loadout_stats", None) or {}).get("shield_heal_per_sec", 0.0))
        if _shield_heal > 0 and self.shield_timer > 0 and self.shield_hp > 0 and self.player_hp > 0:
            self._shield_heal_acc += _shield_heal * dt
            _whole = int(self._shield_heal_acc)
            if _whole:
                self._shield_heal_acc -= _whole
                self.player_hp = min(self.max_player_hp, self.player_hp + _whole)
        else:
            self._shield_heal_acc = 0.0
        # «Предсмертный рывок»: окно ×2 урона после спасения от смертельного удара.
        self._last_stand_timer = max(0.0, self._last_stand_timer - dt)
        # Блок 2: таймеры «Секундной паузы» и «Машины времени».
        self._time_stop_timer = max(0.0, self._time_stop_timer - dt)
        self._time_stop_cd = max(0.0, self._time_stop_cd - dt)
        self._time_machine_cd = max(0.0, self._time_machine_cd - dt)
        self._blink_return_timer = max(0.0, self._blink_return_timer - dt)
        if self._blink_return_timer <= 0.0:
            self._blink_return_pos = None
        self._tick_dash_charges(dt)

        self.shot_cd = max(0.0, self.shot_cd - dt)
        self.slash_cd = max(0.0, self.slash_cd - dt)
        self.parry_cd = max(0.0, self.parry_cd - dt)
        self.parry_timer = max(0.0, self.parry_timer - dt)
        self.parry_flash = max(0.0, self.parry_flash - dt)
        self.dash_cd = max(0.0, self.dash_cd - dt)
        self.blink_cd = 0.0 if self._blink_no_cd_timer > 0 else max(0.0, self.blink_cd - dt)
        self._speed_potion_timer = max(0.0, self._speed_potion_timer - dt)
        self._blink_no_cd_timer = max(0.0, self._blink_no_cd_timer - dt)
        self.ult_cd = max(0.0, self.ult_cd - dt)
        self.dig_cd = max(0.0, self.dig_cd - dt)
        self.invuln_timer = max(0.0, self.invuln_timer - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.blind_flash = max(0.0, self.blind_flash - dt)
        self.shield_timer = max(0.0, self.shield_timer - dt)
        if self.shield_timer <= 0:
            self.shield_hp = 0.0

        if getattr(self, "ejected", False):
            self._update_eject(dt)
            return

        bindings = self._bindings()
        mv = inp.movement_vector(bindings)
        moving = mv.length_squared() > 0.01
        _dig_rooted = self._dig_rooted()
        if _dig_rooted:
            # Пока зарываемся (1.5 с) — корень: ни шага с места.
            mv = pygame.Vector2()
            moving = False
            self._drunk_velocity = pygame.Vector2()

        # Фембой таймер и его розовая аура:
        if self.femboy_timer > 0:
            self.femboy_timer = max(0.0, self.femboy_timer - dt)
            self.femboy_aura_phase += dt * 5.0
            if self.rng.random() < dt * 22.0:
                # Маленькие розовые искры вокруг огромного фембоя:
                from game.fx.fx_manager import Spark
                self.fx.sparks.append(Spark(
                    self.player_pos.x + self.rng.uniform(-36, 36),
                    self.player_pos.y - self.rng.uniform(20, 125),
                    self.rng.uniform(-45, 45), self.rng.uniform(-80, -20),
                    self.rng.uniform(0.45, 0.9), (255, self.rng.randint(120, 190), 220), size=4.2, drag=1.2, grav=-30,
                ))
        if self.femboy_timer > 0 and self.rng.random() < dt * 3.0:
            self._spawn_player_emotes(["eyes-hearts", "inloved"], count=1)

        input_guarded = (float(getattr(self, "_post_tiktok_grace", 0.0)) > 0.0
                         or bool(getattr(self, "_wait_attack_release", False)))
        # Рывок: срабатывает клавиша ТОГО слота, куда в гардеробе положили
        # способность с базой dash («Теневой рывок» — быстрее и с меньшим КД).
        if not input_guarded and not _dig_rooted and self.dig_timer <= 0.0:
            for _slot, _act in enumerate(ABILITY_SLOT_ACTIONS):
                if (self._slot_base(_slot) == "dash"
                        and inp.action_pressed(bindings, _act)
                        and self._dash_ready() and self.dash_timer <= 0
                        and self._spend_ability(0)):
                    self.do_dash(mv, moving)
                    break

        # «Машина времени»: снимок позиции и HP каждый кадр (буфер ~3 с).
        _snaps = getattr(self, "_time_snapshots", None)
        if _snaps is None:
            _snaps = []
            self._time_snapshots = _snaps
        _snaps.append((self.battle_time, self.player_pos.copy(), self.player_hp))
        while len(_snaps) > 220 or (_snaps and self.battle_time - _snaps[0][0] > 3.5):
            _snaps.pop(0)

        speed = (PLAYER_SPEED * self.cheat_speed * (1.24 if self.femboy_timer > 0 else 1.0)
                 * float((getattr(self, "_loadout_stats", None) or {}).get("move_speed_mult", 1.0)
                         * (float((getattr(self, "_loadout_stats", None) or {}).get("adrenaline_speed_mult", 1.0))
                            if self._adrenaline_active() else 1.0)))
        if self._speed_potion_timer > 0:
            speed *= SPEED_POTION_MULT
        if self._blackout_t is not None:
            speed *= BLACKOUT_SLOW_MULT   # отключачка: последние секунды ползём на 70% медленнее
        if self._player_in_snow():
            speed *= SNOW_SLOW_MULT
        # При 75% появляется инерция; при 70% реакция ещё медленнее.
        if self.sobriety <= 75:
            rate = 4.0 if self.sobriety <= 70 else 7.0
            blend = 1.0 - math.exp(-rate * max(0.0, dt))
            self._drunk_velocity += (mv * speed - self._drunk_velocity) * blend
        else:
            self._drunk_velocity = mv * speed

        if self.dash_timer > 0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            dash_power = float(self._ability_params("dash").get("power_mult", 1.0))
            self.player_pos += self.dash_dir * (980.0 * dash_power * dt)
            self.player_moving = True
        else:
            self.player_pos += self._drunk_velocity * dt
            self.player_moving = self._drunk_velocity.length_squared() > 25

        if self.sobriety <= 40 and self.player_moving:
            self._ghost_timer -= dt
            if self._ghost_timer <= 0:
                self._ghost_timer = GHOST_TRAIL_SPAWN
                self._ghost_trail.append((self.player_pos.copy(), self.player_dir, self.time))
        self._ghost_trail = [g for g in self._ghost_trail
                             if self.time - g[2] < GHOST_TRAIL_LIFE and self.sobriety <= 40][-GHOST_TRAIL_MAX:]

        # Толкание из твёрдых ящиков/деревьев и удержание в круге арены (`ARENA_SAFE_RADIUS`).
        # ИСКЛЮЧЕНИЕ: в южной кромке вырвано 4 дерева — там есть проём к дому.
        # Через него игрок может выйти из арены: это сдача (см. `_check_surrender_zone`).
        if not self.cheat_noclip:
            if self._in_south_gap() and not getattr(self, "scripted_death", False):
                # В проёме круговое ограничение не действует — можно уйти домой (сдача).
                # День 2 (scripted_death): проём ЗАКРЫТ — зона сдачи не работает.
                self.player_pos = self.arena.push_out(self.player_pos, PLAYER_RADIUS, clamp_circle=False)
            else:
                self.player_pos = self.arena.push_out(self.player_pos, PLAYER_RADIUS)
                self.player_pos = clamp_to_arena(self.player_pos, margin=PLAYER_RADIUS + 4.0)
            self._check_surrender_zone()

        # Направление взгляда/стикера димаса:
        face_vec = self._facing_direction()
        if face_vec.length_squared() > 0.5:
            if abs(face_vec.x) > abs(face_vec.y) * 1.15:
                self.player_dir = "right" if face_vec.x > 0 else "left"
            else:
                self.player_dir = "down" if face_vec.y > 0 else "up"

        # Действия боя (заблокированы на долю секунды сразу после закрытия ТикТока,
        # чтобы клик по «Пропустить» случайно не выпустил атаку в открытые глаза Дозера!):
        if input_guarded:
            return

        # Подкоп: пока зарываемся или сидим в яме, боевые действия игрока
        # (атака, ульт, слоты) заблокированы, но полного запрета действий
        # нет и не должно быть — ходьба в яме, Влад и рулетка по-прежнему
        # доступны. Отдельной клавиши под подкоп больше нет (G убрана):
        # отменить подкоп можно только повторным нажатием клавиши слота
        # с подкопом — в том числе ещё в фазе зарывания; так задумано,
        # списанные мана и откат при отмене не возвращаются.
        if self._dig_rooted() or self.dig_timer > 0.0:
            for _slot, _act in enumerate(ABILITY_SLOT_ACTIONS):
                if self._slot_base(_slot) == "dig" and inp.action_pressed(bindings, _act):
                    self._end_dig("вылез раньше срока")
                    break
            return

        # Ульта — ДО атаки: если F и ЛКМ нажаты в один кадр, выстрел должен быть
        # уже фембой-веером, а не обычным шариком маны (иначе первый клик после формы
        # «не работает» — игрок получает обычный снаряд вместо сердечек).
        if inp.action_pressed(bindings, "ult"):
            self.try_femboy_ult()

        if inp.action_down(bindings, "attack") and not self._mouse_hits_companion(inp.mouse_pos):
            self.try_shoot_mana()

        # Отдельной клавиши «Подкоп» (G) больше нет — убрана из настроек и
        # ввода намеренно: dig активируется только клавишей своего слота в
        # цикле ниже, как и все остальные способности.

        # Слоты гардероба: клавиша слота активирует стоящую в нём способность
        # (любую — перетащил блинк на Space, и Space теперь блинкает). Рывок
        # обрабатывается раньше (ему нужно движение в этом же кадре), блинк —
        # ниже своим удержанием; здесь — дуга, парир, щит и подкоп по нажатию
        # (у подкопа отдельной клавиши нет — только клавиша его слота).
        for _slot, _act in enumerate(ABILITY_SLOT_ACTIONS):
            _base = self._slot_base(_slot)
            if _base is None or _base in ("dash", "blink"):
                continue
            if not inp.action_pressed(bindings, _act):
                continue
            if _base == "slash":
                self.do_slash()
            elif _base == "parry":
                self.do_parry()
            elif _base == "shield":
                self.do_shield()
            elif _base == "dig":
                self.do_dig()
            elif _base == "time_stop":
                self.do_time_stop()
            elif _base == "time_machine":
                self.do_time_machine()

        # Блинк: зажал клавишу слота с блинком — круг дальности виден
        # (см. `_draw_blink_range`), отпустил — прыжок к курсору (дальше
        # дальности — на максимальную ренжу). Тап в один кадр — прыжок тут же.
        _blink_actions = [_act for _slot, _act in enumerate(ABILITY_SLOT_ACTIONS)
                          if self._slot_base(_slot) == "blink"]
        for _act in _blink_actions:
            if inp.action_pressed(bindings, _act) and self._blink_hold is None:
                self._blink_hold = 0.0
            if self._blink_hold is not None:
                if inp.action_down(bindings, _act):
                    self._blink_hold += dt
                else:
                    hold = self._blink_hold
                    self._blink_hold = None
                    # «Блинк-возврат»: второе нажатие за 2 с возвращает на точку старта.
                    if (self._blink_return_timer > 0.0 and self._blink_return_pos is not None
                            and self._ability_params("blink").get("return_blink")):
                        self._do_blink_return()
                    else:
                        self.try_blink(hold=hold)
                break

        # Мягкое пассивное здоровье за пережитые окна дропов обрабатывается в `_update_music_drops`.

    # --- Публичные боевые действия игрока (можно вызывать и клавишами, и из тестов) ---
    def do_dash(self, mv=None, moving: bool = False) -> bool:
        """Рывок с неуязвимостью. Параметры — от лучшей надетой dash-версии."""
        if getattr(self, "ejected", False):
            return False
        p = self._ability_params("dash")
        charges = int(p.get("charges", 1))
        if charges > 1:
            # «Двойной рывок»: каждый заряд откатывается независимо (~2.2 с).
            if len(self._dash_charge_timers) != charges:
                self._dash_charge_timers = [0.0] * charges
            ready = next((i for i, t in enumerate(self._dash_charge_timers) if t <= 0.0), None)
            if ready is None:
                return False
            self._dash_charge_timers[ready] = float(p.get("charge_cd", 2.2)) * self._cd_scale()
            self.dash_cd = min(self._dash_charge_timers)
        else:
            self.dash_cd = 1.05 * float(p.get("cd_mult", 1.0)) * self._cd_scale()
        self.dash_timer = 0.15
        self.invuln_timer = max(self.invuln_timer, 0.26 * float(p.get("iframe_mult", 1.0)))
        self._dozer_note_action()
        if mv is not None and moving and mv.length_squared() > 0.01:
            self.dash_dir = mv.normalize()
        elif mv is not None and mv.length_squared() > 0.01:
            self.dash_dir = mv.normalize()
        else:
            self.dash_dir = pygame.Vector2(0, -1)
        if p.get("tornado"):
            self._tornado_dash_burst()
        self.app.sounds.play_synth("dash", volume=0.85)
        return True

    def _tornado_dash_burst(self) -> None:
        """«Рывок-торнадо»: старт отталкивает босса и отбрасывает ближайшие снаряды."""
        away = self.boss_pos - self.player_pos
        if away.length() <= 260.0:
            if away.length_squared() < 1.0:
                away = pygame.Vector2(0, -1)
            away.normalize_ip()
            self.boss_pos += away * 95.0
            if not self.cheat_noclip:
                self.boss_pos = clamp_to_arena(self.boss_pos, margin=BOSS_RADIUS)
            self.fx.waves.append(_make_wave(self.boss_pos.x, self.boss_pos.y - 40,
                                            140, 0.35, (120, 235, 255), 6))
        near = sorted(
            (p for p in self.projectiles if self._can_reflect(p)),
            key=lambda p: math.hypot(p["x"] - self.player_pos.x, p["y"] - self.player_pos.y),
        )[:6]
        for pr in near:
            if math.hypot(pr["x"] - self.player_pos.x, pr["y"] - self.player_pos.y) > 220.0:
                break
            self._reflect_projectile(pr, speed_mul=1.5, bonus_dmg=18.0)
        self.fx.waves.append(_make_wave(self.player_pos.x, self.player_pos.y - 24,
                                        120, 0.32, (150, 235, 255), 5))
        self.app.sounds.play_synth("sonic_boom", volume=0.6, cooldown=0.2)

    def do_shield(self) -> bool:
        """Bubble-щит по нажатию клавиши слота с щитом (параметры — лучшей версии)."""
        if getattr(self, "ejected", False):
            return False
        p = self._ability_params("shield")
        if self.shield_timer > 0.5 or not self._spend_ability(float(p.get("cost_base", 20.0))):
            return False
        self.shield_timer = float(p.get("duration", 3.5))
        self.shield_hp = float(p.get("hp", 45.0))
        self._dozer_note_action()
        self.app.sounds.play_synth("shield", volume=0.9)
        return True

    def _blink_charge_params(self, hold: float | None = None) -> tuple[float, float]:
        """Дальность и цена блинка с учётом «Блинк-зарядки» (holds → до 380 px, дешевле)."""
        _bp = self._ability_params("blink")
        _range = BLINK_RANGE * float(_bp.get("range_mult", 1.0))
        cost = float(_bp.get("cost_base", 12.0))
        if _bp.get("charge"):
            k = max(0.0, min(1.0, float(hold or 0.0) / max(0.01, float(_bp.get("charge_time", 1.0)))))
            _range = _range + (float(_bp.get("max_range", 380.0)) - _range) * k
            cost = 12.0 * (1.0 - 0.65 * k)
        return _range, cost

    def try_blink(self, target_pos: tuple[float, float] | None = None,
                  hold: float | None = None) -> bool:
        """Телепорт к курсору; если он дальше дальности — на всю дальность в его сторону."""
        if getattr(self, "ejected", False):
            return False
        if self.blink_cd > 0:
            return False
        _bp = self._ability_params("blink")
        _range, cost = self._blink_charge_params(hold)
        if _bp.get("return_blink"):
            self._blink_return_pos = self.player_pos.copy()
            self._blink_return_timer = 2.0
        else:
            self._blink_return_pos = None
            self._blink_return_timer = 0.0
        if _bp.get("secret"):
            # «Тайный блинк»: бесплатно + восстанавливает 2% макс. маны.
            self.player_mana = min(
                self.max_player_mana,
                self.player_mana + self.max_player_mana * float(_bp.get("mana_restore_pct", 0.02)))
            self._blink_half = False
        elif not self._spend_ability(cost):
            # Маны нет: прыжок всё равно делаем (на полдальности), иначе кнопка
            # наживается «в пустоту» и игрок не понимает, почему не телепортируется.
            self.fx.damage_text(self.player_pos.x, self.player_pos.y - 50,
                                "нет маны — пол-прыжка!", (120, 210, 255), crit=False)
            self._blink_half = True
        else:
            self._blink_half = False
        self.blink_cd = (0.0 if self._blink_no_cd_timer > 0
                         else 3.6 * float(_bp.get("cd_mult", 1.0)) * self._cd_scale())
        self._dozer_note_action()
        step = pygame.Vector2(target_pos or self.mouse_world_pos()) - self.player_pos
        rng_range = _range * 0.5 if getattr(self, "_blink_half", False) else _range
        if step.length() > rng_range:
            step.scale_to_length(rng_range)
        self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 25, color=(90, 210, 255), count=18, speed=240)
        self.player_pos += step
        if not self.cheat_noclip:
            self.player_pos = self.arena.push_out(self.player_pos, PLAYER_RADIUS)
            self.player_pos = clamp_to_arena(self.player_pos, margin=PLAYER_RADIUS + 4.0)
        self.invuln_timer = max(self.invuln_timer, 0.3)
        self.app.sounds.play_synth("teleport", volume=0.9)
        self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 25, color=(120, 240, 255), count=16, speed=210)
        return True

    def _do_blink_return(self) -> bool:
        """«Блинк-возврат»: вернуться на точку старта в течение 2 с после прыжка."""
        if getattr(self, "ejected", False):
            return False
        pos = self._blink_return_pos
        if pos is None:
            return False
        self._blink_return_pos = None
        self._blink_return_timer = 0.0
        self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 25, color=(160, 230, 255), count=14, speed=200)
        self.player_pos.update(pos.x, pos.y)
        if not self.cheat_noclip:
            self.player_pos = self.arena.push_out(self.player_pos, PLAYER_RADIUS)
            self.player_pos = clamp_to_arena(self.player_pos, margin=PLAYER_RADIUS + 4.0)
        self.invuln_timer = max(self.invuln_timer, 0.3)
        self.app.sounds.play_synth("teleport", volume=0.9)
        self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 25, color=(180, 250, 255), count=16, speed=210)
        return True

    def do_time_stop(self) -> bool:
        """«Секундная пауза»: 4 с все вражеские снаряды движутся в 4 раза медленнее."""
        if getattr(self, "ejected", False):
            return False
        p = self._ability_params("time_stop")
        if self._time_stop_cd > 0.0 or not self._spend_ability(float(p.get("cost_base", 20.0))):
            return False
        self._time_stop_timer = float(p.get("duration", 4.0))
        self._time_stop_cd = float(p.get("cd", 40.0)) * self._cd_scale()
        self._dozer_note_action()
        self.fx.notice("СЕКУНДНАЯ ПАУЗА!", (135, 205, 255), duration=1.8,
                       sub="Все снаряды босса замедлены в 4 раза")
        self.fx.waves.append(_make_wave(self.player_pos.x, self.player_pos.y - 24,
                                        220, 0.55, (120, 190, 255), 7))
        self.app.sounds.play_synth("parry_ping", volume=0.85)
        return True

    def do_time_machine(self) -> bool:
        """«Машина времени»: откат игрока на 1.5 с назад вместе с HP (КД 40 с)."""
        if getattr(self, "ejected", False):
            return False
        p = self._ability_params("time_machine")
        if self._time_machine_cd > 0.0:
            return False
        snaps = getattr(self, "_time_snapshots", None) or []
        target_t = self.battle_time - float(p.get("rewind", 1.5))
        pick = None
        for s in reversed(snaps):
            if s[0] <= target_t:
                pick = s
                break
        if pick is None and snaps:
            pick = snaps[0]
        if pick is None:
            return False
        _, pos, hp = pick
        self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 25, color=(170, 130, 255), count=16, speed=210)
        self.player_pos.update(pos.x, pos.y)
        self.player_hp = max(1.0, min(self.max_player_hp, float(hp)))
        self._time_snapshots = [s for s in snaps if s[0] <= pick[0] + 1e-6]
        self._time_machine_cd = float(p.get("cd", 40.0)) * self._cd_scale()
        self.invuln_timer = max(self.invuln_timer, 0.5)
        self._dozer_note_action()
        self.fx.notice("МАШИНА ВРЕМЕНИ!", (205, 155, 255), duration=1.8,
                       sub=f"Откат на {float(p.get('rewind', 1.5)):g} с назад вместе с HP")
        self.fx.waves.append(_make_wave(self.player_pos.x, self.player_pos.y - 24,
                                        200, 0.55, (190, 140, 255), 7))
        self.app.sounds.play_synth("teleport", volume=0.95)
        return True

    def try_shoot_mana(self, target_pos: tuple[float, float] | None = None) -> bool:
        if getattr(self, "ejected", False):
            return False
        if self.shot_cd > 0:
            return False
        fem = self.femboy_timer > 0
        cost = self._ability_cost(5.0 if fem else 2.5)
        if self.player_mana < cost:
            # Если маны совсем нет — не стреляем шариками маны (дуга [ПКМ] бесплатная!).
            return False
        tx, ty = target_pos if target_pos is not None else self.mouse_world_pos()
        dirv = pygame.Vector2(tx - self.player_pos.x, ty - self.player_pos.y)
        if dirv.length_squared() < 1:
            dirv = pygame.Vector2(0, -1)
        dirv.normalize_ip()
        # Поворот анимации не меняет направление выстрела; остаётся только пьяный разброс.
        spread = 14 if self.sobriety <= 40 else (5 if self.sobriety <= 65 else 0)
        if spread:
            dirv.rotate_ip(self.rng.uniform(-spread, spread))

        self.player_mana -= cost
        self.mana_spent_total += cost
        self.shot_cd = 0.13 if fem else 0.20
        self._dozer_note_action()

        if fem:
            # В форме фембоя димас ботяра стреляет мощным веером из 3 розовых сердец с большим уроном!
            base_ang = math.atan2(dirv.y, dirv.x)
            for off in (-0.20, 0.0, 0.20):
                a = base_ang + off
                self.projectiles.append({
                    "kind": "heart", "from_player": True, "reflected": False,
                    "x": self.player_pos.x, "y": self.player_pos.y - 78,
                    "vx": math.cos(a) * 790.0, "vy": math.sin(a) * 790.0,
                    "r": 17.0, "dmg": 5.5, "life": 3.9, "spin": 0.0,
                })
                self.app.profile.add_stat("shots_fired", 1, save=False)
            self.app.sounds.play_synth("shot_heart", volume=0.9, cooldown=0.08)
        else:
            # Лёгкое плавание прицела при высоком хмеле — игрок сам страдает от алкоголя, а не от воды!
            self.projectiles.append({
                "kind": "mana", "from_player": True, "reflected": False,
                "x": self.player_pos.x, "y": self.player_pos.y - 24,
                "vx": dirv.x * 820.0, "vy": dirv.y * 820.0,
                "r": 11.0, "dmg": 18.0, "life": 4.2, "spin": 0.0,
            })
            self.app.profile.add_stat("shots_fired", 1, save=False)
            self.app.sounds.play_synth("shot_mana", volume=0.85, cooldown=0.08)
        return True

    def do_slash(self) -> bool:
        if getattr(self, "ejected", False):
            return False
        # «Разрез маной» (cleave) — вариант дуги: снаряды НЕ отражает, зато
        # рубит Сергея напрямую ⅘ урона мана-выстрела (18 → 14.4) и стоит
        # 2.5 маны. Анимация — эпичный тройной замах с волной и тряской.
        _sp = self._ability_params("slash")
        _cleave = bool(_sp.get("cleave"))
        if self.slash_cd > 0:
            return False
        if _cleave:
            if not self._spend_ability(float(_sp.get("cost_base", 2.5))):
                return False
        elif not self._spend_ability(0):
            return False
        _cd = 0.42 if self.femboy_timer <= 0 else 2.5
        self.slash_cd = (_cd * float(_sp.get("cd_mult", 1.0)) * self._cd_scale()
                         if self.femboy_timer <= 0 else _cd)
        self._dozer_note_action()
        self.app.profile.add_stat("melee_swings", 1, save=False)
        self.app.sounds.play_synth("slash", volume=0.9, cooldown=0.1)

        # Во время вращения взгляд игрока блуждает, но отбивать можно к курсору.
        aim = pygame.Vector2(self.mouse_world_pos()) - self.player_pos
        aim = aim.normalize() if aim.length_squared() > 1 else self._facing_direction()
        ang = math.atan2(aim.y, aim.x)
        reach = (150.0 if self.femboy_timer <= 0 else 235.0) * float(_sp.get("reach_mult", 1.0))
        half_cone = math.pi if _sp.get("fan360") else 1.05  # «Дуга-веер 360°» или ~60° в сторону
        if _cleave:
            self._cleave_swing_fx(aim, ang, reach)
        else:
            self.fx.slash_arc_fx(self.player_pos.x, self.player_pos.y - 24, ang, reach,
                                 color=(135, 230, 255) if self.femboy_timer <= 0 else (255, 130, 225),
                                 half=half_cone)
            self.fx.hit_burst(self.player_pos.x + aim.x * 60, self.player_pos.y - 24 + aim.y * 60, color=(150, 230, 255), count=10, speed=180)

        # 1) Проверяем, не попадает ли дуга по КОМПАНЬОНКЕ!
        comp_d = self._dist_point_to_arc(self.companion_pos, self.player_pos, ang, reach, half_cone)
        if comp_d:
            # Удар по компаньонке НЕ идёт дальше и не бьёт её — Сергей перехватывает его своим телом!
            self.try_hit_companion(source="slash", damage=42.0)

        # 2) Дуга маны отражает вражеские снаряды (`reflected = True`)!
        #    «Разрез маной» (cleave) не отражает ничего — он бьёт, а не защищает.
        reflected_any = 0
        _vamp_every = int(_sp.get("vampire_every", 0))
        for p in (() if _cleave else self.projectiles):
            if p.get("from_player") or not self._can_reflect(p):
                continue
            if reflected_any >= MAX_REFLECTIONS_PER_ACTION + int(_sp.get("reflect_bonus", 0)):
                break
            pp = pygame.Vector2(p["x"], p["y"])
            v = pp - self.player_pos
            if v.length() <= reach and abs(self._ang_diff(math.atan2(v.y, v.x), ang)) <= half_cone + 0.2:
                # 360° отражает в босса со всех сторон, обычная дуга — к курсору.
                _aim = None if _sp.get("fan360") else aim
                self._reflect_projectile(p, speed_mul=1.7, bonus_dmg=24.0 * float(_sp.get("dmg_mult", 1.0)), aim=_aim)
                reflected_any += 1
                # «Вампирская дуга»: +1 HP за каждый второй отражённый снаряд.
                if _vamp_every > 0 and reflected_any % _vamp_every == 0:
                    self.player_hp = min(self.max_player_hp, self.player_hp + 1.0)
        if reflected_any:
            self.app.sounds.play_synth("parry_ping", volume=0.95)

        # 3) Дуга бьёт Сергея и ломает ящики/бочки (ТОЛЬКО если не пытались бить компаньонку):
        if not comp_d:
            if _cleave:
                dmg = float(_sp.get("dmg_base", 14.4))
            else:
                dmg = (40.0 if self.femboy_timer <= 0 else 44.0) * float(_sp.get("dmg_mult", 1.0))
            bp = self.boss_pos - self.player_pos
            if bp.length() <= reach + BOSS_RADIUS * 0.6 and abs(self._ang_diff(math.atan2(bp.y, bp.x), ang)) <= half_cone:
                self.damage_boss(dmg, reflected=False, crit=False)
            self._hit_props_in_arc(ang, reach, half_cone, 36.0 if self.femboy_timer <= 0 else 75.0)
        return True

    def _cleave_swing_fx(self, aim: pygame.Vector2, ang: float, reach: float) -> None:
        """Эпичный замах «Разреза маной»: три дуги, ударная волна, искры и тряска."""
        cx, cy = self.player_pos.x, self.player_pos.y - 24.0
        self.fx.slash_arc_fx(cx, cy, ang - 0.22, reach * 1.02, color=(255, 176, 72))
        self.fx.slash_arc_fx(cx, cy, ang, reach * 1.16, color=(255, 246, 196))
        self.fx.slash_arc_fx(cx, cy, ang + 0.22, reach * 1.02, color=(255, 214, 108))
        self.fx.waves.append(_make_wave(cx + aim.x * 40.0, cy + aim.y * 40.0,
                                        reach * 0.9, 0.3, (255, 214, 110), 7))
        self.fx.hit_burst(cx + aim.x * reach * 0.55, cy + aim.y * reach * 0.55,
                          color=(255, 232, 150), count=24, speed=300)
        self.fx.shake(7.0, 0.18)
        self.app.sounds.play_synth("hit_crit", volume=0.6, cooldown=0.12)

    # --- Подкоп Алексея Навального (способность с базой «dig») ------------
    def _dig_rooted(self) -> bool:
        """Идёт зарывание (1.5 с корня перед ямой)."""
        return self._dig_enter_t > 0.0

    def _dig_busy(self) -> bool:
        return self._dig_enter_t > 0.0 or self.dig_timer > 0.0

    def do_dig(self) -> bool:
        """Начать подкоп: 1.5 с корня → яма до 15 с (20 маны, откат 50 с).

        В яме: входящий урон −80%, +3 HP/с, −2 маны/с (пассивный реген при
        этом молчит), движение сквозь Сергея капает ему `pass_dps` урона в
        секунду. Мана кончилась — вылезаем. Форма фембоя слетает.

        Задумано именно так: отдельного шестого слота под dig нет (занимает
        один из пяти слотов, отдельной клавиши G нет — только клавиша
        слота), отменить можно повторным нажатием клавиши слота (в том
        числе в фазе зарывания), в фазе зарывания снижения урона нет,
        полного запрета действий в яме нет.
        """
        if getattr(self, "ejected", False):
            return False
        if self.dig_cd > 0.0 or self._dig_busy():
            return False
        p = self._ability_params("dig")
        # Цена подкопа — всегда ровно 20 маны: списываем напрямую мимо
        # общего _ability_cost, поэтому надбавка за хмель и «Руна экономии»
        # её не меняют.
        _dig_cost = 20.0
        if self.player_mana < _dig_cost:
            self.fx.notice("Подкопу нужно 20 маны", (226, 196, 140), duration=1.6)
            self.app.sounds.play_synth("ui_error", volume=0.5)
            return False
        self.player_mana -= _dig_cost
        self.mana_spent_total += _dig_cost
        self.dig_cd = float(p.get("cd", 50.0))
        self._dig_enter_t = float(p.get("enter_time", 1.5))
        self._dig_hp_acc = 0.0
        self._dig_pass_acc = 0.0
        # Пока лезем в землю — форма фембоя, щит, парри и рывок слетают.
        self.femboy_timer = 0.0
        self.parry_timer = 0.0
        self.shield_timer = 0.0
        self.shield_hp = 0.0
        self.dash_timer = 0.0
        self._blink_hold = None
        self._dozer_note_action()
        self.app.sounds.play_synth("puddle_splat", volume=0.9)
        self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 6.0,
                          color=(150, 112, 68), count=22, speed=190)
        self.fx.waves.append(_make_wave(self.player_pos.x, self.player_pos.y,
                                        96, 0.4, (176, 132, 82), 5))
        return True

    def _end_dig(self, reason: str = "") -> None:
        """Вылезти из ямы (по времени, по мане или по повторному нажатию)."""
        was_in_pit = self.dig_timer > 0.0
        self._dig_enter_t = 0.0
        self.dig_timer = 0.0
        self._dig_hp_acc = 0.0
        self._dig_pass_acc = 0.0
        if was_in_pit:
            self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 6.0,
                              color=(170, 128, 78), count=24, speed=230)
            self.fx.waves.append(_make_wave(self.player_pos.x, self.player_pos.y,
                                            118, 0.42, (206, 164, 104), 6))
            self.app.sounds.play_synth("puddle_splat", volume=0.8)
            if reason:
                self.fx.notice(f"Подкоп: {reason}", (226, 196, 140), duration=1.4)

    def _update_dig(self, dt: float) -> None:
        """Тикает подкоп: корень → яма (реген HP, слив маны, урон сквозь Сергея)."""
        p = self._ability_params("dig")
        if self._dig_enter_t > 0.0:
            self._dig_enter_t = max(0.0, self._dig_enter_t - dt)
            if self._dig_enter_t <= 0.0:
                self.dig_timer = float(p.get("duration", DIG_MAX_DURATION))
                self.app.sounds.play_synth("teleport", volume=0.7)
                self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 6.0,
                                  color=(150, 112, 68), count=28, speed=240)
                self.fx.waves.append(_make_wave(self.player_pos.x, self.player_pos.y,
                                                124, 0.45, (206, 164, 104), 6))
            return
        if self.dig_timer <= 0.0:
            return
        self.dig_timer = max(0.0, self.dig_timer - dt)
        # +HP/с в яме (целыми единицами, как «Тёплое сердце»).
        regen = float(p.get("regen_hp", 3.0))
        if regen > 0.0 and self.player_hp > 0.0:
            self._dig_hp_acc += regen * dt
            whole = int(self._dig_hp_acc)
            if whole:
                self._dig_hp_acc -= whole
                self.player_hp = min(self.max_player_hp, self.player_hp + whole)
        # −мана/с: яма сама тянет ману, и на нуле приходится вылезать.
        drain = float(p.get("mana_drain", 2.0))
        if drain > 0.0 and not self.cheat_infinite_mana:
            self.player_mana = max(0.0, self.player_mana - drain * dt)
        # Сквозь Сергея: пока яма под ним — ему капает урон.
        pass_dps = float(p.get("pass_dps", 20.0))
        if pass_dps > 0.0:
            reach = BOSS_RADIUS + PLAYER_RADIUS + 12.0
            if self.boss_pos.distance_to(self.player_pos) <= reach:
                dealt = self.damage_boss(pass_dps * dt, source="dig", quiet=True)
                if dealt > 0.0:
                    self._dig_pass_acc += dealt
                    if self._dig_pass_acc >= 10.0:
                        self.fx.damage_text(self.boss_pos.x + self.rng.uniform(-12, 12),
                                            self.boss_pos.y - 150.0,
                                            f"-{int(round(self._dig_pass_acc))}",
                                            (226, 196, 140), crit=False)
                        self._dig_pass_acc = 0.0
        if self.state != "fight":
            return
        if drain > 0.0 and not self.cheat_infinite_mana and self.player_mana <= 0.0:
            self._end_dig("мана кончилась")
        elif self.dig_timer <= 0.0:
            self._end_dig("время вышло")

    def do_parry(self) -> bool:
        if getattr(self, "ejected", False):
            return False
        if self.parry_cd > 0 or not self._spend_ability(0):
            return False
        _pp = self._ability_params("parry")
        self.parry_cd = 0.85 * float(_pp.get("cd_mult", 1.0))
        self._dozer_note_action()
        self.parry_timer = 0.42 * float(_pp.get("window_mult", 1.0))
        self._parry_reflections_left = MAX_REFLECTIONS_PER_ACTION + int(_pp.get("reflect_bonus", 0))
        self.parry_flash = 0.42
        self.app.sounds.play_synth("parry_ping", volume=1.0)
        self.fx.waves.append(_make_wave(self.player_pos.x, self.player_pos.y - 24, 90, 0.32, (150, 240, 255), 5))

        # Мгновенное парирование всех снарядов прямо рядом с игроком (радиус 95px) — ощущается парированием!
        for p in self.projectiles:
            if self._parry_reflections_left <= 0:
                break
            if self._can_reflect(p) and math.hypot(p["x"] - self.player_pos.x, p["y"] - self.player_pos.y) <= 105.0:
                if self._reflect_projectile(p, speed_mul=1.85, bonus_dmg=28.0 * float(_pp.get("dmg_mult", 1.0))):
                    self._parry_reflections_left -= 1

        # Если в этот момент Сергей занес руку для ближнего удара (melee_smack в стадии удара) — паррируем его!
        smack = self._attack("melee_smack")
        if smack and smack.get("phase") == "strike" and self.boss_pos.distance_to(self.player_pos) < 210:
            smack["done_missed"] = True
            self._apply_stun(1.3, "парирование")
            self._end_attack(smack)
            self._boss_melee_missed(parried_by_parry=True)
        return True

    def try_femboy_ult(self) -> bool:
        if getattr(self, "ejected", False):
            return False
        if self.femboy_timer > 0.5 or self.ult_cd > 0.0 or not self._spend_ability(0):
            return False
        _ls = getattr(self, "_loadout_stats", None) or {}
        self.femboy_timer = float(FEMBOY_DURATION) + float(_ls.get("femboy_duration_bonus", 0.0))
        self.ult_cd = 25.0 * float(_ls.get("ult_cd_mult", 1.0))
        self._dozer_note_action()
        self.app.profile.add_stat("femboy_ults", 1, save=True)
        self.app.achievements.grant("femboy_first")
        self.app.achievements.refresh(silent=False)
        self.app.sounds.play_synth("achievement", volume=0.8)
        self.app.sounds.play_synth("sonic_boom", volume=0.7)
        # Всегда при превращении в фембой-форму — фраза Сергея про потраченную на него абилку.
        self._play_sergey_voice(VOICE_FEMBOY_ABILKA)
        self.fx.waves.append(_make_wave(self.player_pos.x, self.player_pos.y, 280, 0.6, (255, 120, 220), 10))
        self.fx.shake(14, 0.4)
        self.emote_sys.emit_burst(["eyes-hearts", "inloved", "wink", "kiss"], self.player_pos.x, self.player_pos.y - 75,
                                  count=28, radius_speed=320, life=2.4, scale=1.2, screen=False)
        # Сергей реагирует по каноничной фразе из dialogue_lines:
        line = self.rng.choice(FEMBOY_REACT_SERGEY)
        self.say("Сергей", line[0], line[1], life=5.0)
        self._spawn_boss_emotes(line[1], count=12)
        self._spawn_player_emotes(["eyes-hearts", "wink"], count=16)
        return True

    def _dist_point_to_arc(self, point: pygame.Vector2, center: pygame.Vector2, ang: float, reach: float, half_cone: float) -> bool:
        v = point - center
        if v.length() <= reach and abs(self._ang_diff(math.atan2(v.y, v.x), ang)) <= half_cone:
            return True
        return False

    @staticmethod
    def _ang_diff(a: float, b: float) -> float:
        return (a - b + math.pi) % (math.tau) - math.pi

    @staticmethod
    def _can_reflect(p: dict) -> bool:
        return not p.get("from_player") and p.get("age", 0.0) >= REFLECT_MIN_AGE

    def _reflect_projectile(self, p: dict, speed_mul: float = 1.6, bonus_dmg: float = 24.0, aim=None) -> bool:
        if not self._can_reflect(p):
            return False
        p["reflected"] = True
        p["from_player"] = True
        p["dmg"] = float(p.get("dmg", 12.0)) * 2.4 + bonus_dmg
        target = pygame.Vector2(self.boss_pos.x, self.boss_pos.y - 72)
        to_boss = target - pygame.Vector2(p["x"], p["y"])
        if aim is None:
            # Парирование R сохраняет прежнее поведение.
            dirv = to_boss.normalize() if to_boss.length_squared() > 1 else pygame.Vector2(0, -1)
        else:
            dirv = pygame.Vector2(aim).normalize()
            if to_boss.length_squared() > 1:
                boss_dir = to_boss.normalize()
                # Ассист только когда цель совсем рядом с линией прицеливания.
                if abs(dirv.angle_to(boss_dir)) <= 9.0:
                    dirv = boss_dir
        speed = max(560.0, math.hypot(p["vx"], p["vy"]) * speed_mul)
        p["vx"] = dirv.x * speed
        p["vy"] = dirv.y * speed
        p["life"] = 4.8
        p["r"] = max(p.get("r", 10.0), 14.0)
        self.reflect_count += 1
        self.app.profile.add_stat("parries_on_misses", 0, save=False)
        self.fx.hit_burst(p["x"], p["y"], color=(255, 240, 120), count=10, speed=180)
        return True

    def _try_thorn_reflect(self, p: dict) -> bool:
        """«Щит-колючка»: живой щит ловит снаряд и отправляет его в Сергея.

        Щит, как и всегда, съедает урон снаряда (иначе колючка была бы
        бесплатной неуязвимостью), а обратно летит отражение с уроном
        `старый_урон * 2.4`, поделённым на `thorn_div` (3) и округлённым
        вниз до целого — но не меньше 1.
        """
        if (p.get("from_player") or self.shield_timer <= 0.0 or self.shield_hp <= 0.0
                or not self._can_reflect(p)):
            return False
        _sp = self._ability_params("shield")
        if not _sp.get("thorn", False):
            return False
        preset = self._preset()
        raw = (float(p.get("dmg", 12.0)) * float(preset["damage"])
               * float(preset.get("player_damage_mult", 1.0))
               * float((getattr(self, "_loadout_stats", None) or {}).get("damage_taken_mult", 1.0))
               * float(getattr(self, "cheat_damage_taken_mult", 1.0)))
        absorbed = min(self.shield_hp, raw)
        self.shield_hp -= absorbed
        self.app.sounds.play_synth("shield", volume=0.8, cooldown=0.15)
        self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 25, color=(110, 230, 255), count=8, speed=150)
        if self.shield_hp <= 0:
            self.shield_timer = 0.0
            self.app.sounds.play_synth("shield_break", volume=0.9)
        if not self._reflect_projectile(p, speed_mul=1.45, bonus_dmg=0.0):
            return True
        p["dmg"] = max(1.0, float(int(float(p.get("dmg", 0.0))) // int(_sp.get("thorn_div", 3))))
        self.app.sounds.play_synth("parry_ping", volume=0.9)
        return True

    def _hurt_player_from_attack(self, amount: float, source: str = "", *, tick_invuln: float | None = None,
                                 pierce_dodge: bool = False) -> bool:
        """Урон от атак/снарядов/лучей врага с базовым множителем `ENEMY_DAMAGE_BASE_MULT`."""
        kwargs: dict = {"source": source}
        if tick_invuln is not None:
            kwargs["tick_invuln"] = tick_invuln
        if pierce_dodge:
            kwargs["pierce_dodge"] = pierce_dodge
        return self._hurt_player(float(amount) * ENEMY_DAMAGE_BASE_MULT, **kwargs)

    def _blood_enabled(self) -> bool:
        """Спрайты с ранами: настройка «Спрайты димаса ботяры с ранами» (по умолчанию ВЫКЛЮЧЕНА)."""
        try:
            return bool(self.app.settings.get("show_blood", False))
        except Exception:
            return False

    def _player_blood_ratio(self) -> float | None:
        """Доля оставшегося HP для кровавых спрайтов (None — кровь выключена)."""
        if not self._blood_enabled():
            return None
        hp_max = float(getattr(self, "max_player_hp", 0.0) or 0.0)
        if hp_max <= 0.0:
            return None
        return max(0.0, min(1.0, float(self.player_hp) / hp_max))

    def _blood_on_hit(self, dmg: float) -> None:
        """Брызги крови на месте попадания (только если кровь включена в настройках)."""
        if dmg <= 0 or not self._blood_enabled():
            return
        count = int(max(6, min(24, 6 + dmg * 0.55)))
        speed = min(340.0, 150.0 + dmg * 5.5)
        self.fx.blood_burst(self.player_pos.x, self.player_pos.y - 28, count=count, speed=speed)

    def _hurt_player(self, amount: float, source: str = "", *, tick_invuln: float | None = None,
                     pierce_dodge: bool = False) -> bool:
        """Наносит игроку урон. Игрок в рывке (invuln) или в окне парирования урон не получает.

        `tick_invuln` — для постепенного урона (лазеры): вместо стандартных 0.35 с неуязвимости
        после попадания ставит короткий `tick_invuln`, чтобы лучи били честными тиками по DPS,
        а не каждый кадр (раньше щит от луча таял за ~4 кадра: поглощение не давало неуязвимости).

        `pierce_dodge` — удар по площади, от которого рывок и парирование не спасают (щит держит).
        """
        if amount <= 0 or self.state != "fight" or self.cheat_god:
            return False
        if self.parry_timer > 0 and not pierce_dodge:
            self.parry_count += 1
            self.app.sounds.play_synth("parry_ping", volume=1.0)
            return False
        if self.invuln_timer > 0 and not pierce_dodge:
            return False

        preset = self._preset()
        _ls = getattr(self, "_loadout_stats", None) or {}
        # «Зеркальная броня» / «Толстая кожа» режут входящий урон до щита/смерти.
        _taken_mult = float(_ls.get("damage_taken_mult", 1.0))
        # «Последний рубеж»: при HP < 30% входящий урон −30%.
        if _ls.get("low_hp_dr") and self.player_hp < float(_ls.get("low_hp_threshold", 0.30)) * self.max_player_hp:
            _taken_mult *= max(0.0, 1.0 - float(_ls["low_hp_dr"]))
        # Подкоп: только в яме (dig_timer > 0) входящий урон режется на
        # `dr_reduction` (по умолчанию −80%). В фазе зарывания (_dig_enter_t)
        # снижения урона намеренно нет — так задумано.
        _dig_dr = 0.0
        if self.dig_timer > 0.0:
            _dig_dr = float(self._ability_params("dig").get("dr_reduction", 0.8))
        dmg = (float(amount) * float(preset["damage"])
               * float(preset.get("player_damage_mult", 1.0))
               * _taken_mult
               * max(0.0, 1.0 - _dig_dr)
               * float(getattr(self, "cheat_damage_taken_mult", 1.0)))

        # Пузырь-щит поглощает урон первым:
        if self.shield_timer > 0 and self.shield_hp > 0:
            absorbed = min(self.shield_hp, dmg)
            self.shield_hp -= absorbed
            dmg -= absorbed
            # «Щит-пиявка»: 20% поглощённого урона возвращается в HP.
            _leech = float(self._ability_params("shield").get("leech", 0.0))
            if _leech > 0.0 and absorbed > 0.0:
                self.player_hp = min(self.max_player_hp, self.player_hp + absorbed * _leech)
            self.app.sounds.play_synth("shield", volume=0.8, cooldown=0.15)
            self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 25, color=(110, 230, 255), count=8, speed=150)
            if self.shield_hp <= 0:
                self.shield_timer = 0.0
                self.app.sounds.play_synth("shield_break", volume=0.9)

        if dmg <= 0:
            return False
        self.player_hp = max(0.0, self.player_hp - dmg)
        self.damage_taken += dmg
        self.app.profile.add_stat("damage_taken", dmg, save=False)
        # Короткая защита от мгновенного комбо в 0 HP (у лазеров — короткий тиковый интервал):
        self.invuln_timer = max(self.invuln_timer, 0.35 if tick_invuln is None else float(tick_invuln))
        self.hurt_flash = 0.24
        self.fx.shake(min(14.0, dmg * 0.55), 0.2)
        self.fx.damage_text(self.player_pos.x, self.player_pos.y - 50, f"-{int(round(dmg))}", (255, 92, 110), crit=dmg >= 22)
        self.app.sounds.play_synth("hurt", volume=0.9, cooldown=0.15)
        self._spawn_player_emotes(["hurt", "scared"], count=3)
        self._blood_on_hit(dmg)
        # Голос Сергея по урону игрока: суммарные 40 за бой («ботиночок», 10% помеченных
        # боёв, один раз) и фронт окна 40 HP за 3 с (30% на аура/ловушку). Считаем только
        # фактический урон по HP (`dmg` уже после щита); на смертельном ударе фразу не
        # запускаем — её тут же заглушит hush-фаза смерти, а решение директора уже принято.
        _voices = getattr(self, "_sergey_voices", None)
        if _voices is not None:
            _voice_spec = _voices.note_player_damage(dmg, self.battle_time)
            if _voice_spec is not None and self.player_hp > 0.0:
                self._play_sergey_voice(_voice_spec)
        if self.player_hp <= 0 and self.state == "fight":
            # «Предсмертный рывок»: смертельный удар один раз за бой даёт 3 с
            # неуязвимости и ×2 урона вместо смерти (скриптованную смерть не отменяет).
            if (_ls.get("last_stand") and not getattr(self, "_last_stand_used", False)
                    and not getattr(self, "scripted_death", False)):
                self._last_stand_used = True
                self._last_stand_timer = float(_ls.get("last_stand_dur", 3.0))
                self.player_hp = 1.0
                self.invuln_timer = max(self.invuln_timer, self._last_stand_timer)
                self.fx.damage_text(self.player_pos.x, self.player_pos.y - 70,
                                    "ПРЕДСМЕРТНЫЙ РЫВОК!", (255, 100, 100), crit=True)
                self.app.sounds.play_synth("achievement", volume=0.8)
                return True
            # «Перо феникса»: смертельный удар один раз воскрешает с 30% HP
            # вместо смерти (скриптованную смерть Дня 2 не отменяет).
            if (_ls.get("phoenix") and not getattr(self, "_phoenix_used", False)
                    and not getattr(self, "scripted_death", False)):
                self._phoenix_used = True
                self.player_hp = max(1.0, self.max_player_hp * 0.30)
                self.invuln_timer = max(self.invuln_timer, 2.0)
                self.fx.damage_text(self.player_pos.x, self.player_pos.y - 70,
                                    "ФЕНИКС!", (255, 196, 110), crit=True)
                self.app.sounds.play_synth("achievement", volume=0.8)
                return True
            self._death_cause = source
            self._enter_death()
        return True

    # ------------------------------------------------------------------
    # Ящики, бочки, зелья
    # ------------------------------------------------------------------
    def _spawn_initial_pickups(self) -> None:
        for i, pos in enumerate(((170, 290), (-190, 270), (0, 120), (290, 30), (-300, 20))):
            kind = "potion" if i % 2 == 0 else "heart"
            self.pickups.append({"kind": kind, "x": float(pos[0]), "y": float(pos[1]), "t": self.rng.uniform(0, 5)})

    def _damage_props_at(self, x: float, y: float, radius: float, dmg: float) -> None:
        for pr in self.arena.props:
            if not pr.alive or pr.kind not in ("crate", "barrel"):
                continue
            if math.hypot(pr.x - x, pr.y - y) <= radius + pr.radius:
                self._damage_prop(pr, dmg)

    def _hit_props_in_arc(self, ang: float, reach: float, half_cone: float, dmg: float) -> None:
        for pr in self.arena.props:
            if not pr.alive or pr.kind not in ("crate", "barrel"):
                continue
            dx, dy = pr.x - self.player_pos.x, pr.y - self.player_pos.y
            if math.hypot(dx, dy) <= reach + pr.radius and abs(self._ang_diff(math.atan2(dy, dx), ang)) <= half_cone:
                self._damage_prop(pr, dmg)

    def _damage_prop(self, pr, dmg: float) -> None:
        if not pr.alive:
            return
        pr.hp -= dmg
        pr.hit_flash = 0.15
        pr.shake_t = 0.2
        self.app.sounds.play_synth("slash", volume=0.5, cooldown=0.08)
        if pr.hp <= 0:
            pr.alive = False
            self.app.sounds.play_synth("shatter" if pr.kind == "crate" else "expl_pop", volume=0.95)
            self.fx.hit_burst(pr.x, pr.y - 20, color=(206, 152, 84) if pr.kind == "crate" else (255, 170, 60), count=18, speed=210)
            if pr.kind == "crate":
                self.app.profile.add_stat("crates_broken", 1, save=False)
                self.app.achievements.refresh(silent=True)
                if self.rng.random() < RARE_POTION_DROP_CHANCE:
                    kind = self.rng.choice(RARE_POTIONS)
                else:
                    kind = "potion" if self.rng.random() < 0.72 else "heart"
                self.pickups.append({"kind": kind, "x": pr.x, "y": pr.y, "t": 0.0})
            elif pr.kind == "barrel":
                # Бочка взрывается: сильно бьёт Сергея (если близко), а игрока — ТОЛЬКО если он рядом!
                # (раньше игрок получал 10 урона всегда, даже разбив бочку с другого конца арены)
                self.fx.explosion(pr.x, pr.y, "frag", scale=1.25)
                self.app.sounds.play_synth("expl_tnt", volume=1.0)
                self.emote_sys.emit("amazed", pr.x, pr.y - 20, count=5, world_space=True)
                if self.boss_pos.distance_to(pygame.Vector2(pr.x, pr.y)) < 165.0:
                    self.damage_boss(55.0, source="barrel")
                if self.player_pos.distance_to(pygame.Vector2(pr.x, pr.y)) <= 130.0:
                    hurt = self._hurt_player(10.0, source="barrel")
                    if hurt and self.player_hp > 0 and self.state == "fight":
                        self._eject_player_from_explosion(pr.x, pr.y)

    def _eject_player_from_explosion(self, src_x: float, src_y: float) -> None:
        """Взрыв бочки рядом: игрок станится и подлетает как на питбайке во 2-м дне сюжетки (без фраз)."""
        self.ejected = True
        self.eject_t = 0.0
        self.eject_spin = 0.0
        diff = self.player_pos - pygame.Vector2(src_x, src_y)
        if diff.length_squared() > 0.01:
            dir_vec = diff.normalize()
        else:
            dir_vec = pygame.Vector2(0.0, 1.0)
        self.eject_vel = dir_vec * 380.0
        self._eject_pos = pygame.Vector2(self.player_pos)
        self.player_moving = False
        self.dash_timer = 0.0
        self._blink_hold = None

    def _update_eject(self, dt: float) -> None:
        self.eject_t += dt
        self.eject_spin += 560.0 * dt
        pos = getattr(self, "_eject_pos", self.player_pos)
        pos += self.eject_vel * dt
        self.eject_vel *= math.exp(-2.4 * dt)
        if not self.cheat_noclip:
            pos = self.arena.push_out(pos, PLAYER_RADIUS)
            pos = clamp_to_arena(pos, margin=PLAYER_RADIUS + 4.0)
        self.player_pos.update(pos.x, pos.y)
        self.player_moving = False
        if self.eject_t >= 0.85:
            self.ejected = False
            self.player_dir = "down"

    def _apply_pickup(self, pk: dict) -> None:
        kind = pk["kind"]
        px, py = self.player_pos.x, self.player_pos.y - 40
        if kind == "potion":
            self.player_mana = min(self.max_player_mana, self.player_mana + 26.0)
            self.app.profile.add_stat("potions_collected", 1, save=False)
            self.app.sounds.play_synth("potion", volume=0.95)
            self.fx.damage_text(px, py, "+мана", (100, 225, 255), crit=False)
            self.emote_sys.emit(["wink"], pk["x"], pk["y"], count=3, world_space=True)
        elif kind == "heart":
            self.player_hp = min(self.max_player_hp, self.player_hp + 20.0)
            self.app.sounds.play_synth("potion", volume=0.8)
            self.fx.damage_text(px, py, "+HP", (120, 255, 140), crit=False)
            self.emote_sys.emit(["wink"], pk["x"], pk["y"], count=3, world_space=True)
        elif kind == "poison":
            if self._poison_dmg_left <= 0.0:
                self._poison_tick_t = POISON_TICK_SEC
            self._poison_dmg_left += POISON_TOTAL_DMG
            self.app.profile.add_stat("potions_collected", 1, save=False)
            self.app.achievements.grant("poison_pickup")
            self.app.sounds.play_synth("hurt", volume=0.65, cooldown=0.1)
            self.fx.damage_text(px, py, "ОТРАВЛЕНИЕ!", (104, 244, 108), crit=False)
            self.fx.notice("Выпил зелье отравления! (-5 HP каждые 0.5 с, не убивает)", (110, 244, 114), duration=2.4)
            self.fx.hit_burst(pk["x"], pk["y"] - 16, color=(86, 232, 92), count=14, speed=180)
            self.emote_sys.emit(["hurt", "scared"], pk["x"], pk["y"], count=3, world_space=True)
        elif kind == "rainbow":
            total_hp = int(self.rng.randint(RAINBOW_HP_MIN, RAINBOW_HP_MAX))
            total_mana = max(0, total_hp - 10)
            self._rainbow_hp_left += float(total_hp)
            self._rainbow_mana_left += float(total_mana)
            self._rainbow_ticks_left = RAINBOW_TICKS
            self._rainbow_tick_t = RAINBOW_TICK_SEC
            self.app.profile.add_stat("potions_collected", 1, save=False)
            self.app.sounds.play_synth("potion", volume=1.0)
            self.fx.damage_text(px, py, f"РАДУГА +{total_hp} HP / +{total_mana} маны", (255, 226, 110), crit=False)
            self.fx.notice(f"Радужное зелье! +{total_hp} HP и +{total_mana} маны постепенно", (255, 224, 128), duration=2.5)
            self.fx.hit_burst(pk["x"], pk["y"] - 16, color=(255, 196, 110), count=20, speed=210)
            self.emote_sys.emit(["yay", "eyes-hearts"], pk["x"], pk["y"], count=4, world_space=True)
        elif kind == "speed":
            self._speed_potion_timer = SPEED_POTION_DURATION
            self.app.profile.add_stat("potions_collected", 1, save=False)
            self.app.sounds.play_synth("potion", volume=0.95)
            self.fx.damage_text(px, py, f"СКОРОСТЬ! ({int(SPEED_POTION_DURATION)} с)", (104, 168, 255), crit=False)
            self.fx.hit_burst(pk["x"], pk["y"] - 16, color=(70, 148, 255), count=16, speed=220)
            self.emote_sys.emit(["yay"], pk["x"], pk["y"], count=3, world_space=True)
        elif kind == "vlad":
            self.app.profile.add_stat("potions_collected", 1, save=False)
            if float(getattr(self, "_vlad_cd", 0.0)) > 0.0:
                self._vlad_cd = 0.0
                self.app.sounds.play_synth("potion", volume=1.0)
                self.fx.damage_text(px, py, "ВЛАД ПЕРЕЗАРЯЖЕН!", (92, 244, 228), crit=False)
                self.fx.notice("Зелье Влада: призыв мгновенно готов!", (104, 244, 232), duration=2.2)
            elif int(getattr(self, "_vlad_extra_charges", 0)) < 1:
                self._vlad_extra_charges = 1
                self.app.sounds.play_synth("potion", volume=1.0)
                self.fx.damage_text(px, py, "ВЛАД: 2-й ЗАРЯД!", (255, 228, 108), crit=False)
                self.fx.notice("Зелье Влада: получен второй заряд призыва!", (255, 228, 118), duration=2.2)
            else:
                self.app.sounds.play_synth("potion", volume=0.65)
                self.fx.damage_text(px, py, "уже 2 заряда Влада", (190, 220, 230), crit=False)
            self.fx.hit_burst(pk["x"], pk["y"] - 16, color=(86, 236, 220), count=16, speed=200)
            self.emote_sys.emit(["wink", "yay"], pk["x"], pk["y"], count=3, world_space=True)
        elif kind == "teleport":
            self._blink_no_cd_timer = TELEPORT_NO_CD_DURATION
            self.blink_cd = 0.0
            self.app.profile.add_stat("potions_collected", 1, save=False)
            self.app.sounds.play_synth("teleport", volume=0.95)
            self.fx.damage_text(px, py, f"БЛИНК БЕЗ КД ({int(TELEPORT_NO_CD_DURATION)} с)!", (212, 134, 255), crit=False)
            self.fx.notice(f"Зелье телепортации: {int(TELEPORT_NO_CD_DURATION)} с без перезарядки блинка!", (216, 138, 255), duration=2.5)
            self.fx.hit_burst(pk["x"], pk["y"] - 16, color=(190, 96, 255), count=18, speed=230)
            self.emote_sys.emit(["amazed", "yay"], pk["x"], pk["y"], count=3, world_space=True)

    def _update_potion_effects(self, dt: float) -> None:
        if self.state != "fight" or dt <= 0.0:
            return
        # Зелье отравления: -5 HP каждые 0.5 с, пока не снесёт весь пул (30 урона),
        # но убить не может — всегда оставляет минимум 1 HP.
        if self._poison_dmg_left > 0.0:
            self._poison_tick_t -= dt
            while self._poison_tick_t <= 1e-9 and self._poison_dmg_left > 0.0 and self.state == "fight":
                self._poison_tick_t += POISON_TICK_SEC
                dmg = min(POISON_TICK_DMG, self._poison_dmg_left)
                self._poison_dmg_left = max(0.0, self._poison_dmg_left - dmg)
                if self.cheat_god:
                    continue
                if self.player_hp <= 1.0:
                    self.player_hp = 1.0
                    self.hurt_flash = max(self.hurt_flash, 0.12)
                    self.fx.damage_text(self.player_pos.x, self.player_pos.y - 52, "1 HP (яд)", (102, 242, 108), crit=False)
                    self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 24, color=(82, 224, 90), count=3, speed=90)
                    continue
                applied = min(dmg, self.player_hp - 1.0)
                self.player_hp = max(1.0, self.player_hp - applied)
                self.damage_taken += applied
                self.app.profile.add_stat("damage_taken", applied, save=False)
                self.hurt_flash = max(self.hurt_flash, 0.14)
                self.fx.damage_text(self.player_pos.x, self.player_pos.y - 52, f"-{int(round(applied))} яд", (102, 242, 108), crit=False)
                self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 24, color=(82, 224, 90), count=5, speed=110)

        # Радужное зелье: каждые 0.5 с восстанавливает часть случайного пула HP (30..50) и маны (HP-10).
        if self._rainbow_ticks_left > 0:
            self._rainbow_tick_t -= dt
            while self._rainbow_tick_t <= 1e-9 and self._rainbow_ticks_left > 0:
                self._rainbow_tick_t += RAINBOW_TICK_SEC
                n = self._rainbow_ticks_left
                if n == 1:
                    hp_gain = self._rainbow_hp_left
                    mana_gain = self._rainbow_mana_left
                else:
                    hp_gain = float(round(self._rainbow_hp_left / n))
                    mana_gain = float(round(self._rainbow_mana_left / n))
                self._rainbow_hp_left = max(0.0, self._rainbow_hp_left - hp_gain)
                self._rainbow_mana_left = max(0.0, self._rainbow_mana_left - mana_gain)
                self._rainbow_ticks_left -= 1
                if hp_gain > 0:
                    self.player_hp = min(self.max_player_hp, self.player_hp + hp_gain)
                if mana_gain > 0:
                    self.player_mana = min(self.max_player_mana, self.player_mana + mana_gain)
                rb_col = (
                    (255, 118, 128), (255, 198, 92), (120, 246, 134),
                    (98, 212, 255), (206, 134, 255), (255, 148, 220),
                )[(RAINBOW_TICKS - n) % 6]
                self.fx.damage_text(
                    self.player_pos.x, self.player_pos.y - 54,
                    f"+{int(round(hp_gain))} HP +{int(round(mana_gain))} мана", rb_col, crit=False,
                )
                self.fx.hit_burst(self.player_pos.x, self.player_pos.y - 24, color=rb_col, count=6, speed=120)

    def _update_pickups(self, dt: float) -> None:
        keep = []
        for pk in self.pickups:
            pk["t"] += dt
            d = math.hypot(pk["x"] - self.player_pos.x, pk["y"] - self.player_pos.y)
            if d < (62.0 if self.femboy_timer > 0 else 44.0):
                self._apply_pickup(pk)
                continue
            keep.append(pk)
        self.pickups = keep
        self._update_anime_maps(dt)
        self._update_potion_effects(dt)
        # Раз в ~11 секунд на арене появляется новая банка маны (если их стало мало):
        if len(self.pickups) < 4 and self.rng.random() < dt * 0.15:
            ang = self.rng.uniform(0, math.tau)
            rr = self.rng.uniform(120, 620)
            self.pickups.append({"kind": self.rng.choice(("potion", "heart")), "x": math.cos(ang) * rr, "y": math.sin(ang) * rr, "t": 0.0})

    # ------------------------------------------------------------------
    # «Суперсекретный музей аниме девочек»: карта старого музея из кармана Сергея
    # ------------------------------------------------------------------
    def _maybe_drop_anime_map(self) -> bool:
        """Стан Сергея: с шансом 10% из его кармана выпадает карта старого музея.

        Одна карта за попытку (на земле или уже в кармане игрока) — чтобы арена не
        зарастала картами, а каждая разблокировка оставалась событием.
        Сюжетные бои ничего не пишут в профиль (там фальшивое сохранение) — в них
        карта не выпадает.
        """
        if self.state != "fight" or getattr(self, "story_mode", False):
            return False
        if self.anime_map_carried or self.anime_maps or self._anime_unlock_done:
            return False
        if float(self.rng.random()) >= anime_museum_data.DROP_CHANCE:
            return False
        self.anime_maps.append({
            "x": float(self.boss_pos.x),
            "y": float(self.boss_pos.y),
            "t": 0.0,
        })
        self.fx.notice("Из кармана Сергея что-то выпало!", (255, 214, 120), duration=2.4)
        self.app.sounds.play_synth("ui_toggle", volume=0.6, cooldown=0.2)
        return True

    def _update_anime_maps(self, dt: float) -> None:
        """Подбор карт с земли: как зелья, но со своим списком и без лимита на арене."""
        if not self.anime_maps:
            return
        radius = 62.0 if self.femboy_timer > 0 else 44.0
        keep: list[dict] = []
        for mp in self.anime_maps:
            mp["t"] = float(mp.get("t", 0.0)) + dt
            if math.hypot(mp["x"] - self.player_pos.x, mp["y"] - self.player_pos.y) < radius:
                self._pickup_anime_map(mp)
                continue
            keep.append(mp)
        self.anime_maps = keep

    def _pickup_anime_map(self, mp: dict) -> None:
        """Игрок подобрал карту: иконка появляется в HUD, разблокировка — в конце боя."""
        self.anime_map_carried = True
        self.app.sounds.play_synth("achievement", volume=0.85)
        self.fx.damage_text(self.player_pos.x, self.player_pos.y - 56, "КАРТА МУЗЕЯ!",
                           (255, 220, 120), crit=True)
        self.fx.hit_burst(mp["x"], mp["y"] - 16, color=(255, 206, 96), count=18, speed=210)
        self.fx.notice("Карта старого музея у тебя! В конце боя откроется картинка",
                       (255, 226, 128), duration=3.0)
        self.emote_sys.emit(["eyes-hearts", "yay"], mp["x"], mp["y"], count=4, world_space=True)
        profile = getattr(self.app, "profile", None)
        if profile is not None:
            try:
                anime_museum_data.register_map_found(profile)
                profile.save()          # «найдено карт» не должно потеряться при выходе
            except Exception:
                pass

    def flush_anime_museum_unlock(self, reason: str = "") -> str | None:
        """Разблокировать случайную картинку музея, если карта была подобрана.

        Вызывается на ЛЮБОМ конце боя — победа, поражение, сдача — и при выходе из
        боя в главное меню (`leave`). Повторные вызовы ничего не делают: карта
        сгорает ровно один раз за попытку.
        """
        if not self.anime_map_carried or self._anime_unlock_done:
            return None
        self._anime_unlock_done = True
        self.anime_map_carried = False
        if getattr(self, "story_mode", False):
            return None
        profile = getattr(self.app, "profile", None)
        if profile is None:
            return None
        try:
            image = anime_museum_data.unlock_random_image(profile, rng=self.rng)
        except Exception:
            image = None
        if image is None:
            return None
        self._anime_last_unlock = image
        self._anime_unlock_reason = reason
        # Оверлей музея в настройках покажет свежую картинку и поздоровается с игроком:
        try:
            self.app._pending_anime_unlock = image
        except Exception:
            pass
        self.fx.notice(f"Музей аниме девочек: открыто фото №{image.split('.')[0]}!", (255, 226, 128), duration=3.0)
        return image

    # ------------------------------------------------------------------
    # КОМПАНЬОНКА: ходит рядом с Сергеем, прячется за его спину, КИДАЕТ (Аня — помидоры, Фам Суль — головы)
    # Все удары/клики по компаньонке НЕ бьют её — Сергей перехватывает их НА СЕБЯ!
    # ------------------------------------------------------------------
    def _update_companion(self, dt: float) -> None:
        # Пассивный эмоциональный шарм и отряхивание после пива: компаньонка почти всегда невредима.
        self.comp_hide_say_cd = max(0.0, self.comp_hide_say_cd - dt)
        self.comp_emote_cd = max(0.0, self.comp_emote_cd - dt)
        self.comp_intercept_cd = max(0.0, self.comp_intercept_cd - dt)

        if self.mode == MODE_ANYA and self.anya_rush is not None:
            self._update_anya_rush(dt)
            return

        d_to_player = self.companion_pos.distance_to(self.player_pos)
        should_hide = d_to_player < COMPANION_HIDE_DISTANCE or (self.companion_hiding and d_to_player < COMPANION_SAFE_DISTANCE)

        if should_hide and not self.companion_hiding:
            self.companion_hiding = True
            self.app.profile.add_stat("companion_hides", 1, save=False)
            lines = HIDE_LINES_ANYA if self.mode == MODE_ANYA else HIDE_LINES_FAMSUL
            t, em = self.rng.choice(lines)
            self.say(self.companion_name, t, em, life=4.0)
            self.emote_sys.emit(em, self.companion_pos.x, self.companion_pos.y - 110, count=7, world_space=True)
        elif not should_hide and self.companion_hiding:
            self.companion_hiding = False

        # Целевая позиция компаньонки:
        bp, pp = self.boss_pos, self.player_pos
        away_from_player = pygame.Vector2(bp.x - pp.x, bp.y - pp.y)
        if away_from_player.length_squared() < 4:
            away_from_player = pygame.Vector2(0, -1)
        away_from_player.normalize_ip()
        perp = pygame.Vector2(-away_from_player.y, away_from_player.x)

        if self.companion_hiding:
            # Прямо ЗА СПИНОЙ Сергея (между спиной Сергея и взглядом босса — на 56px позади него, слегка выглядывает бочком):
            target = bp + away_from_player * 32.0 + perp * (54.0 + 10.0 * math.sin(self.time * 2.6))
        else:
            # Рядом с Сергеем с открытого от босса бока (`COMPANION_FOLLOW_OFFSET` = 105px):
            side_ang = math.atan2(away_from_player.y, away_from_player.x) + (math.pi * 0.42 * self.comp_side_sign)
            target = bp + pygame.Vector2(math.cos(side_ang), math.sin(side_ang)) * COMPANION_FOLLOW_OFFSET

        target = clamp_to_arena(target, margin=60.0)
        k = 1.0 - math.exp(-6.2 * dt)
        self.companion_pos += (target - self.companion_pos) * k

        # Периодические эмоции над компаньонкой — частицами в мире!
        if self.comp_emote_cd <= 0.0:
            self.comp_emote_cd = self.rng.uniform(4.0, 7.5)
            pool = ["wink", "smilingwithsweat"] if self.mode == MODE_ANYA else ["drunk", "kiss"]
            names = [n for n in pool if n in self.app.assets.emotes] or ["wink"]
            self.emote_sys.emit(names, self.companion_pos.x, self.companion_pos.y - 105, count=3, spread_x=18, speed=80, up_bias=-85, world_space=True)

        # Атаки компаньонки (она держится в стороне от игрока и помогает Сергею).
        # В сюжетном бою дня 1 компаньонки НЕ атакуют: там честная дуэль с одним
        # Сергеем, а помидоры/барьеры/головы — приёмы большого боя.
        if not self.companion_hiding and self.boss_stun <= 0.0 and not self._story_melee_only():
            self.comp_attack_cd -= dt
            if self.comp_attack_cd <= 0.0:
                if self.mode == MODE_ANYA:
                    # Аня чередует исходный залп с рывком и неоновым контролем зоны.
                    anya_attack = self.rng.choices(
                        ("anya_tomatoes", "anya_rush", "anya_zone_control"),
                        weights=(4, 3, 3), k=1)[0]
                    if anya_attack == "anya_tomatoes":
                        self._anya_tomato_volley()
                    elif anya_attack == "anya_rush":
                        self._anya_rush()
                    else:
                        self._anya_zone_control()
                    self.comp_attack_cd = self.rng.uniform(6.5, 8.5)
                else:
                    self._famsul_companion_heads()
                    self.comp_attack_cd = self.rng.uniform(6.0, 8.0)

    def _mouse_hits_companion(self, mpos: tuple[int, int]) -> bool:
        sx, sy = self.camera.world_to_screen_xy(self.companion_pos.x, self.companion_pos.y - 60)
        # Радиус вокруг тела компаньонки на экране:
        return math.hypot(mpos[0] - sx, mpos[1] - (sy - 10)) <= 56.0

    def _handle_direct_mouse_interactions(self, inp) -> None:
        if inp.mouse_pressed(1):
            mx, my = inp.mouse_pos
            # Кнопки шот-рулетки в HUD нет: вручную рулетку не открыть (только авто-таймер).
            # Попытка кликнуть / ударить мышкой прямо по компаньонке:
            if self._mouse_hits_companion((mx, my)) and self.state == "fight":
                self.try_hit_companion(source="click", damage=22.0)
                inp.pressed_mouse.discard(1)

    def try_hit_companion(self, source: str = "melee", damage: float = 20.0) -> dict:
        """Попытка ударить компаньонку (Аню или Фам Суль).

        Железное правило по ТЗ:
        - Компаньонка НЕ получает НИ ЕДИНИЦЫ урона (`companion_hp` не меняется никогда!);
        - Курсор мгновенно становится «запретом» (`15` из курсорного пака);
        - Сергей МГНОВЕННО перехватывает удар на себя: перемещается между игроком и компаньонкой,
          получает этот удар сам, звучит звук удара/отражения, над ним и ней летят эмоции-частицы,
          Сергей произносит реплику защиты, открывается атака кодекса `companion_intercept`,
          растут статы перехватов (`intercepts_by_sergey` -> ачивки `intercept_1` и `intercept_10`)!
        """
        self.companion_hp = self.companion_max_hp  # Явно подтверждаем: компаньонка в полном порядке!
        self.app.cursor_ctrl.show_forbidden(0.95)  # Курсор 15 «ЗАПРЕЩЕНО»!

        # Звуки перехвата: свист/звук удара + щит Сергея:
        self.app.sounds.play_synth("slash" if source != "projectile" else "hit_mana", volume=1.0, cooldown=0.05)
        self.app.sounds.play_synth("shield", volume=0.85, cooldown=0.08)

        # Сергей встаёт/прыгает между игроком и компаньонкой (перехватывает удар своим телом!):
        vec = self.player_pos - self.companion_pos
        if vec.length_squared() < 1:
            vec = pygame.Vector2(0, 1)
        vec.normalize_ip()
        intercept_point = self.companion_pos + vec * 52.0
        # Плавный рывок через вспышку пыли в точку перехвата:
        old_bp = pygame.Vector2(self.boss_pos)
        self.fx.hit_burst(old_bp.x, old_bp.y - 60, color=(255, 240, 180), count=10, speed=190)
        self.boss_pos = clamp_to_arena(intercept_point, margin=75.0)
        self.fx.hit_burst(self.boss_pos.x, self.boss_pos.y - 60, color=(120, 220, 255), count=20, speed=250)
        self.fx.waves.append(_make_wave(self.boss_pos.x, self.boss_pos.y - 60, 115, 0.3, (120, 220, 255), 5))

        # Наносим перехваченный удар САМОМУ СЕРГЕЮ (он прикрывает её своим телом!):
        # Даже если «damage=0» (клик без силы), Сергей отхватывает минимальный пыльный шлепок в 14 HP:
        intercept_dmg = max(14.0, float(damage))
        self.damage_boss(intercept_dmg, source="intercept", is_intercept=True)
        self.fx.damage_text(self.boss_pos.x, self.boss_pos.y - 135, "ЗА МНОЙ!", (120, 255, 210), crit=True)

        # Эмоции-частицы над Сергеем и компаньонкой:
        self.emote_sys.emit(["hug", "inloved", "VERYangry"], self.boss_pos.x, self.boss_pos.y - 130,
                           count=12, speed=180, up_bias=-150, life=2.2, scale=1.1, world_space=True)
        self.emote_sys.emit(["wink", "smilingwithsweat", "shocked"] if self.mode == MODE_ANYA else ["kiss", "drunk", "inloved"],
                           self.companion_pos.x, self.companion_pos.y - 115,
                           count=8, speed=130, up_bias=-120, life=2.3, scale=1.05, world_space=True)

        # Реплика защиты из `dialogue_lines.py`:
        lines = PROTECT_LINES_ANYA if self.mode == MODE_ANYA else PROTECT_LINES_FAMSUL
        if isinstance(lines[0], tuple):
            t, em = self.rng.choice(lines)
        else:
            t, em = self.rng.choice(lines), ["hug", "VERYangry"]
        self.say("Сергей", t, em, life=4.4)

        # Статы и достижения перехватов (с коротким троттлингом от автострельбы в упор):
        if self.comp_intercept_cd <= 0.0:
            self.comp_intercept_cd = 0.42
            self.comp_total_intercepts_here += 1
            self.app.profile.add_stat("intercepts_by_sergey", 1, save=False)
            self.app.achievements.refresh(silent=False)
            self.discover("companion_intercept")
        return {
            "companion_hp": self.companion_hp,
            "companion_damaged": False,
            "sergey_intercepted": True,
            "cursor_forbidden_id": self.app.cursor_ctrl.FORBIDDEN,
            "intercept_damage_to_sergey": intercept_dmg,
        }

    def _anya_tomato_volley(self) -> None:
        """Аня кидает помидоры в димаса ботяру (`anya_tomatoes` — открывается в кодексе только здесь!)."""
        self.discover("anya_tomatoes")
        cnt = 5 if self.boss_phase == 1 else 7
        for i in range(cnt):
            tx = self.player_pos.x + self.rng.uniform(-165, 165)
            ty = self.player_pos.y + self.rng.uniform(-165, 165)
            tp = clamp_to_arena(pygame.Vector2(tx, ty), margin=35.0)
            # Лобовой полёт помидора от компаньонки к точке падения (`from_companion=True`):
            self.hazards.append({
                "kind": "tomato_drop",
                "sx": self.companion_pos.x, "sy": self.companion_pos.y - 95.0,
                "x": tp.x, "y": tp.y,
                "t": -i * 0.16, "dur": 0.95 + i * 0.02,
                "r": 54.0, "dmg": 9.0, "exploded": False,
            })
        tline = self.rng.choice(COMPANION_ATTACK_LINES_ANYA)
        if isinstance(tline, tuple):
            self.say(self.companion_name, tline[0], tline[1], life=3.4)
            self.emote_sys.emit(tline[1], self.companion_pos.x, self.companion_pos.y - 120, count=5, world_space=True)
        else:
            self.say(self.companion_name, str(tline), ["kiss"], life=3.4)
        self.app.sounds.play_synth("potion", volume=0.5, cooldown=0.2)

    def _anya_rush(self) -> None:
        """Аня телеграфирует прямой рывок и несётся к зафиксированной позиции игрока."""
        self.discover("anya_rush")
        start = pygame.Vector2(self.companion_pos)
        target = pygame.Vector2(self.player_pos)
        direction = target - start
        distance = direction.length()
        if distance < 1.0:
            direction.update(1.0, 0.0)
            distance = 0.0
        else:
            direction.normalize_ip()
        length = max(260.0, min(560.0, distance + 80.0))
        end = clamp_to_arena(start + direction * length, margin=70.0)
        self.companion_hiding = False
        self.anya_rush = {
            "phase": "windup", "t": 0.0, "start": start, "end": end,
            "direction": direction, "warn_dur": 0.82, "dash_dur": 0.46,
            "recovery_dur": 0.24, "dmg": 21.0, "hit": False,
        }
        self.fx.notice("АНЯ ИДЁТ В РЫВОК!", (255, 92, 154), duration=1.7,
                       sub="Она зафиксировала направление — сверни с розовой линии или парируй [R]!")
        self.say("Аня", "С дороги — сейчас проскочу!", ["evil", "wink"], life=2.7)
        self.app.sounds.play_synth("warn_beep", volume=0.78, cooldown=0.12)

    def _update_anya_rush(self, dt: float) -> None:
        rush = self.anya_rush
        if rush is None:
            return
        rush["t"] += max(0.0, dt)
        if rush["phase"] == "windup":
            if rush["t"] >= rush["warn_dur"]:
                rush["phase"] = "dash"
                rush["t"] = 0.0
                rush["dash_start"] = pygame.Vector2(self.companion_pos)
                rush["dash_end"] = pygame.Vector2(rush["end"])
                self.app.sounds.play_synth("laser_blue", volume=0.62, cooldown=0.12)
            return

        if rush["phase"] == "dash":
            prev = pygame.Vector2(self.companion_pos)
            progress = min(1.0, rush["t"] / max(0.05, rush["dash_dur"]))
            start = rush["dash_start"]
            end = rush["dash_end"]
            pos = start + (end - start) * progress
            self.companion_pos.update(clamp_to_arena(pos, margin=70.0))
            if not rush["hit"]:
                hit_distance = point_segment_distance(
                    self.player_pos.x, self.player_pos.y - 28.0,
                    prev.x, prev.y - 55.0,
                    self.companion_pos.x, self.companion_pos.y - 55.0,
                )
                if hit_distance <= 44.0 + PLAYER_RADIUS:
                    rush["hit"] = True
                    self.camera.add_shake(3.0, 0.16)
                    self.fx.hit_burst(self.companion_pos.x, self.companion_pos.y - 45.0,
                                      color=(255, 104, 166), count=14, speed=185)
                    self._hurt_player_from_attack(rush["dmg"], source="anya_rush")
            if progress >= 1.0:
                rush["phase"] = "recovery"
                rush["t"] = 0.0
            return

        if rush["t"] >= rush["recovery_dur"]:
            self.anya_rush = None

    def _anya_zone_control(self) -> None:
        """Аня размечает три неоновых барьера с безопасными промежутками между ними."""
        self.discover("anya_zone_control")
        axis = pygame.Vector2(self.player_pos) - self.companion_pos
        if axis.length_squared() < 4.0:
            axis.update(1.0, 0.0)
        else:
            axis.normalize_ip()
        self.hazards.append({
            "kind": "anya_zone_control",
            "x": float(self.player_pos.x), "y": float(self.player_pos.y),
            "axis_x": float(axis.x), "axis_y": float(axis.y),
            "offsets": (-155.0, 0.0, 155.0), "length": 540.0, "width": 66.0,
            "t": 0.0, "warn_dur": 1.05, "active_dur": 0.72,
            "dmg": 18.0, "hit": False,
        })
        self.fx.notice("АНЯ ЗАКРЫВАЕТ ЗОНУ!", (103, 216, 255), duration=1.9,
                       sub="Розовые барьеры скоро вспыхнут — уходи в безопасный промежуток!")
        self.say("Аня", "Тебе сюда нельзя — ищи свободный коридор!", ["evil", "shocked"], life=3.0)
        self.app.sounds.play_synth("warn_beep", volume=0.82, cooldown=0.12)
        self.app.sounds.play_synth("laser_blue", volume=0.46, cooldown=0.12)

    @staticmethod
    def _anya_zone_segments(hz: dict) -> list[tuple[pygame.Vector2, pygame.Vector2]]:
        center = pygame.Vector2(float(hz["x"]), float(hz["y"]))
        axis = pygame.Vector2(float(hz["axis_x"]), float(hz["axis_y"]))
        if axis.length_squared() < 1e-6:
            axis.update(1.0, 0.0)
        else:
            axis.normalize_ip()
        normal = pygame.Vector2(-axis.y, axis.x)
        half_length = float(hz["length"]) * 0.5
        segments = []
        for offset in hz["offsets"]:
            lane_center = center + normal * float(offset)
            start = clamp_to_arena(lane_center - axis * half_length, margin=40.0)
            end = clamp_to_arena(lane_center + axis * half_length, margin=40.0)
            segments.append((start, end))
        return segments

    def _famsul_companion_heads(self) -> None:
        """Фам Суль запускает вращающиеся головы листа `famsul_head` (`famsul_heads` — кодекс)."""
        self.discover("famsul_heads")
        base_ang = math.atan2(self.player_pos.y - (self.companion_pos.y - 60), self.player_pos.x - self.companion_pos.x)
        for i in range(5):
            a = base_ang + (i - 2) * 0.16
            self._spawn_enemy_proj(
                "head", self.companion_pos.x, self.companion_pos.y - 62.0,
                math.cos(a) * 320.0, math.sin(a) * 320.0,
                r=20.0, dmg=10.0, life=4.5, from_famsul=True,
            )
        tline = self.rng.choice(COMPANION_ATTACK_LINES_FAMSUL)
        if isinstance(tline, tuple):
            self.say(self.companion_name, tline[0], tline[1], life=3.2)
        self.app.sounds.play_synth("cork", volume=0.75)

    # ------------------------------------------------------------------
    # БОСС СЕРГЕЙ и атаки кодекса
    # ------------------------------------------------------------------
    def _dist_to_arena_edge(self, pos: pygame.Vector2) -> float:
        return ARENA_SAFE_RADIUS - pos.length()

    def _proj_speed_mult(self) -> float:
        return float(self._preset()["projectile_speed"]) * float(getattr(self, "cheat_proj_speed_mult", 1.0))

    def _story_melee_only(self) -> bool:
        """«Слабый» сюжетный бой Дня 1: только ближний удар.

        День 2 (`scripted_death`) — НАСТОЯЩИЙ бой, поэтому все сюжетные
        ограничения обычного боя снимаются (ротация, редкие атаки, компаньонка).
        """
        return bool(getattr(self, "story_mode", False)
                    and not getattr(self, "scripted_death", False))

    def _preset(self) -> dict:
        if getattr(self, "scripted_death", False):
            # День 2: все параметры последней сложности (nightmare) + 8 атак разом.
            # Отдельный множитель именно для урона по игроку: базовый preset остаётся
            # nightmare ×1.5, а сюжетный бой бьёт в 5 раз сильнее (×7.5 суммарно).
            d = dict(difficulty_preset("nightmare"))
            d["attacks"] = 8
            d["player_damage_mult"] = 5.0
            return d
        d = difficulty_preset(self.app.settings.get("difficulty", "normal"))
        if getattr(self, "story_mode", False):
            d = dict(d)
            d["boss_hp"] = 500.0
        return d

    def _sync_difficulty(self) -> None:
        """Сложность меняют и посреди боя (пауза → настройки): доля HP Сергея сохраняется."""
        max_hp = float(self._preset()["boss_hp"])
        if max_hp != self.boss_max_hp:
            self.boss_hp *= max_hp / self.boss_max_hp
            self.boss_max_hp = max_hp

    @property
    def perf(self) -> dict | None:
        """Самая ранняя из идущих атак. Присваивание заменяет сразу все."""
        return self.perfs[0] if self.perfs else None

    @perf.setter
    def perf(self, value: dict | None) -> None:
        self.perfs = [] if value is None else [value]

    def _attack(self, *att_ids: str) -> dict | None:
        """Идущая атака с одним из этих id."""
        return next((pf for pf in self.perfs if pf["id"] in att_ids), None)

    def _end_attack(self, pf: dict) -> None:
        self.perfs = [live for live in self.perfs if live is not pf]

    def _drop_finished_attacks(self) -> None:
        self.perfs = [pf for pf in self.perfs if pf.get("t", 0.0) < pf.get("dur", 1.0)]

    def _hold_beam_sticker(self) -> None:
        """Пока идут лучи, Сергей держит тот стикер, из которого они бьют."""
        beam = self._attack(*BEAM_ATTACKS)
        if beam:
            self.boss_stem = beam.get("eyes_stem", "nerd")

    def _cast_next_attack(self) -> None:
        # Сюжетный бой дня 1: Сергей умеет ТОЛЬКО ближний удар. Никаких Дозеров,
        # шахмат, вируса и прочих редких «спецэффектов» — они не должны лезть в сюжет.
        if self._story_melee_only():
            # И НЕ перезапускаем замах: на сложности с 2-3 слотами атак новая
            # `melee_smack` каждые 0.5 с вытесняла текущую (атака конфликтует сама с
            # собой), замах 0.72 с не успевал доиграть — Сергей махал и НИКОГДА не бил.
            if self._attack("melee_smack") is None:
                self.trigger_attack("melee_smack")
            self.boss_attack_cd = ATTACK_GAP
            return
        # Вирус-вымогатель: ещё реже Дозера и максимум 1 раз за бой.
        if self._virus_can_occur() and self.rng.random() < VIRUS_CHANCE:
            self.trigger_attack("ransomware")
            self.boss_attack_cd = ATTACK_GAP
            return
        # Дозер: очень редкая подмена обычной атаки (максимум DOZER_MAX_PER_BATTLE за бой).
        if self._dozer_can_occur() and self.rng.random() < DOZER_CHANCE:
            self._start_dozer()
            self.boss_attack_cd = ATTACK_GAP
            return
        # Шахматы: редкий бросок того же уровня, что Дозер (не чаще CHESS_MAX_PER_LOOP на круг песни).
        if self._chess_can_occur() and self.rng.random() < CHESS_CHANCE:
            self._chess_count = getattr(self, "_chess_count", 0) + 1
            self.trigger_attack("chess_game")
            self.boss_attack_cd = ATTACK_GAP
            return
        # «Электрический стул»: редкий бросок с тем же шансом, что у Дозера.
        if self._chair_can_occur() and self.rng.random() < CHAIR_CHANCE:
            self._chair_count += 1
            self.trigger_attack("electric_chair")
            self.boss_attack_cd = ATTACK_GAP
            return
        busy = [pf["id"] for pf in self.perfs] + [fa["id"] for fa in self._field_attacks]
        self.trigger_attack(self._pick_next_attack(exclude=busy))
        self.boss_attack_cd = ATTACK_GAP

    def _chair_can_occur(self) -> bool:
        """Ливень не приходит в начале боя, в обучении, под станом и поверх Дозера (там нельзя двигаться)."""
        return (self.state == "fight"
                and not self._story_melee_only()
                and type(self).__name__ != "TutorialScene"
                and self._chair_count < CHAIR_MAX_PER_LOOP
                and self.battle_time >= 20.0
                and self.player_hp > 0
                and self.boss_stun <= 0.0
                and self._attack("electric_chair", "dozer") is None)

    def _spawn_lightning(self, near: bool) -> None:
        """Метка будущего удара: рядом с игроком либо где-то в видимой части поляны."""
        ang = self.rng.uniform(0.0, math.tau)
        dist = self.rng.uniform(0.0, 170.0) if near else self.rng.uniform(170.0, 680.0)
        pos = clamp_to_arena(self.player_pos + pygame.Vector2(math.cos(ang), math.sin(ang)) * dist, margin=40.0)
        self.hazards.append({
            "kind": "lightning", "x": pos.x, "y": pos.y, "t": 0.0, "warn_dur": CHAIR_WARN,
            "r": CHAIR_RADIUS, "dmg": CHAIR_DAMAGE, "struck": False,
            # Изломы молнии снизу вверх, чтобы она не дрожала случайно на каждом кадре:
            "bends": [self.rng.uniform(-34.0, 34.0) for _ in range(9)],
        })

    def _player_in_snow(self) -> bool:
        return any(hz["kind"] == "snow" and hz["phase"] == "snow"
                   and self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.62)
                   for hz in self.hazards)

    def _sync_snow_prep_sound(self) -> None:
        """Зацикленный stun звучит, только пока Сергей готовит «Снег летом»."""
        pf = self._attack("summer_snow")
        if self._snow_prep_sound is None or (self.state == "fight" and pf and pf["t"] < SNOW_PREP):
            return
        channel, sound = self._snow_prep_sound
        self._snow_prep_sound = None
        # Канал из общего пула мог уже уйти другому звуку — его не трогаем.
        if channel.get_sound() is sound:
            channel.stop()

    def _chess_can_occur(self) -> bool:
        """Шахматы не в обычной ротации: не в обучении, не поверх Дозера, не под станом."""
        return (self.state == "fight"
                and not self._story_melee_only()
                and type(self).__name__ != "TutorialScene"
                and getattr(self, "_chess_count", 0) < CHESS_MAX_PER_LOOP
                and self.battle_time >= 20.0
                and self.player_hp > 0
                and self.boss_stun <= 0.0
                and self._attack("chess_game") is None
                and self._attack("dozer") is None)

    def _dozer_can_occur(self) -> bool:
        """Дозер не приходит в первые секунды боя, в обучении, чаще лимита (1..2 на круг) и чаще раза в 30 с."""
        limit = int(getattr(self, "_dozer_limit", DOZER_MAX_PER_BATTLE))
        return (self.state == "fight"
                and not self._story_melee_only()
                and type(self).__name__ != "TutorialScene"
                and getattr(self, "_dozer_count", 0) < limit
                and float(getattr(self, "_dozer_cooldown_left", 0.0)) <= 0.0
                and self.battle_time >= 20.0
                and self.player_hp > 0
                and self.boss_stun <= 0.0
                and not self._attack("dozer", "electric_chair"))

    def _start_dozer(self) -> None:
        """Появление Дозера: смайлик в центре экрана покачивается 1.5 с с закрытыми глазами,
        потом открывает их ещё на секунду. Поле замирает (снаряды/хазарды прошлого боя
        убираются), чтобы движение-приговор было честным."""
        self._dozer_count = getattr(self, "_dozer_count", 0) + 1
        self._dozer_cooldown_left = DOZER_MIN_INTERVAL
        self.projectiles = [p for p in self.projectiles if p.get("from_player")]
        self.hazards.clear()
        self.boss_stem = "scaryface"
        self.discover("dozer")
        self.perfs.append({
            "id": "dozer", "t": 0.0, "dur": DOZER_EYES_AT + DOZER_OPEN_DUR,
            "angle": 0.0, "next_nod": DOZER_SWAY_PERIOD, "eyes_open": False,
            "anchor": None, "doomed_t": None, "resolved": False,
        })
        # Заранее грузим все наклоны: открытие глаз не должно впервые
        # масштабировать/поворачивать большую RGBA-картинку прямо в кадре.
        for open_eyes in (False, True):
            for angle in DOZER_ROT_ANGLES:
                self._dozer_surface(open_eyes, angle)

    def _dozer_note_action(self) -> None:
        """Способность применена: пока у Дозера открыты глаза, это смертный приговор."""
        pf = self._attack("dozer")
        if pf and pf.get("eyes_open") and pf.get("doomed_t") is None:
            pf["doomed_t"] = self.time + DOZER_DEATH_DELAY
            self.app.sounds.play_synth("warn_beep", volume=0.9)

    def _tick_dozer(self, pf: dict, dt: float) -> None:
        # Покачивание: каждые 0.25 с — новый случайный наклон (-25..25), старт ровно с 0.
        # Считаем шаги арифметически: после долгого кадра не крутим while миллионы раз.
        if pf["t"] >= pf["next_nod"]:
            steps = int((pf["t"] - pf["next_nod"]) / DOZER_SWAY_PERIOD) + 1
            steps = max(1, min(steps, 64))
            pf["next_nod"] += steps * DOZER_SWAY_PERIOD
            pf["angle"] = self.rng.uniform(-25.0, 25.0)
        if not pf["eyes_open"] and pf["t"] >= DOZER_EYES_AT:
            pf["eyes_open"] = True
            pf["anchor"] = pygame.Vector2(self.player_pos)
        # Открытая фаза: любое движение с места (курсор и разворот взгляда разрешены) — приговор.
        if pf["eyes_open"] and pf["doomed_t"] is None and pf["anchor"] is not None:
            if self.player_pos.distance_to(pf["anchor"]) > 6.0:
                pf["doomed_t"] = self.time + DOZER_DEATH_DELAY
                self.app.sounds.play_synth("warn_beep", volume=0.9)
        if pf["doomed_t"] is not None and self.time >= pf["doomed_t"]:
            pf["resolved"] = True
            self._hurt_player(999_999.0, source="dozer", pierce_dodge=True)
            return
        if pf["t"] >= pf["dur"] and not pf["resolved"]:
            # Пережил открытую секунду неподвижно и без способностей — скрытая ачивка.
            pf["resolved"] = True
            self.app.achievements.grant("rip_grace")
            self.app.profile.add_stat("dozer_survived", 1, save=False)

    _dozer_cache: dict = {}

    def _dozer_surface(self, open_eyes: bool, angle: float = 0.0) -> pygame.Surface | None:
        """Смайлик Дозера: заранее повёрнутый PNG (без runtime rotate/smoothscale).

        Наклоны подготовлены офлайн в assets/dozer/rot/*.png с шагом 5°.
        Это убирает подвисание первого кадра открытых глаз на старых/экзотических
        связках pygame+SDL+Wayland.
        """
        state = "open" if open_eyes else "closed"
        bucket = max(-25, min(25, int(round(float(angle) / DOZER_ROT_STEP)) * DOZER_ROT_STEP))
        key = f"{state}_{bucket:+d}"
        cache = type(self)._dozer_cache
        if key not in cache:
            path = asset("dozer", "rot", key + ".png")
            img = None
            if path.exists():
                img = pygame.image.load(str(path)).convert_alpha()
            else:
                # Совместимость со старыми ассетами: базовая картинка без поворота.
                base_key = "eyes-open-no-bg" if open_eyes else "eyes-closed-no-bg"
                base_path = asset("dozer", base_key + ".png")
                if base_path.exists():
                    img = pygame.image.load(str(base_path)).convert_alpha()
                    target_w = 360
                    target_h = max(1, int(target_w * img.get_height() / max(1, img.get_width())))
                    img = pygame.transform.smoothscale(img, (target_w, target_h))
                    if bucket:
                        img = ensure_srcalpha(pygame.transform.rotate(img, float(bucket)))
            cache[key] = img
        return cache[key]

    def _draw_dozer(self, surf: pygame.Surface) -> None:
        """Дозер — экранный смайлик чуть выше центра (игрок под ним остаётся виден);
        появляется и пропадает мгновенно, покачивается по перфу."""
        pf = self._attack("dozer")
        if not pf:
            return
        img = self._dozer_surface(bool(pf.get("eyes_open")), float(pf.get("angle", 0.0)))
        if img is None:
            return
        sw, sh = surf.get_size()
        surf.blit(img, img.get_rect(center=(sw // 2, int(sh * 0.5) - 165)))

    def _draw_chess_board(self, surf: pygame.Surface) -> None:
        """Шахматная доска Сергея 8×8 на траве прямо под игроком."""
        pf = self._attack("chess_game")
        if not pf:
            return
        chess_atk = pf.get("chess")
        if chess_atk is not None:
            chess_atk.draw(surf, self.camera, self.app.fonts)

    # ------------------------------------------------------------------
    # Вирус-вымогатель («ВАШИ ФАЙЛЫ ЗАШИФРОВАНЫ!»): редкая атака, максимум 1 за бой.
    # Бой при этом НЕ встаёт на паузу: Сергей продолжает атаковать, а игрок бегает
    # по арене и собирает золотые монеты (одиночные и кучи по 3).
    # ------------------------------------------------------------------
    def _virus_can_occur(self) -> bool:
        """Вирус не приходит в первые секунды боя, в обучении, под станом босса,
        поверх Дозера и чаще одного раза за жизнь."""
        return (self.state == "fight"
                and not self._story_melee_only()
                and type(self).__name__ != "TutorialScene"
                and getattr(self, "_virus_count", 0) < VIRUS_MAX_PER_BATTLE
                and self._virus is None
                and self.battle_time >= VIRUS_MIN_TIME
                and self.player_hp > 0
                and self.boss_stun <= 0.0
                and self._attack("dozer") is None)

    def _start_virus(self) -> bool:
        """Сергей запускает вирус: окно с таймером, монеты по арене, карточка кодекса.
        Perf атаки короткий (каст), дальше событие живёт параллельно обычным атакам."""
        if self._virus is not None:
            return False
        self._virus_count = getattr(self, "_virus_count", 0) + 1
        self.discover("ransomware")
        self._virus = {"t_left": VIRUS_TIME, "collected": 0, "phase": "collect", "phase_t": 0.0}
        self._spawn_virus_coins()
        self.perfs.append({"id": "ransomware", "t": 0.0, "dur": VIRUS_CAST_DURATION})
        if "nerd" in self.app.assets.sergey:
            self.boss_stem = "nerd"
        self.app.sounds.play_synth("warn_beep", volume=0.9)
        self.fx.notice("ВАШИ ФАЙЛЫ ЗАШИФРОВАНЫ!", (255, 80, 80), duration=2.5,
                       sub=f"Набери {VIRUS_GOAL} золота за {int(VIRUS_TIME)} секунд! Монетка +2, гора +5")
        self.app.profile.add_stat("virus_events", 1, save=False)
        return True

    def _spawn_virus_coins(self) -> None:
        """Монеты в случайных точках круга арены: горы монет (VIRUS_PILES штук, каждая
        стоит VIRUS_PILE_VALUE одним подбором) и одиночные монетки (VIRUS_SINGLES штук
        по VIRUS_SINGLE_VALUE). На карте с запасом — VIRUS_GOAL можно набрать разными
        маршрутами. Не спавнятся под игроком и под Сергеем."""
        self._virus_coins = []
        spots: list[pygame.Vector2] = []

        def _free_spot() -> pygame.Vector2:
            pos = pygame.Vector2(self.boss_pos.x + 300.0, self.boss_pos.y)
            for _try in range(24):
                ang = self.rng.uniform(0.0, math.tau)
                rr = 160.0 + math.sqrt(self.rng.random()) * (ARENA_SAFE_RADIUS * 0.62 - 160.0)
                pos = pygame.Vector2(math.cos(ang) * rr, math.sin(ang) * rr)
                if pos.distance_to(self.player_pos) < 240.0:
                    continue
                if pos.distance_to(self.boss_pos) < 170.0:
                    continue
                if any(pos.distance_to(s) < 90.0 for s in spots):
                    continue
                break
            pos = clamp_to_arena(pos, margin=80.0)
            if not self.cheat_noclip:
                pos = self.arena.push_out(pos, 36.0)
            spots.append(pos.copy())
            return pos

        for _pile in range(VIRUS_PILES):
            c = _free_spot()
            self._virus_coins.append({"x": c.x, "y": c.y, "t": self.rng.uniform(0.0, 6.28),
                                        "pile": True, "value": VIRUS_PILE_VALUE, "r": 52.0})
        for _single in range(VIRUS_SINGLES):
            c = _free_spot()
            self._virus_coins.append({"x": c.x, "y": c.y, "t": self.rng.uniform(0.0, 6.28),
                                        "pile": False, "value": VIRUS_SINGLE_VALUE, "r": VIRUS_COIN_RADIUS})

    def _update_virus(self, dt: float) -> None:
        """Тикает блокировка навыков и событие вируса: таймер, подбор монет, исходы."""
        v = self._virus
        if v is None:
            return
        if self.state != "fight":
            self._virus = None
            self._virus_coins = []
            return
        v["phase_t"] += dt
        if v["phase"] == "collect":
            v["t_left"] -= dt
            keep = []
            for cn in self._virus_coins:
                radius = cn.get("r", VIRUS_COIN_RADIUS) + (18.0 if self.femboy_timer > 0 else 0.0)
                if math.hypot(cn["x"] - self.player_pos.x, cn["y"] - self.player_pos.y) <= radius:
                    v["collected"] += int(cn.get("value", VIRUS_SINGLE_VALUE))
                    self.app.sounds.play_synth("potion", volume=0.55, cooldown=0.06)
                    self.fx.hit_burst(cn["x"], cn["y"] - 10, color=(255, 210, 80), count=8, speed=150)
                else:
                    keep.append(cn)
            self._virus_coins = keep
            if v["collected"] >= VIRUS_GOAL:
                self._virus_success()
            elif v["t_left"] <= 0.0:
                self._virus_fail()
        elif v["phase"] == "thanks":
            if v["phase_t"] >= VIRUS_THANKS_DURATION:
                self._virus = None
        elif v["phase"] == "failed":
            if v["phase_t"] >= VIRUS_FAIL_DURATION:
                self._virus = None
                # Файлы удалены: вирус доводит дело до конца — смерть игрока.
                self._hurt_player(999_999.0, source="ransomware", pierce_dodge=True)

    def _virus_success(self) -> None:
        """Все монеты собраны: вирус исчезает, Сергей получает 100 урона и стан,
        а окно показывает «СПАСИБО»."""
        v = self._virus
        if v is None:
            return
        v["phase"] = "thanks"
        v["phase_t"] = 0.0
        self._virus_coins = []
        self.damage_boss(VIRUS_BOSS_DAMAGE, source="ransomware")
        self._apply_stun(VIRUS_BOSS_STUN, "вирус")
        self.app.sounds.play_synth("achievement", volume=0.9)
        self.app.profile.add_stat("virus_defeated", 1, save=False)

    def _virus_fail(self) -> None:
        """Время вышло: окно показывает «ВРЕМЯ ВЫШЛО!», а смерть от вируса придёт
        по истечении VIRUS_FAIL_DURATION (см. `_update_virus`)."""
        v = self._virus
        if v is None:
            return
        v["phase"] = "failed"
        v["phase_t"] = 0.0
        self._virus_coins = []
        self.app.profile.add_stat("virus_failed", 1, save=False)

    def _draw_virus_coins(self, surf: pygame.Surface) -> None:
        """Золотые монеты на арене (мировые координаты, покачивание как у пикапов):
        одиночные монетки с подписью «+2» и горы монет — куча из пяти монеток
        с подписью «+5». Стрелки — к ближайшим монетам за краем экрана."""
        cam = self.camera
        fm = self.app.fonts
        # Монеты вируса — мировой декор: размеры тоже в масштабе камеры.
        cz = float(getattr(cam, "zoom", 1.0)) or 1.0
        for cn in self._virus_coins:
            sx, sy = cam.world_to_screen_xy(cn["x"], cn["y"])
            bob = math.sin(self.time * 5.0 + cn.get("t", 0.0)) * 5.0 * cz
            if cn.get("pile"):
                draw_ground_ellipse(surf, int(sx), int(sy), 30 * cz, max(2, int(11 * cz)),
                                    (64, 52, 14), border=None, bw=0)
                for ox, oy in ((0, -8), (-18, 2), (18, 2), (-10, -14), (10, -14)):
                    ccx = int(sx + ox * cz)
                    ccy = int(sy - (12 + bob * 0.4 - oy) * cz)
                    pygame.draw.circle(surf, (255, 196, 52), (ccx, ccy), max(2, int(10 * cz)))
                    pygame.draw.circle(surf, (255, 228, 128), (ccx, ccy), max(1, int(6 * cz)))
                    pygame.draw.circle(surf, (176, 128, 18), (ccx, ccy), max(2, int(10 * cz)),
                                       width=max(1, int(2 * cz)))
                draw_text(surf, fm.current(13, bold=True), "+5",
                          (int(sx), int(sy - (44 + bob * 0.4) * cz)),
                          (255, 215, 90), anchor="center", outline=2)
            else:
                draw_ground_ellipse(surf, int(sx), int(sy), 16 * cz, max(2, int(7 * cz)),
                                    (64, 52, 14), border=None, bw=0)
                cx, cy = int(sx), int(sy - (14 + bob) * cz)
                pygame.draw.circle(surf, (255, 196, 52), (cx, cy), max(2, int(13 * cz)))
                pygame.draw.circle(surf, (255, 228, 128), (cx, cy), max(1, int(9 * cz)))
                pygame.draw.circle(surf, (176, 128, 18), (cx, cy), max(2, int(13 * cz)),
                                   width=max(1, int(2 * cz)))
                pygame.draw.circle(surf, (255, 250, 210), (cx - int(4 * cz), cy - int(4 * cz)),
                                   max(1, int(3 * cz)))
                draw_text(surf, fm.current(11, bold=True), "+2", (cx, cy - int(26 * cz)),
                          (255, 225, 140), anchor="center", outline=2)
        # Стрелки-подсказки к ближайшим монетам за краем экрана (иначе на десятки
        # монет по всей арене за 30 секунд игрок просто не успеет их найти):
        sw, sh = surf.get_size()
        offscreen = []
        for cn in self._virus_coins:
            sx, sy = cam.world_to_screen_xy(cn["x"], cn["y"])
            if 24 <= sx <= sw - 24 and 130 <= sy <= sh - 24:
                continue
            d = math.hypot(cn["x"] - self.player_pos.x, cn["y"] - self.player_pos.y)
            offscreen.append((d, sx, sy))
        offscreen.sort(key=lambda t: t[0])
        psx, psy = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        for _d, sx, sy in offscreen[:5]:
            ex = max(24.0, min(sw - 24.0, sx))
            ey = max(130.0, min(sh - 24.0, sy))
            ang = math.atan2(sy - psy, sx - psx)
            tip = (ex + math.cos(ang) * 15.0, ey + math.sin(ang) * 15.0)
            perp = ang + math.pi / 2.0
            base_c = (ex - math.cos(ang) * 6.0, ey - math.sin(ang) * 6.0)
            p1 = (base_c[0] + math.cos(perp) * 10.0, base_c[1] + math.sin(perp) * 10.0)
            p2 = (base_c[0] - math.cos(perp) * 10.0, base_c[1] - math.sin(perp) * 10.0)
            pygame.draw.polygon(surf, (255, 200, 60), [tip, p1, p2])
            pygame.draw.polygon(surf, (140, 100, 10), [tip, p1, p2], width=2)

    _virus_face_cache: dict = {}

    @staticmethod
    def _make_virus_face(src: pygame.Surface) -> pygame.Surface:
        """Лицо с верха `chill2.jpg`: берём верхнюю половину кадра (лицо — в самом верху,
        1124x2560 -> 1124x1280; оригинал не трогаем) и красим в красно-чёрный монохром:
        белый -> красный, чёрный -> чёрный, полутона — тёмно-красные."""
        try:
            import numpy as np
        except ImportError:
            return None
        w, h = src.get_size()
        top_h = max(1, h // 2) if h >= 2 else h
        top = src.subsurface((0, 0, w, top_h)).copy().convert()
        arr = pygame.surfarray.pixels3d(top)  # (width, height, 3), порядок RGB
        lum = arr.astype(np.float32).mean(axis=2)
        lum = np.clip((lum - 18.0) * 1.15, 0.0, 255.0)  # лёгкий контраст: тени к чёрному
        out = np.zeros(arr.shape, dtype=np.uint8)
        out[:, :, 0] = lum.astype(np.uint8)  # красный канал = яркость, зелень/синь — в ноль
        return ensure_srcalpha(pygame.surfarray.make_surface(out).convert_alpha())

    def _virus_face_surface(self) -> pygame.Surface | None:
        """Красно-чёрное лицо из `assets/sergey/chill2.jpg` (кэш на класс, строится один раз)."""
        cache = type(self)._virus_face_cache
        if "face" in cache:
            return cache["face"]
        img = None
        path = asset("sergey", "chill2.jpg")
        if path.exists():
            try:
                img = self._make_virus_face(pygame.image.load(str(path)))
            except Exception:
                img = None
        cache["face"] = img
        return img

    def _draw_virus_window(self, surf: pygame.Surface) -> None:
        """Окно вируса в стиле старых Windows-вирусов: красные рамки на чёрном,
        «ВАШИ ФАЙЛЫ ЗАШИФРОВАНЫ!», таймер «ОСТАЛОСЬ: X сек», «ЗОЛОТО: a / 25»
        и красно-чёрное лицо. Бой не на паузе — окно полупрозрачное."""
        v = self._virus
        fm = self.app.fonts
        if v is None:
            return
        if self.state != "fight":
            return
        sw = surf.get_width()
        win_w = min(660, sw - 24)
        win = pygame.Rect(sw // 2 - win_w // 2, 104, win_w, 186)
        panel = pygame.Surface(win.size, pygame.SRCALPHA)
        panel.fill((12, 2, 6, 208))
        surf.blit(panel, win.topleft)
        pygame.draw.rect(surf, (255, 40, 40), win, 3, border_radius=10)
        pygame.draw.rect(surf, (150, 10, 20), win.inflate(-8, -8), 1, border_radius=7)

        if v["phase"] == "thanks":
            draw_text(surf, fm.current(44, bold=True), "СПАСИБО", win.center, (255, 215, 90), anchor="center", outline=3)
            draw_text(surf, fm.current(15, bold=True), "ВИРУС УДАЛЁН · СЕРГЕЙ ОГЛУШЁН", (win.centerx, win.center[1] + 44), (255, 150, 150), anchor="center")
            return
        if v["phase"] == "failed":
            draw_text(surf, fm.current(36, bold=True), "ВРЕМЯ ВЫШЛО!", (win.centerx, win.y + 52), (255, 70, 70), anchor="center", outline=3)
            draw_text(surf, fm.current(16, bold=True), "ФАЙЛЫ УДАЛЕНЫ · СМЕРТЬ ОТ ВИРУСА", (win.centerx, win.y + 108), (255, 170, 170), anchor="center")
            return

        draw_text(surf, fm.current(25, bold=True), "ВАШИ ФАЙЛЫ ЗАШИФРОВАНЫ!", (win.centerx, win.y + 10), (255, 70, 70), anchor="center", outline=2)
        # Красно-чёрное лицо справа (верхняя половина chill2.jpg):
        text_right = win.right - 18
        face = self._virus_face_surface()
        if face is not None:
            fh = 118
            fw = max(8, int(round(face.get_width() * fh / max(1, face.get_height()))))
            img = face if face.get_height() == fh else ensure_srcalpha(pygame.transform.smoothscale(face, (fw, fh)))
            fr = pygame.Rect(win.right - 14 - fw, win.y + 48, fw, fh)
            surf.blit(img, fr.topleft)
            pygame.draw.rect(surf, (255, 40, 40), fr, 2, border_radius=4)
            text_right = fr.x - 14
        left_x = win.x + 18
        secs = max(0, math.ceil(v["t_left"]))
        # Последние 10 секунд таймер мигает красным:
        tcol = (255, 70, 70) if (secs <= 10 and int(self.time * 2) % 2 == 0) else (255, 190, 90)
        draw_text(surf, fm.current(30, bold=True), f"ОСТАЛОСЬ: {secs} сек", (left_x, win.y + 52), tcol, outline=2)
        draw_text(surf, fm.current(24, bold=True), f"ЗОЛОТО: {v['collected']} / {VIRUS_GOAL}", (left_x, win.y + 92), (255, 215, 90), outline=2)
        bar = pygame.Rect(left_x, win.y + 126, max(40, text_right - left_x), 16)
        pygame.draw.rect(surf, (30, 24, 24), bar, border_radius=6)
        fill_w = int(round(bar.w * min(1.0, v["collected"] / VIRUS_GOAL)))
        if fill_w > 0:
            pygame.draw.rect(surf, (255, 200, 60), pygame.Rect(bar.x, bar.y, fill_w, bar.h), border_radius=6)
        pygame.draw.rect(surf, (255, 90, 90), bar, 1, border_radius=6)
        draw_text(surf, fm.current(12), "Монетка +2, гора монет +5. Не успел — смерть!", (left_x, win.y + 152), (255, 170, 170))

    def _try_proximity_melee(self, dt: float) -> bool:
        """Ближний удар в упор ПОВЕРХ лимита одновременных атак.

        Если игрок подошёл вплотную (`MELEE_PROXIMITY_RANGE`), Сергей замахивается
        `melee_smack` даже при занятом слоте и даже посреди другой атаки: удар
        идёт с обычным замахом 0.72 с и красным сектором-телеграфом, поэтому из
        него можно спокойно уйти. Кулдаун и запрет второго одновременного
        `melee_smack` не дают спамить в упор.
        """
        self._melee_proximity_cd = max(0.0, self._melee_proximity_cd - dt)
        if self._melee_proximity_cd > 0.0 or self.boss_stun > 0.0 or self._boss_z > 1.0:
            return False
        if self._attack("melee_smack") is not None:
            return False
        if self.boss_pos.distance_to(self.player_pos) > MELEE_PROXIMITY_RANGE:
            return False
        return self.trigger_attack("melee_smack", proximity_melee=True)

    def _interrupt_boss(self) -> None:
        """Оглушённый Сергей бросает свои приёмы (скриптовые идут по музыке и остаются)."""
        self.perfs = [pf for pf in self.perfs if pf.get("scripted")]
        self._boss_z = 0.0
        self._beam_tick_t = 0.0
        self._beam_last_hit_t = -99.0

    def _apply_stun(self, seconds: float, source: str = "") -> None:
        """Накладывает оглушение Сергея с подписью ИСТОЧНИКА для HUD («оглушён (алкоголь)»).

        Источник запоминается, только если новый стан не короче текущего: показывать
        надо причину того стана, который реально идёт прямо сейчас.
        """
        old_stun = float(self.boss_stun)
        if seconds >= old_stun:
            self.boss_stun = float(seconds)
            if source:
                self._stun_source = source
            # Один выстрел стана при начале оглушения (и при явном усилении),
            # а не на каждом кадре или при продлении того же стана.
            if seconds > 0.0 and (old_stun <= 0.0 or seconds > old_stun + 0.05):
                self.app.sounds.play_clip("sergey_stun", volume=0.85)
                # Стан — единственный момент, когда из карманов Сергея что-то падает:
                # с шансом 10% выпадает карта старого музея (см. _maybe_drop_anime_map).
                self._maybe_drop_anime_map()

    def _update_boss(self, dt: float) -> None:
        # Регенерация Сергея (День 2, скриптованная смерть: +20 HP/с всегда в бою).
        regen = float(getattr(self, "boss_regen_per_sec", 0.0) or 0.0)
        if regen > 0.0 and self.boss_hp > 0.0 and self.boss_max_hp > 0.0:
            self.boss_hp = min(self.boss_max_hp, self.boss_hp + regen * dt)
        # Фаза по HP босса:
        frac = self.boss_hp / self.boss_max_hp
        new_phase = 1 if frac > 0.66 else (2 if frac > 0.33 else 3)
        if new_phase != self.boss_phase:
            self.boss_phase = new_phase
            pool = SERGEY_TAUNTS_PHASE2 if new_phase == 2 else SERGEY_TAUNTS_PHASE3
            t, em = pool[0]
            self.say("Сергей", t, em, life=4.5)
            self._spawn_boss_emotes(em, count=12)
            self.app.sounds.play_synth("sonic_boom", volume=0.7)

        # Расставленное на поле летит и взрывается само, оглушён Сергей или нет:
        for fa in self._field_attacks:
            fa["left"] -= dt
        self._field_attacks = [fa for fa in self._field_attacks if fa["left"] > 0.0]

        if self.boss_stun > 0:
            self.boss_stun = max(0.0, self.boss_stun - dt)
            if self.boss_stun > 0:
                self._stun_nod_t = getattr(self, "_stun_nod_t", 0.0) + dt
                # Оглушённый Сергей стоит, плачет и пускает эмоции (и не атакует!):
                if self.rng.random() < dt * 4.0:
                    self.emote_sys.emit("dizzy" if "dizzy" in self.app.assets.emotes else "headache", self.boss_pos.x, self.boss_pos.y - 160, count=1, world_space=True)
                # Атаки по скрипту песни идут по музыке и конца оглушения не ждут:
                self._tick_performance(dt, scripted_only=True)
                self._drop_finished_attacks()
                return

        # Кулдауны индивидуальных приёмов и последних атак:
        for k in list(self.perf_cooldowns.keys()):
            self.perf_cooldowns[k] = max(0.0, self.perf_cooldowns[k] - dt)

        # Пока идут представления, Сергей их отыгрывает; без них — меняет обычные стикеры:
        if self.perfs:
            self._tick_performance(dt)
            self._drop_finished_attacks()
        else:
            self.boss_target_sticker_t -= dt
            if self.boss_target_sticker_t <= 0:
                self.boss_target_sticker_t = self.rng.uniform(4.0, 7.5)
                self.boss_stem = self.rng.choice(self.boss_idle_stems)

        # Ходит по арене и кружится вокруг игрока, пока атака не двигает его сама и не привязана
        # к месту (сам не подходит ближе ~270px, кроме ближних атак):
        if not any(pf["id"] in MOVING_ATTACKS or pf["id"] in ANCHORED_ATTACKS for pf in self.perfs):
            to_p = self.player_pos - self.boss_pos
            dist = to_p.length()
            to_p_dir = to_p.normalize() if dist > 1 else pygame.Vector2(1, 0)
            perp_dir = pygame.Vector2(-to_p_dir.y, to_p_dir.x)
            spd = 105.0 + self.boss_phase * 20.0
            if self.mode == MODE_FAMSUL and in_drop(self._song_pos()):
                spd *= 1.35
            move_dir = pygame.Vector2(0, 0)
            if dist > 430.0:
                move_dir += to_p_dir * 1.0
            elif dist < 240.0:
                move_dir -= to_p_dir * 0.8
            move_dir += perp_dir * math.sin(self.time * 0.55) * 0.65
            if move_dir.length_squared() > 0.01:
                move_dir.normalize_ip()
            self.boss_pos += move_dir * (spd * dt)

        self.boss_pos = clamp_to_arena(self.boss_pos, margin=70.0)

        # Вплотную подошли — Сергей бьёт ладошкой поверх лимита (с замахом!).
        if self._try_proximity_melee(dt):
            self.boss_attack_cd = max(self.boss_attack_cd, ATTACK_GAP)

        # Мест для атак столько, сколько задаёт сложность: освободилось — сразу начинается новая.
        self.boss_attack_cd -= dt
        if self.boss_attack_cd <= 0.0 and len(self.perfs) + len(self._field_attacks) < self._preset()["attacks"]:
            self._cast_next_attack()

    def _pick_next_attack(self, exclude=()) -> str:
        """Случайная атака из ротации, совместимая со всеми из `exclude`."""
        if self._story_melee_only():
            return "melee_smack"   # в сюжетном бою дня 1 Сергей использует только ближний удар
        # Общие атаки + специфичные для режима:
        pool = [i for i in COMMON_CODEX_IDS if i != "chess_game"]   # шахматы — отдельный редкий бросок
        if self.mode == MODE_FAMSUL:
            pool.append("famsul_heads")
            pool.append("famsul_corks")   # пробки-рикошеты — только барный режим!
        weights = []
        for aid in pool:
            w = 1.0
            if self.perf_cooldowns.get(aid, 0) > 0:
                w *= 0.06  # не повторяем одно и то же подряд, пока все атаки не обошли арену
            if aid in self.last_attacks:
                w *= 0.25
            if aid == "air_raid_hymn" and self.mode == MODE_ANYA:
                w *= 2.4
            if aid == "melee_smack" and self.boss_pos.distance_to(self.player_pos) > 520:
                w *= 0.3
            # Мутатор фазы 3: эффектные атаки босса чуть чаще под конец боя:
            if self.boss_phase >= 3 and aid in ("phantom_clone", "vortex_67", "boss_landing", "triple_charge"):
                w *= 1.6
            if any(attacks_clash(aid, other) for other in exclude):
                w = 0.0
            weights.append(w)
        # Выбор с весами через random.choices (стабильно и прозрачно):
        return self.rng.choices(pool, weights=weights, k=1)[0]

    def eye_world_positions(self, stem: str) -> list[tuple[float, float]]:
        """Мировые координаты глаз указанного стикера через `assets.sergey_eye_positions`.

        `img_rect` построен в мировых единицах как `img.get_rect(midbottom=(boss.x, boss.y))` —
        ровно по тем же пропорциям стикера, что и блит `midbottom` на экране (zoom камеры = 1.0).
        """
        im = self.app.assets.sergey[stem]
        img_rect = im.get_rect(midbottom=(int(round(self.boss_pos.x)), int(round(self.boss_pos.y))))
        pts_w = self.app.assets.sergey_eye_positions(stem, img_rect)
        return [(float(px), float(py)) for (px, py) in pts_w]

    def trigger_attack(self, att_id: str, *, proximity_melee: bool = False) -> bool:
        """Запускает атаку Сергея/компаньона по id кодекса поверх уже идущих.

        `proximity_melee=True` — особый ближний удар в упор: он НЕ занимает слот
        лимита сложности и НЕ вытесняет уже идущую атаку (та продолжается сама
        по себе), а просто добавляется поверх неё со своим замахом-телеграфом.
        """
        if att_id not in ALL_CODEX_IDS:
            return False
        # Скриптовые ивенты DEMON'S SHOT никогда не запускаются против Ани:
        if att_id in ("cork_salute", "lemonade_flood", "countdown_slams", "rave_spiral") \
                and self.mode != MODE_FAMSUL:
            return False
        if att_id in ("anya_tomatoes", "anya_rush", "anya_zone_control") \
                and self.mode != MODE_ANYA:
            return False
        if att_id == "dozer":
            # Дозер стартует своим путём (`_start_dozer`, он же открывает карточку кодекса):
            # лимит 2 за бой и гейты по времени боя живут в `_cast_next_attack`.
            self._start_dozer()
            return True
        if att_id == "ransomware":
            # Вирус стартует своим путём (`_start_virus`, он же открывает карточку кодекса):
            # максимум 1 за бой и гейты живут в `_cast_next_attack`.
            return self._start_virus()

        if proximity_melee:
            if att_id != "melee_smack" or self._attack("melee_smack") is not None or self._boss_z > 1.0:
                return False
            self._melee_proximity_cd = MELEE_PROXIMITY_COOLDOWN

        # Отметка в кодексе при РЕАЛЬНОМ применении (перехват `companion_intercept` тоже отмечается в момент перехвата):
        self.discover(att_id)
        self.perf_cooldowns[att_id] = 7.0
        self.last_attacks = (self.last_attacks + [att_id])[-5:]

        b = self.boss_pos
        p = self.player_pos
        started: dict | None = None

        if att_id == "melee_smack":
            self.boss_stem = "scaryface" if self.rng.random() < 0.5 else "areyouserious"
            dirv = pygame.Vector2(p.x - b.x, p.y - b.y)
            if dirv.length_squared() > 1:
                dirv.normalize_ip()
            # Приближается рывком к игроку перед ударом (если далеко — подскакивает на 280px, но не в лоб насквозь):
            windup = 0.72
            # Поверх идущей якорной/движущейся атаки Сергей не бежит за игроком:
            # иначе он утащит прицел лучей/точку чужого телеграфа. Сектор при этом
            # остаётся на месте босса — игрок честно видит зону и уходит из неё.
            _busy_conflict = any(pf["id"] in MOVING_ATTACKS or pf["id"] in ANCHORED_ATTACKS for pf in self.perfs)
            started = {
                "id": "melee_smack", "t": 0.0, "dur": windup + 0.34, "phase": "windup", "windup": windup,
                "dir": dirv, "hit_done": False, "done_missed": False, "reach": 165.0, "half_cone": 1.2,
                "proximity": bool(proximity_melee),
                "no_chase": bool(proximity_melee and _busy_conflict),
            }
            self.app.sounds.play_synth("voice_low", volume=0.7)

        elif att_id == "eye_lasers":
            # Стикер lasers, лучи СТРОГО из точек глаз lasers через sergey_eye_positions!
            self.boss_stem = "lasers"
            eyes = self.eye_world_positions("lasers")
            ang0 = math.atan2(p.y - eyes[0][1], p.x - eyes[0][0])
            started = {
                "id": "eye_lasers", "t": 0.0, "dur": 2.25, "phase": "warn", "warn_dur": 0.95,
                "angle": ang0, "eyes_stem": "lasers", "half_w": 15.0,
                # Мутатор фаз: наводка в огне чуть живее на фазах 2–3:
                "track_speed": (0.25, 0.32, 0.40)[max(0, min(2, self.boss_phase - 1))],
            }
            self.app.sounds.play_synth("warn_beep", volume=0.75)

        elif att_id == "laser_sweep":
            # Стикер lasers2 — два розовых веерных луча из глаз lasers2 (не зависит от фазы босса).
            self.boss_stem = "lasers2"
            eyes = self.eye_world_positions("lasers2")
            ang0 = math.atan2(p.y - eyes[0][1], p.x - eyes[0][0])
            started = {
                "id": "laser_sweep", "t": 0.0, "dur": 3.3, "phase": "warn", "warn_dur": 1.1,
                "angle": ang0 - 0.65, "sweep_span": 1.55,
                "eyes_stem": "lasers2", "half_w": 14.0,
            }
            self.app.sounds.play_synth("warn_beep", volume=0.75)

        elif att_id == "burgers_rain":
            self.boss_stem = "burgers"
            n = 22 if self.boss_phase < 3 else 30
            for i in range(n):
                ang = self.rng.uniform(0, math.tau)
                rr = self.rng.uniform(0, 360.0)
                cx, cy = clamp_to_arena(p + pygame.Vector2(math.cos(ang) * rr, math.sin(ang) * rr), margin=50.0)
                self.hazards.append({
                    "kind": "burger", "x": cx, "y": cy, "t": -i * 0.08, "fall_dur": 1.15,
                    "r": 58.0, "dmg": 17.0, "exploded": False,
                })
            self.app.sounds.play_synth("voice_b", volume=0.8)
            self.say("Сергей", "Держи бургеров! Не проголодаешься на моём острове!", ["gross", "laughing"], life=3.5)

        elif att_id == "lemon_puddles":
            # Показываем стикер Сергея с лимоном как вывеску-купон над ним (чистый силуэт на арене — тело из body-стикеров):
            self.boss_stem = "areyouserious"
            for i in range(7):
                ang = (math.tau * i / 7.0) + self.rng.uniform(-0.3, 0.3)
                rr = self.rng.uniform(90.0, 330.0)
                pos = clamp_to_arena(p + pygame.Vector2(math.cos(ang) * rr, math.sin(ang) * rr), margin=60.0)
                self.hazards.append({
                    "kind": "lemon", "x": pos.x, "y": pos.y, "t": -1.0, "warn_dur": 1.0,
                    "dur": 14.0, "r": 92.0, "tick_dmg_t": 0.0,
                })
            self.fx.notice("ЛИМОННЫЕ ЛУЖИ!", (255, 226, 90), duration=1.6,
                           sub="Жёлтые круги сейчас станут кислотой — успей уйти!")
            self.app.sounds.play_synth("puddle_splat", volume=0.95)
            self.app.sounds.play_meme("message_2", volume=0.45, cooldown=2.0)
            self._lemon_sign_t = 5.0

        elif att_id == "sky_bombs_frag":
            self.boss_stem = "scaryface"
            for i in range(12):
                ang = self.rng.uniform(0, math.tau)
                rr = self.rng.uniform(0, 290.0)
                pos = clamp_to_arena(p + pygame.Vector2(math.cos(ang) * rr, math.sin(ang) * rr), margin=60.0)
                self.hazards.append({
                    "kind": "bomb", "x": pos.x, "y": pos.y, "z": 560.0, "vz": -10.0,
                    "g": 430.0, "r": 86.0, "dmg": 24.0, "exp_kind": "frag", "life": 5.0,
                })
            self.app.sounds.play_meme("vozdukh", volume=0.65, cooldown=4.0)

        elif att_id == "cluster_bombs":
            self.boss_stem = "scaryface"
            for i in range(5):
                offx = (i - 2) * 125.0
                self.hazards.append({
                    "kind": "bomb", "x": p.x + offx, "y": p.y + self.rng.uniform(-55, 55), "z": 620.0, "vz": -15.0,
                    "g": 390.0, "r": 70.0, "dmg": 20.0, "exp_kind": "cluster", "life": 5.0, "cluster": True,
                })
            self.app.sounds.play_synth("warn_beep", volume=0.9)

        elif att_id == "phosphor_carpet":
            self.boss_stem = "sybau-shutyourbitchassup"
            # 3 параллельные полосы фосфора, перпендикулярные оси взгляда босса на игрока:
            dirv = pygame.Vector2(p.x - b.x, p.y - b.y)
            dirv = dirv.normalize() if dirv.length_squared() > 1 else pygame.Vector2(1, 0)
            perp = pygame.Vector2(-dirv.y, dirv.x)
            for row in range(3):
                for col in range(6):
                    pos = p + dirv * ((row - 1) * 130.0) + perp * ((col - 2.5) * 135.0)
                    pos = clamp_to_arena(pos, margin=70.0)
                    self.hazards.append({
                        "kind": "phosphor_bomb", "x": pos.x, "y": pos.y, "t": 0.0, "warn_dur": 1.1 + row * 0.22,
                        "exploded": False, "r": 62.0, "dmg": 20.0,
                    })
            self.app.sounds.play_synth("warn_beep", volume=0.7)

        elif att_id == "air_raid_hymn":
            self.boss_stem = "withisraelflagsonbg"
            self._start_air_raid()

        elif att_id == "rocket_warning":
            self.boss_stem = "scaryface"
            self.app.sounds.play_clip("rocket_siren", volume=0.9)
            self.app.sounds.play_meme("vash-syn-smotrit-sirena", volume=0.6, cooldown=6.0)
            self.fx.notice("РАКЕТНЫЙ ОБСТРЕЛ — ВНИМАНИЕ СИРЕНА!", (255, 92, 100), duration=2.2)
            for i in range(16):
                target = p + pygame.Vector2(self.rng.uniform(-420, 420), self.rng.uniform(-380, 380))
                target = clamp_to_arena(target, margin=60.0)
                delay = 1.55 + (i % 4) * 0.22 + (i // 4) * 0.08
                self.hazards.append({
                    "kind": "rocket", "x": target.x, "y": target.y, "delay": delay, "t": 0.0,
                    "spawned_fall": False, "r": 92.0, "dmg": 24.0,
                })

        elif att_id == "tnt_chain":
            self.boss_stem = "sybau-shutyourbitchassup"
            dirv = pygame.Vector2(p.x - b.x, p.y - b.y)
            if dirv.length_squared() > 1:
                dirv.normalize_ip()
            else:
                dirv = pygame.Vector2(1, 0)
            start_p = p - dirv * 210.0
            for i in range(7):
                pos = clamp_to_arena(start_p + dirv * (i * 72.0), margin=60.0)
                self.hazards.append({
                    "kind": "tnt", "x": pos.x, "y": pos.y, "fuse": 1.65 + i * 0.22, "t": 0.0,
                    "r": 76.0, "dmg": 22.0, "exploded": False,
                })
            self.app.sounds.play_synth("bomb_tick", volume=0.95)

        elif att_id in ("gas_cloud", "gas_trail"):
            self.boss_stem = "burgers" if att_id == "gas_cloud" else "scaryface"
            direction = p - b
            direction = direction.normalize() if direction.length_squared() > 1 else pygame.Vector2(1, 0)
            perpendicular = pygame.Vector2(-direction.y, direction.x)
            offsets = [0] if att_id == "gas_cloud" else [-1, 0, 1]
            for i, offset in enumerate(offsets):
                target = clamp_to_arena(p + perpendicular * (offset * 185), margin=90)
                self.hazards.append({"kind": "gas", "x": target.x, "y": target.y,
                                     "t": 0.0, "warn_dur": 1.2 + i * 0.25,
                                     "dur": 3.5, "r": 110 if len(offsets) == 1 else 75,
                                     "tick": 0.0, "sound_played": False})
            self.app.sounds.play_synth("warn_beep", volume=0.65)
            self.fx.notice("ГАЗОВАЯ АТАКА!", (180, 230, 95), duration=1.4,
                           sub="Уходи из отмеченной области!")

        elif att_id in ("crossfire", "split_fan", "zigzag_fan"):
            self.boss_stem = "nerd" if att_id == "crossfire" else "shocked"
            started = {"id": att_id, "t": 0.0, "dur": 3.0,
                         "next_burst": 1.0, "bursts_done": 0}
            self.fx.notice("КРЕСТОВОЙ ЗАЛП!" if att_id == "crossfire" else "РАЗОРВАННЫЙ ВЕЕР!",
                           (255, 210, 120), duration=1.0)
            self.app.sounds.play_synth("warn_beep", volume=0.7)

        elif att_id == "shmup_fan":
            self.boss_stem = "shocked"
            started = {
                "id": "shmup_fan", "t": 0.0, "dur": 2.4, "next_burst": 0.35, "bursts_done": 0,
                "bursts_max": 6 if self.boss_phase >= 3 else 5,   # мутатор фазы 3
            }
            self.app.sounds.play_synth("warn_beep", volume=0.6)

        elif att_id == "spiral_mana":
            self.boss_stem = "nerd"
            started = {
                "id": "spiral_mana", "t": 0.0, "dur": 3.1, "next_orb": 0.1, "base_angle": 0.0,
                "arms": 3 if self.boss_phase >= 3 else 2,          # мутатор фазы 3: третья рука спирали
            }

        elif att_id == "charge_dash":
            self.boss_stem = "sybau-shutyourbitchassup"
            dirv = pygame.Vector2(p.x - b.x, p.y - b.y)
            if dirv.length_squared() > 1:
                dirv.normalize_ip()
            if dirv.length_squared() < 1:
                dirv = pygame.Vector2(0, 1)
            started = {
                "id": "charge_dash", "t": 0.0, "dur": 1.95, "phase": "windup", "windup": 0.85,
                "dir": dirv, "start_pos": pygame.Vector2(b), "hit_done": False, "done_missed": False,
            }
            self.app.sounds.play_synth("warn_beep", volume=0.9)
            # Таран «Сергей на звуке»: поверх предупреждений — фраза про отправку на СВО.
            self._play_sergey_voice(VOICE_TARAN_SVO)

        elif att_id == "bullet_ring":
            self.boss_stem = "areyouserious"
            started = {
                "id": "bullet_ring", "t": 0.0, "dur": 2.3, "rings_done": 0, "next_ring": 0.25,
                "rings_max": 5 if self.boss_phase >= 3 else 4,     # мутатор фазы 3
            }
            self.app.sounds.play_synth("warn_beep", volume=0.7)

        elif att_id == "flag_barrage":
            self.boss_stem = "withisraelflagsonbg"
            started = {
                "id": "flag_barrage", "t": 0.0, "dur": 3.0, "rows_done": 0, "next_row": 0.35,
                "dir": dirv_to(p, b), "gap_col": 0,
            }
            self.app.sounds.play_synth("voice_b", volume=0.8)

        elif att_id == "selfie_flash":
            # Сергей держит в поднятой руке стикер selfiе (`sergey['selfie']` рисуем как карточку в рамке телефона!):
            self.boss_stem = "shocked"
            started = {
                "id": "selfie_flash", "t": 0.0, "dur": 2.1, "windup": 1.35, "flashed": False,
                "radius": 445.0,
            }
            self.app.sounds.play_synth("ui_click", volume=0.9)

        elif att_id == "nerd_beam":
            self.boss_stem = "nerd"
            ang0 = math.atan2(p.y - (b.y - 98), p.x - b.x)
            started = {
                "id": "nerd_beam", "t": 0.0, "dur": 2.9, "windup": 1.0, "angle": ang0, "half_w": 18.0,
                # Целится в игрока, а дальше и прицел (секунду замаха), и луч поворачиваются
                # медленно, с одной скоростью независимо от фазы босса:
                "telegraph": "red_tracking",
                "track_speed": 0.34,
            }
            self.app.sounds.play_meme("rezultaty-po-zaprosu-robloks", volume=0.5, cooldown=3.0)
            self.fx.notice("КРАСНАЯ ЛИНИЯ = ПРИЦЕЛ!", (255, 90, 90), duration=1.2,
                           sub="Сойди с красного луча за секунду до выстрела!")

        elif att_id == "turn_right_wave":
            # Стикер `turn-right` показываем как неоновую указку справа от Сергея, поле волны — справа от босса!
            self.boss_stem = "withisraelflagsonbg"
            dirv = pygame.Vector2(1, 0)
            # Выбираем «направо» относительно направления босса к игроку (справа для босса!):
            fwd = pygame.Vector2(p.x - b.x, p.y - b.y)
            if fwd.length_squared() > 1:
                fwd.normalize_ip()
            right_dir = pygame.Vector2(-fwd.y, fwd.x)  # правая сторона относительно взгляда
            started = {
                "id": "turn_right_wave", "t": 0.0, "dur": 2.4, "windup": 1.3,
                "dir": right_dir, "half_len": 520.0, "half_w": 210.0, "triggered": False,
            }
            self.app.sounds.play_synth("warn_beep", volume=0.85)

        elif att_id == "companion_intercept":
            # Босс активно встаёт грудью перед компаньонкой, перехватывая удар и пуская ответную волну!
            self.boss_stem = "areyouserious"
            started = {
                "id": "companion_intercept", "t": 0.0, "dur": 1.35, "did_ring": False, "interpose_done": False,
            }

        elif att_id == "triple_charge":
            # Стикер lasers3 («67 OKAK»): три стадии — левый глаз, правый глаз, оба веером.
            self.boss_stem = "lasers3"
            eyes0 = self.eye_world_positions("lasers3")
            ang0 = math.atan2(p.y - eyes0[0][1], p.x - eyes0[0][0]) if eyes0 else 0.0
            started = {
                "id": "triple_charge", "t": 0.0, "dur": 3.4, "phase": "warn", "eyes_stem": "lasers3",
                "angle": ang0, "angles": [ang0], "cur_eye_idx": [0], "half_w": 15.0,
                "track_speed": (0.22, 0.28, 0.36)[max(0, min(2, self.boss_phase - 1))],
            }
            self.app.sounds.play_synth("warn_beep", volume=0.75)
            self.say("Сергей", "Тройной заряд! 67 OKAK — считай: левый, правый, оба!", ["evil", "SOshocked"], life=3.0)

        elif att_id == "telegram_cards":
            self.boss_stem = "ohhiunderstanditnow"
            n_cards = (6, 7, 8)[max(0, min(2, self.boss_phase - 1))]
            shots = self.app.assets.telegram_shots
            for i in range(n_cards):
                ang = self.rng.uniform(0, math.tau)
                rr = self.rng.uniform(40.0, 370.0)
                pos = clamp_to_arena(p + pygame.Vector2(math.cos(ang) * rr, math.sin(ang) * rr), margin=90.0)
                self.hazards.append({
                    "kind": "telegram_card", "x": pos.x, "y": pos.y, "t": -i * 0.13,
                    "fall_dur": 1.35, "hw": 88.0, "hh": 62.0, "dmg": 19.0,
                    "shot": (self.rng.randrange(len(shots)) if shots else 0),
                    "rot": self.rng.uniform(-0.10, 0.10), "exploded": False,
                })
            self.app.sounds.play_meme("message_2", volume=0.7, cooldown=2.0)
            self.say("Сергей", "Это пиздец..... Держи мои скрины из телеги!", ["shocked", "wtf-headblow"], life=3.4)

        elif att_id == "neuro_orbs":
            self.boss_stem = "nerd"
            started = {
                "id": "neuro_orbs", "t": 0.0, "dur": 2.7, "next_orb": 0.15, "spawned": 0,
                "max_orbs": (8, 10, 12)[max(0, min(2, self.boss_phase - 1))],
                "homing": (1.05, 1.25, 1.50)[max(0, min(2, self.boss_phase - 1))],
            }
            self.app.sounds.play_meme("rezultaty-po-zaprosu-robloks", volume=0.45, cooldown=3.0)
            # Нейро-орбы короля нейронки: поверх мем-звука — «тыщ-тыщ-тыщ-тыщ» Сергея.
            self._play_sergey_voice(VOICE_NEURO_ORBS)
            self.say("Сергей", "Король нейронки запустил самонаводящиеся орбы. Нейронка не заменит... рикошет от твоего парирования!", ["nerd", "evil"], life=3.2)

        elif att_id == "split_orbs":
            self.boss_stem = "shocked"
            started = {
                "id": "split_orbs", "t": 0.0, "dur": 2.5, "next_shot": 0.2, "shots": 0,
                "max_shots": 4 if self.boss_phase >= 3 else 3,
            }
            self.app.sounds.play_synth("warn_beep", volume=0.7)

        elif att_id == "boss_landing":
            self.boss_stem = "scaryface"
            target = clamp_to_arena(pygame.Vector2(p.x, p.y), margin=95.0)
            started = {
                "id": "boss_landing", "t": 0.0, "dur": 1.6, "phase": "takeoff",
                "target": target, "start_pos": pygame.Vector2(b.x, b.y),
                "land_r": 175.0 if self.boss_phase >= 3 else 155.0, "landed": False,
            }
            self.app.sounds.play_synth("voice_low", volume=0.7)
            self.say("Сергей", "Приземляюсь ПРЯМО на тебя! Снят с орбиты, лох пузатый!", ["VERYangry", "evil"], life=3.2)

        elif att_id == "phantom_clone":
            self.boss_stem = "tryingnottolaugh"
            clone_pos = clamp_to_arena(pygame.Vector2(2 * p.x - b.x, 2 * p.y - b.y), margin=85.0)
            dirv = pygame.Vector2(p.x - clone_pos.x, p.y - clone_pos.y)
            dirv = dirv.normalize() if dirv.length_squared() > 1 else pygame.Vector2(1, 0)
            max_dashes = 2 if self.boss_phase >= 2 else 1
            started = {
                "id": "phantom_clone", "t": 0.0, "dur": 2.0 + 1.5 * (max_dashes - 1),
                "stage": "warn", "stage_t": 0.0, "warn_dur": 0.85,
                "clone_pos": clone_pos, "clone_stem": self.rng.choice(("scaryface", "sybau-shutyourbitchassup")),
                "dir": dirv, "dashes_done": 0, "max_dashes": max_dashes,
                "dashed": 0.0, "hit_done": False,
            }
            self.app.sounds.play_synth("teleport", volume=0.8)
            self.say("Сергей", "А теперь я ДВАЖДЫ! Фантом-дубль атакует!", ["evil", "laughing"], life=3.2)

        elif att_id == "vortex_67":
            self.boss_stem = "lasers3"
            centers = [clamp_to_arena(pygame.Vector2(p.x, p.y), margin=110.0)]
            if self.boss_phase >= 3:
                # Мутатор фазы 3: вторая воронка сбоку от игрока.
                perp = pygame.Vector2(-(p.y - b.y), p.x - b.x)
                perp = perp.normalize() if perp.length_squared() > 1 else pygame.Vector2(1, 0)
                centers.append(clamp_to_arena(p + perp * (VORTEX_RADIUS * 1.8), margin=110.0))
            for c in centers:
                self.hazards.append({
                    "kind": "vortex", "x": c.x, "y": c.y, "t": 0.0, "warn_dur": VORTEX_WARN, "dur": VORTEX_ACTIVE,
                    "r": VORTEX_RADIUS, "dmg": 20.0, "exploded": False,
                })
            self.app.sounds.play_synth("sonic_boom", volume=0.75)
            self._play_sergey_voice(VOICE_VORTEX_67)
            self.fx.notice("ВИХРЬ «67»!", (190, 130, 255), duration=1.6, sub="Пешком не выйти — рывок и блинк за круг!")
            self.say("Сергей", "67! Окакъ! Вихрем вокруг этой дачи!", ["SOshocked", "evil"], life=3.2)

        elif att_id == "famsul_corks":
            # Пробки Пандемониума: отскакивают от края арены до 10 раз (только режим Фам Суль
            # в обычной ротации; вручную из практики/тестов — стреляет сам Сергей).
            self.boss_stem = "tryingnottolaugh"
            started = {
                "id": "famsul_corks", "t": 0.0, "dur": 3.1, "next_cork": 0.2, "spawned": 0,
                "max_corks": 6 if self.boss_phase >= 3 else 5,
            }
            self.app.sounds.play_synth("cork", volume=0.9)
            self.say("Фам Суль" if self.mode == MODE_FAMSUL else "Сергей", "Пробки полетели! Отскакивают от краёв — лови ритм, смертный!", ["drunk", "yay"], life=3.2)

        elif att_id == "cork_salute":
            # СКРИПТ ПЕСНИ (DEMON'S SHOT): ровно ТРИ пробки шампанского веером в игрока,
            # каждая честно отскакивает от круглого края арены до 10 раз (как в famsul_corks,
            # но залп — одним махом и только по таймингу дропов, не в случайной ротации!):
            self.boss_stem = "tryingnottolaugh"
            origin = self.companion_pos if self.mode == MODE_FAMSUL else self.boss_pos
            aim0 = math.atan2(p.y - origin.y, p.x - origin.x)
            perp = pygame.Vector2(-math.sin(aim0), math.cos(aim0))
            for off in (-0.22, 0.0, 0.22):
                aim = aim0 + off
                # ГИГАНТСКИЕ пробки (спрайт 130×90, ровно в 5 раз больше старых 26×18):
                # раздвинуты в веере уже на старте, чтобы не слипаться; каждая сносит 30 HP!
                spawn = pygame.Vector2(origin.x, origin.y - 62) + perp * (off * 250.0)
                pr = self._spawn_enemy_proj(
                    "cork", spawn.x, spawn.y,
                    math.cos(aim) * 360.0, math.sin(aim) * 360.0,
                    r=50.0, dmg=30.0, life=13.0, from_famsul=(self.mode == MODE_FAMSUL))
                pr["bounces_left"] = 10
                pr["giant"] = True
            self.app.sounds.play_synth("cork", volume=1.0)
            self.app.sounds.play_synth("sonic_boom", volume=0.55, cooldown=0.4)
            self.say("Фам Суль" if self.mode == MODE_FAMSUL else "Сергей",
                     "Салют пробок — по дропу! Три штуки и десять отскоков!", ["drunk", "yay"], life=3.0)
            started = {"id": "cork_salute", "t": 0.0, "dur": 0.8}

        elif att_id == "lemonade_flood":
            # СКРИПТ ПЕСНИ (DEMON'S SHOT): ОГРОМНЫЕ лужи лимонада (r=175 против 92 у обычного лимона).
            # Внутри НЕ бьют по HP — забирают ТРЕЗВОСТЬ (растёт опьянение игрока):
            self.boss_stem = "areyouserious"
            for i in range(3):
                ang = (math.tau * i / 3.0) + self.rng.uniform(-0.35, 0.35) + 0.7
                rr = self.rng.uniform(110.0, 270.0)
                pos = clamp_to_arena(p + pygame.Vector2(math.cos(ang) * rr, math.sin(ang) * rr), margin=180.0)
                self.hazards.append({
                    "kind": "lemonade", "x": pos.x, "y": pos.y, "t": -i * 0.35,
                    "warn_dur": 0.9, "dur": 11.0, "r": 175.0, "tick_t": 0.0,
                })
            self.app.sounds.play_synth("puddle_splat", volume=0.95)
            self._lemon_sign_t = 5.0
            self.say("Сергей", "Ещё по одному? Лимонадный потоп — трезвость прощай!", ["gross", "drunk"], life=3.4)
            started = {"id": "lemonade_flood", "t": 0.0, "dur": 0.5}

        elif att_id == "countdown_slams":
            # Обратный отсчёт перед дропом: ТРИ удара по биту, каждый с честным телеграфом.
            self.boss_stem = "scaryface"
            self.fx.notice("ТРИ — ДВА — ОДИН!", (255, 210, 80), duration=1.35,
                           sub="Уходи из отмеченного круга до удара!")
            self.say("Фам Суль", "Три… два… один… ПОШЛИ!", ["yay", "drunk"], life=2.4)
            self.app.sounds.play_synth("warn_beep", volume=0.9)
            started = {
                "id": "countdown_slams", "t": 0.0, "dur": 1.9,
                "next_slam": 0.08, "slams": 0,
                "base_angle": self.rng.uniform(0.0, math.tau),
            }

        elif att_id == "rave_spiral":
            # Финальный рейв: две неоновые спирали разноцветных орбов крутятся от Сергея.
            self.boss_stem = "lasers3"
            self.fx.notice("РЕЙВ-СПИРАЛЬ!", (255, 105, 225), duration=1.8,
                           sub="Уходи с линии спиралей — яркие орбы можно парировать [R]!")
            self.say("Сергей", "ФИНАЛЬНЫЙ РЕЙВ! Лови неоновую спираль!", ["evil", "yay"], life=3.0)
            self.app.sounds.play_synth("laser_blue", volume=0.8)
            started = {
                "id": "rave_spiral", "t": 0.0, "dur": 3.75,
                "next_orb": 0.06, "shots": 0, "base_angle": 0.0,
            }

        elif att_id == "anya_tomatoes":
            # Компаньонские залпы не прерывают перфоманс босса:
            self._anya_tomato_volley()

        elif att_id == "anya_rush":
            self._anya_rush()

        elif att_id == "anya_zone_control":
            self._anya_zone_control()

        elif att_id == "famsul_heads":
            # Снаряды — вращающиеся головы листа `famsul_head` (`famsul_heads`) — веерами от компаньона и босса!
            origin = self.companion_pos if self.mode == MODE_FAMSUL else self.boss_pos
            started = {
                "id": "famsul_heads", "t": 0.0, "dur": 2.8, "next_wave": 0.2, "waves": 0,
            }
            self.app.sounds.play_synth("cork", volume=0.9)

        elif att_id == "shot_roulette_drink":
            # Шот-рулетка в режиме Фам Суль (если вдруг вызвали в другом режиме вручную — всё равно корректно открывается
            # только в режиме Фам Суль по правилам игры!):
            self.start_roulette(by_player=True)

        elif att_id == "chess_game":
            from game.game.chess_attack import CHESS_DURATION, ChessAttack
            chess_atk = ChessAttack(anchor=pygame.Vector2(p), rng=self.rng, duration=CHESS_DURATION)
            chess_atk.start_audio(self.app.sounds)
            # Появление шахмат: поверх шахматного интро — «alien gambit» Сергея.
            self._play_sergey_voice(VOICE_ALIEN_GAMBIT)
            self.boss_stem = "nerd"
            self.fx.notice(
                "ШАХМАТЫ С СЕРГЕЕМ!",
                (235, 236, 208),
                duration=2.0,
                sub="Сергей играет за чёрных. Фигуры бьют слабо — просто не зевай!",
            )
            self.say("Сергей", "Смотри, какой у меня дебют! Ща пожертвую ладью!", ["nerd", "laughing"], life=3.6)
            started = {
                "id": "chess_game",
                "t": 0.0,
                "dur": CHESS_DURATION,
                "chess": chess_atk,
            }

        elif att_id == "electric_chair":
            self.boss_stem = "lasers3"
            self.fx.notice("ЭЛЕКТРИЧЕСКИЙ СТУЛ!", (150, 215, 255), duration=2.0,
                           sub="Молнии бьют в отмеченные места — не стой на месте!")
            self.say("Сергей", "Присаживайся! Сейчас будет разряд!", ["evil", "laughing"], life=3.2)
            self.app.sounds.play_synth("sonic_boom", volume=0.8)
            started = {"id": "electric_chair", "t": 0.0, "dur": CHAIR_DURATION, "next_strike": 0.3, "strikes": 0}

        elif att_id == "summer_snow":
            self.boss_stem = "chill2"
            self._snow_tick_t = 0.0
            for i in range(SNOW_PUDDLES):
                # Первая метка — под игроком, остальные кольцом вокруг него:
                ang = math.tau * i / (SNOW_PUDDLES - 1) + self.rng.uniform(-0.3, 0.3)
                rr = 0.0 if i == 0 else self.rng.uniform(150.0, 400.0)
                pos = clamp_to_arena(p + pygame.Vector2(math.cos(ang), math.sin(ang)) * rr, margin=60.0)
                self.hazards.append({"kind": "snow", "phase": "mark", "x": pos.x, "y": pos.y,
                                     "t": 0.0, "r": SNOW_RADIUS})
            self.fx.notice("СНЕГ ЛЕТОМ!", (235, 246, 255), duration=1.6,
                           sub="Уйди с белых меток: снег замедляет и морозит!")
            channel = self.app.sounds.play_clip("sergey_stun", volume=0.85, loops=10)
            self._snow_prep_sound = (channel, channel.get_sound()) if channel is not None else None
            started = {"id": "summer_snow", "t": 0.0, "dur": SNOW_PREP + SNOW_FLIGHT, "fired": False}

        if started is not None:
            if proximity_melee and att_id == "melee_smack":
                # Поверх лимита и БЕЗ вытеснения: текущая атака продолжает идти,
                # ближний удар лишь добавляется рядом со своим телеграфом.
                if self._attack("melee_smack") is None:
                    self.perfs.append(started)
            else:
                # Ротация несовместимые не выбирает; при прямом вызове новая атака заменяет те,
                # с которыми не уживается, остальные идут дальше.
                self.perfs = [pf for pf in self.perfs if not attacks_clash(pf["id"], att_id)] + [started]
        if att_id in FIELD_ATTACK_SECONDS:
            self._field_attacks = [fa for fa in self._field_attacks if fa["id"] != att_id]
            self._field_attacks.append({"id": att_id, "left": FIELD_ATTACK_SECONDS[att_id]})
        self._hold_beam_sticker()
        return True

    # ------------------------------------------------------------------
    def _tick_performance(self, dt: float, scripted_only: bool = False) -> None:
        for pf in list(self.perfs):
            # Атаку мог снять предыдущий шаг этого же кадра (парирование, смерть игрока).
            if any(live is pf for live in self.perfs) and (pf.get("scripted") or not scripted_only):
                self._tick_attack(pf, dt)
        self._hold_beam_sticker()

    def _tick_attack(self, pf: dict, dt: float) -> None:
        pf["t"] += dt
        pid = pf["id"]
        b, p = self.boss_pos, self.player_pos

        if pid == "dozer":
            self._tick_dozer(pf, dt)
            return

        if pid == "chess_game":
            chess_atk = pf.get("chess")
            if chess_atk is not None:
                def _on_chess_hit(dmg: float, src: str) -> None:
                    self._hurt_player(dmg, source=src)
                alive = chess_atk.update(dt, self.player_pos, self.app.sounds, on_hit_player=_on_chess_hit)
                pf["t"] = chess_atk.t if alive else pf["dur"]
            return

        if pid == "electric_chair":
            # Последние метки успевают ударить до конца атаки:
            while pf["next_strike"] <= min(pf["t"], pf["dur"] - CHAIR_WARN - CHAIR_BOLT_LIFE):
                pf["next_strike"] += CHAIR_STRIKE_EVERY
                pf["strikes"] += 1
                self._spawn_lightning(near=pf["strikes"] % 2 == 1)
            return

        if pid == "summer_snow":
            if pf["t"] >= SNOW_PREP and not pf["fired"]:
                pf["fired"] = True
                for hz in self.hazards:
                    if hz["kind"] == "snow" and hz["phase"] == "mark":
                        hz.update(phase="fly", t=0.0, sx=b.x, sy=b.y - 60.0)
                self.app.sounds.play_synth("dash", volume=0.9)
            return

        if pid == "melee_smack":
            if pf["t"] < pf["windup"]:
                pf["phase"] = "windup"
                # Подтягивается к игроку в лоб бегом во время размаха (замедленно),
                # ЕСЛИ не конфликтует с уже идущей атакой: при лучах/таране босс
                # стоит на месте и телеграф сектора честно остаётся на его позиции.
                _conflict = pf.get("no_chase") or any(
                    other is not pf and (other["id"] in MOVING_ATTACKS or other["id"] in ANCHORED_ATTACKS)
                    for other in self.perfs)
                to_p = pygame.Vector2(p.x - b.x, p.y - b.y)
                if self._story_melee_only() and to_p.length_squared() > 1.0:
                    # Сюжетный бой: Сергей ДОВОРАЧИВАЕТСЯ на игрока во время замаха.
                    # Раньше направление удара фиксировалось в момент замаха, и если
                    # игрок стоял вплотную/обходил Сергея — удар уходил в пустоту и
                    # урона не было вообще. Сектор-телеграф тоже доворачивается (он
                    # рисуется из `dir`), поэтому удар остаётся честным.
                    pf["dir"] = to_p.normalize()
                if not _conflict and to_p.length() > 85.0:
                    to_p.normalize_ip()
                    self.boss_pos += to_p * (285.0 * dt)
            else:
                if pf["phase"] != "strike":
                    pf["phase"] = "strike"
                    # Звук свинга:
                    self.app.sounds.play_synth("slash", volume=1.0)
                    self.fx.slash_arc_fx(b.x, b.y - 55, math.atan2(pf["dir"].y, pf["dir"].x), pf["reach"], color=(255, 90, 90))
                # Проверяем удар на линии между боссом и игроком:
                hit_player = False
                pb = pygame.Vector2(p.x - b.x, p.y - b.y)
                # Сюжетный бой: удар «в упор» считается попаданием даже вне конуса —
                # в сценке Сергей не должен мазать, стоя вплотную к димасу.
                _point_blank = self._story_melee_only() and pb.length() <= 110.0
                if pb.length() <= pf["reach"] and (
                        _point_blank
                        or abs(self._ang_diff(math.atan2(pb.y, pb.x), math.atan2(pf["dir"].y, pf["dir"].x))) <= pf["half_cone"]):
                    if self.parry_timer > 0:
                        # Парирование отражает самого Сергея — он оглушается и промахивается!
                        pf["done_missed"] = True
                        self._apply_stun(1.5, "парирование")
                        self.parry_count += 1
                        self._end_attack(pf)
                        self._boss_melee_missed(parried_by_parry=True)
                        return
                    elif self.invuln_timer <= 0 and self.dash_timer <= 0:
                        hit_player = True
                        self._hurt_player_from_attack(23.0, source="melee_smack")
                # Слом ящиков его ударом:
                self._damage_props_at(b.x + pf["dir"].x * 80, b.y + pf["dir"].y * 80, 70, 30)
                if pf["t"] >= pf["windup"] + 0.16 and not pf["hit_done"]:
                    pf["hit_done"] = True
                    if not hit_player:
                        self._boss_melee_missed(parried_by_parry=False)

        elif pid in ("eye_lasers", "laser_sweep"):
            if pf["t"] >= pf["warn_dur"]:
                pf["phase"] = "fire"
                stem = pf["eyes_stem"]
                # Лучи строго из точек глаз текущего стикера через `eye_world_positions(stem)`:
                eyes_w = self.eye_world_positions(stem)
                # Плавно поворачивает стволы к игроку в режиме eye_lasers (медленно — можно уйти!):
                if pid == "eye_lasers":
                    src_x = sum(e[0] for e in eyes_w) / max(1, len(eyes_w))
                    src_y = sum(e[1] for e in eyes_w) / max(1, len(eyes_w))
                    target_ang = math.atan2(p.y - src_y, p.x - src_x)
                    diff = self._ang_diff(target_ang, pf["angle"])
                    trk = float(pf.get("track_speed", 0.25))
                    pf["angle"] += max(-trk * dt, min(trk * dt, diff))
                    angles = [pf["angle"] - 0.045, pf["angle"] + 0.045]
                else:
                    # laser_sweep — развёртка двух розовых лучей веером из обоих глаз lasers2!
                    k = min(1.0, (pf["t"] - pf["warn_dur"]) / (pf["dur"] - pf["warn_dur"]))
                    base_a = pf["angle"] + k * pf["sweep_span"]
                    angles = [base_a - 0.16, base_a + 0.16]
                pf["angles"] = angles
                # У быстрого веера (laser_sweep) контакт с игроком на дистанции >= 200 px длится
                # меньше 0.25 с — поэтому первый тик срабатывает сразу при касании, а дальше идёт
                # честный интервал 0.25 с без двойных срабатываний и мгновенного таяния щита.
                self._damage_player_with_beams(
                    eyes_w, angles, pf["half_w"], dps=52.0, dt=dt,
                    snd="laser_pink" if stem == "lasers2" else "laser_blue",
                    immediate_first=(pid == "laser_sweep"),
                )

        elif pid in ("crossfire", "split_fan", "zigzag_fan"):
            if pf["t"] >= pf["next_burst"] and pf["bursts_done"] < 3:
                wave = pf["bursts_done"]
                pf["bursts_done"] += 1
                pf["next_burst"] += 0.6
                if pid == "crossfire":
                    angles = [wave * 0.22 + math.tau * i / 8 for i in range(8)]
                else:
                    aim = math.atan2(p.y - (b.y - 58), p.x - b.x)
                    shift = (0.22 if wave % 2 else -0.22) if pid == "zigzag_fan" else 0.0
                    angles = [aim + shift + i * 0.16 for i in range(-4, 5) if abs(i) >= 2]
                for angle in angles:
                    self._spawn_enemy_proj("orb", b.x, b.y - 58,
                                           math.cos(angle) * 225, math.sin(angle) * 225,
                                           r=11.0, dmg=10.0, life=4.5)
                self.app.sounds.play_synth("laser_blue", volume=0.45, cooldown=0.1)

        elif pid == "shmup_fan":
            if pf["t"] >= pf["next_burst"] and pf["bursts_done"] < pf.get("bursts_max", 5):
                pf["bursts_done"] += 1
                pf["next_burst"] = pf["t"] + 0.44
                aim = math.atan2(p.y - b.y, p.x - b.x)
                count = 9 if pf["bursts_done"] % 2 == 1 else 13
                span = math.pi * 0.75 if count == 9 else math.pi * 1.1
                for i in range(count):
                    a = aim - span / 2.0 + span * i / max(1, count - 1)
                    self._spawn_enemy_proj("shmup", b.x, b.y - 62, math.cos(a) * 285, math.sin(a) * 285, r=12.0, dmg=11.0, life=4.6)
                self.app.sounds.play_synth("laser_blue", volume=0.45, cooldown=0.12)

        elif pid == "spiral_mana":
            if pf["t"] >= pf["next_orb"]:
                pf["next_orb"] = pf["t"] + 0.085
                pf["base_angle"] += 0.21
                arms = int(pf.get("arms", 2))
                for arm in range(arms):
                    a = pf["base_angle"] + arm * math.tau / arms
                    self._spawn_enemy_proj("orb", b.x, b.y - 58, math.cos(a) * 225, math.sin(a) * 225, r=13.0, dmg=12.0, life=5.0)
            # Медленное вращение Сергея на месте:
            self.boss_stem = "nerd"

        elif pid == "countdown_slams":
            # Три телеграфируемых удара, строго поочерёдно: 3 → 2 → 1.
            if pf["t"] >= pf["next_slam"] and pf["slams"] < 3:
                wave = int(pf["slams"])
                pf["slams"] += 1
                pf["next_slam"] = pf["t"] + 0.57
                angle = float(pf["base_angle"]) + wave * 2.15
                offset = pygame.Vector2(math.cos(angle), math.sin(angle)) * (35.0 if wave == 0 else 105.0)
                target = clamp_to_arena(p + offset, margin=112.0)
                self.hazards.append({
                    "kind": "countdown_slam", "x": target.x, "y": target.y,
                    "t": 0.0, "warn_dur": 0.48, "r": 92.0, "dmg": 18.0,
                    "count": 3 - wave, "exploded": False,
                })
                self.app.sounds.play_synth("warn_beep", volume=0.62, cooldown=0.1)

        elif pid == "rave_spiral":
            if pf["t"] >= pf["next_orb"] and pf["shots"] < 25:
                pf["next_orb"] = pf["t"] + 0.14
                pf["base_angle"] += 0.27
                shot = int(pf["shots"])
                pf["shots"] += 1
                palette = ((255, 80, 190), (70, 225, 255), (255, 218, 78))
                for arm in range(2):
                    angle = pf["base_angle"] + arm * math.pi
                    color = palette[(shot + arm * 2) % len(palette)]
                    self._spawn_enemy_proj(
                        "orb", b.x, b.y - 58,
                        math.cos(angle) * 238.0, math.sin(angle) * 238.0,
                        r=15.0, dmg=12.0, life=5.2, orb_color=color,
                    )
                if shot % 6 == 0:
                    self.fx.waves.append(_make_wave(b.x, b.y - 58, 112.0, 0.28, palette[shot % 3], 5))
                    self.camera.add_shake(1.2, 0.14)
                self.app.sounds.play_synth("laser_blue", volume=0.34, cooldown=0.16)
            self.boss_stem = "lasers3"

        elif pid == "charge_dash":
            if pf["t"] < pf["windup"]:
                pf["phase"] = "windup"
                # Целится в игрока, пока идёт разбег:
                d = pygame.Vector2(p.x - b.x, p.y - b.y)
                if d.length_squared() > 1:
                    pf["dir"] = d.normalize()
            else:
                if pf["phase"] != "dash":
                    pf["phase"] = "dash"
                    self.app.sounds.play_synth("sonic_boom", volume=0.85)
                self.boss_pos += pf["dir"] * (820.0 * dt)
                self.boss_pos = clamp_to_arena(self.boss_pos, margin=70.0)
                # Сбивает бочки/ящики на пути:
                self._damage_props_at(b.x, b.y, 55.0, 40.0)
                # Удар по игроку, если задел:
                # Хитбокс ровно по показанному коридору: центр игрока (p.y-28)
                # против центра босса (b.y-40) на сумму радиусов тел — не шире.
                if not pf["hit_done"] and math.hypot(p.x - b.x, (p.y - 28.0) - (b.y - 40.0)) <= BOSS_RADIUS + PLAYER_RADIUS:
                    if self.parry_timer > 0 or self.invuln_timer > 0:
                        pf["done_missed"] = True
                    else:
                        pf["hit_done"] = True
                        self._hurt_player_from_attack(25.0, source="charge_dash")
                # Закончил бросок: если НИ РАЗУ не попал — это промах ближнего удара!
                if (pf["t"] >= pf["dur"] - 0.05) and not pf["hit_done"] and not pf["done_missed"]:
                    pf["done_missed"] = True
                    self._boss_melee_missed(parried_by_parry=False)

        elif pid == "bullet_ring":
            if pf["t"] >= pf["next_ring"] and pf["rings_done"] < pf.get("rings_max", 4):
                pf["next_ring"] = pf["t"] + 0.52
                pf["rings_done"] += 1
                n = 20 if pf["rings_done"] % 2 == 0 else 26
                offset = pf["rings_done"] * 0.19
                for i in range(n):
                    a = offset + math.tau * i / n
                    self._spawn_enemy_proj("orb", b.x, b.y - 58, math.cos(a) * 235, math.sin(a) * 235, r=13.0, dmg=11.0, life=4.8, orb_color=(255, 105, 205))
                self.app.sounds.play_synth("shot_heart", volume=0.45, cooldown=0.1)

        elif pid == "flag_barrage":
            if pf["t"] >= pf["next_row"] and pf["rows_done"] < 3:
                pf["next_row"] = pf["t"] + 0.82
                pf["rows_done"] += 1
                dirv = pf["dir"]
                perp = pygame.Vector2(-dirv.y, dirv.x)
                # Стена флагов бьёт в сторону, противоположную взгляду Сергея на игрока? Пусть летит ОТ Сергея К игроку,
                # и строится линией перед Сергеем с широким безопасным разрывом из 3 ячеек:
                gap = self.rng.randrange(12)
                for k in range(14):
                    if gap <= k < gap + 3:
                        continue
                    start = b + dirv * 110.0 + perp * ((k - 6.5) * 52.0)
                    self._spawn_enemy_proj("flag", start.x, start.y - 45.0, dirv.x * 255.0, dirv.y * 255.0,
                                           r=16.0, dmg=12.0, life=5.2)
                self.app.sounds.play_synth("potion", volume=0.4, cooldown=0.1)

        elif pid == "selfie_flash":
            if not pf["flashed"] and pf["t"] >= pf["windup"]:
                pf["flashed"] = True
                self.app.sounds.play_synth("laser_blue", volume=0.9)
                self.app.sounds.play_meme("social-credit-music", volume=0.4, cooldown=2.0)
                self.fx.waves.append(_make_wave(b.x, b.y - 60, pf["radius"], 0.5, (180, 240, 255), 14))
                # Круг телеграфа центрирован в (boss.x, boss.y-50): меряем от
                # центра игрока (player.y-28), а не от его ног — без вертикальной асимметрии.
                if math.hypot(p.x - b.x, (p.y - 28.0) - (b.y - 50.0)) <= pf["radius"]:
                    if not self._hurt_player_from_attack(16.0, source="selfie_flash"):
                        # Если щитом отбил — всё равно лёгкий эффект:
                        pass
                    self.blind_flash = max(self.blind_flash, 0.85)
                self.emote_sys.emit(["amazed", "wink", "laughing"], b.x, b.y - 140, count=14, world_space=True)

        elif pid == "nerd_beam":
            origin_w = (b.x, b.y - 98.0)
            # Прицел в замахе и сам луч догоняют игрока одинаково медленно (0.34 рад/с, не зависит
            # от фазы босса): от линии можно уйти, боковой рывок, блинк и щит спасают.
            target_a = math.atan2(p.y - origin_w[1], p.x - origin_w[0])
            diff = self._ang_diff(target_a, pf["angle"])
            trk = float(pf.get("track_speed", 0.34))
            pf["angle"] += max(-trk * dt, min(trk * dt, diff))
            if pf["t"] >= pf.get("windup", 1.0):
                self._damage_player_with_beams([origin_w], [pf["angle"]], pf["half_w"], dps=34.0, dt=dt, snd="laser_blue")
            self.fx.sparks.append(_make_spark(b.x + math.cos(pf["angle"]) * 30, origin_w[1] + math.sin(pf["angle"]) * 30, 0, 0, 0.2, (205, 130, 255), 8))

        elif pid == "turn_right_wave":
            if not pf["triggered"] and pf["t"] >= pf["windup"]:
                pf["triggered"] = True
                self.app.sounds.play_synth("sonic_boom", volume=1.0)
                self.fx.shake(16, 0.4)
                # Полоса волны «ПОВЕРНИ НАПРАВО» справа от босса:
                c0 = b + pf["dir"] * 60.0
                c1 = b + pf["dir"] * pf["half_len"]
                d = point_segment_distance(p.x, p.y - 20, c0.x, c0.y, c1.x, c1.y)
                if d <= pf["half_w"]:
                    self._hurt_player_from_attack(26.0, source="turn_right_wave")
                    push_v = pygame.Vector2(pf["dir"].x, pf["dir"].y) * 120.0
                    self.player_pos += push_v
                    self.player_pos = clamp_to_arena(self.player_pos, margin=20.0)
                # Визуальная ударная волна летит вправо и излучает эмоции!
                for i in range(14):
                    u = i / 13.0
                    sx = c0.x + (c1.x - c0.x) * u + self.rng.uniform(-40, 40)
                    sy = c0.y + (c1.y - c0.y) * u + self.rng.uniform(-pf["half_w"], pf["half_w"])
                    self.fx.hit_burst(sx, sy, color=(160, 255, 170), count=4, speed=160)
                self.emote_sys.emit("shocked", b.x, b.y - 130, count=12, world_space=True)

        elif pid == "triple_charge":
            # Стадии по абсолютному времени: [0 левый глаз][1 правый глаз][2 оба веером].
            t = pf["t"]
            eyes_w = self.eye_world_positions("lasers3")
            if t < 0.55:
                stage, firing = 0, False
            elif t < 1.05:
                stage, firing = 0, True
            elif t < 1.60:
                stage, firing = 1, False
            elif t < 2.10:
                stage, firing = 1, True
            elif t < 2.70:
                stage, firing = 2, False
            else:
                stage, firing = 2, True
            # На старте каждой стадии фиксируем прицел по игроку; в огне — медленная наводка:
            if pf.get("stage") != stage:
                pf["stage"] = stage
                src = eyes_w[min(stage, 1)] if eyes_w else (b.x, b.y - 80)
                pf["angle"] = math.atan2(p.y - src[1], p.x - src[0])
                self.app.sounds.play_synth("warn_beep", volume=0.6, cooldown=0.2)
            if firing:
                # Наводка — от стреляющего глаза (стадия 2 — от середины между глазами):
                if stage == 0 and eyes_w:
                    src_t = eyes_w[0]
                elif stage == 1 and len(eyes_w) > 1:
                    src_t = eyes_w[1]
                elif len(eyes_w) > 1:
                    src_t = ((eyes_w[0][0] + eyes_w[1][0]) / 2.0, (eyes_w[0][1] + eyes_w[1][1]) / 2.0)
                else:
                    src_t = (b.x, b.y - 58)
                target_a = math.atan2(p.y - src_t[1], p.x - src_t[0])
                diff = self._ang_diff(target_a, pf["angle"])
                trk = float(pf.get("track_speed", 0.22))
                pf["angle"] += max(-trk * dt, min(trk * dt, diff))
            if stage == 0:
                pf["cur_eye_idx"] = [0]
                pf["angles"] = [pf["angle"]]
                origins = [eyes_w[0]]
            elif stage == 1:
                pf["cur_eye_idx"] = [1]
                pf["angles"] = [pf["angle"]]
                origins = [eyes_w[1]]
            else:
                pf["cur_eye_idx"] = [0, 1]
                pf["angles"] = [pf["angle"] - 0.62, pf["angle"] + 0.62]
                origins = list(eyes_w[:2])
            pf["phase"] = "fire" if firing else "warn"
            if firing:
                self._damage_player_with_beams(origins, list(pf["angles"]), pf.get("half_w", 15.0),
                                               dps=44.0, dt=dt, snd="laser_blue")

        elif pid == "neuro_orbs":
            if pf["t"] >= pf["next_orb"] and pf["spawned"] < pf.get("max_orbs", 8):
                pf["next_orb"] = pf["t"] + 0.28
                pf["spawned"] += 1
                aim = math.atan2(p.y - (b.y - 58), p.x - b.x) + self.rng.uniform(-0.35, 0.35)
                pr = self._spawn_enemy_proj("neuro", b.x, b.y - 58, math.cos(aim) * 205, math.sin(aim) * 205,
                                            r=13.0, dmg=12.0, life=3.4, orb_color=(190, 120, 255))
                pr["homing"] = float(pf.get("homing", 1.05))   # рад/с — подруливает, но убегаемо

        elif pid == "split_orbs":
            if pf["t"] >= pf["next_shot"] and pf["shots"] < pf.get("max_shots", 3):
                pf["next_shot"] = pf["t"] + 0.72
                pf["shots"] += 1
                aim = math.atan2(p.y - (b.y - 58), p.x - b.x)
                pr = self._spawn_enemy_proj("split_orb", b.x, b.y - 58, math.cos(aim) * 250, math.sin(aim) * 250,
                                            r=15.0, dmg=13.0, life=3.2, orb_color=(120, 255, 170))
                pr["split_at"] = 1.05
                pr["split_done"] = False

        elif pid == "famsul_corks":
            if pf["t"] >= pf["next_cork"] and pf["spawned"] < pf.get("max_corks", 5):
                pf["next_cork"] = pf["t"] + 0.52
                pf["spawned"] += 1
                origin = self.companion_pos if self.mode == MODE_FAMSUL else self.boss_pos
                aim = math.atan2(p.y - origin.y, p.x - origin.x) + (pf["spawned"] % 3 - 1) * 0.28
                pr = self._spawn_enemy_proj("cork", origin.x, origin.y - 62, math.cos(aim) * 320, math.sin(aim) * 320,
                                            r=14.0, dmg=13.0, life=9.0, from_famsul=(self.mode == MODE_FAMSUL))
                pr["bounces_left"] = 10   # отскоки от края круглой арены — по-честному до десяти!

        elif pid == "boss_landing":
            tgt = pf["target"]
            t = pf["t"]
            if t < 0.45:
                pf["phase"] = "takeoff"
                self._boss_z = 260.0 * (t / 0.45)
            elif t < 1.10 and not pf["landed"]:
                pf["phase"] = "air"
                u = (t - 0.45) / 0.65
                start = pf["start_pos"]
                self.boss_pos = pygame.Vector2(start.x + (tgt.x - start.x) * u, start.y + (tgt.y - start.y) * u)
                self._boss_z = 260.0 * math.sin(math.pi * u)
            elif not pf["landed"]:
                pf["landed"] = True
                pf["phase"] = "landed"
                self._boss_z = 0.0
                self.boss_pos = pygame.Vector2(tgt.x, tgt.y)
                self.app.sounds.play_synth("expl_frag", volume=0.95, cooldown=0.1)
                self.app.sounds.play_synth("sonic_boom", volume=0.8)
                self.fx.shake(15, 0.4)
                self.fx.explosion(tgt.x, tgt.y, "frag", scale=1.1)
                self.fx.waves.append(_make_wave(tgt.x, tgt.y - 20, pf["land_r"] + 60, 0.45, (255, 170, 90), 10))
                # Телеграф — земной ЭЛЛИПС (вертикальная полуось 0.58r): хит ровно
                # по нему, а не круг радиуса r, который бил выше/ниже нарисованного.
                _lr = pf["land_r"]
                if ((p.x - tgt.x) / _lr) ** 2 + ((p.y - tgt.y) / (_lr * 0.58)) ** 2 <= 1.0:
                    self._hurt_player_from_attack(24.0, source="boss_landing")
                self._damage_props_at(tgt.x, tgt.y, pf["land_r"] * 0.7, 45.0)
                # Ударная волна кольцом медленных орбов (с фазы 2 — плотнее):
                n_ring = 14 if self.boss_phase >= 2 else 10
                for i in range(n_ring):
                    a = math.tau * i / n_ring
                    self._spawn_enemy_proj("orb", tgt.x, tgt.y - 30, math.cos(a) * 195, math.sin(a) * 195,
                                           r=11.0, dmg=11.0, life=2.4)
            else:
                self._boss_z = 0.0

        elif pid == "phantom_clone":
            pf["stage_t"] = pf.get("stage_t", 0.0) + dt
            cp = pf["clone_pos"]
            if pf["stage"] == "warn":
                if pf["stage_t"] >= pf.get("warn_dur", 0.85):
                    pf["stage"] = "dash"
                    pf["stage_t"] = 0.0
                    pf["dashed"] = 0.0
                    pf["hit_done"] = False
                    self.app.sounds.play_synth("sonic_boom", volume=0.7)
                    self._spawn_boss_emotes(["evil"], count=4)
            elif pf["stage"] == "dash":
                step_d = 720.0 * dt
                cp = cp + pf["dir"] * step_d
                pf["clone_pos"] = clamp_to_arena(cp, margin=60.0)
                pf["dashed"] = pf.get("dashed", 0.0) + step_d
                # Порог — сумма радиусов тел и ровно ширина розового коридора (112):
                if not pf["hit_done"] and math.hypot(p.x - pf["clone_pos"].x, (p.y - 28.0) - (pf["clone_pos"].y - 40.0)) <= BOSS_RADIUS + PLAYER_RADIUS:
                    pf["hit_done"] = True
                    if self.parry_timer > 0:
                        # Фантом развеивается от парирования — как промах ближней атаки Сергея:
                        self.fx.hit_burst(pf["clone_pos"].x, pf["clone_pos"].y - 50, color=(255, 140, 255), count=16, speed=220)
                        self._boss_melee_missed(parried_by_parry=True)
                        pf["stage"] = "done"
                    else:
                        self._hurt_player_from_attack(22.0, source="phantom_clone")
                at_edge = (math.hypot(pf["clone_pos"].x, pf["clone_pos"].y) > ARENA_SAFE_RADIUS - 90.0)
                if pf["stage"] == "dash" and (pf["dashed"] >= 640.0 or at_edge):
                    pf["dashes_done"] = pf.get("dashes_done", 0) + 1
                    self.fx.hit_burst(pf["clone_pos"].x, pf["clone_pos"].y - 50, color=(255, 140, 255), count=12, speed=200)
                    if pf["dashes_done"] < pf.get("max_dashes", 1):
                        # Мутатор фаз 2+: второй таран — фантом переставляется за спину игрока.
                        new_cp = clamp_to_arena(pygame.Vector2(2 * p.x - b.x, 2 * p.y - b.y), margin=85.0)
                        nd = pygame.Vector2(p.x - new_cp.x, p.y - new_cp.y)
                        pf["clone_pos"] = new_cp
                        pf["dir"] = nd.normalize() if nd.length_squared() > 1 else pygame.Vector2(1, 0)
                        pf["stage"] = "warn"
                        pf["warn_dur"] = 0.55
                        pf["stage_t"] = 0.0
                    else:
                        pf["stage"] = "done"

        elif pid == "companion_intercept":
            if not pf["interpose_done"]:
                pf["interpose_done"] = True
                # Сергей ставит себя прямо между игроком и компаньонкой:
                vec = self.player_pos - self.companion_pos
                if vec.length_squared() < 1:
                    vec = pygame.Vector2(0, 1)
                vec.normalize_ip()
                self.boss_pos = clamp_to_arena(self.companion_pos + vec * 64.0, margin=75.0)
                self.app.cursor_ctrl.show_forbidden(0.55)
                self.fx.waves.append(_make_wave(self.boss_pos.x, self.boss_pos.y - 50, 130, 0.4, (110, 220, 255), 6))
                lines = PROTECT_LINES_ANYA if self.mode == MODE_ANYA else PROTECT_LINES_FAMSUL
                if isinstance(lines[0], tuple):
                    t, em = self.rng.choice(lines)
                else:
                    t, em = self.rng.choice(lines), ["VERYangry"]
                self.say("Сергей", t, em, life=3.8)
                self.emote_sys.emit(em, self.boss_pos.x, self.boss_pos.y - 135, count=12, world_space=True)
            if pf["t"] > 0.55 and not pf["did_ring"]:
                pf["did_ring"] = True
                # Защитное кольцо волн вокруг пары — не бьёт компаньонку, летит от Сергея:
                for i in range(16):
                    a = math.tau * i / 16.0
                    self._spawn_enemy_proj("orb", self.boss_pos.x, self.boss_pos.y - 58, math.cos(a) * 210, math.sin(a) * 210, r=12, dmg=10, life=3.5)

        elif pid == "famsul_heads":
            if pf["t"] >= pf["next_wave"] and pf["waves"] < 5:
                pf["next_wave"] = pf["t"] + 0.52
                pf["waves"] += 1
                origin = self.companion_pos if self.mode == MODE_FAMSUL else self.boss_pos
                aim = math.atan2(p.y - origin.y, p.x - origin.x) + (pf["waves"] % 2) * 0.16
                for i in range(7):
                    a = aim + (i - 3) * 0.18
                    self._spawn_enemy_proj("head", origin.x, origin.y - 70, math.cos(a) * 295, math.sin(a) * 295,
                                           r=21.0, dmg=13.0, life=4.5, from_famsul=True)
                self.app.sounds.play_synth("cork", volume=0.7, cooldown=0.2)

    def _damage_player_with_beams(self, origins_w: list, angles: list, half_w: float, dps: float, dt: float,
                                  snd: str = "laser_pink", *, immediate_first: bool = False) -> None:
        # «Сквозь лазеры»: пока идёт рывок, лучи вообще не наносят урона.
        if self.dash_timer > 0.0 and self._ability_params("dash").get("laser_immune"):
            return
        p = self.player_pos
        hit_any = False
        for i, (ox, oy) in enumerate(origins_w):
            ang = angles[i] if i < len(angles) else angles[-1]
            # Луч обрезаем по радиусу арены, чтобы конец луча был далеко за краем экрана:
            ex, ey = ox + math.cos(ang) * 2400.0, oy + math.sin(ang) * 2400.0
            d = point_segment_distance(p.x, p.y - 22.0, ox, oy, ex, ey)
            if d <= half_w + PLAYER_RADIUS * 0.7:
                hit_any = True
            # Лёгкие искры вдоль луча:
            if self.rng.random() < 0.35:
                u = self.rng.uniform(0.15, 1.0)
                sx = ox + (ex - ox) * u * 0.35
                sy = oy + (ey - oy) * u * 0.35
                self.fx.sparks.append(_make_spark(sx, sy, self.rng.uniform(-60, 60), self.rng.uniform(-80, -20), 0.35, (120, 210, 255) if snd == "laser_blue" else (255, 120, 235), 4))
        if hit_any:
            tick_dur = 0.25
            if immediate_first and (self.time - getattr(self, "_beam_last_hit_t", -99.0)) >= tick_dur:
                # Быстро проходящий луч (laser_sweep) обязан зацепить игрока сразу при касании,
                # но не чаще одного тика в 0.25 с, чтобы щит и HP таяли честным DPS.
                self._beam_last_hit_t = self.time
                self._beam_tick_t = 0.0
                self._hurt_player_from_attack(dps * tick_dur, source="laser_beam", tick_invuln=0.12)
                self.app.sounds.play_synth(snd, volume=0.65, cooldown=0.14)
                return
            # Честный DPS: урон накапливается и выдаётся тиком раз в 0.25 с (раньше луч бил
            # КАЖДЫЙ кадр на dps*0.28: HP держал гейт 0.35 с, а щит таял за 4 кадра без гейта!).
            self._beam_tick_t += dt
            while self._beam_tick_t >= tick_dur:
                self._beam_tick_t -= tick_dur
                self._beam_last_hit_t = self.time
                self._hurt_player_from_attack(dps * tick_dur, source="laser_beam", tick_invuln=0.12)
                self.app.sounds.play_synth(snd, volume=0.65, cooldown=0.14)
        else:
            self._beam_tick_t = 0.0

    def _boss_melee_missed(self, parried_by_parry: bool = False) -> None:
        """При промахе ближнего удара Сергея — звук `parry-ultrakill` (+20% шанс `deko-ono-ne-regaet`), голос «а что с хитбоксами» и статы!"""
        self.app.profile.add_stat("sergey_melee_misses", 1, save=False)
        self.app.profile.add_stat("parries_on_misses", 1, save=False)
        self.app.achievements.refresh(silent=False)
        # Главный мем ударов «parry-ultrakill» (по умолчанию уровень громкости из настроек мемов):
        self.app.sounds.play_meme("parry-ultrakill", volume=1.0, cooldown=0.55)
        # +20% шанс дополнительного `deko-ono-ne-regaet` («Оно не регает!»):
        if self.rng.random() < 0.20:
            self.app.sounds.play_meme("deko-ono-ne-regaet", volume=1.0, cooldown=1.2)
        # Промах ближней атакой: поверх мемов парирования — «а что с хитбоксами» Сергея.
        self._play_sergey_voice(VOICE_HITBOXES, cooldown=2.5)
        self.fx.shake(6, 0.2)
        if self.miss_banners_cd <= 0.0:
            self.miss_banners_cd = 7.0
            self.say("Сергей", self.rng.choice(SERGEY_MISS_BANNER), ["pissedoff", "mouth-zip"], life=3.2)
        self._spawn_boss_emotes(["pissedoff", "judging"], count=6)
        # Подставляем героя под ещё один шанс и не спамим сообщением в один кадр:
        if parried_by_parry:
            self.app.sounds.play_synth("parry_ping", volume=1.0)
        self.miss_banners_cd = max(0.1, self.miss_banners_cd)  # таймер обновим в основном апдейте ниже

    # ------------------------------------------------------------------
    # Авианалёт под гимн (`air_raid_hymn` и настоящие самолёты `kenney_pixel-shmup` `Ships/ship_*.png`)
    # ------------------------------------------------------------------
    def _start_air_raid(self) -> None:
        # Очищаем прошлые самолёты и запускаем 2 эскадрильи по 5 машин!
        self.planes.clear()
        self._air_raid_running = True
        self.app.sounds.start_air_raid_hymn()           # Гимн демократии авианалёта на CH_HYMN!
        self.app.sounds.play_meme("zvuk-orla", volume=0.75, cooldown=3.0)  # орлиный визг налёта!
        self.app.sounds.play_synth("warn_beep", volume=0.85)
        self.fx.notice("ВОЗДУШНЫЙ НАЛЁТ ПОД ГИМН!", (255, 225, 110), duration=2.8, sub="Самолёты kenney pixel-shmup идут на цель — уходи из полос с красной разметкой!")
        self.say("Сергей", "Вылетайте, мои крылатые! Под гимн обсыплем ботяру бомбами!", ["evil", "laughing"], life=4.5)

        p = self.player_pos
        base_ang = math.atan2(p.y - self.boss_pos.y, p.x - self.boss_pos.x) + self.rng.uniform(-0.5, 0.5)
        for wave_idx in range(3):
            # Самолёты летят перпендикулярными пролётами — три параллельных направления под углом к игроку:
            flight_ang = base_ang + (wave_idx - 1) * 1.05
            dx, dy = math.cos(flight_ang), math.sin(flight_ang)
            perp_x, perp_y = -dy, dx
            side_offset = (wave_idx - 1) * 230.0
            for f in range(5):
                lateral = (f - 2) * 95.0 + side_offset
                start_dist = -1350.0 - (f % 2) * 110.0
                sx = p.x + dx * start_dist + perp_x * lateral
                sy = p.y + dy * start_dist + perp_y * lateral
                sid_pool = [0, 1, 2, 3, 4, 5, 6, 7]  # проверенные красивые цветные самолёты из `Ships/`
                sid = sid_pool[(f + wave_idx * 3) % len(sid_pool)]
                self.planes.append({
                    "x": sx, "y": sy, "vx": dx * 690.0, "vy": dy * 690.0,
                    "angle": flight_ang, "sid": sid, "z": 225.0 + (f % 3) * 26.0,
                    "bomb_cd": 1.15 + f * 0.07, "bombs_left": 5, "born_t": self.battle_time,
                    "trail_t": 0.0, "active": True,
                })

    def _update_planes(self, dt: float) -> None:
        if self.state != "fight":
            # После смерти/победы самолёты не должны снова создавать бомбы.
            self.planes.clear()
            return
        if not self.planes:
            if self._air_raid_running:
                self._air_raid_running = False
                self.app.sounds.stop_air_raid_hymn()
            return
        keep = []
        for pl in self.planes:
            pl["x"] += pl["vx"] * dt
            pl["y"] += pl["vy"] * dt
            # Дымовой шлейф за самолётом:
            pl["trail_t"] -= dt
            if pl["trail_t"] <= 0.0:
                pl["trail_t"] = 0.05
                self.fx.sparks.append(_make_spark(pl["x"], pl["y"] - pl["z"] * 0.8, self.rng.uniform(-15, 15), self.rng.uniform(-15, 15), 0.55, (230, 236, 245), 5))
            # Сброс бомб, когда пролетает над зоной боя (проверяем, что летит над поляной, а не в пустоте):
            if pl["bombs_left"] > 0 and self._dist_to_arena_edge(pygame.Vector2(pl["x"], pl["y"])) > 140.0:
                pl["bomb_cd"] -= dt
                if pl["bomb_cd"] <= 0.0:
                    pl["bomb_cd"] = 0.34
                    pl["bombs_left"] -= 1
                    self.hazards.append({
                        "kind": "plane_bomb", "x": pl["x"], "y": pl["y"], "z": pl["z"],
                        "vx": pl["vx"] * 0.38, "vy": pl["vy"] * 0.38, "vz": 0.0,
                        "g": 560.0, "r": 78.0, "dmg": 21.0, "exp_kind": "frag",
                    })
                    self.app.sounds.play_synth("bomb_tick", volume=0.45, cooldown=0.1)
            # Если самолёт улетел за пределы мира — удаляем его:
            if pl["x"] * pl["x"] + pl["y"] * pl["y"] < (ARENA_RADIUS + 1450) ** 2 and self.battle_time - pl["born_t"] < 11.0:
                keep.append(pl)
        self.planes = keep
        if not self.planes and self._air_raid_running:
            self._air_raid_running = False
            self.app.sounds.stop_air_raid_hymn()

    # ------------------------------------------------------------------
    # Снаряды (включая отражённые `reflected=True` и вращающиеся головы Фам Суль)
    # ------------------------------------------------------------------
    def _spawn_enemy_proj(self, kind: str, x: float, y: float, vx: float, vy: float, r: float = 12.0, dmg: float = 12.0, life: float = 4.0, from_famsul: bool = False, orb_color=None) -> dict:
        spd_mult = self._proj_speed_mult()
        p = {
            "kind": kind, "from_player": False, "reflected": False,
            "x": float(x), "y": float(y), "vx": vx * spd_mult, "vy": vy * spd_mult,
            "r": float(r), "dmg": float(dmg), "life": float(life) * 1.5, "spin": 0.0,
            "from_famsul": bool(from_famsul), "orb_color": orb_color, "age": 0.0,
        }
        self.projectiles.append(p)
        return p

    def _aim_cork_near_player(self, pr: dict, nx: float, ny: float) -> None:
        """Рикошет пробки летит не куда попало, а рядом с игроком: видно, откуда уворачиваться,
        а если не заметил — прилетит. (`nx`, `ny`) — внешняя нормаль края арены в точке удара."""
        to_x = self.player_pos.x - pr["x"]
        to_y = self.player_pos.y - 28.0 - pr["y"]
        dist = math.hypot(to_x, to_y)
        if dist < CORK_AIM_MIN_DIST:
            return
        miss = self.rng.uniform(-1.0, 1.0) * (pr["r"] + PLAYER_RADIUS) * CORK_AIM_SPREAD
        want = math.atan2(to_y + to_x / dist * miss, to_x - to_y / dist * miss)
        speed = math.hypot(pr["vx"], pr["vy"])
        angle = math.atan2(pr["vy"], pr["vx"])
        angle += max(-CORK_MAX_TURN, min(CORK_MAX_TURN, self._ang_diff(want, angle)))
        vx, vy = math.cos(angle) * speed, math.sin(angle) * speed
        outward = vx * nx + vy * ny
        if outward > 0:   # игрок у самого края: не даём пробке уйти обратно в стену
            vx, vy = vx - 2 * outward * nx, vy - 2 * outward * ny
        pr["vx"], pr["vy"] = vx, vy

    def _update_projectiles(self, dt: float) -> None:
        """Координаты снаряда (`x`, `y`) — это точка, в которой его рисуют.
        Тела персонажей для попаданий центрируем на тех же уровнях высоты:
          игрок `y - 28`, Сергей `y - 72`, компаньонка `y - 60`."""
        keep = []
        spawned: list[dict] = []   # дети разделяющихся орбов — долетают после пересборки списка
        vortices = [(hz["x"], hz["y"], hz.get("r", 190.0)) for hz in self.hazards
                    if hz.get("kind") == "vortex" and hz.get("t", 0.0) >= hz.get("warn_dur", 1.0)]
        for pr in list(self.projectiles):
            # Смерть или победа могли очистить поле внутри предыдущего снаряда.
            # Не продолжаем симуляцию и не восстанавливаем старые списки после `_enter_*`.
            if self.state != "fight":
                self.projectiles.clear()
                return
            # «Секундная пауза»: вражеские снаряды движутся в 4 раза медленнее.
            _proj_dt = (dt * float(self._ability_params("time_stop").get("slow", 0.25))
                        if (not pr.get("from_player") and self._time_stop_timer > 0.0) else dt)
            if not pr.get("from_player"):
                pr["age"] = pr.get("age", 0.0) + max(0.0, _proj_dt)
                # Нейро-орбы: скорость подруливает к игроку с капом поворота (убегаемо рывком):
                if pr.get("homing") and pr["age"] > 0.25:
                    spd = math.hypot(pr["vx"], pr["vy"]) or 1.0
                    cur_a = math.atan2(pr["vy"], pr["vx"])
                    want_a = math.atan2((self.player_pos.y - 28.0) - pr["y"], self.player_pos.x - pr["x"])
                    diff = self._ang_diff(want_a, cur_a)
                    turn = float(pr["homing"]) * _proj_dt
                    cur_a += max(-turn, min(turn, diff))
                    pr["vx"], pr["vy"] = math.cos(cur_a) * spd, math.sin(cur_a) * spd
                # Вихрь «67» тянет вражеские снаряды внутрь:
                if vortices:
                    for (vx_, vy_, vr_) in vortices:
                        dx_, dy_ = vx_ - pr["x"], vy_ - pr["y"]
                        dd = math.hypot(dx_, dy_)
                        if 1.0 < dd < vr_ + 190.0:
                            pull = 520.0 * _proj_dt * (1.0 - dd / (vr_ + 190.0))
                            pr["vx"] += dx_ / dd * pull
                            pr["vy"] += dy_ / dd * pull
                            break
                # Разделяшки: на полпути большой орб делится веером из трёх мелких:
                if pr.get("kind") == "split_orb" and not pr.get("split_done") and pr["age"] >= pr.get("split_at", 1.05):
                    pr["split_done"] = True
                    base_a = math.atan2(pr["vy"], pr["vx"])
                    # `_spawn_enemy_proj` снова умножит на скорость сложности — делим обратно.
                    spd = (math.hypot(pr["vx"], pr["vy"]) or 250.0) / max(0.01, self._proj_speed_mult())
                    for off in (-0.38, 0.0, 0.38):
                        ca = base_a + off
                        child = self._spawn_enemy_proj("orb", pr["x"], pr["y"], math.cos(ca) * spd, math.sin(ca) * spd,
                                                       r=10.0, dmg=10.0, life=2.2, orb_color=pr.get("orb_color"))
                        spawned.append(child)
                    continue
            pr["life"] -= _proj_dt
            if pr["life"] <= 0:
                continue
            pr["x"] += pr["vx"] * _proj_dt
            pr["y"] += pr["vy"] * _proj_dt
            # Гигантские пробки крутятся величаво-медленно, обычные — шустро:
            pr["spin"] = pr.get("spin", 0.0) + (150.0 if pr.get("giant") else 420.0) * _proj_dt
            # Пробки Пандемониума: рикошет от круглого края арены (до 10 раз — честно считаем!):
            if pr.get("kind") == "cork" and not pr.get("from_player") and pr.get("bounces_left", 0) > 0:
                d_c = math.hypot(pr["x"], pr["y"])
                lim_c = ARENA_SAFE_RADIUS - pr.get("r", 12.0)
                if d_c > lim_c and d_c > 1e-6:
                    nx_, ny_ = pr["x"] / d_c, pr["y"] / d_c
                    pr["x"], pr["y"] = nx_ * lim_c, ny_ * lim_c
                    vn = pr["vx"] * nx_ + pr["vy"] * ny_
                    if vn > 0:
                        pr["vx"] -= 2 * vn * nx_
                        pr["vy"] -= 2 * vn * ny_
                    pr["bounces_left"] -= 1
                    self._aim_cork_near_player(pr, nx_, ny_)
                    if pr.get("giant"):
                        self.fx.hit_burst(pr["x"], pr["y"], color=(246, 210, 130), count=18, speed=240)
                        self.app.sounds.play_synth("cork", volume=0.85, cooldown=0.08)
                        self.camera.add_shake(2.5)
                    else:
                        self.fx.hit_burst(pr["x"], pr["y"], color=(232, 196, 130), count=5, speed=130)
                        self.app.sounds.play_synth("cork", volume=0.5, cooldown=0.08)
            px, py = pr["x"], pr["y"]

            if math.hypot(px, py) > ARENA_RADIUS + 900:
                continue

            # Попадание игроковского (НЕотражённого!) снаряда в компаньонку:
            # компаньонка получает 0 урона, Сергей мгновенно перехватывает выстрел!
            if pr.get("from_player") and not pr.get("reflected"):
                # Компаньонка на земле — проверяем близость снаряда к её силуэту на арене.
                # Снаряды игрока летят из `player_pos.y - 26` к `mouse_world` — сравниваем напрямую с телом на `comp.y - 50` или землёй `comp.y`:
                d_ground = math.hypot(px - self.companion_pos.x, py - self.companion_pos.y)
                d_body = math.hypot(px - self.companion_pos.x, py - (self.companion_pos.y - 55.0))
                if min(d_ground, d_body) <= pr["r"] + 32.0:
                    self.try_hit_companion(source="projectile", damage=max(18.0, pr.get("dmg", 18.0)))
                    continue

            # Вражеские снаряды идут в димаса:
            if not pr.get("from_player"):
                d_player = math.hypot(px - self.player_pos.x, py - (self.player_pos.y - 28.0))
                # И по земле у ног (для летящих у ног флагов):
                d_legs = math.hypot(px - self.player_pos.x, py - self.player_pos.y)
                if self.parry_timer > 0 and self._parry_reflections_left > 0 and self._can_reflect(pr) and min(d_player, d_legs) <= pr["r"] + 68.0:
                    if self._reflect_projectile(pr, speed_mul=1.9, bonus_dmg=30.0):
                        self._parry_reflections_left -= 1
                        self.parry_count += 1
                        self.app.sounds.play_synth("parry_ping", volume=1.0)
                        keep.append(pr)
                        continue
                if min(d_player, d_legs) <= pr["r"] + PLAYER_RADIUS:
                    # «Щит-колючка»: снаряд, задевший живой щит, отлетает в Сергея
                    # с уроном отражения, поделённым на 3 (округление вниз).
                    if self._try_thorn_reflect(pr):
                        keep.append(pr)
                        continue
                    hp_before = self.player_hp
                    self._hurt_player_from_attack(pr.get("dmg", 12.0), source=pr.get("kind", "bullet"))
                    if self.player_hp < hp_before:
                        continue
                    # Если игрок в неуязвимости — снаряд всё равно улетает (проходит сквозь рывок)!

            # Снаряды игрока (свои или отражённые `reflected=True` парированием/дугой!) по Сергею:
            if pr.get("from_player"):
                d_boss = math.hypot(px - self.boss_pos.x, py - (self.boss_pos.y - 72.0))
                d_boss_legs = math.hypot(px - self.boss_pos.x, py - self.boss_pos.y)
                if min(d_boss, d_boss_legs) <= pr["r"] + BOSS_RADIUS:
                    self.damage_boss(pr.get("dmg", 18.0), reflected=bool(pr.get("reflected")), source="projectile")
                    self.app.sounds.play_synth("hit_mana", volume=0.75, cooldown=0.05)
                    self.fx.hit_burst(px, py, color=(120, 230, 255) if not pr.get("reflected") else (255, 220, 110), count=8, speed=150)
                    continue

            # Снаряды игрока бьют деревянные ящики и бочки:
            if pr.get("from_player"):
                hit_prop = False
                for prop in self.arena.props:
                    if not prop.alive or prop.kind not in ("crate", "barrel"):
                        continue
                    if math.hypot(px - prop.x, py - prop.y) <= pr["r"] + prop.radius + 10.0:
                        self._damage_prop(prop, pr.get("dmg", 18.0))
                        hit_prop = True
                        break
                if hit_prop:
                    continue

            keep.append(pr)
        if self.state != "fight":
            # `_enter_death`/`_enter_victory` уже очистили поле; не вернём в него
            # снаряды, включая дочерние снаряды разделяющихся орбов.
            self.projectiles.clear()
            return
        self.projectiles = keep + spawned

    # ------------------------------------------------------------------
    # Наземные опасности: лужи лимона, бургеры, бомбы, кассеты, фосфор, TNT, ракеты, помидоры, огонь
    # ------------------------------------------------------------------
    def _pull_into_vortex(self, hz: dict, dt: float) -> None:
        """Тяга воронки «67». Сам рывок проходит сквозь неё, шаг — нет."""
        if self.dash_timer > 0:
            return
        dx, dy = hz["x"] - self.player_pos.x, hz["y"] - self.player_pos.y
        dist = math.hypot(dx, dy)
        r = float(hz["r"])
        if dist <= r:
            speed = VORTEX_PULL_EDGE + (VORTEX_PULL_CORE - VORTEX_PULL_EDGE) * (1.0 - dist / r)
        else:
            speed = VORTEX_OUTER_PULL * max(0.0, 1.0 - (dist - r) / VORTEX_OUTER)
        step = min(speed * min(1.0, hz["t"] / VORTEX_PULL_RAMP) * dt, dist - 20.0)
        if step > 0:
            self.player_pos.x += dx / dist * step
            self.player_pos.y += dy / dist * step

    def _player_in_ground_ellipse(self, cx: float, cy: float, radius: float, ry_factor: float, extra: float = 0.0) -> bool:
        """Игрок внутри НАРИСОВАННОГО земного эллипса опасности (ноги игрока).

        Телеграфы наземных зон рисуются сплющенными эллипсами (полуось Y = ry_factor*r),
        поэтому и хит должен быть эллипсом, а не кругом: раньше круг радиуса r
        бил ВЫШЕ и НИЖЕ красной зоны — ощущалось как «бьёт шире, чем показано».
        `extra` расширяет обе полуоси (например, на радиус игрока).
        """
        rx = max(1.0, float(radius) + float(extra))
        ry = max(1.0, float(radius) * float(ry_factor) + float(extra))
        dx = (self.player_pos.x - float(cx)) / rx
        dy = (self.player_pos.y - float(cy)) / ry
        return dx * dx + dy * dy <= 1.0

    def _update_hazards(self, dt: float) -> None:
        new_spawned: list[dict] = []
        keep: list[dict] = []
        in_lemon_this_frame = False
        self.miss_banners_cd = max(0.0, self.miss_banners_cd - dt)

        for hz in list(self.hazards):
            # Смерть внутри предыдущей опасности уже очистила поле.
            # Не обрабатываем оставшиеся объекты и не создаём новые после `_enter_death`.
            if self.state != "fight":
                self.hazards.clear()
                return
            k = hz["kind"]
            if k == "gas":
                hz["t"] += dt
                if hz["t"] >= hz["warn_dur"] + hz["dur"]:
                    continue
                if hz["t"] >= hz["warn_dur"]:
                    if not hz["sound_played"]:
                        hz["sound_played"] = True
                        self.app.sounds.play_meme(self.rng.choice(("bark-fart_XRsy1HE", "perdezh-dlia-prankov-memnyi", "perdezh_YQ5l54B", "wet-fart_1")), volume=0.8, cooldown=0.2)
                    if self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.5, PLAYER_RADIUS):
                        hz["tick"] += dt
                        if hz["tick"] >= 0.7:
                            hz["tick"] = 0.0
                            self._hurt_player_from_attack(5.0, source="gas")
                keep.append(hz)

            elif k == "lightning":
                hz["t"] += dt
                if not hz["struck"] and hz["t"] >= hz["warn_dur"]:
                    hz["struck"] = True
                    self.fx.hit_burst(hz["x"], hz["y"] - 8, color=(170, 225, 255), count=10, speed=210)
                    self.app.sounds.play_synth("expl_pop", volume=0.55, cooldown=0.1)
                    if self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.62):
                        self._hurt_player_from_attack(hz["dmg"], source="electric_chair")
                    self._damage_props_at(hz["x"], hz["y"], hz["r"] * 0.6, 20.0)
                if hz["t"] < hz["warn_dur"] + CHAIR_BOLT_LIFE:
                    keep.append(hz)

            elif k == "snow":
                hz["t"] += dt
                if hz["phase"] == "mark":
                    # Подготовку сорвали (стан, парирование) — залпа не будет, метки исчезают.
                    if self._attack("summer_snow") is not None:
                        keep.append(hz)
                elif hz["phase"] == "fly":
                    if hz["t"] >= SNOW_FLIGHT:
                        hz.update(phase="snow", t=0.0)
                        self.fx.hit_burst(hz["x"], hz["y"] - 8, color=(238, 248, 255), count=8, speed=150)
                        self.app.sounds.play_synth("puddle_splat", volume=0.7, cooldown=0.06)
                    keep.append(hz)
                elif hz["t"] < SNOW_DURATION:
                    keep.append(hz)

            elif k == "lemon":
                hz["t"] += dt
                if hz["t"] < 0:
                    keep.append(hz)
                elif hz["t"] < hz["dur"]:
                    if self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.62):
                        in_lemon_this_frame = True
                        hz["tick_dmg_t"] = hz.get("tick_dmg_t", 0.0) + dt
                        if hz["tick_dmg_t"] >= 0.55:
                            hz["tick_dmg_t"] = 0.0
                            self._hurt_player_from_attack(3.0, source="lemon")
                            self.app.sounds.play_synth("hurt", volume=0.35, cooldown=0.2)
                    keep.append(hz)

            elif k == "lemonade":
                # Лимонадный потоп: предупреждение 0.9с (т<warn — только телеграф),
                # дальше лужа забирает НЕ здоровье, а ТРЕЗВОСТЬ (растёт опьянение):
                hz["t"] += dt
                if hz["t"] < 0:
                    keep.append(hz)
                elif hz["t"] < hz["warn_dur"] + hz["dur"]:
                    if hz["t"] >= hz["warn_dur"] and \
                            self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.62):
                        hz["tick_t"] = hz.get("tick_t", 0.0) + dt
                        if hz["tick_t"] >= 0.8:
                            hz["tick_t"] = 0.0
                            self.player_drunk = min(100.0, float(getattr(self, "player_drunk", 0.0)) + 5.0)
                            self.fx.damage_text(self.player_pos.x, self.player_pos.y - 52,
                                                "−трезвость!", (255, 214, 80), crit=False)
                            self.app.sounds.play_synth("hurt", volume=0.25, cooldown=0.4)
                    keep.append(hz)

            elif k == "countdown_slam":
                # Удары по обратному отсчёту: круг заранее виден, после 0.48с — взрыв волной.
                hz["t"] += dt
                if not hz.get("exploded") and hz["t"] >= hz["warn_dur"]:
                    hz["exploded"] = True
                    self.fx.hit_burst(hz["x"], hz["y"] - 14, color=(255, 206, 74), count=24, speed=230)
                    self.fx.waves.append(_make_wave(hz["x"], hz["y"], hz["r"] * 1.65,
                                                    0.32, (255, 190, 72), 8))
                    self.camera.add_shake(3.2, 0.18)
                    self.app.sounds.play_synth("sonic_boom", volume=0.68, cooldown=0.12)
                    if self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.62, PLAYER_RADIUS):
                        self._hurt_player_from_attack(hz["dmg"], source="countdown_slams")
                if hz["t"] < hz["warn_dur"] + 0.22:
                    keep.append(hz)

            elif k == "anya_zone_control":
                # Параллельные неоновые барьеры: один телеграф на весь рисунок, попадание — максимум одно.
                hz["t"] += dt
                if hz["t"] < 0.0:
                    keep.append(hz)
                else:
                    if not hz.get("activated") and hz["t"] >= hz["warn_dur"]:
                        hz["activated"] = True
                        self.app.sounds.play_synth("laser_blue", volume=0.72, cooldown=0.12)
                        for start, end in self._anya_zone_segments(hz):
                            mid = (start + end) * 0.5
                            self.fx.hit_burst(mid.x, mid.y, color=(255, 92, 172), count=8, speed=135)
                    if hz["t"] >= hz["warn_dur"] and not hz.get("hit"):
                        player_y = self.player_pos.y - 28.0
                        for start, end in self._anya_zone_segments(hz):
                            if point_segment_distance(self.player_pos.x, player_y, start.x, start.y,
                                                      end.x, end.y) <= hz["width"] * 0.5 + PLAYER_RADIUS:
                                hz["hit"] = True
                                self.camera.add_shake(2.2, 0.14)
                                self._hurt_player_from_attack(hz["dmg"], source="anya_zone_control")
                                break
                    if hz["t"] < hz["warn_dur"] + hz["active_dur"]:
                        keep.append(hz)

            elif k == "tomato_stain":
                hz["t"] += dt
                if hz["t"] < hz["dur"]:
                    keep.append(hz)

            elif k == "tomato_drop":
                hz["t"] += dt
                if hz["t"] >= hz["dur"]:
                    if not hz.get("exploded"):
                        hz["exploded"] = True
                        self.app.sounds.play_synth("puddle_splat", volume=0.85, cooldown=0.06)
                        self.fx.hit_burst(hz["x"], hz["y"] - 10, color=(232, 52, 54), count=12, speed=170)
                        new_spawned.append({"kind": "tomato_stain", "x": hz["x"], "y": hz["y"], "t": 0.0, "dur": 10.0, "r": hz["r"] * 0.68})
                        if self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.58):
                            self._hurt_player_from_attack(hz["dmg"], source="anya_tomatoes")
                else:
                    keep.append(hz)

            elif k == "burger":
                hz["t"] += dt
                if hz["t"] < 0:
                    keep.append(hz)
                elif hz["t"] < hz["fall_dur"]:
                    keep.append(hz)
                elif not hz.get("exploded"):
                    hz["exploded"] = True
                    self.fx.hit_burst(hz["x"], hz["y"] - 10, color=(236, 176, 88), count=12, speed=190)
                    self.app.sounds.play_synth("puddle_splat", volume=0.8, cooldown=0.08)
                    d = math.hypot(self.player_pos.x - hz["x"], self.player_pos.y - hz["y"])
                    if self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.56):
                        self._hurt_player_from_attack(hz["dmg"], source="burgers_rain")
                    elif d <= 260.0:
                        self.app.profile.add_stat("burgers_dodged", 1, save=False)

            elif k in ("bomb", "plane_bomb"):
                hz["vz"] = hz.get("vz", 0.0) - hz.get("g", 430.0) * dt
                hz["z"] = hz.get("z", 500.0) + hz["vz"] * dt
                hz["x"] += hz.get("vx", 0.0) * dt
                hz["y"] += hz.get("vy", 0.0) * dt
                if hz["z"] <= 0.0:
                    exp_kind = hz.get("exp_kind", "frag")
                    snd_key = {"frag": "expl_frag", "cluster": "expl_cluster", "tnt": "expl_tnt", "phosphor": "expl_phosphor"}.get(exp_kind, "expl_frag")
                    self.fx.explosion(hz["x"], hz["y"], exp_kind, scale=0.95 if exp_kind != "cluster" else 1.05)
                    self.app.sounds.play_synth(snd_key, volume=0.88, cooldown=0.05)
                    if self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.55):
                        self._hurt_player_from_attack(hz.get("dmg", 20.0), source="bomb")
                    self._damage_props_at(hz["x"], hz["y"], hz["r"] * 0.8, 35.0)
                    if hz.get("cluster") and not hz.get("is_sub"):
                        for j in range(6):
                            a = math.tau * j / 6.0 + self.rng.uniform(-0.2, 0.2)
                            bx = hz["x"] + math.cos(a) * 135.0
                            by = hz["y"] + math.sin(a) * 135.0
                            new_spawned.append({
                                "kind": "bomb", "x": bx, "y": by, "z": 150.0, "vz": 30.0,
                                "g": 520.0, "r": 48.0, "dmg": 14.0, "exp_kind": "cluster", "is_sub": True, "cluster": False,
                            })
                else:
                    keep.append(hz)

            elif k == "phosphor_bomb":
                hz["t"] += dt
                if not hz.get("exploded") and hz["t"] >= hz["warn_dur"]:
                    hz["exploded"] = True
                    self.fx.explosion(hz["x"], hz["y"], "phosphor", scale=1.15)
                    self.app.sounds.play_synth("expl_phosphor", volume=0.9, cooldown=0.06)
                    new_spawned.append({"kind": "fire", "x": hz["x"], "y": hz["y"], "t": 0.0, "dur": 8.0, "r": 52.0, "tick": 0.0})
                else:
                    keep.append(hz)

            elif k == "fire":
                hz["t"] += dt
                if hz["t"] >= hz["dur"]:
                    continue
                if self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.55):
                    hz["tick"] += dt
                    if hz["tick"] >= 0.6:
                        hz["tick"] = 0.0
                        self._hurt_player_from_attack(5.5, source="fire")
                keep.append(hz)

            elif k == "tnt":
                hz["t"] += dt
                if not hz.get("exploded") and hz["t"] >= hz["fuse"]:
                    hz["exploded"] = True
                    self.fx.explosion(hz["x"], hz["y"], "tnt", scale=1.1)
                    self.app.sounds.play_synth("expl_tnt", volume=0.92, cooldown=0.05)
                    if math.hypot(self.player_pos.x - hz["x"], self.player_pos.y - hz["y"]) <= hz["r"]:
                        self._hurt_player_from_attack(hz.get("dmg", 22.0), source="tnt")
                    self._damage_props_at(hz["x"], hz["y"], hz["r"], 50.0)
                else:
                    keep.append(hz)

            elif k == "telegram_card":
                hz["t"] += dt
                if hz["t"] < hz["fall_dur"]:
                    keep.append(hz)
                elif not hz.get("exploded"):
                    hz["exploded"] = True
                    self.app.sounds.play_synth("puddle_splat", volume=0.85, cooldown=0.06)
                    self.fx.hit_burst(hz["x"], hz["y"] - 12, color=(120, 200, 255), count=12, speed=180)
                    # Зона — НАРИСОВАННЫЙ повёрнутый прямоугольник карточки: переводим
                    # позицию игрока в локальные оси карты (hh на экране сжат 0.62),
                    # а не бьём полным невращающимся прямоугольником выше рисунка.
                    _dx = self.player_pos.x - hz["x"]
                    _dy = self.player_pos.y - hz["y"]
                    _rot = float(hz.get("rot", 0.0))
                    _lx = _dx * math.cos(_rot) + _dy * math.sin(_rot)
                    _ly = -_dx * math.sin(_rot) + _dy * math.cos(_rot)
                    if abs(_lx) <= hz["hw"] + PLAYER_RADIUS * 0.6 and \
                            abs(_ly) <= hz["hh"] * 0.62 + PLAYER_RADIUS * 0.6:
                        self._hurt_player_from_attack(hz.get("dmg", 19.0), source="telegram_cards")

            elif k == "vortex":
                hz["t"] += dt
                if hz["t"] < hz["warn_dur"] + hz["dur"]:
                    self._pull_into_vortex(hz, dt)
                    if hz["t"] >= hz["warn_dur"] and self.rng.random() < dt * 24.0:
                        a_s = self.rng.uniform(0, math.tau)
                        rr_s = self.rng.uniform(30.0, hz["r"])
                        self.fx.sparks.append(_make_spark(hz["x"] + math.cos(a_s) * rr_s, hz["y"] - 20 + math.sin(a_s) * rr_s,
                                                          -math.sin(a_s) * 120, -40, 0.4, (190, 130, 255), 4))
                    keep.append(hz)
                elif not hz.get("exploded"):
                    hz["exploded"] = True
                    self.app.sounds.play_synth("expl_tnt", volume=0.9, cooldown=0.08)
                    self.fx.explosion(hz["x"], hz["y"], "phosphor", scale=0.9)
                    inside = math.hypot(self.player_pos.x - hz["x"], self.player_pos.y - hz["y"]) <= hz["r"]
                    # Рывок сквозь взрыв тут не спасает — только выбраться за круг. Два вихря
                    # фазы 3 взрываются разом, и на их пересечении это всё равно один удар.
                    if inside and self.time - self._vortex_blast_t > 0.2:
                        self._vortex_blast_t = self.time
                        self._hurt_player_from_attack(hz.get("dmg", 20.0), source="vortex_67", pierce_dodge=True)
                    self._damage_props_at(hz["x"], hz["y"], hz["r"] * 0.7, 40.0)

            elif k == "rocket":
                hz["t"] += dt
                if hz["t"] >= hz["delay"] and not hz.get("falling"):
                    hz["falling"] = True
                    hz["fall_t"] = 0.0
                    hz["z"] = 640.0
                    self.app.sounds.play_synth("dash", volume=0.55, cooldown=0.12)
                if hz.get("falling"):
                    hz["fall_t"] += dt
                    hz["z"] = max(0.0, 640.0 - hz["fall_t"] * 880.0)
                    if hz["z"] <= 0.0 and not hz.get("exploded"):
                        hz["exploded"] = True
                        self.fx.explosion(hz["x"], hz["y"], "tnt", scale=1.2)
                        self.app.sounds.play_synth("expl_tnt", volume=0.95, cooldown=0.06)
                        if self._player_in_ground_ellipse(hz["x"], hz["y"], hz["r"], 0.6):
                            self._hurt_player_from_attack(hz.get("dmg", 24.0), source="rocket")
                        self._damage_props_at(hz["x"], hz["y"], hz["r"], 40.0)
                if not hz.get("exploded"):
                    keep.append(hz)

        # Снег: урон общий на все сугробы сразу, чтобы пересечение двух не удваивало его.
        # Базовый множитель атак не применяем: 5 HP/с — итоговая цифра до сложности.
        if self.state == "fight" and self.invuln_timer <= 0 and self.parry_timer <= 0 and self._player_in_snow():
            self._snow_tick_t += dt
            if self._snow_tick_t >= 1.0:
                self._snow_tick_t -= 1.0
                self._hurt_player(SNOW_DPS, source="summer_snow", tick_invuln=0.0)

        if self.state != "fight":
            # Не вернём в поле опасности, очищенные при смерти или победе,
            # а также потомков бомб и томатных дропов, созданных в этом кадре.
            self.hazards.clear()
            return

        # Накопительный счётчик секунд в лимонных лужах для секретной ачивки «Кислая любовь» (20 сек):
        if in_lemon_this_frame:
            st_val = float(self.app.profile.data["stats"].get("lemon_seconds", 0)) + dt
            self.app.profile.data["stats"]["lemon_seconds"] = st_val
            self.app.achievements.give_progress("secret_lemon", min(20.0, st_val))

        self.hazards = keep + new_spawned

    # ------------------------------------------------------------------
    # Урон Сергею и победа
    # ------------------------------------------------------------------
    def damage_boss(self, amount: float, reflected: bool = False, source: str = "player", crit: bool = False,
                    is_intercept: bool = False, quiet: bool = False) -> float:
        """Урон Сергею. `quiet` — без цифры, звука и эмоций: для урона, размазанного по кадрам."""
        if amount <= 0 or self.state not in ("fight", "retry"):
            return 0.0
        _ls = getattr(self, "_loadout_stats", None) or {}
        dmg = max(0.0, float(amount)) * float(getattr(self, "cheat_boss_dmg_mult", 1.0))
        if source in ("player", "projectile", "intercept"):
            dmg *= float(getattr(self, "cheat_player_dmg_mult", 1.0))
            # «Острое мана-лезвие»/«Проклятие босса» из гардероба.
            dmg *= float(_ls.get("boss_dmg_mult", 1.0))
        # «Нетрезвый расчёт»: при трезвости < 75% урон по боссу +20%.
        if self.sobriety < float(_ls.get("drunk_sobriety_threshold", 75.0)):
            dmg *= float(_ls.get("drunk_dmg_mult", 1.0))
        # «Предсмертный рывок»: ×2 урона в окне после спасения от смертельного удара.
        if self._last_stand_timer > 0.0:
            dmg *= float(_ls.get("last_stand_dmg_mult", 2.0))
        # «Критическая мана»: 10% шанс крита ×1.5, цифра урона красная.
        crit_mana = False
        _crit_chance = float(_ls.get("crit_chance", 0.0))
        if _crit_chance > 0.0 and not crit and self.rng.random() < _crit_chance:
            dmg *= float(_ls.get("crit_mult", 1.5))
            crit = True
            crit_mana = bool(_ls.get("crit_red", True))
        if dmg <= 0.0:
            return 0.0
        # Урон за текущую попытку считаем по факту снятых HP: последний удар
        # не может «добить» счётчик сверх оставшегося здоровья Сергея
        # (иначе на «прогулке» с 2400 HP в карточке победы всплывали бы
        # десятки тысяч — там жил накопительный стат профиля за всю карьеру).
        applied = min(dmg, max(0.0, self.boss_hp))
        self.boss_hp = max(0.0, self.boss_hp - dmg)
        self.damage_dealt = float(getattr(self, "damage_dealt", 0.0)) + applied
        self.app.profile.add_stat("damage_dealt", dmg, save=False)
        # «Вампирский клык» (0.5% от удара) и «Мана-вампир» (+0.6 за попадание).
        _heal_pct = float(_ls.get("boss_dmg_heal_pct", 0.0))
        if _heal_pct > 0.0:
            self.player_hp = min(self.max_player_hp, self.player_hp + dmg * _heal_pct)
        _mana_on_hit = float(_ls.get("mana_on_hit", 0.0))
        if _mana_on_hit > 0.0:
            self.player_mana = min(self.max_player_mana, self.player_mana + _mana_on_hit)
        if not quiet:
            col = ((255, 64, 80) if crit_mana else
                   ((110, 255, 190) if is_intercept else ((255, 220, 110) if reflected or crit else (255, 248, 255))))
            self.fx.damage_text(self.boss_pos.x + self.rng.uniform(-12, 12), self.boss_pos.y - 150, f"-{int(round(dmg))}", col, crit=crit or reflected or dmg >= 40)
            if not is_intercept:
                self.app.sounds.play_synth("hit_crit" if (crit or reflected) else "hit_mana", volume=0.7, cooldown=0.07)
            self._spawn_boss_emotes(["shocked"] if dmg < 45 else ["VERYangry", "shocked"], count=3)
        # Сергей получил много урона за короткое время (окно 120 за 3 с, откат 12 с) —
        # случайная фраза боли. На добивающем ударе не играем: сразу победа/диалог финала.
        _voices = getattr(self, "_sergey_voices", None)
        if _voices is not None:
            _voice_spec = _voices.note_boss_damage(dmg, self.battle_time)
            if _voice_spec is not None and self.boss_hp > 0.0 and self.state == "fight":
                self._play_sergey_voice(_voice_spec)
        if self.boss_hp <= 0.0 and self.state == "fight":
            self._enter_victory(reflected=reflected, by_femboy=self.femboy_timer > 0)
        return dmg

    # ------------------------------------------------------------------
    # Музыка дропов, субтитры и радужный вихрь эмоций
    # ------------------------------------------------------------------
    def _song_pos(self) -> float:
        if self.mode == MODE_FAMSUL:
            return float(self.app.music.song_time) % DEMONS_DURATION
        return self.battle_time

    def _track_duration(self) -> float:
        return DEMONS_DURATION if self.mode == MODE_FAMSUL else FIREFLIES_DURATION

    def _reset_rare_attack_limits(self) -> None:
        """Новый круг песни — редкие атаки (Дозер, вирус-вымогатель) снова могут выпасть.
        Лимит Дозера заново выбирается случайно (1 или 2), но скрытый интервал 30 с НЕ сбрасывается!"""
        self._dozer_count = 0
        self._chair_count = 0
        self._dozer_limit = int(self.rng.choice((1, 2)))
        self._virus_count = 0
        self._chess_count = 0
        try:
            from game.core.logger import get_logger
            get_logger().info(
                f"Новый круг песни — лимиты редких атак сброшены (лимит Дозера: {self._dozer_limit}).",
                tag="BATTLE",
            )
        except Exception:
            pass

    def _check_song_loop_reset(self) -> None:
        """Отслеживает переход песни на следующий круг (и для Фам Суль, и для Ани)."""
        if self.state != "fight":
            return
        dur = self._track_duration()
        if dur <= 0.0:
            return
        md = self.app.music
        raw_t = max(0.0, float(md.song_time))
        expected_track = "famsul" if self.mode == MODE_FAMSUL else "anya"
        if md.current_track != expected_track or (self.mode != MODE_FAMSUL and raw_t <= 0.0):
            raw_t = max(0.0, float(self.battle_time))
        loop_idx = int(raw_t // dur)
        prev_raw = getattr(self, "_song_loop_prev_raw", None)
        self._song_loop_prev_raw = raw_t
        if prev_raw is None:
            self._song_loop_idx = loop_idx
            return
        prev_idx = int(getattr(self, "_song_loop_idx", loop_idx))
        if loop_idx > prev_idx:
            self._song_loop_idx = loop_idx
            self._reset_rare_attack_limits()
        elif raw_t < prev_raw and (prev_raw - raw_t) > dur * 0.5 and raw_t < 5.0:
            # На случай, если аудиодрайвер сбросил get_pos() в 0 в конце трека:
            self._song_loop_idx = loop_idx
            self._reset_rare_attack_limits()
        elif loop_idx < prev_idx:
            # Ручной seek назад (например, в практике) — не сбрасываем лимиты, просто подстраиваем индекс:
            self._song_loop_idx = loop_idx

    def _update_song_script(self, dt: float) -> None:
        """Скриптовые атаки по таймингу DEMON'S SHOT (`SONG_SCRIPT_CUES`, только Фам Суль).

        Cue срабатывает ЗА СЕКУНДУ ДО момента строки из `SONG_SCRIPT_CUES` — включая
        переход через границу лупа (255.28 → 0) — сразу, поверх уже идущих атак.
        Во время паузы, рулетки и видео музыка стоит, поэтому cue не теряются.
        Старт боя с середины трека (практика) НЕ догоняет уже пройденные cue:
        предыдущая позиция инициализируется текущим кадром.
        """
        if self.mode != MODE_FAMSUL or self.state != "fight" or self._story_melee_only():
            return
        raw_time = max(0.0, float(self.app.music.song_time))
        loop_idx = int(raw_time // DEMONS_DURATION)
        pos = raw_time % DEMONS_DURATION
        prev = self._song_script_prev
        if prev is None:
            self._song_script_prev = pos
            self._song_script_loop_seen = loop_idx
            return
        if pos == prev:
            return
        # Если аудиодрайвер слегка откатил часы назад (< половины трека) — НЕ считаем это
        # новым кругом песни (`wrapped`) и не сдвигаем `_song_script_prev` назад, чтобы
        # не спамить один и тот же `cork_salute` десятками пробок!
        wrapped = pos < prev and (prev - pos) > DEMONS_DURATION * 0.5
        if pos < prev and not wrapped:
            return
        self._song_script_prev = pos
        if loop_idx != self._song_script_loop_seen or wrapped:
            self._song_script_fired.clear()
            self._song_script_loop_seen = loop_idx
        # Срабатываем ЗА 1 секунду до слова песни: отметка в SONG_SCRIPT_CUES — это
        # момент самого слова, а атака обязана стартовать пораньше, чтобы у игрока
        # было время уйти из телеграфа до «взрыва строки».
        crossed = [cue for cue in SONG_SCRIPT_CUES
                   if ((((cue["t"] - 1.0) % DEMONS_DURATION) > prev or ((cue["t"] - 1.0) % DEMONS_DURATION) <= pos)
                       if wrapped else prev < (cue["t"] - 1.0) <= pos)]
        # Дедуп: каждый cue может сработать не более одного раза за один круг песни.
        crossed = [cue for cue in crossed if (loop_idx, float(cue["t"])) not in self._song_script_fired]
        if not crossed:
            return
        # Отметки стоят не ближе двух секунд, так что за кадр проходит одна. Если пропущено
        # несколько (подвисло окно), залпом они не прилетают — играет только самая свежая.
        cue = min(crossed, key=lambda c: (pos - (c["t"] - 1.0)) % DEMONS_DURATION)
        self._song_script_fired.add((loop_idx, float(cue["t"])))
        self.fx.notice(cue["label"], (255, 190, 90), duration=2.2,
                       sub="Атака по скрипту песни — DEMON'S SHOT!")
        self.trigger_attack(cue["attack"])
        scripted = self._attack(cue["attack"])
        if scripted:
            scripted["scripted"] = True
        # Случайный залп не должен начинаться в тот же миг:
        self.boss_attack_cd = max(self.boss_attack_cd, 1.4)

    def _update_music_drops(self, dt: float) -> None:
        """Дропы «DEMON'S-SHOT» по времени `music.song_time % 255.28` и окнам `DROP_WINDOWS`.

        В мега-дропе 108.57–123.50 идёт чистый инструментал (субтитры выключаются и в `render_to`,
        и дополнительно проверены здесь); ачивка `drop_finale` выдаётся за дожитие до финального
        дропа после 218.59 с (3:38.59).
        """
        if self.mode != MODE_FAMSUL or self._story_melee_only():
            return
        t_song = self._song_pos()
        dw = in_drop(t_song)
        cur_start = float(dw["start"]) if dw else None

        # Активные дропы текущего круга песни (для начисления `drops_survived` ровно один раз за окно):
        if not hasattr(self, "_active_drop_starts"):
            self._active_drop_starts = set()
        if not hasattr(self, "_finished_drop_starts"):
            self._finished_drop_starts = set()

        # Окно с одинаковым `start` в следующем круге песни — новое окно,
        # а не повторное срабатывание уже зачтённого. Отслеживаем и обычный
        # переход через `DEMONS_DURATION`, и сброс часов аудиодрайвера в ноль.
        # Ручной seek назад в середину трека не обнуляет учёт окон.
        raw_t = max(0.0, float(self.app.music.song_time))
        prev_raw = getattr(self, "_drop_prev_raw", None)
        loop_idx = int(raw_t // DEMONS_DURATION)
        prev_loop_idx = int(prev_raw // DEMONS_DURATION) if prev_raw is not None else loop_idx
        wrapped = prev_raw is not None and (
            loop_idx > prev_loop_idx
            or (raw_t < prev_raw and prev_raw - raw_t > DEMONS_DURATION * 0.5 and raw_t < 5.0)
        )
        self._drop_prev_raw = raw_t

        # Сначала засчитываем выходы из окон прошлого кадра. При скачке через
        # границу круга все старые активные окна считаются завершёнными, даже
        # если следующее обновление уже попало в окно с тем же `start`.
        if wrapped:
            done_now = [st for st in self._active_drop_starts if st not in self._finished_drop_starts]
        else:
            done_now = [st for st in self._active_drop_starts
                        if st not in self._finished_drop_starts and st != cur_start]
        for st in done_now:
            self._active_drop_starts.discard(st)
            self._finished_drop_starts.add(st)
            if self.player_hp > 0 and self.state == "fight":
                self.app.profile.add_stat("drops_survived", 1, save=False)
                self.app.achievements.refresh(silent=False)
                self.player_hp = min(self.max_player_hp, self.player_hp + 8.0)
                self.fx.notice("Дроп пережит!", (130, 255, 175), duration=1.8, sub="+8 HP за стойкость духа (и организма)")
        if wrapped:
            # Старые отметки больше не нужны: следующий круг получает новые
            # идентификаторы окон, а профильный счётчик остаётся накопительным.
            self._active_drop_starts.clear()
            self._finished_drop_starts.clear()

        if dw is not None:
            st = float(dw["start"])
            if st not in self._active_drop_starts and st not in self._finished_drop_starts:
                # Вход в новый дроп:
                self._active_drop_starts.add(st)
                self.fx.notice(dw["title"], (255, 135, 230), duration=2.4, sub="Держись! Радужный вихрь эмоций набирает обороты!")
                self.app.sounds.play_synth("sonic_boom", volume=0.75, cooldown=0.8)
            if st >= 218.59 and not self.drop_finale_done:
                self.drop_finale_done = True
                self.app.achievements.grant("drop_finale")
        self._was_in_drop = dw is not None


        # Радужная орбита эмоций вокруг димаса во время дропа:
        self.drop_rainbow_ring_t += dt * (5.2 if dw else 1.5)
        density = float(self.app.settings.get("emote_density", 1.0))
        if dw is not None:
            self.drop_vortex_timer -= dt
            if self.drop_vortex_timer <= 0.0:
                self.drop_vortex_timer = 0.13 / max(0.25, density)
                emo_pool = ["yay", "drunk", "eyes-hearts", "laughing", "inloved", "hot", "amazed", "wink"]
                ang0 = self.drop_rainbow_ring_t
                orbit_r = 92.0 + 18.0 * math.sin(self.drop_rainbow_ring_t * 0.7)
                self.emote_sys.spawn_orbit(
                    emo_pool, self.player_pos.x, self.player_pos.y - 44.0, orbit_r, ang0,
                    speed=3.0, life=1.05, scale=0.85, screen=False,
                )

    def _laser_world_info(self) -> dict | None:
        """Активная лазерная атака в координатах мира — с точными точками глаз стикера."""
        pf = self._attack(*EYE_BEAM_ATTACKS)
        if not pf:
            return None
        stem = pf.get("eyes_stem", "lasers")
        return {
            "stem": stem,
            "phase": pf.get("phase", "warn"),
            "angles": list(pf.get("angles") or [pf.get("angle", 0.0), pf.get("angle", 0.0) + 0.08]),
            "eyes_world": self.eye_world_positions(stem),
            "eye_idx": list(pf.get("cur_eye_idx") or [0, 1]),
        }

    # ------------------------------------------------------------------
    # Шот-рулетка и её влияние на бой
    # ------------------------------------------------------------------
    def start_roulette(self, by_player: bool = False):
        """Открывает шот-рулетку. Игрок вызвать её не может: она появляется
        только сама (авто-таймер боя / атаки босса). `by_player` — внутренний
        признак источника (влияет лишь на следующий авто-таймер)."""
        # Шот-рулетка есть ТОЛЬКО в режиме Фам Суль (режим Ани идёт по «Светлячкам» и её не использует)!
        if self.mode != MODE_FAMSUL or self.state != "fight":
            return None
        if getattr(self, "_blackout_t", None) is not None:
            return None   # отключачка уже идёт: отрезветь следующей рюмкой нельзя
        if self.sobriety <= 0 and not self.cheat_god:
            self._blackout_t = BLACKOUT_GRACE
            return None
        if self.roulette is not None and not self.roulette.closed:
            return self.roulette
        self.roulette_key_cd = 24.0
        if by_player:
            self.roulette_auto_timer = max(self.roulette_auto_timer, 22.0)
        else:
            self.roulette_auto_timer = 52.0
            tline = self.rng.choice(DRINK_CHALLENGE_REACT["famsul"])
            self.say(self.companion_name if self.mode == MODE_FAMSUL else "Сергей", tline, ["drunk", "wink"], life=4.5)
        self.discover("shot_roulette_drink")
        self.roulette = RouletteOverlay(self.app, self)
        self._apply_world_music_freeze(True)
        self.app.sounds.play_synth("clink", volume=0.95)
        self.app.sounds.play_synth("cork", volume=0.85)
        return self.roulette

    def handle_roulette_events(self, evs: list[dict], in_overlay: bool = True) -> dict:
        """Применяет события `RouletteRound` РОВНО ОДИН РАЗ (его вызывает только drain_events!)."""
        summary = {"sergey_dmg": 0.0, "player_heal": 0.0, "overflow": False}
        for ev in evs or []:
            t = ev.get("type")
            if t == "player_heal":
                amt = float(ev.get("amount", 0.0))
                before = self.player_hp
                self.player_hp = min(self.max_player_hp, self.player_hp + amt)
                summary["player_heal"] += self.player_hp - before
            elif t == "sergey_damage":
                amt = float(ev.get("amount", 0.0))
                summary["sergey_dmg"] += self.damage_boss(amt, source="roulette")
                self.fx.waves.append(_make_wave(self.boss_pos.x, self.boss_pos.y - 40, 140, 0.4, (255, 120, 210), 7))
            elif t == "famsul_overflow":
                # Переполнение 40/40 бьёт и оглушает ТОЛЬКО Сергея! Игрок получает 0 урона!
                summary["overflow"] = True
                dmg = float(ev.get("sergey_damage", 240.0))
                stun = float(ev.get("stun_seconds", 5.5))
                self.famsul_overflow_count += 1
                self.app.profile.add_stat("famsul_drunk_out", 1, save=True)
                self._apply_stun(stun + 1.2, "алкоголь")
                self._interrupt_boss()
                summary["sergey_dmg"] += self.damage_boss(dmg, crit=True, source="famsul_overflow")
                self.fx.explosion(self.boss_pos.x, self.boss_pos.y - 50, "phosphor", scale=1.4)
                self.fx.shake(16, 0.45)
                self.app.sounds.play_synth("sonic_boom", volume=1.0)
                self.app.sounds.play_meme("mimimi-clash-royale", volume=0.8, cooldown=3.0)
                self.emote_sys.emit(["drunk", "SOshocked", "skull", "hot"], self.boss_pos.x, self.boss_pos.y - 125,
                                   count=24, spread_x=44, speed=230, up_bias=-200, world_space=True)
                self.say("Сергей", "АГХХ... ЧТО ЗА ПЕРЕГАР?! ОНА ДВЕ ВЫПИЛА, А ЛЕЖУ Я!!", ["drunk", "SOshocked"], life=5.5)
                self.say(self.companion_name, "Хи-хи... вроде норм... так... стоп...", ["drunk", "smilingwithsweat"], life=5.5)
            elif t == "round_result":
                self.on_roulette_result(ev.get("result") or {})
        self.app.achievements.refresh(silent=False)
        return summary

    def on_roulette_result(self, res: dict) -> None:
        """Статистика и состояние опьянения после раунда (без повторного урона — урон идёт событиями)."""
        good = bool(res.get("good_for_player"))
        self.player_drunk = clamp(float(res.get("player_drunk", self.player_drunk)), 0.0, 100.0)
        self.famsul_drunk = clamp(float(res.get("famsul_drunk", self.famsul_drunk)), 0.0, 40.0)
        self.app.profile.max_stat("max_intoxication_reached", self.player_drunk, save=False)
        if good:
            self.app.profile.add_stat("drinks_won", 1, save=False)
            self.roulette_streak += 1
            if not getattr(self, "cheats_used", False):
                self.app.profile.max_stat("best_roulette_streak", self.roulette_streak, save=False)
            self.player_mana = min(self.max_player_mana, self.player_mana + 25.0)
        else:
            self.app.profile.add_stat("drinks_lost", 1, save=False)
            self.roulette_streak = 0
        if int(res.get("chosen_abv", 0)) == 9:
            self.app.profile.add_stat("hellspirytus_drunk", 1, save=False)
        self.app.achievements.refresh(silent=False)

        tline = self.rng.choice(DRINK_WIN_REACT if good else DRINK_LOSE_REACT)
        self.say("Сергей", tline[0], tline[1], life=4.6)

    # ------------------------------------------------------------------
    # ТикТок-вторжения (останавливают тик боя и `music.song_time`) и Влад
    # ------------------------------------------------------------------
    def trigger_tiktok(self, force: bool = False, tutorial_mode: bool = False) -> Optional[VideoOverlay]:
        if self.state != "fight":
            return None
        # Сюжетный бой дня 1 — короткая сценка «димас против слабого Сергея»:
        # никаких видео-вторжений (force остаётся для туториала/тестов).
        if getattr(self, "story_mode", False) and not force:
            return None
        if self.tiktok is not None and not self.tiktok.closed:
            return self.tiktok
        # Лимит одного ТикТока за раунд: автоматический таймер второй раз не срабатывает
        # (`force=True` — только туториал/практика/тесты, там лимит не применяется):
        if getattr(self, "tiktok_shown_this_round", False) and not force:
            self.tiktok_timer = 9999.0
            return None
        if self.roulette is not None:
            self.roulette.close("tiktok_interrupt")
            self.roulette = None
        manifest = load_video_manifest()
        # z.mp4 и homelander остаются в кинотеатре, но не прерывают бой.
        if tutorial_mode:
            # В обучении берём самое длинное видео, чтобы игрок успел понажимать реакции.
            vid_id = max(TIKTOK_VIDEO_IDS, key=lambda v: float((manifest.get(v) or {}).get("duration", 0.0)))
        else:
            profile_data = self.app.profile.data
            vid_id = choose_tiktok_video(
                self.rng,
                TIKTOK_VIDEO_IDS,
                profile_data.get("tiktok_last_seen", {}),
                self.app.profile.tiktok_show_count(),
            )
        entry = manifest.get(vid_id) or {}
        dur = float(entry.get("duration", 12.0))
        max_dur = dur
        tline, em = self.rng.choice(TIKTOK_LINES)
        self.say("Сергей", tline, em, life=max_dur + 1.5)
        self._spawn_boss_emotes(em, count=10)
        self.tiktok = VideoOverlay(self.app, vid_id, mode="tiktok", max_duration=max_dur,
                                   tutorial_mode=bool(tutorial_mode))
        # В музей ролик попадает только из настоящего боя; обучение прогресс не меняет.
        if not tutorial_mode:
            self.app.profile.record_tiktok_video(vid_id)
        self.tiktok_shown_this_round = True
        self.tiktok_timer = self.rng.uniform(72.0, 112.0) / max(0.4, float(self.app.settings.get("tiktok_intensity", 1.0)))
        return self.tiktok

    def _tiktok_finish(self) -> None:
        self.app.sounds.stop_video_audio()
        self.tiktok = None
        self.tiktok_shown_this_round = True   # раунд свой лимит уже выбрал — второй не придёт
        # Глотаем клик по кнопке «Пропустить», чтобы он случайно не выпустил атаку в Дозера:
        self._post_tiktok_grace = 0.30
        self._wait_attack_release = True
        pf_dz = self._attack("dozer")
        if pf_dz is not None and pf_dz.get("eyes_open"):
            pf_dz["anchor"] = None
        self.app.profile.add_stat("tiktoks_watched", 1, save=False)
        self.app.achievements.refresh(silent=False)
        # Музыка боя возвращается ТОЛЬКО к игре (мы уже в `state == "fight"` после выхода из ветки tiktok):
        self._music_paused_by_world = True
        self.say("Сергей", "Так, видосы посмотрели — продолжаем получать! Сюда иди!", ["laughing", "wink"], life=3.5)

    def _vlad_total_charges(self) -> int:
        base = 1 if float(getattr(self, "_vlad_cd", 0.0)) <= 0.0 else 0
        extra = int(getattr(self, "_vlad_extra_charges", 0))
        return min(2, base + extra)

    def trigger_vlad_voice(self, loud: bool = False, *, deal_damage: bool = True) -> bool:
        """Влад залетает в голосовой канал прямо в бою: его стикер на поляне и звуковая помощь димасу."""
        if self.state != "fight":
            return False
        cd = float(getattr(self, "_vlad_cd", 0.0))
        extra = int(getattr(self, "_vlad_extra_charges", 0))
        # Бонусный заряд от зелья (×0.5) расходуем ПЕРВЫМ, чтобы не запускать перезарядку основного!
        if extra > 0:
            self._vlad_extra_charges = extra - 1
            used_extra = True
        elif cd <= 0.0:
            self._vlad_cd = 28.0
            used_extra = False
        else:
            self.fx.notice(f"Влад ещё разговаривает в другом войсе ({int(cd) + 1} с)", (190, 210, 255), duration=1.5)
            return False
        mult = VLAD_CHARGE_MULT if used_extra else 1.0
        stun = VLAD_STUN * mult
        dmg = (VLAD_DAMAGE * mult) if deal_damage else 0.0
        dual_spawn = self._vlad_blast_t > 0.0
        # Если Влад уже орёт слева — вызываем ВТОРОГО Влада справа («Двойной крик»!) и ДОБАВЛЯЕМ урон/стан:
        if dual_spawn:
            self._vlad_blast_t += stun
            self._vlad_dmg_left += dmg
            # Не обнуляем fade-in левого Влада — он уже виден!
            self._vlad_active_t = max(float(getattr(self, "_vlad_active_t", 0.0)), 7.2)
            self._vlad_right_active_t = max(float(getattr(self, "_vlad_right_active_t", 0.0)), 8.0)
            self._vlad_right_blast_t = max(float(getattr(self, "_vlad_right_blast_t", 0.0)), stun)
            self._vlad_right_blast_dur = max(0.1, float(self._vlad_right_blast_t))
        else:
            self._vlad_active_t = max(float(getattr(self, "_vlad_active_t", 0.0)), 8.0)
            self._vlad_blast_t = stun
            self._vlad_dmg_left = dmg
            self._vlad_dmg_shown = 0.0
        self._vlad_banner_t = max(float(getattr(self, "_vlad_banner_t", 0.0)), 5.0)
        self._vlad_dps = (self._vlad_dmg_left / self._vlad_blast_t) if self._vlad_blast_t > 0.0 else 0.0
        self._vlad_arrived = True
        manifest = load_video_manifest()
        v_entry = manifest.get("vlad_z") or {}
        if v_entry.get("audio"):
            self.app.sounds.play_video_audio(v_entry["audio"], loud=False, volume=0.4, max_ms=6000)
        # Влад орёт Сергею в наушник: тот оглушён, а урон идёт по чуть-чуть в `_update_vlad`.
        if deal_damage:
            self._apply_stun(self._vlad_blast_t, "Влад ×2" if dual_spawn else "Влад")
            self._interrupt_boss()
        self.fx.waves.append(_make_wave(self.boss_pos.x, self.boss_pos.y - 60, 260, 0.55, (255, 66, 80), 10))
        if dual_spawn:
            self.app.achievements.grant("double_scream")
            self.fx.notice("ДВОЙНОЙ КРИК! Влад слева и справа!", (255, 224, 108), duration=2.6)
            self.say("Сергей", "ИХ ДВОЕ?! КТО ПУСТИЛ ВТОРОГО ВЛАДА В ВОЙС?!", ["SOshocked", "scared"], life=5.2)
            self.emote_sys.emit(["SOshocked", "laughing", "clown"], self.player_pos.x, self.player_pos.y - 95, count=10, world_space=True)
        elif used_extra:
            self.fx.notice("ВЛАД В ВОЙСЕ! (заряд ×0.5)", (255, 224, 128), duration=2.2)
            self.say("Сергей", "Влад?! Блин, не включай микрофон, я тут тебя не так вижу!!", ["SOshocked", "scared"], life=5.2)
            self.emote_sys.emit(["SOshocked", "laughing", "clown"], self.player_pos.x, self.player_pos.y - 95, count=6, world_space=True)
        else:
            self.fx.notice("ВЛАД В ВОЙСЕ!", (120, 235, 255), duration=2.2)
            self.say("Сергей", "Влад?! Блин, не включай микрофон, я тут тебя не так вижу!!", ["SOshocked", "scared"], life=5.2)
            self.emote_sys.emit(["SOshocked", "laughing", "clown"], self.player_pos.x, self.player_pos.y - 95, count=6, world_space=True)
        return True

    def _update_vlad(self, dt: float) -> None:
        self._vlad_cd = max(0.0, self._vlad_cd - dt)
        self._vlad_active_t = max(0.0, self._vlad_active_t - dt)
        self._vlad_right_active_t = max(0.0, float(getattr(self, "_vlad_right_active_t", 0.0)) - dt)
        if float(getattr(self, "_vlad_right_blast_t", 0.0)) > 0.0:
            self._vlad_right_blast_t = max(0.0, self._vlad_right_blast_t - dt)
        if self._vlad_blast_t <= 0.0:
            return
        step = min(dt, self._vlad_blast_t)
        self._vlad_blast_t -= step
        if self._vlad_dmg_left <= 0.0:
            return
        dps = float(getattr(self, "_vlad_dps", VLAD_DAMAGE / VLAD_STUN))
        portion = self._vlad_dmg_left if self._vlad_blast_t <= 1e-9 else min(self._vlad_dmg_left, dps * step)
        self._vlad_dmg_left -= portion
        self._vlad_dmg_shown += portion
        self.damage_boss(portion, source="vlad", quiet=True)
        # Цифра и стук удара — раз в полсекунды, а не каждый кадр:
        if self._vlad_dmg_shown >= VLAD_DAMAGE / 10.0 - 1e-6 or self._vlad_dmg_left <= 0.0:
            self.fx.damage_text(self.boss_pos.x + self.rng.uniform(-26, 26), self.boss_pos.y - 150,
                                f"-{int(round(self._vlad_dmg_shown))}", (255, 96, 104), crit=False)
            self.app.sounds.play_synth("hit_mana", volume=0.45, cooldown=0.07)
            self._vlad_dmg_shown = 0.0

    # ------------------------------------------------------------------
    # СМЕРТЬ, VHS, разочарованный Сергей и возвращение Re:Zero (по `death_timing.py`)
    # ------------------------------------------------------------------
    def _battle_cheats_used(self) -> bool:
        """Читы в текущем бою: защёлкнутый `cheats_used` консоли ИЛИ любой активный cheat_*.

        Консоль ставит `cheats_used=True` навсегда до респавна (даже после
        `resetcheats`), а тесты/прямые правки могут поднять только флаг —
        для монет проверяем оба признака, чтобы читовая победа не платила.
        """
        if getattr(self, "cheats_used", False):
            return True
        if getattr(self, "cheat_god", False) or getattr(self, "cheat_noclip", False) \
                or getattr(self, "cheat_infinite_mana", False):
            return True
        for attr in ("cheat_speed", "cheat_player_dmg_mult", "cheat_damage_taken_mult",
                     "cheat_boss_dmg_mult", "cheat_proj_speed_mult"):
            try:
                if abs(float(getattr(self, attr, 1.0)) - 1.0) > 1e-9:
                    return True
            except (TypeError, ValueError):
                return True
        return False

    def _award_battle_coins(self, *, win: bool, surrendered: bool = False) -> dict:
        """Начислить красные монеты за завершённый бой — ровно один раз за попытку.

        Повторные вызовы на той же смерти/победе возвращают уже посчитанную
        награду. Сюжетные бои (включая скриптованную смерть Дня 2) монет не
        платят: у них изолированный фальшивый профиль. Награда также кладётся
        в `app._pending_coin_reward` — её покажет оверлей главного меню,
        когда игрок выйдет туда после боя.
        """
        existing = getattr(self, "_coin_reward", None)
        if isinstance(existing, dict):
            return existing
        boss_max = max(1.0, float(getattr(self, "boss_max_hp", 1.0) or 1.0))
        boss_hp = max(0.0, float(getattr(self, "boss_hp", boss_max) or 0.0))
        pct = 100.0 if win else max(0.0, min(100.0, (boss_max - boss_hp) / boss_max * 100.0))
        difficulty = str(getattr(self, "battle_difficulty", "") or self.app.settings.get("difficulty", "normal"))
        story = bool(getattr(self, "story_mode", False) or getattr(self, "scripted_death", False))
        if story:
            reward = compute_coin_reward(
                mode=str(getattr(self, "mode", "")), difficulty=difficulty, win=win,
                pct_dealt=pct, battle_time=float(getattr(self, "battle_time", 0.0) or 0.0),
                cheats_used=self._battle_cheats_used(), surrendered=surrendered, story_mode=True)
            self._coin_reward = reward
            return reward
        profile = getattr(self.app, "profile", None)
        if profile is None:
            reward = compute_coin_reward(
                mode=str(getattr(self, "mode", "")), difficulty=difficulty, win=win,
                pct_dealt=pct, battle_time=float(getattr(self, "battle_time", 0.0) or 0.0),
                cheats_used=self._battle_cheats_used(), surrendered=surrendered)
            self._coin_reward = reward
            return reward
        reward = award_battle_coin_reward(
            profile, mode=str(getattr(self, "mode", "")), difficulty=difficulty, win=win,
            pct_dealt=pct, battle_time=float(getattr(self, "battle_time", 0.0) or 0.0),
            cheats_used=self._battle_cheats_used(), surrendered=surrendered)
        self._coin_reward = reward
        try:
            self.app._pending_coin_reward = reward
        except Exception:
            pass
        return reward

    def _snapshot_run_stats_base(self) -> dict[str, float]:
        prof = getattr(self.app, "profile", None)
        if prof is None:
            return {}
        keys = (
            "shots_fired",
            "melee_swings",
            "femboy_ults",
            "potions_collected",
            "drinks_won",
            "drinks_lost",
            "burgers_dodged",
        )
        out: dict[str, float] = {}
        for k in keys:
            try:
                out[k] = float(prof.stat(k))
            except Exception:
                out[k] = 0.0
        return out

    def _story_exit_result(self) -> str:
        """Результат выхода из сюжетного боя на участок.

        День 2 (`scripted_death`): смерть — это ФИНАЛ дня, а не «попробуй ещё»:
        сцена участка получит "scripted_death" (ачивка + завершение дня).
        Пауза → «На участок» по-прежнему даёт "abort" (передумал — возвращайся к маркеру).
        """
        return "scripted_death" if getattr(self, "scripted_death", False) else "abort"

    def _make_death_buttons(self) -> None:
        # Кнопки опущены под расширенные карточки экрана смерти
        # (карточки заканчиваются на y=604, плашка монет и бейджи внутри):
        # раньше кнопки на y=586 перекрывали нижнюю часть правой панели.
        self._death_buttons = [
            Button(
                (310, 618, 390, 64),
                "Попробовать ещё раз",
                self.press_retry,
                style="primary",
                font_size=22,
                button_id="death_retry",
                icon="arrow_refresh",
            ),
            Button(
                (726, 618, 260, 64),
                "На участок" if getattr(self, "story_mode", False) else "В главное меню",
                (lambda: self.app._story_fight_exit(self.story_day1, self._story_exit_result())) if getattr(self, "story_mode", False) else (lambda: self.app.return_to_main_menu()),
                font_size=20,
                button_id="death_menu",
                icon="arrow_left",
            ),
        ]

    def _enter_death(self, *, surrendered: bool = False) -> None:
        """Вход на экран смерти (обычная смерть или СДАЧА через южный проём).

        `surrendered=True` — игрок сдался: экран тот же, но бейдж «СДАЛСЯ» вместо
        «ПОРАЖЕНИЕ · СМЕРТЬ №N», счётчик смертей не растёт, звук удара и VHS-фазы
        не проигрываются (димас жив, он просто ушёл с арены).
        """
        if self.state in ("dead", "retry", "victory"):
            return
        # Поражение и сдача — конец попытки: карта музея из кармана открывает картинку
        # даже если игрок просто умер (до экрана смерти это уже решено).
        self.flush_anime_museum_unlock("сдача" if surrendered else "поражение")
        # День 2 — сюжетная смерть: труп + VHS «как обычно», но БЕЗ экрана смерти
        # (разочарованный Сергей, его голос и кнопки retry/меню). После VHS
        # автоматически завершаем день и возвращаемся к выбору дня через callback
        # сцены участка (см. `_update_death`).
        if getattr(self, "scripted_death", False):
            self.state = "dead"
            self.surrender_ask = False
            self._surrender_buttons = []
            self._death_surrendered = False
            self.app.sounds.echo_enabled = False
            self.app.sounds.clear_echoes()
            self._pending_saliut = None
            self.death_t = 0.0
            self._death_quote = None
            self._death_snapshot = None
            self._death_buttons = []
            self.paused = False
            self._clear_hostile_field()
            self.death_variant = self.rng.randrange(3)
            self._vhs_started = False
            self._disapp_started = False
            self._ustal_meme_ch = None
            self._death_hush = True
            self._vlad_active_t = self._vlad_blast_t = self._vlad_dmg_left = 0.0
            self._vlad_right_active_t = self._vlad_right_blast_t = 0.0
            # Закрываем мини-игры/видео и глушим посторонние каналы — как в обычной смерти:
            self.check_trick_cards = 0
            if self.roulette is not None:
                self.roulette.close("player_died")
                self.roulette = None
            if self.tiktok is not None:
                self.tiktok.close("player_died")
                self.tiktok = None
            self.app.sounds.stop_all_effects()
            self.app.sounds.stop_synth_on(3)
            self.app.sounds.stop_synth_on(4)
            self.app.sounds.stop_synth_on(6)
            self.app.sounds.stop_video_audio()
            self.app.sounds.stop_rezero()
            self.app.music.pause()
            # Сюжетный бой живёт в изолированной копии профиля: статистику
            # смертей и сессию не трогаем (как и при прежнем мгновенном выходе).
            self.app.sounds.play_death_hit(self.death_variant)
            self.fx.shake(18, 0.4)
            self.emote_sys.clear()
            self._award_battle_coins(win=False)  # сюжет: запишет нулевую награду, в профиль не платит
            return
        self.state = "dead"
        self.surrender_ask = False
        self._surrender_buttons = []
        self._death_surrendered = bool(surrendered)
        self.app.sounds.echo_enabled = False
        self.app.sounds.clear_echoes()
        self._pending_saliut = None
        self.death_t = 0.0
        self._death_quote = None
        self._death_snapshot = None
        self.paused = False
        self._clear_hostile_field()
        self.death_variant = self.rng.randrange(3)
        self._vhs_started = False
        self._disapp_started = False
        self._ustal_meme_ch = None
        self._death_hush = True
        self._vlad_active_t = self._vlad_blast_t = self._vlad_dmg_left = 0.0
        self._vlad_right_active_t = self._vlad_right_blast_t = 0.0

        # Закрываем все мини-игры/видео и глушим посторонние каналы — смерть идёт чисто по фазам:
        # Умер в бою — накопленные карты «Проверка» НЕ сохраняются:
        self.check_trick_cards = 0
        if self.roulette is not None:
            self.roulette.close("player_died")
            self.roulette = None
        if self.tiktok is not None:
            self.tiktok.close("player_died")
            self.tiktok = None
        self.app.sounds.stop_all_effects()
        self.app.sounds.stop_synth_on(3)
        self.app.sounds.stop_synth_on(4)
        self.app.sounds.stop_synth_on(6)
        self.app.sounds.stop_video_audio()
        self.app.sounds.stop_rezero()
        self.app.sounds.stop_synth_on(4)
        self.app.music.pause()

        if not surrendered:
            # 0–1 с: ОДИН из трёх заранее подготовленных звуков удара (`play_death_hit` играет на CH_DEATH):
            self.app.profile.add_stat("deaths", 1, save=True)
            self.app.session.mark_death()
        # Монеты за попытку: считаются один раз здесь и уезжают и на экран
        # смерти (снапшот ниже), и в оверлей главного меню после выхода.
        self._award_battle_coins(win=False, surrendered=bool(surrendered))
        from game.ui.death_screen import build_death_snapshot
        self._death_snapshot = build_death_snapshot(self)
        self.app.achievements.refresh(silent=False)
        # Уведомление о достижении не должно перекрывать звук смерти.
        self.app.sounds.stop_all_effects()
        if surrendered:
            # Сдача — не смерть: без звука удара и без «полежал на траве» / VHS — сразу экран.
            self.death_t = float(DISAPPOINTED_AT)
        else:
            self.app.sounds.play_death_hit(self.death_variant)

        self.fx.shake(18, 0.4)
        self.emote_sys.clear()
        self._make_death_buttons()

    def _clear_hostile_field(self) -> None:
        """Убирает с поляны все атаки и снаряды: на экране смерти не должно остаться ничего."""
        self.perf = None
        self._field_attacks.clear()
        self.anya_rush = None
        self.projectiles.clear()
        self.hazards.clear()
        self.planes.clear()
        self._air_raid_running = False
        self.app.sounds.stop_air_raid_hymn()
        self._sync_snow_prep_sound()
        for effects in (self.fx.explosion_sprites, self.fx.sparks, self.fx.waves, self.fx.rings,
                        self.fx.tracers, self.fx.floating_texts, self.fx.dmg_nums, self.fx.craters):
            effects.clear()                      # воронки тоже: издалека они читаются как атаки
        self._boss_z = 0.0
        self._lemon_sign_t = 0.0
        self._blink_hold = None
        self._dig_enter_t = 0.0
        self.dig_timer = 0.0
        self.blind_flash = 0.0

    def _update_death(self, dt: float, inp) -> None:
        if self._death_hush:
            # Взрывы и мемы, стартовавшие в том же кадре уже после смертельного удара, тоже глушим:
            # пул эффектов молчит, клип смерти играет на своём канале.
            self._death_hush = False
            self.app.sounds.stop_all_effects()
        self.death_t += dt
        ph = phase_at(self.death_t)

        # Камера фокусируется на теле димаса, чтобы мёртвое тело лежало ровно в центре экрана:
        target_cam = pygame.Vector2(self.player_pos.x, self.player_pos.y - 60.0)
        self.camera.center += (target_cam - self.camera.center) * min(1.0, 4.5 * dt)

        if ph == "vhs":
            if not self._vhs_started:
                self._vhs_started = True
                self.app.sounds.start_vhs_noise()
        elif self._vhs_started:
            self.app.sounds.stop_vhs_noise()
            self._vhs_started = False

        # День 2 (scripted_death): после VHS — сразу выход, БЕЗ экрана смерти.
        # Разочарованный Сергей, его голос и кнопки не появляются.
        if getattr(self, "scripted_death", False):
            if inp.esc_pressed():
                # Esc — пропустить VHS и сразу завершить день.
                if self._vhs_started:
                    self.app.sounds.stop_vhs_noise()
                    self._vhs_started = False
                self.app._story_fight_exit(self.story_day1, "scripted_death")
                return
            if self.death_t >= float(DISAPPOINTED_AT):
                if self._vhs_started:
                    self.app.sounds.stop_vhs_noise()
                    self._vhs_started = False
                self.app._story_fight_exit(self.story_day1, "scripted_death")
                return
            return

        if ph == "disappointed":
            if not self._disapp_started:
                self._disapp_started = True
                self._sergey_death_spec = None
                # Три офлайн-клипа: disapp_pepsi до конца, disapp_mimimi, disapp_domoi (уже офлайн с 9-й секунды до конца!):
                self.disapp_key = self.rng.choice(["disapp_pepsi", "disapp_mimimi", "disapp_domoi"])
                # «я очень устал, босс» — ровно после VHS. Если выпал, он заменяет голос
                # разочарованного Сергея: две озвучки одновременно — каша.
                self._ustal_meme_ch = self._maybe_play_ustal_meme()
                if self._ustal_meme_ch is None:
                    # 20% вместо мем-клипа разочарования — фраза Сергея (цитата на экране
                    # смерти меняется на расшифровку из названия её файла):
                    if self._maybe_play_sergey_death_phrase() is None:
                        self.app.sounds.play_disappointed(self.disapp_key)
                self.boss_stem = "areyouserious"
                self.boss_pos.update(self.player_pos.x + 145.0, self.player_pos.y)
                self.say("Сергей", self.rng_disappointed_quote(), life=9.0)

        # Управление: кнопки видны и кликабельны с фазы разочарования (3.5с+), но публичный `press_retry()` работает всегда:
        handle_buttons(self._death_buttons, self.app)
        if self.app.scene is not self:          # кнопкой ушли в меню — ничего нового не запускаем
            return
        if self.state == "dead" and ph == "disappointed":
            if inp.space_pressed() or inp.enter_pressed() or inp.scancode_pressed(pygame.KSCAN_R):
                self.press_retry()
        if self.state == "dead" and inp.esc_pressed():
            if getattr(self, "story_mode", False) and getattr(self, "story_day1", None) is not None:
                self.app._story_fight_exit(self.story_day1, self._story_exit_result())
                return
            self.app.return_to_main_menu()

    def _roll_meme_chance(self, chance: float) -> bool:
        """Бросок вероятности (0..1) для «шансовых» мемов — на отдельном генераторе."""
        return self._meme_rng.random() < float(chance)

    def _maybe_play_ustal_meme(self):
        """Шанс 30% на мем «я очень устал, босс» после VHS.

        Правила: только со ВТОРОЙ попытки текущего захода (первая смерть — без мема),
        только один раз за заход; новый шанс — после выхода в меню и новой «Играть».
        Возвращает канал, если мем реально зазвучал, иначе None.
        """
        if getattr(self, "story_mode", False):
            return None                        # в сюжетном бою мемы не вклиниваем
        if getattr(self, "_death_surrendered", False):
            return None                        # сдача — не смерть: мем «устал» только за смерти
        sess = getattr(self.app, "session", None)
        if sess is None or not sess.can_play_ustal_meme():
            return None
        if not self._roll_meme_chance(USTAL_MEME_CHANCE):
            return None
        ch = self.app.sounds.play_meme(USTAL_MEME_STEM, volume=0.95, cooldown=0.0)
        if ch is None:
            return None                        # звука нет — единственный шанс не сжигаем
        sess.claim_ustal_meme()
        return ch

    def _maybe_play_sergey_death_phrase(self):
        """Шанс 20% после VHS: фраза Сергея вместо мем-клипа разочарования.

        Вызывается только если «я очень устал, босс» не выпал (один голос за раз).
        Фраза всегда случайная из пяти; её расшифровка из названия файла становится
        цитатой Сергея на экране смерти (`_death_quote`). Сдача и сюжетный бой —
        не смерть в этом смысле: шанс не бросается (как у мема «устал»).
        Возвращает спецификацию, если фраза реально зазвучала, иначе None —
        тогда вызывающий код играет обычный разочарованный клип.
        """
        if getattr(self, "story_mode", False):
            return None
        if getattr(self, "_death_surrendered", False):
            return None
        voices = getattr(self, "_sergey_voices", None)
        if voices is None:
            return None
        spec = voices.roll_death_phrase()
        if spec is None:
            return None
        sounds = getattr(self.app, "sounds", None)
        fn = getattr(sounds, "play_sergey_disappointed", None)
        if fn is not None:
            ch = fn(spec.key)
        else:
            ch = self._play_sergey_voice(spec)
        if ch is None:
            return None  # звука нет — цитату не меняем, пусть играет обычный клип
        self._sergey_death_spec = spec
        self._death_quote = spec.quote_text
        return spec

    def press_retry(self) -> None:
        """Нажатие «Попробовать ещё раз»: белый экран + Re:Zero с 0-й секунды файла."""
        self._start_retry()

    # Публичный синоним для тестов и кнопок:
    def start_retry(self) -> None:
        self._start_retry()

    def _start_retry(self) -> None:
        if self.state == "retry":
            return
        if getattr(self, "scripted_death", False):
            # День 2: экрана смерти и retry нет — после VHS автоматический выход.
            return
        if self.state != "dead":
            # Для удобства вызывать Retry можно только после смерти; но `first_retry` не фармим из живого боя:
            return
        self.app.achievements.grant("first_retry")
        # Это ещё одна попытка ТОГО ЖЕ захода: с неё мем «я очень устал, босс» уже может выпасть.
        self.app.session.next_attempt()
        if self._ustal_meme_ch is not None:
            try:
                self._ustal_meme_ch.stop()
            except Exception:
                pass
            self._ustal_meme_ch = None
        self.app.sounds.stop_vhs_noise()
        self.app.sounds.stop_synth_on(4)  # стоп разочарованного Сергея (CH_DISAPP = 4)
        self.app.sounds.stop_synth_on(3)  # стоп стартового клипа смерти
        self.app.sounds.stop_rezero()
        self.app.sounds.stop_video_audio()
        self._vhs_started = False

        self.retry_tl = retry_timeline(True)
        self.retry_t = 0.0
        # Оба звука запускаются на каждом нажатии; каждый использует свой канал.
        self._pending_saliut = None
        self.app.sounds.start_rezero_from_zero()
        self.app.session.rezero_play_count += 1
        self.retry_rezero_started = True
        self.app.sounds.start_saliut_once()
        self.app.session.claim_saliut()
        self.retry_saliut_started = True
        self.retry_music_started = False
        self.retry_respawned = False
        self.state = "retry"
        self.app.session.mark_retry()

    def _respawn_fight_state(self) -> None:
        """Полный сброс поля боя для новой жизни (вызывается в `respawn_at` — с началом ухода белого!)."""
        self.boss_hp = self.boss_max_hp
        self.boss_phase = 1
        self.boss_stun = 0.0
        # Новая попытка: карт на земле нет, карманы у обоих пусты.
        self.anime_maps.clear()
        self.anime_map_carried = False
        self._anime_unlock_done = False
        self._death_cause = ""
        self._death_snapshot = None
        self._coin_reward = None  # новая попытка — награду посчитаем заново на её конце
        self._death_surrendered = False
        self.surrender_ask = False
        self._run_stats_base = self._snapshot_run_stats_base()
        self.parry_count = 0
        self.reflect_count = 0
        self._dozer_count = 0
        self._chair_count = 0
        self._dozer_limit = int(self.rng.choice((1, 2)))
        self._dozer_cooldown_left = 0.0
        self._post_tiktok_grace = 0.0
        self._wait_attack_release = False
        self._virus_count = 0
        # Окна голосовых фраз Сергея сбрасываем (часы боя сейчас обнулятся ниже),
        # а «ботиночную» пометку/суммарный урон за весь бой не трогаем — одна за бой.
        _voices = getattr(self, "_sergey_voices", None)
        if _voices is not None:
            _voices.reset_windows()
        self._song_loop_idx = 0
        self._song_loop_prev_raw = None
        self._poison_dmg_left = 0.0
        self._poison_tick_t = 0.0
        self._rainbow_hp_left = 0.0
        self._rainbow_mana_left = 0.0
        self._rainbow_ticks_left = 0
        self._rainbow_tick_t = 0.0
        self._speed_potion_timer = 0.0
        self._blink_no_cd_timer = 0.0
        self._vlad_extra_charges = 0
        self._vlad_cd = 0.0
        self._vlad_active_t = 0.0
        self._vlad_right_active_t = 0.0
        self._vlad_right_blast_t = 0.0
        self._vlad_right_blast_dur = VLAD_STUN
        self._vlad_banner_t = 0.0
        self._vlad_blast_t = 0.0
        self._vlad_dmg_left = 0.0
        self._vlad_dmg_shown = 0.0
        self._vlad_dps = VLAD_DAMAGE / VLAD_STUN
        self.cheats_used = False
        if getattr(self.app, "achievements", None) is not None:
            self.app.achievements.unlock_battle_lock()
        self._virus = None
        self._virus_coins = []
        self.perf = None
        self._field_attacks.clear()
        if hasattr(self.app.sounds, "stop_chess_audio"):
            self.app.sounds.stop_chess_audio()
        self._blink_hold = None
        # Скрипт песни на новую жизнь: позицию переинициализирует следующий кадр
        # (песня при этом продолжается — уже пройденные cue игрок не получит залпом в лицо):
        self._song_script_prev = None
        self._song_script_fired.clear()
        self._song_script_loop_seen = int(max(0.0, float(self.app.music.song_time)) // DEMONS_DURATION)
        # Новая жизнь — новый набор окон для зачёта; профильный счётчик не сбрасываем.
        self._active_drop_starts = set()
        self._finished_drop_starts = set()
        self._drop_prev_raw = None
        self.boss_attack_cd = 3.0
        self._melee_proximity_cd = 0.0
        self.boss_stem = "areyouserious"
        self.boss_pos.update(150.0, -5.0)
        self.player_pos.update(0.0, 175.0)
        self.companion_pos.update(55.0, -2.0)
        self.companion_hiding = False
        self.anya_rush = None
        self.player_hp = self.max_player_hp
        self.player_mana = self.max_player_mana
        self.ejected = False
        self.eject_t = 0.0
        self.eject_spin = 0.0
        self.eject_vel.update(0.0, 0.0)
        self._eject_pos.update(self.player_pos.x, self.player_pos.y)
        self._phoenix_used = False  # новая попытка — феникс снова готов
        self._last_stand_used = False
        self._last_stand_timer = 0.0
        self._shield_heal_acc = 0.0
        self._dash_charge_timers = []
        self._blink_return_pos = None
        self._blink_return_timer = 0.0
        self._time_stop_timer = 0.0
        self._time_stop_cd = 0.0
        self._time_machine_cd = 0.0
        self._time_snapshots = [(0.0, self.player_pos.copy(), self.player_hp)]
        self.dig_cd = 0.0
        self._dig_enter_t = 0.0
        self.dig_timer = 0.0
        self._dig_hp_acc = 0.0
        self._dig_pass_acc = 0.0
        self._regen_hp_acc = 0.0
        self.player_drunk = 0.0
        self._blackout_t = None
        self.check_trick_cards = 0  # новая жизнь — карты «Проверка» сгорели вместе со смертью
        self._drunk_velocity = pygame.Vector2()
        self._ghost_trail = []
        self._ghost_timer = 0.0
        self.famsul_drunk = 0.0
        self.mana_spent_total = 0.0
        self.damage_taken = 0.0
        self.damage_dealt = 0.0   # новая попытка — урон за бой считаем с нуля
        self.femboy_timer = 0.0
        self.ult_cd = 0.0
        self.shield_timer = 0.0
        self.shield_hp = 0.0
        self.parry_timer = 0.0
        self.dash_timer = 0.0
        self.invuln_timer = 2.0
        self.hurt_flash = 0.0
        self.blind_flash = 0.0
        self.battle_time = 0.0
        self.boss_clock = 0.0
        # Новая попытка = новый раунд: лимит ТикТока снова разрешён:
        self.tiktok_shown_this_round = False
        self.tiktok_timer = self.rng.uniform(38.0, 52.0)
        self.projectiles.clear()
        self.hazards.clear()
        self.planes.clear()
        self.bubbles.clear()
        self.fx.clear()
        # Возвращаем разбитые ящики и бочки на арену (запечённый кэш травы переиспользуется без пересчёта!):
        from game.game.arena import ArenaWorld
        self.arena = ArenaWorld(self.app.assets, ground_cache=self.arena.ground_cache)
        self.camera.center.update(self.player_pos.x + 24.0, self.player_pos.y - 100.0)
        self.camera.drift.update(0.0, 0.0)

    def _update_retry(self, dt: float, inp) -> None:
        if self.retry_tl is None:
            self._respawn_fight_state()
            self.state = "fight"
            return
        tl = self.retry_tl
        self.retry_t += dt
        rt = self.retry_t

        # Резервный путь на случай восстановления старого состояния retry.
        if not self.retry_rezero_started and rt >= float(tl["rezero_at"]):
            self.retry_rezero_started = True
            self.app.sounds.start_rezero_from_zero()
            self.app.session.rezero_play_count += 1

        # Управление димасом возвращается С УХОДОМ БЕЛОГО (`control_returned` = rezero_at + 2.0):
        if not self.retry_respawned and control_returned(rt, tl):
            self.retry_respawned = True
            self._respawn_fight_state()
        elif self.retry_respawned:
            self._update_player(dt, inp)
            self._update_companion(dt)

        # Трек босса возвращается на `music_restart_at` (конец плавного ухода белого на 3.4 с Re:Zero):
        if not self.retry_music_started and rt >= float(tl["music_restart_at"]):
            self.retry_music_started = True
            self.app.music.start_battle_music(self.mode, start_offset=self.start_song_offset, restart=True)
            self._music_started_once = True
            self._music_paused_by_world = False

        if rt >= float(tl["done_at"]):
            self.state = "fight"
            self.retry_tl = None

    # ------------------------------------------------------------------
    # ПОБЕДА
    # ------------------------------------------------------------------
    def _enter_victory(self, reflected: bool = False, by_femboy: bool = False) -> None:
        if self.state == "victory":
            return
        if self.state == "retry":
            self.state = "fight"
        self.state = "victory"
        # Победа — один из концов боя, в котором срабатывает карта музея из кармана.
        self.flush_anime_museum_unlock("победа")
        self.victory_t = 0.0
        self.paused = False
        self.perf = None
        self.boss_hp = 0.0
        self.boss_stem = "shocked"
        self._victory_menu_visible = False
        self.finisher = None

        if self.roulette is not None:
            self.roulette.close("boss_defeated")
            self.roulette = None
        if self.tiktok is not None:
            self.tiktok.close("boss_defeated")
            self.tiktok = None

        self._sync_snow_prep_sound()
        self.app.sounds.stop_vhs_noise()
        self.app.sounds.stop_air_raid_hymn()
        self.app.sounds.stop_video_audio()
        self.app.sounds.stop_rezero()
        self.app.sounds.stop_synth_on(4)
        self._air_raid_running = False
        self.planes.clear()
        self.projectiles.clear()
        self.hazards.clear()

        self.app.music.stop()
        if getattr(self, "story_mode", False):
            # Сюжетный бой ничего не записывает в сохранения: никаких рекордов и достижений:
            self._award_battle_coins(win=True)  # нулевая сюжетная награда (без записи в профиль)
            self.fx.waves.append(_make_wave(self.boss_pos.x, self.boss_pos.y - 60, 340, 0.8, (255, 225, 110), 12))
            self.fx.explosion(self.boss_pos.x, self.boss_pos.y - 60, "frag", scale=1.8)
            self.emote_sys.clear()
            self._win_buttons = []
            self.state = "victory"
            self.victory_t = 0.0
            return
        cheated = bool(getattr(self, "cheats_used", False))
        if not cheated:
            self.app.profile.record_win(self.mode, self.battle_time, self.damage_taken)
            self.app.session.wins_this_session += 1

            if self.app.settings.get("difficulty", "normal") == "hard":
                self.app.achievements.grant("hard_win")
            if self.damage_taken <= 10.0:
                self.app.achievements.grant("no_hit_win")
            if self.battle_time < 75.0:
                self.app.achievements.grant("speed_win")
            if by_femboy or self.femboy_timer > 0:
                self.app.achievements.grant("femboy_kill")
            if reflected:
                self.app.achievements.grant("reflect_kill")
                self.app.profile.add_stat("reflect_kills", 1, save=False)
            if self.mana_spent_total <= 40.0 + 1e-6:
                self.app.achievements.grant("low_mana_win")
        # Монеты за победу: один раз, с проверкой читов внутри формулы.
        self._award_battle_coins(win=True)
        self.app.achievements.refresh(silent=False)

        self.fx.waves.append(_make_wave(self.boss_pos.x, self.boss_pos.y - 60, 340, 0.8, (255, 225, 110), 12))
        self.fx.explosion(self.boss_pos.x, self.boss_pos.y - 60, "frag", scale=1.8)
        self.app.sounds.play_synth("achievement", volume=1.0)
        self.emote_sys.clear()

        # Кнопки победы создаём заранее (как и раньше), но меню появляется только
        # через 5 секунд после эффекта добивания — до этого они не рисуются/не кликаются.
        self._win_buttons = [
            Button((290, 610, 370, 56), "Ещё разок в бой!", self._replay_after_win, style="primary", font_size=21, button_id="win_replay"),
            Button((700, 610, 290, 56), "В главное меню", lambda: self.app.return_to_main_menu(), font_size=20, button_id="win_menu"),
        ]
        # Финальный диалог победы убран по ТЗ: вместо него — музыкальное добивание.
        self.dialogue = None
        # Отменяем подкоп, чтобы игрок не «бежал» из ямы во время добивания.
        self.dig_timer = 0.0
        self._dig_enter_t = 0.0
        self.finisher = FinisherState(
            self,
            song_key=self.finisher_song_choice,
            rng=self.rng,
        )
        self.finisher.begin()
        # На финальной анимации добивания мем-звуки и фразы Сергея молчат —
        # звучит только песня добивания (мьют снимается в `enter()`/`leave()`).
        self._set_memes_muted(True)
        self.app.music.start_finisher_music(self.finisher.song_key, rng=self.rng)
        # Реальная длина файла песни: по ней таймлайн узнает конец песни
        # (плавный возврат цветов + ачивка «Ощутил ауру»).
        self.finisher.set_song_duration(getattr(self.app.music, "finisher_duration", 0.0))
        self._aura_achievement_done = False

    def _replay_after_win(self) -> None:
        self.app.start_battle(self.mode, skip_intro=True, start_song_offset=self.start_song_offset)

    def _on_victory_dialogue_done(self, info: dict) -> None:
        self._victory_dialogue_done = True

    def _update_finisher(self, dt: float, inp=None) -> None:
        """Обновляет таймлайн добивания (движение игрока, камера, осколки, меню)."""
        if self.finisher is None:
            return
        self.finisher.update(dt)
        self._victory_menu_visible = bool(self.finisher.menu_visible)
        # Песня добивания доиграла до конца, пока игрок сидел в меню победы, —
        # выдаём «Ощутил ауру» один раз за бой (при читах `grant` сам промолчит).
        if self.finisher.song_finished and not getattr(self, "_aura_achievement_done", False):
            self._aura_achievement_done = True
            if not getattr(self, "cheats_used", False):
                self.app.achievements.grant("aura_felt")

    def _update_victory(self, dt: float, inp) -> None:
        if getattr(self, "story_mode", False):
            self.victory_t += dt
            self.app.music.update(dt)
            if self.victory_t > 1.6 and getattr(self, "story_day1", None) is not None:
                self.app._story_fight_exit(self.story_day1, "win")
            return
        self.victory_t += dt
        self.app.music.update(dt)
        if self.finisher is not None:
            self._update_finisher(dt, inp)
            # До появления меню победы (через 5 с после эффекта) ввод не активен.
            if not self.finisher.menu_visible:
                return
        if getattr(self, "dialogue", None) is not None and self.dialogue.active:
            self.dialogue.update(dt, inp)
            return
        handle_buttons(self._win_buttons, self.app)

    def _draw_victory_overlay(self, surf: pygame.Surface) -> None:
        """Рисует экран победы; при первом появлении меню — с плавной анимацией всплытия/проявления."""
        fin = getattr(self, "finisher", None)
        if fin is not None and fin.menu_visible and not getattr(self, "story_mode", False):
            anim_t = float(fin.menu_anim_t)
            if anim_t < MENU_ANIM_DURATION:
                sw, sh = surf.get_size()
                layer = pygame.Surface((sw, sh), pygame.SRCALPHA)
                self._draw_victory_overlay_content(layer)
                p = max(0.0, min(1.0, anim_t / max(1e-6, MENU_ANIM_DURATION)))
                ease = 1.0 - (1.0 - p) ** 3
                alpha = int(round(255.0 * ease))
                slide = int(round((1.0 - ease) * MENU_ANIM_SLIDE))
                layer = apply_alpha_safe(layer, alpha)
                surf.blit(layer, (0, slide))
                return
        self._draw_victory_overlay_content(surf)

    def _draw_victory_overlay_content(self, surf: pygame.Surface) -> None:
        if getattr(self, "story_mode", False):
            fm = self.app.fonts
            draw_round_panel(surf, (220, 18, 840, 86), fill=(42, 34, 14), border=(255, 218, 96), radius=16, width=3, shadow=True)
            draw_text(surf, fm.current(30, bold=True), "СЕРГЕЙ ПОВЕРЖЕН!", (640, 28), (255, 228, 110), anchor="midtop")
            return
        fm = self.app.fonts
        a = self.app.assets
        dlg_active = bool(getattr(self, "dialogue", None) is not None and self.dialogue.active)

        # Золотая лента победы сверху — работает и поверх живого боя с конфетти, и отдельно от диалога (бокс диалога y=462..684):
        draw_round_panel(surf, (220, 18, 840, 86), fill=(42, 34, 14), border=(255, 218, 96), radius=16, width=3, shadow=True)
        draw_text(surf, fm.current(30, bold=True), "ПОБЕДА! СЕРГЕЙ ПОВЕРЖЕН!", (640, 28), (255, 228, 110), anchor="midtop")
        mode_cap = "«Сергей + Аня» сдался — помидоры отменяются!" if self.mode == MODE_ANYA else "«Сергей + Фам Суль» отыгран до конца — бар закрывается!"
        draw_text(surf, fm.current(14), mode_cap, (640, 72), (255, 244, 214), anchor="midtop")

        if dlg_active:
            # Пока идёт финальный диалог, его окно занимает низ (y=462..720), поэтому кнопки выбора пока не рисуем!
            return

        panel = pygame.Rect(96, 122, 1088, 470)
        draw_round_panel(surf, panel, fill=(24, 28, 46), border=(120, 220, 255), radius=20, width=3, shadow=True)
        win_cap = "димас ботяра победил — отличный файт!"
        draw_text(surf, fit_font_v(fm, win_cap, 22, panel.w - 60, bold=True),
                  win_cap, (panel.centerx, panel.y + 16), (160, 236, 255), anchor="midtop")

        diff_txt = DIFFICULTY_LABELS.get(self.app.settings.get("difficulty", "normal"), "Честный «67»")
        stats_cards = [
            ("Время боя", format_clock_battle(self.battle_time), (255, 222, 128)),
            ("Получено урона", f"{int(round(self.damage_taken))}", (255, 146, 162)),
            ("Потрачено маны", f"{int(round(self.mana_spent_total))}", (128, 214, 255)),
            ("Сложность", diff_txt, (255, 180, 240)),
            ("Попыток в сессии", f"{int(self.app.profile.stat('battles_started'))} боёв", (188, 244, 170)),
            # Урон ИМЕННО за этот бой (фактически снятые HP Сергея), а не накопительная
            # статистика профиля за всю карьеру — иначе здесь всплывали десятки тысяч.
            ("Урон нанесён", f"{int(round(float(getattr(self, 'damage_dealt', 0.0))))}", (255, 226, 128)),
        ]
        for i, (k, v, col) in enumerate(stats_cards):
            cx_i, row_i = i % 3, i // 3
            cr = pygame.Rect(126 + cx_i * 350, panel.y + 58 + row_i * 96, 330, 86)
            draw_round_panel(surf, cr, fill=(18, 22, 38), border=(70, 92, 138), radius=12, width=1, shadow=False)
            draw_text(surf, fm.current(14), k, (cr.centerx, cr.y + 9), (186, 204, 236), anchor="midtop")
            draw_text(surf, fit_font_v(fm, v, 22, cr.w - 20, bold=True), v, (cr.centerx, cr.y + 39), col, anchor="midtop")

        draw_text_lines(surf, fm.current(15), "Сергей повержен! Посмотри статистику боя, забери монеты и выбери, как продолжить — ниже в меню:",
                        (panel.x + 34, panel.y + 252), panel.w - 68, color=(236, 242, 255), line_height=22, max_lines=2)

        # Награда красными монетами за победу — с разбивкой «за что дали».
        # Плашка выше (78 px), чтобы заголовок, баланс и две строки разбивки
        # шли ровными рядами без наложений; нижняя полоса панели под призыв и
        # плашку читов начинается ниже неё.
        draw_coin_reward_panel(
            surf, pygame.Rect(panel.x + 146, panel.y + 302, panel.w - 180, 78),
            getattr(self, "_coin_reward", None), fm, max_lines=2)

        # В нижней свободной полосе панели: стикер Сергея слева и чёткая строка-призыв РЯДОМ с ним на одной высоте:
        si = a.sergey.get("areyouserious") or a.sergey.get("tryingnottolaugh") or a.sergey.get("chill2")
        if si is not None:
            sc = min(112.0 / max(1, si.get_width()), 112.0 / max(1, si.get_height()))
            im2 = get_smooth_scaled(si, (max(1, int(si.get_width() * sc)), max(1, int(si.get_height() * sc))))
            surf.blit(im2, im2.get_rect(midbottom=(panel.x + 76, panel.bottom - 16)))
        f_fp = fit_font_v(fm, "Финал победы — жми «Ещё разок в бой!» или выбирай главное меню!", 16, panel.w - 230, bold=True)
        has_cheats = getattr(self, "cheats_used", False)
        prompt_y = panel.bottom - 72 if has_cheats else panel.bottom - 40
        draw_text(surf, f_fp, "Финал победы — жми «Ещё разок в бой!» или выбирай главное меню!", (panel.x + 146, prompt_y), (255, 218, 136), anchor="midleft")
        if has_cheats:
            ch_v = pygame.Rect(panel.x + 146, panel.bottom - 50, 430, 34)
            draw_round_panel(surf, ch_v, fill=(56, 20, 26), border=(255, 108, 114), radius=10, width=2, shadow=False)
            draw_text(surf, fm.current(13, bold=True), "Читы: без достижений и рекордов", ch_v.center, (255, 156, 156), anchor="center")
        draw_buttons(surf, self._win_buttons, self.app)

    def _build_pause_buttons(self) -> None:
        from game.ui.pause_menu import make_pause_buttons
        if getattr(self, "story_mode", False):
            self._pause_buttons = make_pause_buttons(
                [self._resume_from_pause, self._restart_story_fight, self._open_settings_from_pause,
                 lambda: self.app._story_fight_exit(self.story_day1, "abort")],
                ["Продолжить бой  [Esc]", "Начать бой заново", "Настройки", "Прервать и на участок"],
                ["pause_resume", "pause_restart_story", "pause_settings", "pause_story_exit"])
            return
        self._pause_buttons = make_pause_buttons(
            [self._resume_from_pause, self._restart_fight_from_pause, self._open_settings_from_pause,
             lambda: self.app.return_to_main_menu()],
            ["Продолжить бой  [Esc]", "Начать бой заново",
             "Настройки и управление (ЦФЫВ!)", "В главное меню (выйти из боя)"],
            ["pause_resume", "pause_restart", "pause_settings", "pause_menu"])

    def _pause_volume(self):
        from game.ui.pause_menu import PauseVolume
        vol = getattr(self, "_pause_volume_row", None)
        if vol is None:
            vol = PauseVolume(self.app)
            self._pause_volume_row = vol
        return vol

    def _resume_from_pause(self) -> None:
        self.paused = False
        self.app.music.resume()
        self.app.sounds.resume_battle_audio()
        self._music_paused_by_world = False

    def _restart_fight_from_pause(self) -> None:
        self.app.start_battle(self.mode, skip_intro=True, start_song_offset=self.start_song_offset, retry=True)

    def _restart_story_fight(self) -> None:
        if getattr(self, "story_day1", None) is not None:
            self.app.start_story_fight(self.story_day1, day=int(getattr(self, "story_day", 1) or 1))

    def _open_settings_from_pause(self) -> None:
        self.paused = True
        self.app.open_settings_overlay(origin=self)

    def _update_pause_buttons(self) -> None:
        if not self._pause_buttons:
            self._build_pause_buttons()
        handle_buttons(self._pause_buttons, self.app)
        self._pause_volume().handle()

    # ==================================================================
    # РИСОВАНИЕ БОЯ
    # ==================================================================
    def draw(self, surf: pygame.Surface) -> None:
        self.camera.setup_surface(surf)
        if self._world_freeze_active():
            # Пауза: мир и HUD не меняются, поэтому их кадр берём из кэша (анимации на паузе стоят).
            key = self._world_freeze_key(surf)
            fz = getattr(self, "_world_freeze", None)
            if fz is not None and fz["key"] == key:
                surf.blit(fz["surf"], (0, 0))
                _restore_native_snapshot(surf, fz["nt"])
                self._draw_state_layers(surf, hud_done=True)
            else:
                self._draw_world(surf)
                self._draw_hud(surf)   # в бою без смерти/победы HUD рисуется сразу после мира — входит в кэш
                self._world_freeze = {"key": key, "surf": surf.copy(), "nt": _snapshot_native(surf)}
                try:   # диагностика: чёрный кэш мира на паузе видно по средней яркости
                    from game.core.logger import get_logger
                    _avg = pygame.transform.average_color(self._world_freeze["surf"])[:3]
                    get_logger().info(f"Кэш мира на паузе: средний цвет {tuple(int(c) for c in _avg)}, размер {surf.get_size()}", tag="BATTLE")
                except Exception:
                    pass
                self._draw_state_layers(surf, hud_done=True)
        else:
            self._world_freeze = None
            if self.finisher is not None and self.finisher.bw_active:
                # Бело-чёрный мир добивания (обычный или инвертированный на 0.2 с).
                self.finisher.draw_world(surf)
            else:
                self._draw_world(surf)
            self._draw_state_layers(surf, hud_done=False)

    def _world_freeze_active(self) -> bool:
        """Кэш мира только в обычной паузе боя (без рулетки, ТикТока и диалога)."""
        if not self.paused or self.state != "fight" or self.roulette is not None or self.tiktok is not None:
            return False
        if os.environ.get("ARENA_WORLD_FREEZE") != "1":   # по умолчанию кэш мира выключен (стабильнее на Linux/Wayland)
            return False
        dlg = getattr(self, "dialogue", None)
        return not (dlg is not None and dlg.active)

    def _world_freeze_key(self, surf: pygame.Surface) -> tuple:
        cam = self.camera
        ov = active_overlay_for(surf)
        ov_size = ov.surf.get_size() if ov is not None and ov.surf is not None else None
        return (
            surf.get_size(),
            json.dumps(self.app.settings.data, sort_keys=True, default=str),
            self.mode, self.state,
            round(float(cam.zoom), 6), tuple(cam.offset), tuple(cam.center),
            tuple(self.player_pos), tuple(self.boss_pos), tuple(self.companion_pos),
            ov_size,
        )

    def _draw_world(self, surf: pygame.Surface) -> None:
        """Арена, персонажи, снаряды и HUD (всё, что стоит на паузе)."""
        sw, sh = surf.get_size()
        cam = self.camera
        cam.setup_surface(surf)

        # 1. Та же трава ПО ВСЕМУ МИРУ (вне круга арены — бесшовная плитка, #2),
        #    затем круг арены (без плоской заливки за пределами круга):
        a_grass = getattr(self.app.assets, "grass_base", None)
        if a_grass is None:
            a_grass = (getattr(self.app.assets, "grass_chunks", [None]) or [None])[0]
        draw_grass_everywhere(surf, cam, a_grass, self._grass_tile_cache)
        self.arena.draw_ground(surf, cam, clear=False)
        # Забор: дальняя (верхняя) сторона — ПОД актёрами, как на участке (#11):
        draw_fence(surf, cam, edges="back")
        # Дорожка арена→дом = зона сдачи (юг) — как на участке; ПОД актёрами:
        draw_path(surf, cam)
        # Красный хитбокс зоны сдачи (проявляется, когда игрок подошёл близко):
        self._draw_surrender_zone_hint(surf)
        # Цветы и трава, разбросанные по всей арене, — слоем на земле (под актёрами):
        self.arena.meadow_layer.draw(surf, cam, self.time)
        draw_house(surf, cam, smoke_t=self.time, with_path=False)
        draw_basement(surf, cam, locked=True)
        draw_shed(surf, cam, smoke_t=self.time)
        draw_basin(surf, cam, t=self.time)

        # 2. Наземные лужи и телеграфы (риски падения бомб/бургеров/ракет/помидор):
        self._draw_ground_hazards(surf)
        self._draw_chess_board(surf)

        # Кратеры от взрывов на траве:
        self.fx.draw_ground_fx(surf, cam)
        self._draw_blink_range(surf)

        # Радужное кольцо на земле вокруг димаса во время дропа Фам Суль:
        if self.mode == MODE_FAMSUL and in_drop(self._song_pos()) and self.state == "fight":
            self._draw_drop_rainbow_ring(surf)

        # 3. Подбираемые зелья маны и сердечки + карты старого музея из кармана Сергея:
        self._draw_pickups(surf)
        self._draw_anime_maps(surf)
        self._draw_virus_coins(surf)

        # 4. Собираем объекты глубины по Y (деревья/ящики/компаньонка/Сергей/димас) и рисуем:
        self._last_vlad_rect = None
        self._last_vlad_right_rect = None
        self._last_vlad_label_rect = None
        self._last_player_tag_rect = None
        self._draw_depth_sorted_actors(surf)
        # Ближняя сторона забора — ПОВЕРХ актёров (как на участке, #11):
        draw_fence(surf, cam, edges="front")

        # 5. Лазеры из стикера поверх силуэтов (из его точных глаз), телеграфы лучей и атак:
        self._draw_beams_and_telegraphs(surf)

        # 6. Снаряды в воздухе:
        self._draw_projectiles(surf)

        # 7. Наземные активные бомбы/бочки TNT/фосфор/огонь в воздухе/на земле:
        self._draw_hazard_bodies(surf)

        # Звуковые волны Влада летят над актёрами прямо в Сергея:
        self._draw_vlad_waves(surf)

        # 8. Эффекты и вспышки от FXManager:
        self.fx.draw_world(surf, cam, self.app.fonts)
        if self.app.settings.get("show_damage_numbers", True):
            self.fx.draw_damage_numbers(surf, cam, self.app.fonts, avoid_rects=self._top_ui_rects(surf))

        # 9. Самолёты авианалёта в небе (над бомбами и землёй, с тенями на траве):
        self._draw_planes(surf)

        self._draw_rain(surf)

        # Окно вируса-вымогателя — экранный элемент поверх мира (бой при этом НЕ на паузе!).
        self._draw_virus_window(surf)

        # Дозер — экранный смайлик ПОВЕРХ мира и окна вируса-вымогателя (кусты/деревья/актёры и шифровальщик уже нарисованы):
        self._draw_dozer(surf)

        # 10. Эмоции мира и экрана рисует `app.draw` единым проходом (чтобы не дублировать!):

        # 11. Реплики в пузырях над головами — только в живом бою (при смерти цитата звучит в большой плашке, при победе — в диалоге):
        if self.state == "fight":
            self._draw_bubbles(surf)


        # Оптическое искажение только мира: шкалы и меню остаются читаемыми.
        if self.state == "fight" and self.mode == MODE_FAMSUL and self.sobriety <= 80:
            self._draw_sobriety_effect(surf)


    def _draw_state_layers(self, surf: pygame.Surface, hud_done: bool = False) -> None:
        """Слои состояния (смерть, победа, пауза, рулетка, ТикТок, вспышки) — рисуются каждый кадр."""
        sw, sh = surf.get_size()
        # 12. Слои состояния боя:
        if self.state == "dead":
            self._draw_death_screen(surf)
        elif self.state == "retry":
            if self.retry_tl is not None:
                wa = white_alpha_at(self.retry_t, self.retry_tl)
                if wa > 0:
                    white = pygame.Surface((sw, sh))
                    white.fill((255, 255, 255))
                    white.set_alpha(wa)
                    surf.blit(white, (0, 0))

                if self.retry_respawned:
                    # HUD проявляется поверх белого блика на отдельном слое: панели не проваливаются
                    # в чёрный при появлении, а короткая холодная подсветка плавно возвращает обычные цвета.
                    ui_alpha = retry_ui_alpha_at(self.retry_t, self.retry_tl)
                    if ui_alpha >= 255:
                        self._draw_hud(surf)
                    elif ui_alpha > 0:
                        hud = pygame.Surface((sw, sh), pygame.SRCALPHA)
                        self._draw_hud(hud)
                        glow = retry_ui_glow_at(self.retry_t, self.retry_tl)
                        if glow > 0:
                            hud.fill((glow // 3, glow // 2, glow, 0), special_flags=pygame.BLEND_RGB_ADD)
                        hud = apply_alpha_safe(hud, ui_alpha)
                        surf.blit(hud, (0, 0))
        elif self.state == "victory":
            # Пока идёт добивание (до 5 с после эффекта), меню победы ещё не появилось:
            # на экране только мир/осколки. После появления меню мир остаётся ч/б.
            if self.finisher is None or self.finisher.menu_visible:
                self._draw_victory_overlay(surf)
            if getattr(self, "dialogue", None) is not None and self.dialogue.active:
                self.dialogue.draw(surf)
        else:
            if not hud_done:
                self._draw_hud(surf)
            if self.paused:
                self._draw_pause_overlay(surf)
            if self.surrender_ask:
                self._draw_surrender_confirm(surf)

        # Уведомления и дропы — в свободном поле сверху, но ТОЛЬКО когда не открыты рулетка, ТикТок и пауза!
        if (self.state == "fight" and self.roulette is None and self.tiktok is None
                and not self.paused and not self.surrender_ask):
            self.fx.draw_notices(surf, self.app.fonts, y_base=104)

        # Мини-игра рулетки / ТикТок — поверх всего боя, но под белой вспышкой смерти/салюта:
        if self.roulette is not None and not self.roulette.closed and self.state == "fight":
            self.roulette.draw(surf)
        if self.tiktok is not None and self.state == "fight":
            self.tiktok.draw(surf)

        # Вспышка селфи Сергея (не резкая при reduce_flashes):
        if self.blind_flash > 0 and self.state == "fight":
            a_val = int(185 * min(1.0, self.blind_flash))
            if self.app.settings.get("reduce_flashes", False):
                a_val //= 3
            bl = pygame.Surface((sw, sh), pygame.SRCALPHA)
            bl.fill((235, 248, 255, a_val))
            surf.blit(bl, (0, 0))

    def _draw_sobriety_effect(self, surf):
        s = self.sobriety
        w, h = surf.get_size()
        reduce = bool(self.app.settings.get("reduce_flashes", False))
        if s <= 65 or s <= 55:
            scratch = getattr(self, "_sobriety_scratch", None)
            if scratch is None or scratch.get_size() != (w, h) or scratch.get_bitsize() != surf.get_bitsize():
                scratch = pygame.Surface((w, h), 0, surf)
                self._sobriety_scratch = scratch
            scratch.blit(surf, (0, 0))
            if s <= 65:
                strength = 4 if s > 40 else 9
                for y in range(0, h, 24):
                    offset = int(math.sin(y * 0.018 + self.time * 2.2) * strength)
                    if offset >= 0:
                        if offset < w:
                            surf.blit(scratch, (offset, y), (0, y, w - offset, min(24, h - y)))
                    else:
                        if -offset < w:
                            surf.blit(scratch, (0, y), (-offset, y, w + offset, min(24, h - y)))
            if s <= 55:
                # Переиспользуем отдельный буфер для ghost (если нужен wave+ghost):
                if s <= 65:
                    ghost = getattr(self, "_sobriety_ghost", None)
                    if ghost is None or ghost.get_size() != (w, h) or ghost.get_bitsize() != surf.get_bitsize():
                        ghost = pygame.Surface((w, h), 0, surf)
                        self._sobriety_ghost = ghost
                    ghost.blit(surf, (0, 0))
                else:
                    ghost = scratch
                ghost.set_alpha(55 if s > 15 else 70)
                if w > 8:
                    surf.blit(ghost, (8, 0), pygame.Rect(0, 0, w - 8, h))
                    if s <= 15:
                        surf.blit(ghost, (0, 0), pygame.Rect(8, 0, w - 8, h))
        alpha = 38 if s > 70 else 65 if s > 50 else 90 if s > 30 else 112 if s > 25 else 140
        if reduce:
            alpha = min(alpha, 30)
        tint_cache = getattr(self, "_sobriety_tint_cache", None)
        if tint_cache is None:
            tint_cache = {}
            self._sobriety_tint_cache = tint_cache
        tkey = (w, h, alpha)
        tint = tint_cache.get(tkey)
        if tint is None:
            tint = pygame.Surface((w, h), pygame.SRCALPHA)
            tint.fill((170, 72, 154, alpha))
            if len(tint_cache) >= 12:
                tint_cache.clear()
            tint_cache[tkey] = tint
        surf.blit(tint, (0, 0))
        if s <= 30:
            bloom_a = 15 if reduce else 65
            bloom_cache = getattr(self, "_sobriety_bloom_cache", None)
            if bloom_cache is None:
                bloom_cache = {}
                self._sobriety_bloom_cache = bloom_cache
            bkey = (w, h, bloom_a)
            strips = bloom_cache.get(bkey)
            if strips is None:
                bloom = pygame.Surface((w, h), pygame.SRCALPHA)
                pygame.draw.ellipse(bloom, (255, 180, 225, bloom_a), (-120, -100, w + 240, h + 200), 40)
                bbox = bloom.get_bounding_rect()
                # Максимальный вписанный прямоугольник полностью прозрачных пикселей вокруг центра:
                cx, cy = w // 2, h // 2
                rx = max(0, w // 2 - 40)
                ry = max(0, h // 2 - 40)
                inner = pygame.Rect(0, 0, 0, 0)
                if bbox.w > 0 and bbox.h > 0 and rx > 40 and ry > 40:
                    cand = pygame.Rect(cx - rx, cy - ry, rx * 2, ry * 2)
                    while cand.w > 80 and cand.h > 80:
                        if not pygame.surfarray.array_alpha(bloom.subsurface(cand)).any():
                            inner = cand
                            break
                        cand.inflate_ip(-40, -24)
                if inner.w > 0 and inner.h > 0:
                    rects = [
                        pygame.Rect(0, 0, w, inner.top),
                        pygame.Rect(0, inner.bottom, w, h - inner.bottom),
                        pygame.Rect(0, inner.top, inner.left, inner.h),
                        pygame.Rect(inner.right, inner.top, w - inner.right, inner.h),
                    ]
                    strips = [(bloom.subsurface(rr).copy(), (rr.x, rr.y)) for rr in rects if rr.w > 0 and rr.h > 0]
                else:
                    strips = [(bloom, (0, 0))]
                if len(bloom_cache) >= 8:
                    bloom_cache.clear()
                bloom_cache[bkey] = strips
            for strip_s, pos_s in strips:
                surf.blit(strip_s, pos_s)


    # ------------------------------------------------------------------
    def _draw_ground_hazards(self, surf: pygame.Surface) -> None:
        cam = self.camera
        cz = float(getattr(cam, "zoom", 1.0)) or 1.0
        sw, sh = surf.get_size()

        rush = self.anya_rush if self.state == "fight" else None
        if rush is not None and rush["phase"] in ("windup", "dash"):
            trail = getattr(self, "_rush_trail_buf", None)
            if trail is None or trail.get_size() != (sw, sh):
                trail = pygame.Surface((sw, sh), pygame.SRCALPHA)
                self._rush_trail_buf = trail
            else:
                trail.fill((0, 0, 0, 0))
            if rush["phase"] == "windup":
                start, end = rush["start"], rush["end"]
                x1, y1 = cam.world_to_screen_xy(start.x, start.y - 24.0)
                x2, y2 = cam.world_to_screen_xy(end.x, end.y - 24.0)
                pygame.draw.line(trail, (255, 62, 142, 46), (x1, y1), (x2, y2), max(8, int(112 * cam.zoom)))
                pygame.draw.line(trail, (255, 104, 174, 225), (x1, y1), (x2, y2), max(2, int(4 * cam.zoom)))
                direction = pygame.Vector2(end) - pygame.Vector2(start)
                if direction.length_squared() > 1.0:
                    direction.normalize_ip()
                    normal = pygame.Vector2(-direction.y, direction.x)
                    distance = pygame.Vector2(end).distance_to(pygame.Vector2(start))
                    for along in range(38, int(distance), 82):
                        mark = pygame.Vector2(start) + direction * along
                        ma = cam.world_to_screen_xy(mark.x - normal.x * 15, mark.y - normal.y * 15)
                        mb = cam.world_to_screen_xy(mark.x + normal.x * 15, mark.y + normal.y * 15)
                        pygame.draw.line(trail, (255, 229, 244, 225), ma, mb, 2)
                pygame.draw.circle(trail, (255, 132, 190, 220), (int(x2), int(y2)), max(4, int(8 * cam.zoom)), 2)
            else:
                pos = pygame.Vector2(self.companion_pos)
                tail = pos - pygame.Vector2(rush["direction"]) * 112.0
                x1, y1 = cam.world_to_screen_xy(tail.x, tail.y - 24.0)
                x2, y2 = cam.world_to_screen_xy(pos.x, pos.y - 24.0)
                pygame.draw.line(trail, (255, 74, 152, 68), (x1, y1), (x2, y2), max(8, int(54 * cam.zoom)))
                pygame.draw.line(trail, (255, 186, 222, 220), (x1, y1), (x2, y2), max(2, int(5 * cam.zoom)))
            surf.blit(trail, (0, 0))

        for hz in self.hazards:
            k = hz["kind"]
            if k == "gas":
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                r = int(hz["r"] * cam.zoom)
                warning = hz["t"] < hz["warn_dur"]
                if warning:
                    pygame.draw.ellipse(surf, (210, 245, 110), (sx - r, sy - r // 2, r * 2, r), 3)
                    draw_text(surf, self.app.fonts.current(13, bold=True), "ГАЗ!", (sx, sy), (225, 255, 150), anchor="center", outline=2)
                else:
                    cloud = pygame.Surface((r * 2 + 20, r + 50), pygame.SRCALPHA)
                    pygame.draw.ellipse(cloud, (118, 166, 48, 135), (10, 25, r * 2, r))
                    for i in range(5):
                        x = r + 10 + int(math.sin(self.time * 1.4 + i * 1.8) * r * 0.55)
                        y = 25 + r // 2 + int(math.cos(self.time * 1.1 + i * 2) * r * 0.18)
                        pygame.draw.circle(cloud, (165, 204, 72, 130), (x, y), max(6, r // 4))
                    surf.blit(cloud, (sx - r - 10, sy - r // 2 - 25))

            elif k == "lightning":
                if hz["struck"]:
                    continue
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                rx = int(hz["r"] * cz)
                prg = hz["t"] / hz["warn_dur"]
                draw_ellipse_reticle(surf, sx, sy, rx, int(rx * 0.62), (70, 150, 255),
                                     border_color=(190, 230, 255), fill_alpha=64, progress=prg,
                                     cross_mode="plus", blink=(prg > 0.75 and int(self.time * 20) % 2 == 0))

            elif k == "snow":
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                rx = int(hz["r"] * cz)
                ry = int(rx * 0.62)
                if hz["phase"] == "snow":
                    drift = get_puddle_sprite("snow", rx, 0.62, int(hz["x"] * 7 + hz["y"] * 13))
                    surf.blit(drift, drift.get_rect(center=(sx, sy)))
                else:
                    prg = min(1.0, hz["t"] / SNOW_PREP) if hz["phase"] == "mark" else 1.0
                    draw_ellipse_reticle(surf, sx, sy, rx, ry, (255, 255, 255), border_color=(255, 255, 255),
                                         fill_alpha=70, progress=prg, cross_mode="none")

            elif k == "lemon":
                if hz["t"] < 0:  # телеграф: красное пульсирующее кольцо, лужи ещё нет
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    rx = int(hz["r"] * cz)
                    ry = int(rx * 0.62)
                    pulse = 0.5 + 0.5 * math.sin(self.time * 12.0)
                    draw_ground_ellipse(surf, sx, sy, rx, ry, (255, 110, 60, int(70 + 60 * pulse)),
                                        border=(255, 200, 90), bw=3)
                    pygame.draw.ellipse(surf, (255, 170, 90), (sx - rx, sy - ry, rx * 2, ry * 2), 2)
                    draw_text(surf, self.app.fonts.current(14, bold=True), "ЛИМОН!", (sx, sy - 8),
                              (255, 214, 120), anchor="center", outline=2)
                    continue
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                rx = int(hz["r"] * cz)
                ry = int(rx * 0.62)
                puddle = get_puddle_sprite("lemon", rx, 0.62, int(hz["x"] * 7 + hz["y"] * 13))
                surf.blit(puddle, puddle.get_rect(center=(sx, sy)))
                # Живые пузырьки кислоты:
                for j, (ox, oy) in enumerate(((-28, -8), (28, 8), (4, -20))):
                    b_r = 4 + int(2.5 * (0.5 + 0.5 * math.sin(self.time * 5.0 + j * 1.9)))
                    pygame.draw.circle(surf, (255, 252, 195), (sx + ox, sy + int(oy * 0.7)), b_r, 1)
                draw_text(surf, self.app.fonts.current(14, bold=True), "ЛИМОН", (sx, sy - 8), (92, 86, 14), anchor="center")

            elif k == "lemonade":
                # Лимонадный потоп: сначала красный телеграф-предупреждение, потом огромная лужа:
                if hz["t"] < 0:
                    continue
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                rx = int(hz["r"] * cz)
                ry = int(rx * 0.62)
                if hz["t"] < hz["warn_dur"]:
                    draw_ellipse_reticle(
                        surf, sx, sy, rx, ry, (255, 140, 48),
                        border_color=(255, 214, 108), fill_alpha=58,
                        progress=hz["t"] / max(0.05, hz["warn_dur"]), cross_mode="none",
                    )
                    draw_text(surf, self.app.fonts.current(14, bold=True), "ЛИМОНАД!", (sx, sy - 8), (255, 224, 138), anchor="center", outline=2)
                else:
                    puddle = get_puddle_sprite("lemonade", rx, 0.62, int(hz["x"] * 5 + hz["y"] * 11))
                    surf.blit(puddle, puddle.get_rect(center=(sx, sy)))
                    # Газированные пузырьки поднимаются и лопаются по всей луже:
                    for j, (ox, oy) in enumerate(((-74, -22), (68, 22), (8, -46), (-36, 30), (96, -28), (-16, -12))):
                        bx_ = sx + int(ox * rx / 175.0)
                        by_ = sy + int(oy * ry / 110.0) - int((self.time * 18.0 + j * 13.0) % 10)
                        br = 5 + (j % 3) * 2
                        pygame.draw.circle(surf, (255, 248, 172), (bx_, by_), br, 2)
                        pygame.draw.circle(surf, (255, 255, 232), (bx_ - 2, by_ - 2), max(1, br // 3))
                    draw_text(surf, self.app.fonts.current(15, bold=True), "ЛИМОНАД −ТРЕЗВОСТЬ", (sx, sy - 10), (104, 88, 10), anchor="center")

            elif k == "countdown_slam":
                # Крупное золотое кольцо и цифры 3 → 2 → 1, затем ударная волна:
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                rx = max(1, int(hz["r"] * cam.zoom))
                ry = max(1, int(rx * 0.62))
                if hz.get("exploded"):
                    age = max(0.0, hz["t"] - hz["warn_dur"])
                    ring_r = max(8, int(rx * (0.35 + age * 2.1)))
                    pygame.draw.ellipse(surf, (255, 226, 116),
                                        (sx - ring_r, sy - int(ring_r * 0.62), ring_r * 2, int(ring_r * 1.24)), 4)
                else:
                    prg = max(0.0, min(1.0, hz["t"] / max(0.05, hz["warn_dur"])))
                    draw_ellipse_reticle(
                        surf, sx, sy, rx, ry, (255, 148, 36),
                        border_color=(255, 230, 120), fill_alpha=56,
                        progress=prg, cross_mode="plus", blink=(prg > 0.78 and int(self.time * 20) % 2 == 0),
                    )
                    draw_text(surf, self.app.fonts.current(42, bold=True), str(hz["count"]),
                              (sx, sy - ry - 24), (255, 246, 190), anchor="center", outline=4)

            elif k == "anya_zone_control":
                if hz["t"] < 0.0:
                    continue
                warning = hz["t"] < hz["warn_dur"]
                pulse = 0.5 + 0.5 * math.sin(self.time * 14.0)
                lanes = pygame.Surface((sw, sh), pygame.SRCALPHA)
                width = max(6, int(hz["width"] * cam.zoom))
                if warning:
                    fill = (255, 58, 150, int(26 + 22 * pulse))
                    edge = (255, 106, 182, 225)
                else:
                    fill = (255, 48, 128, int(62 + 34 * pulse))
                    edge = (255, 224, 244, 235)
                for start, end in self._anya_zone_segments(hz):
                    x1, y1 = cam.world_to_screen_xy(start.x, start.y)
                    x2, y2 = cam.world_to_screen_xy(end.x, end.y)
                    pygame.draw.line(lanes, fill, (x1, y1), (x2, y2), width)
                    pygame.draw.line(lanes, edge, (x1, y1), (x2, y2), max(2, int(3 * cam.zoom)))
                    if warning:
                        dx, dy = x2 - x1, y2 - y1
                        length = max(1.0, math.hypot(dx, dy))
                        ux, uy = dx / length, dy / length
                        for along in range(0, int(length), max(30, int(54 * cam.zoom))):
                            stop = min(length, along + max(10, int(19 * cam.zoom)))
                            pygame.draw.line(lanes, (255, 241, 250, 235),
                                             (int(x1 + ux * along), int(y1 + uy * along)),
                                             (int(x1 + ux * stop), int(y1 + uy * stop)), max(2, int(3 * cam.zoom)))
                surf.blit(lanes, (0, 0))

            elif k == "tomato_stain":
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                rr = int(hz["r"] * cz)
                splat = get_puddle_sprite("tomato_stain", rr, 0.55, int(hz["x"] * 9 + hz["y"] * 7))
                surf.blit(splat, splat.get_rect(center=(sx, sy)))

            elif k == "tomato_drop":
                if hz["t"] >= 0:
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    prg = min(1.0, hz["t"] / max(0.1, hz["dur"]))
                    rr = int(hz["r"] * cz)
                    # Красный телеграф круга падения:
                    draw_ground_ellipse(surf, sx, sy, rr, int(rr * 0.58), (255, 50, 60, ), border=None, bw=0)
                    pygame.draw.ellipse(surf, (255, 120, 110), (sx - rr, sy - int(rr * 0.58), rr * 2, int(rr * 1.16)), width=3)
                    inner = int(rr * prg)
                    if inner > 3:
                        pygame.draw.ellipse(surf, (232, 60, 60), (sx - inner, sy - int(inner * 0.58), inner * 2, max(2, int(inner * 1.16))))

            elif k == "burger":
                if hz["t"] >= -0.3 and not hz.get("exploded"):
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    rr = int(hz["r"] * cz)
                    prg = max(0.0, min(1.0, hz["t"] / hz["fall_dur"]))
                    draw_ground_ellipse(surf, sx, sy, rr, int(rr * 0.56), (232, 92, 54), border=(255, 210, 110), bw=3)
                    # Тень растёт по мере сближения бургера с травой:
                    shr = max(8, int(rr * (0.25 + 0.65 * prg)))
                    draw_ground_ellipse(surf, sx, sy, shr, max(4, int(shr * 0.48)), (90, 40, 28), border=None, bw=0)

            elif k in ("bomb", "plane_bomb"):
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                rr = int(hz["r"] * cz)
                is_cluster = bool(hz.get("cluster"))
                col = (255, 168, 42) if is_cluster else ((255, 66, 72) if k == "bomb" else (255, 118, 44))
                b_col = (255, 240, 140) if is_cluster else (255, 222, 168)
                z = max(0.0, float(hz.get("z", 0.0)))
                z_max = 620.0 if is_cluster else 560.0
                prg = max(0.0, min(1.0, 1.0 - z / z_max))
                draw_ellipse_reticle(
                    surf, sx, sy, rr, int(rr * 0.55), col,
                    border_color=b_col, fill_alpha=54, progress=prg,
                    cross_mode="plus", blink=(prg > 0.80 and int(self.time * 22) % 2 == 0),
                )
                if z > 10:
                    shr = max(7, int(10 + 18 * prg))
                    draw_ground_ellipse(surf, sx, sy, shr, max(4, int(shr * 0.48)), (50, 20, 20), border=None, bw=0)

            elif k == "phosphor_bomb":
                if not hz.get("exploded"):
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    rr = int(hz["r"] * cz)
                    prg = min(1.0, hz["t"] / max(0.1, hz["warn_dur"]))
                    draw_ellipse_reticle(
                        surf, sx, sy, rr, int(rr * 0.58), (118, 242, 128),
                        border_color=(225, 255, 208), fill_alpha=60,
                        progress=prg, cross_mode="x", blink=(prg > 0.78 and int(self.time * 20) % 2 == 0),
                    )

            elif k == "fire":
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                rr = int(hz["r"] * cz)
                ember = pygame.Surface((rr * 2 + 12, int(rr * 1.1) + 12), pygame.SRCALPHA)
                ec_x, ec_y = rr + 6, int(rr * 0.55) + 6
                pygame.draw.ellipse(ember, (255, 92, 18, 92), (4, 4, rr * 2 + 4, int(rr * 1.1) + 4))
                pygame.draw.ellipse(ember, (150, 38, 12, 140), (10, 8, rr * 2 - 8, int(rr * 1.1) - 4))
                pygame.draw.ellipse(ember, (255, 178, 56, 175), (10, 8, rr * 2 - 8, int(rr * 1.1) - 4), 2)
                surf.blit(ember, (sx - ec_x, sy - ec_y))

            elif k == "tnt":
                if not hz.get("exploded"):
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    rr = int(hz["r"] * cz)
                    prg = min(1.0, hz["t"] / max(0.1, hz["fuse"]))
                    # Честная КРУГЛАЯ зона взрыва TNT (вместо сплюснутого овала внутри круга):
                    pad = 8
                    ts = pygame.Surface((rr * 2 + pad * 2, rr * 2 + pad * 2), pygame.SRCALPHA)
                    tc = rr + pad
                    pygame.draw.circle(ts, (240, 48, 56, 42), (tc, tc), rr)
                    inner = int(rr * prg)
                    if inner > 4:
                        pygame.draw.circle(ts, (255, 86, 56, int(60 + 55 * prg)), (tc, tc), inner)
                        pygame.draw.circle(ts, (255, 224, 150, 195), (tc, tc), inner, 2)
                    bc = (255, 245, 190, 245) if (prg > 0.72 and int(self.time * 24) % 2 == 0) else (255, 118, 118, 220)
                    for i in range(16):
                        sa = i * math.tau / 16.0
                        pygame.draw.arc(ts, bc, (pad, pad, rr * 2, rr * 2), sa, sa + 0.24, 3)
                    surf.blit(ts, (sx - tc, sy - tc))

            elif k == "rocket":
                if not hz.get("exploded"):
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    rr = int(hz["r"] * cz)
                    ry = int(rr * 0.6)
                    blink = bool(hz.get("falling") or int(self.time * 10) % 2 == 0)
                    fall_prg = min(1.0, max(0.0, 1.0 - float(hz.get("z", 640.0)) / 640.0)) if hz.get("falling") else 0.0
                    # Перекрестие строго внутри эллипса (убрали торчащий квадратный крест!):
                    draw_ellipse_reticle(
                        surf, sx, sy, rr, ry, (255, 52, 58),
                        border_color=(255, 226, 128), fill_alpha=80 if blink else 42,
                        progress=fall_prg, cross_mode="x", blink=blink,
                    )

            elif k == "telegram_card":
                if not hz.get("exploded"):
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    hw, hh = int(hz["hw"] * cz), int(hz["hh"] * 0.62 * cz)
                    rot = float(hz.get("rot", 0.0))
                    corners = []
                    for (cx_, cy_) in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
                        rx_ = cx_ * math.cos(rot) - cy_ * math.sin(rot)
                        ry_ = cx_ * math.sin(rot) + cy_ * math.cos(rot)
                        corners.append((sx + rx_, sy + ry_))
                    tele = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
                    pygame.draw.polygon(tele, (255, 60, 80, 95), corners)
                    surf.blit(tele, (0, 0))
                    pygame.draw.polygon(surf, (255, 225, 150), corners, width=3)
                    prg = max(0.0, min(1.0, hz["t"] / max(0.1, hz["fall_dur"])))
                    shr = max(6, int(hw * prg))
                    pygame.draw.polygon(surf, (255, 110, 110), [(sx - shr, sy - int(hh * prg)), (sx + shr, sy - int(hh * prg)),
                                                                (sx + shr, sy + int(hh * prg)), (sx - shr, sy + int(hh * prg))], width=2)

            elif k == "vortex":
                if not hz.get("exploded"):
                    self._draw_vortex(surf, hz)

        # Коридор тарана Сергея (`charge_dash` windup):
        pf = self._attack("charge_dash")
        if pf and pf.get("phase") == "windup":
            d = pf["dir"]
            b = self.boss_pos
            c0 = cam.world_to_screen_xy(b.x, b.y - 30)
            # Коридор рисуем на ВЕСЬ путь тарана (820px/s * 1.1s ≈ 902) и честной
            # шириной тел (2*(44+12)=112) — хитбокс не шире и не длиннее рисунка.
            c1 = cam.world_to_screen_xy(b.x + d.x * 902, b.y - 30 + d.y * 902)
            prg = max(0.0, min(1.0, pf["t"] / max(0.05, pf.get("windup", 0.85))))
            draw_dash_corridor(
                surf, c0, c1, max(8.0, 112.0 * cam.zoom), prg, self.time,
                fill_color=(255, 58, 70), edge_color=(255, 196, 152), chevron_color=(255, 242, 214),
            )

        # Точка приземления Сергея (`boss_landing`): растущая тень и кольцо удара:
        pf = self._attack("boss_landing")
        if pf and not pf.get("landed"):
            tgt = pf["target"]
            sx, sy = cam.world_to_screen_xy(tgt.x, tgt.y)
            rr = int(pf["land_r"])
            ry = int(rr * 0.58)
            prg = max(0.0, min(1.0, pf["t"] / 1.10))
            draw_ellipse_reticle(
                surf, sx, sy, rr, ry, (255, 78, 56),
                border_color=(255, 224, 148), fill_alpha=58,
                progress=prg, cross_mode="plus", blink=(prg > 0.82 and int(self.time * 22) % 2 == 0),
            )
            # Растущая тень падающего босса на земле:
            sh_rx = max(14, int(rr * (0.18 + 0.44 * prg)))
            sh_ry = max(8, int(sh_rx * 0.48))
            draw_ground_ellipse(surf, sx, sy, sh_rx, sh_ry, (28, 18, 22), border=None, bw=0)
            draw_text(surf, self.app.fonts.current(13, bold=True), "СЕРГЕЙ САДИТСЯ!", (sx, sy - ry - 20), (255, 190, 142), anchor="center", outline=2)

        # Коридор тарана фантома (`phantom_clone`, полупрозрачная неоновая полоса с шевронами):
        pf = self._attack("phantom_clone")
        if pf and pf.get("stage") == "warn":
            cp = pf["clone_pos"]
            d = pf["dir"]
            c0 = cam.world_to_screen_xy(cp.x, cp.y - 30)
            c1 = cam.world_to_screen_xy(cp.x + d.x * 640, cp.y - 30 + d.y * 640)
            prg = max(0.0, min(1.0, pf.get("stage_t", 0.0) / max(0.05, pf.get("warn_dur", 0.85))))
            draw_dash_corridor(
                surf, c0, c1, max(8.0, 112.0 * cam.zoom), prg, self.time,
                fill_color=(226, 62, 196), edge_color=(255, 186, 248), chevron_color=(255, 232, 255),
                dashed=True,
            )

        # Красный сектор размаха и анимация удара ближней атаки (`melee_smack`):
        pf = self._attack("melee_smack")
        if pf:
            b = self.boss_pos
            d = pf["dir"]
            base_a = math.atan2(d.y, d.x)
            reach = float(pf["reach"])
            half_cone = float(pf["half_cone"])
            windup = max(0.05, float(pf["windup"]))
            bx, by = cam.world_to_screen_xy(b.x, b.y - 28)
            pad = 24
            size = int(reach * 2) + pad * 2
            cx, cy = size // 2, size // 2

            if pf.get("phase") == "windup":
                prg = max(0.0, min(1.0, pf["t"] / windup))
                eased = prg * prg * (3.0 - 2.0 * prg)
                sec = pygame.Surface((size, size), pygame.SRCALPHA)

                # Внешний контур полной зоны удара (честная дальность + угол):
                outer_pts = [(cx, cy)]
                for i in range(17):
                    a = base_a - half_cone + 2.0 * half_cone * i / 16.0
                    outer_pts.append((cx + math.cos(a) * reach, cy + math.sin(a) * reach))
                pygame.draw.polygon(sec, (255, 44, 64, int(52 + 48 * prg)), outer_pts)

                # Растущий внутренний сектор зарядки (наглядно показывает момент удара!):
                fill_r = max(12.0, reach * (0.14 + 0.86 * eased))
                inner_pts = [(cx, cy)]
                for i in range(17):
                    a = base_a - half_cone + 2.0 * half_cone * i / 16.0
                    inner_pts.append((cx + math.cos(a) * fill_r, cy + math.sin(a) * fill_r))
                inner_col = (255, 226, 130, 175) if prg > 0.78 else (255, 76, 86, int(115 + 60 * prg))
                pygame.draw.polygon(sec, inner_col, inner_pts)
                pygame.draw.lines(sec, (255, 240, 220, 235) if prg > 0.78 else (255, 160, 160, 220), False, inner_pts[1:], width=3)

                # Боковые лучи и дуга границы (мигают ярко-бело-золотым перед самым ударом):
                edge_col = (255, 244, 196, 250) if prg > 0.78 and int(self.time * 24) % 2 == 0 else (255, 128, 128, 230)
                pygame.draw.line(sec, edge_col, (cx, cy), outer_pts[1], width=2)
                pygame.draw.line(sec, edge_col, (cx, cy), outer_pts[-1], width=2)
                pygame.draw.lines(sec, edge_col, False, outer_pts[1:], width=4 if prg > 0.78 else 3)
                surf.blit(sec, (bx - cx, by - cy))
            else:
                # Фаза удара: жирная светящаяся дуга-рассечение, пролетающая через весь сектор!
                strike_t = max(0.0, pf["t"] - windup)
                strike_dur = max(0.12, float(pf.get("dur", windup + 0.34)) - windup)
                sp = min(1.0, strike_t / min(0.24, strike_dur))
                fade = max(0.0, 1.0 - max(0.0, strike_t - 0.04) / max(0.12, strike_dur - 0.04))
                if fade > 0.02:
                    sec = pygame.Surface((size, size), pygame.SRCALPHA)
                    # Угол конца шлейфа быстро проносится от -half_cone до +half_cone:
                    head_a = base_a - half_cone + 2.0 * half_cone * (1.0 - (1.0 - sp) ** 3)
                    tail_a = max(base_a - half_cone, head_a - half_cone * 1.45)
                    steps = 16
                    # Внешняя широкая алая лента:
                    arc_outer = []
                    arc_inner = []
                    for i in range(steps + 1):
                        u = i / float(steps)
                        ang = tail_a + (head_a - tail_a) * u
                        thick = 36.0 * math.sin(u * math.pi * 0.85) + 10.0 * u
                        r_out = reach * (0.94 + 0.08 * sp)
                        r_in = max(22.0, r_out - thick - 28.0 * u)
                        arc_outer.append((cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out))
                        arc_inner.append((cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in))
                    poly = arc_outer + list(reversed(arc_inner))
                    pygame.draw.polygon(sec, (255, 58, 72, int(215 * fade)), poly)

                    # Белое режущее ядро по передней кромке удара:
                    core_outer = []
                    core_inner = []
                    for i in range(steps + 1):
                        u = i / float(steps)
                        ang = tail_a + (head_a - tail_a) * u
                        r_out = reach * (0.93 + 0.07 * sp)
                        r_in = max(28.0, r_out - (14.0 * u + 4.0))
                        core_outer.append((cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out))
                        core_inner.append((cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in))
                    pygame.draw.polygon(sec, (255, 248, 232, int(240 * fade)), core_outer + list(reversed(core_inner)))

                    # Тонкие линии скорости внутри сектора:
                    for frac in (0.48, 0.70):
                        pts_line = [
                            (cx + math.cos(tail_a + (head_a - tail_a) * (i / 10.0)) * (reach * frac),
                             cy + math.sin(tail_a + (head_a - tail_a) * (i / 10.0)) * (reach * frac))
                            for i in range(11)
                        ]
                        pygame.draw.lines(sec, (255, 224, 190, int(170 * fade)), False, pts_line, width=2)

                    # Вспышка в точке попадания перед Сергеем в первые 0.14 с удара:
                    if strike_t < 0.14:
                        imp_k = 1.0 - strike_t / 0.14
                        ix = cx + math.cos(head_a) * (reach * 0.72)
                        iy = cy + math.sin(head_a) * (reach * 0.72)
                        pygame.draw.circle(sec, (255, 250, 220, int(220 * imp_k)), (int(ix), int(iy)), int(14 + 26 * (1.0 - imp_k)))
                    surf.blit(sec, (bx - cx, by - cy))

        # Коридор волны `turn_right_wave`:
        pf = self._attack("turn_right_wave")
        if pf:
            d = pf["dir"]
            b = self.boss_pos
            c0 = b + d * 60.0
            c1 = b + d * pf["half_len"]
            a0 = cam.world_to_screen_xy(c0.x, c0.y)
            a1 = cam.world_to_screen_xy(c1.x, c1.y)
            triggered = bool(pf.get("triggered"))
            prg = 1.0 if triggered else max(0.0, min(1.0, pf["t"] / max(0.05, pf.get("windup", 1.3))))
            # Ширина полосы — ровно 2*half_w (честный хитбокс):
            draw_dash_corridor(
                surf, a0, a1, max(12.0, pf["half_w"] * 2.0 * cam.zoom), prg, self.time * (1.8 if triggered else 1.0),
                fill_color=(110, 240, 145) if triggered else (235, 76, 128),
                edge_color=(220, 255, 226) if triggered else (255, 214, 150),
                chevron_color=(255, 255, 240),
                flash_final=not triggered,
            )
            mid_x = int((a0[0] + a1[0]) * 0.5)
            mid_y = int((a0[1] + a1[1]) * 0.5)
            draw_text(surf, self.app.fonts.current(20, bold=True), "НАПРАВО  >>>", (mid_x, mid_y),
                      (255, 255, 240), anchor="center", outline=3)

        # Радиус селфи со вспышкой (`selfie_flash`):
        pf = self._attack("selfie_flash")
        if pf:
            sx, sy = cam.world_to_screen_xy(self.boss_pos.x, self.boss_pos.y - 50)
            r = pf["radius"]
            glow = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            pygame.draw.circle(glow, (140, 230, 255, 40), (sx, sy), r)
            surf.blit(glow, (0, 0))
            pygame.draw.circle(surf, (155, 235, 255), (sx, sy), r, width=3)

    # ------------------------------------------------------------------
    def _draw_blink_range(self, surf: pygame.Surface) -> None:
        """Зелёный круг дальности блинка, пока кнопку держат дольше `BLINK_RING_DELAY`."""
        if (self._blink_hold is None or self._blink_hold < BLINK_RING_DELAY
                or self.state != "fight" or self.blink_cd > 0):
            return
        _bp = self._ability_params("blink")
        reach, cost = self._blink_charge_params(self._blink_hold)
        if _bp.get("secret"):
            cost = 0.0
        reach *= (0.5 if self.player_mana < self._ability_cost(cost) else 1.0)
        k = min(1.0, (self._blink_hold - BLINK_RING_DELAY) / 0.25)
        ease = 1.0 - (1.0 - k) ** 3
        r = int(round(reach * (0.88 + 0.12 * ease) * self.camera.zoom))
        # Свой слой с альфой в каждом пикселе: за кругом он прозрачный, а не чёрный.
        ring = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
        c = (r + 4, r + 4)
        pygame.draw.circle(ring, (70, 235, 115, int(55 * ease)), c, r)
        pygame.draw.circle(ring, (130, 255, 160, int(235 * ease)), c, r, width=3)
        sx, sy = self.camera.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        surf.blit(ring, (sx - c[0], sy - c[1]))

    def _draw_vortex(self, surf: pygame.Surface, hz: dict) -> None:
        """Воронка «67»: настоящий круг зоны взрыва и полоски, втягивающиеся в центр."""
        sx, sy = self.camera.world_to_screen_xy(hz["x"], hz["y"])
        rr = int(hz["r"] * self.camera.zoom)
        active = hz["t"] >= hz["warn_dur"]
        disc = pygame.Surface((rr * 2 + 8, rr * 2 + 8), pygame.SRCALPHA)
        c = pygame.Vector2(rr + 4, rr + 4)
        pygame.draw.circle(disc, (130, 60, 200, 80 if active else 55), c, rr)
        pygame.draw.circle(disc, (220, 160, 255, 235), c, rr, width=4)
        for i in range(22):
            u = (self.time * 0.8 + i * 0.137) % 1.0
            a = i * math.tau / 22 + u * 1.8
            d = rr * (1.0 - u)
            pygame.draw.line(disc, (225, 190, 255, int(60 + 170 * u)), c + pygame.Vector2(math.cos(a), math.sin(a)) * d,
                             c + pygame.Vector2(math.cos(a + 0.12), math.sin(a + 0.12)) * max(0.0, d - 26), width=3)
        if active:
            # Вращающиеся спирали воронки «67»:
            for ring_i, ring_r in enumerate((rr - 10, int(rr * 0.66), int(rr * 0.35))):
                base_a = self.time * (3.2 + ring_i * 0.7) + ring_i * 1.3
                for seg in range(3):
                    a_start = base_a + seg * 2.094
                    pygame.draw.arc(disc, (190, 130, 255) if ring_i % 2 == 0 else (255, 220, 90),
                                    (c.x - ring_r, c.y - ring_r, ring_r * 2, ring_r * 2), a_start, a_start + 1.15, 6)
        else:
            inner = int(rr * max(0.0, min(1.0, hz["t"] / max(0.1, hz["warn_dur"]))))
            if inner > 4:
                pygame.draw.circle(disc, (220, 170, 255, 220), c, inner, width=2)
        surf.blit(disc, (sx - int(c.x), sy - int(c.y)))
        if active:
            draw_text(surf, self.app.fonts.current(22, bold=True), "67", (sx, sy - 6), (255, 230, 120), anchor="center", outline=3)

    _note_variant_cache: dict = {}
    _note_surface_cache: OrderedDict = OrderedDict()

    @staticmethod
    def _warp_rotate_rgba(rgba_yx, angle_deg: float):
        """Поворот RGBA-массива [y][x] обратным отображением (nearest, без расширения углов).
        Свой поворот вместо pygame.transform: трансформации на SDL 2.32 у пользователя
        теряли прозрачность (чёрные квадраты вокруг нот), а arrays-путь от SDL не зависит."""
        import numpy as np
        h, w = rgba_yx.shape[:2]
        th = math.radians(angle_deg)
        cos_r, sin_r = math.cos(th), math.sin(th)
        nw = int(math.ceil(w * abs(cos_r) + h * abs(sin_r)))
        nh = int(math.ceil(w * abs(sin_r) + h * abs(cos_r)))
        xs, ys = np.meshgrid(np.arange(nw), np.arange(nh))
        dx = xs - (nw - 1) / 2.0
        dy = ys - (nh - 1) / 2.0
        sx = cos_r * dx + sin_r * dy + (w - 1) / 2.0
        sy = -sin_r * dx + cos_r * dy + (h - 1) / 2.0
        ix = np.round(sx).astype(int)
        iy = np.round(sy).astype(int)
        valid = (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h)
        out = np.zeros((nh, nw, rgba_yx.shape[2]), dtype=np.uint8)
        out[valid] = rgba_yx[iy[valid], ix[valid]]
        return out

    @staticmethod
    def _resize_rgba_nearest(rgba_yx, scale: float):
        """Nearest-ресайз RGBA [y][x] — свой, без pygame.transform (см. _warp_rotate_rgba)."""
        import numpy as np
        h, w = rgba_yx.shape[:2]
        nw = max(1, int(round(w * scale)))
        nh = max(1, int(round(h * scale)))
        ix = np.clip((np.arange(nw) / scale).astype(int), 0, w - 1)
        iy = np.clip((np.arange(nh) / scale).astype(int), 0, h - 1)
        return rgba_yx[np.ix_(iy, ix)]

    def _note_variant_arrays(self, color) -> list | None:
        """Варианты крашеной ноты из rpgiab-пакa (`32x32/music.png` — серая, красится по яркости)
        под углами -45..45°: [(angle, RGBA [y][x]), ...]; None при недоступном паке. Кэш по цвету."""
        key = tuple(color)
        cache = type(self)._note_variant_cache
        if key in cache:
            return cache[key]
        variants = None
        try:
            import numpy as np
            # Как загрузка спрайтов игры (_safe_load в sprite_lib): convert_alpha() пинит
            # настоящий альфа-формат независимо от дисплея.
            base = pygame.image.load(str(asset("rpgiab_icon_pack_v1.3", "32x32", "music.png"))).convert_alpha()
            rgb_yx = np.transpose(pygame.surfarray.array3d(base).astype("float32"), (1, 0, 2))
            alpha_yx = np.transpose(pygame.surfarray.array_alpha(base).copy(), (1, 0))
            lum = (rgb_yx[:, :, 0] * 0.299 + rgb_yx[:, :, 1] * 0.587 + rgb_yx[:, :, 2] * 0.114) / 255.0
            factor = np.clip(lum * 2.4, 0.0, 1.0)
            rgba = np.empty((*alpha_yx.shape, 4), dtype=np.uint8)
            for ch in range(3):
                rgba[:, :, ch] = np.clip(float(color[ch]) * factor, 0, 255).astype("uint8")
            rgba[:, :, 3] = alpha_yx
            variants = [(ang, self._warp_rotate_rgba(rgba, float(ang)))
                        for ang in (-45, -30, -15, 0, 15, 30, 45)]
        except Exception:
            variants = None
        cache[key] = variants
        return variants

    def _note_surface(self, color, angle_deg: float, scale: float, alpha255: int) -> pygame.Surface | None:
        """Готовая поверхность ноты: ближайший угол-вариант + масштаб + затухание.

        Собирается через pygame.image.frombuffer + convert_alpha: поверхность РОЖДАЕТСЯ
        с настоящей альфой из RGBA-буфера, как спрайт из PNG (_safe_load-путь). Намеренно
        БЕЗ surfarray-поков (pixels_alpha/pixels3d) и БЕЗ set_alpha: запись альфы в готовую
        поверхность на SDL 2.32 у пользователя не прилипала (чёрные квадраты во всех попытках),
        а затухание здесь вшивается прямо в массив альфы до создания поверхности."""
        try:
            import numpy as np
        except ImportError:
            return None
        variants = self._note_variant_arrays(color)
        if variants is None:
            return None
        ang, arr = min(variants, key=lambda p: abs(p[0] - angle_deg))
        do_scale = abs(scale - 1.0) > 0.02
        nw = max(1, int(round(arr.shape[1] * scale))) if do_scale else arr.shape[1]
        nh = max(1, int(round(arr.shape[0] * scale))) if do_scale else arr.shape[0]
        fade = max(0, min(255, int(alpha255)))
        sc_key = (tuple(color), ang, nw, nh, fade)
        ncache = type(self)._note_surface_cache
        cached = ncache.get(sc_key)
        if cached is not None:
            ncache.move_to_end(sc_key)
            return cached
        if do_scale:
            arr = self._resize_rgba_nearest(arr, scale)
        if fade != 255:
            arr = arr.copy()
            arr[:, :, 3] = (arr[:, :, 3].astype("float32") * (fade / 255.0)).astype("uint8")
        surf_out = pygame.image.frombuffer(
            np.ascontiguousarray(arr).tobytes(), (arr.shape[1], arr.shape[0]), "RGBA").convert_alpha()
        if len(ncache) >= 1024:
            ncache.popitem(last=False)
        ncache[sc_key] = surf_out
        return surf_out

    def _draw_drop_rainbow_ring(self, surf: pygame.Surface) -> None:
        cam = self.camera
        sx, sy = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        cols = ((255, 80, 130), (255, 190, 60), (120, 245, 95), (80, 215, 255), (175, 100, 255))
        beat = (self.app.music.song_time % 255.28) * (128.0 / 60.0)  # ~128 BPM DEMON'S SHOT
        ring_cache = getattr(self, "_drop_ring_cache", None)
        if ring_cache is None:
            ring_cache = OrderedDict()
            self._drop_ring_cache = ring_cache
        for i, col in enumerate(cols):
            rr = int(46 + i * 17 + 8 * math.sin(self.time * 5.0 - i * 0.8))
            rkey = (rr, col)
            tmp = ring_cache.get(rkey)
            if tmp is None:
                tmp = pygame.Surface((rr * 2 + 8, rr + 8), pygame.SRCALPHA)
                pygame.draw.ellipse(tmp, (*col, 125), (4, 4, rr * 2, max(8, rr)))
                if len(ring_cache) >= 512:
                    ring_cache.popitem(last=False)
                ring_cache[rkey] = tmp
            else:
                ring_cache.move_to_end(rkey)
            surf.blit(tmp, (sx - rr - 4, sy - rr // 2 - 4))
        # Ритмичное биение в такт: белый ореол + расходящееся кольцо на земле,
        # а на каждый бит от игрока взлетают крашеные нотки-иконки из rpgiab-пакa.
        beat_i = math.floor(beat)
        if not hasattr(self, "_groove_notes"):
            self._groove_notes = []
        if beat_i != self._drop_groove_last:
            self._drop_groove_last = beat_i
            self._groove_ring_t0 = self.time
            for k in range(2):
                self._groove_notes.append({
                    "born": self.time, "life": 1.15,
                    "x0": sx + self.rng.uniform(-26, 26), "y0": sy - 34,
                    "vx": self.rng.uniform(-24, 24), "vy": self.rng.uniform(72, 112),
                    "phase": self.rng.uniform(0, math.tau),
                    "ang": self.rng.uniform(-24, 24),
                    "color": cols[(beat_i + k) % len(cols)],
                    "size": self.rng.uniform(0.95, 1.32),
                })
        pulse = math.exp(-((beat % 1.0)) * 6.0)
        if pulse > 0.08:
            rr = int(118 + 34 * pulse)
            tmp2 = pygame.Surface((rr * 2 + 8, rr + 8), pygame.SRCALPHA)
            pygame.draw.ellipse(tmp2, (255, 255, 220, int(90 * pulse)), (4, 4, rr * 2, max(8, rr)))
            surf.blit(tmp2, (sx - rr - 4, sy - rr // 2 - 4))
        ring_age = self.time - getattr(self, "_groove_ring_t0", -10.0)
        if ring_age < 0.5:
            rr = int(64 + ring_age * 300)
            alpha_r = int(170 * (1.0 - ring_age / 0.5))
            tmp3 = pygame.Surface((rr * 2 + 8, int(rr * 1.24) + 8), pygame.SRCALPHA)
            pygame.draw.ellipse(tmp3, (255, 246, 190, alpha_r), (4, 4, rr * 2, max(8, int(rr * 1.24))), 3)
            surf.blit(tmp3, (sx - rr - 4, sy - int(rr * 0.62) - 4))
        alive_notes = []
        for nt in self._groove_notes:
            age = self.time - nt["born"]
            if age >= nt["life"]:
                continue
            alive_notes.append(nt)
            frac = age / nt["life"]
            nx = nt["x0"] + nt["vx"] * age + math.sin(age * 5.0 + nt["phase"]) * 12
            ny = nt["y0"] - nt["vy"] * age
            scale = nt["size"] * (0.9 + 0.25 * math.sin(age * 9.0 + nt["phase"]))
            img = self._note_surface(nt["color"], nt["ang"] + age * 30.0,
                                     max(0.5, scale), int(245 * (1.0 - frac * frac)))
            if img is None:  # пак недоступен — честный текстовый глиф
                draw_text(surf, self.app.fonts.current(22, bold=True), "♪",
                          (int(nx), int(ny)), nt["color"], anchor="center", outline=2)
                continue
            surf.blit(img, img.get_rect(center=(int(nx), int(ny))))
        self._groove_notes = alive_notes

    # ------------------------------------------------------------------
    def _draw_pickups(self, surf: pygame.Surface) -> None:
        a = self.app.assets
        cam = self.camera
        rare_glow = {
            "poison": (82, 232, 92),
            "speed": (72, 146, 255),
            "vlad": (64, 236, 220),
            "teleport": (196, 98, 255),
        }
        rare_surf = {
            "poison": a.poison_potion_surf,
            "rainbow": a.rainbow_potion_surf,
            "speed": a.speed_potion_surf,
            "vlad": a.vlad_potion_surf,
            "teleport": a.teleport_potion_surf,
        }
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        for pk in self.pickups:
            sx, sy = cam.world_to_screen_xy(pk["x"], pk["y"])
            bob = math.sin(self.time * 4.0 + pk.get("t", 0)) * 4.0 * z
            kind = pk["kind"]
            if kind == "rainbow":
                ang = (self.time * 3.0 + pk.get("t", 0)) % math.tau
                gc = (
                    int(165 + 90 * math.sin(ang)),
                    int(165 + 90 * math.sin(ang + 2.09)),
                    int(165 + 90 * math.sin(ang + 4.19)),
                )
                draw_ground_ellipse(surf, sx, sy, 22 * z, max(2, int(10 * z)), gc,
                                    border=(255, 255, 240), bw=1)
            elif kind in rare_glow:
                draw_ground_ellipse(surf, sx, sy, 21 * z, max(2, int(9 * z)), rare_glow[kind],
                                    border=(245, 248, 255), bw=1)
            else:
                draw_ground_ellipse(surf, sx, sy, 18 * z, max(2, int(8 * z)), (40, 80, 40),
                                    border=None, bw=0)
            ground_y = int(sy - 6 * z - bob)
            if kind == "potion":
                # `premul_alpha()` создаёт НОВУЮ поверхность на каждый вызов, поэтому
                # раньше кэш масштаба промахивался каждый кадр (при отдалении камеры —
                # лишний smoothscale на каждое зелье). Считаем один раз.
                pm = getattr(self, "_potion_premul_surf", None)
                if pm is None:
                    pm = a.potion_surf.premul_alpha()
                    self._potion_premul_surf = pm
                im = zoom_scaled(pm, z)
                surf.blit(im, im.get_rect(midbottom=(sx, ground_y)), special_flags=pygame.BLEND_PREMULTIPLIED)
            elif kind in rare_surf and rare_surf[kind] is not None:
                im = zoom_scaled(rare_surf[kind], z)
                surf.blit(im, im.get_rect(midbottom=(sx, ground_y)))
            else:
                im = zoom_scaled(a.health_potion_surf, z)
                surf.blit(im, im.get_rect(midbottom=(sx, ground_y)))

    def _draw_anime_maps(self, surf: pygame.Surface) -> None:
        """Карты музея на земле: иконка old-map из kenney 1-bit в золотом ореоле."""
        if not self.anime_maps:
            return
        cam = self.camera
        fm = self.app.fonts
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        icon = old_map_icon(max(10, int(round(46 * z))))
        for mp in self.anime_maps:
            sx, sy = cam.world_to_screen_xy(mp["x"], mp["y"])
            bob = math.sin(self.time * 4.0 + float(mp.get("t", 0.0))) * 5.0 * z
            glow = 0.55 + 0.45 * math.sin(self.time * 6.0)
            draw_ground_ellipse(
                surf, sx, sy, 26 * z, max(2, int(11 * z)), (255, 206, 120),
                border=(80 + int(60 * glow), 60 + int(30 * glow), 26), bw=1,
            )
            ground_y = int(sy - bob)
            if icon is not None:
                surf.blit(icon, icon.get_rect(midbottom=(sx, ground_y)))
            # Подпись над картой: её видно издалека, даже если иконка потерялась в траве.
            label_y = ground_y - (icon.get_height() if icon is not None else 6) - 4
            draw_text(surf, fm.current(12, bold=True), "КАРТА МУЗЕЯ", (sx, label_y),
                      MUSEUM_ACCENT, anchor="midbottom", outline=2)

    def _draw_anime_map_chip(self, surf: pygame.Surface, fm) -> None:
        """Иконка карты в HUD: игрок видит, что карта музея уже в кармане."""
        chip = pygame.Rect(14, 12, 258, 46)
        draw_round_panel(surf, chip, fill=(30, 26, 22), border=MUSEUM_ACCENT, radius=10,
                         width=2, shadow=True)
        icon = old_map_icon(28)
        if icon is not None:
            surf.blit(icon, icon.get_rect(center=(chip.x + 24, chip.centery)))
            text_x = chip.x + 46
        else:
            text_x = chip.x + 12
        title = "карта музея аниме девочек"
        draw_text(surf, fit_font_v(fm, title, 12, chip.right - text_x - 10, bold=True), title,
                  (text_x, chip.y + 8), (255, 226, 150))
        draw_text(surf, fm.current(11), "откроется в конце боя", (text_x, chip.y + 25), (222, 206, 178))

    # ------------------------------------------------------------------
    def _companion_standing_surface(self) -> pygame.Surface:
        a = self.app.assets
        if self.mode == MODE_ANYA:
            if not hasattr(self, "_anya_scaled_cache") or self._anya_scaled_cache is None:
                src = a.anya_cut
                sc = 118.0 / max(1, src.get_height())
                self._anya_scaled_cache = pygame.transform.smoothscale(src, (max(1, int(round(src.get_width() * sc))), 118))
            return self._anya_scaled_cache
        return a.famsul_battle_surface(self.time)

    def _get_smooth_scaled(self, src: pygame.Surface, w: int, h: int) -> pygame.Surface:
        return get_smooth_scaled(src, (w, h))

    def _draw_depth_sorted_actors(self, surf: pygame.Surface) -> None:
        a = self.app.assets
        cam = self.camera
        # Масштаб камеры (Shift-отдаление) для пропсов и стикеров Влада.
        pz = float(getattr(cam, "zoom", 1.0)) or 1.0
        sw_scr, sh_scr = surf.get_size()
        items: list[tuple[float, str, object]] = []
        for pr in self.arena.props:
            if not pr.alive:
                continue
            # Отсекаем невидимые пропы за пределами экрана ДО сортировки и отрисовки теней:
            sx, sy = cam.world_to_screen_xy(pr.x, pr.y)
            im = pr.surf
            hw = max(pr.radius + 16, im.get_width() // 2 + 12)
            if sx + hw < 0 or sx - hw > sw_scr:
                continue
            top_y = sy + 12 - im.get_height()
            bot_y = sy + 12 + int((pr.radius + 10) * 0.4) + 12
            if bot_y < 0 or top_y > sh_scr:
                continue
            items.append((pr.y, "prop", (pr, sx, sy)))
        comp_sort_y = (self.boss_pos.y - 1.0) if self.companion_hiding else self.companion_pos.y
        items.append((self.boss_pos.y, "boss", self.boss_pos))
        items.append((comp_sort_y, "comp", self.companion_pos))
        items.append((self.player_pos.y, "player", self.player_pos))
        # Влад, когда он залетел в бою — слева (основной) и справа (второй при «Двойном крике»!):
        if getattr(self, "_vlad_active_t", 0.0) > 0.0:
            self._vlad_pos = self.player_pos + pygame.Vector2(-135, -25)
            items.append((self._vlad_pos.y, "vlad", self._vlad_pos))
        if getattr(self, "_vlad_right_active_t", 0.0) > 0.0:
            self._vlad_right_pos = self.player_pos + pygame.Vector2(135, -25)
            items.append((self._vlad_right_pos.y, "vlad_right", self._vlad_right_pos))

        items.sort(key=lambda t: t[0])
        for _y, tag, obj in items:
            if tag == "prop":
                pr, sx, sy = obj
                # Пропсы — в масштабе камеры: при Shift-отдалении они уменьшаются вместе
                # с землёй, а не «раздуваются» в натуральную величину (как раньше).
                sh_r = (pr.radius + 10) * pz
                draw_ground_ellipse(surf, sx, sy + 2 * pz, sh_r, max(2, int(sh_r * 0.4)), (34, 72, 34), border=None, bw=0)
                # Кэш масштаба — на самом пропе: при отдалении камеры спрайты не
                # пересчитываются заново каждый кадр — из-за этого и проседал FPS.
                im = prop_zoom_image(pr, pz)
                sh_off = int(math.sin(pr.shake_t * 80) * 4 * pz) if pr.shake_t > 0 else 0
                r = im.get_rect(midbottom=(sx + sh_off, int(round(sy + 12 * pz))))
                if pr.hit_flash > 0:
                    tmp_im = im.copy()
                    tmp_im.fill((255, 220, 200, 110), special_flags=pygame.BLEND_RGBA_ADD)
                    surf.blit(tmp_im, r)
                else:
                    surf.blit(im, r)
            elif tag == "boss":
                self._draw_boss(surf)
            elif tag == "comp":
                self._draw_companion(surf)
            elif tag == "player":
                if self.dig_timer > 0.0:
                    # В яме: спрайт димаса скрыт под землёй, вместо него — яма.
                    self._draw_dig_pit(surf)
                else:
                    self._draw_player(surf)
                    if self._dig_enter_t > 0.0:
                        self._draw_dig_mound(surf)
            elif tag == "vlad":
                sx, sy = cam.world_to_screen_xy(obj.x, obj.y)
                draw_ground_ellipse(surf, sx, sy, 42, 16, (30, 62, 32), border=None, bw=0)
                vs = a.vlad_sticker
                vs_base = zoom_scaled(self._get_smooth_scaled(vs, 128, 128), pz)
                v_alpha = int(255 * min(1.0, max(0.0, (8.0 - self._vlad_active_t) / 0.25)))
                if v_alpha < 255:
                    vs_s = apply_alpha_cached(vs_base, max(60, v_alpha))
                else:
                    vs_s = vs_base
                vr = vs_s.get_rect(midbottom=(sx, int(sy + math.sin(self.time * 6) * 5)))
                surf.blit(vs_s, vr)
                self._last_vlad_rect = vr
                self._last_vlad_label_rect = draw_text(surf, self.app.fonts.current(15, bold=True), "Влад (в войсе)", (sx, sy - 135), (120, 235, 255), anchor="center", outline=3)
            elif tag == "vlad_right":
                sx, sy = cam.world_to_screen_xy(obj.x, obj.y)
                draw_ground_ellipse(surf, sx, sy, 42, 16, (30, 62, 32), border=None, bw=0)
                vs = a.vlad_sticker
                vs_flipped = getattr(self, "_vlad_sticker_right_cache", None)
                if vs_flipped is None:
                    vs_flipped = pygame.transform.flip(self._get_smooth_scaled(vs, 128, 128), True, False)
                    self._vlad_sticker_right_cache = vs_flipped
                vs_flipped = zoom_scaled(vs_flipped, pz)
                vr_t = float(getattr(self, "_vlad_right_active_t", 0.0))
                v_alpha = int(255 * min(1.0, max(0.0, (8.0 - vr_t) / 0.25)))
                vs_s = apply_alpha_cached(vs_flipped, max(60, v_alpha)) if v_alpha < 255 else vs_flipped
                vr = vs_s.get_rect(midbottom=(sx, int(sy + math.sin(self.time * 6 + 1.4) * 5)))
                surf.blit(vs_s, vr)
                self._last_vlad_right_rect = vr
                draw_text(surf, self.app.fonts.current(15, bold=True), "Влад #2 (справа!)", (sx, sy - 135), (255, 224, 108), anchor="center", outline=3)

        # Специальные стикеры-вывески атак (не боевая стойка на полу, а всплывающая плашка рядом с Сергеем!):
        for pf in self.perfs if self.state == "fight" else ():
            bx, by = cam.world_to_screen_xy(self.boss_pos.x, self.boss_pos.y)
            if pf["id"] == "selfie_flash":
                sim = a.sergey.get("selfie")
                if sim is not None:
                    sim2 = self._get_smooth_scaled(sim, int(sim.get_width() * 0.85), int(sim.get_height() * 0.85))
                    draw_round_panel(surf, pygame.Rect(bx + 58, by - 210, sim2.get_width() + 14, sim2.get_height() + 22), fill=(34, 36, 58), border=(140, 235, 255), radius=16, width=3)
                    surf.blit(sim2, (bx + 65, by - 200))
            elif pf["id"] == "turn_right_wave":
                tim = a.sergey.get("turn-right")
                if tim is not None:
                    ts = self._get_smooth_scaled(tim, int(tim.get_width() * 0.9), int(tim.get_height() * 0.9))
                    surf.blit(ts, ts.get_rect(center=(bx + 135, by - 165)))
            elif pf["id"] == "lemon_puddles" or pf["id"] == "lemon_coupon":
                lim = a.sergey.get("withlemon")
                if lim is not None and getattr(self, "_lemon_sign_t", 0.0) > 0.0:
                    lim2 = self._get_smooth_scaled(lim, 96, int(96 * lim.get_height() / max(1, lim.get_width())))
                    surf.blit(lim2, lim2.get_rect(center=(bx - 115, by - 150)))
        # Плавающая карточка лимона сразу после запуска `lemon_puddles` (4 с):
        if getattr(self, "_lemon_sign_t", 0.0) > 0.0:
            lim = a.sergey.get("withlemon")
            bx, by = cam.world_to_screen_xy(self.boss_pos.x, self.boss_pos.y)
            if lim is not None:
                lim2 = self._get_smooth_scaled(lim, int(lim.get_width() * 1.15), int(lim.get_height() * 1.15))
                draw_round_panel(surf, pygame.Rect(bx + 70, by - 230, lim2.get_width() + 12, lim2.get_height() + 12), fill=(248, 244, 176), border=(255, 255, 255), radius=14, width=3)
                surf.blit(lim2, (bx + 76, by - 224))

    # ------------------------------------------------------------------
    def _draw_vlad_wave_stream(
        self,
        surf: pygame.Surface,
        rect: pygame.Rect,
        blast_t: float,
        blast_dur: float,
        *,
        mirror_mouth: bool = False,
        color: tuple[int, int, int] = (255, 58, 72),
    ) -> None:
        zw = float(getattr(self.camera, "zoom", 1.0)) or 1.0
        mx_frac = 0.71 if mirror_mouth else 0.29
        src = pygame.Vector2(rect.x + rect.w * mx_frac, rect.y + rect.h * 0.65)
        bx, by = self.camera.world_to_screen_xy(self.boss_pos.x, self.boss_pos.y)
        dst = pygame.Vector2(bx, by - 90 * zw)
        dist = src.distance_to(dst)
        if dist < 1.0:
            return
        aim = math.atan2(dst.y - src.y, dst.x - src.x)
        ahead = pygame.Vector2(math.cos(aim), math.sin(aim))
        front = max(0.0, blast_dur - blast_t) * VLAD_WAVE_SPEED
        thick = 8.0 * zw * min(1.0, blast_t / 0.35)   # в конце волны тают
        travelled = front % VLAD_WAVE_GAP + 14.0
        while travelled <= min(front, dist):
            half = (13.0 + 35.0 * travelled / dist) * zw     # гребень растёт по пути к Сергею
            radius = max(52.0 * zw, half * 1.25)
            spread = math.asin(half / radius)
            centre = src + ahead * (travelled - radius)
            angles = [aim - spread + spread * 2.0 * i / 10.0 for i in range(11)]
            outer = [(centre.x + math.cos(a) * (radius + thick / 2), centre.y + math.sin(a) * (radius + thick / 2)) for a in angles]
            inner = [(centre.x + math.cos(a) * (radius - thick / 2), centre.y + math.sin(a) * (radius - thick / 2)) for a in reversed(angles)]
            pygame.draw.polygon(surf, color, outer + inner)
            pygame.draw.polygon(surf, (120, 8, 24), outer + inner, 2)
            travelled += VLAD_WAVE_GAP
        if front >= dist:                                    # попадание: кольцо в точке удара
            pulse = (front % VLAD_WAVE_GAP) / VLAD_WAVE_GAP
            pygame.draw.circle(surf, color, (int(dst.x), int(dst.y)), int((16 + 30 * pulse) * zw),
                               max(1, int(thick * (1.0 - pulse))))

    def _draw_vlad_waves(self, surf: pygame.Surface) -> None:
        """Красные гребни звука из рта Влада (слева и при двойном крике — справа) прямо в грудь Сергея."""
        if self.state != "fight":
            return
        rect_l = getattr(self, "_last_vlad_rect", None)
        if self._vlad_blast_t > 0.0 and rect_l is not None:
            self._draw_vlad_wave_stream(surf, rect_l, self._vlad_blast_t, VLAD_STUN, mirror_mouth=False, color=(255, 58, 72))
        rect_r = getattr(self, "_last_vlad_right_rect", None)
        rb_t = float(getattr(self, "_vlad_right_blast_t", 0.0))
        if rb_t > 0.0 and rect_r is not None:
            rb_dur = float(getattr(self, "_vlad_right_blast_dur", VLAD_STUN))
            self._draw_vlad_wave_stream(surf, rect_r, rb_t, rb_dur, mirror_mouth=True, color=(255, 196, 68))

    # ------------------------------------------------------------------
    def _story_boss_sprite(self):
        """Слабая форма Сергея для сюжетного боя (idle/run, смотрит на игрока)."""
        from game.game.story_sprites import WeakSergeySprites
        weak = getattr(self, "_weak_boss_sprites", None)
        if weak is None:
            weak = WeakSergeySprites()
            self._weak_boss_sprites = weak
        to_p = pygame.Vector2(self.player_pos) - pygame.Vector2(self.boss_pos)
        dist = to_p.length()
        if dist > 240.0:
            d = "down" if abs(to_p.y) >= abs(to_p.x) else ("right" if to_p.x >= 0 else "left")
            return weak.sprite(d, True, self.time)
        if dist > 1.0:
            if abs(to_p.x) > abs(to_p.y) * 1.15:
                d = "right" if to_p.x >= 0 else "left"
            else:
                d = "down" if to_p.y >= 0 else "up"
        else:
            d = "down"
        return weak.sprite(d, False, self.time)

    def _draw_boss(self, surf: pygame.Surface) -> None:
        if self.state == "dead" and phase_at(self.death_t) == "disappointed":
            # На обновлённом экране смерти Сергей отрисовывается в оформленной левой карточке.
            return
        a = self.app.assets
        cam = self.camera
        # Стикер Сергея — тоже мировой объект: при Shift-отдалении он уменьшается
        # вместе с ареной (иначе босс «раздувался» на пол-экрана).
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        if self._story_melee_only():
            # Сюжетный бой дня 1: Сергей выглядит СЛАБЫМ (как на первом дне), а не стикером.
            # День 2 — сильная форма: обычный большой стикер босса, как в настоящем бою.
            stem = "weak"
            im = self._story_boss_sprite()
        else:
            stem = self.boss_stem if self.boss_stem in a.sergey else "areyouserious"
            im = a.sergey[stem]
        if self.state == "dead":
            im = self._get_smooth_scaled(im, int(im.get_width() * 1.85), int(im.get_height() * 1.85))
        im = zoom_scaled(im, z)
        sx, sy = cam.world_to_screen_xy(self.boss_pos.x, self.boss_pos.y)

        # Тень на траве и красное свечение в фазе 3 / оглушение:
        draw_ground_ellipse(surf, sx, sy, 46 * z, max(2, int(18 * z)), (26, 58, 28), border=None, bw=0)
        if self.boss_phase == 3 or self.perfs:
            col_g = (255, 70, 90) if self.boss_phase == 3 else (255, 160, 90)
            g_alpha = 70 if self.boss_stun <= 0 else 25
            g_cache = getattr(self, "_boss_glow_cache", None)
            if g_cache is None:
                g_cache = {}
                self._boss_glow_cache = g_cache
            gkey = (col_g, g_alpha)
            gg = g_cache.get(gkey)
            if gg is None:
                gg = apply_alpha_cached(get_glow_surface(max(8, int(72 * z)), col_g), g_alpha)
                g_cache[gkey] = gg
            surf.blit(gg, gg.get_rect(center=(sx, int(round(sy - 60 * z)))))
        if self.boss_stun > 0:
            pass  # звёзды рисуем ПОСЛЕ спрайта — крупно и поверх головы (см. ниже)

        # Приземление: Сергей в воздухе — спрайт поднят на _boss_z, тень остаётся на траве:
        jump_z = float(getattr(self, "_boss_z", 0.0)) * z if self._attack("boss_landing") else 0.0
        # В небе мерцание/уменьшение при ветре не нужно — стикер босса в полном размере!
        bob = math.sin(self.time * 5.0) * (5.0 if self.boss_stun <= 0 else 1.0) * z
        # Оглушённый Сергей периодически кивает головой (дёрг ок. 0.35с) — заметный
        # «звёзды в глазах» маркер стана поверх спрайта рисуется ниже.
        if self.boss_stun > 0:
            nod_t = getattr(self, "_stun_nod_t", 0.0)
            phase = nod_t % 1.8
            if phase < 0.35:
                bob += 9.0 * z * math.sin(phase / 0.35 * math.pi)
        else:
            self._stun_nod_t = 0.0
        img_rect = im.get_rect(midbottom=(int(round(sx)), int(round(sy + bob - jump_z))))
        melee_pf = self._attack("melee_smack")
        has_beam = self._attack(*BEAM_ATTACKS) is not None
        draw_im = im
        draw_rect = img_rect
        use_premul = False
        melee_windup_glow: tuple[int, int, float] | None = None
        if melee_pf is not None and self.state != "dead":
            md = melee_pf["dir"]
            m_ang = math.atan2(md.y, md.x)
            m_wind = max(0.05, float(melee_pf["windup"]))
            sign_x = 1.0 if md.x >= 0 else -1.0
            if melee_pf.get("phase") == "windup":
                prg = max(0.0, min(1.0, melee_pf["t"] / m_wind))
                eased = prg * prg * (3.0 - 2.0 * prg)
                # Оттяжка назад и наклон корпуса для читаемого замаха:
                off_x = -md.x * 16.0 * eased * z
                off_y = -md.y * 8.0 * eased * z
                rot_deg = sign_x * 18.0 * eased
                scale_x = 1.0 + 0.08 * eased
                scale_y = 1.0 - 0.06 * eased
                melee_windup_glow = (
                    int(round(img_rect.centerx - math.cos(m_ang) * 52.0 * z)),
                    int(round(img_rect.centery - (18.0 + math.sin(m_ang) * 18.0) * z)),
                    prg,
                )
            else:
                st = max(0.0, melee_pf["t"] - m_wind)
                sd = max(0.12, float(melee_pf.get("dur", m_wind + 0.34)) - m_wind)
                sp = min(1.0, st / sd)
                # Резкий выпад вперёд и пронос корпуса с плавным возвратом:
                lunge = math.sin(min(1.0, sp * 2.2) * math.pi * 0.5) * (1.0 - sp)
                off_x = md.x * 28.0 * lunge * z
                off_y = md.y * 14.0 * lunge * z
                rot_deg = sign_x * (18.0 - 40.0 * min(1.0, sp * 3.0)) * (1.0 - sp * 0.65)
                scale_x = 1.0 + 0.14 * lunge
                scale_y = 1.0 - 0.09 * lunge
            if not has_beam:
                # Вращение в PREMULTIPLIED-пространстве: без тёмной каймы по краям стикера!
                tw = max(1, int(round(im.get_width() * scale_x)))
                th_h = max(1, int(round(im.get_height() * scale_y)))
                work = ensure_srcalpha(im)
                if tw != im.get_width() or th_h != im.get_height():
                    work = ensure_srcalpha(pygame.transform.smoothscale(work, (tw, th_h)))
                draw_im = ensure_srcalpha(pygame.transform.rotate(work.premul_alpha(), rot_deg))
                draw_rect = draw_im.get_rect(midbottom=(int(round(sx + off_x)), int(round(sy + bob - jump_z + off_y))))
                use_premul = True

        if self.boss_stun > 0 and int(self.time * 10) % 2 == 0:
            if use_premul:
                surf.blit(draw_im, draw_rect.move(3, 0), special_flags=pygame.BLEND_PREMULTIPLIED)
            else:
                surf.blit(draw_im, draw_rect.move(3, 0))
        if use_premul:
            surf.blit(draw_im, draw_rect, special_flags=pygame.BLEND_PREMULTIPLIED)
        else:
            surf.blit(draw_im, draw_rect)
        # Если активны лучи, `_last_boss_rect` остаётся строго привязан к неповёрнутому стикеру (глаза!).
        self._last_boss_rect = img_rect if has_beam else draw_rect
        self._last_boss_stem = stem

        # Вспышка замаха («кулак заряжается!») — видна даже если одновременно идут лучи:
        if melee_windup_glow is not None:
            gx, gy, prg = melee_windup_glow
            r_glow = int((12 + 22 * prg + 4 * math.sin(self.time * 28.0)) * z)
            gs = pygame.Surface((r_glow * 2 + 6, r_glow * 2 + 6), pygame.SRCALPHA)
            gc = r_glow + 3
            pygame.draw.circle(gs, (255, 70, 82, int(85 + 90 * prg)), (gc, gc), r_glow)
            pygame.draw.circle(gs, (255, 224, 130, int(130 + 115 * prg)), (gc, gc), max(5, r_glow // 2))
            if prg > 0.62:
                # Четырёхлучевая звезда-блик перед самым ударом:
                sp_len = int(14 + 14 * (prg - 0.62) / 0.38)
                pygame.draw.line(gs, (255, 255, 232, 245), (gc - sp_len, gc), (gc + sp_len, gc), 3)
                pygame.draw.line(gs, (255, 255, 232, 245), (gc, gc - sp_len), (gc, gc + sp_len), 3)
            surf.blit(gs, (gx - gc, gy - gc))
        if self.boss_stun > 0:
            # Крупные звёзды поверх головы оглушённого Сергея (прицел «он в стане!»):
            star_r = max(2, int(13 * z))
            bx = img_rect.centerx
            by = img_rect.top + int(round(26 * z)) + int(bob * 0.35)
            for k in range(5):
                ang = self.time * 3.2 + math.tau * k / 5.0
                px = bx + math.cos(ang) * 62 * z
                py = by + math.sin(ang) * 20 * z
                pygame.draw.circle(surf, (255, 214, 40), (int(px), int(py)), star_r)
                pygame.draw.circle(surf, (150, 100, 10), (int(px), int(py)), star_r, width=max(1, int(3 * z)))
                pygame.draw.circle(surf, (255, 246, 160), (int(px) - int(4 * z), int(py) - int(4 * z)),
                                   max(1, int(4 * z)))

        # Фантом-клон (`phantom_clone`): полупрозрачный двойник — проявляется в warn и несётся в dash:
        pf = self._attack("phantom_clone")
        if pf and pf.get("stage") != "done" and pf.get("clone_pos") is not None:
            cstem = pf.get("clone_stem", "scaryface")
            cim = a.sergey.get(cstem)
            if cim is not None:
                csx, csy = cam.world_to_screen_xy(pf["clone_pos"].x, pf["clone_pos"].y)
                draw_ground_ellipse(surf, csx, csy, 46, 18, (40, 24, 60), border=None, bw=0)
                if pf.get("stage") == "warn":
                    alpha_c = int(70 + 130 * min(1.0, pf.get("stage_t", 0.0) / max(0.1, pf.get("warn_dur", 0.85))))
                else:
                    alpha_c = 205
                cim2 = zoom_scaled(apply_alpha_cached(cim, alpha_c), z)
                surf.blit(cim2, cim2.get_rect(midbottom=(int(round(csx)),
                                                         int(round(csy + math.sin(self.time * 7.0) * 4 * z)))))
                draw_text(surf, self.app.fonts.current(13, bold=True), "ФАНТОМ", (csx, csy - 185), (255, 150, 235), anchor="center", outline=3)

        # Маленькая полоска HP босса строго НАД макушкой текущего стикера (и не рисуется в сцене скорби):
        if self.state != "dead":
            hp_r = pygame.Rect(sx - int(round(56 * z)), img_rect.top - int(round(16 * z)),
                               max(12, int(round(112 * z))), max(3, int(round(9 * z))))
            pygame.draw.rect(surf, (34, 24, 34), hp_r, border_radius=4)
            self._last_boss_hp_bar_rect = pygame.Rect(hp_r.x - 2, hp_r.y - 4, hp_r.w + 4, hp_r.h + 8)
            fill_w = int(round(112 * max(0.0, self.boss_hp / max(1.0, self.boss_max_hp))))
            if fill_w > 0:
                pygame.draw.rect(surf, (242, 66, 92), pygame.Rect(hp_r.x, hp_r.y, fill_w, hp_r.h), border_radius=4)
            pygame.draw.rect(surf, (255, 230, 235), hp_r, width=1, border_radius=4)

    # ------------------------------------------------------------------
    def _draw_companion(self, surf: pygame.Surface) -> None:
        cam = self.camera
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        cx, cy = cam.world_to_screen_xy(self.companion_pos.x, self.companion_pos.y)
        # Когда прячется — рисуется ДО Сергея (глубина y меньше), но чтобы всегда уходила за его спину,
        # дополнительно смещаем её отрисовку на 20px позади от направления на игрока:
        draw_ground_ellipse(surf, cx, cy, 30 * z, max(2, int(11 * z)), (30, 64, 32), border=None, bw=0)
        im = zoom_scaled(self._companion_standing_surface(), z)
        if self.mode == MODE_FAMSUL:
            # `famsul_battle_surface` меняет ширину на 1–2px при дыхании — ставим ноги по midbottom:
            r = im.get_rect(midbottom=(cx, cy))
            surf.blit(im, r)
        else:
            r = im.get_rect(midbottom=(cx, int(cy + math.sin(self.time * 4) * 2 * z)))
            surf.blit(im, r)

        # Имя компаньонки и плашка «НЕ БИТЬ!» при наведении/попытке удара — маленькая и понятная:
        self._last_comp_rect = r.copy()
        lbl_col = (255, 176, 216) if self.mode == MODE_ANYA else (255, 166, 234)
        self._last_comp_label_rect = None
        if self.state not in ("dead", "victory"):
            f_comp = self.app.fonts.current(13, bold=True)
            lbl = self.companion_name
            tw = f_comp.size(lbl)[0]
            forbid = list(self._top_ui_rects(surf))
            hb = getattr(self, "_last_boss_hp_bar_rect", None)
            if hb is not None:
                forbid.append(pygame.Rect(hb))
            cands = [
                (int(cx), r.top - 12),
                (int(cx), r.top - 28),
                (int(r.left) - tw // 2 - 8, int(r.top) + 8),
                (int(r.right) + tw // 2 + 8, int(r.top) + 8),
                (int(cx), r.top - 44),
            ]
            chosen = None
            for cx_c, cy_c in cands:
                box = pygame.Rect(int(cx_c - (tw + 12) // 2), int(cy_c - 10), tw + 12, 20)
                if box.left < 12 or box.right > surf.get_width() - 12:
                    continue
                if any(box.colliderect(z) for z in forbid) or box.colliderect(r):
                    continue
                chosen = (int(cx_c), int(cy_c))
                break
            if chosen is None:
                chosen = (max(tw // 2 + 20, min(surf.get_width() - tw // 2 - 20, int(cx))), max(112, int(r.top) - 12))
            self._last_comp_label_rect = draw_text(surf, f_comp, lbl, chosen, lbl_col, anchor="center", outline=3)
        # Шкала её хмеля (Фам Суль) / отметка что она неуязвима для ударов игрока:
        if self.mode == MODE_FAMSUL and self.famsul_drunk > 0.5:
            br = pygame.Rect(cx - int(30 * z), cy - im.get_height() - int(11 * z),
                             max(10, int(60 * z)), max(2, int(6 * z)))
            pygame.draw.rect(surf, (34, 20, 42), br, border_radius=3)
            fw = int(round(br.w * clamp(self.famsul_drunk / 40.0, 0.0, 1.0)))
            if fw > 0:
                pygame.draw.rect(surf, (226, 82, 206), pygame.Rect(br.x, br.y, fw, br.h), border_radius=3)
        if self.companion_hiding and self.state == "fight":
            em = zoom_scaled(self.app.assets.emote_surf("scared", 1), z)
            surf.blit(em, em.get_rect(center=(cx + int(28 * z), int(cy - im.get_height() - 30 * z))))

    # ------------------------------------------------------------------
    def _draw_dig_pit(self, surf: pygame.Surface) -> None:
        """Яма подкопа: тёмный овал в земле, земляная насыпь и шапка из комьев."""
        cam = self.camera
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        px, py = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        rx = max(14, int(38 * z))
        ry = max(5, int(15 * z))
        hole = pygame.Surface((rx * 2 + 12, ry * 2 + 12), pygame.SRCALPHA)
        cx, cy = hole.get_width() // 2, hole.get_height() // 2
        pygame.draw.ellipse(hole, (58, 42, 30, 235), (cx - rx, cy - ry, rx * 2, ry * 2))
        pygame.draw.ellipse(hole, (32, 24, 18, 245), (cx - rx + 5, cy - ry + 4,
                                                     max(2, (rx - 5) * 2), max(2, (ry - 3) * 2)))
        pygame.draw.ellipse(hole, (148, 108, 66, 210), (cx - rx, cy - ry, rx * 2, ry * 2),
                            max(2, int(3 * z)))
        surf.blit(hole, (px - cx, py - cy))
        # Комья земли вокруг дыры:
        for i in range(7):
            a = math.pi * (0.12 + 0.76 * i / 6.0)
            mx = px + math.cos(a) * rx * 0.92
            my = py + ry * 0.9 + math.sin(a) * ry * 0.55
            rr = max(2, int((4 + (i % 3) * 2) * z))
            pygame.draw.circle(surf, (108, 78, 46), (int(mx), int(my)), rr)
            pygame.draw.circle(surf, (146, 108, 66), (int(mx), int(my - 2 * z)), max(1, rr - 2))
        # Покачивающаяся «шапка» из комьев — видно, где именно сидит димас:
        bob = math.sin(self.time * 5.0) * 3.0 * z
        cap_y = py - 4.0 * z + bob
        pygame.draw.ellipse(surf, (118, 86, 52), (int(px - rx * 0.5), int(cap_y - ry * 0.7),
                                                 int(rx), int(ry * 1.3)))
        pygame.draw.ellipse(surf, (158, 118, 72), (int(px - rx * 0.36), int(cap_y - ry * 0.75),
                                                  int(rx * 0.7), int(ry * 0.8)))
        self._last_player_rect = pygame.Rect(int(px - rx), int(py - ry * 2), rx * 2, int(ry * 4))
        draw_text(surf, self.app.fonts.current(12, bold=True),
                  f"подкоп {max(0.0, self.dig_timer):.1f}с",
                  (px, py - 42 * z), (236, 208, 152), anchor="center", outline=3)

    def _draw_dig_mound(self, surf: pygame.Surface) -> None:
        """Корень подкопа: земляной вал наползает на ноги, пока димас зарывается."""
        cam = self.camera
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        px, py = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        enter = max(0.01, float(self._ability_params("dig").get("enter_time", 1.5)))
        k = clamp(1.0 - self._dig_enter_t / enter, 0.0, 1.0)
        rx = max(8, int((18 + 26 * k) * z))
        ry = max(3, int((6 + 12 * k) * z))
        mound_y = py + 6 * z - 18 * k * z
        pygame.draw.ellipse(surf, (104, 74, 44), (int(px - rx), int(mound_y - ry), rx * 2, ry * 2))
        pygame.draw.ellipse(surf, (146, 106, 64), (int(px - rx * 0.78), int(mound_y - ry * 0.86),
                                                  max(2, int(rx * 1.56)), max(2, int(ry * 1.3))))
        draw_text(surf, self.app.fonts.current(12, bold=True), "зарываюсь…",
                  (px, py - 78 * z), (236, 208, 152), anchor="center", outline=3)

    def _draw_player(self, surf: pygame.Surface) -> None:
        from game.core.config import PLAYER_DRAW_HEIGHT, PLAYER_FEMBOY_HEIGHT
        a = self.app.assets
        cam = self.camera
        # Масштаб камеры: при Shift-отдалении димас (и его тени/ореолы) должен
        # уменьшаться вместе с миром, а не оставаться «гигантом» на весь экран.
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        px, py = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
        fem = self.femboy_timer > 0

        if self.state in ("dead",) or (self.state == "retry" and not self.retry_respawned):
            # Мёртвое тело лежит ПЛАШМЯ (`bob_corpse_surf`) на траве!
            corpse = zoom_scaled(a.bob_corpse_surf, z)
            draw_ground_ellipse(surf, px, py, 32 * z, max(2, int(12 * z)), (40, 62, 38), border=None, bw=0)
            cr = corpse.get_rect(center=(px, int(round(py - 8 * z))))
            surf.blit(corpse, cr)
            draw_text(surf, self.app.fonts.current(15, bold=True), "димас ботяра (не встал)", (px, py + 22), (255, 210, 210), anchor="center", outline=3)
            return

        draw_ground_ellipse(surf, px, py, (34 if not fem else 44) * z, max(2, int(13 * z)),
                            (28, 62, 32), border=None, bw=0)

        # Лёгкое пульсирующее свечение вокруг игрока от активных редких зелий!
        if self.state == "fight":
            glow_cols: list[tuple[int, int, int]] = []
            if self._poison_dmg_left > 0.0:
                glow_cols.append((86, 236, 98))
            if self._rainbow_ticks_left > 0:
                rr, rg, rb = colorsys.hsv_to_rgb((self.time * 0.55) % 1.0, 0.78, 1.0)
                glow_cols.append((int(rr * 255), int(rg * 255), int(rb * 255)))
            if self._speed_potion_timer > 0.0:
                glow_cols.append((78, 176, 255))
            if self._blink_no_cd_timer > 0.0:
                glow_cols.append((208, 118, 255))
            if glow_cols:
                pg_cache = getattr(self, "_player_glow_cache", None)
                if pg_cache is None:
                    pg_cache = {}
                    self._player_glow_cache = pg_cache
                g_rad = max(4, int(round((68 if fem else 52) * z)))
                g_cy = int(round(py - (70 if fem else 34) * z))
                pulse = 0.80 + 0.20 * math.sin(self.time * 5.8)
                # Если эффектов несколько — плавно переливаем главный ореол между их цветами (не уходит в белый!).
                if len(glow_cols) == 1:
                    gcol = glow_cols[0]
                else:
                    phase = (self.time * 1.4) % len(glow_cols)
                    i0 = int(phase)
                    i1 = (i0 + 1) % len(glow_cols)
                    f = phase - i0
                    c0, c1 = glow_cols[i0], glow_cols[i1]
                    gcol = (
                        int(c0[0] + (c1[0] - c0[0]) * f),
                        int(c0[1] + (c1[1] - c0[1]) * f),
                        int(c0[2] + (c1[2] - c0[2]) * f),
                    )
                # Тонкое светящееся кольцо на траве под игроком:
                ring_rx = int(round((46 if fem else 35) * z * (0.95 + 0.06 * math.sin(self.time * 5.2))))
                ring_ry = int(round(ring_rx * 0.38))
                pygame.draw.ellipse(surf, gcol, pygame.Rect(px - ring_rx, py - ring_ry, ring_rx * 2, ring_ry * 2), 2)
                # Настоящий мягкий радиальный градиент (обычный alpha-блит, НЕ белый диск!):
                qcol = (gcol[0] & 0xF0, gcol[1] & 0xF0, gcol[2] & 0xF0)
                gkey = (g_rad, qcol)
                gsurf = pg_cache.get(gkey)
                if gsurf is None:
                    if len(pg_cache) >= 48:
                        pg_cache.clear()
                    size = g_rad * 2
                    gsurf = pygame.Surface((size, size), pygame.SRCALPHA)
                    for step in range(18, 0, -1):
                        frac = step / 18.0
                        rad_i = max(1, int(round(g_rad * frac)))
                        a_i = int(round(115 * ((1.0 - frac) ** 1.7 + 0.04) * (1.0 if frac > 0.1 else 0.7)))
                        pygame.draw.circle(gsurf, (qcol[0], qcol[1], qcol[2], min(115, a_i)), (g_rad, g_rad), rad_i)
                    pg_cache[gkey] = gsurf
                ga = apply_alpha_cached(gsurf, int(round(255 * pulse)))
                surf.blit(ga, ga.get_rect(center=(px, g_cy)))
                # Лёгкие орбитирующие искорки-пузырьки для КАЖДОГО активного эффекта:
                for idx, sc_col in enumerate(glow_cols):
                    for s_i in range(2):
                        ang = self.time * (2.6 + idx * 0.45) + s_i * math.pi + idx * 1.15
                        sr_x = ((38 if fem else 30) + 5 * math.sin(self.time * 4.0 + s_i)) * z
                        sx_i = int(round(px + math.cos(ang) * sr_x))
                        sy_i = int(round(g_cy + (math.sin(ang * 1.3) * 14 - ((self.time * 18 + s_i * 15) % 24 - 12)) * z))
                        pygame.draw.circle(surf, sc_col, (sx_i, sy_i), 4)
                        pygame.draw.circle(surf, (255, 255, 255), (sx_i - 1, sy_i - 1), 1)

        # Кровь на спрайте: вариант выбирается по остатку HP (femboy — своя форма, без вариантов).
        blood_ratio = self._player_blood_ratio() if not fem else None
        raw_im = a.bob_sprite(self.player_dir, self.player_moving, self.time, femboy=fem,
                              blood_ratio=blood_ratio)
        target_h = int(round((PLAYER_FEMBOY_HEIGHT if fem else PLAYER_DRAW_HEIGHT) * z))  # 144 против 64 px!
        if raw_im.get_height() != target_h:
            sc = target_h / float(max(1, raw_im.get_height()))
            tw = max(1, int(round(raw_im.get_width() * sc)))
            pc = getattr(self, "_player_scale_cache", None)
            if pc is None:
                pc = {}
                self._player_scale_cache = pc
            pkey = (raw_im, tw, target_h)
            im = pc.get(pkey)
            if im is None:
                # 64 -> 160: с включённой кровью кадров-вариантов больше (9 порогов × 4 стороны),
                # иначе кэш чистился почти каждый кадр и масштабирование шло заново.
                if len(pc) >= 160:
                    pc.clear()
                im = ensure_srcalpha(pygame.transform.scale(raw_im, (tw, target_h)))
                pc[pkey] = im
        else:
            # Дальше по цепочке (масштаб/поворот/фликер) альфа не должна потеряться ни на шаг:
            im = ensure_srcalpha(raw_im)

        # Призрачные копии следуют по реальным предыдущим позициям игрока.
        if self.sobriety <= 40 and self.state == "fight":
            for pos, direction, born in self._ghost_trail:
                ghost = a.bob_sprite(direction, True, born, femboy=fem)
                if ghost.get_height() != target_h:
                    ghost = pygame.transform.scale(ghost, (max(1, round(ghost.get_width() * target_h / ghost.get_height())), target_h))
                ghost = ensure_srcalpha(ghost).copy()
                # кривая **0.75: хвост трейла затухает медленнее линейного — лента читается длиннее.
                # Дробь клампим в [0, 1]: время может убежать вперёд без _update_player
                # (рулетка/видео/пауза), и (отрицательное)**0.75 дало бы complex -> краш int().
                _frac = max(0.0, min(1.0, 1.0 - (self.time - born) / GHOST_TRAIL_LIFE))
                alpha = max(0, min(255, int(GHOST_TRAIL_ALPHA * _frac ** 0.75)))
                ghost.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
                ghost = ghost.premul_alpha()
                gx, gy = cam.world_to_screen_xy(pos.x, pos.y)
                surf.blit(ghost, ghost.get_rect(midbottom=(gx, gy)), special_flags=pygame.BLEND_PREMULTIPLIED)

        # Мерцание во время рывка или короткой неуязвимости:
        if self.invuln_timer > 0 and int(self.time * 22) % 2 == 0:
            im = apply_alpha_cached(im, 165)
        if getattr(self, "ejected", False):
            # Вылет от взрыва бочки (как на питбайке во 2-м дне сюжетки): тень на земле, сам димас — в воздухе и крутится.
            sh_r = max(6, int(20 * z))
            pygame.draw.ellipse(surf, (30, 60, 30, 140), (int(px - sh_r), int(py - 4), sh_r * 2, max(4, int(9 * z))))
            hop = int(math.sin(min(1.0, self.eject_t / 0.85) * math.pi) * 42 * z)
            work = im.copy()
            if work.get_alpha() < 255:
                work.fill((255, 255, 255, work.get_alpha()), special_flags=pygame.BLEND_RGBA_MULT)
            spun = ensure_srcalpha(pygame.transform.rotate(work.premul_alpha(), float(getattr(self, "eject_spin", 0.0))))
            r = spun.get_rect(midbottom=(px, py - hop))
            surf.blit(spun, r, special_flags=pygame.BLEND_PREMULTIPLIED)
            self._last_player_rect = r.copy()
            return
        if self.mode == MODE_FAMSUL and self.state == "fight" and self.sobriety <= 90:
            # Пьяное покачивание вращаем в PREMULTIPLIED пространстве: обычная интерполяция
            # к прозрачным ЧЁРНЫМ угловым пикселям даёт тёмную/чёрную кайму вокруг спрайта
            # (тот самый «чёрный фон» при скольжении/качании). Premultiplied углы = (0,0,0,0)
            # интерполируются корректно, и блит идёт строго с BLEND_PREMULTIPLIED:
            angle = 12.0 * math.sin(self.battle_time * 4.0)
            work = im.copy()
            if work.get_alpha() < 255:
                work.fill((255, 255, 255, work.get_alpha()), special_flags=pygame.BLEND_RGBA_MULT)
            rot = ensure_srcalpha(pygame.transform.rotate(work.premul_alpha(), angle))
            r = rot.get_rect(midbottom=(px, py))
            surf.blit(rot, r, special_flags=pygame.BLEND_PREMULTIPLIED)
        else:
            r = im.get_rect(midbottom=(px, py))
            surf.blit(im, r)
        self._last_player_rect = r.copy()

        # Кольцо парирования (`parry`) и щит (`shield`):
        if self.parry_timer > 0 or self.parry_flash > 0:
            rr = int((70 + (0.42 - self.parry_flash) * 76) * z) if self.parry_flash > 0 else int(68 * z)
            alpha_p = int(235 * max(0.0, min(1.0, self.parry_flash / 0.42))) if self.parry_flash > 0 else 235
            ps = pygame.Surface((rr * 2 + 16, rr * 2 + 16), pygame.SRCALPHA)
            pc_x, pc_y = rr + 8, rr + 8
            pygame.draw.circle(ps, (110, 238, 255, int(alpha_p * 0.25)), (pc_x, pc_y), rr)
            pygame.draw.circle(ps, (210, 255, 255, alpha_p), (pc_x, pc_y), rr, 4)
            pygame.draw.circle(ps, (120, 224, 255, int(alpha_p * 0.8)), (pc_x, pc_y), max(10, rr - 8), 2)
            for k in range(4):
                ang = self.time * 5.0 + k * (math.pi * 0.5)
                gx_ = int(pc_x + math.cos(ang) * rr)
                gy_ = int(pc_y + math.sin(ang) * rr)
                draw_spark_star(ps, gx_, gy_, 9.0 * z, (175, 250, 255, alpha_p), (255, 255, 255, alpha_p))
            surf.blit(ps, ps.get_rect(center=(px, int(round(py - 40 * z)))))
        if self.shield_timer > 0 and self.shield_hp > 0:
            rr = int(round((66 if not fem else 92) * z))
            _shield_max = float(self._ability_params("shield").get("hp", 45.0)) or 45.0
            hp_k = max(0.25, min(1.0, self.shield_hp / _shield_max))
            sh = pygame.Surface((rr * 2 + 14, rr * 2 + 14), pygame.SRCALPHA)
            sc_x, sc_y = rr + 7, rr + 7
            pygame.draw.circle(sh, (86, 212, 255, int(26 + 34 * hp_k)), (sc_x, sc_y), rr)
            # Шестиугольный узор-огранка внутри энергощита:
            hex_r = rr * 0.78
            hex_pts = [(sc_x + math.cos(self.time * 0.6 + i * math.tau / 6.0) * hex_r,
                        sc_y + math.sin(self.time * 0.6 + i * math.tau / 6.0) * hex_r) for i in range(6)]
            pygame.draw.polygon(sh, (150, 240, 255, int(45 + 55 * hp_k)), hex_pts, 2)
            pygame.draw.circle(sh, (135, 238, 255, int(130 + 90 * hp_k)), (sc_x, sc_y), rr, 3)
            # Глянцевая дуга-блик сверху слева:
            pygame.draw.arc(sh, (235, 255, 255, int(150 + 70 * hp_k)),
                            (sc_x - rr + 8, sc_y - rr + 8, (rr - 8) * 2, (rr - 8) * 2), 2.15, 2.95, 4)
            surf.blit(sh, sh.get_rect(center=(px, int(round(py - 38 * z)))))

        # Подпись игрока (всегда маленькими «димас ботяра»!) и таймер ульты:
        # во время добивания Сергея подпись над игроком скрыта.
        if self.state == "victory" and getattr(self, "finisher", None) is not None:
            self._last_player_tag_rect = None
        else:
            tag_y = py - (target_h + 18)
            tag_txt = "димас ботяра" if not fem else f"ФЕМБОЙ · {self.femboy_timer:.1f}с"
            f_tag = self.app.fonts.current(12, bold=True)
            vlr = getattr(self, "_last_vlad_label_rect", None)
            if vlr is not None and pygame.Rect(int(px - 95), int(tag_y - 10), 190, 20).colliderect(pygame.Rect(vlr).inflate(8, 8)):
                tag_y = min(tag_y, int(vlr.top) - 16)
            self._last_player_tag_rect = draw_text(surf, f_tag, tag_txt,
                      (px, tag_y), (255, 196, 246) if fem else (200, 242, 255), anchor="center", outline=3)

    # ------------------------------------------------------------------
    def _draw_beams_and_telegraphs(self, surf: pygame.Surface) -> None:
        """Лазеры босса СТРОГО из глаз стикеров `lasers`/`lasers2` через `assets.sergey_eye_positions`!"""
        cam = self.camera
        a = self.app.assets
        self._laser_zones = []
        pf = self._attack(*EYE_BEAM_ATTACKS)
        if pf:
            stem = pf.get("eyes_stem", "lasers")
            # Берём ровно тот `img.get_rect(midbottom=...)`, по которому сейчас на экране стикер (или его текущая позиция):
            im = a.sergey[stem]
            if getattr(self, "_last_boss_stem", None) == stem and hasattr(self, "_last_boss_rect"):
                rect = self._last_boss_rect
            else:
                sx, sy = cam.world_to_screen_xy(self.boss_pos.x, self.boss_pos.y)
                rect = im.get_rect(midbottom=(sx, sy))
            eyes_scr = a.sergey_eye_positions(stem, rect)
            # Те же направления лучей, что и в логике столкновений (`_tick_performance`):
            angles = list(pf.get("angles") or [pf.get("angle", 0.0) - 0.04, pf.get("angle", 0.0) + 0.04])
            firing = pf.get("phase") == "fire"
            # У тройного заряда в стадии виден только нужный глаз (0/1), углы лежат по порядку активных глаз:
            eye_idx = list(pf.get("cur_eye_idx") or [0, 1]) if pf.get("id") == "triple_charge" else list(range(len(eyes_scr)))
            for i, (ex, ey) in enumerate(eyes_scr):
                if i not in eye_idx:
                    continue
                k = eye_idx.index(i)
                ang = angles[k] if k < len(angles) else angles[-1]
                exw, eyw = cam.screen_to_world_xy(ex, ey)
                e2x, e2y = ex + math.cos(ang) * 3200.0, ey + math.sin(ang) * 3200.0
                # Для столкновений мировые точки берутся через eye_world_positions в самом `_tick_performance`;
                # сохраняем сюда и точки экрана для прозрачной проверки тестами:
                self._laser_zones.append({"x1": float(ex), "y1": float(ey), "x2": float(e2x), "y2": float(e2y),
                                          "screen": True, "stem": stem, "active": firing, "index": i})
                col = (255, 90, 225) if stem == "lasers2" else (110, 240, 255) if stem == "lasers3" else (75, 205, 255)
                if firing:
                    draw_energy_beam(surf, ex, ey, ang, float(pf["half_w"]), col, self.time, length=3200.0)
                else:
                    # Широкая приглушённая полоса будущего луча + бегущий пунктир из точного зрачка:
                    pygame.draw.line(surf, tuple(int(c * 0.28) for c in col), (ex, ey), (e2x, e2y), int(pf["half_w"] * 2.5))
                    scroll = (self.time * 120.0) % 48.0
                    for step in range(-48, 2400, 48):
                        s0 = max(0.0, step + scroll)
                        s1 = s0 + 22.0
                        x_a = ex + math.cos(ang) * s0
                        y_a = ey + math.sin(ang) * s0
                        x_b = ex + math.cos(ang) * s1
                        y_b = ey + math.sin(ang) * s1
                        pygame.draw.line(surf, col, (x_a, y_a), (x_b, y_b), 3)
                    draw_spark_star(surf, int(ex), int(ey), 10.0 + 3.0 * math.sin(self.time * 24.0), col)

        # Фиолетовый луч очкарика (`nerd_beam`):
        pf = self._attack("nerd_beam")
        if pf:
            ox, oy = cam.world_to_screen_xy(self.boss_pos.x, self.boss_pos.y - 98.0)
            ang = pf["angle"]
            ex, ey = ox + math.cos(ang) * 2400.0, oy + math.sin(ang) * 2400.0
            if pf["t"] >= pf["windup"]:
                draw_energy_beam(surf, ox, oy, ang, float(pf.get("half_w", 18.0)), (195, 92, 255), self.time, length=2400.0)
            else:
                # Тёмно-красная полоса честной ширины будущего луча (40px) под бегущим прицелом:
                pygame.draw.line(surf, (96, 22, 26), (ox, oy), (ex, ey), 40)
                scroll = (self.time * 135.0) % 56.0
                for step in range(-56, 2400, 56):
                    s0 = max(0.0, step + scroll)
                    s1 = s0 + 32.0
                    x_a = ox + math.cos(ang) * s0
                    y_a = oy + math.sin(ang) * s0
                    x_b = ox + math.cos(ang) * s1
                    y_b = oy + math.sin(ang) * s1
                    pygame.draw.line(surf, (150, 18, 18), (x_a, y_a), (x_b, y_b), 10)
                    pygame.draw.line(surf, (255, 58, 58), (x_a, y_a), (x_b, y_b), 4)
                draw_spark_star(surf, int(ox), int(oy), 13.0 + 3.0 * math.sin(self.time * 24.0), (255, 62, 62))

    # ------------------------------------------------------------------
    def _draw_projectiles(self, surf: pygame.Surface) -> None:
        a = self.app.assets
        cam = self.camera
        # Снаряды — мировые объекты: при Shift-отдалении они тоже уменьшаются
        # (и радиусы, и сами спрайты), иначе летящие «пули» были бы больше арены.
        z = float(getattr(cam, "zoom", 1.0)) or 1.0
        for p in self.projectiles:
            sx, sy = cam.world_to_screen_xy(p["x"], p["y"])
            k = p.get("kind")
            r = int(round(p.get("r", 12) * z))
            if k == "mana":
                col_glow = (255, 225, 110) if p.get("reflected") else (110, 230, 255)
                pygame.draw.circle(surf, col_glow, (sx, sy), r + max(1, int(5 * z)))
                im = zoom_scaled(a.proj_mana, z)
                surf.blit(im, im.get_rect(center=(sx, sy)))
            elif k == "heart":
                im = zoom_scaled(a.proj_heart, z)
                surf.blit(im, im.get_rect(center=(sx, sy)))
            elif k == "head":
                # Вращающиеся головы `famsul_head` (~42px диаметром, без боксов!):
                ang_i = int(abs(p.get("spin", 0.0)) / 15.0) % len(self._head_spin_surf)
                # Пересчёт готовой серии на компактные 42px:
                hs = zoom_scaled(self._spin_head_42[ang_i], z)
                surf.blit(hs, hs.get_rect(center=(sx, sy)))
            elif k == "flag":
                # Готовый флаг Израиля из библиотеки ассетов (предрендер 110×80, тут только масштаб+блит):
                flag_im = getattr(a, "flag_surf", None)
                if flag_im is not None:
                    scaled = getattr(self, "_flag_proj_surf", None)
                    if scaled is None:
                        scaled = self._flag_proj_surf = ensure_srcalpha(pygame.transform.scale(flag_im, (44, 32)))
                    flag_s = zoom_scaled(scaled, z)
                    surf.blit(flag_s, flag_s.get_rect(center=(sx, sy)))
                else:
                    draw_mini_flag(surf, pygame.Rect(sx - int(22 * z), sy - int(16 * z),
                                                     max(6, int(44 * z)), max(4, int(32 * z))))
            elif k == "neuro":
                # Нейро-орб: сияющая сфера с двумя встречными орбитами-дугами:
                draw_neuro_orb(surf, sx, sy, r, p.get("spin", 0.0))
            elif k == "cork":
                # Пробка шампанского: обычная 26×18 или ГИГАНТСКАЯ 130×90 в салюте (×5).
                # Повороты кешируются с шагом 5° — большие спрайты не пересоздаются каждый кадр:
                giant = bool(p.get("giant"))
                cork_im = a.cork_giant_surf if giant else a.cork_surf
                if cork_im is None:
                    cork_im = pygame.Surface((26, 18), pygame.SRCALPHA)
                    pygame.draw.rect(cork_im, (232, 196, 130), (2, 4, 18, 10), border_radius=4)
                    pygame.draw.rect(cork_im, (246, 210, 80), (17, 2, 8, 14), border_radius=3)
                angle_idx = int(round(float(p.get("spin", 0.0)) / 5.0)) % 72
                cache_key = (giant, angle_idx)
                rim = self._cork_rot_cache.get(cache_key)
                if rim is None:
                    rim = pygame.transform.rotate(ensure_srcalpha(cork_im), -angle_idx * 5.0)
                    self._cork_rot_cache[cache_key] = rim
                rim = zoom_scaled(rim, z)
                surf.blit(rim, rim.get_rect(center=(sx, sy)))
            elif k == "split_orb":
                # Разделяшка: многослойная изумрудная капсула с тремя орбитальными ядрами:
                draw_split_orb(surf, sx, sy, r, p.get("spin", 0.0), p.get("orb_color"))
            else:
                col = p.get("orb_color") or (110, 215, 255)
                orb_im = get_orb_sprite(col, r)
                surf.blit(orb_im, orb_im.get_rect(center=(sx, sy)))
            # Контур обозначает опасные снаряды, которые пока нельзя отразить.
            if not p.get("from_player") and not self._can_reflect(p):
                outline_r = max(r + max(2, int(6 * z)),
                                int((27 if k == "head" else 28 if k == "flag" else 0) * z))
                pygame.draw.circle(surf, (60, 185, 255), (sx, sy), max(3, outline_r),
                                   max(1, int(3 * z)))

    @property
    def _spin_head_42(self):
        if not hasattr(self, "_spin_head_42_cache"):
            hb = self.app.assets.famsul_head_base
            small = pygame.transform.smoothscale(hb, (34, 40)) if hb is not None else pygame.Surface((34, 40), pygame.SRCALPHA)
            self._spin_head_42_cache = [pygame.transform.rotate(small, k * 15.0) for k in range(24)]
        return self._spin_head_42_cache

    # ------------------------------------------------------------------
    def _draw_rain(self, surf: pygame.Surface) -> None:
        """Ливень «Электрического стула»: тёмная пелена и косые струи поверх мира."""
        pf = self._attack("electric_chair")
        if pf is None:
            return
        sw, sh = surf.get_size()
        power = max(0.0, min(1.0, pf["t"] / 0.6, (pf["dur"] - pf["t"]) / 0.6))
        veil = getattr(self, "_rain_veil", None)
        if veil is None or veil.get_size() != (sw, sh):
            veil = pygame.Surface((sw, sh))
            veil.fill((16, 28, 58))
            self._rain_veil = veil
        veil.set_alpha(int(84 * power))
        surf.blit(veil, (0, 0))
        for i in range(int(150 * power)):
            # Псевдослучайная, но стабильная раскладка капель без обращения к rng боя:
            fall = (i * 0.754877 + self.time * (1.5 + (i % 5) * 0.16)) % 1.0
            y = int(fall * (sh + 60)) - 40
            x = int((i * 0.618034 % 1.0) * (sw + 120) - fall * 90)
            length = 16 + (i % 4) * 5
            pygame.draw.line(surf, (150, 186, 222), (x, y), (x - length // 5, y + length), 1 + (i % 3 == 0))

    def _draw_hazard_bodies(self, surf: pygame.Surface) -> None:
        a = self.app.assets
        cam = self.camera
        # `cz` — масштаб камеры (Shift-отдаление). Внутри блоков уже есть локальная
        # `z` — высота падения объекта в мировых единицах, поэтому имена не смешиваем.
        cz = float(getattr(cam, "zoom", 1.0)) or 1.0
        for hz in self.hazards:
            k = hz["kind"]
            if k == "lightning":
                if hz["struck"]:
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    top = min(-20, sy - 200)
                    n = len(hz["bends"])
                    pts = [(sx, sy)] + [(int(sx + bend * cz), int(sy + (top - sy) * (i + 1) / n))
                                        for i, bend in enumerate(hz["bends"])]
                    fade = 1.0 - (hz["t"] - hz["warn_dur"]) / CHAIR_BOLT_LIFE
                    pygame.draw.lines(surf, (96, 170, 255), False, pts, max(3, int(11 * fade * cz)))
                    pygame.draw.lines(surf, (244, 251, 255), False, pts, max(1, int(4 * fade * cz)))
            elif k == "snow":
                if hz["phase"] == "fly":
                    u = min(1.0, hz["t"] / SNOW_FLIGHT)
                    sx, sy = cam.world_to_screen_xy(hz["sx"] + (hz["x"] - hz["sx"]) * u,
                                                    hz["sy"] + (hz["y"] - hz["sy"]) * u)
                    pos = (int(sx), int(sy - math.sin(math.pi * u) * 60.0 * cz))
                    pygame.draw.circle(surf, (176, 208, 236), pos, max(4, int(15 * cz)))
                    pygame.draw.circle(surf, (250, 253, 255), pos, max(3, int(12 * cz)))
            elif k == "tomato_drop":
                t = hz["t"]
                if t >= 0 and t < hz["dur"] and not hz.get("exploded"):
                    u = t / hz["dur"]
                    x = hz["sx"] + (hz["x"] - hz["sx"]) * u
                    y = hz["sy"] + (hz["y"] - hz["sy"]) * u
                    z = math.sin(math.pi * u) * 230.0
                    sx, sy = cam.world_to_screen_xy(x, y)
                    im = pygame.transform.rotate(zoom_scaled(a.tomato_surf, cz), -u * 540.0)
                    surf.blit(im, im.get_rect(center=(sx, int(sy - z * cz))))
            elif k == "burger":
                t = hz["t"]
                if 0 <= t < hz["fall_dur"] and not hz.get("exploded"):
                    prg = t / hz["fall_dur"]
                    h_above = (1.0 - prg) * 560.0
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    im = pygame.transform.scale(
                        a.burger_surf,
                        (max(1, int(a.burger_surf.get_width() * 1.7 * cz)),
                         max(1, int(a.burger_surf.get_height() * 1.7 * cz))))
                    surf.blit(im, im.get_rect(midbottom=(sx, int(sy - h_above * cz))))
            elif k in ("bomb", "plane_bomb"):
                z = max(0.0, float(hz.get("z", 0.0)))
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                is_cluster = bool(hz.get("cluster"))
                # Мягкий дымный шлейф и отличие кассетной бомбы от осколочной:
                tail_bot = sy - int(z * cz) - int(28 * cz)
                for ti, tr in enumerate((7, 5, 4)):
                    ty = tail_bot - ti * int(13 * cz)
                    tc = (255, 210, 110) if is_cluster else (225, 220, 225)
                    pygame.draw.circle(surf, tc, (sx + (ti % 2 * 2 - 1), ty), max(1, int(tr * cz)))
                if is_cluster:
                    glow = get_glow_surface(max(4, int(24 * cz)), (255, 190, 56))
                    surf.blit(apply_alpha_cached(glow, 130), glow.get_rect(center=(sx, sy - int(z * cz) - int(20 * cz))))
                bw_, bh_ = (38, 46) if is_cluster else (34, 42)
                im = pygame.transform.scale(a.bomb_surf, (max(1, int(bw_ * cz)), max(1, int(bh_ * cz))))
                surf.blit(im, im.get_rect(midbottom=(sx, int(sy - z * cz))))
                if is_cluster:
                    for ox in (-9, 0, 9):
                        cx_o, cy_o = sx + int(ox * cz), sy - int(z * cz) - int(20 * cz)
                        pygame.draw.circle(surf, (255, 226, 98), (cx_o, cy_o), max(1, int(4 * cz)))
                        pygame.draw.circle(surf, (130, 62, 12), (cx_o, cy_o), max(1, int(4 * cz)), 1)
            elif k == "tnt":
                if not hz.get("exploded"):
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    tnt_im = zoom_scaled(get_tnt_sprite(), cz)
                    # Лёгкое дрожание перед самым взрывом:
                    prg = min(1.0, hz["t"] / max(0.1, hz["fuse"]))
                    j_x = int(math.sin(self.time * 55.0) * 2.5 * cz) if prg > 0.72 else 0
                    surf.blit(tnt_im, tnt_im.get_rect(midbottom=(sx + j_x, sy + int(6 * cz))))
                    # Яркая звезда-искра на кончике изогнутого фитиля:
                    sp_r = (6.0 + 4.0 * (0.5 + 0.5 * math.sin(self.time * 32.0))) * cz
                    draw_spark_star(surf, sx + j_x + int(17 * cz), sy - int(47 * cz), sp_r, (255, 186, 48))
            elif k == "telegram_card":
                t = hz["t"]
                if 0 <= t < hz["fall_dur"] and not hz.get("exploded"):
                    shots = a.telegram_shots
                    if shots:
                        shot_im = shots[int(hz.get("shot", 0)) % len(shots)][1]
                        # Кэш уменьшенных карточек — большие исходные скрины не масштабируем каждый кадр:
                        cache = getattr(self, "_telegram_card_cache", None)
                        if cache is None:
                            cache = self._telegram_card_cache = {}
                        idx = int(hz.get("shot", 0)) % len(shots)
                        if idx not in cache:
                            sw = 168
                            sh = max(40, int(sw * shot_im.get_height() / max(1, shot_im.get_width())))
                            cache[idx] = pygame.transform.smoothscale(shot_im, (sw, sh))
                        card = cache[idx]
                        card_r = pygame.transform.rotate(card, -math.degrees(float(hz.get("rot", 0.0))))
                        card_r = zoom_scaled(card_r, cz)
                        prg = t / hz["fall_dur"]
                        z = (1.0 - prg) * 430.0
                        sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                        surf.blit(card_r, card_r.get_rect(center=(sx, int(sy - z * cz))))
            elif k == "phosphor_bomb":
                if not hz.get("exploded"):
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    z = max(0.0, (1.0 - hz["t"] / hz["warn_dur"]) * 420.0)
                    # Отчётливый ядовито-зелёный химический ореол (не путать с обычной бомбой!):
                    pglow = get_glow_surface(max(4, int(26 * cz)), (128, 255, 132))
                    surf.blit(apply_alpha_cached(pglow, 155),
                              pglow.get_rect(center=(sx, int(sy - z * cz) - int(18 * cz))))
                    im = pygame.transform.scale(a.bomb_surf, (max(1, int(30 * cz)), max(1, int(38 * cz))))
                    surf.blit(im, im.get_rect(midbottom=(sx, int(sy - z * cz))))
                    pygame.draw.circle(surf, (190, 255, 185), (sx, int(sy - z * cz) - int(17 * cz)),
                                       max(1, int(6 * cz)))
                    pygame.draw.circle(surf, (24, 96, 36), (sx, int(sy - z * cz) - int(17 * cz)),
                                       max(1, int(6 * cz)), 1)
            elif k == "fire":
                sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                # Органические многослойные языки пламени вместо плоских треугольников:
                for j in range(6):
                    ang = j * (math.tau / 6.0) + 0.35
                    fx = sx + math.cos(ang) * hz["r"] * (0.36 if j % 2 == 0 else 0.50) * cz
                    fy = sy + math.sin(ang) * hz["r"] * 0.24 * cz
                    sc_i = max(3, int((28 if j % 2 == 0 else 22) * cz))
                    flame_im = get_flame_sprite(sc_i)
                    wob_y = int(4 * math.sin(self.time * 12.0 + j * 1.9) * cz)
                    wob_x = int(2 * math.cos(self.time * 9.0 + j * 2.3) * cz)
                    surf.blit(flame_im, flame_im.get_rect(midbottom=(int(fx + wob_x),
                                                                    int(fy + 8 * cz + wob_y))))
                center_fl = get_flame_sprite(max(4, int(38 * cz)))
                surf.blit(center_fl, center_fl.get_rect(
                    midbottom=(sx, sy + int(6 * cz) + int(3 * math.sin(self.time * 14.0) * cz))))
            elif k == "rocket":
                if hz.get("falling") and not hz.get("exploded"):
                    sx, sy = cam.world_to_screen_xy(hz["x"], hz["y"])
                    z = float(hz.get("z", 0.0))
                    # Ракета носом ВНИЗ (`rocket_surf` изначально носом ВВЕРХ -> поворот на 180°):
                    rim = pygame.transform.rotate(zoom_scaled(a.rocket_surf, cz), 180)
                    surf.blit(rim, rim.get_rect(center=(sx, int(sy - z * cz))))
                    # Многослойное реактивное пламя и дымный хвост сверху корпуса:
                    fl_im = pygame.transform.flip(get_flame_sprite(max(4, int(26 * cz))), False, True)
                    surf.blit(fl_im, fl_im.get_rect(midbottom=(sx, int(sy - z * cz) - int(32 * cz))))
                    for ti, tr in enumerate((9, 7, 5)):
                        pygame.draw.circle(
                            surf, (230, 224, 218),
                            (sx + int((ti % 2 * 4 - 2) * cz),
                             int(sy - z * cz) - int(74 * cz) - ti * int(13 * cz)),
                            max(1, int(tr * cz)))

    # ------------------------------------------------------------------
    def _draw_planes(self, surf: pygame.Surface) -> None:
        a = self.app.assets
        cam = self.camera
        cz = float(getattr(cam, "zoom", 1.0)) or 1.0
        for pl in self.planes:
            sx, sy = cam.world_to_screen_xy(pl["x"], pl["y"])
            z = float(pl.get("z", 230.0))
            # Тень самолёта на траве:
            draw_ground_ellipse(surf, sx, sy, 38 * cz, max(2, int(14 * cz)), (36, 70, 38), border=None, bw=0)
            # Настоящий самолёт `kenney_pixel-shmup` `Ships/` (словарь int -> Surface), нос ВВЕРХ -> по углу полёта:
            sid = int(pl.get("sid", 0))
            im = zoom_scaled(a.ship_rotated(sid, float(pl.get("angle", 0.0)), 1.55), cz)
            # Самолёт чуть скошен перспективно? Оставляем честный `ship_rotated` в точке (sx, sy - z):
            surf.blit(im, im.get_rect(center=(sx, int(sy - z * cz))))

    # ------------------------------------------------------------------
    def _top_ui_rects(self, surf: pygame.Surface) -> list[pygame.Rect]:
        """Прямоугольники верхних панелей HUD, кнопки рулетки и баннеров событий — сюда текст не пускаем."""
        sw = surf.get_width()
        # Верх HUD теперь лёгкий: полоса Сергея по центру и (если подобрана)
        # иконка карты музея слева. Подсказок управления и правых плашек
        # («Фам Суль», «ДРОП ИДЁТ», рулетка) больше нет — места под них не держим.
        rects = [pygame.Rect(sw // 2 - 320, 6, 640, 92)]
        if getattr(self, "anime_map_carried", False):
            rects.append(pygame.Rect(14, 12, 258, 46))
        rb = getattr(self, "roulette_btn_rect", None)
        if rb is not None:
            rects.append(pygame.Rect(rb).inflate(16, 14))
        if getattr(self, "_virus", None) is not None:
            rects.append(pygame.Rect(sw // 2 - 330, 100, 660, 196))
        from game.ui.widgets import fit_font as _fit_n
        if self.state == "fight" and self.roulette is None and self.tiktok is None and not self.paused and self.fx.floating_texts:
            ny = 104
            for ft in self.fx.floating_texts[-2:]:
                bf = _fit_n(self.app.fonts, ft["text"], 22, 570, bold=True)
                ny += bf.get_height()
                if ft.get("sub"):
                    sf = _fit_n(self.app.fonts, ft["sub"], 13, 570, bold=False)
                    ny = (ny + 2) + sf.get_height() + 12
                else:
                    ny = ny + 10
            rects.append(pygame.Rect(sw // 2 - 300, 98, 600, max(6, ny - 98)))
        return rects

    def _draw_bubbles(self, surf: pygame.Surface) -> None:
        cam = self.camera
        font = self.app.fonts.current(13)
        # Сначала реплика компаньонки, потом Сергея (чтобы при двух пузырях они не наезжали друг на друга):
        order = [k for k in (self.companion_name, "Влад", "Сергей") if k in self.bubbles]
        for k in self.bubbles.keys():
            if k not in order:
                order.append(k)
        used_rects: list[pygame.Rect] = []
        sw, sh = surf.get_width(), surf.get_height()
        # Запрещённые зоны: верхний HUD + баннеры notices, затем подписи персонажей, затем соседние пузыри:
        hud_zones = self._top_ui_rects(surf)
        label_zones: list[pygame.Rect] = []
        ptr = getattr(self, "_last_player_tag_rect", None)
        if ptr is not None:
            label_zones.append(pygame.Rect(ptr).inflate(16, 10))
        hp_b = getattr(self, "_last_boss_hp_bar_rect", None)
        if hp_b is not None and self.state != "dead":
            label_zones.append(pygame.Rect(hp_b).inflate(8, 6))
        comp_l = getattr(self, "_last_comp_label_rect", None)
        if comp_l is not None:
            label_zones.append(pygame.Rect(comp_l).inflate(10, 6))
        vlr = getattr(self, "_last_vlad_label_rect", None)
        if getattr(self, "_vlad_active_t", 0.0) > 0.0 and vlr is not None:
            label_zones.append(pygame.Rect(vlr).inflate(12, 8))
        # Тела/спрайты героев (чтобы реплики висели на траве рядом или над ними, не закрывая лица и бутылки!):
        body_zones: list[pygame.Rect] = []
        for br_obj in (
            getattr(self, "_last_boss_rect", None),
            getattr(self, "_last_comp_rect", None),
            getattr(self, "_last_player_rect", None),
        ):
            if br_obj is not None and br_obj.width > 0:
                body_zones.append(pygame.Rect(br_obj).inflate(12, 10))
        vbr = getattr(self, "_last_vlad_rect", None)
        if getattr(self, "_vlad_active_t", 0.0) > 0.0 and vbr is not None:
            body_zones.append(pygame.Rect(vbr).inflate(10, 8))
        # Пузыри живут строго выше нижнего HUD (панель Влада на y=sh-236, bar/sk с y=sh-156) и выше субтитров:
        bottom_lim = sh - 246
        avoid_all = hud_zones + label_zones + body_zones
        for who in order:
            b = self.bubbles[who]
            if who == "Сергей":
                bx, by = cam.world_to_screen_xy(self.boss_pos.x, self.boss_pos.y)
                b_left = bx + 72
                if b_left + 260 > sw - 12:
                    b_left = bx - 72 - 270
                center_cand = (b_left + 130, by - 118)
            elif who == self.companion_name:
                bx, by = cam.world_to_screen_xy(self.companion_pos.x, self.companion_pos.y)
                center_cand = (bx, by - 176)
            elif who == "Влад" and vbr is not None and getattr(self, "_vlad_active_t", 0.0) > 0.0:
                center_cand = (vbr.centerx - 175, vbr.centery - 40)
            else:
                bx, by = cam.world_to_screen_xy(self.player_pos.x, self.player_pos.y)
                center_cand = (bx - 175, by - 162)
            lines = bubble_lines(font, b["text"])
            bw, bh = bubble_size(font, lines)
            cx_b, cy_b = center_cand
            r = pygame.Rect(int(cx_b - bw // 2), int(cy_b - bh // 2), bw, bh)
            r.x = max(10, min(sw - bw - 10, r.x))
            r.y = max(108, min(bottom_lim - bh, r.y))

            for _ in range(40):
                hit = None
                for obs in avoid_all:
                    if r.colliderect(obs):
                        hit = obs
                        break
                if hit is None:
                    for ur in used_rects:
                        if r.colliderect(ur):
                            hit = ur
                            break
                if hit is None:
                    break
                cands = [
                    (r.x, hit.top - bh - 6),
                    (r.x, hit.bottom + 6),
                    (hit.left - bw - 6, r.y),
                    (hit.right + 6, r.y),
                ]
                ok = []
                for nx, ny in cands:
                    tx = max(10, min(sw - bw - 10, int(nx)))
                    ty = max(108, min(bottom_lim - bh, int(ny)))
                    pen = abs(tx - nx) + abs(ty - ny)
                    d2 = (tx - r.x) ** 2 + (ty - r.y) ** 2
                    ok.append((d2 + pen * pen * 4, tx, ty))
                ok.sort(key=lambda t: t[0])
                _, tx, ty = ok[0]
                if (tx, ty) == (r.x, r.y):
                    r.y = max(108, min(bottom_lim - bh, r.y + 14))
                else:
                    r.x, r.y = tx, ty

            used_rects.append(r.copy())
            draw_bubble(surf, r, who, lines, font)

    # ------------------------------------------------------------------
    def draw_subtitles_layer(self, surf: pygame.Surface) -> None:
        """Субтитры EN + RU поверх эмоций и всего боя (вызывается из App.draw ПОСЛЕ эмоций).

        Строго скрыты в пустых окнах LRC и на паузе/в ТикТоке/рулетке/видео.
        """
        subs_ok = (
            self.mode == MODE_FAMSUL
            and self.subtitles is not None
            and self.app.settings.get("show_subtitles", True)
            and self.state == "fight"
            and not self.world_paused()
            and getattr(self.app, "video_overlay", None) is None
        )
        if subs_ok:
            ts = self._song_pos()
            self._last_subtitle_drawn = self.subtitles.active_cue(ts)
            if self._last_subtitle_drawn is not None:
                # Центральный коридор до ~610px в самом растянутом виде (между панелями x=318 и x=956), низ на sh-10:
                self.subtitles.render_to(surf, ts, max_box_w=410, bottom_margin=10)
        else:
            self._last_subtitle_drawn = None

    def _draw_hud(self, surf: pygame.Surface) -> None:
        sw, sh = surf.get_size()
        fm = self.app.fonts

        # --- ВЕРХ ЦЕНТРА: одна компактная полоса HP Сергея ---
        # Раньше сверху висели сразу три панели: имя режима («Сергей + Аня»),
        # «Диам. 2560 · Обзор 1280», название трека, тайминг песни и таймер до
        # следующего дропа. Это дублировало полосу босса и засоряло экран, поэтому
        # осталось только нужное в бою: HP Сергея, его фаза и активные угрозы.
        stunned = self.boss_stun > 0
        panel_border = (255, 214, 60) if stunned else (255, 108, 138)
        boss_panel = pygame.Rect((sw - 600) // 2, 12, 600, 72)
        self._boss_panel_rect = boss_panel
        draw_round_panel(surf, boss_panel, fill=(24, 24, 42), border=panel_border,
                         radius=14, width=3, shadow=True)
        boss_name = "Сергей"
        if stunned:
            _src = str(getattr(self, "_stun_source", "") or "")
            boss_name = f"Сергей · оглушён ({_src})" if _src else "Сергей · оглушён"
        draw_text(surf, fit_font_v(fm, boss_name, 18, boss_panel.w - 150, bold=True),
                  boss_name, (boss_panel.x + 16, boss_panel.y + 7),
                  (255, 230, 90) if stunned else (255, 156, 176))
        # Фаза боя — тремя точками в правом верхнем углу панели (без лишнего текста).
        for i in range(3):
            pip_x = boss_panel.right - 22 - (2 - i) * 20
            pip_y = boss_panel.y + 17
            on = i < int(self.boss_phase)
            pygame.draw.circle(surf, (255, 122, 152) if on else (78, 70, 96), (pip_x, pip_y), 6)
            if on:
                pygame.draw.circle(surf, (255, 232, 240), (pip_x, pip_y), 6, 2)
        bar_fill = (255, 214, 40) if stunned else (240, 66, 98)
        bar_bg = (96, 78, 10) if stunned else (54, 26, 40)
        hp_bar = pygame.Rect(boss_panel.x + 16, boss_panel.y + 34, boss_panel.w - 32, 28)
        draw_bar(surf, hp_bar, self.boss_hp / max(1.0, self.boss_max_hp), bar_fill, bar_bg,
                 border=(255, 214, 222), radius=6)
        draw_text(surf, fm.current(16, bold=True),
                  f"{int(math.ceil(self.boss_hp))} / {int(self.boss_max_hp)}",
                  hp_bar.center, (255, 255, 255), anchor="center", outline=2)

        # Активные угрозы — компактной стопкой сразу под панелью Сергея.
        alert_y = boss_panel.bottom + 30
        if getattr(self, "_blackout_t", None) is not None and self.state == "fight":
            left = max(0.0, self._blackout_t)
            hot = left <= 3.0 and int(self.time * 4) % 2 == 0
            draw_text(surf, fm.current(24, bold=True), f"ДО ОТКЛЮЧКИ {math.ceil(left)}",
                      (sw // 2, alert_y), (255, 110, 60) if hot else (255, 62, 62),
                      anchor="midtop", outline=3)
            alert_y += 30
        if self._time_stop_timer > 0.0 and self.state == "fight":
            draw_text(surf, fm.current(20, bold=True),
                      f"СЕКУНДНАЯ ПАУЗА · {self._time_stop_timer:.1f} с",
                      (sw // 2, alert_y), (140, 210, 255), anchor="midtop", outline=3)
            alert_y += 26
        if self._last_stand_timer > 0.0 and self.state == "fight":
            draw_text(surf, fm.current(18, bold=True),
                      f"ПРЕДСМЕРТНЫЙ РЫВОК ×2 · {self._last_stand_timer:.1f} с",
                      (sw // 2, alert_y), (255, 110, 110), anchor="midtop", outline=3)

        # --- ЛЕВЫЙ ВЕРХНИЙ УГОЛ: подсказки управления убраны полностью ---
        # Плашка «[Shift] обзор · [Esc] пауза» больше не рисуется: управление
        # видно в настройках/паузе, а в бою она лишь занимала экран.
        # Подобранная карта музея — иконкой в интерфейсе слева вверху:
        if self.anime_map_carried:
            self._draw_anime_map_chip(surf, fm)

        # --- ПРАВЫЙ ВЕРХНИЙ УГОЛ: плашки убраны ---
        # «Фам Суль N/40» (хмель до оглушения), «ДРОП ИДЁТ — ДЕРЖИСЬ!» и кнопка
        # «Шот-рулетка [B] ГОТОВА!» больше не рисуются. Рулетка появляется только
        # сама (авто-таймер), вручную её открыть нельзя — кнопки нет вовсе.
        self.roulette_btn_rect = None

        # --- ЛЕВЫЙ НИЖНИЙ УГОЛ: HP и мана димаса ---
        bar_panel_h = 122 if self.mode == MODE_FAMSUL else 96
        bar_panel = pygame.Rect(14, sh - bar_panel_h - 14, 304, bar_panel_h)
        draw_round_panel(surf, bar_panel, fill=(22, 30, 40), border=(120, 224, 255), radius=12, width=2, shadow=True)
        draw_text(surf, fm.current(14, bold=True), "димас ботяра" + (" (ФЕМБОЙ!)" if self.femboy_timer > 0 else ""), (bar_panel.x + 12, bar_panel.y + 7), (255, 196, 240) if self.femboy_timer > 0 else (200, 240, 255))
        # HP 140:
        draw_bar(surf, (bar_panel.x + 12, bar_panel.y + 30, bar_panel.w - 24, 22), self.player_hp / max(1.0, self.max_player_hp), (92, 226, 112), (44, 34, 42), border=(210, 255, 216), radius=5)
        draw_text(surf, fm.current(14, bold=True), f"HP {int(math.ceil(self.player_hp))}/{int(self.max_player_hp)}", (bar_panel.centerx, bar_panel.y + 41), (255, 255, 255), anchor="center", outline=1)
        # Мана 100 (+3/с):
        draw_bar(surf, (bar_panel.x + 12, bar_panel.y + 60, bar_panel.w - 24, 22), self.player_mana / max(1.0, self.max_player_mana), (78, 182, 255), (26, 36, 54), border=(180, 235, 255), radius=5)
        _regen_lbl = "10" if self.femboy_timer > 0 else ("%g" % (PLAYER_MANA_REGEN * float((getattr(self, "_loadout_stats", None) or {}).get("mana_regen_mult", 1.0))))
        draw_text(surf, fm.current(13, bold=True), f"Мана {int(self.player_mana)}/{int(self.max_player_mana)} (+{_regen_lbl}/с)", (bar_panel.centerx, bar_panel.y + 70), (255, 255, 255), anchor="center", outline=1)
        if self.mode == MODE_FAMSUL:
            value = self.sobriety
            draw_bar(surf, (bar_panel.x + 12, bar_panel.y + 90, bar_panel.w - 24, 22), value / 100,
                     (230, 180, 78) if value > 35 else (240, 82, 95), (45, 30, 40), border=(255, 220, 160), radius=5)
            draw_text(surf, fm.current(13, bold=True), f"Трезвость {math.ceil(value)}%", (bar_panel.centerx, bar_panel.y + 101), (255, 255, 255), anchor="center", outline=1)
        # (Строка «Мана потрачено: N (ачивка ≤40!)» убрана: это была не боевая
        # информация, а подсказка про достижение — она только засоряла плашку.)

        # Анимированные иконки активных эффектов редких зелий (над плашкой Влада):
        chips: list[tuple[str, tuple[int, int, int], pygame.Surface | None, float]] = []
        a_hud = self.app.assets
        if self._poison_dmg_left > 0.0:
            frac = max(0.0, min(1.0, self._poison_dmg_left / max(1.0, float(POISON_TOTAL_DMG))))
            chips.append((f"-{int(math.ceil(self._poison_dmg_left))} яд", (92, 236, 98), a_hud.poison_potion_surf, frac))
        if self._rainbow_ticks_left > 0:
            rr, rg, rb = colorsys.hsv_to_rgb((self.time * 0.55) % 1.0, 0.78, 1.0)
            rb_col = (int(rr * 255), int(rg * 255), int(rb * 255))
            frac = max(0.0, min(1.0, self._rainbow_ticks_left / max(1.0, float(RAINBOW_TICKS))))
            chips.append((f"+{int(math.ceil(self._rainbow_hp_left))}/+{int(math.ceil(self._rainbow_mana_left))}", rb_col, a_hud.rainbow_potion_surf, frac))
        if self._speed_potion_timer > 0.0:
            frac = max(0.0, min(1.0, self._speed_potion_timer / max(0.1, float(SPEED_POTION_DURATION))))
            chips.append((f"{self._speed_potion_timer:.1f}с", (96, 168, 255), a_hud.speed_potion_surf, frac))
        if self._blink_no_cd_timer > 0.0:
            frac = max(0.0, min(1.0, self._blink_no_cd_timer / max(0.1, float(TELEPORT_NO_CD_DURATION))))
            chips.append((f"∞ {self._blink_no_cd_timer:.1f}с", (212, 128, 255), a_hud.teleport_potion_surf, frac))
        if self._dig_enter_t > 0.0:
            _dig_enter = max(0.01, float(self._ability_params("dig").get("enter_time", 1.5)))
            chips.append((f"зарываюсь {self._dig_enter_t:.1f}с", (226, 196, 140), None,
                          max(0.0, min(1.0, 1.0 - self._dig_enter_t / _dig_enter))))
        elif self.dig_timer > 0.0:
            _dig_max = max(0.1, float(self._ability_params("dig").get("duration", DIG_MAX_DURATION)))
            chips.append((f"подкоп {self.dig_timer:.1f}с", (226, 196, 140), None,
                          max(0.0, min(1.0, self.dig_timer / _dig_max))))
        if chips:
            cy = sh - 278
            cx = 14
            f_ch = fm.current(11, bold=True)
            for idx, (txt, col, icon_s, frac) in enumerate(chips):
                tw = f_ch.size(txt)[0] + 38
                r_ch = pygame.Rect(cx, cy, tw, 34)
                draw_round_panel(surf, r_ch, fill=(22, 26, 42), border=col, radius=9, width=2, shadow=False)
                if icon_s is not None:
                    # Лёгкая пульсация и покачивание иконки зелья в такт эффекту:
                    bob_y = int(round(math.sin(self.time * 5.8 + idx * 1.1) * 1.8))
                    sc_p = 0.94 + 0.08 * math.sin(self.time * 6.5 + idx * 0.9)
                    iw = max(1, int(round(18 * sc_p)))
                    ih = max(1, int(round(23 * sc_p)))
                    ic = self._get_smooth_scaled(icon_s, iw, ih)
                    surf.blit(ic, ic.get_rect(center=(r_ch.x + 15, r_ch.centery - 1 + bob_y)))
                draw_text(surf, f_ch, txt, (r_ch.x + 28, r_ch.centery - 2), col, anchor="midleft")
                # Тонкая полоска оставшегося действия снизу плашки:
                bar_bg = pygame.Rect(r_ch.x + 6, r_ch.bottom - 6, r_ch.w - 12, 3)
                pygame.draw.rect(surf, (12, 16, 26), bar_bg, border_radius=2)
                fw = int(round(bar_bg.w * frac))
                if fw > 0:
                    pygame.draw.rect(surf, col, (bar_bg.x, bar_bg.y, fw, bar_bg.h), border_radius=2)
                cx += tw + 6

        # Плашка Влада — только статус: зовут его клавишей V (клик здесь совпадал бы с выстрелом).
        self.vlad_badge_rect = pygame.Rect(14, sh - 236, 304, 72)
        vlad_cd = float(getattr(self, "_vlad_cd", 0.0))
        v_charges = self._vlad_total_charges()
        draw_round_panel(surf, self.vlad_badge_rect, fill=(26, 28, 52), border=(120, 235, 255) if v_charges > 0 else (100, 110, 140), radius=10, width=2, shadow=True)
        vs = get_smooth_scaled(self.app.assets.vlad_sticker, (60, 60))
        surf.blit(vs, (self.vlad_badge_rect.x + 8, self.vlad_badge_rect.y + 6))
        extra_vlad = int(getattr(self, "_vlad_extra_charges", 0))
        if v_charges >= 2:
            vtxt = "Влад готов! ×2 [V]"
            vsub = "Нажми V дважды: слева и справа!"
        elif extra_vlad > 0:
            vtxt = "Заряд Влада ×0.5 [V]"
            vsub = f"Основной в кд: {math.ceil(vlad_cd)} с" if vlad_cd > 0 else "Бонус: 2.5 с стана / 120 урона"
        elif v_charges == 1:
            vtxt = "Влад готов! Нажми V"
            vsub = "Звук Влада · урон + стан боссу"
        else:
            vtxt = f"Влад: перезарядка {math.ceil(vlad_cd)} с"
            vsub = "Звук Влада · урон + стан боссу"
        vtext_w = self.vlad_badge_rect.right - (self.vlad_badge_rect.x + 76) - 10   # не вылезаем за плашку
        draw_text(surf, fit_font_v(fm, vtxt, 14, vtext_w, bold=True), vtxt, (self.vlad_badge_rect.x + 76, self.vlad_badge_rect.y + 14), (255, 228, 120) if v_charges >= 2 else (140, 238, 255))
        draw_text(surf, fit_font_v(fm, vsub, 12, vtext_w), vsub, (self.vlad_badge_rect.x + 76, self.vlad_badge_rect.y + 38), (210, 218, 245))

        # --- ПРАВЫЙ НИЖНИЙ УГОЛ: компактный вертикальный список способностей ---
        self._draw_ability_hud(surf, fm)

        # Кнопки шот-рулетки в HUD нет (рулетка — только авто-появление по таймеру).

        # Субтитры рисуются ОТДЕЛЬНЫМ слоем `draw_subtitles_layer` ПОВЕРХ эмоций
        # (частицы эмоций рисует App после сцены боя и раньше накрывали текст субтитров):

    # ------------------------------------------------------------------
    def _draw_ability_hud(self, surf: pygame.Surface, fm) -> None:
        """Список способностей сверху вниз: клавиша, иконка, имя, пиксельный кд.

        Кулдауны — сегментированные прогрессбары, которые появляются только пока
        способность на перезарядке (вместе с оставшимся временем). Строка атаки
        «Мана» убрана: мана видна в полосе игрока слева снизу.
        """
        sw, sh = surf.get_size()
        bindings = self.app.settings.bindings
        ls = getattr(self, "_loadout_stats", None) or {}
        cd_scale = self._cd_scale()
        p_dash = self._ability_params("dash")
        p_slash = self._ability_params("slash")
        p_parry = self._ability_params("parry")
        p_shield = self._ability_params("shield")
        p_blink = self._ability_params("blink")
        p_dig = self._ability_params("dig")
        p_time_stop = self._ability_params("time_stop")
        p_time_machine = self._ability_params("time_machine")
        cd_totals = {
            "dash": max(0.1, 1.05 * float(p_dash.get("cd_mult", 1.0)) * cd_scale),
            "slash": max(0.1, (0.42 if self.femboy_timer <= 0 else 2.5)
                         * float(p_slash.get("cd_mult", 1.0)) * cd_scale),
            "parry": max(0.1, 0.85 * float(p_parry.get("cd_mult", 1.0))),
            "shield": max(0.1, float(p_shield.get("duration", 3.5))),
            "blink": max(0.1, 3.6 * float(p_blink.get("cd_mult", 1.0)) * cd_scale),
            "dig": max(0.1, float(p_dig.get("cd", 50.0))),
            "time_stop": max(0.1, float(p_time_stop.get("cd", 40.0)) * cd_scale),
            "time_machine": max(0.1, float(p_time_machine.get("cd", 40.0)) * cd_scale),
            "ult": max(0.1, 25.0 * float(ls.get("ult_cd_mult", 1.0))),
        }
        cd_values = {
            "dash": self.dash_cd, "slash": self.slash_cd, "parry": self.parry_cd,
            "shield": self.shield_timer, "blink": self.blink_cd, "dig": self.dig_cd,
            "time_stop": self._time_stop_cd, "time_machine": self._time_machine_cd,
            "ult": self.ult_cd,
        }

        # Подписи слотов — фактическое снаряжение из гардероба (перетащил
        # способность на другую клавишу — панель показывает её на этой строке).
        rows: list[tuple[str, str, int | None, float, float, bool]] = []
        for slot, act in enumerate(ABILITY_SLOT_ACTIONS[:ABILITY_SLOT_COUNT]):
            ab = self._slot_ability(slot)
            base = self._slot_base(slot) or ""
            rows.append((
                act, ab["short"] if ab else "—", ab.get("icon") if ab else None,
                cd_values.get(base, 0.0), cd_totals.get(base, 1.0),
                base == "blink" and self._blink_no_cd_timer > 0.0,
            ))
        rows.append(("ult", "Фембой", 770, self.ult_cd, cd_totals["ult"], False))

        row_h, gap = 28, 2
        panel_w = 210
        panel_h = len(rows) * row_h + (len(rows) - 1) * gap + 14
        sk_panel = pygame.Rect(sw - panel_w - 14, sh - panel_h - 14, panel_w, panel_h)
        self.ability_panel_rect = sk_panel
        draw_round_panel(surf, sk_panel, fill=(22, 26, 44), border=(190, 148, 255),
                         radius=12, width=2, shadow=True)
        f_cd = fm.current(11, bold=True)
        for i, (act, lbl, icon_id, cd, cd_total, infinite) in enumerate(rows):
            row = pygame.Rect(sk_panel.x + 7, sk_panel.y + 7 + i * (row_h + gap),
                              sk_panel.w - 14, row_h)
            ready = cd <= 0.05
            pygame.draw.rect(surf, (32, 38, 62) if ready else (24, 26, 44), row, border_radius=5)
            pygame.draw.rect(surf, (92, 126, 178) if ready else (64, 68, 96),
                             row, width=1, border_radius=5)
            blist = bindings.get(act) or []
            if blist:
                try:
                    self.app.assets.draw_binding_icon(surf, blist[0], (row.x + 18, row.centery), scale=0.9)
                except Exception:
                    pass
            icon = _ability_icon(icon_id, 20) if icon_id is not None else None
            if icon is not None:
                surf.blit(icon, icon.get_rect(center=(row.x + 45, row.centery)))
            draw_text(surf, fit_font_v(fm, lbl, 14, 100, bold=True), lbl,
                      (row.x + 60, row.centery), (240, 244, 255) if ready else (176, 186, 212),
                      anchor="midleft")
            if infinite:
                draw_text(surf, f_cd, "∞", (row.right - 6, row.centery),
                          (220, 134, 255), anchor="midright", outline=1)
            elif not ready:
                txt = f"{cd:.1f}с" if cd < 10 else f"{math.ceil(cd)}с"
                draw_text(surf, f_cd, txt, (row.right - 5, row.centery),
                          (255, 196, 130), anchor="midright", outline=1)
                _draw_pixel_cd_bar(surf, pygame.Rect(row.x + 60, row.bottom - 5, row.w - 66, 4),
                                   1.0 - cd / cd_total, (255, 174, 96))

    # ------------------------------------------------------------------
    def _draw_pause_overlay(self, surf: pygame.Surface) -> None:
        from game.ui.pause_menu import draw_pause_overlay
        p_t = float(getattr(self, "_pause_anim_t", 1.0))
        p_dur = float(getattr(self, "_pause_anim_dur", 0.24))
        # Тот же самый экран паузы, что в сюжете и в погоне — единая реализация:
        draw_pause_overlay(surf, self.app, self._pause_buttons, self._pause_volume(),
                           title="ПАУЗА В БОЮ",
                           footnote="Во время паузы часы музыки и босса стоят.",
                           anim_t=p_t, anim_dur=p_dur)
        if getattr(self, "cheats_used", False):
            e_ch = ease_out_cubic(p_t / max(0.01, p_dur))
            ch_y = int(round(12 - 18 * (1.0 - e_ch)))
            ch_rect = pygame.Rect(14, ch_y, 276, 60)
            draw_round_panel(surf, ch_rect, fill=(56, 20, 26), border=(255, 108, 114), radius=12, width=2, shadow=True)
            draw_text(surf, self.app.fonts.current(14, bold=True), "Читы использованы", (ch_rect.x + 14, ch_rect.y + 10), (255, 148, 148))
            draw_text(surf, self.app.fonts.current(11), "Ачивки отключены до нового боя", (ch_rect.x + 14, ch_rect.y + 34), (255, 214, 214))


    def _get_vhs_buffers(self, sw: int, sh: int) -> dict:
        """Кэшированные рабочие поверхности для VHS-срыва (пересоздаются только при смене размера)."""
        bufs = getattr(self, "_vhs_buffers", None)
        if bufs is not None and bufs["size"] == (sw, sh):
            return bufs
        lw, lh = max(1, sw // 2), max(1, sh // 2)
        low_tint1 = pygame.Surface((lw, lh), pygame.SRCALPHA)
        low_tint1.fill((7, 8, 24, 86))
        low_tint2 = pygame.Surface((lw, lh), pygame.SRCALPHA)
        low_tint2.fill((48, 8, 42, 24))

        full_tint1 = pygame.Surface((sw, sh), pygame.SRCALPHA)
        full_tint1.fill((7, 8, 24, 86))
        full_tint2 = pygame.Surface((sw, sh), pygame.SRCALPHA)
        full_tint2.fill((48, 8, 42, 24))

        scanlines = pygame.Surface((sw, sh), pygame.SRCALPHA)
        for y in range(0, sh, 3):
            pygame.draw.line(scanlines, (0, 0, 8, 44), (0, y), (sw, y))
        pygame.draw.rect(scanlines, (0, 0, 0, 78), (0, 0, sw, 10))
        pygame.draw.rect(scanlines, (0, 0, 0, 88), (0, sh - 12, sw, 12))

        track_bar = pygame.Surface((sw, 46), pygame.SRCALPHA)
        for dy in range(46):
            edge = 1.0 - abs(dy - 23) / 23.0
            alpha = max(0, int(78 * edge))
            if alpha:
                pygame.draw.line(track_bar, (166, 215, 255, alpha), (0, dy), (sw, dy))

        bufs = {
            "size": (sw, sh),
            "lw": lw,
            "lh": lh,
            "low": pygame.Surface((lw, lh)),
            "low_tint1": low_tint1,
            "low_tint2": low_tint2,
            "full_tint1": full_tint1,
            "full_tint2": full_tint2,
            "frame": pygame.Surface((sw, sh)),
            "red_low": pygame.Surface((lw, lh)),
            "cyan_low": pygame.Surface((lw, lh)),
            "red_ghost": pygame.Surface((sw, sh)),
            "cyan_ghost": pygame.Surface((sw, sh)),
            "scanlines": scanlines,
            "track_bar": track_bar,
            "glitch_band": pygame.Surface((sw, 74), pygame.SRCALPHA),
            "noise_small": pygame.Surface((max(1, sw // 4), max(1, sh // 4)), pygame.SRCALPHA),
            "noise_full": pygame.Surface((sw, sh), pygame.SRCALPHA),
            "noise_seed": None,
        }
        bufs["red_ghost"].set_alpha(34)
        bufs["cyan_ghost"].set_alpha(28)
        self._vhs_buffers = bufs
        return bufs

    def _draw_vhs_glitch(self, surf: pygame.Surface) -> None:
        """Собирает VHS-срыв из искажённого кадра арены, хроматического шлейфа, статики и трекинга."""
        sw, sh = surf.get_size()
        seed = int(self.death_t * 32.0) + 991
        rng = random.Random(seed)
        bufs = self._get_vhs_buffers(sw, sh)
        lw, lh = bufs["lw"], bufs["lh"]
        even = (sw % 2 == 0 and sh % 2 == 0)

        # Уменьшение/увеличение даёт мягкую «кассетную» потерю резкости, но оставляет арену узнаваемой.
        if getattr(self, "_death_cause", "") == "dozer":
            # Смерть от Дозера: он остаётся в кадре и уезжает вместе с плёнкой ниже.
            source = surf.copy()
            dimg = self._dozer_surface(True)
            if dimg is not None:
                source.blit(dimg, dimg.get_rect(center=(sw // 2, sh // 2)))
        else:
            source = surf

        low = bufs["low"]
        frame = bufs["frame"]
        pygame.transform.scale(source, (lw, lh), low)
        # Для чётных размеров (1280×720 и т.п.) тинт и хроматический BLEND_RGB_MULT
        # в половинном разрешении + nearest-масштаб дают побитово тот же результат, но в 4× быстрее.
        if even:
            low.blit(bufs["low_tint1"], (0, 0))
            low.blit(bufs["low_tint2"], (0, 0))
            pygame.transform.scale(low, (sw, sh), frame)
        else:
            pygame.transform.scale(low, (sw, sh), frame)
            frame.blit(bufs["full_tint1"], (0, 0))
            frame.blit(bufs["full_tint2"], (0, 0))

        # Вертикальный прокат кадра; края заворачиваются друг в друга как у сбившейся ленты.
        surf.fill((2, 3, 12))
        roll = int(self.death_t * 96.0) % max(1, sh)
        surf.blit(frame, (0, roll))
        surf.blit(frame, (0, roll - sh))

        # Горизонтальные разрывы сигнала: разные срезы съезжают на несколько десятков пикселей.
        for _ in range(13):
            y = rng.randrange(max(1, sh))
            band_h = min(sh, rng.choice((2, 3, 4, 6, 9, 13, 19)))
            src_y = max(0, min(sh - band_h, y + rng.randint(-22, 22)))
            dx = rng.choice((-1, 1)) * rng.randint(8, 72)
            surf.blit(frame, (dx, y), (0, src_y, sw, band_h))

        # Хроматический сдвиг и короткие цветные «разводы» по краям сорванных строк.
        # Поверхности ghost — непрозрачные RGB без SRCALPHA, поэтому set_alpha безопасен на всех SDL.
        red_ghost = bufs["red_ghost"]
        cyan_ghost = bufs["cyan_ghost"]
        if even:
            red_low = bufs["red_low"]
            red_low.blit(low, (0, 0))
            red_low.fill((255, 52, 82), special_flags=pygame.BLEND_RGB_MULT)
            pygame.transform.scale(red_low, (sw, sh), red_ghost)
            cyan_low = bufs["cyan_low"]
            cyan_low.blit(low, (0, 0))
            cyan_low.fill((62, 184, 255), special_flags=pygame.BLEND_RGB_MULT)
            pygame.transform.scale(cyan_low, (sw, sh), cyan_ghost)
        else:
            red_ghost.blit(frame, (0, 0))
            red_ghost.fill((255, 52, 82), special_flags=pygame.BLEND_RGB_MULT)
            cyan_ghost.blit(frame, (0, 0))
            cyan_ghost.fill((62, 184, 255), special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(red_ghost, (3, 0))
        surf.blit(cyan_ghost, (-3, 1))

        # Не полосы, а мелкозернистый цветной шум: рисуем его в низком разрешении и кэшируем по seed.
        # Альфу (множитель 112/255) вшиваем сразу в цвет точек — БЕЗ `noise.set_alpha(112)`
        # на SRCALPHA-поверхности (на Linux SDL 2.32/SDL3 это давало чёрные квадраты и сломанный VHS).
        noise_full = bufs["noise_full"]
        if bufs["noise_seed"] != seed:
            noise_small = bufs["noise_small"]
            noise_small.fill((0, 0, 0, 0))
            nw, nh = noise_small.get_size()
            for i in range(520):
                v = rng.randrange(70, 256)
                alpha = (rng.randrange(38, 155) * 112) // 255
                if i % 9 == 0:
                    color = (v, max(0, v // 3), min(255, v + 20), alpha)
                elif i % 13 == 0:
                    color = (max(0, v // 3), min(255, v + 12), v, alpha)
                else:
                    color = (v, v, v, alpha)
                pygame.draw.rect(noise_small, color,
                                 (rng.randrange(nw), rng.randrange(nh), rng.choice((1, 1, 2)), rng.choice((1, 2))))
            pygame.transform.scale(noise_small, (sw, sh), noise_full)
            bufs["noise_seed"] = seed
            bufs["noise_rng_state"] = rng.getstate()
        else:
            # Восстанавливаем состояние генератора, чтобы последующие полосы трекинга совпали один-в-один.
            rng.setstate(bufs["noise_rng_state"])
        surf.blit(noise_full, (0, 0))

        # Кэшированные scanlines (с верхним/нижним затемнением) + бегущая полоса трекинга.
        track_y = int((self.death_t * 238.0) % (sh + 88)) - 44
        band_top = track_y - 12
        band_bot = band_top + 74
        if band_top > 0:
            surf.blit(bufs["scanlines"], (0, 0), (0, 0, sw, min(sh, band_top)))
        if band_bot < sh:
            by0 = max(0, band_bot)
            surf.blit(bufs["scanlines"], (0, by0), (0, by0, sw, sh - by0))

        glitch_band = bufs["glitch_band"]
        glitch_band.fill((0, 0, 0, 0))
        src_y0 = max(0, band_top)
        src_y1 = min(sh, band_bot)
        if src_y1 > src_y0:
            glitch_band.blit(bufs["scanlines"], (0, src_y0 - band_top), (0, src_y0, sw, src_y1 - src_y0))
        # В исходном overlay линии track_bar (dy=1..45, т.е. alpha>0) перезаписывают scanlines.
        glitch_band.fill((0, 0, 0, 0), (0, 13, sw, 45))
        glitch_band.blit(bufs["track_bar"], (0, 12))
        for _ in range(54):
            yy = rng.randint(-12, 58) + 12
            xx = rng.randrange(max(1, sw))
            ww = rng.randint(8, min(240, max(8, sw)))
            color = rng.choice(((255, 72, 152, 125), (58, 218, 255, 115), (236, 240, 255, 105)))
            glitch_band.fill(color, (xx, yy, ww, rng.choice((1, 2, 3))))
        # Верхняя и нижняя тёмные полосы рисуются последними поверх трекинга.
        if band_top < 10:
            ry = max(0, -band_top)
            rh = min(74 - ry, 10 - (band_top + ry))
            if rh > 0:
                glitch_band.fill((0, 0, 0, 78), (0, ry, sw, rh))
        if band_bot > sh - 12:
            ry = max(0, sh - 12 - band_top)
            if ry < 74:
                glitch_band.fill((0, 0, 0, 88), (0, ry, sw, 74 - ry))
        surf.blit(glitch_band, (0, band_top))

    # ------------------------------------------------------------------
    def _draw_death_screen(self, surf: pygame.Surface) -> None:
        sw, sh = surf.get_size()
        ph = phase_at(self.death_t)
        fm = self.app.fonts

        if ph == "corpse":
            # 0–1.0 с: мёртвое тело лежит на траве, вокруг эмоции — тихая лаконичная плашка сверху:
            dim = pygame.Surface((sw, sh), pygame.SRCALPHA)
            dim.fill((70, 10, 20, max(0, int(110 * (1.0 - self.death_t)))))
            surf.blit(dim, (0, 0))
            b_bang = pygame.Rect(0, 20, 560, 96)
            b_bang.centerx = sw // 2
            draw_round_panel(surf, b_bang, fill=(30, 16, 28), border=(255, 110, 128), radius=12, width=2, shadow=True)
            draw_text(surf, fm.current(30, bold=True), "БАМ!", (sw // 2, b_bang.y + 12), (255, 106, 120), anchor="midtop")
            draw_text(surf, fm.current(18), "димас ботяра упал на траву...", (sw // 2, b_bang.y + 62), (255, 238, 242), anchor="midtop")

        elif ph == "vhs":
            self._draw_vhs_glitch(surf)

        else:
            # >= 3.5 с: обновлённый кинематографичный экран поражения с портретом, цитатой и статистикой попытки!
            if getattr(self, "scripted_death", False):
                # День 2: экрана смерти нет — до автоматического выхода держим VHS.
                self._draw_vhs_glitch(surf)
                return
            from game.game.death_timing import DISAPPOINTED_AT
            from game.ui.death_screen import draw_disappointed_death_screen
            draw_disappointed_death_screen(surf, self, max(0.0, self.death_t - DISAPPOINTED_AT))

    def rng_disappointed_quote(self) -> str:
        """Случайно выбирает одну из дословных фраз Сергея для этой смерти и хранит её до рестарта (не мелькает)."""
        if getattr(self, "_death_quote", None) is None:
            self._death_quote = self.rng.choice(DISAPPOINTED_QUOTES)
        return self._death_quote


# ---------------------------------------------------------------------------
# Маленькие функции для создания волн и искр (низ уровня библиотек — без дублирования кода):
# ---------------------------------------------------------------------------
def _make_wave(x: float, y: float, radius: float, duration: float, color, width: int = 6):
    from game.fx.fx_manager import Shockwave
    return Shockwave(x, y, radius, duration, color, width=width)


def _make_spark(x: float, y: float, vx: float, vy: float, life: float, color, size: float = 4.0):
    from game.fx.fx_manager import Spark
    return Spark(x, y, vx, vy, life, color, size=size, drag=2.2, grav=40.0)


def dirv_to(dst: pygame.Vector2, src: pygame.Vector2) -> pygame.Vector2:
    v = pygame.Vector2(dst.x - src.x, dst.y - src.y)
    return v.normalize() if v.length_squared() > 1 else pygame.Vector2(0, 1)
