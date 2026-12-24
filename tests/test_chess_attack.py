# -*- coding: utf-8 -*-
"""Тесты шахматной атаки Сергея (`python-chess`, ассеты, звуки, легальность ходов)."""
from __future__ import annotations

import os
import random
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import chess
import numpy as np
import pygame

from game.app import App
from game.core.config import MODE_ANYA, asset
from game.game.battle import BattleScene
from game.game.chess_attack import (
    BOARD_PX,
    BRILLIANT_SOUNDS,
    CELL_SIZE,
    CHESS_DISMISS_DIST,
    CHESS_DURATION,
    CHESS_INTRO_GAIN,
    CHESS_MOVE_GAIN,
    CHESS_PIECE_DMG,
    CHESS_VOICE_GAIN,
    DISMISS_FADE_DUR,
    INTRO_SOUND_MAX_DUR,
    PIECE_SOUNDS,
    SOUND_INTRO,
    SOUND_MOVE,
    ChessAttack,
    choose_move_sound,
    generate_plausible_black_board,
    load_piece_sprite,
    pick_black_move,
)


def test_generated_board_is_only_black_plausible_and_random():
    fens = set()
    for seed in range(25):
        b = generate_plausible_black_board(random.Random(seed))
        assert b.turn == chess.BLACK
        pieces = b.piece_map().values()
        # Белых фигур нет вообще:
        assert all(p.color == chess.BLACK for p in pieces)
        # Ровно один чёрный король:
        assert len(b.pieces(chess.KING, chess.BLACK)) == 1
        # Некоторых пешек нет (4..7 штук):
        pawns = b.pieces(chess.PAWN, chess.BLACK)
        assert 4 <= len(pawns) <= 7
        # Есть хотя бы одна продвинутая пешка (ниже 6-го ранга, 0-based <= 4):
        assert any(chess.square_rank(sq) <= 3 for sq in pawns)
        # Есть легальные ходы:
        assert any(b.legal_moves)
        fens.add(b.fen())
    assert len(fens) >= 20, "позиции должны быть случайными каждый раз"


def test_all_moves_are_legal_and_pawn_promotes_to_queen():
    # Отдельная позиция для гарантированного превращения:
    b = chess.Board(None)
    b.set_piece_at(chess.E8, chess.Piece(chess.KING, chess.BLACK))
    b.set_piece_at(chess.D2, chess.Piece(chess.PAWN, chess.BLACK))
    b.turn = chess.BLACK

    # Ход превращения — только ферзь:
    mv = pick_black_move(b, random.Random(7))
    assert mv is not None and mv in b.legal_moves
    assert mv.from_square == chess.D2 and mv.to_square == chess.D1
    assert mv.promotion == chess.QUEEN
    b.push(mv)
    assert b.piece_at(chess.D1) == chess.Piece(chess.QUEEN, chess.BLACK)

    # Серия ходов на случайной доске: каждый строго легален!
    atk = ChessAttack(pygame.Vector2(0, 0), random.Random(42))
    for _ in range(12):
        before = atk.board.copy()
        before.turn = chess.BLACK
        mv = pick_black_move(before, atk.rng, atk.last_move)
        assert mv is not None and mv in before.legal_moves
        atk.last_move = mv
        atk.board.push(mv)
        atk.board.turn = chess.BLACK


def test_chess_sound_distribution_30_70_and_all_files_exist():
    for fn in (SOUND_INTRO, SOUND_MOVE, *BRILLIANT_SOUNDS, *PIECE_SOUNDS.values()):
        assert asset("memes", "chess", fn).exists(), f"не найден звук {fn}"

    rng = random.Random(12345)
    n = 3000
    brilliant_hits = 0
    seen_brilliant = set()
    for _ in range(n):
        fn, is_bril = choose_move_sound(chess.ROOK, rng)
        if is_bril:
            brilliant_hits += 1
            seen_brilliant.add(fn)
            assert fn in BRILLIANT_SOUNDS
        else:
            assert fn == "sacrifices-the-rook.mp3"
    assert 0.26 <= brilliant_hits / n <= 0.34
    assert seen_brilliant == set(BRILLIANT_SOUNDS)

    # Проверяем точное соответствие звуков для каждой из 4 фигур (при шансе >= 0.30):
    class _FixedRng:
        def random(self):
            return 0.99

        def choice(self, seq):
            return seq[0]

    fixed = _FixedRng()
    assert choose_move_sound(chess.ROOK, fixed) == ("sacrifices-the-rook.mp3", False)
    assert choose_move_sound(chess.BISHOP, fixed) == ("the-bishop.mp3", False)
    assert choose_move_sound(chess.KNIGHT, fixed) == ("the-knight.mp3", False)
    assert choose_move_sound(chess.QUEEN, fixed) == ("the-queen.mp3", False)


