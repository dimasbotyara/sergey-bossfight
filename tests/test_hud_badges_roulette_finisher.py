# -*- coding: utf-8 -*-
"""Запрошенные правки: HUD без правых плашек и подсказки, рулетка только сама,
мемы выключены на добивании, цвета возвращаются после конца песни добивания,
ачивка «Ощутил ауру» и честный урон за текущий бой на экране победы."""
from __future__ import annotations

import pygame
import pytest

from game.core.config import MODE_FAMSUL
from game.data.achievements import ACHIEVEMENT_MAP
from game.fx.finisher import COLOR_RETURN_DURATION
from tests.helpers import capture_rendered_texts, click_pos, press_key, step


def _battle(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.state = "fight"
    b.boss_attack_cd = 9999.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0
    return b


def test_roulette_cannot_be_opened_manually_but_auto_timer_still_works(app):
    b = _battle(app)
    app.draw(app.canvas)
    # Клавиша B больше ничего не открывает:
    press_key(app, pygame.KSCAN_B)
    assert b.roulette is None
    # Клик по бывшему месту кнопки рулетки в HUD — тоже ничего:
    click_pos(app, (app.canvas.get_width() - 130, 130))
    assert b.roulette is None
    # А авто-появление по таймеру работает как раньше:
    b.roulette_auto_timer = 0.01
    step(app, 5)
    assert b.roulette is not None


def test_aura_achievement_definition(app):
    info = ACHIEVEMENT_MAP["aura_felt"]
    assert info["title"] == "Ощутил ауру"
    assert info["desc"] == "Прослушайте песню добивания до конца"
    assert info["secret"] is False
    assert info["target"] == 1


def _win(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 9999.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0
    b.damage_boss(b.boss_hp + 100.0)   # с оверкиллом +100 сверху
    assert b.state == "victory"
    assert b.finisher is not None
    return b


def test_memes_are_muted_during_finisher_and_restored_on_leave(app):
    b = _win(app)
    assert app.sounds.memes_muted is True
    app.sounds.last_played_meme = "before-finisher"
    assert app.sounds.play_meme("correct", volume=1.0, cooldown=0.0) is None
    assert app.sounds.last_played_meme == "before-finisher"
    assert app.sounds.play_sergey_voice("sergey_anything", cooldown=0.0) is None
    assert b._play_sergey_voice("sergey_anything") is None
    # Уход из боя снимает мьют — мемы снова играют вне добивания:
    b.leave()
    assert app.sounds.memes_muted is False


def test_victory_card_damage_counts_only_this_battle(app):
    b = _battle(app)
    # Карьерная статистика огромная — карточка победы не должна её показывать:
    app.profile.add_stat("damage_dealt", 99999.0, save=False)
    b.invuln_timer = 9999.0
    boss_max = float(b.boss_max_hp)
    b.damage_boss(b.boss_hp + 100.0)
    assert b.state == "victory"
    # Урон за бой = фактически снятые HP (без оверкилла последнего удара):
    assert b.damage_dealt == pytest.approx(boss_max)
    assert b.damage_dealt <= boss_max + 1e-6
    # А накопительная статистика профиля при этом продолжилась как раньше:
    assert app.profile.stat("damage_dealt") == pytest.approx(99999.0 + boss_max + 100.0)
    # И карточка рисует именно урон за бой:
    f = b.finisher
    f.elapsed = f.menu_at + 1.0
    f.update(0.0)
    with capture_rendered_texts() as texts:
        app.draw(app.canvas)
    idx = texts.index("Урон нанесён")
    assert texts[idx + 1] == str(int(round(boss_max)))


def test_colors_return_smoothly_after_finisher_song_ends(app):
    b = _win(app)
    f = b.finisher
    # Укорачиваем песню для теста: файл закончится на 12-й секунде таймлайна.
    f.set_song_duration(f.start_offset + 12.0)
    assert f.song_end_at == pytest.approx(12.0)

    # Пока песня играет — мир строго бело-чёрный:
    f.elapsed = 11.9
    f.update(0.0)
    assert f.song_finished is False
    assert f.bw_active is True
    assert f.bw_blend == pytest.approx(1.0)

    # Песня закончилась — начинается плавное растворение ч/б в цветах:
    f.elapsed = 12.0 + COLOR_RETURN_DURATION / 2.0
    f.update(0.0)
    assert f.song_finished is True
    assert f.bw_active is True
    assert f.bw_blend == pytest.approx(0.5, abs=0.05)
    app.canvas.fill((255, 255, 255))
    app.draw(app.canvas)
    assert app.canvas.get_at((2, 2))[:3] != (255, 255, 255)   # уже не чисто белый мир

    # Через COLOR_RETURN_DURATION после конца песни цвета вернулись полностью:
    f.elapsed = 12.0 + COLOR_RETURN_DURATION + 0.1
    f.update(0.0)
    assert f.bw_blend == pytest.approx(0.0)
    assert f.bw_active is False

    # И ачивка «Ощутил ауру» выдана за то, что песню дослушали до конца:
    b._update_finisher(0.0)
    assert app.profile.is_unlocked("aura_felt") is True


def test_aura_achievement_not_granted_before_song_ends(app):
    b = _win(app)
    f = b.finisher
    f.set_song_duration(f.start_offset + 12.0)
    f.elapsed = 12.0 - 0.5
    f.update(0.0)
    b._update_finisher(0.0)
    assert app.profile.is_unlocked("aura_felt") is False
    f.elapsed = 12.0 + 0.1
    f.update(0.0)
    b._update_finisher(0.0)
    assert app.profile.is_unlocked("aura_felt") is True
