# -*- coding: utf-8 -*-
"""Определение текущего контекста игры: заголовок окна, теги переходов и описания экранов.

`describe_context(app)` возвращает словарь:
  * `kind` — тип ситуации (`menu`, `settings`, `battle`, `death`, `victory`, `intro`, `tutorial`, ...);
  * `label` — краткая подпись для заголовка окна (без версии игры);
  * `log_label` — человекочитаемое описание экрана/ситуации для отладочного лога переходов;
  * `key` — стабильный кортеж без таймеров/HP: меняется ТОЛЬКО при реальной смене контекста,
    поэтому лог переходов не засоряется обновлением секундомера каждую секунду.
"""
from __future__ import annotations

from typing import Any

from game.core.config import MODE_ANYA, MODE_FAMSUL, MODE_LABELS, WINDOW_TITLE_BASE

# Маппинг классов экранов в дружелюбные названия для лога, если у сцены нет полного `title`:
_EXTRA_SCENE_KINDS: dict[str, str] = {
    "CodexScene": "menu",
    "AchievementsScene": "menu",
    "StatsScene": "menu",
    "HelpScene": "menu",
    "SettingsScene": "settings",
    "PracticeDropsScene": "practice",
    "EndingChoiceScene": "endings",
    "EndingScene": "endings",
    "EndingsGalleryScene": "endings",
    "SergeyStickersScene": "museum",
    "AnyaMuseumScene": "museum",
    "VladMuseumScene": "museum",
    "EmotesScene": "museum",
    "CursorsScene": "museum",
    "SoundsMuseumScene": "museum",
    "EvidenceScene": "museum",
    "CinemaScene": "cinema",
    "MainMenuScene": "menu",
    "IntroScene": "intro",
    "SplashScene": "intro",
}


def clean_text(text: Any, max_len: int = 80) -> str:
    """Схлопывает пробелы и переносы и мягко ограничивает длину строки для заголовка окна."""
    s = " ".join(str(text or "").split())
    if len(s) <= max_len:
        return s
    cut = s[: max(1, max_len - 1)].rstrip(" ,;:-")
    return cut + "…"


def mmss(seconds: float) -> str:
    s = max(0, int(seconds))
    return f"{s // 60:02d}:{s % 60:02d}"


def _mode_label(mode: str) -> str:
    return MODE_LABELS.get(mode, mode or "Сергей")


def _arena_place(mode: str) -> str:
    return "Огород Сергея" if mode == MODE_ANYA else "Бар «Пандемониум»"


def _video_title(vid_id: str) -> str:
    try:
        from game.video_player import VIDEO_TITLES

        return VIDEO_TITLES.get(vid_id, str(vid_id))
    except Exception:
        return str(vid_id)


def _settings_tab_label(sc: Any) -> str:
    try:
        from game.scenes.settings_menu import TAB_NAMES

        tab = int(getattr(sc, "tab", 0))
        if 0 <= tab < len(TAB_NAMES):
            return TAB_NAMES[tab]
        return str(tab)
    except Exception:
        return str(getattr(sc, "tab", ""))


def _tab_index(sc: Any) -> int | str:
    try:
        return int(getattr(sc, "tab", 0))
    except Exception:
        return str(getattr(sc, "tab", 0))


def _pager_suffix(sc: Any) -> str:
    try:
        if hasattr(sc, "page") and callable(getattr(sc, "max_page", None)):
            return f" (стр. {int(sc.page) + 1}/{int(sc.max_page()) + 1})"
    except Exception:
        pass
    return ""


