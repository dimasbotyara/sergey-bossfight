# -*- coding: utf-8 -*-
"""День 3 «Подвал больницы» — сюжетная сценка в 2D top-down.

Построена копированием Дня 2 (`game/game/day2.py`) с правками под сценарий дня 3:

  спавн   — димас очнулся В СВОЁМ ПОДВАЛЕ, который за много лет вырос в целый
            комплекс больницы; все жители замерли (15 HP с самого начала)
  ходьба  — огромная карта 110×130 тайлов: реанимация, палаты, склад, кухня,
            катакомбы, библиотека, тюрьма, лабиринт, шахта, гараж, магазин;
            стрелки на карте ведут к выходу, редкие зелья лежат в комнатах
  магазин — Алексей Навальный (assets/navalniy/) продаёт способности и
            улучшения за красные монеты (3 случайных предмета на витрине,
            реролл за 1000), под свой трек «привет-с-большого-бодуна»;
            при повторном подходе из главного меню вместо диалога — выбор
            «Магазин / Шахматы / Пока!». Сложность шахмат выбирается на
            доске: чем сильнее Навальный, тем больше он платит за победу
            (game/game/chess_match.py); за поражение платит всегда одинаково
            мало;
            рядом у лестницы — гардероб (шкафчики 97–99, 70): там надетое
            снаряжение перекладывается drag-and-drop по слотам
  выход   — в конце карты у лестницы: близость → диалог → день 3 пройден

Механика ровно как в превью карты (`game/map_editor.py::MapPreviewScene`):
ходьба по WASD/стрелкам, коллизии по тайлам, зелья боя, триггеры `enter`/`interact`,
телепорты между картами с переносом HP, пауза по Esc.
"""
from __future__ import annotations

import json
import math
import random

import pygame

# Общие настройки зума также реэкспортируются здесь для старых вызовов Дня 3.
from game.core.camera import ZOOM_OUT, ZOOM_SPEED, smooth_shift_zoom
from game.core.coin_rewards import (collected_day3_coins, credit_red_coins,
                                    mark_day3_coin_collected, red_coin_balance,
                                    set_red_coin_balance)
from game.core.navalniy_barks import (bark_text, is_returning_player,
                                      navalniy_barks_state, pop_bark, queue_bark)
from game.core.config import (ASSETS_DIR, CANVAS_H, CANVAS_W, COIN_RED,
                              PLAYER_MANA_REGEN, PLAYER_MAX_HP, PLAYER_MAX_MANA,
                              PLAYER_RADIUS, PLAYER_SPEED, asset)
from game.core.utils import (clamp, colorize_surface, draw_bar, draw_round_panel,
                             draw_text, draw_text_lines, format_num)
from game.data.loadout import (ABILITY_SLOT_ACTIONS, ABILITY_SLOT_COUNT,
                               OFFERABLE_ITEM_IDS, PURCHASABLE_ITEMS, RARITIES,
                               SHOP_OFFER_COUNT,
                               SHOP_REROLL_COST,
                               UPGRADE_SLOT_COUNT,
                               derive_stats as derive_loadout_stats,
                               drop_item, ensure_shop_offers, inventory as loadout_inventory,
                               item_by_id, loadout_state, reroll_shop_offers,
                               buy_shop_offer)
from game.data.story_day3 import (DAY3_CHESS_INTRO, DAY3_FIRST_MEETING,
                                  DAY3_GOALS, SHOP_DECLINE_CHOICE)
from game.game.chess_match import (ChessEngine, ChessMatch, FakeEngine,
                                   chess_reward_for)
from game.game.dialogue_system import NAVALNIY_MOOD_ASSET, DialogueController
from game.map_editor import (MAPS_DIR, NAVALNIY_NAME, WORLD_TILE,
                             _blit_tiles, _draw_layer, _draw_sprite, _draw_tile, _fit,
                             _scaled_tiles, _solid_boxes, _tile_types, _tp_int, cell_blocked,
                             clamp_cam, shop_door_cells, draw_player, load_map_tiles,
                             load_navalniy, load_tile_icons, normalize_map)
from game.scenes.common import BaseScene
from game.ui.speech_bubble import bubble_lines, bubble_size, draw_bubble
from game.ui.widgets import current_theme

MAP_FILE = "Локация_Дня_3.json"

# Счётчики прогресса остаются внутренними: панель показывает только текущую цель.
GOAL_EXPLORE = "explore"
GOAL_SHOP = "shop"
GOAL_EXIT = "exit"
GOAL_ORDER = (GOAL_EXPLORE, GOAL_SHOP, GOAL_EXIT)

QUEST_PANEL = pygame.Rect(856, 40, 408, 212)

# Зона магазина при прямом входе из главного меню (shop_entry): магазин отделён
# от Дня 3 — игрок не может уйти в остальной подвал. В прямоугольник входят
# лестница с подходом (95, 68–70) и сама комната магазина у Навального (82, 72)
# целиком, до её настоящих стен на карте: восточная стена — колонка x=101,
# южная — ряд y=88 (двери там закрыты и в shop_entry не открываются). Границы
# совпадают со стенами, поэтому невидимой стены посреди открытого пола
# магазина больше нет (раньше прямоугольник обрывался на y=79/x=98). За
# пределами зоны в этом режиме нет ни ходьбы, ни зелий, ни дальних коллизий.
SHOP_ENTRY_BOUNDS = (76, 66, 101, 88)   # (x0, y0, x1, y1), клетки включительно

# Меню при подходе к Навальному НЕ в первый раз (вход из главного меню):
# без диалога, просто выбор на экране — «Магазин», «Шахматы» или «Пока!».
NAVALNY_MENU_CHOICES = ("Магазин", "ТикТоки", "Шахматы", "Пока!")
NAVALNY_MENU_RECT = pygame.Rect((CANVAS_W - 640) // 2, (CANVAS_H - 440) // 2 - 12,
                                640, 440)

# Гардероб в магазине: три шкафчика у лестницы (тайл 348 «closet-closed» на
# карте Дня 3, клетки уже стоят и твёрдые). Взаимодействие — клавиша E, когда
# игрок в пределах одного тайла от любой клетки шкафчика: дальность честная
# клеточная (Чебышёв) — соседняя клетка, в том числе по диагонали.
WARDROBE_CELLS = ((97, 70), (98, 70), (99, 70))
WARDROBE_RANGE = 1.0    # тайлов (по Чебышёву) от центра клетки шкафчика
WARDROBE_TILE = 348     # closet-closed в tile_definitions.json
FEMBOY_ULT_TILE = 770   # heart-emote: фиксированная ульта в панели снаряжения

# Пиксельная сетка Pixeloid — 9 px. Кегли 9 / 18 / 27 — это родная сетка и её
# точные ×2 / ×3, каждый штрих целого числа пикселей. Любые «промежуточные»
# запросы (10..16, 20..26) snap_pixel_size всё равно округляет до этих же трёх
# кеглей, поэтому в меню магазина и гардероба используем только их: вёрстка
# считается по реальной ширине/высоте шрифта и ничего не вылезает за рамки.
PX_SMALL = 9            # служебные подписи, подписи клавиш, подсказки
PX_BODY = 18            # основной текст, названия, кнопки, описания
PX_TITLE = 27           # заголовок панели

# Подтверждение покупки — только для редких и дороже (common до 3500 проходят сразу).
SHOP_CONFIRM_THRESHOLD = 10000
# Облачка Навального в мире: дистанция подхода, кулдаун и время для подкола просто так.
NAVALNIY_APPROACH_MAX = 14.0      # тайлов: дальше лавки реплики не выстреливают
NAVALNIY_BARK_LIFE = 4.6          # секунд живёт облачко
NAVALNIY_BARK_COOLDOWN = 5.0      # минимум между облачками
NAVALNIY_AMBIENT_COOLDOWN = 13.0  # между фразами «просто подошёл / стоит»
NAVALNIY_IDLE_BARK_SEC = 11.0     # стоит без движения рядом с лавкой
NAVALNIY_RICH_COINS = 30000       # «у тебя прилично накопилось»


def _draw_fit_px(surf: pygame.Surface, fm, text: str, max_w: int,
                 pos: tuple[float, float], size: int, color,
                 bold: bool = False, anchor: str = "topleft") -> pygame.Rect:
    """Рисует строку точным пиксельным кеглем, обрезая её с «…» при нехватке места."""
    font = fm.current(size, bold=bold)
    line = _fit(font, str(text), max(1, int(max_w)))
    return draw_text(surf, font, line, pos, color, anchor=anchor)


# В Дне 3 всегда играет L03, зацикленным треком. Старые слои остаются в
# MusicDirector только как ассеты, но сцена не переключает их по расстоянию.
BASEMENT_LAYER = 3
DAY3_START_HP = 15.0

# Лестница — единственный выход из подвала. Тайлы взяты из карты: upper ladder
# и ladder; они не должны быть solid, иначе до них нельзя добраться.
STAIR_TILES = {21, 70}
STAIR_TOUCH_EPS = 0.3           # макс. зазор (тайлы) между корпусом игрока и нижней гранью клетки лестницы, когда он упёрся в неё снизу
# Финал без диалога: димас сам поднимается по лестнице вверх, затем экран гаснет.
STAIR_CLIMB_DURATION = 1.7      # секунды анимации ходьбы по лестнице
STAIR_CLIMB_RISE = 2.0          # на сколько тайлов вверх он поднимается (ровно 2 тайла)
DESCEND_SPEED = 8.0             # тайлов/сек: скорость непрерывного спуска к магазину
FADE_DURATION = 0.9             # затемнение перед переходом к следующему дню
CLIMB_FADE_MAX = 0.85           # насколько экран темнеет к концу подъёма по лестнице
DAY_END_DELAY = 1.6             # полностью чёрный экран держится столько секунд
# Катсцена первой встречи с Навальным: он сам идёт от лавки к игроку
# (BFS-путь по комнате магазина), останавливается в ~2.2 тайлах, здоровается,
# говорит «Проходи!» — и ведёт димаса автопилотом обратно к лавке, уже там
# начинается основной разговор. После диалога обратно к лавке идёт быстрее.
MEET_WALK_SPEED = 5.0         # тайлов/сек: лавка -> игрок
MEET_RETURN_SPEED = 6.5       # тайлов/сек: игрок -> лавка после диалога
MEET_STOP_DIST = 2.2          # дистанция остановки от игрока, тайлы
MEET_INSTANT_DIST = 2.7       # ближе этого идти незачем — диалог сразу
MEET_FOLLOW_GAP = 2.5         # тайлы между Навальным и идущим за ним игроком
MEET_LEAD_MIN = 1.5           # короче этого вести не стоит — разговор на месте

# Старого магазина зелий больше нет: витрина Навального — 3 случайных
# предмета (способности и улучшения, см. game/data/loadout.py), покупка за
# красные монеты, реролл за SHOP_REROLL_COST. Наземные зелья по комнатам
# Дня 3 при этом остаются как были.


def _game_consts() -> dict:
    """Числа зелий и бафов из боя игры (те же, что в battle.py)."""
    from game.game import battle as b
    return {"POISON_TOTAL_DMG": b.POISON_TOTAL_DMG, "POISON_TICK_SEC": b.POISON_TICK_SEC,
            "POISON_TICK_DMG": b.POISON_TICK_DMG, "RAINBOW_TICK_SEC": b.RAINBOW_TICK_SEC,
            "RAINBOW_TICKS": b.RAINBOW_TICKS, "RAINBOW_HP_MIN": b.RAINBOW_HP_MIN,
            "RAINBOW_HP_MAX": b.RAINBOW_HP_MAX, "SPEED_POTION_MULT": b.SPEED_POTION_MULT,
            "SPEED_POTION_DURATION": b.SPEED_POTION_DURATION}


