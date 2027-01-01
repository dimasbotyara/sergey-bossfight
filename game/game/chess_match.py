# -*- coding: utf-8 -*-
"""Партия в шахматы с Алексеем Навальным (магазин Дня 3, вход из главного меню).

Механика: димас играет белыми, Алексей Навальный — чёрными, ходы за него
делает скачанный `assets/stockfish-lite/` (UCI-протокол) через `python-chess`.
Сила задаётся ПО СЛОЖНОСТИ (CHESS_DIFFICULTIES, выбор — кнопки на доске):
глубина поиска (0 = движок не ищет вовсе, ходит запасной слабый игрок),
шанс случайного «зевка» («иногда поддаётся») и выплата за победу
(поражение/ничья от сложности не зависят). Базовый Skill Level хендшейка
— CHESS_ENGINE_ELO (~400). Если движок не запустился (нет бинарника,
сломан, завис) — работает тот же запасной игрок: жадный одноплиевый
сборщик материала (ловит зевающие фигуры, но ничего не видит дальше одного
хода — слабый, но не suicidal-пушер).

Доска рисуется строго в заданных цветах: белые поля #b4b4b4, чёрные #7c7c7c
(см. CHESS_SQUARE_LIGHT/DARK в config.py). Фигуры — спрайтшит из боевой
шахматной атаки Сергея (`chess_attack.load_piece_sprite`).

Награды платит сам Навальный: победа — по выбранной на доске сложности
(win_reward в CHESS_DIFFICULTIES; на «Нормально» — как победа над Сергеем на
«Прогулке»), а поражение и ничья/пат — гораздо меньше и от сложности не
зависят (CHESS_LOSS_REWARD / CHESS_DRAW_REWARD). Сдача и выход из
незавершённой партии монет не дают.
"""
from __future__ import annotations

import os
import atexit
import queue
import random
import subprocess
import sys
import threading
import time

import chess
import pygame

from game.core.config import (ASSETS_DIR, CHESS_DEFAULT_DIFFICULTY,
                              CHESS_DIFFICULTIES, CHESS_DRAW_REWARD,
                              CHESS_ENGINE_ELO, CHESS_LOSS_REWARD,
                              CHESS_SQUARE_DARK, CHESS_SQUARE_LIGHT, COIN_RED)
from game.core.utils import draw_round_panel, draw_text
from game.ui.widgets import current_theme

# Кегли Pixeloid (см. PX_* в day3.py): 9 / 18 / 27 — родная сетка.
PX_SMALL = 9
PX_BODY = 18
PX_TITLE = 27

# Рамка доски — цвета из боевой шахматной атаки (chess.com-стиль).
FRAME_COLOR = (44, 38, 32)
FRAME_BORDER = (104, 88, 66)
HIGHLIGHT_LAST = (246, 246, 105, 110)   # подсветка предыдущего хода
HIGHLIGHT_SEL = (30, 160, 90, 130)      # выбранная фигура
DOT_LEGAL = (46, 42, 40)                # точки легальных ходов
CHECK_COLOR = (214, 48, 34, 170)        # король под шахом

PIECE_VALUES = {
    chess.PAWN: 1.0,
    chess.KNIGHT: 3.0,
    chess.BISHOP: 3.0,
    chess.ROOK: 5.0,
    chess.QUEEN: 9.0,
    chess.KING: 0.0,
}

FALLBACK_MOVE_TOKEN = "__fallback__"    # маркер «ход за запасного игрока»


def chess_difficulty_key(raw=None) -> str:
    """Нормализуем ключ сложности; неизвестный считаем «Нормально»."""
    key = str(raw or CHESS_DEFAULT_DIFFICULTY)
    return key if key in CHESS_DIFFICULTIES else CHESS_DEFAULT_DIFFICULTY


def chess_reward_for(outcome: str | None, difficulty=None) -> int:
    """Монеты Навального за итог партии; сдача/выход (None) не платятся.

    Победа платится по выбранной сложности (difficulty — dict из
    CHESS_DIFFICULTIES); поражение и ничья от сложности НЕ зависят.
    """
    if outcome == "win":
        diff = difficulty if isinstance(difficulty, dict) \
            else CHESS_DIFFICULTIES[chess_difficulty_key(None)]
        return int(diff.get("win_reward", 0))
    if outcome == "draw":
        return int(CHESS_DRAW_REWARD)
    if outcome == "loss":
        return int(CHESS_LOSS_REWARD)
    return 0


# ---------------------------------------------------------------------------
# Движок: UCI-обёртка над stockfish-lite
# ---------------------------------------------------------------------------

def _default_engine_binary() -> str | None:
    """Путь к скачанному stockfish-lite для текущей ОС (или None)."""
    name = "stockfish-lite.exe" if sys.platform.startswith("win") else "stockfish-lite"
    path = ASSETS_DIR / "stockfish-lite" / name
    return str(path) if path.exists() else None


def _engine_popen_kwargs() -> dict:
    """Скрыть консольное окно движка на Windows.

    `stockfish-lite.exe` — консольный процесс, и в оконной PyInstaller-сборке
    без `CREATE_NO_WINDOW` Windows открывает пустое чёрное окно консоли при
    каждом старте партии. На Linux/macOS флаг не нужен и не передаётся.
    """
    if sys.platform.startswith("win"):
        return {"creationflags": int(getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000))}
    return {}


