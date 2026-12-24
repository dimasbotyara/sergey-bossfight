# -*- coding: utf-8 -*-
"""Регрессионные тесты:
1) Звук у ТикТоков в бою (CH_VIDEO не ставится на паузу вместе с миром).
2) Плавные переходы UI без set_alpha() на SRCALPHA-поверхностях (защита от чёрного фона на SDL 2.32/SDL3).
3) Обучение: любые ящики/бочки, любые зелья с реальным восстановлением ресурсов на любом этапе,
   обязательное удержание E на обоих этапах блинка.
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pygame

from game.audio.sound_bank import CH_VIDEO, POOL_FIRST, SoundBank
from game.game.arena import Prop
from game.game.tutorial import BLINK_HOLD_REQUIRED, STAGES
from game.ui.modal_anim import draw_animated_panel
from game.ui.museums_overlay import MuseumsOverlay


def _hold_key(app, key, sc, duration: float, step: float = 0.05) -> None:
    app.input.feed_event(pygame.event.Event(pygame.KEYDOWN, key=key, scancode=sc, unicode=""))
    t = 0.0
    while t < duration:
        app.step(step)
        t += step
    app.input.feed_event(pygame.event.Event(pygame.KEYUP, key=key, scancode=sc))
    app.step(0.016)
    app.input.begin_frame()


def _tap_key(app, key, sc) -> None:
    app.input.feed_event(pygame.event.Event(pygame.KEYDOWN, key=key, scancode=sc, unicode=""))
    app.step(0.016)
    app.input.feed_event(pygame.event.Event(pygame.KEYUP, key=key, scancode=sc))
    app.step(0.016)
    app.input.begin_frame()


def test_pause_battle_audio_keeps_video_channel_for_tiktok():
    sb = SoundBank(settings=None)
    sb.available = True
    ch_video = MagicMock()
    ch_video.get_busy.return_value = True
    ch_video.get_sound.return_value = object()
    ch_sfx = MagicMock()
    ch_sfx.get_busy.return_value = True
    ch_sfx.get_sound.return_value = object()
    sb._channels = {CH_VIDEO: ch_video, POOL_FIRST: ch_sfx}

    # Во время тиктока keep_video=True: звук видео НЕ паузится, а SFX боя паузятся.
    sb.pause_battle_audio(keep_video=True)
    ch_video.pause.assert_not_called()
    ch_sfx.pause.assert_called_once()

    # Сброс и проверка обычной паузы боя (keep_video=False): паузятся оба.
    sb.resume_battle_audio()
    ch_video.reset_mock()
    ch_sfx.reset_mock()
    sb.pause_battle_audio(keep_video=False)
    ch_video.pause.assert_called_once()
    ch_sfx.pause.assert_called_once()


def test_battle_tiktok_does_not_pause_video_channel(app, monkeypatch):
    b = app.start_battle("famsul", skip_intro=True)
    calls = []
    orig = app.sounds.pause_battle_audio

    def spy(*, keep_video=False):
        calls.append(keep_video)
        return orig(keep_video=keep_video)

    monkeypatch.setattr(app.sounds, "pause_battle_audio", spy)
    ov = b.trigger_tiktok(force=True)
    assert ov is not None
    app.step(0.05)
    assert calls and calls[-1] is True


def test_modal_and_overlay_animations_avoid_srcalpha_set_alpha():
    for rel in (
        "game/ui/modal_anim.py",
        "game/ui/museums_overlay.py",
        "game/scenes/settings_menu.py",
    ):
        txt = Path(rel).read_text(encoding="utf-8")
        assert ".set_alpha(" not in txt, f"{rel} still calls .set_alpha() on SRCALPHA surface"
        assert "apply_alpha_safe" in txt


def test_animated_panel_and_museums_overlay_transparent_corners(app):
    # Проверяем, что углы вне скруглённой панели при анимации остаются прозрачными/фоновыми,
    # а не превращаются в чёрный прямоугольник.
    surf = pygame.Surface((1280, 720), pygame.SRCALPHA)
    surf.fill((120, 60, 180, 255))
    panel = pygame.Rect(400, 180, 480, 320)

    def _draw_body(dst):
        pygame.draw.rect(dst, (40, 200, 90, 255), panel, border_radius=24)

    draw_animated_panel(surf, panel, 0.08, 0.24, _draw_body, veil_alpha=0, start_scale=0.9, slide_y=0.0)
    # Угловой пиксель за пределами скруглённой панели должен остаться фиолетовым фоном (не чёрным).
    c = surf.get_at((panel.x + 2, panel.y + 2))
    assert c.r > 80 and c.b > 120

    # MuseumsOverlay в середине анимации открытия тоже не заливает углы чёрным.
    ov = MuseumsOverlay(app)
    ov.open_t = 0.12
    buf = pygame.Surface((1280, 720))
    buf.fill((90, 140, 200))
    ov.draw(buf)
    corner = buf.get_at((4, 4))
    assert corner.b > 40  # затемнённый фон, не глухой чёрный (0,0,0)


def test_tutorial_any_props_count_on_props_stage(app):
    b = app.start_tutorial()
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == "props") - 1
    b._next_stage()
    assert STAGES[b.stage][3] == "props"

    # Добавляем ДРУГИЕ (не тестовые) ящик и бочку далеко от игрока и ломаем именно их.
    extra_crate = Prop("crate", b.player_pos.x + 500, b.player_pos.y, app.assets.crate_surf, hp=30.0, solid=True, radius=20.0)
    extra_barrel = Prop("barrel", b.player_pos.x - 500, b.player_pos.y, app.assets.barrel_surf, hp=24.0, solid=True, radius=18.0)
    b.arena.props.extend([extra_crate, extra_barrel])
    b._props_alive_crates_start.add(id(extra_crate))
    b._props_alive_barrels_start.add(id(extra_barrel))

    # Тестовые цели остаются ЖИВЫМИ — ломаем только посторонние!
    assert all(p.alive for p in b._props_targets)
    extra_crate.alive = False
    app.step(0.016)
    assert STAGES[b.stage][3] == "props"
    extra_barrel.alive = False
    app.step(0.016)
    assert STAGES[b.stage][3] == "vlad"


def test_tutorial_any_potions_heal_and_advance_stages(app):
    b = app.start_tutorial()
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == "attack")
    b.player_hp = 20.0
    b.player_mana = 10.0
    # На НЕ-зельевом этапе любое зелье подбирается и реально восстанавливает ресурсы!
    b.pickups.append({"kind": "potion", "x": b.player_pos.x, "y": b.player_pos.y, "t": 0.0})
    b.pickups.append({"kind": "heart", "x": b.player_pos.x, "y": b.player_pos.y, "t": 0.0})
    app.step(0.016)
    assert b.player_mana >= 36.0
    assert b.player_hp == 40.0

    # На этапе pickup постороннее синее зелье тоже засчитывает этап!
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == "pickup") - 1
    b._next_stage()
    assert STAGES[b.stage][3] == "pickup"
    other_mana = {"kind": "potion", "x": b.player_pos.x, "y": b.player_pos.y, "t": 0.0}
    b.pickups.append(other_mana)
    b.player_mana = 10.0
    app.step(0.016)
    assert b.player_mana >= 36.0
    assert STAGES[b.stage][3] == "health_pickup"

    # На этапе health_pickup постороннее красное зелье тоже засчитывает этап!
    other_hp = {"kind": "heart", "x": b.player_pos.x, "y": b.player_pos.y, "t": 0.0}
    b.pickups.append(other_hp)
    b.player_hp = 20.0
    app.step(0.016)
    assert b.player_hp == 40.0
    assert STAGES[b.stage][3] == "props"


def test_tutorial_blink_requires_hold_on_both_stages(app):
    b = app.start_tutorial()
    b.arena.props.clear()
    b.stage = next(i for i, s in enumerate(STAGES) if s[3] == "blink_tap") - 1
    b._next_stage()
    assert STAGES[b.stage][3] == "blink_tap"

    # Двойной короткий тап E не засчитывает blink_tap и сразу сбрасывает КД.
    _tap_key(app, pygame.K_e, pygame.KSCAN_E)
    _tap_key(app, pygame.K_e, pygame.KSCAN_E)
    assert STAGES[b.stage][3] == "blink_tap"
    assert b.blink_cd == 0.0

    # Полноценное удержание E засчитывает blink_tap -> blink_far.
    _hold_key(app, pygame.K_e, pygame.KSCAN_E, BLINK_HOLD_REQUIRED + 0.12)
    assert STAGES[b.stage][3] == "blink_far"

    # Короткий тап E на blink_far (даже с курсором далеко) НЕ засчитывает этап.
    app.input.mouse_pos = (1200, 360)
    _tap_key(app, pygame.K_e, pygame.KSCAN_E)
    assert STAGES[b.stage][3] == "blink_far"
    assert b.blink_cd == 0.0

    # Полноценное удержание E с курсором далеко засчитывает blink_far -> ult.
    _hold_key(app, pygame.K_e, pygame.KSCAN_E, BLINK_HOLD_REQUIRED + 0.12)
    assert STAGES[b.stage][3] == "ult"
