# -*- coding: utf-8 -*-
"""Шахматы с Алексеем Навальным: движок ~500 Эло, доска #b4b4b4/#7c7c7c,
выплата монет за итог партии и меню повторного подхода «Магазин / Шахматы /
Пока!» с одноразовым диалогом про шахматы.

Тесты точечные (без реального stockfish: ходы движка подменяются FakeEngine,
сам UCI-протокол не гоняется — бинарник в CI недоступен).
"""
from __future__ import annotations

import random

import chess
import pygame
import pytest

from game.core.config import CHESS_ENGINE_ELO, COIN_WIN_BONUSES, SPEAKER_NAVALNIY
from game.core.coin_rewards import red_coin_balance, set_red_coin_balance
from game.data.loadout import SHOP_REROLL_COST


class _FakeInp:
    """Минимальный ввод: без кликов, Esc — по списку нажатых сканкодов."""

    def __init__(self, pressed=(), mouse=(0, 0)) -> None:
        self._pressed = set(pressed)
        self.mouse_pos = mouse

    def mouse_pressed(self, button=1):
        return False

    def scancode_down(self, sc):
        return False

    def scancode_pressed(self, sc):
        return sc in self._pressed

    def esc_pressed(self):
        return pygame.KSCAN_ESCAPE in self._pressed


# ---------------------------------------------------------------------------
# Константы механики
# ---------------------------------------------------------------------------

def test_chess_rewards_match_design():
    from game.game.chess_match import chess_reward_for
    assert chess_reward_for("win") == COIN_WIN_BONUSES["story"]  # «Нормально» = «Прогулка»
    assert chess_reward_for("loss") < chess_reward_for("win") // 4  # «гораздо меньше»
    assert chess_reward_for("draw") == chess_reward_for("loss")
    assert chess_reward_for(None) == 0  # сдача/выход — не платится


def test_win_reward_varies_by_difficulty_loss_does_not():
    """Победа платится по сложности; поражение/ничья — всегда одинаково."""
    from game.core.config import CHESS_DIFFICULTIES
    from game.game.chess_match import chess_reward_for
    wins = [chess_reward_for("win", diff) for diff in CHESS_DIFFICULTIES.values()]
    assert wins == sorted(wins) and len(set(wins)) == 3, "чем сложнее — тем больше платит"
    assert chess_reward_for("win", CHESS_DIFFICULTIES["normal"]) == COIN_WIN_BONUSES["story"]
    losses = {chess_reward_for("loss", diff) for diff in CHESS_DIFFICULTIES.values()}
    draws = {chess_reward_for("draw", diff) for diff in CHESS_DIFFICULTIES.values()}
    assert len(losses) == len(draws) == 1, "поражение и ничья от сложности не зависят"


def test_difficulties_are_ordered_and_tuned():
    from game.core.config import CHESS_DEFAULT_DIFFICULTY, CHESS_DIFFICULTIES
    depths = [int(d["depth"]) for d in CHESS_DIFFICULTIES.values()]
    blunders = [float(d["blunder"]) for d in CHESS_DIFFICULTIES.values()]
    assert depths == [0, 1, 2], "Легко (без поиска) → Нормально → Сложно"
    assert all(0 < b < 1 for b in blunders), "поддаётся иногда на любой сложности"
    assert all(d["label"] for d in CHESS_DIFFICULTIES.values())
    assert CHESS_DEFAULT_DIFFICULTY in CHESS_DIFFICULTIES
    assert CHESS_ENGINE_ELO == 400


def test_reroll_cost_is_1000():
    # Реролл в магазине Навального стоит 1000 монет (сольтересовано также
    # в test_loadout_shop_wardrobe::test_grind_prices_are_far_above_old_economy).
    assert SHOP_REROLL_COST == 1000


# ---------------------------------------------------------------------------
# Конфигурация движка и запасной игрок
# ---------------------------------------------------------------------------

def test_engine_config_uses_skill_level_for_low_elo():
    """UCI_Elo у Stockfish начинается с 1320 — для 400 Эло берём Skill Level."""
    from game.game.chess_match import choose_engine_config
    options = {"Skill Level": "type spin default 20 min 0 max 20"}
    lines = choose_engine_config(options, 400)
    assert lines == ["setoption name Skill Level value 1"]
    # Диапазон UCI_Elo не тянет 400 — навыковый путь; а без опции Skill Level
    # в выводе движка конфиг честно не врёт про силу.
    narrow = {"UCI_Elo": "type spin default 1320 min 1320 max 3190",
              "Skill Level": "type spin default 20 min 0 max 20"}
    assert choose_engine_config(narrow, 400) == ["setoption name Skill Level value 1"]
    assert choose_engine_config({"UCI_Elo": narrow["UCI_Elo"]}, 400) == []


