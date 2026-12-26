# -*- coding: utf-8 -*-
"""Визуально-боевая шахматная атака Сергея на базе `python-chess`.

Сергей всегда играет за чёрных, белых фигур на доске нет.
Позиция каждый раз генерируется случайно, но правдоподобно (часть пешек отсутствует,
часть продвинута вперёд и при доходе до 1-й горизонтали превращается в ферзей).
Все ходы строго легальны (`board.legal_moves`), выполняются каждую секунду с медленной
анимацией скольжения, а поля предыдущего хода подсвечиваются в стиле chess.com.
"""
from __future__ import annotations

import math
import random
from typing import Callable, Optional

import chess
import pygame

from game.core.config import ARENA_SAFE_RADIUS, asset
from game.core.utils import draw_text

CHESS_DURATION = 15.0
MOVE_INTERVAL = 1.0
MOVE_ANIM_DUR = 0.62
CELL_SIZE = 80.0
BOARD_PX = int(CELL_SIZE * 8)
BOARD_MARGIN = 14
CHESS_PIECE_DMG = 6.0
CHESS_HIT_COOLDOWN = 0.9
CHESS_DISMISS_DIST = BOARD_PX * 1.50  # 960 px от центра доски: доску надо реально уйти (было 576 px)
SPAWN_FADE_DUR = 0.85
DESPAWN_FADE_DUR = 0.9
DISMISS_FADE_DUR = 0.45
INTRO_SOUND_MAX_DUR = 4.0

# Фиксированное усиление громкости (БЕЗ нормализации RMS между файлами!),
# чтобы шахматные мемы уверенно пробивались над остальными мемами (-18.2 dBFS),
# при этом сохраняя оригинальную относительную громкость и уважая настройки пользователя.
CHESS_INTRO_GAIN = 1.45
CHESS_VOICE_GAIN = 1.65
CHESS_MOVE_GAIN = 1.85

# Цвета chess.com
SQ_LIGHT = (235, 236, 208)
SQ_DARK = (115, 149, 82)
SQ_LAST_LIGHT = (245, 246, 130)
SQ_LAST_DARK = (185, 202, 67)
FRAME_COLOR = (44, 38, 32)
FRAME_BORDER = (104, 88, 66)
BRILLIANT_TEAL = (27, 172, 166)
PROMO_GOLD = (255, 210, 74)

# Спрайтшит assets/chess_pieces_16x16/pieces.png: 6x2 тайлов 16x16
# Ряд 0 = чёрные, ряд 1 = белые; колонки: K, Q, B, N, R, P
PIECE_COL = {
    chess.KING: 0,
    chess.QUEEN: 1,
    chess.BISHOP: 2,
    chess.KNIGHT: 3,
    chess.ROOK: 4,
    chess.PAWN: 5,
}

# Звуки в assets/memes/chess/
SOUND_INTRO = "gothamchess-11-bishops.mp3"
SOUND_MOVE = "chess-com-piece-move.mp3"
BRILLIANT_SOUNDS = (
    "brilliant-gothamchess.mp3",
    "brilliant-witty-alian.mp3",
    "chess-brilliant.mp3",
)
PIECE_SOUNDS = {
    chess.ROOK: "sacrifices-the-rook.mp3",
    chess.BISHOP: "the-bishop.mp3",
    chess.KNIGHT: "the-knight.mp3",
    chess.QUEEN: "the-queen.mp3",
}
BRILLIANT_CHANCE = 0.30

_SPRITE_CACHE: dict[tuple[int, bool, int], pygame.Surface] = {}


def _ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def _ease_in_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    if x < 0.5:
        return 4.0 * x * x * x
    return 1.0 - ((-2.0 * x + 2.0) ** 3) / 2.0


def load_piece_sprite(piece_type: int, is_black: bool = True, size: int = 64) -> Optional[pygame.Surface]:
    """Загружает и кэширует nearest-neighbor спрайт фигуры из `pieces.png`."""
    key = (int(piece_type), bool(is_black), int(size))
    if key in _SPRITE_CACHE:
        return _SPRITE_CACHE[key]
    sheet_path = asset("chess_pieces_16x16", "pieces.png")
    if not sheet_path.exists():
        return None
    sheet = pygame.image.load(str(sheet_path))
    if pygame.display.get_surface() is not None:
        sheet = sheet.convert_alpha()
    col = PIECE_COL.get(piece_type)
    if col is None:
        return None
    row = 0 if is_black else 1
    tile = pygame.Surface((16, 16), pygame.SRCALPHA)
    tile.blit(sheet, (0, 0), pygame.Rect(col * 16, row * 16, 16, 16))
    scaled = pygame.transform.scale(tile, (int(size), int(size)))
    _SPRITE_CACHE[key] = scaled
    return scaled