def test_intro_trimmed_to_4s_and_witty_alian_not_normalized():
    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1280, 720),
        )
        intro = app.sounds.load_chess_sound(SOUND_INTRO, max_duration=INTRO_SOUND_MAX_DUR)
        assert intro is not None
        assert 3.95 <= intro.get_length() <= 4.05

        # Проверяем, что brilliant-witty-alian.mp3 загружен без нормализации (семплы 1-в-1 с исходником):
        raw_direct = pygame.mixer.Sound(str(asset("memes", "chess", "brilliant-witty-alian.mp3")))
        loaded = app.sounds.load_chess_sound("brilliant-witty-alian.mp3")
        assert loaded is not None
        a_dir = pygame.sndarray.array(raw_direct)
        a_load = pygame.sndarray.array(loaded)
        assert a_dir.shape == a_load.shape
        assert np.array_equal(a_dir, a_load), "brilliant-witty-alian.mp3 не должен нормализоваться!"

        # Громкость канала уважает пользовательские настройки (master_volume * meme_volume):
        app.settings.set("master_volume", 0.5)
        app.settings.set("meme_volume", 0.4)
        ch = app.sounds.play_chess_sound("brilliant-witty-alian.mp3", volume=1.0, category="meme", is_voice=True)
        assert ch is not None
        assert abs(ch.get_volume() - 0.2) < 0.02
        app.sounds.stop_chess_audio()


def test_chess_sprites_slice_6x2_and_battle_integration():
    for pt in (chess.KING, chess.QUEEN, chess.BISHOP, chess.KNIGHT, chess.ROOK, chess.PAWN):
        sp = load_piece_sprite(pt, is_black=True, size=64)
        assert sp is not None and sp.get_size() == (64, 64)

    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1280, 720),
        )
        b = BattleScene(app, mode=MODE_ANYA)
        app.set_scene(b)
        b.state = "fight"
        b.invuln_timer = 0.0
        b.boss_attack_cd = 999.0
        assert b.trigger_attack("chess_game") is True
        assert "chess_game" in app.profile.data["discovered_attacks"]
        pf = b._attack("chess_game")
        assert pf is not None
        assert pf["dur"] == CHESS_DURATION == 15.0
        assert CHESS_PIECE_DMG <= 10.0

        # Прокручиваем 3.5 секунды: должно произойти минимум 3 хода, каждый с анимацией и звуком!
        for _ in range(int(3.5 * 60)):
            app.step(1.0 / 60.0)
        atk: ChessAttack = pf["chess"]
        assert atk.moves_made >= 3
        assert atk.last_move is not None
        assert atk.last_sound_event is not None
        assert atk.last_sound_event[0] == SOUND_MOVE

        # Отрисовка в бою не падает:
        app.draw()
        app.present()
        b._respawn_fight_state()


def test_chess_board_bigger_louder_gain_and_dismiss_when_player_walks_away():
    assert CELL_SIZE == 80.0
    assert BOARD_PX == 640
    assert CHESS_VOICE_GAIN > 1.0
    assert CHESS_INTRO_GAIN > 1.0
    assert CHESS_MOVE_GAIN > 1.0

    with tempfile.TemporaryDirectory() as td:
        app = App(
            data_dir=Path(td),
            auto_music=False,
            log_boot=False,
            initial_scene="menu",
            screen_size=(1280, 720),
        )
        # Усиление применяется фиксированным коэффициентом (без нормализации под общий RMS):
        raw = app.sounds.load_chess_sound("brilliant-witty-alian.mp3", gain=1.0)
        boosted = app.sounds.load_chess_sound("brilliant-witty-alian.mp3", gain=CHESS_VOICE_GAIN)
        assert raw is not None and boosted is not None
        a_raw = pygame.sndarray.array(raw).astype(np.float32)
        a_boost = pygame.sndarray.array(boosted).astype(np.float32)
        assert float(np.sqrt(np.mean(a_boost ** 2))) > float(np.sqrt(np.mean(a_raw ** 2))) * 1.4

        b = BattleScene(app, mode=MODE_ANYA)
        app.set_scene(b)
        b.state = "fight"
        b.invuln_timer = 999.0
        b.boss_attack_cd = 999.0
        b.tiktok_timer = 999.0
        b.player_pos.update(0.0, 0.0)
        assert b.trigger_attack("chess_game") is True
        pf = b._attack("chess_game")
        assert pf is not None
        atk: ChessAttack = pf["chess"]

        # Проверяем, что оба канала (голос и ход) останавливаются при уходе игрока далеко от доски:
        stop_calls = []
        orig_stop = app.sounds.stop_chess_audio

        def _spy_stop():
            stop_calls.append(1)
            return orig_stop()

        app.sounds.stop_chess_audio = _spy_stop
        b.player_pos.update(CHESS_DISMISS_DIST + 40.0, 0.0)
        app.step(1.0 / 60.0)
        assert atk.dismissed is True
        assert len(stop_calls) == 1
        assert app.sounds._chess_voice_ch is None
        assert app.sounds._chess_move_ch is None

        # После завершения fade-out атака полностью удаляется из `b.perfs`:
        for _ in range(int((DISMISS_FADE_DUR + 0.15) * 60)):
            app.step(1.0 / 60.0)
        assert b._attack("chess_game") is None