def test_engine_config_uses_uci_elo_when_range_supports_it():
    from game.game.chess_match import choose_engine_config
    options = {"UCI_Elo": "type spin default 1320 min 0 max 3190"}
    lines = choose_engine_config(options, 500)
    assert "setoption name UCI_LimitStrength value true" in lines
    assert "setoption name UCI_Elo value 500" in lines


def test_parse_uci_options_reads_option_names():
    from game.game.chess_match import parse_uci_options
    lines = [
        "uciok",
        "option name Skill Level type spin default 20 min 0 max 20",
        "option name UCI_Elo type spin default 1320 min 1320 max 3190",
    ]
    opts = parse_uci_options(lines)
    assert "Skill Level" in opts and "UCI_Elo" in opts
    assert "min 1320 max 3190" in opts["UCI_Elo"]


def test_engine_process_hides_console_window_on_windows(monkeypatch):
    """Оконная Windows-сборка не должна открывать пустую консоль stockfish."""
    from game.game import chess_match

    monkeypatch.setattr(chess_match.sys, "platform", "win32")
    kwargs = chess_match._engine_popen_kwargs()
    assert kwargs["creationflags"] & 0x08000000  # CREATE_NO_WINDOW

    monkeypatch.setattr(chess_match.sys, "platform", "linux")
    assert chess_match._engine_popen_kwargs() == {}


def test_fallback_move_takes_hanging_queen():
    """Запасной игрок ловит зевнувшую фигуру (не поддаётся нарочно)."""
    from game.game.chess_match import _fallback_weak_move
    # Чёрная пешка c7 может съесть незащищённого белого ферзя b6.
    board = chess.Board("k7/2p5/1Q6/8/8/8/8/K7 b - - 0 1")
    move = _fallback_weak_move(board, random.Random(7))
    assert move is not None and move in board.legal_moves
    assert move == chess.Move.from_uci("c7b6"), "зевнувшего ферзя обязаны съесть"


# ---------------------------------------------------------------------------
# Партия: итоги и выплаты
# ---------------------------------------------------------------------------

@pytest.fixture
def match(app):
    from game.game.chess_match import ChessMatch, FakeEngine
    results = []
    m = ChessMatch(app, engine=FakeEngine(), rng=random.Random(1),
                   on_result=results.append)
    m.ensure_engine()
    return m, results


def test_player_mate_pays_like_story_win(app, match):
    m, results = match
    # Мат в 1: Qe8# (классический back-rank мат чёрных).
    m.board = chess.Board("6k1/5ppp/8/8/8/8/8/4Q2K w - - 0 1")
    m.click_square(chess.E1)
    assert m.selected == chess.E1
    m.click_square(chess.E8)
    assert m.finished and m.outcome == "win"
    assert results == ["win"]
    assert m.result_title and "600" in m.result_sub


def test_engine_mate_is_loss_pays_little(app, match):
    m, results = match
    m.difficulty["blunder"] = 0.0  # зевок не сорвёт мат в тесте
    # После «раздумий» движок ставит мат в 1 (Qe1# — back-rank).
    m.board = chess.Board("6k1/4q1pp/8/8/8/8/5PPP/6K1 b - - 0 1")
    m._engine.moves.append("e7e1")  # ход, который вернёт «движок»
    m._start_engine_move()
    assert m.thinking
    assert m._engine.submitted, "на «Нормально» (глубина 1) позиция ушла в движок"
    # Докручиваем кадры: FakeEngine отдал ход сразу, применяется после MIN_THINK.
    for _ in range(20):
        m.update(0.05, _FakeInp())
    assert m.finished and m.outcome == "loss"
    assert results == ["loss"]


def test_easy_difficulty_engine_never_searches(app, match):
    """«Легко» (глубина 0): стокфишу не уходит ни одна позиция — играет запасной."""
    m, results = match
    m.set_difficulty("easy")
    m.difficulty["blunder"] = 0.0  # детерминизм: чистый запасной игрок
    m.board = chess.Board()
    m.board.push(chess.Move.from_uci("e2e4"))  # ход чёрных
    m._engine.moves.append("e7e5")             # «движок» готов, но его не спросят
    assert int(m.difficulty["depth"]) == 0
    m._start_engine_move()
    assert m.thinking
    assert m._pending_engine_move == "__fallback__"
    assert m._engine.submitted == [], "на «Легко» стокфиш не получает позиций"
    # После MIN_THINK ход применён запасным игроком, а не «движком».
    for _ in range(20):
        m.update(0.05, _FakeInp())
    assert len(m.move_log) == 1
    assert m.board.peek() != chess.Move.from_uci("e7e5"), "ход движка не должен был пройти"
    assert not m.finished