def _describe_scene(sc: Any, app: Any) -> dict[str, Any]:
    """Описывает конкретную сцену без учёта стека паузы и глобального видеооверлея."""
    try:
        from game.game.battle import BattleScene
    except Exception:
        BattleScene = ()  # type: ignore[assignment]

    if sc is None:
        return {"kind": "other", "label": "Загрузка…", "log_label": "Загрузка экрана", "key": ("none",)}

    cls_name = type(sc).__name__
    sname = getattr(sc, "name", "")

    # 1) Обучение — подкласс BattleScene, но со своими этапами!
    is_tutorial = sname == "tutorial" or cls_name == "TutorialScene"
    if is_tutorial:
        stage_idx = int(getattr(sc, "stage", 0) or 0)
        stage_title = ""
        try:
            from game.game.tutorial import STAGES

            total = len(STAGES)
            if 0 <= stage_idx < total:
                stage_title = STAGES[stage_idx][0]
        except Exception:
            total = 19
        paused = bool(getattr(sc, "paused", False))
        pause_part = "Пауза • " if paused else ""
        label = clean_text(f"{pause_part}Обучение: этап {stage_idx + 1}/{total} — {stage_title}", 78)
        log_label = f"Обучение (этап {stage_idx + 1}/{total}: «{stage_title}»)" + (", пауза" if paused else "")
        return {
            "kind": "tutorial",
            "label": label,
            "log_label": log_label,
            "key": ("tutorial", stage_idx, paused, bool(getattr(sc, "completed", False))),
        }

    # 2) Бой (`BattleScene` — Сергей + Аня или Сергей + Фам Суль):
    if BattleScene and isinstance(sc, BattleScene):
        mode = str(getattr(sc, "mode", MODE_ANYA))
        m_label = _mode_label(mode)
        place = _arena_place(mode)
        state = str(getattr(sc, "state", "fight"))
        practice = clean_text(getattr(sc, "practice_label", "") or "", 34)
        boss_phase = int(getattr(sc, "boss_phase", 1) or 1)

        if state == "dead":
            try:
                from game.game.death_timing import phase_at

                ph = phase_at(float(getattr(sc, "death_t", 0.0) or 0.0))
            except Exception:
                ph = "corpse"
            ph_map = {
                "corpse": ("Лежит тушка (не встал)", "лежит мёртвая тушка димаса ботяра — стадия «Не встал»"),
                "vhs": ("Помехи VHS", "чёрный экран с белыми помехами VHS и шумом плёнки"),
                "disappointed": ("Разочарованный Сергей", "разочарованный Сергей с эмоциями и фразой"),
            }
            ph_short, ph_ru = ph_map.get(ph, (ph, ph))
            return {
                "kind": "death",
                "label": clean_text(f"Смерть • {ph_short} • {m_label}", 92),
                "log_label": f"Экран смерти в бою «{m_label}»: {ph_ru}",
                "key": ("battle", mode, "dead", ph),
            }

        if state == "retry":
            return {
                "kind": "retry",
                "label": f"Возрождение (Re:Zero) • {m_label}",
                "log_label": f"Повторная попытка / Re:Zero в бою «{m_label}»",
                "key": ("battle", mode, "retry"),
            }

        if state == "victory":
            return {
                "kind": "victory",
                "label": f"Победа! • Сергей повержен ({m_label})",
                "log_label": f"Победа над Сергеем в режиме «{m_label}»",
                "key": ("battle", mode, "victory"),
            }

        # Состояние `fight` и близкие активные фазы — смотрим внутренние оверлеи боя:
        tiktok = getattr(sc, "tiktok", None)
        if tiktok is not None and not getattr(tiktok, "closed", True):
            vid = str(getattr(tiktok, "vid_id", "") or "")
            vt = _video_title(vid)
            short_part = clean_text(vt.split("—")[0].strip(), 28)
            return {
                "kind": "tiktok",
                "label": clean_text(f"ТикТок-вторжение • {short_part} • {m_label}", 92),
                "log_label": f"TikTok-вторжение «{vt}» во время боя «{m_label}»",
                "key": ("battle", mode, "tiktok", vid),
            }

        roulette = getattr(sc, "roulette", None)
        if roulette is not None and not getattr(roulette, "closed", True):
            return {
                "kind": "roulette",
                "label": f"Шот-рулетка Богини Пандемониума • {m_label}",
                "log_label": f"Шот-рулетка Богини Пандемониума в бою «{m_label}»",
                "key": ("battle", mode, "roulette"),
            }

        if bool(getattr(sc, "paused", False)):
            loc = f"{place}"
            return {
                "kind": "pause",
                "label": f"Пауза • {m_label} ({loc})",
                "log_label": f"Пауза боя «{m_label}» ({place})",
                "key": ("battle", mode, "pause", practice),
            }

        # Живой бой — включаем уровень/место, фазу или текущий дроп и таймер:
        song_pos = 0.0
        try:
            song_pos = float(sc._song_pos())
        except Exception:
            try:
                song_pos = float(getattr(sc, "battle_time", 0.0) or 0.0)
            except Exception:
                song_pos = 0.0
        t_str = mmss(song_pos)
        femboy = float(getattr(sc, "femboy_timer", 0.0) or 0.0) > 0.0

        drop_title = ""
        if mode == MODE_FAMSUL:
            try:
                from game.audio.music_timing import in_drop

                w = in_drop(song_pos)
                if w:
                    drop_title = str(w.get("title") or "")
            except Exception:
                drop_title = ""

        if practice:
            label = clean_text(f"Практика: {practice} • {m_label} • {t_str}", 92)
            log_label = f"Практика дропов «{str(practice).strip('«»')}» в режиме «{m_label}» ({place})"
        elif drop_title:
            short_drop = clean_text(" ".join(drop_title.replace("—", " ").split()), 40)
            label = clean_text(f"Бой: {m_label} • {short_drop} • {place} • {t_str}", 96)
            log_label = f"Бой «{m_label}» ({place}) — идёт {drop_title}"
        else:
            label = clean_text(f"Бой: {m_label} • {place} • Фаза {boss_phase} • {t_str}", 92)
            log_label = f"Бой «{m_label}» ({place})"

        if femboy:
            label = clean_text(f"{label} • Фембой-прилив", 100)

        # В `key` НЕ вкладываем таймер и фембой-флаг, иначе он менялся бы каждую секунду и спамил лог:
        return {
            "kind": "battle",
            "label": label,
            "log_label": log_label,
            "key": ("battle", mode, "fight", practice, drop_title),
        }

    # 3) Настройки (`SettingsScene` — 5 вкладок, из меню или поверх паузы):
    tab_lbl = _settings_tab_label(sc) if hasattr(sc, "tab") else ""
    if tab_lbl and (sname == "settings" or getattr(sc, "title", "") == "Настройки и управление"):
        listening = getattr(sc, "listening", None)
        diff_ov = getattr(sc, "difficulty_overlay", None)
        res_ov = getattr(sc, "resolution_overlay", None)
        if listening:
            label = f"Настройки • {tab_lbl} • Нажмите клавишу"
            log_label = f"Настройки — вкладка «{tab_lbl}» (переназначение клавиши для {listening[0]})"
            sub_key = ("listen", str(listening[0]) if isinstance(listening, (tuple, list)) and listening else "")
        elif diff_ov is not None:
            label = f"Настройки • Выбор сложности"
            log_label = f"Настройки — выбор сложности босса"
            sub_key = ("diff_overlay",)
        elif res_ov is not None:
            label = "Настройки • Выбор разрешения"
            log_label = "Настройки — выбор разрешения экрана"
            sub_key = ("resolution_overlay",)
        else:
            label = f"Настройки • {tab_lbl}"
            log_label = f"Настройки — вкладка «{tab_lbl}»"
            sub_key = _tab_index(sc)
        return {"kind": "settings", "label": label, "log_label": log_label, "key": ("settings", sub_key)}

    # 4) Интро перед боем (`IntroScene`):
    if sname == "intro" or cls_name == "IntroScene":
        m_label = _mode_label(str(getattr(sc, "mode", MODE_ANYA)))
        return {
            "kind": "intro",
            "label": f"Интро перед боем • {m_label}",
            "log_label": f"Интро с выбором ответа перед боем «{m_label}»",
            "key": ("intro", m_label),
        }

    # 5) Главное меню (`MainMenuScene`):
    if sname == "main_menu" or cls_name == "MainMenuScene":
        diff_ov = getattr(sc, "difficulty_overlay", None)
        if diff_ov is not None:
            return {
                "kind": "menu",
                "label": "Главное меню • Выбор сложности",
                "log_label": "Главное меню — окно выбора сложности",
                "key": ("main_menu", "difficulty"),
            }
        return {
            "kind": "menu",
            "label": "Главное меню",
            "log_label": "Главное меню",
            "key": ("main_menu",),
        }

    # 6) Выбор концовки, экран одной концовки, галерея и остальные `BaseScene` (музеи, кодекс, практика...):
    title_attr = clean_text(getattr(sc, "title", "") or "", 74)
    kind = _EXTRA_SCENE_KINDS.get(cls_name, "menu")
    if cls_name == "EndingChoiceScene" or sname == "ending_choice":
        label = "Выбор концовки"
        log_label = "Экран выбора одной из 6 концовок после победы"
        sub_key = ("ending_choice", getattr(sc, "mode", ""))
    elif cls_name == "EndingScene" or sname == "ending":
        entry = getattr(sc, "entry", {}) or {}
        etitle = clean_text(entry.get("title") if isinstance(entry, dict) else "", 60) or f"Концовка ({getattr(sc, 'ending_id', '')})"
        label = etitle
        log_label = f"Просмотр концовки «{etitle}»"
        sub_key = ("ending", str(getattr(sc, "ending_id", "")))
    else:
        label = title_attr or cls_name
        log_label = label
        page = getattr(sc, "page", None)
        sub_key = ("scene", label, int(page) if isinstance(page, int) else None)

    label = clean_text(f"{label}{_pager_suffix(sc)}", 88)
    return {"kind": kind, "label": label, "log_label": log_label, "key": sub_key}


