# -*- coding: utf-8 -*-
"""Боевая система: скан-коды на русской раскладке, мана/щит/парри/рывок/отражение, дропы по песне, субтитры, TikTok, Влад на 5с."""
from __future__ import annotations

import math
import pygame
import pytest

from game.audio.music_timing import DROP_WINDOWS, in_drop
from game.core.config import MODE_ANYA, MODE_FAMSUL, FEMBOY_DURATION
from game.game.subtitles import SubtitleRenderer
from tests.helpers import step, press_key


def test_movement_works_by_scancodes_in_russian_layout(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.boss_stun = 10.0
    b.invuln_timer = 99.0
    b.tiktok_timer = 9999.0
    # Симулируем русскую раскладку: нажата физическая «W» (scancode = KSCAN_W), но приходит key='ц' (Кириллица!):
    cyrl = ord("ц")
    app.input.feed_event(pygame.event.Event(pygame.KEYDOWN, key=cyrl, scancode=pygame.KSCAN_W, unicode="ц"))
    y0 = b.player_pos.y
    step(app, 30)
    app.input.feed_event(pygame.event.Event(pygame.KEYUP, key=cyrl, scancode=pygame.KSCAN_W, unicode=""))
    step(app, 2)
    assert b.player_pos.y < y0 - 20, f"на русской раскладке физическая W должна двигать вверх! y {y0} -> {b.player_pos.y}"

    # То же с биндом `up`: поставим `up` на физический скан-код T (23) — при русской «е» (scancode=23) работает!
    b.app.settings.bindings["up"] = [{"kind": "key", "key": pygame.K_t, "scancode": pygame.KSCAN_T}]
    b.player_pos.update(0.0, 100.0)
    app.input.held_scancodes.add(pygame.KSCAN_T)
    app.input.held_keycodes.add(ord("е"))  # кириллический код
    y1 = b.player_pos.y
    step(app, 20)
    app.input.held_scancodes.clear()
    app.input.held_keycodes.clear()
    assert b.player_pos.y < y1 - 15, "пользовательский бинд на скан-код должен работать при русской раскладке"


def test_max_hp_mana_and_abilities_costs_shield_parry_blink_dash(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert b.player_hp == 140.0 and b.max_player_hp == 140.0
    assert b.player_mana == pytest.approx(100.0)

    # 1) Выстрел стоит 2.5 маны (и при пустой мане шарики не летят!):
    m0 = b.player_mana
    assert b.try_shoot_mana((500, 0)) is True
    assert b.player_mana == pytest.approx(m0 - 2.5)
    assert any(p.get("from_player") for p in b.projectiles)

    # 2) В форме фембоя выстрел стоит 5.0 маны и выпускает 3 розовых сердца!
    assert b.try_femboy_ult()
    b.femboy_timer = 15.0
    b.shot_cd = 0.0
    pm0 = b.player_mana
    n_before = sum(1 for p in b.projectiles if p.get("from_player"))
    b.try_shoot_mana((b.player_pos.x, b.player_pos.y - 200))
    assert b.player_mana == pytest.approx(pm0 - 5.0)
    hearts = sum(1 for p in b.projectiles if p.get("kind") == "heart" and p.get("from_player"))
    assert hearts >= 3

    # 3) Фембой выше Боба (144 против 64):
    b.femboy_timer = 0.0
    im_norm = app.assets.bob_sprite("right", False, 0.0, femboy=False)
    assert im_norm.get_height() < 100
    from game.core.config import PLAYER_FEMBOY_HEIGHT, PLAYER_DRAW_HEIGHT
    assert PLAYER_FEMBOY_HEIGHT == 92 and PLAYER_DRAW_HEIGHT == 64

    # 4) Щит: 20 маны, 45 HP пузыря, 3.5 с:
    b.player_mana = 100.0
    bindings = b.app.settings.bindings
    # Сделаем щит через ввод по его бинду:
    sh_bind = bindings["shield"][0]
    m_pre = b.player_mana
    app.input.pressed_scancodes.add(int(sh_bind["scancode"]))
    b._update_player(1.0 / 60.0, app.input)
    app.input.pressed_scancodes.discard(int(sh_bind["scancode"]))
    assert b.shield_timer > 3.0 and b.shield_hp == pytest.approx(45.0)
    assert b.player_mana == pytest.approx(m_pre - 20.0)
    # Щит поглощает урон игроку:
    b.invuln_timer = 0.0
    b.parry_timer = 0.0
    hp_pre = b.player_hp
    b._hurt_player(30.0, source="test_shield")
    assert b.player_hp == hp_pre, "пузырь-щит должен полностью съесть урон 30 при 45 HP щита!"
    assert b.shield_hp == pytest.approx(15.0)

    # 5) Блинк (телепорт): 12 маны и перемещение на 230px в направлении прицела/движения:
    b.player_pos = pygame.Vector2(0.0, 0.0)
    b.player_mana = 50.0
    b.blink_cd = 0.0
    bl_bind = bindings["blink"][0]
    app.input.pressed_scancodes.add(int(bl_bind["scancode"]))
    b._update_player(1.0 / 60.0, app.input)
    app.input.pressed_scancodes.discard(int(bl_bind["scancode"]))
    assert b.blink_cd == pytest.approx(3.6)
    assert b.player_mana == pytest.approx(38.0, abs=0.25)
    # Перемещение на 230 px (если не упёрлось в дерево/проп):
    assert 150.0 < b.player_pos.length() <= 240.0

    # 6) Рывок (неуязвимость 0.26с и кд ~1.05с):
    b.dash_cd = 0.0
    dash_bind = bindings["dash"][0]
    app.input.pressed_scancodes.add(int(dash_bind["scancode"]))
    b._update_player(1.0 / 60.0, app.input)
    app.input.pressed_scancodes.discard(int(dash_bind["scancode"]))
    assert b.dash_cd > 0.5 and b.invuln_timer > 0.1


def test_parry_window_reflects_projectiles_and_prevents_damage(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.invuln_timer = 0.0
    b.shield_timer = 0.0
    b.player_mana = 100.0
    assert b.do_parry() is True
    assert b.parry_timer == pytest.approx(0.42) and b.parry_cd == pytest.approx(0.85)

    # Снаряд Сергея прямо перед игроком (в радиусе 95px) мгновенно отражается при парри!
    b.projectiles.clear()
    b.player_pos = pygame.Vector2(0, 0)
    b.projectiles.append({"kind": "mana", "from_player": False, "reflected": False,
                          "x": 60.0, "y": 0.0, "vx": -300.0, "vy": 0.0, "r": 12.0, "dmg": 20.0, "life": 3.0, "spin": 0.0, "age": 1.5})
    # Парри уже активно (`parry_timer > 0`), а `do_parry` имеет кд 0.85 — проверим, как `_hurt_player` или `_update_projectiles` отражает:
    hp0 = b.player_hp
    assert b._hurt_player(20.0, source="parry_test") is False, "в окне парирования игрок не получает урона!"
    assert b.player_hp == hp0
    # Повторное нажатие в кд не работает:
    assert b.do_parry() is False

    # Парри, сделанное когда снаряд рядом (сбросим кд для чистоты проверки мгновенного отражения):
    b.parry_cd = 0.0
    b.do_parry()
    assert any(p.get("reflected") and p.get("from_player") for p in b.projectiles if not p.get("from_player") or p.get("reflected")), "снаряд рядом должен отразиться!"


def test_slash_reflects_enemy_projectiles_and_damages_boss_not_companion(app):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.invuln_timer = 999.0
    b.slash_cd = 0.0
    b.player_pos = pygame.Vector2(0, 0)
    b.boss_pos = pygame.Vector2(90, 0)
    b.companion_pos = pygame.Vector2(200, 200)
    # Мышь направлена вправо (на Сергея):
    app.input.mouse_pos = (app.canvas.get_width() // 2 + 200, app.canvas.get_height() // 2)
    # Подправим камеру на игрока, чтобы `mouse_world_pos` смотрел вдоль +X от игрока:
    b.camera.center.update(b.player_pos)
    b.projectiles.clear()
    b.projectiles.append({"kind": "mana", "from_player": False, "reflected": False,
                          "x": 55.0, "y": 0.0, "vx": -250.0, "vy": 0.0, "r": 11.0, "dmg": 18.0, "life": 3.0, "spin": 0.0, "age": 1.5})
    bh0 = b.boss_hp
    assert b.do_slash() is True
    assert b.boss_hp < bh0, "дуга маны должна ранить Сергея рядом!"
    assert b.projectiles and (b.projectiles[0]["reflected"] or b.projectiles[0]["from_player"]), "дуга должна отразить снаряд!"


def test_demon_shot_drop_windows_exact_timing_and_final_drop_after_3_38(app):
    # 6 окон дропов и финальный после 218.59 (3:38.59, то есть после провала баса в 3:38!):
    starts = [round(w["start"], 2) for w in DROP_WINDOWS]
    assert starts == [17.3, 78.02, 108.57, 125.56, 171.45, 218.59], f"неожиданные окна дропов: {starts}"
    assert in_drop(17.4) is not None
    assert in_drop(108.8) is not None and "Мега-дроп" in in_drop(108.8)["title"]
    assert in_drop(50.0) is None and in_drop(150.0) is None
    assert in_drop(218.70) is not None and "ФИНАЛЬНЫЙ" in in_drop(218.70)["title"].upper()

    b = app.start_battle(MODE_FAMSUL, skip_intro=True, start_song_offset=214.0)
    b.invuln_timer = 9999.0
    b.tiktok_timer = 99999.0
    b.roulette_auto_timer = 99999.0
    app.music.song_time = 215.0
    assert not app.profile.is_unlocked("drop_finale")
    b._update_music_drops(1.0 / 60.0)
    assert not app.profile.is_unlocked("drop_finale"), "до 3:38 финальный дроп не должен выдаваться"

    app.music.song_time = 218.70
    b._update_music_drops(1.0 / 60.0)
    assert app.profile.is_unlocked("drop_finale"), "после 3:38 (218.59с) должна дать `drop_finale`!"


def test_famsul_subtitles_hidden_in_instrumental_breaks_and_ending_and_present_elsewhere(app):
    sr = SubtitleRenderer(font_manager=app.fonts, settings=app.settings)
    assert len(sr.cues) > 20, "LRC-файл субтитров должен быть распарсен"
    # В интервале 108.57..123.74 (мега-дроп без слов) субтитры строго выключены:
    for t in (108.60, 112.0, 120.0, 123.5):
        assert sr.active_cue(t) is None, f"на таймкоде {t} в мега-дропе НЕ должно быть субтитров!"
    # В конце трека >255.22 (последняя пустая метка 04:15.22):
    assert sr.active_cue(255.23) is None and sr.active_cue(260.0) is None

    # А на 2.0 с и 32.5 с есть реплики — проверим:
    assert sr.active_cue(2.0) is not None, "на 2-й секунде Фам Суль должна петь и быть субтитр!"
    assert sr.active_cue(32.5) is not None, "на 32.5 с после первого дропа должны быть субтитры!"
    # Проверяем, что сами субтитры реально рендерятся на холст (`render_to` возвращает True):
    s_test = pygame.Surface((1280, 720))
    assert sr.render_to(s_test, 2.0, position_y=120) is True
    assert sr.render_to(s_test, 110.0, position_y=120) is False


def test_tiktok_overlay_freezes_battle_and_song_time_without_starting_sketchbook(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 999.0
    step(app, 20)
    tt = b.trigger_tiktok(force=True)
    assert tt is not None and b.tiktok is not None
    step(app, 15)
    bt0 = b.battle_time
    st0 = app.music.song_time
    step(app, 60)
    assert b.battle_time == pytest.approx(bt0, abs=1e-6), "во время TikTok `battle_time` должен стоять!"
    assert app.music.song_time == pytest.approx(st0, abs=1e-6), "во время TikTok `song_time` должен стоять!"
    assert app.music.current_track == "famsul" and app.music.current_track != "menu"
    # Закрываем TikTok — бой продолжается с тем же треком песни:
    b.tiktok.close("skip")
    step(app, 10)
    assert b.tiktok is None
    step(app, 30)
    assert b.battle_time > bt0 + 0.3
    assert app.music.current_track == "famsul"


def test_pause_and_settings_practice_overlays_do_not_move_battle_or_switch_to_sketchbook(app):
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.invuln_timer = 999.0
    b.tiktok_timer = 9999.0
    b.roulette_auto_timer = 9999.0
    step(app, 25)
    b.paused = True
    step(app, 3)
    bt0, st0 = b.battle_time, app.music.song_time

    s = app.open_settings_overlay(origin=b)
    assert len(app.scene_stack) == 1 and app.scene is b
    assert s.from_battle is True and s.tab == 1, "настройки из боя должны открываться на вкладке «Управление»!"
    step(app, 40)
    assert b.battle_time == bt0 and app.music.song_time == st0
    assert app.music.current_track == "famsul", "оверлей настроек поверх паузы боя НЕ должен включать Sketchbook!"

    s.go_back()
    assert len(app.scene_stack) == 0 and b.paused is True

    pr = app.open_practice_menu()
    step(app, 30)
    assert b.battle_time == bt0 and app.music.song_time == st0
    assert app.music.current_track == "famsul"
    pr.go_back()
    assert len(app.scene_stack) == 0 and app.scene is b and b.paused is True
    assert app.music.current_track == "famsul"

    b._resume_from_pause()
    step(app, 30)
    assert b.battle_time > bt0 + 0.3 and app.music.current_track == "famsul"


def test_vlad_arrives_on_5th_second_after_watching_from_museum_and_normally_on_38_62_quietly(app):
    # 1) Через музей Влада: модалка -> «Я готов» -> досмотр до конца -> `session.vlad_ready_for_battle` = True:
    vm = app.open_section("vlad")
    vm.start_vlad_video()
    vo = app.video_overlay
    assert vo is not None and not vo.closed
    # При смотрении Влада музыка меню на паузе (строго без наложения `Sketchbook` поверх z.mp4!):
    assert app.music.paused is True
    for _ in range(600):
        app.step(0.04)
        if app.video_overlay is None or vo.closed:
            break
    app.step(1 / 60.0)
    assert vo.closed, "z.mp4 (11.9 с) должен доиграть до конца сам!"
    assert app.session.vlad_ready_for_battle is True, "после Влада в сессии должна быть готовность к раннему приходу Влада!"

    # 2) Запускаем битву режима АНЯ (проверяем, что приглашённый Влад приходит в ЛЮБОЙ бой, не только Фам Суль!):
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    assert b.mode == MODE_ANYA
    assert b.vlad_called is True and b._vlad_auto_timer == pytest.approx(5.0)
    assert app.session.vlad_ready_for_battle is False, "флаг переносится из сессии в таймер конкретного боя!"

    b.invuln_timer = 999999.0
    b.tiktok_timer = 999999.0
    b.tiktok_enabled = False

    # Честно идём реальным временем боя шагами `app.step` до 4.85 с — Влада ещё НЕТ:
    guard = 0
    while b.battle_time < 4.85 and guard < 1000:
        b.invuln_timer = 999.0
        app.step(0.05)
        guard += 1
    assert b.battle_time < 5.0
    assert not getattr(b, "_vlad_arrived", False), f"до 5-й секунды Влад не должен появляться (battle_time={b.battle_time})!"
    hp_before = b.boss_hp

    # Идём ещё ~0.3с боя — пересекаем 5-ю секунду -> Влад прилетает с `loud=True` (z.mp4), бьёт Сергею на 120 и стунит его!
    guard = 0
    while b.battle_time < 5.35 and guard < 100:
        b.invuln_timer = 999.0
        app.step(0.05)
        guard += 1
    assert getattr(b, "_vlad_arrived", False) is True, f"на 5-й секунде боя Влад обязан залететь! btime={b.battle_time}"
    assert b.boss_hp <= hp_before - 119.0, f"приход Влада бьёт Сергея на ~120 HP: {b.boss_hp} vs {hp_before}"
    assert b.boss_stun > 0.0

    # 3) Естественный заход Влада БЕЗ приглашения на 38–62 с — строго с `loud=False`:
    b3 = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b3.invuln_timer = 99999.0
    b3.tiktok_timer = 999999.0
    b3.tiktok_enabled = False
    b3.roulette_auto_timer = 999999.0
    calls = []
    orig_tv = b3.trigger_vlad_voice

    def spy_vlad(loud=False):
        calls.append((b3.battle_time, loud))
        return orig_tv(loud=loud)

    b3.trigger_vlad_voice = spy_vlad
    # Шагаем настоящим временем боя (dt=0.1 c) с самого начала боя до естественного прихода Влада (38–62 с):
    for _ in range(900):
        b3.invuln_timer = 999.0
        if b3.roulette is not None:
            b3.roulette.close("test")
            b3.roulette = None
        app.step(0.1)
        if calls:
            break
    assert 38.0 <= b3._vlad_scheduled_at <= 62.0
    assert calls, f"Влад должен прийти естественно на 38–62 с! btime={b3.battle_time}"
    when, is_loud = calls[0]
    assert 38.0 - 1e-2 <= when <= 62.5, f"естественный Влад должен прийти в окне 38..62 с, пришёл на {when}"
    assert is_loud is False, f"естественный Влад НЕ должен играть громкий z.mp4 (`loud=False`), а пришёл {is_loud}!"