def test_set_difficulty_resets_game_and_saves_choice(app, match):
    m, results = match
    m.board = chess.Board()
    m.board.push(chess.Move.from_uci("e2e4"))
    m.move_log.append("e4")
    m.set_difficulty("hard")
    assert m.difficulty_key == "hard"
    assert m.difficulty is not None and int(m.difficulty["depth"]) == 2
    assert m.board.move_stack == [] and m.move_log == [] and not m.finished
    assert results == [], "смена сложности незавершённой партии не платит"
    assert app.profile.data["chess_difficulty"] == "hard"
    # Неизвестный ключ откатывается на дефолт.
    m.set_difficulty("читерская")
    assert m.difficulty_key == "normal"
    assert app.profile.data["chess_difficulty"] == "normal"


def test_match_difficulty_defaults_from_profile(app, match):
    m, _results = match
    assert m.difficulty_key == "normal"  # свежий профиль → дефолт
    app.profile.data["chess_difficulty"] = "hard"
    from game.game.chess_match import ChessMatch, FakeEngine
    m2 = ChessMatch(app, engine=FakeEngine(), rng=random.Random(9))
    assert m2.difficulty_key == "hard", "последний выбор сложности читается из профиля"


def test_blunder_chance_replaces_engine_move_randomly(app, match):
    """Иногда Навальный поддаётся: ход движка заменяется случайным «зевком»."""
    m, _results = match

    # Шанс 1.0 — ход движка ОБЯЗАТЕЛЬНО заменён случайным легальным ходом.
    m.difficulty["blunder"] = 1.0
    m.board = chess.Board()
    m.board.push(chess.Move.from_uci("e2e4"))  # белые сходили — теперь ход чёрных
    m._apply_engine_move("e7e5")
    assert len(m.move_log) == 1
    assert m.board.peek() != chess.Move.from_uci("e7e5"), "зевок обязан заменить ход движка"
    assert len(m.board.move_stack) == 2

    # Шанс 0.0 — ход движка применяется как есть (жалкие 400 Эло).
    m2, _ = match
    m2.difficulty["blunder"] = 0.0
    m2.board = chess.Board()
    m2.board.push(chess.Move.from_uci("e2e4"))
    m2._apply_engine_move("e7e5")
    assert m2.board.peek() == chess.Move.from_uci("e7e5")


def test_stalemate_is_draw(app, match):
    m, results = match
    # «Остальное время я ставлю себе пат»: чёрным ходить некуда — ничья.
    m.board = chess.Board("7k/5Q2/8/8/8/8/8/K7 b - - 0 1")
    assert m._detect_outcome() == "draw"
    m._announce_outcome("draw")
    assert m.finished and m.outcome == "draw"
    assert results == ["draw"]


def test_resign_pays_nothing(app):
    from game.game.chess_match import ChessMatch, FakeEngine
    results = []
    m = ChessMatch(app, engine=FakeEngine(), rng=random.Random(2),
                   on_result=results.append)
    m.ensure_engine()
    m.resign()
    assert m.finished and m.outcome is None
    assert results == [], "за сдачу монет нет"
    # И закрытие незавершённой партии выплаты не даёт.
    m2 = ChessMatch(app, engine=FakeEngine(), rng=random.Random(3),
                    on_result=results.append)
    m2.ensure_engine()
    m2.click_square(chess.E2)
    m2.close()
    assert results == []


def test_board_colors_are_exactly_b4b4b4_and_7c7c7c(app, match):
    m, _results = match
    surf = pygame.Surface((1280, 720))
    m.draw(surf)
    # Пустые клетки стартовой расстановки (без фигур и подсветок):
    # e4 — светлое #b4b4b4, e5 — тёмное #7c7c7c.
    e4 = m.square_center(chess.E4)
    e5 = m.square_center(chess.E5)
    assert surf.get_at((e4[0], e4[1]))[:3] == (180, 180, 180), "#b4b4b4"
    assert surf.get_at((e5[0], e5[1]))[:3] == (124, 124, 124), "#7c7c7c"
    assert m.board_rect().w == m.CELL * 8


def test_match_draw_and_buttons_render(app, match):
    m, _results = match
    surf = pygame.Surface((1280, 720))
    m.draw(surf)  # не падает в середине партии
    assert set(m._buttons) == {"resign", "close"}
    assert set(m._difficulty_buttons) == {"easy", "normal", "hard"}
    assert all(r.w > 40 and r.h > 20 for r in m._difficulty_buttons.values())
    m._finish("win", "Мат!", "Проверка баннера")
    m.draw(surf)  # и после конца партии
    assert set(m._buttons) == {"again", "close"}


# ---------------------------------------------------------------------------
# Сцена Дня 3: одноразовый диалог, меню подхода, выплата за партию
# ---------------------------------------------------------------------------