def generate_plausible_black_board(rng: random.Random) -> chess.Board:
    """Генерирует случайную правдоподобную позицию только из чёрных фигур.

    Сергей играет за чёрных, белых фигур на доске нет.
    Часть пешек отсутствует, часть продвинута ближе к 1-й горизонтали.
    """
    board = chess.Board(None)
    used: set[int] = set()

    def place(piece_type: int, candidates: list[int]) -> Optional[int]:
        free = [sq for sq in candidates if sq not in used]
        if not free:
            return None
        sq = rng.choice(free)
        board.set_piece_at(sq, chess.Piece(piece_type, chess.BLACK))
        used.add(sq)
        return sq

    # Король на типичных стартовых / рокировочных полях
    place(chess.KING, [chess.E8, chess.G8, chess.C8, chess.D8, chess.F8, chess.B8, chess.G7, chess.H8])

    # Ферзь (почти всегда есть)
    if rng.random() < 0.9:
        place(
            chess.QUEEN,
            [
                chess.D8, chess.E7, chess.D7, chess.C7, chess.B6,
                chess.F6, chess.D6, chess.E6, chess.A5, chess.H4,
            ],
        )

    # Ладьи (1–2)
    n_rooks = rng.choices([1, 2], weights=[0.28, 0.72], k=1)[0]
    rook_pool = [
        chess.A8, chess.H8, chess.F8, chess.C8, chess.D8, chess.E8,
        chess.A7, chess.D7, chess.E7, chess.F7, chess.B8,
    ]
    for _ in range(n_rooks):
        place(chess.ROOK, rook_pool)

    # Слоны (1–2, стараемся ставить разнопольных)
    n_bishops = rng.choices([1, 2], weights=[0.30, 0.70], k=1)[0]
    light_b_pool = [chess.F8, chess.E7, chess.D6, chess.C5, chess.B4, chess.G7, chess.H6, chess.A6]
    dark_b_pool = [chess.C8, chess.D7, chess.E6, chess.F5, chess.G4, chess.B7, chess.A5, chess.B5]
    if n_bishops == 2:
        place(chess.BISHOP, light_b_pool)
        place(chess.BISHOP, dark_b_pool)
    else:
        place(chess.BISHOP, light_b_pool + dark_b_pool)

    # Кони (1–2)
    n_knights = rng.choices([1, 2], weights=[0.30, 0.70], k=1)[0]
    knight_pool = [
        chess.B8, chess.G8, chess.C6, chess.F6, chess.D7, chess.E7,
        chess.H5, chess.A6, chess.F4, chess.E5, chess.D5, chess.G5,
    ]
    for _ in range(n_knights):
        place(chess.KNIGHT, knight_pool)

    # Пешки: 4–7 штук (некоторых нет, часть продвинута вплоть до 2-го ранга для превращений!)
    files = list(range(8))
    rng.shuffle(files)
    n_pawns = rng.randint(4, 7)
    chosen_files = sorted(files[:n_pawns])
    # 1–2 пешки гарантированно достаточно продвинуты, чтобы красиво шагать к превращению
    advanced_count = min(len(chosen_files), rng.randint(1, 2))
    advanced_files = set(rng.sample(chosen_files, k=advanced_count))
    for f in chosen_files:
        if f in advanced_files:
            ranks = [1, 2, 3]  # 0-based: 1 = 2-й ранг, 2 = 3-й, 3 = 4-й
            weights = [0.35, 0.40, 0.25]
        else:
            ranks = [6, 5, 4, 3]  # 7-й, 6-й, 5-й, 4-й ранги
            weights = [0.36, 0.32, 0.22, 0.10]
        free = [chess.square(f, r) for r in ranks if chess.square(f, r) not in used]
        if free:
            w = weights[: len(free)]
            sq = rng.choices(free, weights=w, k=1)[0]
            board.set_piece_at(sq, chess.Piece(chess.PAWN, chess.BLACK))
            used.add(sq)

    board.turn = chess.BLACK
    # Подстраховка: если вдруг ходов нет, ставим коня на свободную центральную клетку.
    if not any(board.legal_moves):
        place(chess.KNIGHT, [chess.E5, chess.D5, chess.C6, chess.F6])
        board.turn = chess.BLACK
    return board