def parse_uci_options(lines) -> dict[str, str]:
    """`option name X type ...` из вывода `uci` -> {имя: спека после `type`}.

    Имя опции может содержать пробелы («Skill Level»), поэтому отделяем его
    по первому ` type `, а не по первому пробелу.
    """
    out: dict[str, str] = {}
    for raw in lines or []:
        line = str(raw).strip()
        if not line.startswith("option name "):
            continue
        rest = line[len("option name "):]
        name, sep, tail = rest.partition(" type ")
        if not sep:
            continue
        out[name] = tail.strip()
    return out


def _spin_range(spec: str) -> tuple[int, int]:
    """min/max спин-опции UCI (`type spin default 1320 min 1320 max 3190`)."""
    mn = mx = 0
    tokens = str(spec).split()
    for i, token in enumerate(tokens):
        if token == "min" and i + 1 < len(tokens):
            try:
                mn = int(tokens[i + 1])
            except (TypeError, ValueError):
                mn = 0
        elif token == "max" and i + 1 < len(tokens):
            try:
                mx = int(tokens[i + 1])
            except (TypeError, ValueError):
                mx = 0
    return mn, mx


def choose_engine_config(options: dict[str, str], elo: int) -> list[str]:
    """Настройки UCI под желаемый Эло (setoption-строки для хендшейка).

    Глубину поиска конфиг НЕ задаёт: она приходит с каждой задачей из
    выбранной на доске сложности (easy=0 — поиск выключен вовсе).
    UCI_Elo у настоящих сборок Stockfish начинается с 1320, поэтому для
    ~400 Эло берём низкий Skill Level (шум на выборе хода); если же сборка
    умеет тянуть желаемый Эло напрямую — включаем UCI_LimitStrength.
    """
    lines: list[str] = []
    elo_spec = options.get("UCI_Elo")
    if elo_spec:
        mn, mx = _spin_range(elo_spec)
        if mn <= elo <= max(mx, mn):
            lines.append("setoption name UCI_LimitStrength value true")
            lines.append(f"setoption name UCI_Elo value {int(elo)}")
            return lines
    if "Skill Level" in options:
        # Эло -> Skill Level (0..20): слабые уровни не поддаются нарочно,
        # а просто чаще выбирают не самый сильный ход из кандидатов.
        if elo <= 600:
            skill = 1
        elif elo <= 900:
            skill = 3
        elif elo <= 1300:
            skill = 6
        else:
            skill = 10
        lines.append(f"setoption name Skill Level value {skill}")
    return lines


