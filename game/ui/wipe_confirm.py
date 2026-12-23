# -*- coding: utf-8 -*-
"""Модальное подтверждение полного удаления данных игры и выхода (команда `wipedata`)."""
from __future__ import annotations

import shutil
from pathlib import Path

import pygame

from game.core.logger import Colors, get_logger
from game.core.utils import draw_round_panel, draw_text, draw_text_lines
from game.ui.widgets import Button, current_theme, draw_buttons, fit_font, handle_buttons

_FORBIDDEN_NAMES = {
    "", "/", "\\", "tmp", "temp", "home", "users", "user", "desktop",
    "documents", "downloads", "pictures", "music", "videos",
    ".config", ".local", "share", "appdata", "local", "roaming",
}

_KNOWN_GAME_FILES = (
    "settings.json",
    "settings.json.tmp",
    "profile.json",
    "profile.json.tmp",
    "save.json",
    "save.json.tmp",
    "console_history.txt",
    "console_history.txt.tmp",
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _is_safe_game_dir(path: Path) -> bool:
    """True, только если каталог безопасно удалить целиком через `rmtree`."""
    try:
        resolved = path.resolve()
        home = Path.home().resolve()
        repo = _repo_root().resolve()
    except OSError:
        return False
    if resolved == resolved.parent or resolved == home or resolved == repo:
        return False
    if resolved in repo.parents or resolved in home.parents:
        return False
    name = resolved.name.lower()
    if name in _FORBIDDEN_NAMES:
        return False
    if name in ("sergey-bossfight", "sergeybossfight"):
        return True
    # Выделенные папки данных/тестов, если внутри нет стороннего git-репозитория
    if (resolved / ".git").exists():
        return False
    return any((resolved / fn).exists() for fn in _KNOWN_GAME_FILES) or any(
        resolved.glob("ground_cache_*.png")
    )


def collect_wipe_targets(app) -> list[Path]:
    """Уникальные каталоги настроек, сохранений и истории консоли этой игры."""
    raw: list[Path] = []
    for candidate in (
        getattr(getattr(app, "settings", None), "path", None),
        getattr(getattr(app, "profile", None), "path", None),
        getattr(getattr(app, "console", None), "history_file", None),
    ):
        if candidate is not None:
            raw.append(Path(candidate).parent)
    data_dir = getattr(app, "data_dir", None)
    if data_dir is not None:
        raw.append(Path(data_dir))

    seen: set[Path] = set()
    result: list[Path] = []
    for p in raw:
        try:
            key = p.resolve()
        except OSError:
            key = p
        if key in seen:
            continue
        seen.add(key)
        result.append(p)
    return result


def wipe_game_data(app) -> list[str]:
    """Безопасно удаляет конфиги, профиль, историю консоли, кэш и логи игры.

    Возвращает список удалённых путей (строками). Никогда не удаляет домашний
    каталог, корень диска, репозиторий или общие пользовательские папки.
    """
    removed: list[str] = []
    targets = collect_wipe_targets(app)

    for folder in targets:
        if not folder.exists():
            continue
        if _is_safe_game_dir(folder):
            try:
                shutil.rmtree(folder)
                removed.append(str(folder))
                continue
            except OSError:
                pass
        # Безопасный fallback: удаляем только известные файлы игры в этой папке
        for fn in _KNOWN_GAME_FILES:
            fp = folder / fn
            if fp.is_file():
                try:
                    fp.unlink()
                    removed.append(str(fp))
                except OSError:
                    pass
        for gp in folder.glob("ground_cache_*"):
            if gp.is_file():
                try:
                    gp.unlink()
                    removed.append(str(gp))
                except OSError:
                    pass
        for sub_name in ("logs", "screenshots"):
            sub = folder / sub_name
            if sub.is_dir():
                try:
                    shutil.rmtree(sub)
                    removed.append(str(sub))
                except OSError:
                    pass

    # Также подчистим явные файлы, если они вдруг лежали вне каталогов
    for candidate in (
        getattr(getattr(app, "settings", None), "path", None),
        getattr(getattr(app, "profile", None), "path", None),
        getattr(getattr(app, "console", None), "history_file", None),
    ):
        if candidate is None:
            continue
        fp = Path(candidate)
        if fp.is_file():
            try:
                fp.unlink()
                removed.append(str(fp))
            except OSError:
                pass

    return removed


class WipeConfirmOverlay:
    """Окно подтверждения полного удаления конфигов/сейвов и закрытия игры."""

    def __init__(self, app) -> None:
        self.app = app
        self.closed = False
        self.confirmed = False
        self.targets = collect_wipe_targets(app)
        self._veil: pygame.Surface | None = None

        self.panel_rect = pygame.Rect(210, 108, 860, 504)
        self.cancel_btn = Button(
            (256, 534, 340, 52), "Отмена  [Esc]", self.cancel,
            style="normal", font_size=18, button_id="wipe_cancel",
        )
        self.confirm_btn = Button(
            (684, 534, 340, 52), "Удалить всё и выйти", self.confirm_and_quit,
            style="danger", font_size=17, button_id="wipe_confirm",
        )
        self.buttons = [self.cancel_btn, self.confirm_btn]

    def cancel(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.app.sounds.play_synth("ui_back", volume=0.85, category="ui")
        if hasattr(self.app, "console"):
            self.app.console.log("[OK] Удаление данных отменено.")
        get_logger().info("Удаление данных игры отменено пользователем.", tag="QUIT")

    def confirm_and_quit(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.confirmed = True
        app = self.app
        # Запрещаем повторное создание файлов при закрытии!
        app._skip_save_on_quit = True
        try:
            app.settings.autosave = False
        except Exception:
            pass
        try:
            app.profile.autosave = False
        except Exception:
            pass
        removed = wipe_game_data(app)
        app.console.history.clear()
        get_logger().warning(
            f"Удалены данные игры ({len(removed)} шт.): {', '.join(removed) if removed else 'нет файлов'}. Выход без сохранения.",
            tag="QUIT",
        )
        app.quit_requested = True
        app.running = False
        app.quit()

    def update(self, inp) -> bool:
        if inp.esc_pressed():
            self.cancel()
            return True
        handle_buttons(self.buttons, self.app)
        return self.closed

    def draw(self, surf: pygame.Surface) -> None:
        sw, sh = surf.get_size()
        if self._veil is None or self._veil.get_size() != (sw, sh):
            self._veil = pygame.Surface((sw, sh), pygame.SRCALPHA)
            self._veil.fill((18, 4, 8, 212))
        surf.blit(self._veil, (0, 0))

        th = current_theme(self.app.settings)
        fm = self.app.fonts
        pr = self.panel_rect
        danger = (255, 86, 108)
        warn_bg = (42, 16, 24)

        draw_round_panel(surf, pr, fill=(28, 16, 24), border=danger, radius=20, width=3, shadow=True)

        # Плашка-предупреждение сверху
        hdr = pygame.Rect(pr.x + 28, pr.y + 24, pr.w - 56, 70)
        draw_round_panel(surf, hdr, fill=warn_bg, border=danger, radius=14, width=2, shadow=False)
        title = "ПОЛНОЕ УДАЛЕНИЕ ДАННЫХ ИГРЫ"
        tf = fit_font(fm, title, 25, hdr.w - 92, bold=True)
        tw, _ = tf.size(title)
        tri_x = hdr.centerx - tw // 2 - 22
        tri_y = hdr.centery
        tri_pts = [(tri_x, tri_y - 13), (tri_x + 14, tri_y + 11), (tri_x - 14, tri_y + 11)]
        pygame.draw.polygon(surf, (255, 198, 92), tri_pts)
        pygame.draw.polygon(surf, (42, 16, 24), tri_pts, 2)
        pygame.draw.line(surf, (42, 16, 24), (tri_x, tri_y - 5), (tri_x, tri_y + 3), 3)
        pygame.draw.circle(surf, (42, 16, 24), (tri_x, tri_y + 7), 2)
        draw_text(surf, tf, title, (hdr.centerx + 16, hdr.centery - 1), (255, 198, 198), anchor="center")

        draw_text_lines(
            surf, fm.current(16),
            "Это действие НЕОБРАТИМО: игра удалит все свои конфиги, сохранения, "
            "достижения, статистику, историю консоли и кэш, после чего закроется.",
            (pr.x + 42, pr.y + 118), pr.w - 84,
            color=(255, 232, 232), line_height=24, max_lines=3,
        )

        # Список каталогов, которые будут очищены (высота подстраивается под число строк)
        rows = max(1, min(4, len(self.targets)))
        box_h = 56 + rows * 26 + 18
        box_y = pr.y + 188 + (156 - box_h) // 2
        box = pygame.Rect(pr.x + 42, box_y, pr.w - 84, box_h)
        draw_round_panel(surf, box, fill=(18, 10, 16), border=(160, 68, 86), radius=12, width=1, shadow=False)
        draw_text(surf, fm.current(14, bold=True), "Будут удалены каталоги и файлы игры:", (box.x + 18, box.y + 16), (255, 178, 140))

        y = box.y + 48
        for folder in self.targets[:4]:
            line = f"- {folder}"
            draw_text(surf, fit_font(fm, line, 14, box.w - 36), line, (box.x + 18, y), (242, 224, 230))
            y += 26
        if not self.targets:
            draw_text(surf, fm.current(14), "- (каталоги данных не найдены)", (box.x + 18, y), th["muted"])

        note = "Совет: если просто хочешь закрыть игру без удаления — нажми «Отмена» или Esc."
        draw_text(surf, fit_font(fm, note, 14, pr.w - 84), note, (pr.centerx, pr.y + 364), (255, 218, 136), anchor="center")

        draw_text(
            surf, fm.current(12),
            "Сам исполняемый файл игры на диске останется (его можно удалить вручную).",
            (pr.centerx, pr.y + 396), (196, 176, 186), anchor="center",
        )

        draw_buttons(surf, self.buttons, self.app)