def pick_black_move(
    board: chess.Board,
    rng: random.Random,
    last_move: Optional[chess.Move] = None,
) -> Optional[chess.Move]:
    """Выбирает легальный ход чёрных; пешки на 1-й горизонтали превращаются только в ферзя."""
    board.turn = chess.BLACK
    raw_moves = list(board.legal_moves)
    if not raw_moves:
        return None
    # Если есть превращения — оставляем только превращение в ферзя.
    moves = [m for m in raw_moves if m.promotion in (None, chess.QUEEN)]
    if not moves:
        moves = raw_moves

    weights: list[float] = []
    for m in moves:
        piece = board.piece_at(m.from_square)
        pt = piece.piece_type if piece else chess.PAWN
        if m.promotion == chess.QUEEN:
            w = 6.5
        elif pt == chess.PAWN:
            to_rank = chess.square_rank(m.to_square)
            w = 2.6 if to_rank <= 2 else 1.85
        elif pt in (chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.QUEEN):
            w = 1.4
        else:  # KING
            w = 0.45
        # Не мотаемся туда-обратно одной фигурой, если есть другие ходы.
        if last_move is not None and m.from_square == last_move.to_square and m.to_square == last_move.from_square:
            w *= 0.15
        weights.append(w)

    return rng.choices(moves, weights=weights, k=1)[0]


def choose_move_sound(piece_type: int, rng: random.Random) -> tuple[Optional[str], bool]:
    """Выбирает мем-озвучку хода: 30% «Блестящий ход», 70% по фигуре.

    Возвращает `(filename_or_None, is_brilliant)`.
    """
    if rng.random() < BRILLIANT_CHANCE:
        return rng.choice(BRILLIANT_SOUNDS), True
    return PIECE_SOUNDS.get(piece_type), False


def square_to_board_xy(sq: int) -> tuple[float, float]:
    """Центр клетки в локальных координатах доски (0..BOARD_PX, 0..BOARD_PX).

    Вид сверху со стороны чёрных? Оставим классическую ориентацию a1 снизу-слева,
    чтобы продвижение чёрных пешек шло красиво сверху вниз к 1-й горизонтали!
    """
    file_idx = chess.square_file(sq)
    rank_idx = chess.square_rank(sq)
    x = (file_idx + 0.5) * CELL_SIZE
    y = (7 - rank_idx + 0.5) * CELL_SIZE
    return x, y