class ChessEngine:
    """UCI-движок в отдельном потоке: handshake + очередь задач поиска.

    Поток сам делает `uci`-handshake, настройку ослабления и обрабатывает
    задачи поиска; главный цикл игры только кладёт задачи (`submit`) и
    опрашивает результаты (`poll`). Так даже задумавшийся движок не фризит
    кадр, а упавший бинарник не ломает партию — включается запасной игрок.
    """

    def __init__(self, binary: str | None = None, *, elo: int = CHESS_ENGINE_ELO,
                 rng: random.Random | None = None) -> None:
        self.elo = int(elo)
        self.binary = binary if binary is not None else _default_engine_binary()
        self.rng = rng or random.Random()
        self.options: dict[str, str] = {}
        self._proc: subprocess.Popen | None = None
        self._lines: queue.Queue = queue.Queue()
        self._jobs: queue.Queue = queue.Queue()
        self._results: queue.Queue = queue.Queue()
        self._worker: threading.Thread | None = None
        self._alive = threading.Event()
        self._ready = threading.Event()
        self.failed = False

    # --- жизненный цикл -----------------------------------------------------
    @property
    def available(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    @property
    def ready(self) -> bool:
        return self._ready.is_set() and self.available

    def start(self) -> bool:
        """Запустить процесс+поток. False — движка нет, играй запасным."""
        if self._worker is not None:
            return self.ready
        if not self.binary or not os.path.isfile(self.binary):
            self.failed = True
            return False
        try:
            self._proc = subprocess.Popen(
                [self.binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, text=True, bufsize=1,
                **_engine_popen_kwargs(),
            )
        except (OSError, ValueError):
            self._proc = None
            self.failed = True
            return False
        self._alive.set()
        reader = threading.Thread(target=self._reader_loop, daemon=True,
                                  name="chess-engine-reader")
        reader.start()
        self._worker = threading.Thread(target=self._worker_loop, daemon=True,
                                        name="chess-engine")
        self._worker.start()
        return True

    def quit(self) -> None:
        """Остановить поток и процесс (без ожидания дольше пары секунд)."""
        self._alive.clear()
        try:
            self._jobs.put_nowait(None)
        except Exception:
            pass
        if self.available:
            try:
                self._send("quit")
            except Exception:
                pass
        worker = self._worker
        self._worker = None
        self._ready.clear()
        if worker is not None:
            worker.join(timeout=2.0)
        proc = self._proc
        if proc is not None:
            self._proc = None
            try:
                proc.terminate()
            except Exception:
                pass
            try:
                proc.wait(timeout=1.5)
            except Exception:
                pass

    # --- API партии ----------------------------------------------------------
    def submit(self, fen: str, depth: int = 1) -> None:
        """Поставить задачу поиска на `depth`; движок дожмётся сам, если не готов."""
        try:
            self._jobs.put_nowait((fen, max(1, int(depth))))
        except Exception:
            pass

    def cancel(self) -> None:
        """Отменить текущую задачу: дослать `stop`, чтобы движок не завис."""
        if self.available:
            try:
                self._send("stop")
            except Exception:
                pass

    def poll(self) -> tuple[int, str] | None:
        """Забрать готовый ход (epoch, uci) или None."""
        try:
            return self._results.get_nowait()
        except queue.Empty:
            return None

    # --- внутренности --------------------------------------------------------
    def _send(self, cmd: str) -> None:
        if self._proc is None or self._proc.stdin is None:
            return
        try:
            self._proc.stdin.write(cmd + "\n")
            self._proc.stdin.flush()
        except Exception:
            pass

    def _reader_loop(self) -> None:
        """Насос stdout движка в очередь (не даёт процессу заблокироваться)."""
        proc = self._proc
        if proc is None or proc.stdout is None:
            return
        try:
            for line in proc.stdout:
                self._lines.put(line)
        except Exception:
            pass

    def _read_until(self, marker: str, timeout: float) -> list[str]:
        """Строки до `marker` (включительно) с общим таймаутом; [] — не дождались."""
        got: list[str] = []
        deadline = time.monotonic() + max(0.5, float(timeout))
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                return []
            try:
                line = str(self._lines.get(timeout=left)).strip()
            except queue.Empty:
                return []
            if line:
                got.append(line)
            if line.startswith(marker):
                return got

    def _worker_loop(self) -> None:
        try:
            self._send("uci")
            self.options = parse_uci_options(self._read_until("uciok", 6.0))
            for line in choose_engine_config(self.options, self.elo):
                self._send(line)
            if "Threads" in self.options:
                self._send("setoption name Threads value 1")
            if "Hash" in self.options:
                self._send("setoption name Hash value 16")
            self._send("isready")
            if not self._read_until("readyok", 6.0):
                return
            self._ready.set()
            while self._alive.is_set():
                try:
                    job = self._jobs.get(timeout=0.1)
                except queue.Empty:
                    continue
                if job is None:
                    break
                fen, depth = job
                self._send(f"position fen {fen}")
                self._send(f"go depth {int(depth)} movetime 600")
                best = None
                for line in self._read_until("bestmove", 10.0):
                    if line.startswith("bestmove"):
                        parts = line.split()
                        if len(parts) >= 2 and parts[1] not in ("(none)", "none"):
                            best = parts[1]
                        break
                if best:
                    self._results.put((1, best))
        except Exception:
            self._ready.clear()
            self.failed = True


def _fallback_weak_move(board: chess.Board, rng: random.Random) -> chess.Move | None:
    """Запасной ход Навального без движка: жадный сбор материала + шум.

    Оцениваем каждый ход: материал после нашего хода минус лучшая взятие
    соперника в ответ, плюс случайный шум ±0.8 пешки. Получается слабый, но
    не suicidal игрок: зевнувшую фигуру съест, мат и «отвесные ходы» не видит.
    """
    moves = list(board.legal_moves)
    if not moves:
        return None
    best_move: chess.Move | None = None
    best_score = float("-inf")
    for move in moves:
        captured = board.piece_at(move.to_square)
        gain = PIECE_VALUES.get(captured.piece_type, 0.0) if captured else 0.0
        if board.is_castling(move):
            gain += 0.4
        board.push(move)
        try:
            danger = 0.0
            if not board.is_game_over():
                reply_best = 0.0
                for r in board.legal_moves:
                    rc = board.piece_at(r.to_square)
                    if rc is not None:
                        v = PIECE_VALUES.get(rc.piece_type, 0.0)
                        if v > reply_best:
                            reply_best = v
                danger = reply_best
        finally:
            board.pop()
        score = gain - 0.5 * danger + rng.uniform(-0.8, 0.8)
        if score > best_score:
            best_score = score
            best_move = move
    return best_move


def _blunder_move(board: chess.Board, rng: random.Random) -> chess.Move | None:
    """Случайный «зевок»: Навальный иногда поддаётся (шанс из сложности).

    Равномерно случайный легальный ход — иногда подвесит ферзя, иногда
    просто потеряет темп. Это его «винрейт 14.88%» в действии.
    """
    moves = list(board.legal_moves)
    return rng.choice(moves) if moves else None


# ---------------------------------------------------------------------------
# Партия: состояние + отрисовка
# ---------------------------------------------------------------------------

_SHARED_ENGINE: "ChessEngine | None" = None


def shared_chess_engine() -> ChessEngine:
    """Единый движок на игру: процесс не плодится на каждую партию/сцену.

    Запуск ленивый; при выходе из игры atexit корректно гасит поток и процесс
    (daemon-потоки убиваются раньше, поэтому atexit — единственный чистый путь).
    """
    global _SHARED_ENGINE
    if _SHARED_ENGINE is None:
        _SHARED_ENGINE = ChessEngine(elo=CHESS_ENGINE_ELO)
        atexit.register(_SHARED_ENGINE.quit)
        try:
            _SHARED_ENGINE.start()
        except Exception:
            pass
    return _SHARED_ENGINE


class FakeEngine:
    """Тестовый движок: отдаёт ходы из заданной очереди (интерфейс ChessEngine)."""

    def __init__(self, moves=()) -> None:
        self.moves = list(moves)
        self.ready = True
        self.available = True
        self.failed = False
        self.submitted: list[str] = []

    def start(self) -> bool:
        return True

    def submit(self, fen: str, depth: int | None = None) -> None:
        self.submitted.append(fen)

    def cancel(self) -> None:
        pass

    def poll(self):
        if self.moves:
            return (1, self.moves.pop(0))
        return None

    def quit(self) -> None:
        pass


class ChessMatch:
    """Одна партия с Алексеем Навальным: доска, ходы, кнопки, отрисовка.

    Сцена Дня 3 только делегирует update/draw и получает итог через
    `on_result(outcome)` (ровно один раз на партию; «win»/«loss»/«draw»).
    Сдача (`resign`) и закрытие незавершённой партии монет не дают.
    """

    CELL = 62                 # px на клетку
    PANEL_RECT = pygame.Rect(140, 36, 1000, 648)
    MIN_THINK = 0.45          # минимальная «пауза на раздумья» Навального, с
    THINK_TIMEOUT = 8.0       # движок молчит дольше — ход запасного игрока

    def __init__(self, app, *, engine=None, rng: random.Random | None = None,
                 on_result=None, difficulty=None) -> None:
        self.app = app
        self.rng = rng or random.Random()
        # Сложность: из профиля (последний выбор) или явная (difficulty — ключ
        # или dict из CHESS_DIFFICULTIES). Она задаёт глубину поиска движка,
        # шанс случайного «зевка» и выплату за победу.
        prof_data = getattr(getattr(app, "profile", None), "data", None)
        raw_key = difficulty if isinstance(difficulty, str) else None
        if raw_key is None and isinstance(prof_data, dict):
            raw_key = prof_data.get("chess_difficulty")
        self.difficulty_key = chess_difficulty_key(raw_key)
        self.difficulty: dict = CHESS_DIFFICULTIES[self.difficulty_key]
        self.board = chess.Board()
        self.selected: int | None = None
        self.last_move: chess.Move | None = None
        self.move_log: list[str] = []
        self.finished = False
        self.outcome: str | None = None
        self.result_title = ""
        self.result_sub = ""
        self.on_result = on_result
        self.thinking = False
        self.think_t = 0.0
        self.status = "Твой ход — ты играешь белыми"
        self._buttons: dict[str, pygame.Rect] = {}
        self.hover_button: str | None = None
        self._difficulty_buttons: dict[str, pygame.Rect] = {}
        self._difficulty_label_y = 0
        self.hover_difficulty: str | None = None
        self._close_request = False
        self._pending_engine_move: str | None = None
        self._engine = engine
        self._engine_started = False

    # --- жизненный цикл ------------------------------------------------------
    def ensure_engine(self) -> None:
        """Ленивый запуск движка — только когда сложность ищет (глубина > 0).

        При «Легко» (глубина 0) стокфиш не нужен вовсе: ходит запасной
        слабый игрок. Движок общий на игру (shared_chess_engine), процесс
        не плодится на каждую партию.
        """
        if int(self.difficulty.get("depth", 0)) <= 0:
            return
        if not self._engine_started:
            self._engine_started = True
            if self._engine is None:
                self._engine = shared_chess_engine()
            try:
                self._engine.start()
            except Exception:
                self._engine.failed = True

    def close(self) -> None:
        """Закрыть партию (сцена уходит): отменить задачу движка."""
        if self._engine is not None:
            try:
                self._engine.cancel()
            except Exception:
                pass
        self.thinking = False
        self._close_request = True

    @property
    def close_requested(self) -> bool:
        return bool(self._close_request)

    # --- итоги ---------------------------------------------------------------
    def _detect_outcome(self) -> str | None:
        board = self.board
        if board.is_checkmate():
            # Мат поставил тот, чей ход НЕ сейчас (ходящий получил мат).
            return "loss" if board.turn == chess.WHITE else "win"
        if (board.is_stalemate() or board.is_insufficient_material()
                or board.can_claim_fifty_moves()
                or board.can_claim_threefold_repetition()):
            return "draw"
        return None

    def _finish(self, outcome: str | None, title: str, sub: str) -> None:
        self.finished = True
        self.outcome = outcome
        self.result_title = title
        self.result_sub = sub
        self.thinking = False
        self._pending_engine_move = None
        if self._engine is not None:
            try:
                self._engine.cancel()
            except Exception:
                pass
        if outcome is not None and self.on_result is not None:
            self.on_result(outcome)

    def resign(self) -> None:
        """Сдаться: монет за это нет — Навальный платит только за честный итог."""
        if self.finished:
            return
        self._finish(None, "Ты сдался",
                     "Алексей Навальный не платит за сдачу: он же НИКОГДА "
                     "не проигрывает!")

    # --- ходы ----------------------------------------------------------------
    def click_square(self, square: int) -> None:
        """Клик по клетке: выбрать свою фигуру / сделать ход / снять выбор."""
        if self.finished or self.thinking or self.board.turn != chess.WHITE:
            return
        piece = self.board.piece_at(square)
        if self.selected is not None:
            move = self._move_for(self.selected, square)
            if move is not None:
                self._play_player_move(move)
                return
        if piece is not None and piece.color == chess.WHITE:
            self.selected = square
        else:
            self.selected = None

    def _move_for(self, from_sq: int, to_sq: int) -> chess.Move | None:
        board = self.board
        piece = board.piece_at(from_sq)
        if piece is None or piece.color != chess.WHITE:
            return None
        # Превращение — всегда в ферзя (самый частый и очевидный выбор).
        if piece.piece_type == chess.PAWN and chess.square_rank(to_sq) == 7:
            for promo in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT):
                m = chess.Move(from_sq, to_sq, promotion=promo)
                if m in board.legal_moves:
                    return m
            return None
        m = chess.Move(from_sq, to_sq)
        return m if m in board.legal_moves else None

    def _play_player_move(self, move: chess.Move) -> None:
        self.move_log.append(self.board.san(move))
        self.board.push(move)
        self.last_move = move
        self.selected = None
        self._play_sound()
        outcome = self._detect_outcome()
        if outcome is not None:
            self._announce_outcome(outcome)
            return
        self._start_engine_move()

    def _start_engine_move(self) -> None:
        self.thinking = True
        self.think_t = 0.0
        self._pending_engine_move = None
        self.status = "Алексей Навальный думает…"
        depth = int(self.difficulty.get("depth", 0))
        if depth <= 0:
            # «Глубина 0» («Легко»): стокфиш вообще не ищет — ходит запасной
            # слабый игрок (с честными случайными зевками). Пауза MIN_THINK
            # остаётся, чтобы Навальный всё ещё «думал» по-человечески.
            self._pending_engine_move = FALLBACK_MOVE_TOKEN
            return
        self.ensure_engine()
        if self._engine is not None:
            try:
                self._engine.submit(self.board.fen(), depth)
            except Exception:
                pass

    def _announce_outcome(self, outcome: str) -> None:
        if outcome == "win":
            self._finish("win", "Мат! Ты победил!",
                         f"Алексей Навальный платит "
                         f"{chess_reward_for('win', self.difficulty)} монет — "
                         "а он ведь обещал, что «НИКОГДА не проигрывает»…")
        elif outcome == "loss":
            self._finish("loss", "Мат. Ты проиграл.",
                         f"Алексей Навальный платит {chess_reward_for('loss')} монет "
                         "из жалости.")
        else:
            self._finish("draw", "Пат — ничья!",
                         f"«Я ставлю себе пат» — за это {chess_reward_for('draw')} монет.")

    def _apply_engine_move(self, uci: str) -> None:
        blunder = float(self.difficulty.get("blunder", 0.15))
        move: chess.Move | None = None
        if uci != FALLBACK_MOVE_TOKEN:
            try:
                move = chess.Move.from_uci(uci)
            except ValueError:
                move = None
            if move is not None and move not in self.board.legal_moves:
                move = None   # мусор от движка — играет запасной
            if move is not None and self.rng.random() < blunder:
                # Иногда Навальный «зевает» и играет случайный ход —
                # движок-то силён, а поддаётся он именно так.
                move = _blunder_move(self.board, self.rng)
        if move is None:
            # Ход запасного игрока (глубина 0 / сломанный движок): обычное
            # жадное поведение, но и он иногда «зевает» — иногда поддаётся.
            if self.rng.random() < blunder:
                move = _blunder_move(self.board, self.rng)
            if move is None:
                move = _fallback_weak_move(self.board, self.rng)
        if move is None:
            outcome = self._detect_outcome() or \
                ("win" if self.board.turn == chess.BLACK else "loss")
            self._announce_outcome(outcome)
            return
        self.move_log.append(self.board.san(move))
        self.board.push(move)
        self.last_move = move
        self.thinking = False
        self._play_sound()
        outcome = self._detect_outcome()
        if outcome is not None:
            self._announce_outcome(outcome)
            return
        self.status = "Твой ход — ты играешь белыми"

    def _play_sound(self) -> None:
        """Звук хода фигуры из боевой шахматной атаки."""
        try:
            sounds = getattr(self.app, "sounds", None)
            if sounds is not None and hasattr(sounds, "play_chess_sound"):
                sounds.play_chess_sound(
                    "chess-com-piece-move.mp3", volume=0.9, category="sfx",
                    gain=1.6, is_voice=False)
        except Exception:
            pass

    # --- кадр ----------------------------------------------------------------
    def update(self, dt: float, inp, mouse_pos: tuple[int, int] | None = None) -> None:
        """Кадр партии: раздумья движка, клики по доске, кнопкам и сложности."""
        self.ensure_engine()
        mouse = mouse_pos if mouse_pos is not None else self._mouse_pos(inp)
        self._layout()
        self.hover_button = None
        for bid, rect in self._buttons.items():
            if rect.collidepoint(mouse):
                self.hover_button = bid
                break
        self.hover_difficulty = None
        for key, rect in self._difficulty_buttons.items():
            if rect.collidepoint(mouse):
                self.hover_difficulty = key
                break
        self._tick_thinking(dt)
        pressed = self._mouse_pressed(inp)
        if pressed:
            for bid, rect in self._buttons.items():
                if rect.collidepoint(mouse):
                    self._on_button(bid)
                    return
            for key, rect in self._difficulty_buttons.items():
                if rect.collidepoint(mouse):
                    if key != self.difficulty_key:
                        self._on_button(f"diff:{key}")
                    return
            if self.finished:
                return
            sq = self.square_at(mouse)
            if sq is not None:
                self.click_square(sq)

    def _tick_thinking(self, dt: float) -> None:
        """Раздумья Навального: ждём ход движка не дольше THINK_TIMEOUT."""
        if not self.thinking:
            return
        self.think_t += dt
        engine_failed = getattr(self._engine, "failed", False)
        if self._pending_engine_move is None and not engine_failed \
                and self._engine is not None:
            try:
                polled = self._engine.poll()
            except Exception:
                polled = None
            if polled is not None:
                self._pending_engine_move = polled[1]
        if self._pending_engine_move is None and (
                engine_failed or self._engine_dead()
                or self.think_t >= self.THINK_TIMEOUT):
            # Движок сломан/завис — ход делает запасной игрок.
            self._pending_engine_move = FALLBACK_MOVE_TOKEN
        if self._pending_engine_move is not None and self.think_t >= self.MIN_THINK:
            uci = self._pending_engine_move
            self._pending_engine_move = None
            self._apply_engine_move(uci)

    def _engine_dead(self) -> bool:
        """Движок запускался, но процесс умер (упавший бинарник и т.п.)."""
        eng = self._engine
        if eng is None or isinstance(eng, FakeEngine) or not self._engine_started:
            return False
        return not bool(getattr(eng, "available", True))

    def _on_button(self, bid: str) -> None:
        try:
            sounds = getattr(self.app, "sounds", None)
            if sounds is not None and hasattr(sounds, "play_synth"):
                sounds.play_synth("ui_click", volume=0.7)
        except Exception:
            pass
        if bid == "close":
            self.close()
        elif bid == "resign":
            self.resign()
        elif bid == "again":
            self.reset()
        elif bid.startswith("diff:"):
            self.set_difficulty(bid[len("diff:"):])

    def set_difficulty(self, key: str) -> None:
        """Сменить сложность: свежая партия и запоминание выбора в профиле.

        Незавершённая партия при смене сгорает без выплаты — монеты платятся
        только за честный доигранный итог (как и за сдачу/выход).
        """
        self.difficulty_key = chess_difficulty_key(key)
        self.difficulty = CHESS_DIFFICULTIES[self.difficulty_key]
        self.reset()
        prof = getattr(self.app, "profile", None)
        data = getattr(prof, "data", None)
        if isinstance(data, dict):
            data["chess_difficulty"] = self.difficulty_key
            try:
                prof.save()
            except Exception:
                pass

    def reset(self) -> None:
        """Ещё партия: свежая доска, монеты за новую партию платятся заново."""
        self.board = chess.Board()
        self.selected = None
        self.last_move = None
        self.move_log = []
        self.finished = False
        self.outcome = None
        self.result_title = ""
        self.result_sub = ""
        self.thinking = False
        self._pending_engine_move = None
        self.status = "Твой ход — ты играешь белыми"

    # --- геометрия -----------------------------------------------------------
    def board_rect(self) -> pygame.Rect:
        """Прямоугольник доски (без рамки) внутри панели."""
        size = self.CELL * 8
        return pygame.Rect(self.PANEL_RECT.x + 34, self.PANEL_RECT.y + 96,
                           size, size)

    def square_at(self, mouse: tuple[int, int]) -> int | None:
        rect = self.board_rect()
        if not rect.collidepoint(mouse):
            return None
        col = (mouse[0] - rect.x) // self.CELL
        row = (mouse[1] - rect.y) // self.CELL
        if not (0 <= col < 8 and 0 <= row < 8):
            return None
        # Белые внизу: экранный ряд 0 — 8-я горизонталь (rank 7).
        return chess.square(col, 7 - row)

    def square_center(self, square: int) -> tuple[int, int]:
        rect = self.board_rect()
        col = chess.square_file(square)
        row = 7 - chess.square_rank(square)
        return (rect.x + col * self.CELL + self.CELL // 2,
                rect.y + row * self.CELL + self.CELL // 2)

    def _layout(self) -> None:
        """Кнопки правой колонки (позиции считаем каждый кадр — дёшево)."""
        panel = self.PANEL_RECT
        bw, bh = 190, 46
        x = panel.right - bw - 34
        y = panel.bottom - bh - 30
        if self.finished:
            self._buttons = {
                "again": pygame.Rect(x - bw - 18, y, bw, bh),
                "close": pygame.Rect(x, y, bw, bh),
            }
        else:
            self._buttons = {
                "resign": pygame.Rect(x - bw - 18, y, bw, bh),
                "close": pygame.Rect(x, y, bw, bh),
            }
        # Кнопки сложности — над строкой наград в правой колонке.
        side_x = self.board_rect().right + 26
        side_w = panel.right - 34 - side_x
        ry = panel.bottom - 46 - 30 - 44          # строка «Победа: +…»
        diff_h = 34
        diff_y = ry - 12 - diff_h
        gap = 10
        dw = (side_w - gap * (len(CHESS_DIFFICULTIES) - 1)) // len(CHESS_DIFFICULTIES)
        self._difficulty_buttons = {
            key: pygame.Rect(side_x + i * (dw + gap), diff_y, dw, diff_h)
            for i, key in enumerate(CHESS_DIFFICULTIES)
        }
        self._difficulty_label_y = diff_y - 18

    # --- ввод ----------------------------------------------------------------
    def _mouse_pos(self, inp) -> tuple[int, int]:
        pos = getattr(inp, "mouse_pos", (0, 0)) or (0, 0)
        try:
            return int(pos[0]), int(pos[1])
        except (TypeError, IndexError, ValueError):
            return (0, 0)

    def _mouse_pressed(self, inp) -> bool:
        fn = getattr(inp, "mouse_pressed", None)
        return bool(fn(1)) if callable(fn) else False

    # --- отрисовка -----------------------------------------------------------
    def draw(self, surf: pygame.Surface) -> None:
        self._layout()
        th = current_theme(self.app.settings)
        fm = self.app.fonts
        panel = self.PANEL_RECT
        veil = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        veil.fill((12, 14, 28, 176))
        surf.blit(veil, (0, 0))
        draw_round_panel(surf, panel, fill=th["panel"], border=(255, 200, 110),
                         radius=16, width=3, shadow=True)
        inner = panel.inflate(-12, -12)
        try:
            pygame.draw.rect(surf, (50, 48, 70), inner, 1, border_radius=12)
        except Exception:
            pass
        draw_text(surf, fm.current(PX_TITLE, bold=True),
                  "Шахматы с Алексеем Навальным",
                  (panel.x + 34, panel.y + 18), (150, 230, 170))
        draw_text(surf, fm.current(PX_BODY),
                  "Он говорит, что «НИКОГДА не проигрывает» (винрейт 14.88%… но иногда зевает)",
                  (panel.x + 34, panel.y + 24 + fm.current(PX_TITLE, bold=True).get_height()),
                  th["muted"])
        try:
            from game.core.coin_rewards import red_coin_balance
            from game.core.utils import format_num
            coins = red_coin_balance(getattr(self.app, "profile", None))
            draw_text(surf, fm.current(PX_BODY, bold=True),
                      f"Монет: {format_num(coins)}",
                      (panel.right - 34, panel.y + 24), COIN_RED, anchor="topright")
        except Exception:
            pass
        self._draw_board(surf, th)
        self._draw_side(surf, th)
        self._draw_buttons(surf, th)

    def _draw_board(self, surf: pygame.Surface, th: dict) -> None:
        from game.game.chess_attack import load_piece_sprite
        rect = self.board_rect()
        frame = rect.inflate(16, 16)
        draw_round_panel(surf, frame, fill=FRAME_COLOR, border=FRAME_BORDER,
                         radius=8, width=2, shadow=False)
        for row in range(8):
            for col in range(8):
                color = CHESS_SQUARE_LIGHT if (row + col) % 2 == 0 else CHESS_SQUARE_DARK
                cell = pygame.Rect(rect.x + col * self.CELL,
                                   rect.y + row * self.CELL, self.CELL, self.CELL)
                surf.fill(color, cell)
        # Подсветки поверх полей, до фигур.
        if self.last_move is not None:
            for sq in (self.last_move.from_square, self.last_move.to_square):
                self._tint_square(surf, sq, HIGHLIGHT_LAST)
        if self.selected is not None:
            self._tint_square(surf, self.selected, HIGHLIGHT_SEL)
        if self.board.is_check():
            king_sq = self.board.king(self.board.turn)
            if king_sq is not None:
                self._tint_square(surf, king_sq, CHECK_COLOR)
        # Точки легальных ходов выбранной фигуры.
        if self.selected is not None:
            for mv in self.board.legal_moves:
                if mv.from_square == self.selected:
                    cx, cy = self.square_center(mv.to_square)
                    if self.board.piece_at(mv.to_square) is None:
                        pygame.draw.circle(surf, DOT_LEGAL, (cx, cy), 7)
                    else:
                        pygame.draw.circle(surf, DOT_LEGAL, (cx, cy), 26, 3)
        # Фигуры.
        piece_size = 48
        for sq, piece in self.board.piece_map().items():
            sprite = load_piece_sprite(piece.piece_type,
                                       is_black=piece.color == chess.BLACK,
                                       size=piece_size)
            if sprite is None:
                continue
            cx, cy = self.square_center(sq)
            surf.blit(sprite, (cx - piece_size // 2, cy - piece_size // 2))
        # Подписи горизонталей/вертикалей.
        small = self.app.fonts.current(PX_SMALL)
        for col in range(8):
            draw_text(surf, small, chr(ord("a") + col),
                      (rect.x + col * self.CELL + self.CELL // 2, rect.bottom + 3),
                      th["muted"], anchor="midtop")
        for row in range(8):
            draw_text(surf, small, str(8 - row),
                      (rect.x - 9, rect.y + row * self.CELL + self.CELL // 2),
                      th["muted"], anchor="midright")

    def _tint_square(self, surf: pygame.Surface, square: int, rgba) -> None:
        rect = self.board_rect()
        col = chess.square_file(square)
        row = 7 - chess.square_rank(square)
        tint = pygame.Surface((self.CELL, self.CELL), pygame.SRCALPHA)
        tint.fill(tuple(rgba))
        surf.blit(tint, (rect.x + col * self.CELL, rect.y + row * self.CELL))

    def _draw_side(self, surf: pygame.Surface, th: dict) -> None:
        fm = self.app.fonts
        rect = self.board_rect()
        x = rect.right + 26
        w = self.PANEL_RECT.right - 34 - x
        title = self.result_title if self.finished else self.status
        color = (150, 230, 170) if self.finished else th["text"]
        draw_text(surf, fm.current(PX_BODY, bold=True), title, (x, rect.y + 2), color)
        if self.finished and self.result_sub:
            self._draw_wrapped(surf, fm, self.result_sub,
                               (x, rect.y + 6 + fm.current(PX_BODY).get_height()),
                               w, th["muted"])
        elif self.thinking:
            dots = "." * (1 + int(self.think_t * 3.0) % 3)
            draw_text(surf, fm.current(PX_SMALL, bold=True),
                      "Алексей Навальный думает" + dots,
                      (x, rect.y + 8 + fm.current(PX_BODY).get_height()), th["muted"])
        else:
            draw_text(surf, fm.current(PX_SMALL, bold=True),
                      "кликни фигуру, потом клетку; превращение — всегда ферзь",
                      (x, rect.y + 8 + fm.current(PX_BODY).get_height()), th["muted"])
        # История ходов.
        y = rect.y + 96
        draw_text(surf, fm.current(PX_SMALL, bold=True), "ХОДЫ", (x, y), th["muted"])
        y += 16
        pairs = [(self.move_log[i],
                  self.move_log[i + 1] if i + 1 < len(self.move_log) else "")
                 for i in range(0, len(self.move_log), 2)]
        visible = pairs[-11:]
        first_num = len(pairs) - len(visible) + 1
        body = fm.current(PX_SMALL)
        for i, (w_txt, b_txt) in enumerate(visible):
            yy = y + i * 20
            draw_text(surf, body, f"{first_num + i}.", (x, yy), th["muted"])
            draw_text(surf, body, w_txt, (x + 34, yy), th["text"])
            draw_text(surf, body, b_txt, (x + 100, yy), th["text"])
        # Выбор сложности — над строкой наград.
        draw_text(surf, fm.current(PX_SMALL, bold=True),
                  "СЛОЖНОСТЬ (смена = новая партия)",
                  (x, self._difficulty_label_y), th["muted"])
        for key, rect in self._difficulty_buttons.items():
            diff = CHESS_DIFFICULTIES[key]
            selected = key == self.difficulty_key
            hover = self.hover_difficulty == key
            if selected:
                fill, border, text = ((46, 108, 70), (150, 240, 170), (214, 255, 224)) \
                    if not hover else ((56, 128, 84), (170, 255, 190), (230, 255, 236))
            else:
                fill, border, text = ((58, 56, 78) if not hover else (70, 68, 92),
                                      (110, 106, 136) if not hover else (140, 136, 170),
                                      th["muted"])
            draw_round_panel(surf, rect, fill=fill, border=border, radius=8,
                             width=2, shadow=False)
            draw_text(surf, fm.current(PX_SMALL, bold=True), str(diff["label"]),
                      rect.center, text, anchor="center")
        # Награды — над кнопками: победа зависит от сложности, поражение/ничья нет.
        ry = self.PANEL_RECT.bottom - 46 - 30 - 44
        draw_text(surf, fm.current(PX_SMALL, bold=True),
                  f"Победа: +{chess_reward_for('win', self.difficulty)} · "
                  f"Поражение: +{chess_reward_for('loss')} · "
                  f"Ничья: +{chess_reward_for('draw')}",
                  (x, ry), COIN_RED)
        draw_text(surf, fm.current(PX_SMALL),
                  "за сдачу монет нет", (x, ry + 14), th["muted"])

    def _draw_wrapped(self, surf, fm, text: str, pos, width: int, color) -> None:
        words = str(text).split()
        lines: list[str] = []
        cur = ""
        for word in words:
            probe = (cur + " " + word).strip()
            if fm.current(PX_SMALL).size(probe)[0] <= width:
                cur = probe
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        for i, line in enumerate(lines[:4]):
            draw_text(surf, fm.current(PX_SMALL), line,
                      (pos[0], pos[1] + i * 14), color)

    def _draw_buttons(self, surf: pygame.Surface, th: dict) -> None:
        fm = self.app.fonts
        for bid, rect in self._buttons.items():
            hover = self.hover_button == bid
            if bid == "close":
                fill = (120, 70, 70) if hover else (96, 52, 52)
                border = (230, 130, 130) if hover else (196, 108, 108)
                text = (255, 222, 222)
                label = "Закрыть"
            elif bid == "resign":
                fill = (96, 84, 60) if hover else (70, 62, 44)
                border = (206, 176, 120) if hover else (166, 140, 92)
                text = (250, 238, 210)
                label = "Сдаться"
            else:  # again
                fill = (58, 130, 84) if hover else (40, 98, 62)
                border = (140, 226, 160) if hover else (108, 176, 124)
                text = (222, 255, 226)
                label = "Ещё партия"
            draw_round_panel(surf, rect, fill=fill, border=border, radius=10,
                             width=2, shadow=False)
            draw_text(surf, fm.current(PX_BODY, bold=True), label,
                      rect.center, text, anchor="center")