def _shop_entry_scene(app):
    from game.game.day3 import StoryDay3Scene
    d = StoryDay3Scene(app, on_done=None, shop_entry=True)
    app.set_scene(d)
    d.first_meeting_done = True
    d._meeting_started = True
    d.rng = random.Random(42)
    return d


def _drive_to_walk(d, limit=120):
    for _ in range(limit):
        if d.phase == "walk":
            return
        d.update(0.05, _FakeInp())
    raise AssertionError("спуск по лестнице не закончился")


def test_chess_intro_dialogue_shown_exactly_once(app):
    from game.data.story_day3 import DAY3_CHESS_INTRO
    d = _shop_entry_scene(app)
    _drive_to_walk(d)

    assert app.profile.data.get("chess_intro_seen") is False
    called = []
    shown = d._maybe_chess_intro(lambda: called.append("done"))
    assert shown is True
    assert d.dialog_ctrl.active
    lines = d.dialog_ctrl.script
    assert len(lines) == 2
    assert all(ln["who"] == SPEAKER_NAVALNIY for ln in lines)
    assert "14.88%" in lines[1]["text"] and "НИКОГДА НЕ ПРОИГРЫВАЮ" in lines[1]["text"]
    assert lines[0]["emotes"] and lines[1]["emotes"], "эмоции на обе реплики"
    # Профиль помечен сразу (диалог больше не показывается, даже после перезапуска).
    assert app.profile.data["chess_intro_seen"] is True

    # Дочитываем диалог — колбек зовётся.
    ctrl = d.dialog_ctrl
    while ctrl.active:
        ctrl.visible_chars = float(ctrl.current_full_len)
        ctrl.advance()
    assert len(called) == 1

    # Повторный вызов — диалог пропускается автоматически.
    called2 = []
    assert d._maybe_chess_intro(lambda info: called2.append(info)) is False
    assert not d.dialog_ctrl.active
    assert called2 == []


def test_navalny_menu_choices_flow(app):
    from game.game.day3 import NAVALNY_MENU_CHOICES
    from game.game.chess_match import FakeEngine
    from tests.helpers import click_pos

    assert NAVALNY_MENU_CHOICES == ("Магазин", "ТикТоки", "Шахматы", "Пока!")
    d = _shop_entry_scene(app)
    _drive_to_walk(d)
    d._chess_engine = FakeEngine()  # без реального бинарника

    # «Магазин» открывает витрину.
    d._open_navalny_menu()
    assert d.phase == "navalny_menu"
    assert len(d._navalny_menu_buttons) == 4
    click_pos(app, d._navalny_menu_buttons[0].center)
    assert d.phase == "shop"

    # «Пока!» возвращает к ходьбе.
    d._close_shop()
    d._open_navalny_menu()
    click_pos(app, d._navalny_menu_buttons[3].center)
    assert d.phase == "walk"

    # «Шахматы» с уже виденным диалогом — сразу партия.
    app.profile.data["chess_intro_seen"] = True
    d._open_navalny_menu()
    click_pos(app, d._navalny_menu_buttons[2].center)
    assert d.phase == "chess"
    assert d._chess_match is not None
    # Esc закрывает партию без выплаты.
    d.update(0.05, _FakeInp(pressed=(pygame.KSCAN_ESCAPE,)))
    assert d.phase == "walk"

    # «Шахматы» без флага — сначала одноразовый диалог, партия после него.
    app.profile.data["chess_intro_seen"] = False
    d._open_navalny_menu()
    click_pos(app, d._navalny_menu_buttons[2].center)
    assert d.dialog_ctrl.active and d.phase == "walk"
    ctrl = d.dialog_ctrl
    while ctrl.active:
        ctrl.visible_chars = float(ctrl.current_full_len)
        ctrl.advance()
    assert d.phase == "chess"


def test_chess_result_credits_coins_and_bark(app):
    from game.game.chess_match import FakeEngine
    from game.core.navalniy_barks import navalniy_barks_state
    d = _shop_entry_scene(app)
    _drive_to_walk(d)
    d._chess_engine = FakeEngine()
    d._open_chess()
    set_red_coin_balance(app.profile, 500, save=False)
    d.coins = 500

    d._on_chess_result("win")
    assert red_coin_balance(app.profile) == 500 + COIN_WIN_BONUSES["story"]
    assert d.coins == red_coin_balance(app.profile)
    assert "chess_win" in navalniy_barks_state(app.profile).get("pending", [])

    d._on_chess_result("loss")
    assert red_coin_balance(app.profile) == 500 + COIN_WIN_BONUSES["story"] + 100
    assert "chess_loss" in navalniy_barks_state(app.profile).get("pending", [])