class ChessAttack:
    """Активная шахматная доска 8×8 во время атаки Сергея."""

    def __init__(
        self,
        anchor: pygame.Vector2,
        rng: random.Random,
        duration: float = CHESS_DURATION,
    ) -> None:
        self.t: float = 0.0
        self.dur: float = float(duration)
        self.rng = rng
        # Чуть ограничиваем центр доски, чтобы большая часть оставалась на круглой арене.
        max_anchor = max(120.0, ARENA_SAFE_RADIUS - BOARD_PX * 0.30)
        self.anchor = pygame.Vector2(anchor)
        if self.anchor.length() > max_anchor:
            self.anchor.scale_to_length(max_anchor)

        self.board: chess.Board = generate_plausible_black_board(rng)
        self.last_move: Optional[chess.Move] = None
        self.active_move: Optional[chess.Move] = None
        self.active_piece_type: int = chess.PAWN
        self.anim_t: float = 0.0
        self.move_timer: float = MOVE_INTERVAL
        self.moves_made: int = 0
        self.move_history: list[tuple[chess.Move, int, bool, bool]] = []  # (move, piece_type, brilliant, promoted)

        self.brilliant_badge: Optional[tuple[int, float]] = None  # (square, remaining_time)
        self.promo_badge: Optional[tuple[int, float]] = None      # (square, remaining_time)
        self.post_land_sq: Optional[int] = None
        self.post_land_t: float = 0.0
        self.hit_cooldown: float = 0.0
        self.dismissed: bool = False
        self.dismiss_t: float = 0.0
        self.last_sound_event: Optional[tuple[str, Optional[str], bool]] = None  # (move_snd, voice_snd, brilliant)
        self._board_surface: Optional[pygame.Surface] = None
        self._last_move_rendered: Optional[chess.Move] = None
        # Кэши отрисовки (только производительность, вид не меняется):
        self._static_key: Optional[tuple] = None
        self._static_surface: Optional[pygame.Surface] = None
        self._shadow_key: Optional[tuple] = None
        self._shadow_surface: Optional[pygame.Surface] = None
        self._intro_played: bool = False

    def start_audio(self, sounds) -> None:
        if sounds is None or self._intro_played:
            return
        self._intro_played = True
        sounds.play_chess_sound(
            SOUND_INTRO,
            volume=1.0,
            category="meme",
            max_duration=INTRO_SOUND_MAX_DUR,
            gain=CHESS_INTRO_GAIN,
            is_voice=True,
        )

    def stop(self, sounds) -> None:
        if sounds is not None and hasattr(sounds, "stop_chess_audio"):
            sounds.stop_chess_audio()

    def alpha_factor(self) -> float:
        if self.dismissed:
            return max(0.0, _ease_out_cubic(1.0 - self.dismiss_t / max(0.01, DISMISS_FADE_DUR)))
        if self.t < SPAWN_FADE_DUR:
            return _ease_out_cubic(self.t / max(0.01, SPAWN_FADE_DUR))
        rem = self.dur - self.t
        if rem < DESPAWN_FADE_DUR:
            return _ease_out_cubic(rem / max(0.01, DESPAWN_FADE_DUR))
        return 1.0

    def scale_factor(self) -> float:
        if self.dismissed:
            return 0.94 + 0.06 * max(0.0, 1.0 - self.dismiss_t / max(0.01, DISMISS_FADE_DUR))
        if self.t < SPAWN_FADE_DUR:
            return 0.90 + 0.10 * _ease_out_cubic(self.t / max(0.01, SPAWN_FADE_DUR))
        rem = self.dur - self.t
        if rem < DESPAWN_FADE_DUR:
            return 0.96 + 0.04 * _ease_out_cubic(rem / max(0.01, DESPAWN_FADE_DUR))
        return 1.0

    def _board_top_left(self) -> pygame.Vector2:
        return pygame.Vector2(self.anchor.x - BOARD_PX * 0.5, self.anchor.y - BOARD_PX * 0.5)

    def active_piece_world_pos(self) -> Optional[pygame.Vector2]:
        if self.active_move is None:
            return None
        p = _ease_in_out_cubic(self.anim_t / max(0.01, MOVE_ANIM_DUR))
        x0, y0 = square_to_board_xy(self.active_move.from_square)
        x1, y1 = square_to_board_xy(self.active_move.to_square)
        tl = self._board_top_left()
        return pygame.Vector2(tl.x + x0 + (x1 - x0) * p, tl.y + y0 + (y1 - y0) * p)

    def _execute_next_move(self, sounds) -> None:
        move = pick_black_move(self.board, self.rng, self.last_move)
        if move is None:
            return
        piece = self.board.piece_at(move.from_square)
        piece_type = piece.piece_type if piece else chess.PAWN
        promoted = move.promotion == chess.QUEEN

        # Применяем ход на доске python-chess (всегда оставляя ход за чёрными).
        self.board.push(move)
        self.board.turn = chess.BLACK

        self.last_move = move
        self.active_move = move
        self.active_piece_type = piece_type
        self.anim_t = 0.0
        self.moves_made += 1

        voice_snd, is_brilliant = choose_move_sound(piece_type, self.rng)
        self.move_history.append((move, piece_type, is_brilliant, promoted))
        if is_brilliant:
            self.brilliant_badge = (move.to_square, 1.35)
        if promoted:
            self.promo_badge = (move.to_square, 1.8)

        self.last_sound_event = (SOUND_MOVE, voice_snd, is_brilliant)
        if sounds is not None and hasattr(sounds, "play_chess_sound"):
            sounds.play_chess_sound(
                SOUND_MOVE,
                volume=1.0,
                category="sfx",
                gain=CHESS_MOVE_GAIN,
                is_voice=False,
            )
            if voice_snd is not None:
                # Фиксированный буст без нормализации RMS — громче остальных мемов,
                # с полным сохранением оригинального баланса и настроек пользователя.
                sounds.play_chess_sound(
                    voice_snd,
                    volume=1.0,
                    category="meme",
                    gain=CHESS_VOICE_GAIN,
                    is_voice=True,
                )

    def update(
        self,
        dt: float,
        player_pos: pygame.Vector2,
        sounds,
        on_hit_player: Optional[Callable[[float, str], None]] = None,
    ) -> bool:
        """Обновляет атаку. Возвращает `True`, пока доска активна."""
        self.t += dt
        # Если игрок отошёл далеко от доски — сразу гасим звуки и плавно убираем доску!
        if not self.dismissed and player_pos.distance_to(self.anchor) >= CHESS_DISMISS_DIST:
            self.dismissed = True
            self.dismiss_t = 0.0
            self.stop(sounds)
        if self.dismissed:
            self.dismiss_t += dt
            return self.dismiss_t < DISMISS_FADE_DUR

        if self.hit_cooldown > 0.0:
            self.hit_cooldown = max(0.0, self.hit_cooldown - dt)
        if self.brilliant_badge is not None:
            sq, rem = self.brilliant_badge
            rem -= dt
            self.brilliant_badge = (sq, rem) if rem > 0.0 else None
        if self.promo_badge is not None:
            sq, rem = self.promo_badge
            rem -= dt
            self.promo_badge = (sq, rem) if rem > 0.0 else None
        if self.post_land_t > 0.0:
            self.post_land_t = max(0.0, self.post_land_t - dt)
            if self.post_land_t <= 0.0:
                self.post_land_sq = None

        # Скольжение текущей фигуры
        if self.active_move is not None:
            self.anim_t += dt
            if self.anim_t >= MOVE_ANIM_DUR:
                self.post_land_sq = self.active_move.to_square
                self.post_land_t = 0.16
                self.active_move = None
                self.anim_t = 0.0

        # Делаем новый ход каждую секунду (кроме самого конца растворения)
        if self.t < self.dur - DESPAWN_FADE_DUR * 0.65:
            self.move_timer -= dt
            if self.move_timer <= 0.0:
                self.move_timer += MOVE_INTERVAL
                if self.active_move is None:
                    self._execute_next_move(sounds)

        # Символический маленький урон при попадании под движущуюся / приземляющуюся фигуру
        if on_hit_player is not None and self.hit_cooldown <= 0.0 and self.alpha_factor() > 0.5:
            danger_pos = self.active_piece_world_pos()
            if danger_pos is None and self.post_land_sq is not None:
                lx, ly = square_to_board_xy(self.post_land_sq)
                tl = self._board_top_left()
                danger_pos = pygame.Vector2(tl.x + lx, tl.y + ly)
            if danger_pos is not None and danger_pos.distance_to(player_pos) <= 38.0:
                self.hit_cooldown = CHESS_HIT_COOLDOWN
                on_hit_player(CHESS_PIECE_DMG, "chess_game")

        return self.t < self.dur

    def _build_board_surface(self, fonts) -> pygame.Surface:
        if self._board_surface is not None and self._last_move_rendered == self.last_move:
            return self._board_surface
        total = BOARD_PX + BOARD_MARGIN * 2
        s = pygame.Surface((total, total), pygame.SRCALPHA)

        # Мягкая рамка и объёмный край в стиле деревянной доски chess.com
        pygame.draw.rect(s, (*FRAME_COLOR, 240), (0, 0, total, total), border_radius=12)
        pygame.draw.rect(s, (*FRAME_BORDER, 245), (0, 0, total, total), width=3, border_radius=12)

        cs = int(CELL_SIZE)
        ox = BOARD_MARGIN
        oy = BOARD_MARGIN
        lm_from = self.last_move.from_square if self.last_move is not None else -1
        lm_to = self.last_move.to_square if self.last_move is not None else -1

        coord_font = fonts.current(13, bold=True) if fonts is not None else None
        for r_draw in range(8):
            rank_idx = 7 - r_draw  # 0-based: 7 вверху, 0 внизу
            for file_idx in range(8):
                sq = chess.square(file_idx, rank_idx)
                is_light = (file_idx + rank_idx) % 2 == 1
                if sq == lm_from or sq == lm_to:
                    col = SQ_LAST_LIGHT if is_light else SQ_LAST_DARK
                else:
                    col = SQ_LIGHT if is_light else SQ_DARK
                rx = ox + file_idx * cs
                ry = oy + r_draw * cs
                pygame.draw.rect(s, (*col, 255), (rx, ry, cs, cs))

                if coord_font is not None:
                    text_col = (84, 114, 58) if is_light else (244, 246, 224)
                    if file_idx == 0:
                        draw_text(s, coord_font, str(rank_idx + 1), (rx + 5, ry + 3), text_col)
                    if r_draw == 7:
                        draw_text(s, coord_font, "abcdefgh"[file_idx], (rx + cs - 13, ry + cs - 18), text_col)

        # Тонкая внутренняя окантовка поля
        pygame.draw.rect(s, (30, 26, 22, 220), (ox, oy, BOARD_PX, BOARD_PX), width=2)
        self._board_surface = s
        self._last_move_rendered = self.last_move
        return s

    def _static_layer(self, fonts, moving_to: int) -> pygame.Surface:
        """Доска + неподвижные фигуры (кроме той, что сейчас скользит). Пересобирается только при ходе."""
        key = (self.board.fen(), moving_to)
        if self._static_surface is not None and self._static_key == key:
            return self._static_surface
        board_surf = self._build_board_surface(fonts)
        full = board_surf.copy()
        ox = BOARD_MARGIN
        oy = BOARD_MARGIN
        # Целочисленный масштаб 4x от 16x16 = 64x64 — идеально чёткий пиксель-арт!
        piece_size = 64
        for sq in chess.SQUARES:
            if sq == moving_to:
                continue  # рисуем поверх, плавно скользящей!
            piece = self.board.piece_at(sq)
            if piece is None:
                continue
            sp = load_piece_sprite(piece.piece_type, is_black=(piece.color == chess.BLACK), size=piece_size)
            if sp is None:
                continue
            lx, ly = square_to_board_xy(sq)
            # Мягкая тень под фигурой
            pygame.draw.ellipse(full, (20, 24, 16, 95), (int(ox + lx - 22), int(oy + ly + 19), 44, 13))
            full.blit(sp, sp.get_rect(center=(int(ox + lx), int(oy + ly - 2))))
        self._static_key = key
        self._static_surface = full
        self._mult_surface = None
        return full

    def _composed_fade(self, raw: pygame.Surface, scale: float, base_alpha: int) -> pygame.Surface:
        """Готовая доска для фазы появления/исчезновения: масштаб + прозрачность, с кэшем.

        Шаги: масштаб 0.01, прозрачность 8 — за фазу получается десяток готовых кадров вместо
        пересчёта (масштаб + умножение альфы по всей доске) на каждом кадре.
        """
        qs = int(round(scale * 100))
        qa = min(255, int(round(base_alpha / 8.0)) * 8)
        key = (self._static_key, id(raw))
        cache = getattr(self, "_composed_cache", None)
        if cache is None or getattr(self, "_composed_key", None) != key:
            cache = {}
            self._composed_cache = cache
            self._composed_key = key
        hit = cache.get((qs, qa))
        if hit is not None:
            return hit
        base = self._scaled_raw(raw, qs / 100.0)
        if qa < 255:
            base = base.copy()
            base.fill((255, 255, 255, qa), special_flags=pygame.BLEND_RGBA_MULT)
        if len(cache) >= 16:
            cache.clear()
        cache[(qs, qa)] = base
        return base

    def _scaled_raw(self, raw: pygame.Surface, scale: float) -> pygame.Surface:
        """Доска, смасштабированная до шага 0.005 (кэш сбрасывается при смене статичного слоя)."""
        q = int(round(scale * 200))
        key = (self._static_key, id(raw))
        if getattr(self, "_scaled_key", None) != key:
            self._scaled_cache = {}
            self._scaled_key = key
        cache = self._scaled_cache
        s = cache.get(q)
        if s is None:
            sq = q / 200.0
            tw = max(1, int(round(raw.get_width() * sq)))
            th = max(1, int(round(raw.get_height() * sq)))
            s = pygame.transform.smoothscale(raw, (tw, th))
            if len(cache) >= 48:
                cache.clear()
            cache[q] = s
        return s

    def _static_mult(self, raw: pygame.Surface, alpha: int) -> pygame.Surface:
        """Статичный слой, уже умноженный на общую прозрачность доски (один раз на пересборку)."""
        m = getattr(self, "_mult_surface", None)
        if m is None or self._mult_alpha != alpha:
            m = raw.copy()
            m.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
            self._mult_surface = m
            self._mult_alpha = alpha
        return m

    def _dyn_rect(self, ox: int, oy: int) -> Optional[pygame.Rect]:
        """Прямоугольник на доске, где рисуются движущаяся фигура, её тень и бейджи (с запасом)."""
        sqs = []
        if self.active_move is not None:
            sqs += [self.active_move.from_square, self.active_move.to_square]
        if self.brilliant_badge is not None:
            sqs.append(self.brilliant_badge[0])
        if self.promo_badge is not None:
            sqs.append(self.promo_badge[0])
        if not sqs:
            return None
        rects = []
        pad = 72
        for sq in sqs:
            lx, ly = square_to_board_xy(sq)
            cx, cy = int(ox + lx), int(oy + ly)
            rects.append(pygame.Rect(cx - 40 - pad, cy - 40 - pad, 80 + 2 * pad, 80 + 2 * pad))
        return rects[0].unionall(rects[1:]) if len(rects) > 1 else rects[0]

    def _shadow_for(self, w: int, h: int, radius: int, a: int) -> pygame.Surface:
        key = (w, h, radius, a)
        sc = getattr(self, "_shadow_cache", None)
        if sc is None:
            sc = self._shadow_cache = {}
        hit = sc.get(key)
        if hit is not None:
            self._shadow_surface = hit
            self._shadow_key = key
            return hit
        if len(sc) >= 24:
            sc.clear()
        if self._shadow_surface is None or self._shadow_key != key:
            sh = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(sh, (10, 14, 10, a), sh.get_rect(), border_radius=radius)
            sc[key] = sh
            self._shadow_key = key
            self._shadow_surface = sh
        return self._shadow_surface

    def draw(self, surf: pygame.Surface, cam, fonts) -> None:
        alpha = self.alpha_factor()
        if alpha <= 0.01:
            return
        scale = self.scale_factor() * float(cam.zoom)
        cx, cy = cam.world_to_screen_xy(self.anchor.x, self.anchor.y)

        # Прозрачность квантуем шагом 8: одинаковые значения попадают в кэши, а не пересчитываются каждый кадр.
        base_alpha = min(255, int(round(234 * alpha / 8.0)) * 8)  # чуть плотнее, чтобы огромная доска хорошо читалась
        ox = BOARD_MARGIN
        oy = BOARD_MARGIN
        # Целочисленный масштаб 4x от 16x16 = 64x64 — идеально чёткий пиксель-арт!
        piece_size = 64
        moving_to = self.active_move.to_square if self.active_move is not None else -1

        # 1–2. Доска 8×8 и неподвижные фигуры — из кэша.
        # Быстрый путь (масштаб 1, прозрачность доски < 255): берём кэш, уже умноженный на прозрачность,
        # и только в прямоугольнике динамики восстанавливаем «сырые» пиксели, рисуем поверх и умножаем
        # лишь его. Результат побитно совпадает с умножением всей доски, без полного прохода каждый кадр.
        raw = self._static_layer(fonts, moving_to)
        fast = abs(scale - 1.0) <= 0.004 and base_alpha < 255
        dyn = None
        # Появление/исчезновение без движущейся фигуры: масштабируем кэшированную доску (шаг 0.005),
        # а не копируем и масштабируем её заново на каждом кадре (это и давало просадку до 30 FPS).
        simple = self.active_move is None and self.brilliant_badge is None and self.promo_badge is None
        scaled_done = False
        if simple and not fast and abs(scale - 1.0) > 0.004:
            full = self._composed_fade(raw, scale, base_alpha)
            scaled_done = True
        elif fast:
            # Без движущихся фигур и бейджей кэш уже готов — копировать всю доску на каждом кадре не нужно.
            overlay = self.active_move is not None or self.brilliant_badge is not None or self.promo_badge is not None
            full = self._static_mult(raw, base_alpha)
            if overlay:
                full = full.copy()
            dyn = self._dyn_rect(ox, oy) if overlay else None
            if dyn is not None:
                dyn = dyn.clip(full.get_rect())
                if dyn.w > 0 and dyn.h > 0:
                    region = raw.subsurface(dyn).copy()
                    full.fill((0, 0, 0, 0), dyn)
                    full.blit(region, dyn.topleft, special_flags=pygame.BLEND_RGBA_ADD)  # точная копия сырых пикселей
                else:
                    dyn = None
        else:
            full = raw.copy()

        # 3. Активно движущаяся фигура (скольжение + красивый «подъём», у коня — дуга!)
        if self.active_move is not None:
            p_lin = max(0.0, min(1.0, self.anim_t / max(0.01, MOVE_ANIM_DUR)))
            p = _ease_in_out_cubic(p_lin)
            x0, y0 = square_to_board_xy(self.active_move.from_square)
            x1, y1 = square_to_board_xy(self.active_move.to_square)
            lx = x0 + (x1 - x0) * p
            ly = y0 + (y1 - y0) * p
            # Высота подъёма (конь прыгает выше остальных!)
            arc = math.sin(p_lin * math.pi)
            lift = arc * (26.0 if self.active_piece_type == chess.KNIGHT else 12.0)
            dest_piece = self.board.piece_at(self.active_move.to_square)
            # До самого приземления пешка выглядит пешкой, а потом превращается в ферзя!
            draw_pt = (
                self.active_piece_type
                if (self.active_move.promotion is not None and p_lin < 0.85)
                else (dest_piece.piece_type if dest_piece else self.active_piece_type)
            )
            sp = load_piece_sprite(draw_pt, is_black=True, size=int(piece_size * (1.0 + 0.08 * arc)))
            if sp is not None:
                # Тень остаётся на полу доски и чуть расширяется в прыжке
                sh_w = int(44 + 14 * arc)
                sh_h = int(13 + 5 * arc)
                pygame.draw.ellipse(full, (16, 20, 12, int(110 - 30 * arc)), (int(ox + lx - sh_w // 2), int(oy + ly + 19), sh_w, sh_h))
                full.blit(sp, sp.get_rect(center=(int(ox + lx), int(oy + ly - 2 - lift))))

        # 4. Бейдж «!!» при блестящем ходе (как на chess.com!)
        if self.brilliant_badge is not None and fonts is not None:
            bsq, brem = self.brilliant_badge
            blx, bly = square_to_board_xy(bsq)
            pop = min(1.0, (1.35 - brem) / 0.18) if brem > 1.15 else 1.0
            r_badge = max(9, int(15 * (0.7 + 0.35 * _ease_out_cubic(pop))))
            bx = int(ox + blx + CELL_SIZE * 0.30)
            by = int(oy + bly - CELL_SIZE * 0.30)
            pygame.draw.circle(full, (255, 255, 255, 240), (bx, by), r_badge + 2)
            pygame.draw.circle(full, (*BRILLIANT_TEAL, 255), (bx, by), r_badge)
            draw_text(full, fonts.current(13, bold=True), "!!", (bx, by - 1), (255, 255, 255), anchor="center")

        # 5. Бейдж превращения пешки в ферзя «=Q»
        if self.promo_badge is not None and fonts is not None:
            psq, prem = self.promo_badge
            plx, ply = square_to_board_xy(psq)
            pulse = 0.5 + 0.5 * math.sin(self.t * 16.0)
            px = int(ox + plx)
            py = int(oy + ply - CELL_SIZE * 0.52 - (1.8 - prem) * 10.0)
            pygame.draw.circle(full, (*PROMO_GOLD, int(120 + 80 * pulse)), (int(ox + plx), int(oy + ply)), int(CELL_SIZE * 0.46), width=3)
            draw_text(full, fonts.current(17, bold=True), "=Q!", (px, py), PROMO_GOLD, anchor="center", outline=2)

        if abs(scale - 1.0) > 0.004 and not scaled_done:
            tw = max(1, int(round(full.get_width() * scale)))
            th = max(1, int(round(full.get_height() * scale)))
            full = pygame.transform.smoothscale(full, (tw, th))
        # Общая прозрачность доски: умножение альфы (set_alpha на SRCALPHA в проекте запрещён).
        if scaled_done:
            pass                        # масштаб и прозрачность уже применены в _composed_fade
        elif fast:
            if dyn is not None:
                full.fill((255, 255, 255, base_alpha), dyn, special_flags=pygame.BLEND_RGBA_MULT)
        elif base_alpha < 255:
            full.fill((255, 255, 255, base_alpha), special_flags=pygame.BLEND_RGBA_MULT)

        # Тёмная мягкая тень под всей доской на траве (поверхность кэшируется)
        sh_rect = full.get_rect(center=(int(cx), int(cy + 10 * scale)))
        shadow = self._shadow_for(sh_rect.width, sh_rect.height, max(6, int(14 * scale)), (int(90 * alpha) // 8) * 8)
        surf.blit(shadow, sh_rect)
        surf.blit(full, full.get_rect(center=(int(cx), int(cy))))
