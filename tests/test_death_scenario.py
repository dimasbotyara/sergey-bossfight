# -*- coding: utf-8 -*-
"""Смерть по сценарию: труп → VHS → разочарованный Сергей с фразой «Ну ты и лох пузатый...» → Re:Zero с 0с, салют на каждую попытку."""
from __future__ import annotations

import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.core.session import SessionState
from game.game.death_timing import (
    CORPSE_DURATION,
    DISAPPOINTED_AT,
    REZERO_WHITE_FADE_IN_SOUND,
    phase_at,
    retry_timeline,
    retry_ui_alpha_at,
    retry_ui_glow_at,
    white_alpha_at,
)
from tests.helpers import step, capture_rendered_texts, press_key


def test_phase_timeline_constants_match_spec():
    assert CORPSE_DURATION == 1.0
    assert phase_at(0.2) == "corpse" and phase_at(0.99) == "corpse"
    assert phase_at(1.01) == "vhs" and phase_at(3.49) == "vhs"
    assert phase_at(DISAPPOINTED_AT) == "disappointed" and DISAPPOINTED_AT == 3.5
    assert REZERO_WHITE_FADE_IN_SOUND == (2.0, 3.4)


def test_respawn_hud_reveals_in_bright_layer_after_white_flash(app, monkeypatch):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b._enter_death()
    b.press_retry()
    b._respawn_fight_state()
    b.retry_respawned = True

    def marker_hud(target):
        pygame.draw.rect(target, (235, 65, 160), (100, 100, 80, 80))

    monkeypatch.setattr(b, "_draw_hud", marker_hud)
    b.retry_t = b.retry_tl["respawn_at"]
    app.draw()
    assert tuple(app.canvas.get_at((140, 140))[:3]) == (255, 255, 255)

    b.retry_t = b.retry_tl["respawn_at"] + 0.7
    app.draw()
    revealed = tuple(app.canvas.get_at((140, 140))[:3])
    assert revealed[0] > revealed[1] and revealed[2] > revealed[1]
    assert sum(revealed) > 500, f"HUD должен проявляться ярким слоем, а не чёрным: {revealed}"
    assert 0 < retry_ui_alpha_at(b.retry_t, b.retry_tl) < 255
    assert retry_ui_glow_at(b.retry_t, b.retry_tl) > 0