class StoryDay3Scene(BaseScene):
    name = "story_day3"
    opaque_bg = True
    esc_to_back = False

    PLAYER_SPEED = 320.0        # как в Дне 2 (быстрее, чем 270 в бою — карта большая)
    # Дистанции до Навального — в тайлах от его метки. Это дистанции РАЗГОВОРА
    # (по E), а НЕ музыки:
    #   SHOP_RADIUS        = 4 — дистанция разговора, когда музыка ещё не играет;
    #   SHOP_RADIUS_MUSIC  = 5 — дистанция разговора, когда музыка уже играет.
    # Музыка магазина играет, пока игрок ВНУТРИ КОМНАТЫ магазина (flood-fill
    # от лавки, см. `_shop_room_cells`/`_inside_shop_room`), а не в круге 5
    # тайлов: лестница-выход стоит в той же комнате в ~13 тайлах от лавки, и
    # привязывать песню к кругу значило бы глушить её посреди магазина, как
    # только игрок пошёл к выходу. Разговор по E возможен только когда
    # Навальный виден (сработал музыкальный триггер магазина в Дне 3, см.
    # `_reveal_shop`/`navalny_visible`). Через стену говорить РАЗРЕШЕНО, но
    # лишь пока играет музыка магазина — то есть пока игрок в магазине в целом.
    SHOP_RADIUS = 4.0
    SHOP_RADIUS_MUSIC = 5.0

    def __init__(self, app, on_done=None, shop_entry: bool = False) -> None:
        # Вход из главного меню сразу в магазин (День 3 уже пройден) —
        # в заголовке окна это отдельная подпись, а не «StoryDay3Scene».
        title = "Сюжет — день 3 • Магазин" if shop_entry else "Сюжет — день 3"
        super().__init__(app, title=title, on_back=app.go_main_menu)
        self.esc_to_back = False
        self.on_done = on_done
        self._day_completed = False
        self.shop_entry = shop_entry

        # --- карта ---
        # Карта: пол/стены непрозрачные, иконки/объекты прозрачные (load_map_tiles);
        # прозрачный лист отдельно — для иконки монеты №237 в HUD.
        self.tiles = load_map_tiles()
        self.tile_icons = load_tile_icons()
        # Красная версия иконки монеты (COIN_RED, #e6482e — обязательный цвет,
        # см. комментарий у COIN_RED в core/config.py); строится лениво.
        self._coin_icon_red: pygame.Surface | None = None
        self.navalniy_sprites = load_navalniy()
        self._scaled_cache: dict = {}
        self.map: dict = {}
        self.solid_boxes: list = []
        self.fired: set[int] = set()
        self.inside: set[int] = set()
        self.picked_potions: set[int] = set()
        self.picked_coins: set[int] = set()

        # --- игрок (как в превью карты: HP/mana + таймеры зелий) ---
        # В подвале Димас начинает раненым: 15 HP и кровавые кадры сразу.
        self.hp = DAY3_START_HP
        self.mana = float(PLAYER_MAX_MANA)
        self.coins = 0
        self.speed_timer = 0.0
        self.poison_left = 0.0
        self.poison_tick = 0.0
        self.rain_ticks = 0
        self.rain_tick = 0.0
        self.rain_hp = 0.0
        self.rain_mana = 0.0
        self.facing = "down"
        self.moving = False
        self.anim_t = 0.0
        self.px = 0.0
        self.py = 0.0
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.camera_zoom = 1.0
        self.prompt = ""

        # --- цели/прогресс ---
        self.phase = "walk"
        self.done_goals: set[str] = set()
        self.goal_index = 0
        self.shop_opened = False
        # Drag-and-drop снаряжения (магазин / гардероб): перетаскиваемый
        # предмет {"kind","item_id","from_slot"} или None.
        self._drag: dict | None = None
        self._loadout_hover: str | None = None
        self._item_icon_cache: dict = {}
        # --- Улучшения магазина и гардероба ---
        # Анимация открытия: 0 → 1 за _menu_anim_dur секунд (slide-in + fade).
        self._menu_anim_t: float = 1.0
        self._menu_anim_dur: float = 0.28
        # Частицы покупки/реролла: список {x, y, vx, vy, life, color, size}.
        self._shop_particles: list[dict] = []
        # Облачко реплики Навального в мире (как в бою: text/life/max_life).
        self._nav_bubble: dict | None = None
        self._nav_bark_cd: float = 0.0
        self._nav_ambient_cd: float = 4.0
        self._nav_approach_armed: bool = False
        self._nav_idle_t: float = 0.0
        # «О, ты вернулся!» — один раз за запуск игры, если профиль не новый.
        session = getattr(self.app, "session", None)
        if session is not None and not getattr(session, "navalniy_welcomed", False) \
                and is_returning_player(getattr(self.app, "profile", None)):
            session.navalniy_welcomed = True
            queue_bark(getattr(self.app, "profile", None), "welcome_back")
        # Подтверждение дорогой покупки: {item_id, index} или None.
        self._shop_confirm: dict | None = None
        # Меню оплаты ТикТока у Навального: пустой dict, пока окно открыто
        # (в нём же лежат прямоугольники кнопок «Оплатить» / «Отмена»).
        self._tiktok_confirm: dict | None = None
        # Меню повторного подхода («Магазин / Шахматы / Пока!») и партия
        # в шахматы с движком (см. game/game/chess_match.py).
        self._navalny_menu_buttons: list[pygame.Rect] = []
        self._navalny_menu_hover: int | None = None
        self._chess_engine: ChessEngine | FakeEngine | None = None
        self._chess_match: ChessMatch | None = None
        # Время для пульсации/свечения (глобальный таймер анимаций меню).
        self._menu_time: float = 0.0
        self.exit_done = False
        self._climb_t = 0.0
        self._climb_from: tuple[float, float] = (0.0, 0.0)
        self._climb_to: tuple[float, float] = (0.0, 0.0)
        # Спуск при входе в магазин из главного меню: автопилота к Навальному
        # НЕТ. Игрок появляется у вершины лестницы, анимация спускает его
        # только по лестнице на клетку под ней (`_descend_path` из двух точек),
        # дальше управление у игрока — к Навальному он подходит сам.
        self._descend_t = 0.0
        self._descend_from: tuple[float, float] = (0.0, 0.0)
        self._descend_to: tuple[float, float] = (0.0, 0.0)
        self._descend_duration = 1.1
        self._descend_path: list[tuple[float, float]] = []
        self._descend_len = 0.0
        # Навальный виден только после триггера музыки («вход в магазин»);
        # в shop_entry-режиме виден сразу, но двери #445 остаются закрытыми.
        self.navalniy_visible = False
        # --- катсцена первой встречи (только обычный День 3) ---
        # При первом входе в комнату магазина Навальный сам идёт к игроку,
        # здоровается у входа («О, явился!.. Проходи!»), ведёт его автопилотом
        # к лавке — и основной диалог DAY3_FIRST_MEETING идёт уже там.
        # После диалога он возвращается к лавке (если lead уже довёл его
        # домой — остаётся на месте); витрина открывается только если игрок
        # выбрал «Посмотреть ассортимент» (SHOP_DECLINE_CHOICE «Не сейчас»
        # отпускает без покупок — поговорить можно ещё раз по E).
        self.first_meeting_done = False
        self._meeting_started = False
        # Текущая позиция Навального в тайлах (центры клеток). None — он на
        # своей лавке (метка карты), позиция берётся из маркера.
        self._nav_pos: tuple[float, float] | None = None
        self._nav_walk_path: list[tuple[float, float]] = []
        self._nav_walk_len = 0.0
        self._nav_walk_dist = 0.0
        self._nav_walk_speed = MEET_WALK_SPEED
        self._nav_walk_after = None
        self._meet_open_shop_after = False
        # Автопилот «Проходи!»: общий путь игрок -> Навальный -> лавка.
        # Навальный идёт впереди, игрок следом на MEET_FOLLOW_GAP позади.
        self._lead_path: list[tuple[float, float]] = []
        self._lead_len = 0.0
        self._lead_nav_dist = 0.0
        self._lead_speed = MEET_WALK_SPEED
        self._door_cells: set = set()
        self._open_door_cells: set = set()
        self._shop_bounds: tuple | None = None
        self.black_t = 0.0
        self.toasts: list[list] = []
        # Всплывающие надписи подборов как в бою (+HP, +мана, СКОРОСТЬ! ...):
        # [текст, цвет, мировая_клетка_x, мировая_клетка_y, осталось_жить]
        self.floaters: list[list] = []
        self.dialog_ctrl = DialogueController(app)
        self.dialog_ctrl.suppress_achievements = True
        self.rng = random.Random()

        # --- музыка подвала ---
        self.basement_layer = BASEMENT_LAYER
        self._music_started = False
        self._shop_music_on = False
        # Клетки комнаты магазина (flood-fill от лавки, считается в `_load_map`):
        # внутри них играет песня магазина, снаружи — L03 (см. `_inside_shop_room`).
        self._shop_room_cells: frozenset = frozenset()
        # Игрок уже побывал ВНУТРИ комнаты магазина при играющей музыке:
        # только после этого выход из комнаты возвращает L03 (иначе музыка
        # глохла бы сразу после триггера на подходе к магазину).
        self._shop_visited = False
        # Позиция песни магазина: после закрытия магазина/диалога трек не
        # начинается заново, а продолжается с той же секунды (как L03 выше).
        self._shop_offset = 0.0
        # Позиция L03 сохраняется при переключении на музыку магазина и
        # восстанавливается после закрытия магазина, без перезапуска с нуля.
        self._basement_offset = 0.0

        # --- пауза (Esc) ---
        self.paused = False
        self._pause_buttons = []
        self._pause_anim_t = 1.0
        self._pause_anim_dur = 0.24
        self._pause_volume_row = None

        # --- меню подхода и шахматы ---
        self._navalny_menu_buttons = []
        self._navalny_menu_hover = None
        self._chess_engine = None
        self._chess_match = None

        self._load_map()

    # ------------------------------------------------------------------ карта
    def _load_map(self) -> None:
        path = MAPS_DIR / MAP_FILE
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {"width": 40, "height": 23, "spawn": {"x": 5, "y": 5}}
        self.map = normalize_map(data)
        self.solid_boxes = _solid_boxes(self.map)
        self.fired = set()
        self.inside = set()
        self.picked_potions = set()
        # Красные монеты Дня 3 больше не сгорают вместе со сценой: баланс и
        # уже собранные наземные монеты берём из профиля (см. coin_rewards).
        self.picked_coins = collected_day3_coins(getattr(self.app, "profile", None))
        self.coins = red_coin_balance(getattr(self.app, "profile", None))
        self.prompt = ""
        self.floaters = []
        self.speed_timer = 0.0
        self.poison_left = self.rain_ticks = 0
        self.facing, self.moving = "down", False
        sp = self.map["spawn"]
        self.px = clamp(sp["x"], 0, self.map["width"] - 1) + 0.5
        self.py = clamp(sp["y"], 0, self.map["height"] - 1) + 0.5
        hp_cfg = self.map["spawn_hp"]
        # fixed в карте позволяет редактору показать тот же старт; для остальных
        # режимов Дня 3 начинаем с 15 HP, а не с полного боевого запаса.
        self.hp = float(hp_cfg["value"]) if hp_cfg["mode"] == "fixed" else DAY3_START_HP
        self.camera_zoom = 1.0
        # Двери #445 (вход в магазин и дверь в туалет) — настоящие двери:
        # нарисованы сразу и НЕПРОХОДИМЫ, пока не сработал триггер музыки.
        # В shop_entry-режиме они не открываются никогда — обратной дороги
        # в больницу из магазина нет.
        self._door_cells = shop_door_cells(self.map)
        self._open_door_cells = set()
        # Комната магазина для музыки: считается один раз по загруженной карте.
        self._shop_room_cells = self._compute_shop_room()
        self._climb_t = 0.0
        self._descend_path = []
        self._descend_len = 0.0
        # Первая встреча с Навальным — на каждую загрузку дня заново.
        self.first_meeting_done = False
        self._meeting_started = False
        self._nav_pos = None
        self._nav_walk_path = []
        self._nav_walk_len = 0.0
        self._nav_walk_dist = 0.0
        self._nav_walk_after = None
        self._meet_open_shop_after = False
        self._lead_path = []
        self._lead_len = 0.0
        self._lead_nav_dist = 0.0
        self.phase = "walk"
        self._stairs_cells = self._find_stairs_cells()
        if self.shop_entry:
            # Прямой вход в магазин из главного меню: игрок появляется у ВЕРШИНЫ
            # лестницы. Автопилота к Навальному и авто-диалога НЕТ — анимация
            # спускает его только по лестнице на клетку под ней, дальше он
            # подходит к Навальному сам. Двери #445 закрыты, а зона магазина
            # ограничена SHOP_ENTRY_BOUNDS (лестница + магазин), поэтому уйти
            # в остальной подвал нельзя. Обратно по лестнице в главное меню
            # подняться можно сразу и без разговора с Навальным (см.
            # `_check_stairs_exit`) — запрет выхода до разговора действует
            # только в обычном Дне 3.
            self.navalniy_visible = True
            self.done_goals = set(GOAL_ORDER)
            self.goal_index = len(GOAL_ORDER)
            # Полное здоровье (без крови) — магазин из главного меню.
            self.hp = float(PLAYER_MAX_HP)
            # Вершина и низ лестницы по клеткам карты; точка после спуска —
            # клетка ПОД лестницей (свободная): на самой нижней клетке лестницы
            # под игроком стена нижнего слоя, и с неё нельзя было бы сдвинуться.
            stair_top = (95.5, 68.5)
            foot = (95.5, 70.5)
            if self._stairs_cells:
                top_cell = min(self._stairs_cells, key=lambda c: c[1])
                bottom_cell = max(self._stairs_cells, key=lambda c: c[1])
                stair_top = (top_cell[0] + 0.5, top_cell[1] + 0.5)
                foot_cell = (bottom_cell[0], bottom_cell[1] + 1)
                if foot_cell[1] >= self.map["height"] or self._cell_blocked(*foot_cell):
                    foot_cell = bottom_cell
                foot = (foot_cell[0] + 0.5, foot_cell[1] + 0.5)
            self._descend_from = stair_top
            self._descend_to = foot
            self._descend_path = [stair_top, foot]
            self._descend_len = math.hypot(foot[0] - stair_top[0], foot[1] - stair_top[1])
            self._descend_duration = max(0.7, self._descend_len / DESCEND_SPEED)
            self.px, self.py = stair_top
            self._descend_t = 0.0
            self.phase = "descend"
            # Магазин отделён от Дня 3: движение ограничено зоной магазина,
            # а коллизии дальних препятствий не нужны вовсе — оставляем только
            # solid-спрайты, пересекающиеся с этой зоной.
            self._shop_bounds = SHOP_ENTRY_BOUNDS
            _bx0, _by0, _bx1, _by1 = SHOP_ENTRY_BOUNDS
            self.solid_boxes = [
                b for b in self.solid_boxes
                if b[2] >= _bx0 and b[0] <= _bx1 and b[3] >= _by0 and b[1] <= _by1
            ]
            self.exit_done = False
        self._snap_camera()

    def _find_stairs_cells(self) -> list[tuple[int, int]]:
        """Клетки лестницы на видимых слоях карты."""
        cells: list[tuple[int, int]] = []
        for layer in self.map.get("layers") or []:
            if not layer.get("visible", True):
                continue
            for y, row in enumerate(layer["tiles"]):
                for x, idx in enumerate(row):
                    if idx in STAIR_TILES:
                        cells.append((x, y))
        return cells

    @staticmethod
    def _point_along_path(path: list[tuple[float, float]], dist: float) -> tuple[float, float, float, float]:
        """Точка на ломаной пути на расстоянии `dist` от старта + направление отрезка."""
        remaining = max(0.0, float(dist))
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            seg = math.hypot(x1 - x0, y1 - y0)
            if seg <= 0.0:
                continue
            if remaining <= seg:
                t = remaining / seg
                return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, x1 - x0, y1 - y0)
            remaining -= seg
        x1, y1 = path[-1]
        x0, y0 = path[-2] if len(path) > 1 else path[-1]
        return (x1, y1, x1 - x0, y1 - y0)

    def _snap_camera(self) -> None:
        self.cam_x, self.cam_y = self._cam_target()

    def _tp(self) -> int:
        return _tp_int(WORLD_TILE)

    def _view_size(self) -> tuple[float, float]:
        """Размер видимой области в базовых мировых пикселях."""
        z = max(0.05, float(self.camera_zoom))
        return CANVAS_W / z, CANVAS_H / z

    def _cam_target(self) -> tuple[float, float]:
        mw = self.map["width"] * WORLD_TILE
        mh = self.map["height"] * WORLD_TILE
        vw, vh = self._view_size()
        # В ходьбе катсцены встречи камера смещена от игрока к Навальному
        # на треть пути: игрок остаётся в кадре (середина между далёкими
        # точками уводит обоих за края), а идущий продавец входит в кадр
        # заметно раньше, чем при камере строго на игроке.
        fx, fy = self.px, self.py
        if self.phase in ("nav_walk", "meet_lead") and self._nav_pos is not None:
            fx = self.px + (self._nav_pos[0] - self.px) * 0.3
            fy = self.py + (self._nav_pos[1] - self.py) * 0.3
        tx = fx * WORLD_TILE - vw / 2
        ty = fy * WORLD_TILE - vh / 2
        return clamp_cam(tx, mw, vw), clamp_cam(ty, mh, vh)

    def _update_zoom(self, dt: float, inp) -> None:
        """Shift плавно отдаляет камеру в два раза; отпускание возвращает её."""
        self.camera_zoom = smooth_shift_zoom(self.camera_zoom, dt, inp)

    def _touching_stairs(self) -> tuple[int, int] | None:
        """Клетка лестницы, которую игрок реально задевает, или None.

        Центр игрока обязан быть в колонке клетки лестницы — без этого подъём
        запускался у соседних стен и Димас поднимался вверх прямо по стене:
        сначала с радиуса 1.35 от центра клетки, а после первого фикса — ещё и
        из-за корпуса, расширенного допуском во все стороны (при центре
        px=94.65 спрайт лестницы даже не достаёт, а касание уже считалось).
        Касанием считаются только два случая:

        1. Центр игрока внутри клетки лестницы (верхняя клетка (95, 68)
           проходима — игрок на неё просто зашёл).
        2. Игрок упёрся снизу в нижнюю клетку (95, 69): её клетка стоит на
           стене нижнего слоя и непроходима, внутрь зайти нельзя. Центр — в
           той же колонке и в клетке прямо под лестницей, а верх корпуса не
           дальше STAIR_TOUCH_EPS от нижней грани клетки: допуск покрывает
           остаток шага движения у стены (при упоре зазор всегда меньше шага,
           а стоя в центре клетки под лестницей (95.5, 70.5) зазор 0.31 —
           ещё не касание).
        """
        r = PLAYER_RADIUS / WORLD_TILE
        for x, y in self._stairs_cells:
            if x <= self.px < x + 1 and y <= self.py < y + 1:
                return (x, y)
            if x <= self.px < x + 1 and y + 1 <= self.py < y + 2 \
                    and self.py - r <= (y + 1) + STAIR_TOUCH_EPS:
                return (x, y)
        return None

    def _basement_layer_for_position(self) -> int:
        """Совместимый хелпер: в Дне 3 всегда только L03."""
        return BASEMENT_LAYER

    # ------------------------------------------------------------------ аудио

    def _update_basement_music(self) -> None:
        """L03 играет как луп; сцене не нужно перезапускать её по окончании."""
        if self.phase != "walk" or self.paused or self._shop_music_on:
            return
        if not self._music_started:
            self._music_started = True
            self.app.music.start_basement_music(
                BASEMENT_LAYER, restart=False, start_offset=self._basement_offset)

    def _start_shop_music(self) -> None:
        if self._shop_music_on:
            return
        music = self.app.music
        track = f"basement_l{BASEMENT_LAYER}"
        if music.current_track == track:
            offset = max(0.0, float(music.song_time))
            duration = float(music.basement_durations.get(track, 0.0))
            # song_time может превышать длину файла после уже произошедшего лупа.
            self._basement_offset = offset % duration if duration > 0.0 else offset
        self._shop_music_on = True
        # Продолжаем с сохранённой позиции: после диалога/закрытия магазина
        # песня НЕ начинается заново, а играет дальше с той же секунды.
        music.start_shop_music(start_offset=self._shop_offset)

    def _stop_shop_music(self) -> None:
        if not self._shop_music_on:
            return
        # Запоминаем, на какой секунде остановилась песня магазина, чтобы
        # следующий её старт продолжил трек, а не начал с нуля.
        music = self.app.music
        if music.current_track == "shop":
            off = max(0.0, float(music.song_time))
            dur = float(getattr(music, "shop_duration", 0.0))
            self._shop_offset = off % dur if dur > 0.0 else off
        self._shop_music_on = False
        self._music_started = True
        self.basement_layer = BASEMENT_LAYER
        # Возвращаем ту же позицию L03, а не начинаем песню заново после диалога.
        self.app.music.start_basement_music(
            BASEMENT_LAYER, restart=False, start_offset=self._basement_offset)

    # ------------------------------------------------------------------ жизненный цикл
    def enter(self) -> None:
        self.app.music.stop()
        # Сцена может быть повторно входной после ухода в меню: не наследуем
        # флаг магазинной музыки и не блокируем возврат к L03.
        self._shop_music_on = False
        self._shop_visited = False
        self._shop_offset = 0.0
        self._music_started = False
        if self.shop_entry:
            # сразу в магазине: трек магазина, Навальный на месте
            self._music_started = True
            self._shop_music_on = False
            self._start_shop_music()
        else:
            self.basement_layer = BASEMENT_LAYER
            self._basement_offset = 0.0
            self.app.music.start_basement_music(BASEMENT_LAYER)
            self._music_started = True
        self.app.cursor_ctrl.mode = "menu"

    def leave(self) -> None:
        self.dialog_ctrl.stop()
        self.app.music.stop()

    def push_toast(self, msg: str, t: float = 3.0) -> None:
        self.toasts.append([msg, t])
        if len(self.toasts) > 4:
            self.toasts.pop(0)

    # ------------------------------------------------------------------ коллизии
    def _cell_blocked(self, tx: int, ty: int) -> bool:
        """Клетка непроходима: столкновение или солид-тайл на ЛЬЮБОМ видимом слое.

        Столкновения расчитываются не только по вышестоящему слою, но и с
        проверкой всех видимых слоёв (включая нижний «Земля»): стена на нижнем
        слое блокирует проход даже если поверх неё нарисован непроходимый декор
        или лестница. Лестница (тайлы 21/70) сама по себе не солид — проход
        к ней возможен, но «сквозь стену» под лестницей нельзя.
        """
        m = self.map
        if not (0 <= tx < m["width"] and 0 <= ty < m["height"]):
            return True
        if m["collision"][ty][tx]:
            return True
        solid = m.get("tile_solid", {})
        for L in m["layers"]:
            if not L.get("visible", True):
                continue
            v = L["tiles"][ty][tx]
            if v >= 0 and bool(solid.get(str(v))):
                return True
        return False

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
                    # Закрытая дверь — обычная стена. Открывает её только триггер
                    # музыки у входа в магазин (см. `_reveal_shop`), поэтому
                    # пройти «сквозь дверь» до открытия нельзя.
                    return True
                if self._shop_bounds is not None:
                    _b = self._shop_bounds
                    if not (_b[0] <= tx <= _b[2] and _b[1] <= ty <= _b[3]):
                        return True
                if self._cell_blocked(tx, ty):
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
        """Димас смотрит туда, где курсор (как в Дне 1/2): направление спрайта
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
        # Мировая цель камеры (куда она едет) — курсор в клетках карты:
        tx, ty = self._cam_target()
        z = max(0.05, float(self.camera_zoom))
        wx = (tx + mx / z) / WORLD_TILE
        wy = (ty + my / z) / WORLD_TILE
        ax, ay = wx - self.px, wy - self.py
        if ax * ax + ay * ay <= 0.003:      # курсор почти на игроке — не дёргаем спрайт
            return
        if abs(ax) > abs(ay) * 1.15:
            self.facing = "right" if ax > 0 else "left"
        else:
            self.facing = "down" if ay > 0 else "up"

    def _blood_ratio(self) -> float | None:
        """Доля HP для кровавых кадров — только если кровь включена в настройках.

        Как в бою: при выключенной настройке `show_blood` сцена не передаёт
        `blood_ratio`, поэтому димас всегда рисуется чистым спрайтом.
        """
        try:
            if not bool(self.app.settings.get("show_blood", False)):
                return None
        except Exception:
            return None
        return clamp(self.hp / PLAYER_MAX_HP, 0.0, 1.0)

    def _navalniy_home(self) -> tuple[float, float] | None:
        """Лавка Навального: центр клетки его метки на карте, или None."""
        for nv in self.map.get("navalniy") or []:
            return (float(nv["x"]) + 0.5, float(nv["y"]) + 0.5)
        return None

    def _navalniy_pos(self) -> tuple[float, float] | None:
        """Где Навальный сейчас: катсценная позиция, если он идёт/стоит не у лавки."""
        if self._nav_pos is not None:
            return self._nav_pos
        return self._navalniy_home()

    def _near_navalniy(self) -> bool:
        if not self.navalniy_visible:
            return False
        # При активной музыке магазина радиус чуть больше — вход по требованию.
        radius = self.SHOP_RADIUS_MUSIC if self._shop_music_on else self.SHOP_RADIUS
        pos = self._navalniy_pos()
        if pos is None:
            return False
        return math.hypot(self.px - pos[0], self.py - pos[1]) <= radius

    # --- Облачка реплик Навального -------------------------------------------
    # Та же система, что и в бою: одна реплика в словаре, жизнь в секундах,
    # рисование — `game.ui.speech_bubble`. Отложенные события (победа, читы,
    # позор на первой сложности, покупки...) лежат в профиле и выстреливают
    # при подходе, когда игрок ещё далеко от лавки.
    def _navalniy_distance(self) -> float:
        pos = self._navalniy_pos()
        if pos is None or not self.navalniy_visible:
            return float("inf")
        return math.hypot(self.px - pos[0], self.py - pos[1])

    def _show_navalniy_bubble(self, situation: str, text: str) -> bool:
        text = str(text or "").strip()
        if not text:
            return False
        self._nav_bubble = {"text": text, "situation": situation,
                            "life": NAVALNIY_BARK_LIFE, "max_life": NAVALNIY_BARK_LIFE}
        self._nav_bark_cd = NAVALNIY_BARK_COOLDOWN
        return True

    def _show_pending_navalniy_bark(self, allowed=None) -> bool:
        """Показать самую приоритетную отложенную реплику, если облачко свободно."""
        if self._nav_bubble is not None or self._nav_bark_cd > 0:
            return False
        popped = pop_bark(self._loadout_profile(), allowed=allowed, rng=self.rng)
        if not popped:
            return False
        situation, text = popped
        return self._show_navalniy_bubble(situation, text)

    def _queue_navalniy_bark(self, situation: str) -> None:
        queue_bark(self._loadout_profile(), situation)

    def _contextual_navalniy_situation(self) -> str | None:
        """Контекст по кошельку/снаряжению: богач, банкрот или полный комплект."""
        coins = int(getattr(self, "coins", 0) or 0)
        try:
            state = loadout_state(self._loadout_profile())
        except Exception:
            state = {}
        ability_slots = state.get("ability_slots") or []
        upgrade_slots = state.get("upgrade_slots") or []
        if ability_slots and upgrade_slots \
                and all(ability_slots[:ABILITY_SLOT_COUNT]) \
                and all(upgrade_slots[:UPGRADE_SLOT_COUNT]):
            return "full_loadout"
        if coins >= NAVALNIY_RICH_COINS:
            return "rich"
        try:
            unowned = [int(it["price"]) for it in PURCHASABLE_ITEMS
                       if int(it.get("price", 0)) > 0
                       and it["id"] not in (state.get("owned_abilities") or [])
                       and it["id"] not in (state.get("owned_upgrades") or [])]
        except Exception:
            unowned = []
        if unowned and coins < min(unowned):
            return "broke"
        return None

    def _show_navalniy_bark_for(self, situation: str) -> bool:
        """Показать фразу ситуации напрямую (без очереди): для контекстных реплик."""
        profile = self._loadout_profile()
        try:
            state = navalniy_barks_state(profile)
        except Exception:
            state = {}
        text = bark_text(situation, state, rng=self.rng)
        if not text:
            return False
        recent = state.setdefault("recent_lines", [])
        recent.append(text)
        del recent[:-12]
        return self._show_navalniy_bubble(situation, text)

    def _show_contextual_navalniy_bark(self, fallback: str = "approach") -> bool:
        if self._show_pending_navalniy_bark():
            return True
        situation = self._contextual_navalniy_situation() or fallback
        return self._show_navalniy_bark_for(situation)

    def _tick_navalniy_bubble(self, dt: float) -> None:
        """Жизнь облачка + запуск реплик при подходе/простое у лавки.

        Вызывается из `_frame_tail`, поэтому работает во всех фазах, но новые
        реплики появляются только в свободной ходьбе рядом с магазином —
        не во время диалога, катсцены, витрины или паузы.
        """
        self._nav_bark_cd = max(0.0, float(getattr(self, "_nav_bark_cd", 0.0)) - dt)
        self._nav_ambient_cd = max(0.0, float(getattr(self, "_nav_ambient_cd", 0.0)) - dt)
        bubble = getattr(self, "_nav_bubble", None)
        if bubble is not None:
            bubble["life"] = float(bubble.get("life", 0.0)) - dt
            if bubble["life"] <= 0:
                self._nav_bubble = None
            return
        if self._nav_bark_cd > 0:
            return
        if self.phase != "walk" or not self.navalniy_visible \
                or getattr(self.dialog_ctrl, "active", False):
            self._nav_idle_t = 0.0
            return
        dist = self._navalniy_distance()
        if dist > NAVALNIY_APPROACH_MAX:
            self._nav_approach_armed = False
            self._nav_idle_t = 0.0
            return
        conv_radius = self.SHOP_RADIUS_MUSIC if self._shop_music_on else self.SHOP_RADIUS
        # Подход, но всё ещё далеко от зоны разговора: приветствие/событие
        # в первую очередь, иначе обычная фраза «подходи».
        if dist > conv_radius and not self._nav_approach_armed:
            self._nav_approach_armed = True
            if self._show_contextual_navalniy_bark("approach"):
                self._nav_ambient_cd = NAVALNIY_AMBIENT_COOLDOWN
                return
        if dist <= conv_radius:
            self._nav_approach_armed = True
            if not self.moving:
                self._nav_idle_t = float(getattr(self, "_nav_idle_t", 0.0)) + dt
            else:
                self._nav_idle_t = 0.0
            if self._nav_idle_t >= NAVALNIY_IDLE_BARK_SEC and self._nav_ambient_cd <= 0:
                self._nav_idle_t = 0.0
                if self._show_contextual_navalniy_bark("idle"):
                    self._nav_ambient_cd = NAVALNIY_AMBIENT_COOLDOWN
                return
        # Фоновая реплика в радиусе подхода: редкие подколы по контексту.
        if self._nav_ambient_cd <= 0:
            if self._show_contextual_navalniy_bark("approach"):
                self._nav_ambient_cd = NAVALNIY_AMBIENT_COOLDOWN

    def _draw_navalniy_bubble(self, surf: pygame.Surface) -> None:
        """Облачко над Навальным — тот же `speech_bubble`, что и реплики в бою."""
        bubble = getattr(self, "_nav_bubble", None)
        if bubble is None or not self.navalniy_visible or self.phase != "walk" \
                or getattr(self.dialog_ctrl, "active", False):
            return
        pos = self._navalniy_pos()
        if pos is None:
            return
        font = self.app.fonts.current(13)
        lines = bubble_lines(font, str(bubble.get("text", "")))
        if not lines:
            return
        bw, bh = bubble_size(font, lines)
        sw, sh = surf.get_width(), surf.get_height()
        tp = self._tp()
        zoom = max(0.05, float(self.camera_zoom))
        # Экранная позиция лавки («ноги» спрайта — у нижней грани клетки).
        sx = (pos[0] * WORLD_TILE - self.cam_x) * zoom
        by = (pos[1] * WORLD_TILE + tp / 2 - self.cam_y) * zoom
        # Справа от головы; у правого края — слева. Кламп — в экран и выше HUD.
        x = sx + tp * 0.72 * zoom
        if x + bw > sw - 10:
            x = sx - bw - tp * 0.72 * zoom
        y = by - tp * 1.5 * zoom - bh
        rect = pygame.Rect(int(x), int(y), bw, bh)
        rect.x = max(10, min(sw - bw - 10, rect.x))
        bottom_lim = sh - 170
        rect.y = max(150, min(bottom_lim - bh, rect.y))
        # Не накрывать подсказку игрока и зоны HUD: пробуем сдвиги вверх/влево.
        px = (self.px * WORLD_TILE - self.cam_x) * zoom
        py = (self.py * WORLD_TILE - self.cam_y) * zoom
        avoid = [pygame.Rect(int(px - 130), int(py - tp * 1.8 * zoom), 260,
                             int(tp * 1.9 * zoom))]
        if not self.shop_entry:
            avoid.append(pygame.Rect(856, 40, 408, 212))          # панель задач
        avoid.append(pygame.Rect(14, sh - 156, 304, 142))          # боевой HUD игрока
        for _ in range(6):
            hit = next((obs for obs in avoid if rect.colliderect(obs)), None)
            if hit is None:
                break
            cand_y = hit.top - bh - 8
            cand_x = hit.left - bw - 8
            if cand_y >= 150:
                rect.y = int(cand_y)
            elif cand_x >= 10:
                rect.x = int(cand_x)
                rect.y = max(150, hit.top - bh - 8)
            else:
                rect.y = min(bottom_lim - bh, hit.bottom + 8)
            rect.x = max(10, min(sw - bw - 10, rect.x))
            rect.y = max(150, min(bottom_lim - bh, rect.y))
        draw_bubble(surf, rect, NAVALNIY_NAME, lines, font)

    def _compute_shop_room(self) -> frozenset:
        """Клетки комнаты магазина — музыкальная зона песни магазина.

        Flood-fill от лавки Навального (и клеток триггера диалога `after=shop`)
        по проходимым клеткам. Закрытые двери #445 считаются стенами заливки —
        иначе комната утекла бы в коридоры подвала; сами клетки дверей входят
        в зону (стоя в дверях — ещё в магазине, шаг наружу — уже L03).
        Пустое множество — на карте нет ни лавки, ни триггера магазина: тогда
        музыка работает по близости к Навальному, как раньше (см.
        `_inside_shop_room`).
        """
        seeds: list[tuple[int, int]] = []
        for nv in self.map.get("navalniy") or []:
            try:
                seeds.append((int(nv.get("x", 0)), int(nv.get("y", 0))))
            except (TypeError, ValueError):
                continue
        for t in self.map.get("triggers") or []:
            if t.get("type") == "dialog" and t.get("after") == "shop":
                try:
                    tx, ty = int(t.get("x", 0)), int(t.get("y", 0))
                    tw, th = int(t.get("w", 1)), int(t.get("h", 1))
                except (TypeError, ValueError):
                    continue
                for x in range(tx, tx + max(1, tw)):
                    for y in range(ty, ty + max(1, th)):
                        seeds.append((x, y))
        w, h = self.map["width"], self.map["height"]
        doors = set(self._door_cells)
        seen: set[tuple[int, int]] = set()
        stack = [s for s in seeds
                 if 0 <= s[0] < w and 0 <= s[1] < h
                 and s not in doors and not self._cell_blocked(*s)]
        while stack:
            cell = stack.pop()
            if cell in seen:
                continue
            seen.add(cell)
            x, y = cell
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen \
                        and (nx, ny) not in doors and not self._cell_blocked(nx, ny):
                    stack.append((nx, ny))
        if not seen:
            return frozenset()
        return frozenset(seen | doors)

    def _inside_shop_room(self) -> bool:
        """Клетка игрока — внутри комнаты магазина (там играет песня магазина)."""
        if not self._shop_room_cells:
            # Комната не посчиталась (карта без лавки): музыка по близости.
            return self._near_navalniy()
        return (int(math.floor(self.px)), int(math.floor(self.py))) in self._shop_room_cells

    def _shop_dialogue_lines(self) -> list[dict]:
        """Реплики диалога магазина из карты (триггер dialog c after=shop).

        Каждой реплике Навального назначаем своё настроение по кругу
        (soft → serious → default), чтобы в диалоге и в мире менялись фото:
        худи, за решёткой, клетчатая рубашка (см. NAVALNIY_MOOD_ASSET).
        """
        moods = ("soft", "serious", "default")
        nav_count = 0
        for t in self.map.get("triggers", []):
            if t.get("type") == "dialog" and t.get("after") == "shop":
                lines = []
                for raw in t.get("lines", []):
                    if not raw.get("text"):
                        continue
                    line = dict(raw)
                    if line.get("name") == NAVALNIY_NAME:
                        line["mood"] = moods[nav_count % len(moods)]
                        nav_count += 1
                    lines.append(line)
                return lines
        return []

    # ------------------------------------------------------------------ первая встреча
    def _nav_path_to(self, target: tuple[float, float]) -> tuple[list[tuple[float, float]], float]:
        """Путь Навального к точке `target`: BFS по проходимым клеткам сцены.

        Точки пути — центры клеток (старт — точная текущая позиция, финиш —
        точная `target`). Если BFS не нашёл маршрут (редкий случай на
        обрезанной карте), остаётся прямая — фото Навального всё равно
        дойдёт, просто может пройти по диагонали.
        """
        start_pos = self._navalniy_pos()
        if start_pos is None:
            return [], 0.0
        m = self.map
        w, h = int(m["width"]), int(m["height"])
        start = (clamp(int(math.floor(start_pos[0])), 0, w - 1),
                 clamp(int(math.floor(start_pos[1])), 0, h - 1))
        goal = (clamp(int(math.floor(target[0])), 0, w - 1),
                clamp(int(math.floor(target[1])), 0, h - 1))
        path: list[tuple[float, float]] = []
        if start != goal:
            from collections import deque
            prev: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
            q: deque = deque([start])
            while q:
                x, y = q.popleft()
                if (x, y) == goal:
                    break
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if not (0 <= nx < w and 0 <= ny < h) or (nx, ny) in prev:
                        continue
                    # Цель разрешаем даже вплотную к стене (радиус корпуса
                    # игрока мог сделать её клетку «blocked» для сцены).
                    if (nx, ny) != goal and self._blocked(nx + 0.5, ny + 0.5):
                        continue
                    prev[(nx, ny)] = (x, y)
                    q.append((nx, ny))
            if goal in prev:
                cells: list[tuple[int, int]] = []
                cur: tuple[int, int] | None = goal
                while cur is not None:
                    cells.append(cur)
                    cur = prev[cur]
                path = [(c[0] + 0.5, c[1] + 0.5) for c in reversed(cells)]
        points: list[tuple[float, float]] = [start_pos]
        for p in path:
            if math.hypot(p[0] - points[-1][0], p[1] - points[-1][1]) > 0.01:
                points.append(p)
        if math.hypot(target[0] - points[-1][0], target[1] - points[-1][1]) > 0.01:
            points.append((float(target[0]), float(target[1])))
        elif len(points) > 1:
            points[-1] = (float(target[0]), float(target[1]))
        points = self._smooth_nav_path(points)
        length = sum(math.hypot(b[0] - a[0], b[1] - a[1])
                     for a, b in zip(points, points[1:]))
        return points, length

    def _smooth_nav_path(self, points: list[tuple[float, float]]) -> list[tuple[float, float]]:
        """Срезать углы BFS-лесенки: жадно прыгать к самой дальней видимой точке.

        Комната магазина открытая, и Навальный идёт через зал по диагонали,
        а не вдоль стен по клеткам — так катсцена короче и выглядит живее.
        Видимость отрезка проверяется сэмплами коллизии сцены, концевые
        точки не проверяются (цель может стоять вплотную к стене).
        """
        if len(points) < 3:
            return points

        def _visible(a: tuple[float, float], b: tuple[float, float]) -> bool:
            dist = math.hypot(b[0] - a[0], b[1] - a[1])
            steps = max(1, int(dist / 0.3))
            for i in range(1, steps):
                t = i / steps
                x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                if self._blocked(x, y):
                    return False
            return True

        out = [points[0]]
        i = 0
        while i < len(points) - 1:
            j = len(points) - 1
            while j > i + 1 and not _visible(points[i], points[j]):
                j -= 1
            out.append(points[j])
            i = j
        return out

    @staticmethod
    def _truncate_path(points: list[tuple[float, float]], dist: float) -> tuple[list[tuple[float, float]], float]:
        """Обрезать путь на расстоянии `dist` от старта (не дальше финиша)."""
        if not points:
            return [], 0.0
        out: list[tuple[float, float]] = [points[0]]
        remaining = max(0.0, float(dist))
        for a, b in zip(points, points[1:]):
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            if remaining <= seg:
                t = remaining / seg if seg > 0 else 0.0
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                break
            remaining -= seg
            out.append(b)
        else:
            if out[-1] != points[-1]:
                out.append(points[-1])
        deduped = [out[0]]
        for p in out[1:]:
            if math.hypot(p[0] - deduped[-1][0], p[1] - deduped[-1][1]) > 0.01:
                deduped.append(p)
        length = sum(math.hypot(b[0] - a[0], b[1] - a[1])
                     for a, b in zip(deduped, deduped[1:]))
        return deduped, length

    def _start_navalny_walk(self, target: tuple[float, float], speed: float, on_done=None) -> bool:
        """Отправить Навального к точке; `on_done` зовётся по прибытии.

        Путь нулевой длины (уже на месте) прибытием не считается — колбэк
        выполняется сразу, фаза ходьбы не ставится.
        """
        points, length = self._nav_path_to(target)
        return self._start_navalny_walk_path(points, length, speed, on_done=on_done)

    def _start_navalny_walk_path(self, points: list[tuple[float, float]], length: float,
                                 speed: float, on_done=None) -> bool:
        """Ходьба по уже посчитанному пути (см. `_nav_path_to`/`_truncate_path`)."""
        if not points or length <= 0.01:
            self._nav_pos = points[-1] if points else self._navalniy_pos()
            self._nav_walk_path = []
            self._nav_walk_len = 0.0
            self._nav_walk_dist = 0.0
            self._nav_walk_after = None
            if on_done is not None:
                on_done()
            return True
        self._nav_pos = points[0]
        self._nav_walk_path = points
        self._nav_walk_len = length
        self._nav_walk_dist = 0.0
        # Дальнюю ходьбу ускоряем, чтобы катсцена не затягивалась: путь от
        # лавки до дверей — самый длинный, и идти его пешком 6 секунд игрок
        # будет просто стоять. Потолок — всё равно живой темп, не телепорт.
        self._nav_walk_speed = max(speed, min(9.0, length / 2.8)) if length > 0 else speed
        self._nav_walk_after = on_done
        self.phase = "nav_walk"
        self.moving = False
        self.prompt = ""
        return True

    def _update_navalny_walk(self, dt: float, inp) -> None:
        """Ходьба Навального по катсцене (первая встреча и возвращение к лавке).

        Esc/Tab/Пробел пропускают саму ходьбу — Навальный сразу оказывается
        в точке назначения и катсцена продолжается (диалог/магазин), а
        управление игроком не возвращается раньше времени.
        """
        self.moving = False
        self.prompt = ""
        if inp.esc_pressed() or inp.scancode_pressed(pygame.KSCAN_TAB) \
                or inp.space_pressed():
            self._nav_walk_dist = self._nav_walk_len
        else:
            self._nav_walk_dist = min(self._nav_walk_len,
                                      self._nav_walk_dist + self._nav_walk_speed * dt)
        if self._nav_walk_path:
            x, y, _dx, _dy = self._point_along_path(
                self._nav_walk_path, self._nav_walk_dist)
            self._nav_pos = (x, y)
        self.anim_t += dt
        self._tick_status(dt)
        self._frame_tail(dt)
        if self._nav_walk_dist >= self._nav_walk_len:
            if self._nav_walk_path:
                self._nav_pos = self._nav_walk_path[-1]
            cb = self._nav_walk_after
            self._nav_walk_after = None
            self._nav_walk_path = []
            self._nav_walk_len = 0.0
            self._nav_walk_dist = 0.0
            self.phase = "walk"
            if cb is not None:
                cb()

    def _begin_first_meeting(self) -> bool:
        """Запуск катсцены первой встречи. True — катсцена началась/идёт диалог.

        Навальный идёт от лавки к игроку (если игрок уже совсем рядом —
        диалог сразу, без бессмысленной ходьбы на месте) и останавливается
        в MEET_STOP_DIST тайлах. В shop_entry-режиме катсцены нет: там
        игрок уже знаком с Навальным по Дню 3, и разговор — обычный, по E.
        """
        if self.shop_entry or self.first_meeting_done or self._meeting_started:
            return False
        if self.dialog_ctrl.active or self.phase != "walk":
            return False
        home = self._navalniy_home()
        if home is None:
            return False
        self._meeting_started = True
        # Вход в магазин мог случиться без музыкального триггера (дверь
        # туалета/прямой телепорт в комнату) — двери и музыка нужны и тут.
        self._reveal_shop()
        player = (self.px, self.py)
        points, length = self._nav_path_to(player)
        stop_points, _stop_len = self._truncate_path(
            points, max(0.0, length - MEET_STOP_DIST))
        if length <= MEET_INSTANT_DIST:
            if stop_points:
                self._nav_pos = stop_points[-1]
            self._start_first_meeting_dialogue()
            return True
        self._start_navalny_walk_path(stop_points, _stop_len, MEET_WALK_SPEED,
                                      on_done=self._start_first_meeting_dialogue)
        return True

    def _face_navalniy(self) -> None:
        """Димас смотрит на Навального (порог |x|>|y|*1.15, как везде)."""
        pos = self._navalniy_pos()
        if pos is None:
            return
        dx, dy = pos[0] - self.px, pos[1] - self.py
        if abs(dx) > abs(dy) * 1.15:
            self.facing = "right" if dx > 0 else "left"
        else:
            self.facing = "down" if dy >= 0 else "up"

    def _start_first_meeting_dialogue(self) -> None:
        """Навальный дошёл (или уже стоял рядом) — приветствие у входа.

        Играет только первые две реплики («О, явился!..» и «Проходи!»):
        разговор на пороге не нужен, дальше `_on_meeting_intro_done` ведёт
        игрока автопилотом вглубь магазина, и основной сценарий идёт там.
        """
        self._face_navalniy()
        self.moving = False
        self.prompt = ""
        lines = [dict(ln) for ln in DAY3_FIRST_MEETING[:2]]
        self._start_dialog(lines, on_complete=self._on_meeting_intro_done)

    def _on_meeting_intro_done(self, info: dict) -> None:
        """«Проходи!» сказано — автопилот ведёт димаса за Навальным к лавке.

        Если вести некуда (игрок и так у лавки, путь короче MEET_LEAD_MIN),
        основной диалог начинается сразу на месте.
        """
        if self._begin_meeting_lead():
            return
        self._start_meeting_main_dialogue()

    def _begin_meeting_lead(self) -> bool:
        """Навальный ведёт игрока к своей лавке; игрок идёт следом сам.

        Общий путь: точка игрока -> точка Навального -> лавка. Навальный
        стартует со своей точки на этом пути и идёт вперёд, игрок —
        позади на MEET_FOLLOW_GAP по тому же пути. True — ходьба пошла.
        """
        home = self._navalniy_home()
        nav_pos = self._navalniy_pos()
        if home is None or nav_pos is None:
            return False
        points, length = self._nav_path_to(home)
        if length < MEET_LEAD_MIN:
            return False
        combined: list[tuple[float, float]] = [(self.px, self.py)]
        for p in points:
            if math.hypot(p[0] - combined[-1][0], p[1] - combined[-1][1]) > 0.01:
                combined.append(p)
        total = sum(math.hypot(b[0] - a[0], b[1] - a[1])
                    for a, b in zip(combined, combined[1:]))
        if total <= 0.01:
            return False
        # Навальный на общем пути там же, где придёт `_nav_path_to` старт:
        # первый сегмент — от игрока до его текущей точки.
        first_seg = math.hypot(points[0][0] - self.px, points[0][1] - self.py)
        self._lead_path = combined
        self._lead_len = total
        self._lead_nav_dist = first_seg
        self._lead_speed = max(MEET_WALK_SPEED, min(9.0, length / 2.8))
        self.phase = "meet_lead"
        self.moving = True
        self.prompt = ""
        return True

    def _update_meet_lead(self, dt: float, inp) -> None:
        """Автопилот «Проходи!»: Навальный впереди, димас следом за ним.

        Esc/Tab/Пробел пропускают ходьбу — оба сразу на финальных точках
        у лавки, и начинается основной диалог.
        """
        self.prompt = ""
        if inp.esc_pressed() or inp.scancode_pressed(pygame.KSCAN_TAB) \
                or inp.space_pressed():
            self._lead_nav_dist = self._lead_len
        else:
            self._lead_nav_dist = min(self._lead_len,
                                      self._lead_nav_dist + self._lead_speed * dt)
        x, y, _dx, _dy = self._point_along_path(self._lead_path, self._lead_nav_dist)
        self._nav_pos = (x, y)
        # Игрок — позади Навального по тому же пути на MEET_FOLLOW_GAP.
        player_dist = max(0.0, self._lead_nav_dist - MEET_FOLLOW_GAP)
        self.px, self.py, dx_seg, dy_seg = self._point_along_path(
            self._lead_path, player_dist)
        if dx_seg or dy_seg:
            if abs(dx_seg) > abs(dy_seg) * 1.15:
                self.facing = "right" if dx_seg > 0 else "left"
            else:
                self.facing = "down" if dy_seg > 0 else "up"
        self.moving = self._lead_nav_dist < self._lead_len
        self.anim_t += dt
        self._tick_status(dt)
        self._frame_tail(dt)
        if self._lead_nav_dist >= self._lead_len:
            # Игрок остался позади на MEET_FOLLOW_GAP — там и встанет.
            self.moving = False
            self._nav_pos = self._lead_path[-1]
            self._lead_path = []
            self._lead_len = 0.0
            self._lead_nav_dist = 0.0
            self.phase = "walk"
            self._start_meeting_main_dialogue()

    def _start_meeting_main_dialogue(self) -> None:
        """Основной разговор — уже у лавки, а не на пороге магазина."""
        self._face_navalniy()
        self.moving = False
        self.prompt = ""
        lines = [dict(ln) for ln in DAY3_FIRST_MEETING[2:]]
        self._start_dialog(lines, on_complete=self._on_first_meeting_dialogue)

    def _on_first_meeting_dialogue(self, info: dict) -> None:
        """Финал первой встречи: Навальный возвращается к лавке, а витрина
        открывается только после его возвращения и только если игрок выбрал
        «Посмотреть ассортимент». «Не сейчас» — без магазина; поговорить
        повторно и открыть его можно обычным разговором по E."""
        self.first_meeting_done = True
        declined = info.get("choice_text") == SHOP_DECLINE_CHOICE or (
            info.get("choice_index") == 1 and not info.get("choice_text"))
        self._meet_open_shop_after = not declined
        if not self._shop_music_on:
            self._start_shop_music()
        home = self._navalniy_home()
        if home is None:
            self._finish_meeting_return()
            return
        self._start_navalny_walk(home, MEET_RETURN_SPEED,
                                 on_done=self._finish_meeting_return)

    def _finish_meeting_return(self) -> None:
        """Навальный дома у лавки: позиция снова берётся из метки карты."""
        self._nav_pos = None
        open_shop = self._meet_open_shop_after
        self._meet_open_shop_after = False
        if open_shop:
            self.shop_opened = True
            self._complete_goal(GOAL_SHOP)
            self._open_shop()
        else:
            self.phase = "walk"

    def _check_stairs_exit(self) -> bool:
        """Финал: после магазина касание лестницы уводит игрока наверх.

        В обычном Дне 3 выход есть только после разговора с Навальным
        (`shop_opened`): раньше покажем подсказку. При прямом входе в магазин
        из главного меню (`shop_entry`) разговор НЕ обязателен — игрок может
        сразу развернуться и подняться обратно по лестнице в главное меню,
        не поговорив с Навальным. В обычный День 3 такой лазейки нет.
        """
        cell = self._touching_stairs()
        if self.exit_done or self.phase != "walk" or cell is None:
            return False
        if not self.shop_opened and not self.shop_entry:
            self.prompt = "Сначала поговори с Навальным!"
            return False
        self._start_stairs_climb(cell)
        return True

    # ------------------------------------------------------------------ финал
    def _start_stairs_climb(self, cell: tuple[int, int] | None = None) -> None:
        """Димас сам поднимается по лестнице: без диалога, как и просили."""
        self.phase = "climb"
        self._climb_t = 0.0
        self._climb_from = (self.px, self.py)
        self._climb_to = self._stairs_climb_target(cell)
        self.camera_zoom = 1.0
        self.facing = "up"
        self.moving = True
        self.prompt = ""
        self.exit_done = True
        self._complete_goal(GOAL_EXIT)

    def _stairs_climb_target(self, cell: tuple[int, int] | None = None) -> tuple[float, float]:
        """Цель подъёма: ровно STAIR_CLIMB_RISE (2) тайла вверх от СТАРТА анимации.

        Раньше целью была «верхняя клетка лестницы минус 2 тайла», и из-за
        длинной лестницы игрок уезжал вверх заметно выше двух тайлов.
        Теперь подъём всегда ровно на 2 тайла от точки запуска — и всё.
        По горизонтали анимация плавно ведёт игрока к центру задетой клетки
        лестницы: стартовать касание можно у её края, но подниматься он должен
        по самой лестнице, а не по стене рядом с ней.
        """
        x = cell[0] + 0.5 if cell is not None else self.px
        return (x, self.py - STAIR_CLIMB_RISE)

    def _update_climb(self, dt: float, inp) -> None:
        """Анимация ходьбы по лестнице вверх, затемнение и завершение дня."""
        self._climb_t += dt
        k = clamp(self._climb_t / max(0.2, STAIR_CLIMB_DURATION), 0.0, 1.0)
        ease = 1.0 - (1.0 - k) ** 2
        x0, y0 = self._climb_from
        x1, y1 = self._climb_to
        self.px = x0 + (x1 - x0) * ease
        self.py = y0 + (y1 - y0) * ease
        self.facing = "up"
        self.moving = True
        self.anim_t += dt
        self._tick_status(dt)
        self._frame_tail(dt)
        if k >= 1.0:
            self.moving = False
            self.phase = "black"
            self.black_t = 0.0

    def _update_descend(self, dt: float, inp) -> None:
        """Спуск по лестнице при входе в магазин из главного меню.

        Автопилота к Навальному НЕТ: анимация спускает игрока только по
        лестнице на клетку под ней, после чего сразу отдаёт управление —
        к Навальному игрок подходит сам, диалог он начинает сам по E.
        """
        self._descend_t += dt
        k = clamp(self._descend_t / max(0.2, self._descend_duration), 0.0, 1.0)
        if self._descend_path:
            self.px, self.py, dx_seg, dy_seg = self._point_along_path(
                self._descend_path, self._descend_len * k)
            if abs(dx_seg) > abs(dy_seg):
                self.facing = "right" if dx_seg > 0 else "left"
            elif dy_seg:
                self.facing = "down" if dy_seg > 0 else "up"
        else:
            ease = 1.0 - (1.0 - k) ** 2
            x0, y0 = self._descend_from
            x1, y1 = self._descend_to
            self.px = x0 + (x1 - x0) * ease
            self.py = y0 + (y1 - y0) * ease
            self.facing = "down"
        self.moving = True
        self.anim_t += dt
        self._tick_status(dt)
        self._frame_tail(dt)
        if k >= 1.0:
            self.moving = False
            self.facing = "down"
            # Всё: дальше игрок идёт сам — без автопилота к Навальному,
            # без авто-диалога и без телепорта в точку магазина.
            self.phase = "walk"

    def _fade_alpha(self) -> int:
        """Прозрачность чёрного затемнения финала (0 — экран чистый).

        Гасить начинаем уже во время подъёма (на второй его половине), а после
        него просто доводим до полной темноты — без скачка яркости на стыке фаз.
        """
        if self.phase == "climb":
            k = clamp(self._climb_t / max(0.2, STAIR_CLIMB_DURATION), 0.0, 1.0)
            return int(255 * CLIMB_FADE_MAX * clamp((k - 0.45) / 0.55, 0.0, 1.0))
        if self.phase == "black":
            k = clamp(self.black_t / max(0.05, FADE_DURATION), 0.0, 1.0)
            return int(255 * (CLIMB_FADE_MAX + (1.0 - CLIMB_FADE_MAX) * k))
        return 0

    # ------------------------------------------------------------------ обновление
    def update(self, dt: float, inp) -> None:
        self.time += dt
        if self.paused:
            self._update_pause(dt, inp)
            return
        if self.phase == "climb":
            # Финальная анимация: игрок уже не управляет димасом.
            self._update_climb(dt, inp)
            return
        if self.phase == "descend":
            # Спуск по лестнице при входе в магазин из главного меню.
            self._update_descend(dt, inp)
            return
        if self.phase == "nav_walk":
            # Катсцена первой встречи: Навальный идёт к игроку (или обратно
            # к лавке), игрок временно без управления.
            self._update_navalny_walk(dt, inp)
            return
        if self.phase == "meet_lead":
            # Автопилот «Проходи!»: Навальный ведёт игрока к лавке.
            self._update_meet_lead(dt, inp)
            return
        self._update_zoom(dt, inp)
        if self.dialog_ctrl.active:
            self.moving = False
            self.dialog_ctrl.update(dt, inp)
            self._tick_status(dt)
            self._frame_tail(dt)
            return

        if self.phase == "black":
            self.black_t += dt
            if self.black_t > DAY_END_DELAY:
                self._complete_day()
            return

        if self.phase == "navalny_menu":
            # Меню повторного подхода из главного меню: Магазин / Шахматы / Пока!
            self._update_navalny_menu(dt, inp)
            self._frame_tail(dt)
            return

        if self.phase == "chess":
            # Партия с Алексеем Навальным (см. game/game/chess_match.py).
            self._update_chess(dt, inp)
            self._frame_tail(dt)
            return

        if self.phase == "shop":
            # в магазине Esc закрывает магазин (пауза — потом, на карте)
            self._update_shop(dt, inp)
            self._frame_tail(dt)
            return

        if self.phase == "wardrobe":
            self._update_wardrobe(dt, inp)
            self._frame_tail(dt)
            return

        if inp.esc_pressed():
            self._open_pause()
            return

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
        # Взгляд — за курсором, как в Дне 1/2 и в бою (порог |x|>|y|*1.15):
        self._face_cursor(inp)
        if dx and dy:
            dx *= 0.7071
            dy *= 0.7071
        mult = _game_consts()["SPEED_POTION_MULT"] if self.speed_timer > 0 else 1.0
        step = self.PLAYER_SPEED / WORLD_TILE * mult * dt
        if dx:
            self._try_move(dx * step, 0.0)
        if dy:
            self._try_move(0.0, dy * step)

        self._tick_status(dt)

        ptx, pty = int(math.floor(self.px)), int(math.floor(self.py))
        # В отделённом магазине (shop_entry) зелий Дня 3 нет вообще: ни подбора,
        # ни отрисовки (см. `_draw_world`). Монеты зоны магазина — вне зоны.
        for i, p in enumerate(self.map["potions"]):
            if not self.shop_entry and i not in self.picked_potions \
                    and p["x"] == ptx and p["y"] == pty:
                self.picked_potions.add(i)
                self._apply_potion(p["kind"])
        for i, c in enumerate(self.map.get("coins") or []):
            if i not in self.picked_coins and c["x"] == ptx and c["y"] == pty:
                self.picked_coins.add(i)
                value = int(c.get("value", 5))
                self.coins += value
                # Сразу в профиль: монета собрана навсегда и баланс не сгорит.
                mark_day3_coin_collected(getattr(self.app, "profile", None), i, save=False)
                self._sync_coins_to_profile(save=True)
                self._floater(f"+{value}", COIN_RED)
                try:
                    self.app.sounds.play_synth("coin", volume=0.7)
                except Exception:
                    pass

        # Скрытые двери пропускают игрока, поэтому вход в любую из них также
        # считается подходом к магазинной музыке: обойти встречу с Навальным
        # через другую дверь не получится.
        if not self.navalniy_visible and (ptx, pty) in self._door_cells:
            self._reveal_shop()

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

        # цель «обойти подвал» закрывается триггером музыки (вход в магазин) — см. _fire

        # Музыка магазина — по КОМНАТЕ магазина, а не по кругу вокруг лавки:
        # внутри комнаты (лавка, зал, лестница-выход — всё это одна комната)
        # играет песня магазина, L03 возвращается только когда игрок ВЫШЕЛ
        # из магазина за двери. Раньше был круг 5 тайлов вокруг Навального,
        # и песня Дня 3 включалась посреди магазина, стоило после закрытия
        # витрины сделать пару шагов к лестнице (она в ~13 тайлах от лавки).
        # Закрытие витрины музыку НЕ трогает (см. `_close_shop`). Пока игрок
        # в комнату ещё не входил (`_shop_visited`), музыку от триггера на
        # подходе не глушим. В shop_entry L03 не возвращается никогда — там
        # только магазинная песня. До срабатывания триггера музыки
        # (`navalniy_visible`) песня магазина не включается даже внутри.
        if self._inside_shop_room() and self.navalniy_visible:
            self._shop_visited = True
            if not self._shop_music_on:
                self._start_shop_music()
        elif self._shop_music_on and self._shop_visited \
                and not self.shop_entry:
            self._stop_shop_music()

        # Первая встреча: впервые зашёл в комнату магазина — катсцена.
        # Навальный сам идёт к димасу, дальше диалог первой встречи (с
        # выбором в конце). Повторно катсцена не запускается: после неё
        # остаются обычные разговоры по E у лавки.
        if not self.first_meeting_done and not self._meeting_started \
                and not self.shop_entry and self._inside_shop_room():
            if self._begin_first_meeting():
                self._frame_tail(dt)
                return

        # Разговор по увеличенной дистанции (5 тайлов): только когда играет
        # музыка магазина — то есть игрок находится в магазине Навального
        # в целом (музыкальный триггер уже сработал / прямой вход в магазин).
        # Сквозь стену в этом случае поговорить можно; до триггера
        # `_near_navalniy()` ложен (Навальный скрыт), и разговора нет.
        if self._shop_music_on and not self.dialog_ctrl.active \
                and self._near_navalniy():
            # Промпт разговора — ВСЕГДА «поговорить…», даже вплотную, где карт-
            # триггер успел показать общее «[E] взаимодействие» выше по update.
            self.prompt = "[E] поговорить с Алексеем Навальным"
            if inp.scancode_pressed(pygame.KSCAN_E):
                # Страховка: игрок у лавки раньше катсцены первого входа
                # (например, зашёл в магазин не через комнату, а впритык
                # оказался рядом) — встреча начинается сейчас, а не обычный
                # короткий разговор.
                if not self.first_meeting_done and not self.shop_entry \
                        and self._begin_first_meeting():
                    self._frame_tail(dt)
                    return
                if self.shop_entry:
                    # Повторный подход из главного меню: без начального диалога —
                    # сразу выбор на экране «Магазин / Шахматы / Пока!».
                    self._open_navalny_menu()
                    self._frame_tail(dt)
                    return
                lines = self._shop_dialogue_lines()
                if not lines:
                    self._on_shop_dialogue({})
                else:
                    self._start_dialog(lines, on_complete=self._on_shop_dialogue)
                self._frame_tail(dt)
                return

        # Гардероб у шкафчиков (97–99, 70): один тайл — и E открывает
        # панель снаряжения (способности/улучшения, drag-and-drop).
        if self._near_wardrobe():
            self.prompt = "[E] гардероб: способности и улучшения"
            if inp.scancode_pressed(pygame.KSCAN_E):
                self._open_wardrobe()
                self._frame_tail(dt)
                return

        self._update_basement_music()
        if self._check_stairs_exit():
            return
        self._frame_tail(dt)

    def _trigger_label(self, kind: str) -> str:
        from game.map_editor import TRIGGER_LABELS
        return TRIGGER_LABELS.get(kind, kind)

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
        tx, ty = self._cam_target()
        k = 1.0 - math.exp(-9.0 * max(0.0, dt))
        self.cam_x += (tx - self.cam_x) * k
        self.cam_y += (ty - self.cam_y) * k
        if abs(tx - self.cam_x) < 0.5:
            self.cam_x = tx
        if abs(ty - self.cam_y) < 0.5:
            self.cam_y = ty
        mw, mh = self.map["width"] * WORLD_TILE, self.map["height"] * WORLD_TILE
        vw, vh = self._view_size()
        self.cam_x = clamp_cam(self.cam_x, mw, vw)
        self.cam_y = clamp_cam(self.cam_y, mh, vh)
        self.toasts = [[t, tt - dt] for (t, tt) in self.toasts if tt - dt > 0]
        # Всплывающие надписи подборов поднимаются и гаснут (как damage_text в бою):
        alive = []
        for fl in self.floaters:
            fl[4] -= dt
            fl[3] -= dt * 0.9
            if fl[4] > 0:
                alive.append(fl)
        self.floaters = alive
        # Жизнь облачка Навального и запуск реплик при подходе — в конце кадра
        # (как `_update_bubbles` в бою), после движения камеры и игрока.
        self._tick_navalniy_bubble(dt)

    def _floater(self, text: str, color) -> None:
        """Всплывающая надпись над игроком (подбор зелья/монеты — как в бою)."""
        self.floaters.append([text, color, self.px, self.py - 1.1, 1.25])
        if len(self.floaters) > 6:
            self.floaters.pop(0)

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
            ["day3_pause_resume", "day3_pause_restart", "day3_pause_settings", "day3_pause_menu"])
        self.app.sounds.play_synth("ui_back", volume=0.8)

    def _close_pause(self) -> None:
        self.paused = False
        self.app.music.resume()

    def _restart_day(self) -> None:
        from game.game.day3 import StoryDay3Scene
        # В магазинном входе рестарт остаётся магазинным (полное HP, без HUD
        # дня 3), а не превращается в обычный старт дня с 15 HP.
        self.app.set_scene(StoryDay3Scene(
            self.app, on_done=self.on_done, shop_entry=self.shop_entry))

    def _open_settings_from_pause(self) -> None:
        self.paused = True
        self.app.open_settings_overlay(origin=self)

    def _update_pause(self, dt: float, inp) -> None:
        from game.ui.widgets import handle_buttons
        if inp.esc_pressed():
            self._close_pause()
            return
        self._pause_anim_t = min(self._pause_anim_dur + 1.0,
                                 float(getattr(self, "_pause_anim_t", 0.0)) + dt)
        handle_buttons(self._pause_buttons, self.app)
        self._pause_volume().handle()

    def _draw_pause(self, surf: pygame.Surface) -> None:
        from game.ui.pause_menu import draw_pause_overlay
        draw_pause_overlay(surf, self.app, self._pause_buttons, self._pause_volume(),
                           title="ПАУЗА", footnote="Во время паузы время стоит.",
                           anim_t=getattr(self, "_pause_anim_t", 1.0),
                           anim_dur=getattr(self, "_pause_anim_dur", 0.24))

    # ------------------------------------------------------------------ триггеры
    def _reveal_shop(self) -> None:
        """Триггер музыки открывает двери магазина и показывает Навального.

        До этого двери #445 нарисованы и непроходимы (настоящие закрытые двери),
        а не «невидимая стена». В shop_entry-режиме (вход из главного меню)
        двери не открываются никогда: назад в больницу пути нет.
        """
        if self.shop_entry:
            return
        first = not self.navalniy_visible
        self.navalniy_visible = True
        self._open_door_cells |= self._door_cells
        self._complete_goal(GOAL_EXPLORE)
        self._start_shop_music()
        if first:
            self.push_toast("Где-то рядом играет музыка... Алексей Навальный на месте!", 4.0)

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
                if after == "exit":
                    # Старый выход у двери отключён: финал запускается у лестницы.
                    return False
                on_done = None
                if after == "shop":
                    # Трек магазина включаем ДО разговора: раньше он стартовал
                    # только после диалога, и музыка «начиналась заново».
                    self._start_shop_music()
                    on_done = self._on_shop_dialogue
                self._start_dialog(lines, on_complete=on_done)
        elif kind == "teleport":
            return self._teleport(int(t.get("tx", 0)), int(t.get("ty", 0)))
        elif kind == "battle":
            self.push_toast("Бой в подвале не запускается — проверьте его в самой игре")
        elif kind == "sound":
            self.push_toast("Звук триггера (не проигрывается в сюжете)")
        elif kind == "music":
            # Музыка показывает Навального; двери появятся только в его диалоге.
            if not self.shop_entry:
                self._reveal_shop()
        return False

    def _teleport(self, tx: int, ty: int) -> bool:
        """Телепорт внутри дня 3: переносит димаса в точку (tx, ty) той же карты."""
        self.px = clamp(tx, 0, self.map["width"] - 1) + 0.5
        self.py = clamp(ty, 0, self.map["height"] - 1) + 0.5
        self._snap_camera()
        self.push_toast(f"ТЕЛЕПОРТ → ({tx}, {ty})")
        return True

    def _start_dialog(self, lines: list[dict], on_complete=None) -> None:
        """Карт-строки (name) и сценарные (who) — в формат контроллера.

        Поля выбора (is_choice_prompt/choices/choice_branches) и эмоции
        пробрасываем как есть: контроллер сам нормализует ветки и умеет
        скип к ближайшему выбору, так что катсцена первой встречи и
        карт-триггеры ведут себя одинаково.
        """
        script = []
        for ln in lines:
            if not ln.get("text"):
                continue
            out = {"who": ln.get("who") or ln.get("name", ""),
                   "text": ln.get("text", ""),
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
        self.dialog_ctrl.start(
            script, on_complete=on_complete, allow_skip=True,
            allow_choices=any(l.get("is_choice_prompt") for l in script))

    def _on_shop_dialogue(self, info: dict) -> None:
        # Повторный разговор у лавки: финального выбора там обычно нет, и
        # магазин открывается по завершении. Но если выбранное явно —
        # «Не сейчас», витрину не открываем (тот же смысл, что в катсцене).
        if info.get("choice_text") == SHOP_DECLINE_CHOICE:
            self.first_meeting_done = True
            return
        self.shop_opened = True
        self._complete_goal(GOAL_SHOP)
        # Музыка магазина уже играет с начала разговора — только продолжаем её,
        # никаких перезапусков трека после диалога.
        if not self._shop_music_on:
            self._start_shop_music()
        self._open_shop()

    def _on_exit_dialogue(self, info: dict) -> None:
        """Совместимость: старый финал через диалог теперь просто гасит экран."""
        self.exit_done = True
        self._complete_goal(GOAL_EXIT)
        self.phase = "black"
        self.black_t = 0.0

    # ------------------------------------------------------------------ меню подхода и шахматы
    # Повторный подход из главного меню: начального диалога нет — сразу экран
    # выбора «Магазин / Шахматы / Пока!». Выбор «Шахматы» один раз за игру
    # показывает одноразовый диалог DAY3_CHESS_INTRO (флаг chess_intro_seen в
    # профиле), дальше он автоматически пропускается — начинается партия.
    def _open_navalny_menu(self) -> None:
        if self.phase != "walk":
            return
        self.phase = "navalny_menu"
        self.prompt = ""
        self.moving = False
        self._navalny_menu_hover = None
        self._tiktok_confirm = None
        self._refresh_coins()          # в панели виден настоящий баланс монет
        self._navalny_menu_buttons = self._navalny_menu_rects()
        try:
            self.app.sounds.play_synth("ui_click", volume=0.6)
        except Exception:
            pass

    def _close_navalny_menu(self) -> None:
        self.phase = "walk"
        self._navalny_menu_buttons = []
        self._navalny_menu_hover = None
        self._tiktok_confirm = None

    def _navalny_menu_choice(self, index: int) -> None:
        label = NAVALNY_MENU_CHOICES[index] if 0 <= index < len(NAVALNY_MENU_CHOICES) else ""
        if label == "Магазин":
            self.phase = "walk"
            self._navalny_menu_buttons = []
            self._open_shop()
        elif label == "ТикТоки":
            # Сначала окно оплаты с ценой: покупка только по кнопке «Оплатить».
            self._open_tiktok_confirm()
        elif label == "Шахматы":
            self.phase = "walk"
            self._navalny_menu_buttons = []
            if not self._maybe_chess_intro(on_done=self._open_chess):
                self._open_chess()
        else:  # «Пока!»
            self._close_navalny_menu()

    # --- ТикТоки у Навального: окно оплаты ---------------------------------
    def _tiktok_shop_info(self) -> dict:
        """Цена, баланс и остаток роликов — для кнопки «ТикТоки» и окна оплаты."""
        from game.game.tiktok_shop import TIKTOK_SHOP_PRICE, available_ids
        self._refresh_coins()
        left = len(available_ids(self._loadout_profile()))
        return {
            "price": int(TIKTOK_SHOP_PRICE),
            "coins": int(self.coins),
            "left": int(left),
            "sold_out": left <= 0,
            "enough": int(self.coins) >= int(TIKTOK_SHOP_PRICE) and left > 0,
        }

    def _open_tiktok_confirm(self) -> None:
        """Кнопка «ТикТоки»: показать цену и спросить подтверждение оплаты."""
        self._tiktok_confirm = {}
        try:
            self.app.sounds.play_synth("ui_click", volume=0.6)
        except Exception:
            pass

    def _close_tiktok_confirm(self) -> None:
        self._tiktok_confirm = None

    def _confirm_tiktok_purchase(self) -> None:
        """«Оплатить» в окне оплаты: списываем 500 монет и включаем ролик."""
        info = self._tiktok_shop_info()
        self._tiktok_confirm = None
        if info["sold_out"]:
            self.push_toast("Все ТикТоки у Навального уже куплены")
            try:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            except Exception:
                pass
            return
        if not info["enough"]:
            self.push_toast(f"Не хватает монет: нужно {info['price']}")
            try:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            except Exception:
                pass
            return
        self._buy_and_watch_tiktok()

    def _buy_and_watch_tiktok(self) -> None:
        """Платный ТикТок у Навального: 500 монет за уникальный ролик, пропуск через 30 с.

        Меню остаётся открытым, если купить не вышло (мало монет / всё куплено).
        """
        from game.game.tiktok_shop import TIKTOK_SHOP_SKIP_AFTER, buy_tiktok
        from game.video_player import VideoOverlay
        vid, msg = buy_tiktok(self._loadout_profile(), self.rng)
        self._refresh_coins()
        if vid is None:
            self.push_toast(msg)
            try:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            except Exception:
                pass
            return
        self.phase = "walk"
        self._navalny_menu_buttons = []
        self._navalny_menu_hover = None
        ov = VideoOverlay(self.app, vid, mode="tiktok", skip_after=TIKTOK_SHOP_SKIP_AFTER)
        self.app.video_overlay = ov
        refresh = getattr(self.app, "refresh_window_context", None)
        if callable(refresh):
            refresh()

    def _navalny_menu_rects(self) -> list[pygame.Rect]:
        """Кнопки меню: столбец справа от фото Навального."""
        panel = NAVALNY_MENU_RECT
        bw = panel.w - 250 - 34
        bh = 56
        x = panel.x + 250
        y0 = panel.y + 108
        return [pygame.Rect(x, y0 + i * (bh + 18), bw, bh)
                for i in range(len(NAVALNY_MENU_CHOICES))]

    def _update_navalny_menu(self, dt: float, inp) -> None:
        self._menu_time += dt
        self.prompt = ""
        self._navalny_menu_buttons = self._navalny_menu_rects()
        mouse = self._inp_mouse_pos(inp)
        # Окно оплаты ТикТока открыто — ввод целиком его (как в диалоге покупки в магазине).
        if self._tiktok_confirm is not None:
            if inp.esc_pressed():
                self._close_tiktok_confirm()
                return
            if self._inp_mouse_pressed(inp, 1):
                pay = self._tiktok_confirm.get("pay_rect")
                cancel = self._tiktok_confirm.get("cancel_rect")
                if pay is not None and pay.collidepoint(mouse):
                    self._confirm_tiktok_purchase()
                    return
                # «Отмена», клик мимо окна и Esc — просто закрывают окно оплаты.
                if cancel is not None and cancel.collidepoint(mouse):
                    self._close_tiktok_confirm()
                    return
                self._close_tiktok_confirm()
            return
        self._navalny_menu_hover = None
        for i, rect in enumerate(self._navalny_menu_buttons):
            if rect.collidepoint(mouse):
                self._navalny_menu_hover = i
                break
        if inp.esc_pressed():
            self._close_navalny_menu()
            return
        if self._inp_mouse_pressed(inp, 1):
            for i, rect in enumerate(self._navalny_menu_buttons):
                if rect.collidepoint(mouse):
                    self._navalny_menu_choice(i)
                    return

    def _draw_navalny_menu(self, surf: pygame.Surface, th: dict) -> None:
        fm = self.app.fonts
        panel = NAVALNY_MENU_RECT
        veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        veil.fill((12, 14, 28, 150))
        surf.blit(veil, (0, 0))
        draw_round_panel(surf, panel, fill=th["panel"], border=(255, 200, 110),
                         radius=16, width=3, shadow=True)
        inner = panel.inflate(-12, -12)
        try:
            pygame.draw.rect(surf, (50, 48, 70), inner, 1, border_radius=12)
        except Exception:
            pass
        # Фото Навального (клетчатая рубашка «3») слева, кнопки справа.
        photo = (self.navalniy_sprites or {}).get("3")
        box = pygame.Rect(panel.x + 24, panel.y + 92, 210, panel.h - 116)
        if photo is not None:
            scale = min(box.w / photo.get_width(), box.h / photo.get_height())
            size = (max(1, int(photo.get_width() * scale)),
                    max(1, int(photo.get_height() * scale)))
            scaled = pygame.transform.smoothscale(photo, size)
            surf.blit(scaled, scaled.get_rect(center=box.center).topleft)
        draw_text(surf, fm.current(PX_TITLE, bold=True), NAVALNIY_NAME,
                  (panel.x + 34, panel.y + 16), (150, 230, 170))
        draw_text(surf, fm.current(PX_BODY),
                  "«Привет, брат. Чего надо?»",
                  (panel.x + 250, panel.y + 22 + fm.current(PX_TITLE, bold=True).get_height()),
                  th["muted"])
        # Баланс монет прямо в панели: без него цена ТикТока была «числом из воздуха».
        shop = self._tiktok_shop_info()
        _draw_fit_px(surf, fm, f"Монеты: {shop['coins']}", 220,
                     (panel.right - 20, panel.y + 16), 14, COIN_RED, bold=True,
                     anchor="topright")
        labels = NAVALNY_MENU_CHOICES
        for i, rect in enumerate(self._navalny_menu_buttons):
            hover = self._navalny_menu_hover == i
            if labels[i] == "ТикТоки":
                fill = (130, 56, 100) if hover else (96, 40, 76)
                border = (255, 150, 210) if hover else (220, 110, 170)
                text = (255, 230, 246)
            elif labels[i] == "Пока!":
                fill = (120, 70, 70) if hover else (96, 52, 52)
                border = (230, 130, 130) if hover else (196, 108, 108)
                text = (255, 222, 222)
            elif labels[i] == "Шахматы":
                fill = (58, 108, 130) if hover else (40, 78, 96)
                border = (130, 200, 226) if hover else (108, 156, 176)
                text = (218, 244, 255)
            else:
                fill = (58, 130, 84) if hover else (40, 98, 62)
                border = (140, 226, 160) if hover else (108, 176, 124)
                text = (222, 255, 226)
            draw_round_panel(surf, rect, fill=fill, border=border, radius=12,
                             width=2, shadow=hover)
            if labels[i] == "ТикТоки":
                # Цена видна сразу на кнопке — сколько стоит просмотр ТикТока.
                if shop["sold_out"]:
                    price_lbl, price_col = "всё куплено", th["muted"]
                else:
                    price_lbl, price_col = f"{shop['price']} монет", COIN_RED
                draw_text(surf, fm.current(PX_BODY, bold=True), labels[i],
                          (rect.x + 18, rect.centery), text, anchor="midleft")
                _draw_fit_px(surf, fm, price_lbl, rect.w - 150, (rect.right - 16, rect.centery),
                             14, price_col, bold=True, anchor="midright")
            else:
                draw_text(surf, fm.current(PX_BODY, bold=True), labels[i],
                          rect.center, text, anchor="center")
        if self._tiktok_confirm is not None:
            self._draw_tiktok_confirm(surf, th, shop)

    def _draw_tiktok_confirm(self, surf: pygame.Surface, th: dict, shop: dict) -> None:
        """Окно оплаты ТикТока: цена, баланс и кнопки «Оплатить» / «Отмена»."""
        fm = self.app.fonts
        sw, sh = surf.get_size()
        veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        surf.blit(veil, (0, 0))
        pw, ph = 500, 228
        panel = pygame.Rect((sw - pw) // 2, (sh - ph) // 2, pw, ph)
        draw_round_panel(surf, panel, fill=(24, 26, 44), border=(255, 150, 210),
                         radius=16, width=3, shadow=True)
        draw_text(surf, fm.current(PX_BODY, bold=True), "ТикТок у Алексея Навального",
                  (panel.centerx, panel.y + 18), (255, 216, 240), anchor="midtop")
        # Цена — крупно, красным (цвет красных монет).
        _draw_fit_px(surf, fm, f"Просмотр стоит {shop['price']} красных монет",
                     pw - 48, (panel.centerx, panel.y + 60), 15, COIN_RED, bold=True,
                     anchor="midtop")
        _draw_fit_px(surf, fm, f"У тебя: {shop['coins']} монет",
                     pw - 48, (panel.centerx, panel.y + 88), 14, th["text"], anchor="midtop")
        if shop["sold_out"]:
            note, note_col = "Все ТикТоки у Навального уже куплены", th["muted"]
        elif not shop["enough"]:
            note = f"Не хватает {shop['price'] - shop['coins']} монет"
            note_col = (255, 170, 120)
        else:
            note, note_col = "После оплаты ролик запустится сразу", th["muted"]
        _draw_fit_px(surf, fm, note, pw - 48, (panel.centerx, panel.y + 116), 12,
                     note_col, anchor="midtop")
        bw, bh, gap = 170, 46, 24
        pay_rect = pygame.Rect(panel.centerx - bw - gap // 2, panel.bottom - bh - 18, bw, bh)
        cancel_rect = pygame.Rect(panel.centerx + gap // 2, panel.bottom - bh - 18, bw, bh)
        mouse = self._inp_mouse_pos(getattr(self.app, "input", None))
        can_pay = bool(shop["enough"])
        if can_pay:
            pay_fill = (60, 140, 80) if pay_rect.collidepoint(mouse) else (40, 100, 60)
            pay_border, pay_text = (120, 230, 140), (220, 255, 220)
        else:
            pay_fill = (56, 56, 68)
            pay_border, pay_text = (100, 100, 118), (150, 150, 168)
        draw_round_panel(surf, pay_rect, fill=pay_fill, border=pay_border,
                         radius=10, width=2, shadow=False)
        draw_text(surf, fm.current(PX_BODY, bold=True), "Оплатить",
                  pay_rect.center, pay_text, anchor="center")
        cancel_fill = (140, 60, 60) if cancel_rect.collidepoint(mouse) else (100, 40, 40)
        draw_round_panel(surf, cancel_rect, fill=cancel_fill, border=(230, 120, 120),
                         radius=10, width=2, shadow=False)
        draw_text(surf, fm.current(PX_BODY, bold=True), "Отмена",
                  cancel_rect.center, (255, 220, 220), anchor="center")
        self._tiktok_confirm["pay_rect"] = pay_rect
        self._tiktok_confirm["cancel_rect"] = cancel_rect

    # --- шахматы ---------------------------------------------------------------
    def _maybe_chess_intro(self, on_done) -> bool:
        """Одноразовый диалог «О, шахматы?..» (DAY3_CHESS_INTRO).

        Показывается ровно один раз за всю игру: флаг `chess_intro_seen`
        пишется в профиль при первом показе, дальше диалог автоматически
        пропускается (False — сразу партия).
        """
        prof = self._loadout_profile()
        data = getattr(prof, "data", None)
        if isinstance(data, dict) and data.get("chess_intro_seen"):
            return False
        if isinstance(data, dict):
            data["chess_intro_seen"] = True
            self._save_loadout()
        lines = [dict(ln) for ln in DAY3_CHESS_INTRO]
        self._start_dialog(lines, on_complete=lambda _info: on_done())
        return True

    def _open_chess(self) -> None:
        if self.phase == "chess":
            return
        self.phase = "chess"
        self.prompt = ""
        self.moving = False
        self._navalny_menu_buttons = []
        # Движок запускается лениво внутри партии (и только на сложностях с
        # поиском); тесты подменяют его FakeEngine через `d._chess_engine = …`.
        self._chess_match = ChessMatch(
            self.app, engine=self._chess_engine, rng=self.rng,
            on_result=self._on_chess_result)
        try:
            self.app.sounds.play_synth("ui_click", volume=0.6)
        except Exception:
            pass

    def _close_chess(self) -> None:
        was_open = self.phase == "chess"
        self.phase = "walk"
        if self._chess_match is not None:
            self._chess_match.close()
        if was_open:
            # Реплика про итог партии всплывает облачком после закрытия доски.
            self._show_pending_navalniy_bark()

    def _update_chess(self, dt: float, inp) -> None:
        self._menu_time += dt
        match = self._chess_match
        if match is None:
            self._close_chess()
            return
        if inp.esc_pressed():
            self._close_chess()
            return
        match.update(dt, inp)
        if match.close_requested:
            self._close_chess()

    def _on_chess_result(self, outcome: str) -> None:
        """Навальный платит за итог партии: победа — по сложности, поражение — всегда одинаково."""
        match = self._chess_match
        amount = chess_reward_for(outcome, match.difficulty if match else None)
        if amount > 0:
            credit_red_coins(self._loadout_profile(), amount)
            self._refresh_coins()
            self.push_toast(f"Алексей Навальный платит за партию: +{amount} монет")
        self._queue_navalniy_bark("chess_win" if outcome == "win" else "chess_loss")
        if outcome == "win":
            # После мата — эдит на весь экран (без рамок; пропуск любой клавишей/кликом).
            from game.video_player import CHESS_EDIT_VIDEO_ID
            self.app.open_video(CHESS_EDIT_VIDEO_ID, mode="fullscreen")

    # ------------------------------------------------------------------ магазин и гардероб
    # Общая панель снаряжения: в магазине сверху витрина (3 случайных
    # предмета + реролл за 1500), ниже — слоты и инвентарь; в гардеробе та же
    # раскладка без витрины. Предметы перетаскиваются мышью между слотами
    # (перестановка/замена) и инвентарём (снять/надеть), состояние пишется
    # в профиль сразу (см. game/data/loadout.py).

    @staticmethod
    def _wardrobe_near(px: float, py: float) -> bool:
        """Игрок в пределах одного тайла от шкафчика (Чебышёв, с диагональю)."""
        for cx, cy in WARDROBE_CELLS:
            if max(abs(px - (cx + 0.5)), abs(py - (cy + 0.5))) <= WARDROBE_RANGE:
                return True
        return False

    def _near_wardrobe(self) -> bool:
        return self._wardrobe_near(self.px, self.py)

    def _loadout_profile(self):
        return getattr(self.app, "profile", None)

    def _save_loadout(self) -> None:
        prof = self._loadout_profile()
        if prof is not None and hasattr(prof, "save"):
            try:
                prof.save()
            except Exception:
                pass

    def _sync_coins_to_profile(self, *, save: bool = True) -> None:
        """Переписать кэш сцены `self.coins` в профиль (баланс — единый на игру)."""
        set_red_coin_balance(self._loadout_profile(), self.coins, save=save)

    def _refresh_coins(self) -> None:
        self.coins = red_coin_balance(self._loadout_profile())

    @staticmethod
    def _inp_mouse_pressed(inp, button: int = 1) -> bool:
        fn = getattr(inp, "mouse_pressed", None)
        return bool(fn(button)) if callable(fn) else False

    @staticmethod
    def _inp_mouse_released(inp, button: int = 1) -> bool:
        fn = getattr(inp, "mouse_released", None)
        return bool(fn(button)) if callable(fn) else False

    @staticmethod
    def _inp_mouse_pos(inp) -> tuple[int, int]:
        pos = getattr(inp, "mouse_pos", (0, 0)) or (0, 0)
        try:
            return int(pos[0]), int(pos[1])
        except (TypeError, IndexError, ValueError):
            return (0, 0)

    # --- геометрия панели (одна на магазин и гардероб) ---------------------
    def _loadout_panel(self, mode: str) -> pygame.Rect:
        # Обе панели рассчитаны на холст 1280×720 с запасом по краям: у магазина
        # сверху витрина, гардероб компактнее и отцентрирован по экрану.
        return (pygame.Rect(28, 8, 1224, 704) if mode == "shop"
                else pygame.Rect(48, 72, 1184, 576))

    def _loadout_metrics(self) -> dict:
        """Реальные метрики кеглей 9 / 18 / 27 для текущей гарнитуры.

        Pixeloid отдаёт 11 / 22 / 33 px, векторная Fira Code — 12 / 24 / 36 px.
        Вёрстка считается по этим числам, поэтому текст не вылезает из панелей
        ни в пиксельном, ни в векторном шрифте, и при этом размеры кеглей
        НЕ уменьшаются: 9 / 18 / 27 — родная сетка Pixeloid.
        """
        fm = self.app.fonts
        f_title = fm.current(PX_TITLE, bold=True)
        f_body = fm.current(PX_BODY)
        f_small = fm.current(PX_SMALL, bold=True)
        f_small_reg = fm.current(PX_SMALL)
        small_h = max(f_small.get_height(), f_small_reg.get_height())
        body_h = f_body.get_height()
        title_h = f_title.get_height()
        # Ячейки: ширина под самую длинную подпись (сначала жирный кегль 9,
        # затем обычный того же кегля) + воздух по краям.
        offer_items = [item_by_id(i) for i in OFFERABLE_ITEM_IDS]
        offer_items = [it for it in offer_items if it is not None]
        cap_bold = max(f_small.size(it["short"])[0] for it in offer_items)
        cap_reg = max(f_small_reg.size(it["short"])[0] for it in offer_items)
        slot = max(72, cap_bold + 14)
        cell = max(60, cap_reg + 10)
        return {"title_h": title_h, "body_h": body_h, "small_h": small_h,
                "slot": slot, "cell": cell,
                "label_h": body_h, "bar_h": body_h + 12,
                "card": self._offer_metrics()}

    def _offer_metrics(self) -> dict:
        """Внутренние смещения карточки витрины (шапка + 3 строки описания + кнопка).

        Подпись «УЛУЧШЕНИЕ» / «СПОСОБНОСТЬ» отодвинута от верхней рамки, а
        название карточки — от подписи: заголовки никогда не наезжают друг на
        друга и не закрываются шапкой меню.
        """
        fm = self.app.fonts
        small_h = fm.current(PX_SMALL, bold=True).get_height()
        body_h = fm.current(PX_BODY).get_height()
        m = {"pad": 12, "small_h": small_h, "body_h": body_h, "desc_lines": 3,
             "desc_lh": body_h + 1, "buy_h": body_h + 10}
        m["kind_y"] = m["pad"]
        m["name_y"] = m["kind_y"] + small_h + 4
        m["rar_y"] = m["name_y"] + body_h + 4
        m["div_y"] = m["rar_y"] + small_h + 6
        m["desc_y"] = m["div_y"] + 7
        m["buy_y"] = m["desc_y"] + m["desc_lines"] * m["desc_lh"] + 10
        m["h"] = m["buy_y"] + m["buy_h"] + 10
        return m

    def _loadout_layout(self, mode: str) -> dict:
        panel = self._loadout_panel(mode)
        pad = 26
        inner_x = panel.x + pad
        inner_w = panel.w - pad * 2
        right = panel.right - pad
        state = loadout_state(self._loadout_profile())
        met = self._loadout_metrics()
        slot, slot_gap = int(met["slot"]), 12
        label_h, cell = int(met["label_h"]), int(met["cell"])
        card_m = met["card"]
        card_h, bar_h = int(card_m["h"]), int(met["bar_h"])
        title_h, body_h = int(met["title_h"]), int(met["body_h"])
        lay: dict = {"panel": panel, "pad": pad, "offers": [], "buys": [],
                     "reroll": None, "ability_slots": [], "upgrade_slots": [],
                     "ult_slot": None, "inventory": [], "inventory_rect": None,
                     "ability_label_y": 0, "upgrade_label_y": 0,
                     "inventory_label_y": 0, "ability_key_y": 0,
                     "upgrade_key_y": 0, "hint_y": 0,
                     "metrics": met, "card_metrics": card_m,
                     "title_y": panel.y + 10,
                     "subtitle_y": panel.y + 10 + title_h + 4}
        lay["divider_y"] = lay["subtitle_y"] + body_h + 12
        # Полоса подсказок — всегда у нижней кромки панели, с равным отступом.
        hint_bar = pygame.Rect(inner_x, panel.bottom - pad - bar_h, inner_w, bar_h)
        lay["hint_bar"] = hint_bar
        lay["hint_y"] = hint_bar.centery

        # Блоки идут сверху вниз; свободную высоту раздаём равными промежутками,
        # поэтому меню заполняет панель и в магазине, и в гардеробе без дыр.
        # В магазине карточки чуть опущены от разделителя — шапка лавки не
        # «прилипает» к подписям «УЛУЧШЕНИЕ» / «СПОСОБНОСТЬ».
        top = lay["divider_y"] + (14 if mode == "shop" else 12)
        # Инвентарь: столько колонок, сколько влезает в панель. Обычно все
        # предметы умещаются в один ряд (в том числе полный набор из 23
        # предметов: 5 стартовых + «Подкоп» + 7 способностей + 10 улучшений).
        # Если предметов всё же больше — ячейки чуть ужимаются, чтобы блок не
        # вылез под полосу подсказок.
        inv = loadout_inventory(state)
        cell_gap = 6
        other_h = label_h + slot + label_h + slot + label_h
        if mode == "shop":
            other_h += card_h
        n_blocks = 7 if mode == "shop" else 6
        free_for_inv = (hint_bar.y - 10) - top - other_h - 6 * (n_blocks - 1)
        # Инвентарь листается колесом мыши: ячейки держат родную ширину
        # (подписи влезают), а по высоте влезает столько рядов, сколько есть.
        inv_w = cell
        cols = max(8, (inner_w + cell_gap) // (inv_w + cell_gap))
        min_row_h = 44
        vis_rows = 1 if free_for_inv < 2 * min_row_h + cell_gap else 2
        max_row_h = max(min_row_h, (free_for_inv - cell_gap * (vis_rows - 1)) // vis_rows)
        row_h = int(min(cell, max_row_h))
        inv_cell = row_h
        inv_rows = max(1, (len(inv) + cols - 1) // cols)
        max_scroll = max(0, inv_rows - vis_rows)
        self._inv_scroll = int(clamp(int(getattr(self, "_inv_scroll", 0)), 0, max_scroll))
        scr = self._inv_scroll
        inv_h = vis_rows * (row_h + cell_gap) - cell_gap
        lay["inventory_rows"] = (inv_rows, vis_rows, max_scroll)
        lay["inventory_cell_w"] = inv_w
        lay["inventory_cell"] = inv_cell
        blocks = ([("offers", card_h)] if mode == "shop" else []) + [
            ("ability_label", label_h), ("ability_slots", slot),
            ("upgrade_label", label_h), ("upgrade_slots", slot),
            ("inventory_label", label_h), ("inventory_cells", inv_h)]
        used = sum(h for _k, h in blocks)
        free = (hint_bar.y - 10) - top
        gap = int(clamp((free - used) // max(1, len(blocks)), 6, 24))
        pos: dict[str, int] = {}
        y = top
        for key, h in blocks:
            pos[key] = y
            y += h + gap

        if mode == "shop":
            y = pos["offers"]
            card_w = (inner_w - 32) // 3
            for i in range(SHOP_OFFER_COUNT):
                cx = inner_x + i * (card_w + 16)
                card = pygame.Rect(cx, y, card_w, card_h)
                lay["offers"].append(card)
                lay["buys"].append(pygame.Rect(cx + 12, card.y + card_m["buy_y"],
                                               card.w - 24, card_m["buy_h"]))
            rr_w, rr_h = 236, body_h + 14
            # Кнопка реролла — над разделителем шапки, не наезжая на монеты.
            lay["reroll"] = pygame.Rect(right - rr_w,
                                        max(lay["title_y"] + body_h + 10,
                                            lay["divider_y"] - 6 - rr_h),
                                        rr_w, rr_h)

        # Способности (+ отдельная ульта фембоя); клавиши — бейджи внутри ячеек.
        lay["ability_label_y"] = pos["ability_label"]
        sy = pos["ability_slots"]
        for i in range(ABILITY_SLOT_COUNT):
            lay["ability_slots"].append(
                pygame.Rect(inner_x + i * (slot + slot_gap), sy, slot, slot))
        ux = inner_x + ABILITY_SLOT_COUNT * (slot + slot_gap) + 16
        lay["ult_slot"] = pygame.Rect(ux, sy, slot, slot)
        lay["ability_key_y"] = sy + slot

        # Пассивные улучшения.
        lay["upgrade_label_y"] = pos["upgrade_label"]
        sy = pos["upgrade_slots"]
        for i in range(UPGRADE_SLOT_COUNT):
            lay["upgrade_slots"].append(
                pygame.Rect(inner_x + i * (slot + slot_gap), sy, slot, slot))
        lay["upgrade_key_y"] = sy + slot

        # Инвентарь (колонки и ряды посчитаны выше, до раздачи высоты блокам).
        lay["inventory_label_y"] = pos["inventory_label"]
        inv_x, inv_y = inner_x, pos["inventory_cells"]
        lay["inventory_rect"] = pygame.Rect(inv_x, inv_y,
                                            cols * (inv_w + cell_gap) - cell_gap,
                                            inv_h)
        for n, item_id in enumerate(inv):
            row = n // cols
            if row < scr or row >= scr + vis_rows:
                continue     # вне видимой части — подкрутить колесом
            cx = inv_x + (n % cols) * (inv_w + cell_gap)
            cy = inv_y + (row - scr) * (row_h + cell_gap)
            lay["inventory"].append((item_id, pygame.Rect(cx, cy, inv_w, row_h)))
        # Справа от слотов остаётся свободная колонка — отдаём её под крупную
        # карточку «О предмете» / сводку бонусов надетого снаряжения.
        dx = lay["ult_slot"].right + 28
        dw = right - dx
        dy0 = lay["ability_label_y"]
        lay["details"] = pygame.Rect(dx, dy0, max(200, dw),
                                     lay["upgrade_key_y"] - dy0)
        # Фильтров («Все» / «Способности» / «Улучшения») в магазине больше нет:
        # все три предмета витрины всегда видны целиком, без наездов на шапку.
        return lay

    # --- Улучшения магазина и гардероба: частицы и анимации ----------

    def _spawn_shop_particles(self, cx: int, cy: int, color, count: int = 18) -> None:
        """Спавн искр/блёсток в точке (cx, cy) — эффект покупки/реролла."""
        for _ in range(count):
            angle = random.random() * math.tau
            speed = 40 + random.random() * 120
            self._shop_particles.append({
                "x": float(cx), "y": float(cy),
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed - 30,
                "life": 0.5 + random.random() * 0.5,
                "max_life": 0.5 + random.random() * 0.5,
                "color": tuple(color),
                "size": 2 + random.random() * 3,
            })

    def _update_shop_particles(self, dt: float) -> None:
        for p in self._shop_particles:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += 180 * dt  # лёгкая гравитация
            p["life"] -= dt
        self._shop_particles = [p for p in self._shop_particles if p["life"] > 0]

    def _draw_shop_particles(self, surf: pygame.Surface) -> None:
        for p in self._shop_particles:
            alpha = max(0, min(255, int(255 * p["life"] / max(0.01, p["max_life"]))))
            r = max(1, int(p["size"] * (p["life"] / max(0.01, p["max_life"]))))
            c = p["color"]
            # Свечение: полупрозрачный большой круг + яркий маленький.
            glow = pygame.Surface((r * 4, r * 4), pygame.SRCALPHA)
            pygame.draw.circle(glow, (*c, alpha // 3), (r * 2, r * 2), r * 2)
            surf.blit(glow, (int(p["x"]) - r * 2, int(p["y"]) - r * 2))
            pygame.draw.circle(surf, (*c, alpha), (int(p["x"]), int(p["y"])), r)

    def _menu_anim_factor(self) -> float:
        """Фактор анимации открытия 0..1 (ease-out back)."""
        t = clamp(self._menu_anim_t / max(0.01, self._menu_anim_dur), 0, 1)
        # ease-out-back: лёгкий «отскок» в конце.
        c1 = 1.70158
        c3 = c1 + 1
        return 1 + c3 * ((t - 1) ** 3) + c1 * ((t - 1) ** 2)

    def _rarity_glow(self, rarity: str, t: float) -> tuple[int, int, int]:
        """Пульсирующий цвет свечения по редкости предмета."""
        base = RARITIES.get(rarity, RARITIES["common"])["color"]
        pulse = 0.5 + 0.5 * math.sin(t * 3.0)
        return tuple(int(c * (0.7 + 0.3 * pulse)) for c in base)

    def _stat_preview_lines(self, item: dict, state: dict) -> list[tuple[str, tuple]]:
        """Строки превью статов «что изменится» при надевании предмета.

        Возвращает список (текст, цвет) — зелёный для улучшений, красный
        для ухудшений, серый для нейтральных.
        """
        if item is None:
            return []
        # Считаем статы ДО и ПОСЛЕ гипотетического надевания.
        before = derive_loadout_stats(state)
        # Копия состояния для гипотетического надевания.
        after_state = {k: list(v) if isinstance(v, list) else v
                       for k, v in state.items()}
        kind = item["kind"]
        slots_key = "ability_slots" if kind == "ability" else "upgrade_slots"
        slots = after_state.get(slots_key, [])
        if not isinstance(slots, list):
            return []
        # Найти первый пустой слот (или заменить первый).
        target = None
        for i, s in enumerate(slots):
            if s is None:
                target = i
                break
        if target is None:
            target = 0
        old_id = slots[target]
        slots[target] = item["id"]
        after_state[slots_key] = slots
        after = derive_loadout_stats(after_state)
        # Сравниваем ключевые метрики.
        lines: list[tuple[str, tuple]] = []
        good = (120, 230, 140)
        bad = (230, 120, 120)
        neutral = (180, 180, 200)
        def _diff(key: str, label: str, fmt: str = "+.0f", mult: bool = False):
            a, b = after.get(key, 0), before.get(key, 0)
            if mult:
                if abs(a - b) < 0.001:
                    return
                delta = (a - 1) * 100 if a != 1 else 0
                lines.append((f"{label}: {delta:+.0f}%", good if delta > 0 else bad if delta < 0 else neutral))
            else:
                d = a - b
                if abs(d) < 0.01:
                    return
                lines.append((f"{label}: {d:+.0f}", good if d > 0 else bad if d < 0 else neutral))
        _diff("max_hp_bonus", "макс. HP")
        _diff("max_mana_bonus", "макс. мана")
        _diff("move_speed_mult", "скорость", mult=True)
        _diff("boss_dmg_mult", "урон", mult=True)
        _diff("drunk_dmg_mult", "урон трезв.", mult=True)
        _diff("damage_taken_mult", "вх. урон", mult=True)
        _diff("low_hp_dr", "защита <30% HP")
        _diff("mana_regen_mult", "реген маны", mult=True)
        _diff("mana_cost_mult", "стоимость", mult=True)
        _diff("regen_hp_per_sec", "HP/сек")
        _diff("shield_heal_per_sec", "щит HP/сек")
        _diff("mana_on_hit", "мана за удар")
        _diff("crit_chance", "шанс крита")
        if after.get("phoenix") and not before.get("phoenix"):
            lines.append(("+феникс (воскрешение)", good))
        if after.get("femboy_duration_bonus") != before.get("femboy_duration_bonus"):
            d = after["femboy_duration_bonus"] - before["femboy_duration_bonus"]
            lines.append((f"ульта: {d:+.0f}c", good if d > 0 else bad))
        return lines

    def _draw_confirm_dialog(self, surf, th) -> None:
        """Оверлей подтверждения дорогой покупки (>= SHOP_CONFIRM_THRESHOLD)."""
        if self._shop_confirm is None:
            return
        fm = self.app.fonts
        item = item_by_id(self._shop_confirm.get("item_id"))
        if item is None:
            self._shop_confirm = None
            return
        sw, sh = surf.get_size()
        # Полупрозрачная вуаль.
        veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 140))
        surf.blit(veil, (0, 0))
        # Панель подтверждения.
        pw, ph = 460, 220
        panel = pygame.Rect((sw - pw) // 2, (sh - ph) // 2, pw, ph)
        draw_round_panel(surf, panel, fill=(22, 26, 44), border=(255, 200, 110),
                         radius=16, width=3, shadow=True)
        rar = self._rarity_of(item)
        # Иконка + название.
        self._draw_item_icon(surf, item["icon"], (panel.x + 50, panel.y + 50), 48)
        _draw_fit_px(surf, fm, item["name"], pw - 130,
                     (panel.x + 88, panel.y + 24), PX_BODY, rar["color"], bold=True)
        _draw_fit_px(surf, fm, f"Цена: {item['price']} монет", pw - 130,
                     (panel.x + 88, panel.y + 52), PX_SMALL, COIN_RED, bold=True)
        _draw_fit_px(surf, fm, "Подтвердить покупку?", pw - 40,
                     (panel.x + 20, panel.y + 90), PX_BODY, th["text"])
        # Кнопки Да / Нет.
        bw, bh = 160, 44
        gap = 24
        yes_rect = pygame.Rect(panel.centerx - bw - gap // 2, panel.y + ph - bh - 20, bw, bh)
        no_rect = pygame.Rect(panel.centerx + gap // 2, panel.y + ph - bh - 20, bw, bh)
        mouse = self._inp_mouse_pos(getattr(self.app, "input", None))
        # Да.
        fill_yes = (60, 140, 80) if yes_rect.collidepoint(mouse) else (40, 100, 60)
        draw_round_panel(surf, yes_rect, fill=fill_yes, border=(120, 230, 140),
                         radius=10, width=2, shadow=False)
        draw_text(surf, fm.current(PX_BODY, bold=True), "Да, купить",
                  yes_rect.center, (220, 255, 220), anchor="center")
        # Нет.
        fill_no = (140, 60, 60) if no_rect.collidepoint(mouse) else (100, 40, 40)
        draw_round_panel(surf, no_rect, fill=fill_no, border=(230, 120, 120),
                         radius=10, width=2, shadow=False)
        draw_text(surf, fm.current(PX_BODY, bold=True), "Отмена",
                  no_rect.center, (255, 220, 220), anchor="center")
        self._shop_confirm["yes_rect"] = yes_rect
        self._shop_confirm["no_rect"] = no_rect

    def _update_shop(self, dt: float, inp) -> None:
        self._menu_time += dt
        self._menu_anim_t += dt
        self._update_shop_particles(dt)
        # Подтверждение дорогой покупки перехватывает весь ввод.
        if self._shop_confirm is not None:
            if inp.esc_pressed():
                self._shop_confirm = None
                return
            if self._inp_mouse_pressed(inp, 1):
                mouse = self._inp_mouse_pos(inp)
                yes = self._shop_confirm.get("yes_rect")
                no = self._shop_confirm.get("no_rect")
                if yes and yes.collidepoint(mouse):
                    idx = self._shop_confirm["index"]
                    item_id = self._shop_confirm["item_id"]
                    self._shop_confirm = None
                    self._do_buy_offer(idx, item_id)
                    return
                if no and no.collidepoint(mouse):
                    self._shop_confirm = None
                    return
                # Клик вне диалога — тоже отмена.
                self._shop_confirm = None
            return
        if inp.esc_pressed():
            if self._drag is not None:
                self._drag = None
                return
            self._close_shop()
            return
        self._update_loadout_input(inp, "shop")

    def _update_wardrobe(self, dt: float, inp) -> None:
        self._menu_time += dt
        self._menu_anim_t += dt
        self._update_shop_particles(dt)
        if inp.esc_pressed():
            if self._drag is not None:
                self._drag = None
                return
            self._close_wardrobe()
            return
        self._update_loadout_input(inp, "wardrobe")

    def _update_loadout_input(self, inp, mode: str) -> None:
        lay = self._loadout_layout(mode)
        mouse = self._inp_mouse_pos(inp)
        state = loadout_state(self._loadout_profile())
        # Подсказка по предмету под курсором (для строки описания внизу).
        self._loadout_hover = self._hover_item_id(mouse, lay, state)

        # Колесо мыши над инвентарём листает его (предметов стало больше,
        # чем влезает в один ряд).
        wheel = int(getattr(inp, "wheel_y", 0) or 0)
        if wheel and lay.get("inventory_rect") is not None \
                and lay["inventory_rect"].inflate(0, 120).collidepoint(mouse):
            _rows, _vis, _max = lay.get("inventory_rows", (1, 1, 0))
            if _max:
                self._inv_scroll = int(clamp(self._inv_scroll - wheel, 0, _max))
                return

        if mode == "shop":
            if self._inp_mouse_pressed(inp, 1):
                if lay["reroll"] is not None and lay["reroll"].collidepoint(mouse):
                    self._reroll_shop()
                    return
                for i, rect in enumerate(lay["buys"]):
                    if rect.collidepoint(mouse):
                        self._try_buy_offer(i)
                        return

        # Начало перетаскивания — нажатие по предмету в слоте или инвентаре.
        if self._drag is None and self._inp_mouse_pressed(inp, 1):
            hit = self._hit_loadout_item(mouse, lay, state)
            if hit is not None:
                kind, item_id, from_slot = hit
                self._drag = {"kind": kind, "item_id": item_id,
                              "from_slot": from_slot}
                try:
                    self.app.sounds.play_synth("ui_click", volume=0.5, cooldown=0.1)
                except Exception:
                    pass
            return

        # Конец перетаскивания — отпускание над целью.
        if self._drag is not None and self._inp_mouse_released(inp, 1):
            drag, self._drag = self._drag, None
            target = self._drop_target(mouse, lay, drag["kind"])
            changed = drop_item(state, drag["kind"], drag["item_id"],
                                drag["from_slot"], target)
            if changed:
                self._save_loadout()
                try:
                    self.app.sounds.play_synth("ui_click", volume=0.8, cooldown=0.05)
                except Exception:
                    pass

    def _hit_loadout_item(self, mouse, lay, state) -> tuple[str, str, int | None] | None:
        """Предмет под курсором: (kind, item_id, слот|None из инвентаря)."""
        for kind, key in (("ability", "ability_slots"), ("upgrade", "upgrade_slots")):
            slots = state.get(key) or []
            for idx, rect in enumerate(lay[key]):
                if rect.collidepoint(mouse) and idx < len(slots) and slots[idx]:
                    return kind, slots[idx], idx
        for item_id, rect in lay["inventory"]:
            if rect.collidepoint(mouse):
                it = item_by_id(item_id)
                return (it["kind"], item_id, None) if it else None
        return None

    def _drop_target(self, mouse, lay, kind: str):
        key = "ability_slots" if kind == "ability" else "upgrade_slots"
        for idx, rect in enumerate(lay[key]):
            if rect.collidepoint(mouse):
                return idx
        inv_rect = lay.get("inventory_rect")
        if inv_rect is not None and inv_rect.collidepoint(mouse):
            return "inventory"
        return None

    def _hover_item_id(self, mouse, lay, state) -> str | None:
        hit = self._hit_loadout_item(mouse, lay, state)
        if hit is not None:
            return hit[1]
        for rect, offer_id in zip(lay["offers"], state.get("shop_offers") or []):
            if offer_id and rect.collidepoint(mouse):
                return offer_id
        return None

    def _buy_offer(self, index: int) -> bool:
        """Купить предмет витрины напрямую (используется тестами и программно)."""
        state = loadout_state(self._loadout_profile())
        offers = state.get("shop_offers") or []
        if not (0 <= int(index) < len(offers)) or offers[index] is None:
            return False
        item = item_by_id(offers[index])
        if item is None:
            return False
        return self._do_buy_offer(int(index), item["id"])

    def _try_buy_offer(self, index: int) -> bool:
        """Попытка покупки из UI: для дорогих (>= SHOP_CONFIRM_THRESHOLD) — подтверждение."""
        state = loadout_state(self._loadout_profile())
        offers = state.get("shop_offers") or []
        if not (0 <= int(index) < len(offers)) or offers[index] is None:
            return False
        item = item_by_id(offers[index])
        if item is None:
            return False
        # Дорогие предметы — с подтверждением, чтобы не потратить случайно.
        if int(item["price"]) >= SHOP_CONFIRM_THRESHOLD:
            self._shop_confirm = {"item_id": item["id"], "index": int(index)}
            return False
        return self._do_buy_offer(int(index), item["id"])

    def _do_buy_offer(self, index: int, item_id: str) -> bool:
        """Собственно покупка + частицы и звук."""
        prof = self._loadout_profile()
        ok, msg = buy_shop_offer(prof, int(index))
        self._refresh_coins()
        if ok:
            self.push_toast(msg)
            item = item_by_id(item_id)
            if item is not None:
                self._queue_navalniy_bark(
                    "expensive_purchase" if int(item.get("price", 0)) >= SHOP_CONFIRM_THRESHOLD
                    else "purchase")
                try:
                    owned = set(loadout_state(prof).get("owned_abilities") or []) \
                        | set(loadout_state(prof).get("owned_upgrades") or [])
                except Exception:
                    owned = set()
                if all(it["id"] in owned for it in PURCHASABLE_ITEMS):
                    self._queue_navalniy_bark("all_bought")
            try:
                self.app.sounds.play_synth("ui_click", volume=0.8)
            except Exception:
                pass
            # Частицы в центре карточки витрины.
            try:
                lay = self._loadout_layout("shop")
                card = lay["offers"][int(index)]
                item = item_by_id(item_id)
                color = RARITIES.get(item["rarity"], RARITIES["common"])["color"] if item else (255, 200, 110)
                self._spawn_shop_particles(card.centerx, card.centery, color, count=24)
            except Exception:
                pass
        else:
            self.push_toast(msg)
            try:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            except Exception:
                pass
        return ok

    def _reroll_shop(self) -> bool:
        ok, msg = reroll_shop_offers(self._loadout_profile(), self.rng)
        self._refresh_coins()
        if ok:
            self.push_toast(f"Реролл витрины: −{SHOP_REROLL_COST} монет")
            self._queue_navalniy_bark("reroll")
            try:
                self.app.sounds.play_synth("ui_click", volume=0.8)
            except Exception:
                pass
            # Частицы на кнопке реролла.
            try:
                lay = self._loadout_layout("shop")
                rr = lay.get("reroll")
                if rr:
                    self._spawn_shop_particles(rr.centerx, rr.centery, (255, 200, 110), count=16)
            except Exception:
                pass
        else:
            self.push_toast(msg)
            try:
                self.app.sounds.play_synth("ui_error", volume=0.4, cooldown=0.2)
            except Exception:
                pass
        return ok

    def _close_shop(self) -> None:
        was_open = self.phase == "shop"
        self.phase = "walk"
        self._drag = None
        if was_open:
            self._queue_navalniy_bark("shop_close")
            # Реакция на действия в лавке всплывает сразу после закрытия панели.
            self._show_pending_navalniy_bark()
        # Закрытие витрины музыку НЕ переключает — ни в обычном Дне 3, ни в
        # магазине из главного меню. Раньше здесь звался `_stop_shop_music()`
        # и L03 стартовал прямо посреди магазина (а в следующем кадре подход
        # к Навальному включал магазинную обратно — музыка дёргалась туда-
        # сюда). Теперь L03 возвращается только когда игрок сам ВЫШЕЛ из
        # комнаты магазина за двери (логика в walk-update), а в shop_entry
        # не возвращается никогда.

    def _open_shop(self) -> None:
        if self.phase == "shop":
            return
        # Витрина сохраняется: роллится один раз и лежит в профиле, пока не
        # купят всё или не сделают платный реролл.
        state = loadout_state(self._loadout_profile())
        if not isinstance(state.get("shop_offers"), list):
            ensure_shop_offers(state, self.rng)
            self._save_loadout()
        self.phase = "shop"
        self._drag = None
        self._shop_confirm = None
        self._menu_anim_t = 0.0   # запускаем анимацию открытия
        self._shop_particles.clear()
        self._start_shop_music()

    def _open_wardrobe(self) -> None:
        if self.phase == "wardrobe":
            return
        self.phase = "wardrobe"
        self._drag = None
        self._menu_anim_t = 0.0   # запускаем анимацию открытия
        self._shop_particles.clear()
        self._queue_navalniy_bark("wardrobe")
        try:
            self.app.sounds.play_synth("ui_click", volume=0.7)
        except Exception:
            pass

    def _close_wardrobe(self) -> None:
        was_open = self.phase == "wardrobe"
        self.phase = "walk"
        self._drag = None
        if was_open:
            self._show_pending_navalniy_bark()

    # ------------------------------------------------------------------ цели
    def _complete_goal(self, key: str) -> None:
        if key in self.done_goals:
            return
        self.done_goals.add(key)
        try:
            idx = GOAL_ORDER.index(key)
            if idx == self.goal_index:
                self.goal_index += 1
        except ValueError:
            pass

    def _current_goal(self) -> str | None:
        for k in GOAL_ORDER:
            if k not in self.done_goals:
                return k
        return None

    def _complete_day(self) -> None:
        """День 3 завершён (димас вышел из подвала) — отмечаем пройденным.

        После подъёма по лестнице и fade экран гаснет в Главное меню (не на
        экран выбора дня): День 3 — финал сюжетной ветки.
        """
        if self._day_completed:
            return
        self._day_completed = True
        if self.shop_entry:
            # Прямой вход в магазин из главного меню: выход по лестнице ведёт
            # просто в главное меню. День 3 при этом НЕ помечаем пройденным —
            # магазин доступен и без прохождения дня 3, и это не должно его
            # автоматически засчитывать.
            self.on_done = None
            self.app.go_main_menu()
            return
        # Отмечаем День 3 пройденным в профиле (без смены сцены на выбор дня).
        if self.on_done is not None:
            cb = self.on_done
            self.on_done = None
            # on_done — story_day_completed(3), который ставит отметку и уходил на
            # экран выбора дня. Для финала Дня 3 вместо этого идём в главное меню.
            try:
                prog = self.app.profile.data.get("story")
                if not isinstance(prog, dict):
                    prog = {"day": 1, "done": [], "completed": []}
                    self.app.profile.data["story"] = prog
                prog.setdefault("completed", [])
                if 3 not in prog["completed"]:
                    prog["completed"].append(3)
                prog["day"] = max(int(prog.get("day", 1)), 4)
                self.app.profile.save()
            except Exception:
                cb(3)
        else:
            try:
                prog = self.app.profile.data.get("story")
                if not isinstance(prog, dict):
                    prog = {"day": 1, "done": [], "completed": []}
                    self.app.profile.data["story"] = prog
                prog.setdefault("completed", [])
                if 3 not in prog["completed"]:
                    prog["completed"].append(3)
                prog["day"] = max(int(prog.get("day", 1)), 4)
                self.app.profile.save()
            except Exception:
                self.app.story_day_completed(3)
        # Fade ведёт в главное меню.
        self.app.go_main_menu()

    # ------------------------------------------------------------------ зелья
    def _apply_potion(self, kind: str) -> None:
        """Подбор как в бою: всплывающая надпись над игроком (+HP, +мана,
        СКОРОСТЬ!...) и звук зелья; длинные пояснения — только боевые notice
        тосты про яд/радугу. Никаких плашек с названиями зелий сверху."""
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
    # Цвет основания под картой (фон тайла F_DARK=0 в непрозрачном листе):
    # виден только в просветах прозрачных иконок/объектов поверх пола.
    FLOOR_COLOR = (71, 45, 60)
    COIN_TILE = 237              # тайл «coins» (иконка) из tile_definitions.json

    @staticmethod
    def _is_floor_tile(_cx: int, _cy: int, idx: int) -> bool:
        """Пол всегда рисуется базовым слоем — механика слоёв на него не влияет."""
        return _tile_types().get(idx) == "floor"

    @staticmethod
    def _is_flat_tile(m: dict, cx: int, cy: int, idx: int) -> bool:
        """Иконки и декор без столкновений рисуются плоско, поверх пола.

        Y-сортировка («игрок перед предметом — предмет уходит под него, игрок за
        предметом — предмет сверху») нужна только объектам со столкновениями:
        стенам, мебели, дверям и замершим жителям. Пол, иконки и свободный декор
        в ней не участвуют.
        """
        if idx < 0:
            return True
        return not cell_blocked(m, cx, cy, visible_only=True)

    def _draw_world(self, surf: pygame.Surface, th: dict) -> None:
        """Отрисовать мир в увеличенном вьюпорте, затем вернуть его на экран.

        При camera_zoom=0.5 источник вьюпорта в два раза больше экрана. Так зум
        остаётся отдельным от интерфейса, а HUD, диалоги и магазин рисуются
        обычного размера. Масштабирование — только пиксельное (NEAREST):
        сглаживание размывало спрайт димаса ботяры.
        """
        tp = self._tp()
        scaled = _scaled_tiles(self._scaled_cache, self.tiles, tp)
        m = self.map
        vw, vh = self._view_size()
        world_size = (max(1, math.ceil(vw)), max(1, math.ceil(vh)))
        world = pygame.Surface(world_size)
        view = pygame.Rect((0, 0), world_size)
        ox = -self.cam_x
        oy = -self.cam_y
        w, h = m["width"], m["height"]
        world.fill((8, 10, 18))
        world.fill(self.FLOOR_COLOR, pygame.Rect(int(ox), int(oy),
                                                int(w * tp) + 2, int(h * tp) + 2))

        # 1) Плоский слой: пол. 2) Иконки и декор БЕЗ столкновений — они тоже
        # плоские (игрок всегда сверху). 3) Y-сортировка остаётся только для
        # клеток со столкновениями (стены, мебель, двери) и solid-спрайтов.
        for L in m["layers"]:
            if L["visible"] and not L["above"]:
                _blit_tiles(world, L["tiles"], scaled, tp, ox, oy, view, w, h,
                            orient=L.get("tile_orient"), predicate=self._is_floor_tile)

        drawables: list[tuple[float, str, object]] = []
        c0 = max(0, int((view.left - ox) // tp))
        c1 = min(w, int((view.right - ox) // tp) + 1)
        r0 = max(0, int((view.top - oy) // tp))
        r1 = min(h, int((view.bottom - oy) // tp) + 1)
        # Отсечение дальнего: объекты рисуются, только если попали в кадр
        # (с запасом на спрайты у края). В shop_entry магазин отделён от Дня 3:
        # всё вне зоны магазина не рисуется вовсе — игрок там не бывает и
        # видеть этого не может даже через зум Shift. Окружение (тайлы вьюпорта)
        # при этом сохраняется как обычно.
        _bounds = self._shop_bounds if self.shop_entry else None

        def _draw_this(x: float, y: float) -> bool:
            if not (c0 - 3 <= x <= c1 + 3 and r0 - 3 <= y <= r1 + 3):
                return False
            if _bounds is not None and not (
                    _bounds[0] - 1 <= x <= _bounds[2] + 1
                    and _bounds[1] - 1 <= y <= _bounds[3] + 1):
                return False
            return True

        for L in m["layers"]:
            if not L["visible"] or L["above"]:
                continue
            # Плоские иконки/декор (без коллизии) — сразу, без Y-сортировки.
            for cy in range(r0, r1):
                for cx in range(c0, c1):
                    idx = L["tiles"][cy][cx]
                    if 0 <= idx < len(scaled) and not self._is_floor_tile(cx, cy, idx) \
                            and self._is_flat_tile(m, cx, cy, idx):
                        _draw_tile(world, scaled, tp, ox, oy, cx, cy, idx, L.get("tile_orient"))
            # Спрайты без столкновений — такой же плоский слой.
            for sp in L.get("sprites") or []:
                if not sp.get("solid") and _draw_this(sp["x"], sp["y"]):
                    _draw_sprite(world, self.tiles, sp, tp, ox, oy)
            for cy in range(r0, r1):
                for cx in range(c0, c1):
                    if (cx, cy) in self._open_door_cells:
                        continue
                    idx = L["tiles"][cy][cx]
                    if 0 <= idx < len(scaled) and not self._is_floor_tile(cx, cy, idx) \
                            and not self._is_flat_tile(m, cx, cy, idx):
                        drawables.append((float(cy + 1), "tile", (L, cx, cy, idx)))
            for sp in L.get("sprites") or []:
                if sp.get("solid") and _draw_this(sp["x"], sp["y"]):
                    drawables.append((float(sp["y"] + sp["scale"] / 2.0), "sprite", sp))

        # Зелий Дня 3 в отделённом магазине нет (ни отрисовки, ни подбора выше).
        if not self.shop_entry:
            for i, p in enumerate(m["potions"]):
                if i not in self.picked_potions and _draw_this(p["x"], p["y"]):
                    drawables.append((p["y"] + 0.5, "potion", p))
        for i, c in enumerate(m.get("coins") or []):
            if i not in self.picked_coins and _draw_this(c["x"], c["y"]):
                drawables.append((c["y"] + 0.5, "coin", c))
        if self.navalniy_visible:
            nav_pos = self._navalniy_pos()
            for n in m.get("navalniy") or []:
                # В катсцене встречи метка карты — дом Навального; рисуем и
                # сортируем по текущей катсценной позиции, если он не у лавки.
                nx, ny = nav_pos if nav_pos is not None else (n["x"] + 0.5, n["y"] + 0.5)
                if _draw_this(nx, ny):
                    drawables.append((ny + 0.5, "navalniy", n))
        # Ноги игрока находятся у нижней границы его клетки. При анимации
        # подъёма по лестнице игрок рисуется ПОВЕРХ неё: обычный Y-ключ
        # (py + 0.5) меньше ключа клетки лестницы в стене (cy + 1), из-за чего
        # тайл лестницы перекрывал тело Димаса и видна была только голова.
        player_y = float("inf") if self.phase == "climb" else self.py + 0.5
        drawables.append((player_y, "player", None))
        drawables.sort(key=lambda item: item[0])

        for _y, kind, payload in drawables:
            if kind == "tile":
                L, cx, cy, idx = payload
                _draw_tile(world, scaled, tp, ox, oy, cx, cy, idx, L.get("tile_orient"))
            elif kind == "sprite":
                _draw_sprite(world, self.tiles, payload, tp, ox, oy)
            elif kind == "potion":
                p = payload
                self._draw_potion(world, p["kind"], ox + p["x"] * tp + tp / 2,
                                  oy + p["y"] * tp + tp / 2, tp)
            elif kind == "coin":
                c = payload
                self._draw_coin(world, ox + c["x"] * tp + tp / 2,
                                oy + c["y"] * tp + tp / 2, tp)
            elif kind == "navalniy":
                self._draw_nav_real(world, payload, ox, oy, tp)
            elif kind == "player":
                draw_player(world, self.app, ox + self.px * tp, oy + self.py * tp, tp,
                            facing=self.facing, moving=self.moving, t=self.anim_t,
                            blood_ratio=self._blood_ratio())

        # Слои с above=True по-прежнему рисуются поверх мира.
        for L in m["layers"]:
            if L["visible"] and L["above"]:
                _draw_layer(world, L, self.tiles, scaled, tp, ox, oy, view, w, h,
                            skip=self._open_door_cells)
        self._draw_floaters(world, ox, oy, tp)
        if self.prompt and not self.dialog_ctrl.active:
            self._draw_prompt(world, th)
        if world.get_size() != surf.get_size():
            world = pygame.transform.scale(world, surf.get_size())
        surf.blit(world, (0, 0))

    def draw(self, surf: pygame.Surface) -> None:
        th = current_theme(self.app.settings)
        ending = self.phase in ("climb", "black")
        self._draw_world(surf, th)
        # При прямом входе в магазин из главного меню плашки здоровья и
        # «ЗАДАНИЙ» нет (весь `_draw_hud`), а счётчик монет — есть: тот же
        # интерфейс из оригинального Дня 3 теперь и в сцене магазина.
        if not ending:
            if not self.shop_entry:
                self._draw_hud(surf, th)
            # В магазине/гардеробе/меню Навального/шахматах баланс уже нарисован
            # в самой панели — отдельный счётчик из-под неё только торчал бы углом.
            if self.phase not in ("shop", "wardrobe", "navalny_menu", "chess"):
                self._draw_coin_counter(surf, th)
        if self.phase == "navalny_menu":
            self._draw_navalny_menu(surf, th)
        if self.phase == "chess" and self._chess_match is not None:
            self._chess_match.draw(surf)
        if self.phase == "shop":
            self._draw_shop(surf, th)
        if self.phase == "wardrobe":
            self._draw_wardrobe(surf, th)
        if self.dialog_ctrl.active:
            self.dialog_ctrl.draw(surf)
        # Облачко Навального — поверх мира, но под тостами/фейдом (как в бою).
        self._draw_navalniy_bubble(surf)
        if not ending:
            self._draw_toasts(surf, th)
        # Финальное затемнение: подъём по лестнице → чёрный экран → следующий день.
        alpha = self._fade_alpha()
        if alpha > 0:
            fade = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            fade.fill((0, 0, 0, min(255, alpha)))
            surf.blit(fade, (0, 0))
        if self.paused:
            self._draw_pause(surf)

    # ------------------------------------------------------------------ объекты
    @staticmethod
    def _ground_ellipse(surf, sx, sy, rx, ry, col, border=None, bw=2):
        """Тень под предметом на земле (как в battle.draw_ground_ellipse)."""
        r = pygame.Rect(int(sx - rx), int(sy - ry), int(rx * 2), int(ry * 2))
        pygame.draw.ellipse(surf, col, r)
        if border is not None and bw > 0:
            pygame.draw.ellipse(surf, border, r, bw)

    def _draw_potion(self, surf, kind: str, cx: float, cy: float, tp: int) -> None:
        a = self.app.assets
        bob = math.sin(self.time * 4.0 + cx * 0.05 + cy * 0.05) * (tp * 0.06)
        # тень ровно под дном бутылки, бутылка «пружинит» над ней
        self._ground_ellipse(surf, cx, cy + tp * 0.18, tp * 0.24, tp * 0.10, (40, 34, 46))
        surf_map = {
            "heart": a.health_potion_surf,
            "potion": a.potion_surf,
            "rainbow": a.rainbow_potion_surf,
            "poison": a.poison_potion_surf,
            "speed": a.speed_potion_surf,
            "vlad": a.vlad_potion_surf,
            "teleport": a.teleport_potion_surf,
        }
        im = surf_map.get(kind) or a.potion_surf
        if im is not None:
            target_h = max(16, int(tp * 0.55))
            sc = target_h / max(1, im.get_height())
            im2 = pygame.transform.smoothscale(im, (max(1, int(im.get_width() * sc)), target_h))
            surf.blit(im2, im2.get_rect(midbottom=(int(cx), int(cy + tp * 0.18 - bob))))
        else:
            pygame.draw.circle(surf, (235, 80, 96), (int(cx), int(cy - bob)), max(4, tp // 6))

    def _red_coin_icon(self) -> pygame.Surface | None:
        """Иконка монеты №237, полностью перекрашенная в COIN_RED (#e6482e).

        ОБЯЗАТЕЛЬНЫЙ красный цвет монеток (см. COIN_RED в core/config.py):
        золотая иконка перекрашивается с сохранением теней, кэш — на сцене.
        """
        if self._coin_icon_red is None:
            icon = self.tile_icons[self.COIN_TILE] \
                if 0 <= self.COIN_TILE < len(self.tile_icons) else None
            self._coin_icon_red = colorize_surface(icon, COIN_RED) \
                if icon is not None else False  # type: ignore[assignment]
        return self._coin_icon_red or None

    def _draw_coin(self, surf, cx: float, cy: float, tp: int) -> None:
        """Монета на земле — красная иконка тайла №237 (coins) с тенью и пружинкой."""
        bob = math.sin(self.time * 5.0 + cx * 0.07) * (tp * 0.05)
        r = max(4, int(tp * 0.16))
        self._ground_ellipse(surf, cx, cy + r * 0.75, r * 0.95, r * 0.42, (40, 34, 46))
        icon = self._red_coin_icon()
        if icon is not None:
            size = max(12, int(tp * 0.52))
            # Nearest-neighbor: монета остаётся пиксельной, без «мыльного» сглаживания.
            im = pygame.transform.scale(icon, (size, size))
            surf.blit(im, im.get_rect(center=(int(cx), int(cy - bob))))
        else:
            # Запасной вариант без иконки — тоже обязательно красный (#e6482e).
            pygame.draw.circle(surf, COIN_RED, (int(cx), int(cy - bob)), r)

    def _draw_floaters(self, surf, ox: float, oy: float, tp: int) -> None:
        """Всплывающие надписи подборов над игроком (как damage_text в бою)."""
        if not self.floaters:
            return
        font = self.app.fonts.current(15, bold=True)
        for text, color, wx, wy, ttl in self.floaters:
            sx = int(ox + wx * tp)
            sy = int(oy + wy * tp)
            draw_text(surf, font, text, (sx, sy), color, anchor="midbottom",
                      outline=2, outline_color=(12, 14, 24))

    def _draw_nav_real(self, surf, n: dict, ox: float, oy: float, tp: int) -> None:
        # Во время диалога спрайт Навального меняется в такт реплике и совпадает
        # с портретом в диалоге: настроение реплики -> фото (NAVALNIY_MOOD_ASSET).
        asset_key = n.get("asset")
        line = self.dialog_ctrl.current_line
        if line is not None and line.get("who") == NAVALNIY_NAME:
            asset_key = NAVALNIY_MOOD_ASSET.get(line.get("mood", "default"), asset_key)
        img = self.navalniy_sprites.get(asset_key) or self.navalniy_sprites.get(n.get("asset"))
        # Позиция — катсценная, если Навальный идёт к игроку/возвращается;
        # иначе центр метки карты (как раньше: низ у нижней границы клетки).
        pos = self._nav_pos if self._nav_pos is not None else (n["x"] + 0.5, n["y"] + 0.5)
        cx = ox + pos[0] * tp
        by = oy + pos[1] * tp + tp / 2      # низ — у нижней границы клетки
        if self.phase in ("nav_walk", "meet_lead"):
            by -= abs(math.sin(self.time * 9.0)) * tp * 0.06   # лёгкий шаг в ходьбе
        if img is None:
            return
        nh = int(tp * 1.15)
        nw = int(nh * img.get_width() / max(1, img.get_height()))
        im = pygame.transform.smoothscale(img, (max(tp // 2, nw), nh))
        surf.blit(im, im.get_rect(midbottom=(int(cx), int(by))))

    # ------------------------------------------------------------------ подсказки
    def _prompt_panel(self, surf, sx, sy, text, accent=(255, 232, 96)) -> None:
        """Плавающая плашка-подсказка над объектом (как в Дне 2)."""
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

    def _draw_toasts(self, surf, th) -> None:
        f = self.app.fonts.current(13)
        base = 150 if self.dialog_ctrl.active else 0
        for i, (msg, _tt) in enumerate(self.toasts[-3:]):
            rr = pygame.Rect(CANVAS_W // 2 - 380, 120 + i * 30 + base // 2, 760, 26)
            draw_round_panel(surf, rr, th["panel"], th["accent2"], 8, 1)
            draw_text(surf, f, _fit(f, msg, rr.w - 16), rr.center, th["text"], anchor="center")

    def _draw_hud(self, surf, th) -> None:
        """Плашка игрока — в точности боевой HUD игры, левый нижний угол:
        Rect(14, sh-156, 304, 142), имя + HP + Мана. Никакой локации,
        никаких счётчиков монет/зелий — монеты живут справа внизу."""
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
        self._draw_goals(surf, th)

    def _draw_coin_counter(self, surf, th) -> None:
        """Монеты — правый нижний угол: плашка с иконкой тайла №237 (coins)."""
        fm = self.app.fonts
        font = fm.current(19, bold=True)
        label = str(int(self.coins))
        icon_h = 40
        tw = font.size(label)[0]
        w = 12 + icon_h + 10 + tw + 14
        h = 52
        sw, sh = surf.get_size()
        panel = pygame.Rect(sw - w - 14, sh - h - 14, w, h)
        # Всё монетное в счётчике — обязательно COIN_RED (#e6482e): рамка,
        # иконка, запасной круг и цифра. Никакого золотого #f4b41b.
        draw_round_panel(surf, panel, fill=(22, 30, 40), border=COIN_RED, radius=12, width=2, shadow=True)
        icon = self._red_coin_icon()
        ix = panel.x + 12 + icon_h // 2
        if icon is not None:
            im = pygame.transform.scale(icon, (icon_h, icon_h))
            surf.blit(im, im.get_rect(center=(ix, panel.centery)))
        else:
            pygame.draw.circle(surf, COIN_RED, (ix, panel.centery), 12)
        draw_text(surf, font, label, (panel.x + 12 + icon_h + 10, panel.centery),
                  COIN_RED, anchor="midleft")

    def _draw_goals(self, surf: pygame.Surface, th: dict) -> None:
        fm = self.app.fonts
        keys = GOAL_ORDER
        current = self._current_goal()
        panel = pygame.Rect(QUEST_PANEL)
        draw_round_panel(surf, panel, fill=th["panel"], border=th["accent2"], radius=16,
                         width=3, shadow=True)
        pad = 22
        draw_text(surf, fm.current(21, bold=True), "ЗАДАНИЯ", (panel.x + pad, panel.y + 14), th["accent2"])
        pygame.draw.line(surf, th["accent2"], (panel.x + pad, panel.y + 50),
                         (panel.right - pad, panel.y + 50), 2)
        if current is not None:
            idx = keys.index(current)
            title, desc = DAY3_GOALS[idx]
            draw_text(surf, fm.current(21, bold=True), f"▶ {title}", (panel.x + pad, panel.y + 64),
                      (255, 232, 96))
            # Описание цели переносится по словам (раньше обрезалось до «…подв»).
            draw_text_lines(surf, fm.current(15), desc, (panel.x + pad, panel.y + 102),
                            panel.w - pad * 2, color=th["muted"], line_height=20, max_lines=4)
        else:
            draw_text(surf, fm.current(19, bold=True), "Все дела сделаны ✓", (panel.x + pad, panel.y + 76),
                      (120, 220, 140))

    # --- иконки предметов (тайлы kenney из tile_definitions.json) ----------
    def _item_icon(self, tile_id: int, size: int = 48) -> pygame.Surface | None:
        key = (int(tile_id), int(size))
        if key in self._item_icon_cache:
            return self._item_icon_cache[key]
        surf = None
        icons = getattr(self, "tile_icons", None) or []
        if 0 <= int(tile_id) < len(icons):
            base = icons[int(tile_id)]
            try:
                surf = (base if base.get_size() == (size, size)
                        else pygame.transform.scale(base, (size, size)))
            except (pygame.error, ValueError):
                surf = None
        self._item_icon_cache[key] = surf
        return surf

    def _draw_item_icon(self, surf, tile_id: int, center, size: int = 48) -> None:
        im = self._item_icon(tile_id, size)
        if im is not None:
            surf.blit(im, im.get_rect(center=(int(center[0]), int(center[1]))))
        else:
            pygame.draw.circle(surf, (200, 200, 200),
                               (int(center[0]), int(center[1])), size // 2)

    @staticmethod
    def _rarity_of(item: dict) -> dict:
        return RARITIES.get(item.get("rarity", "common"), RARITIES["common"])

    def _slot_key_label(self, action: str) -> str:
        """Подпись клавиши слота по текущему бинду из настроек."""
        try:
            from game.core.input_state import InputState
            blist = (self.app.settings.bindings or {}).get(action) or []
            for b in blist:
                lbl = InputState.describe_binding(b, compact=True)
                if lbl:
                    return lbl
        except Exception:
            pass
        return {"dash": "Space", "slash": "ПКМ", "parry": "R",
                "shield": "Q", "blink": "E", "ult": "F"}.get(action, action)

    def _draw_shop(self, surf: pygame.Surface, th: dict) -> None:
        self._draw_loadout(surf, th, "shop")

    def _draw_wardrobe(self, surf: pygame.Surface, th: dict) -> None:
        self._draw_loadout(surf, th, "wardrobe")

    def _draw_section_label(self, surf, fm, y: int, label: str, hint: str,
                            th: dict, x: int, width: int) -> None:
        """Заголовок раздела 18 px + подсказка 9 px справа + декоративная линия."""
        f_lbl = fm.current(PX_BODY, bold=True)
        lbl_w = f_lbl.size(label)[0]
        draw_text(surf, f_lbl, label, (x, y), th["text"])
        avail = width - lbl_w - 24
        if avail >= 72:
            f_hint = fm.current(PX_SMALL, bold=True)
            hint_text = _fit(f_hint, hint, avail)
            hint_w = f_hint.size(hint_text)[0]
            draw_text(surf, f_hint, hint_text,
                      (x + width, y + 6), th["muted"], anchor="topright")
        else:
            hint_w = 0
        # Декоративная линия от конца заголовка до начала подсказки.
        line_x0 = x + lbl_w + 12
        line_x1 = x + width - hint_w - 12
        if line_x1 > line_x0 + 16:
            mid_y = y + f_lbl.get_height() // 2
            # Тонкая градиентная линия (рисуется двумя сегментами — ярче слева).
            pygame.draw.line(surf, (80, 76, 100), (line_x0, mid_y),
                             ((line_x0 + line_x1) // 2, mid_y), 1)
            pygame.draw.line(surf, (50, 48, 68), ((line_x0 + line_x1) // 2, mid_y),
                             (line_x1, mid_y), 1)

    def _draw_loadout(self, surf: pygame.Surface, th: dict, mode: str) -> None:
        fm = self.app.fonts
        lay = self._loadout_layout(mode)
        panel, pad = lay["panel"], lay["pad"]
        inner_x = panel.x + pad
        inner_w = panel.w - pad * 2
        state = loadout_state(self._loadout_profile())
        # Анимация открытия: slide-up + scale + fade.
        anim = self._menu_anim_factor()
        if anim < 1.0:
            # Полупрозрачная вуаль рисуется с учётом прогресса.
            veil_alpha = int(176 * clamp(anim, 0, 1))
            veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            veil.fill((12, 14, 28, veil_alpha))
            surf.blit(veil, (0, 0))
            # Сдвигаем панель вниз и чуть уменьшаем.
            slide_y = int(24 * (1 - clamp(anim, 0, 1)))
            scale = 0.92 + 0.08 * clamp(anim, 0, 1)
            pw, ph = int(panel.w * scale), int(panel.h * scale)
            draw_panel = pygame.Rect(
                panel.centerx - pw // 2, panel.centery - ph // 2 + slide_y, pw, ph)
        else:
            draw_panel = panel
        # Основная панель с золотой рамкой + лёгкое внутреннее свечение.
        draw_round_panel(surf, draw_panel, fill=th["panel"], border=(255, 200, 110),
                         radius=16, width=3, shadow=True)
        # Декоративная внутренняя линия (тонкая) — двойная рамка.
        inner_border = draw_panel.inflate(-12, -12)
        try:
            pygame.draw.rect(surf, (50, 48, 70), inner_border, 1, border_radius=12)
        except Exception:
            pass
        if mode == "shop":
            title = NAVALNIY_NAME
            subtitle = "«Привет, брат. Способности и улучшения. Реролл — дело техники.»"
        else:
            title = "Гардероб"
            subtitle = "Шкафчики у лестницы: перетаскивай способности и улучшения по слотам."
        # Шапка: заголовок слева, монеты справа, подзаголовок и реролл под ними.
        # Ширина заголовка ограничена левой половиной шапки, чтобы он никогда
        # не дотянулся до «Монет: …» (между ними минимум 24 px воздуха).
        coins_w = fm.current(PX_BODY, bold=True).size(
            f"Монет: {format_num(self.coins)}")[0]
        _draw_fit_px(surf, fm, title,
                     inner_w - coins_w - 48, (inner_x, lay["title_y"]),
                     PX_TITLE, (150, 230, 170), bold=True)
        _draw_fit_px(surf, fm, subtitle, inner_w, (inner_x, lay["subtitle_y"]),
                     PX_BODY, th["muted"])
        # Монетные надписи — обязательно COIN_RED (#e6482e).
        _draw_fit_px(surf, fm, f"Монет: {format_num(self.coins)}",
                     inner_w // 2, (panel.right - pad, lay["title_y"] + 2),
                     PX_BODY, COIN_RED, bold=True, anchor="topright")
        pygame.draw.line(surf, th["border"], (inner_x, lay["divider_y"]),
                         (panel.right - pad, lay["divider_y"]), 2)

        if mode == "shop":
            self._draw_shop_offers(surf, th, lay, state)
        y = lay["ability_label_y"]

        # --- Слоты способностей (+ фиксированная ульта фембоя) ---
        self._draw_section_label(surf, fm, y, "Способности",
                                 "перетащи любую на другую клавишу",
                                 th, inner_x, inner_w)
        for idx, rect in enumerate(lay["ability_slots"]):
            item_id = (state.get("ability_slots") or [None] * ABILITY_SLOT_COUNT)[idx] \
                if idx < len(state.get("ability_slots") or []) else None
            self._draw_loadout_cell(surf, th, rect, item_by_id(item_id),
                                    dim_dragged=True,
                                    badge=self._slot_key_label(ABILITY_SLOT_ACTIONS[idx]))
        ult_rect = lay["ult_slot"]
        draw_round_panel(surf, ult_rect, fill=(52, 32, 52), border=(255, 150, 220),
                         radius=10, width=2, shadow=False)
        small_h = fm.current(PX_SMALL, bold=True).get_height()
        ult_icon = int(clamp(ult_rect.h - small_h - 14, 24, 40))
        self._draw_item_icon(surf, FEMBOY_ULT_TILE,
                             (ult_rect.centerx, ult_rect.y + (ult_rect.h - small_h) // 2 - 2),
                             ult_icon)
        _draw_fit_px(surf, fm, "ФЕМБОЙ", ult_rect.w - 12,
                     (ult_rect.centerx, ult_rect.bottom - 4), PX_SMALL,
                     (255, 190, 235), bold=True, anchor="midbottom")
        _draw_fit_px(surf, fm, self._slot_key_label("ult"),
                     ult_rect.w // 2 - 10, (ult_rect.x + 6, ult_rect.y + 4),
                     PX_SMALL, (255, 170, 225), bold=True)

        # --- Слоты улучшений (5 пассивных) ---
        self._draw_section_label(surf, fm, lay["upgrade_label_y"], "Улучшения",
                                 "5 пассивных слотов", th, inner_x, inner_w)
        for idx, rect in enumerate(lay["upgrade_slots"]):
            item_id = (state.get("upgrade_slots") or [None] * UPGRADE_SLOT_COUNT)[idx] \
                if idx < len(state.get("upgrade_slots") or []) else None
            self._draw_loadout_cell(surf, th, rect, item_by_id(item_id),
                                    dim_dragged=True, badge=f"[{idx + 1}]")

        # --- Инвентарь (купленное, но не надетое) ---
        self._draw_section_label(surf, fm, lay["inventory_label_y"], "Инвентарь",
                                 "отсюда тяни в слоты", th, inner_x, inner_w)
        if not lay["inventory"]:
            _draw_fit_px(surf, fm, "Пусто: купи что-нибудь в магазине у Навального.",
                         inner_w, (inner_x, lay["inventory_label_y"] + 28),
                         PX_BODY, th["muted"])
        for item_id, rect in lay["inventory"]:
            self._draw_loadout_cell(surf, th, rect, item_by_id(item_id), dim_dragged=True)

        # --- Правая колонка: описание предмета под курсором или сводка статов ---
        desc_item = None
        if self._drag is not None:
            desc_item = item_by_id(self._drag["item_id"])
        elif getattr(self, "_loadout_hover", None):
            desc_item = item_by_id(self._loadout_hover)
        self._draw_loadout_details(surf, th, lay, state, desc_item)

        # --- Нижняя строка подсказок: читаемый 18 px, приклеена к низу панели ---
        hint = ("Клик по карточке — купить · тяни предметы между слотами и инвентарём · Esc — закрыть"
                if mode == "shop" else
                "Тяни предметы между слотами и инвентарём · Esc — закрыть гардероб")
        bar = lay["hint_bar"]
        draw_round_panel(surf, bar, fill=(18, 22, 36), border=th["border"],
                         radius=10, width=1, shadow=False)
        _draw_fit_px(surf, fm, hint, bar.w - 24, bar.center,
                     PX_BODY, th["muted"], anchor="center")

        # --- Перетаскиваемый предмет за курсором (поверх всего) ---
        if self._drag is not None:
            mouse = self._inp_mouse_pos(getattr(self.app, "input", None))
            drag_item = item_by_id(self._drag["item_id"])
            if drag_item is not None:
                # Тень под предметом.
                shadow = pygame.Surface((60, 20), pygame.SRCALPHA)
                pygame.draw.ellipse(shadow, (0, 0, 0, 80), shadow.get_rect())
                surf.blit(shadow, (mouse[0] - 30, mouse[1] + 22))
                im = self._item_icon(drag_item["icon"], 52)
                if im is not None:
                    ghost = im.copy()
                    try:
                        ghost.set_alpha(210)
                    except Exception:
                        pass
                    # Лёгкое «парение» — синусоидальное смещение по Y.
                    bob = math.sin(self._menu_time * 6.0) * 3
                    surf.blit(ghost, ghost.get_rect(center=(mouse[0], int(mouse[1] + bob))))
                    # Свечение редкости вокруг предмета.
                    rar = self._rarity_of(drag_item)
                    glow_c = self._rarity_glow(drag_item.get("rarity", "common"), self._menu_time)
                    glow_surf = pygame.Surface((72, 72), pygame.SRCALPHA)
                    pygame.draw.circle(glow_surf, (*glow_c, 60), (36, 36), 36)
                    surf.blit(glow_surf, (mouse[0] - 36, int(mouse[1] + bob) - 36))

        # --- Частицы покупки/реролла (поверх всего, кроме диалога) ---
        self._draw_shop_particles(surf)

        # --- Диалог подтверждения покупки (самый верхний слой) ---
        self._draw_confirm_dialog(surf, th)

    def _draw_loadout_details(self, surf, th, lay, state, desc_item) -> None:
        """Правая карточка: полное описание предмета под курсором или бонусы надетого."""
        fm = self.app.fonts
        box = lay.get("details")
        if box is None:
            return
        draw_round_panel(surf, box, fill=(18, 22, 36), border=th["border"],
                         radius=12, width=2, shadow=False)
        f_cap = fm.current(PX_SMALL, bold=True)
        f_body = fm.current(PX_BODY)
        f_head = fm.current(PX_BODY, bold=True)
        f_title = fm.current(PX_TITLE, bold=True)
        small_h = f_cap.get_height()
        body_h = f_body.get_height()
        title_h = f_title.get_height()
        lh = body_h + 1
        x, w = box.x + 16, box.w - 32
        y = box.y + 10
        draw_text(surf, f_cap, "О ПРЕДМЕТЕ" if desc_item is not None else "СНАРЯЖЕНИЕ",
                  (x, y), th["muted"])
        y += small_h + 7
        pygame.draw.line(surf, th["border"], (x, y), (x + w, y), 1)
        y += 9
        if desc_item is not None:
            rar = self._rarity_of(desc_item)
            kind_lbl = "Способность" if desc_item["kind"] == "ability" else "Улучшение"
            self._draw_item_icon(surf, desc_item["icon"], (box.x + 46, y + 34), 56)
            tx, tw = box.x + 88, box.right - box.x - 104
            _draw_fit_px(surf, fm, desc_item["name"], tw, (tx, y),
                         PX_TITLE, rar["color"], bold=True)
            _draw_fit_px(surf, fm, f"{kind_lbl} · {rar['label']}", tw,
                         (tx, y + title_h + 2), PX_SMALL, th["muted"], bold=True)
            y += max(title_h + small_h + 12, 76)
            # Превью статов «что изменится» — рисуется ПОСЛЕ описания.
            preview = self._stat_preview_lines(desc_item, state)
            preview_h = len(preview) * (small_h + 4) + (small_h + 8 if preview else 0)
            desc_max = max(2, (box.bottom - y - 12 - preview_h) // lh)
            used_h = draw_text_lines(surf, f_body, desc_item["desc"], (x, y), w,
                                     color=th["text"], line_height=lh, max_lines=desc_max)
            # Превью статов: заголовок + цветные строки.
            if preview:
                py_ = y + used_h + 8
                draw_text(surf, f_cap, "ИЗМЕНЕНИЕ СТАТОВ", (x, py_), (180, 170, 200))
                py_ += small_h + 5
                for line_text, line_color in preview:
                    _draw_fit_px(surf, fm, line_text, w, (x, py_),
                                 PX_SMALL, line_color, bold=True)
                    py_ += small_h + 4
            return
        draw_text(surf, f_head, "Сейчас надето:", (x, y), th["text"])
        y += body_h + 8
        stats = derive_loadout_stats(state)
        lines = []
        if stats["max_hp_bonus"]:
            lines.append(f"макс. HP +{stats['max_hp_bonus']:.0f}")
        if stats["move_speed_mult"] != 1.0:
            lines.append(f"скорость ×{stats['move_speed_mult']:.2f}")
        if stats["boss_dmg_mult"] != 1.0:
            lines.append(f"урон по Сергею ×{stats['boss_dmg_mult']:.2f}")
        if stats["damage_taken_mult"] != 1.0:
            lines.append(f"входящий урон ×{stats['damage_taken_mult']:.2f}")
        if stats["mana_regen_mult"] != 1.0:
            lines.append(f"реген маны ×{stats['mana_regen_mult']:.2f}")
        if stats["regen_hp_per_sec"]:
            lines.append(f"+{stats['regen_hp_per_sec']:.0f} HP/сек")
        if stats["mana_cost_mult"] != 1.0:
            lines.append(f"стоимость способностей ×{stats['mana_cost_mult']:.2f}")
        if stats["phoenix"]:
            lines.append("феникс: воскрешение раз за бой")
        if stats["femboy_duration_bonus"]:
            lines.append(f"форма фембоя +{stats['femboy_duration_bonus']:.0f} c")
        boosted = [item_by_id(a)["name"] for a in (state.get("ability_slots") or [])
                   if a and item_by_id(a) and not item_by_id(a)["starter"]]
        if boosted:
            lines.append("усилено: " + ", ".join(boosted))
        summary = "  ·  ".join(lines) if lines else "пока ничего — купи что-нибудь у Навального"
        max_lines = max(2, (box.bottom - y - small_h - 22) // lh)
        used_h = draw_text_lines(surf, f_body, summary, (x, y), w,
                                 color=th["muted"], line_height=lh,
                                 max_lines=max_lines)
        # Оставшееся место не оставляем пустым: короткая памятка по управлению.
        tips = ["клик по карточке — купить",
                "перетащи предмет в слот или обратно",
                "реролл обновляет всю витрину"]
        ty = y + used_h + 14
        room = (box.bottom - 22 - ty) // (small_h + 6)
        if room >= len(tips):
            draw_text(surf, f_cap, "КАК ПОЛЬЗОВАТЬСЯ", (x, ty), th["muted"])
            ty += small_h + 7
            for tip in tips:
                _draw_fit_px(surf, fm, f"· {tip}", w, (x, ty), PX_SMALL, th["text"])
                ty += small_h + 6
        # Подсказка живёт только в этом (пустом) состоянии карточки, чтобы
        # не мешать полному описанию предмета под курсором.
        _draw_fit_px(surf, fm, "наведи курсор на предмет — покажу полное описание",
                     w, (x, box.bottom - 10), PX_SMALL, th["muted"],
                     anchor="midbottom")

    def _draw_shop_offers(self, surf, th, lay, state) -> None:
        fm = self.app.fonts
        offers = state.get("shop_offers") or [None] * SHOP_OFFER_COUNT
        mouse = self._inp_mouse_pos(getattr(self.app, "input", None))
        # Кнопка реролла (цена обязательна красной).
        rr = lay["reroll"]
        if rr is not None:
            affordable = int(self.coins) >= SHOP_REROLL_COST
            hov_rr = rr.collidepoint(mouse)
            fill = ((96, 70, 42) if hov_rr else (74, 54, 34)) if affordable else (40, 38, 44)
            # Лёгкое свечение при hover.
            if hov_rr and affordable:
                glow = pygame.Surface((rr.w + 12, rr.h + 12), pygame.SRCALPHA)
                pygame.draw.rect(glow, (255, 200, 110, 50), glow.get_rect(), border_radius=14)
                surf.blit(glow, (rr.x - 6, rr.y - 6))
            draw_round_panel(surf, rr, fill=fill, border=(255, 200, 110),
                             radius=10, width=2, shadow=True)
            f = fm.current(PX_BODY, bold=True)
            price_txt = format_num(SHOP_REROLL_COST)
            price_w = f.size(price_txt)[0]
            label = _fit(f, "Реролл · ", max(0, rr.w - 20 - price_w))
            label_w = f.size(label)[0]
            x = rr.centerx - (label_w + price_w) // 2
            draw_text(surf, f, label, (x, rr.centery), th["text"], anchor="midleft")
            draw_text(surf, f, price_txt, (x + label_w, rr.centery),
                      COIN_RED, anchor="midleft")
        for idx, card in enumerate(lay["offers"]):
            offer_id = offers[idx] if idx < len(offers) else None
            item = item_by_id(offer_id)
            if item is None:
                # Проданная ячейка витрины: спокойная плашка без текста «в никуда».
                draw_round_panel(surf, card, fill=(20, 24, 34),
                                 border=(78, 88, 112), radius=12, width=2, shadow=False)
                draw_text(surf, fm.current(PX_TITLE, bold=True), "✓",
                          (card.centerx, card.centery - 16), (120, 200, 140),
                          anchor="center")
                _draw_fit_px(surf, fm, "Куплено", card.w - 20,
                             (card.centerx, card.centery + 16), PX_BODY,
                             th["muted"], bold=True, anchor="center")
                _draw_fit_px(surf, fm, "или сделай реролл витрины", card.w - 20,
                             (card.centerx, card.bottom - 12), PX_SMALL,
                             th["muted"], anchor="midbottom")
                continue
            rar = self._rarity_of(item)
            hov = card.collidepoint(mouse)
            # Пульсирующее свечение редкости за карточкой (при hover — ярче).
            glow_c = self._rarity_glow(item.get("rarity", "common"), self._menu_time)
            glow_alpha = 100 if hov else 45
            glow = pygame.Surface((card.w + 20, card.h + 20), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*glow_c, glow_alpha), glow.get_rect(), border_radius=16)
            surf.blit(glow, (card.x - 10, card.y - 10))
            draw_round_panel(surf, card, fill=(32, 37, 58) if hov else (26, 30, 48),
                             border=rar["color"], radius=12, width=3, shadow=True)
            m = lay["card_metrics"]
            # Шапка карточки: иконка + вид/название/редкость справа от неё.
            self._draw_item_icon(surf, item["icon"],
                                 (card.x + 34, card.y + m["name_y"] + m["body_h"] // 2),
                                 44)
            tx = card.x + 64
            tw = card.right - tx - 12
            kind_lbl = "Способность" if item["kind"] == "ability" else "Улучшение"
            _draw_fit_px(surf, fm, kind_lbl.upper(), tw, (tx, card.y + m["kind_y"]),
                         PX_SMALL, th["muted"], bold=True)
            _draw_fit_px(surf, fm, item["name"], tw, (tx, card.y + m["name_y"]),
                         PX_BODY, th["text"], bold=True)
            _draw_fit_px(surf, fm, rar["label"], tw, (tx, card.y + m["rar_y"]),
                         PX_SMALL, rar["color"], bold=True)
            pygame.draw.line(surf, th["border"], (card.x + 14, card.y + m["div_y"]),
                             (card.right - 14, card.y + m["div_y"]), 1)
            # Описание — во всю ширину карточки (352 px), поэтому даже самое
            # длинное (79 символов) укладывается в три строки без «…».
            f_desc = fm.current(PX_BODY)
            draw_text_lines(surf, f_desc, item["desc"],
                            (card.x + 14, card.y + m["desc_y"]),
                            card.w - 28, color=th["muted"],
                            line_height=m["desc_lh"], max_lines=m["desc_lines"])
            buy = lay["buys"][idx]
            affordable = int(self.coins) >= int(item["price"])
            fill_buy = ((128, 56, 40) if buy.collidepoint(mouse) else (96, 44, 34)) if affordable else (44, 40, 48)
            draw_round_panel(surf, buy, fill=fill_buy,
                             border=COIN_RED, radius=8, width=2, shadow=False)
            # Цена — обязательно красная (#e6482e), как все монеты в магазине.
            # У бесплатного подарка (цена 0) подпись «Забрать даром».
            buy_txt = (f"Купить · {format_num(item['price'])} монет"
                       if int(item.get("price", 0)) > 0 else "Забрать даром")
            _draw_fit_px(surf, fm, buy_txt,
                         buy.w - 16, buy.center, PX_BODY, COIN_RED,
                         bold=True, anchor="center")

    def _draw_loadout_cell(self, surf, th, rect: pygame.Rect, item,
                           dim_dragged: bool = False, badge: str | None = None) -> None:
        """Ячейка слота/инвентаря: клавиша-бейдж, иконка, короткое имя 9 px.

        Ширина ячейки считается по самой длинной подписи («Тень-рывок» —
        70 px жирным кеглем 9 для Pixeloid), а иконка и подпись делят высоту
        по реальной высоте кегля, поэтому ничего не обрезается и не наезжает.
        """
        fm = self.app.fonts
        hovered = rect.collidepoint(self._inp_mouse_pos(getattr(self.app, "input", None)))
        small_h = fm.current(PX_SMALL, bold=True).get_height()
        # Иконка и подпись делят ячейку по реальной высоте кегля 9 — они не
        # пересекаются ни в 84 px слоте, ни в 60–68 px ячейке инвентаря.
        icon_sz = int(clamp(rect.h - small_h - 14, 24, 40))
        icon_cy = rect.y + (rect.h - small_h) // 2 - 2
        if item is None:
            draw_round_panel(surf, rect, fill=(20, 24, 38),
                             border=(96, 110, 138) if not hovered else (130, 150, 186),
                             radius=10, width=2, shadow=False)
            draw_text(surf, fm.current(PX_BODY, bold=True), "+",
                      (rect.centerx, rect.centery - 4), th["muted"], anchor="center")
            _draw_fit_px(surf, fm, "пусто", rect.w - 8,
                         (rect.centerx, rect.bottom - 4), PX_SMALL,
                         th["muted"], anchor="midbottom")
            if badge:
                _draw_fit_px(surf, fm, badge, rect.w - 12,
                             (rect.x + 6, rect.y + 4), PX_SMALL, th["muted"], bold=True)
            return
        rar = self._rarity_of(item)
        is_dragged = (dim_dragged and self._drag is not None
                      and self._drag.get("item_id") == item["id"])
        border = rar["color"]
        fill = (22, 24, 36) if is_dragged else ((36, 42, 64) if hovered else (28, 33, 52))
        # Свечение при hover: мягкий ореол редкости за ячейкой.
        if hovered and not is_dragged:
            glow_c = self._rarity_glow(item.get("rarity", "common"), self._menu_time)
            glow = pygame.Surface((rect.w + 16, rect.h + 16), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*glow_c, 70), glow.get_rect(), border_radius=14)
            surf.blit(glow, (rect.x - 8, rect.y - 8))
        draw_round_panel(surf, rect, fill=fill, border=border,
                         radius=10, width=3 if hovered else 2, shadow=not hovered)
        self._draw_item_icon(surf, item["icon"], (rect.centerx, icon_cy), icon_sz)
        short = item.get("short") or item["name"]
        # Короткое название в родном кегле 9 px: сначала жирным, а если не
        # влезает — обычным начертанием той же сетки (оно уже на ~15%),
        # и только в крайнем случае — многоточие по реальной ширине шрифта.
        cap_w = rect.w - 8
        for cap_bold in (True, False):
            f_cap = fm.current(PX_SMALL, bold=cap_bold)
            if f_cap.size(short)[0] <= cap_w:
                break
        draw_text(surf, f_cap, _fit(f_cap, short, cap_w),
                  (rect.centerx, rect.bottom - 4), th["text"], anchor="midbottom")
        if badge:
            _draw_fit_px(surf, fm, badge, rect.w - 12,
                         (rect.x + 6, rect.y + 4), PX_SMALL, th["muted"], bold=True)