def describe_context(app: Any) -> dict[str, Any]:
    """Возвращает полный контекст игрока с учётом видеоплеера, стека паузы и открытой консоли."""
    # A) Полноэкранный видеоплеер поверх всего:
    ov = getattr(app, "video_overlay", None)
    if ov is not None and not getattr(ov, "closed", True):
        vid = str(getattr(ov, "vid_id", "") or "")
        vt = _video_title(vid)
        ctx = {
            "kind": "video",
            "label": clean_text(f"Видео: {vt}", 78),
            "log_label": f"Видеоплеер: просмотр «{vt}» ({vid})",
            "key": ("video_overlay", vid),
        }
    else:
        # B) Сцены поверх паузы боя (настройки или практика, где бой остаётся замороженным):
        stack = list(getattr(app, "scene_stack", []) or [])
        if stack:
            top_ctx = _describe_scene(stack[-1], app)
            loc = top_ctx["label"]
            stack_kind = top_ctx["kind"] if top_ctx["kind"] in ("settings", "practice") else "overlay"
            ctx = {
                "kind": stack_kind,
                "label": clean_text(f"{loc} • пауза боя", 88),
                "log_label": f"{top_ctx['log_label']} (открыто поверх паузы боя)",
                "key": ("stack",) + tuple(top_ctx["key"]),
            }
            if not top_ctx["label"]:
                ctx["label"] = "Экран поверх паузы"
        else:
            # C) Базовая активная сцена:
            ctx = _describe_scene(getattr(app, "scene", None), app)

    return ctx


def build_window_title(app: Any, ctx: dict[str, Any] | None = None) -> str:
    """Строит итоговую строку заголовка окна из базовой версии и текущей ситуации игрока."""
    override = getattr(app, "window_title_override", None)
    if override:
        base_label = clean_text(override, 70)
        title = f"{base_label} — {WINDOW_TITLE_BASE}"
    else:
        info = ctx if ctx is not None else describe_context(app)
        title = f"{WINDOW_TITLE_BASE} — {clean_text(info['label'], 96)}"
    try:
        if getattr(app, "console", None) is not None and app.console.is_open:
            title = f"{title} [Консоль]"
    except Exception:
        pass
    return clean_text(title, 118)