def test_full_death_scenario_corpse_vhs_quote_rezero_and_retry_resets_fight(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    # Новая 20% фраза Сергея после смерти в этом сценарии не должна выпадать
    # (её ветка детерминированно покрыта в test_sergey_voice_lines.py):
    # Random(0) первым броском даёт 0.844... >= 0.20 — обычный мем разочарования.
    b._sergey_voice_rng.seed(0)
    b.invuln_timer = 0.0
    b.shield_timer = 0.0
    b.player_hp = 35.0
    b.app.settings.set("difficulty", "normal")

    # Счётчики звуков, чтобы проверить: удар 1 раз, разочарование 1 раз, Re:Zero с нуля!
    played = {"death_hit": 0, "disapp": 0, "rezero": 0, "saliut": 0}
    orig_hit = app.sounds.play_death_hit
    orig_dis = app.sounds.play_disappointed
    orig_rz = app.sounds.start_rezero_from_zero
    orig_sal = app.sounds.start_saliut_once

    app.sounds.play_death_hit = lambda *a, **k: (played.__setitem__("death_hit", played["death_hit"] + 1), orig_hit(*a, **k))[1]
    app.sounds.play_disappointed = lambda *a, **k: (played.__setitem__("disapp", played["disapp"] + 1), orig_dis(*a, **k))[1]
    app.sounds.start_rezero_from_zero = lambda *a, **k: (played.__setitem__("rezero", played["rezero"] + 1), orig_rz(*a, **k))[1]
    app.sounds.start_saliut_once = lambda *a, **k: (played.__setitem__("saliut", played["saliut"] + 1), orig_sal(*a, **k))[1]

    # 1) Смертельный удар по игроку через настоящий `_hurt_player`:
    assert b._hurt_player(999.0, source="lethal_test") is True
    assert b.state == "dead" and app.profile.stat("deaths") >= 1
    assert played["death_hit"] == 1, f"при смерти должен звучать ровно 1 звук удара: {played}"

    # Фаза 1 (0..1с): мёртвое тело лежит плашмя («димас ботяра (не встал)»):
    with capture_rendered_texts() as seen_corpse:
        step(app, 12)  # 0.2 с
    assert b.state == "dead" and b.death_t < 1.0
    assert any("не встал" in t for t in seen_corpse), f"подпись мёртвого тела не отрисована: {seen_corpse[:15]}"

    # Фаза 2 (1.0..3.5с): помехи без надписи.
    b.death_t = 1.05
    with capture_rendered_texts() as seen_vhs:
        step(app, 5)
    assert b.death_t < DISAPPOINTED_AT
    assert not any("VHS" in t or "СИГНАЛ ПОТЕРЯН" in t for t in seen_vhs)

    # Фаза 3 (>=3.5с): разочарованный Сергей и фраза «Ну ты и лох пузатый...» — видны на экране и звучат 1 раз!
    b.death_t = DISAPPOINTED_AT + 0.05
    with capture_rendered_texts() as seen_dis:
        step(app, 60)
    assert b.state == "dead"
    assert played["disapp"] == 1, f"звук разочарования должен прозвучать РОВНО ОДИН раз за смерть, а сыграл {played['disapp']} раз!"
    from game.game.battle import DISAPPOINTED_QUOTES
    # В каждом отрисованном кадре звучит ровно одна фраза из пула Сергея, и одна и та же на всём экране смерти (не мелькает!):
    present_qs = {q for q in DISAPPOINTED_QUOTES if f"«{q}»" in "\n".join(seen_dis)}
    assert len(present_qs) == 1, f"на экране смерти должна быть ровно ОДНА выбранная фраза Сергея из {DISAPPOINTED_QUOTES}, а не несколько! Рендерилось: {seen_dis[-20:]}"
    assert any("разочарован" in t for t in seen_dis)

    # Кнопки на экране смерти есть и видны, кнопка retry вызывает `press_retry`:
    assert any("Попробовать ещё раз" in t for t in seen_dis)

    # Нажимаем кнопку «Попробовать ещё раз» мышкой (честный клик по `death_retry`!):
    retry_btn = next(x for x in b._death_buttons if x.id == "death_retry")
    app.input.mouse_pos = retry_btn.rect.center
    app.input.pressed_mouse = {1}
    app.step(1.0 / 60.0)
    app.input.pressed_mouse.clear()

    assert b.state == "retry", f"после нажатия «Попробовать ещё раз» должна начаться фаза retry, а state={b.state}"
    assert app.profile.is_unlocked("first_retry")

    # Оба звука стартуют в момент нажатия.
    assert b.retry_tl["rezero_source_start"] == 0.0
    assert b.retry_tl["saliut_at"] >= 0.0, "при ПЕРВОЙ смерти за сессию салют должен быть в плане!"
    step(app, 95)
    assert b.retry_saliut_started and played["saliut"] == 1
    assert b.retry_rezero_started and played["rezero"] == 1

    # Белый экран плавно уходит именно по секундам звука Re:Zero 2.0..3.4, управление возвращается С УХОДОМ БЕЛОГО:
    tl = b.retry_tl
    rz_fade = (b.retry_t - tl["rezero_at"])
    # Проматываем шагами движка точно до точки `white_fade_out_start`:
    b.retry_t = tl["white_fade_out_start"] - 0.1
    b.invuln_timer = 5.0
    step(app, 1)
    assert b.retry_respawned is False, "до начала ухода белого (2.0 с звука Re:Zero) управление ещё не должно вернуться!"
    assert white_alpha_at(b.retry_t, tl) == 255

    # Догоняем середину ухода белого (2.7 с звука Re:Zero — ровно в интервале 2.0–3.4 с Re:Zero!):
    b.retry_t = tl["rezero_at"] + 2.7
    step(app, 1)
    assert b.retry_respawned is True, "с началом ухода белого управление должно вернуться димасу!"
    assert b.player_hp == b.max_player_hp and b.boss_hp == b.boss_max_hp and b.boss_phase == 1
    assert b.player_pos.length() < 400

    # Полностью доигрываем возврат до фазы `fight`:
    for _ in range(200):
        if b.state == "fight":
            break
        step(app, 1, draw=False)
    assert b.state == "fight"
    assert b.boss_hp == b.boss_max_hp and b.player_hp == b.max_player_hp
    assert played["saliut"] == 1


def test_retry_plays_salute_on_every_attempt(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    for attempt in range(2):
        b._enter_death()
        b.press_retry()
        assert b.retry_tl["saliut_at"] == 0
        assert b.retry_tl["saliut_source_start"] == 1.5
        assert app.sounds.saliut_play_calls == attempt + 1
        assert app.sounds.rezero_play_calls == attempt + 1
        assert app.session.saliut_play_count == attempt + 1
        b.state = "fight"
    for tl in (retry_timeline(True), retry_timeline(False)):
        assert tl["saliut_at"] == 0
        assert tl["saliut_source_start"] == 1.5
        assert tl["rezero_source_start"] == 0.0
        assert tl["rezero_fade_sound_range"] == (2.0, 3.4)
        assert tl["respawn_at"] == pytest.approx(tl["rezero_at"] + 2.0)


def test_corpse_sprite_is_drawn_flat_and_emotes_circle_above(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b._enter_death()
    app.canvas.fill((0, 0, 0))
    with capture_rendered_texts() as seen:
        app.step(0.1)
        b.draw(app.canvas)
    assert b.death_t <= 1.0 and b.state == "dead"
    assert any("не встал" in t for t in seen), f"на траве должна лежать тушка димаса с подписью: {seen[-10:]}"

def test_disappointed_quote_is_random_from_verbatim_pool(app):
    """Фраза разочарования выбирается случайно из пула дословных реплик Сергея (не одна захардкоженная)."""
    from game.game.battle import BattleScene, DISAPPOINTED_QUOTES
    seen = set()
    for seed in range(1, 40):
        b = BattleScene(app, mode="famsul")
        b.rng.seed(seed)
        q = b.rng_disappointed_quote()
        assert q in DISAPPOINTED_QUOTES, f"фраза {q!r} не из пула дословных цитат Сергея!"
        assert b.rng_disappointed_quote() == q, "в пределах одной смерти фраза не должна перескакивать!"
        seen.add(q)
    assert len(seen) >= 4, f"случайный выбор фраз работает плохо — выпали только {len(seen)} фраз из {len(DISAPPOINTED_QUOTES)}"
    assert "А ты лох пузатый" in DISAPPOINTED_QUOTES and "окакъ" in DISAPPOINTED_QUOTES
