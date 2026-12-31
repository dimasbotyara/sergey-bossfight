# -*- coding: utf-8 -*-
"""Блинк к курсору с кругом дальности, пробки, вихрь «67», Влад и чистая поляна после смерти."""
from __future__ import annotations

import math

import pygame
import pytest

from game.core.config import BLINK_RANGE, BLINK_RING_DELAY, ENEMY_DAMAGE_BASE_MULT, MODE_ANYA, MODE_FAMSUL, PLAYER_RADIUS
from game.game.battle import CORK_AIM_MIN_DIST, CORK_AIM_SPREAD, VORTEX_RADIUS
from game.scenes.main_menu import POKE_PHRASES
from tests.helpers import capture_rendered_texts


def _battle(app, mode=MODE_ANYA):
    # Тесты меряют абсолютный урон — фиксируем сложность.
    app.settings.set("difficulty", "normal", save=False)
    b = app.start_battle(mode, skip_intro=True)
    b.boss_attack_cd = b.comp_attack_cd = b.tiktok_timer = b.roulette_auto_timer = 9999.0
    b.arena.props.clear()
    b.boss_pos.update(-700.0, 0.0)
    b.companion_pos.update(-760.0, 0.0)
    b.player_pos.update(0.0, 0.0)
    return b


def _key(app, kind, key=pygame.K_e, sc=pygame.KSCAN_E):
    app.input.feed_event(pygame.event.Event(kind, key=key, scancode=sc, unicode=""))


def _aim(b, monkeypatch, x, y):
    monkeypatch.setattr(b, "mouse_world_pos", lambda: (x, y))


# --------------------------------------------------------------- блинк
@pytest.mark.parametrize("cursor", [(90.0, -120.0), (900.0, 1200.0)])   # рядом и далеко за пределом
def test_blink_goes_to_the_cursor_not_where_the_player_walks(app, monkeypatch, cursor):
    b = _battle(app)
    _aim(b, monkeypatch, *cursor)
    app.input.held_scancodes.add(pygame.KSCAN_A)               # идём влево — блинк не требует разворота
    app.step(1 / 60)
    assert b.blink_cd == 0.0, "без нажатия блинка нет"
    before = pygame.Vector2(b.player_pos)
    assert before.x < 0.0
    app.input.held_scancodes.discard(pygame.KSCAN_A)
    _key(app, pygame.KEYDOWN)                                   # зажали E — целимся, прыжка ещё нет
    app.step(0.0)
    assert b.blink_cd == 0.0 and tuple(b.player_pos) == pytest.approx(tuple(before), abs=0.5)
    _key(app, pygame.KEYUP)                                     # отпустили E — прыжок к курсору
    app.step(0.0)
    assert b.blink_cd == pytest.approx(3.6), "прыжок случился при отпускании"
    step_to_cursor = pygame.Vector2(cursor) - before
    if step_to_cursor.length() > BLINK_RANGE:                  # далеко — на всю дальность в его сторону
        step_to_cursor.scale_to_length(BLINK_RANGE)
    assert tuple(b.player_pos) == pytest.approx(tuple(before + step_to_cursor), abs=0.5)


def test_quick_tap_inside_one_frame_still_blinks(app, monkeypatch):
    b = _battle(app)
    _aim(b, monkeypatch, 100.0, 0.0)
    _key(app, pygame.KEYDOWN)
    _key(app, pygame.KEYUP)
    app.step(1 / 60)
    assert tuple(b.player_pos) == pytest.approx((100.0, 0.0), abs=0.5)


def test_blink_fires_on_release_and_lost_input_counts_as_release(app, monkeypatch):
    b = _battle(app)
    _aim(b, monkeypatch, 100.0, 0.0)
    _key(app, pygame.KEYDOWN)
    app.step(1 / 60)
    assert b.blink_cd == 0.0, "пока E зажата — прицеливаемся, прыжка нет"
    assert tuple(b.player_pos) == pytest.approx((0.0, 0.0), abs=0.5)
    app.input.clear_all()                                      # окно свернули ПОСЛЕ нажатия: held пуст = отпустили
    app.step(1 / 60)
    assert b.blink_cd == pytest.approx(3.6), "потеря ввода = отпускание: прыжок случился один раз"
    assert tuple(b.player_pos) == pytest.approx((100.0, 0.0), abs=0.5)
    app.step(1 / 60)
    assert tuple(b.player_pos) == pytest.approx((100.0, 0.0), abs=0.5), "второго прыжка нет"


def test_holding_blink_fades_in_a_translucent_green_ring(app):
    b = _battle(app)
    b.cheat_god = True
    for _ in range(90):
        app.step(1 / 60)
    b.hazards.clear()
    b.projectiles.clear()

    def frame():
        surf = pygame.Surface(app.canvas.get_size())
        surf.fill((90, 130, 80))
        b._draw_blink_range(surf)
        return surf

    centre = b.camera.world_to_screen_xy(b.player_pos.x, b.player_pos.y)
    inside = (int(centre[0] + BLINK_RANGE * 0.5), int(centre[1]))
    outside = (int(centre[0] + BLINK_RANGE * 1.3), int(centre[1]))
    plain = (90, 130, 80, 255)

    b._blink_hold = BLINK_RING_DELAY - 0.05
    assert frame().get_at(inside) == plain, "до полсекунды круга нет"
    b._blink_hold = BLINK_RING_DELAY + 0.05
    early = frame().get_at(inside)
    b._blink_hold = BLINK_RING_DELAY + 1.0
    full = frame()
    assert plain[1] < early.g < full.get_at(inside).g, "круг проявляется плавно"
    # Полупрозрачная зелёная заливка: трава под ней видна (никакого чёрного квадрата), снаружи чисто.
    fill = full.get_at(inside)
    assert fill.g > plain[1] + 10 and fill.r >= 60 and fill.b >= 60 and fill.g < 220
    assert full.get_at(outside) == plain
    corner = (int(centre[0] + BLINK_RANGE * 0.9), int(centre[1] - BLINK_RANGE * 0.9))
    assert full.get_at(corner) == plain, "в углу квадрата вокруг круга фон не тронут"


# --------------------------------------------------------------- пробки
def _bounce(b, player, r=14.0):
    """Пробка бьётся в правый край арены; возвращает, насколько близко пройдёт рикошет."""
    from game.core.config import ARENA_SAFE_RADIUS

    b.player_pos.update(*player)
    cork = {"kind": "cork", "from_player": False, "x": ARENA_SAFE_RADIUS - r - 1.0, "y": 0.0,
            "vx": 320.0, "vy": 40.0, "r": r, "bounces_left": 10, "life": 9.0, "dmg": 13.0, "age": 0.0}
    b.projectiles = [cork]
    b._update_projectiles(1 / 60)
    assert cork["bounces_left"] == 9 and cork["vx"] < 0
    assert math.hypot(cork["vx"], cork["vy"]) == pytest.approx(math.hypot(320.0, 40.0))
    to = pygame.Vector2(player[0] - cork["x"], player[1] - 28.0 - cork["y"])
    heading = pygame.Vector2(cork["vx"], cork["vy"]).normalize()
    return abs(heading.cross(to))


def test_cork_ricochets_pass_near_the_player_but_not_always_through_them(app):
    b = _battle(app)
    misses = [_bounce(b, (0.0, 260.0)) for _ in range(120)]
    hit = 14.0 + PLAYER_RADIUS
    assert max(misses) <= hit * CORK_AIM_SPREAD + 6.0, "рикошет всегда рядом"
    assert any(m > hit for m in misses), "но не наводится прямо в игрока"
    assert sum(m <= hit for m in misses) > 20, "и не заметишь — попадёт"


def test_cork_right_next_to_the_wall_bounces_normally(app):
    b = _battle(app)
    b.player_pos.update(1100.0, 60.0)
    from game.core.config import ARENA_SAFE_RADIUS

    cork = {"kind": "cork", "from_player": False, "x": ARENA_SAFE_RADIUS - 15.0, "y": 0.0,
            "vx": 320.0, "vy": 0.0, "r": 14.0, "bounces_left": 10, "life": 9.0, "dmg": 13.0, "age": 0.0}
    assert b.player_pos.distance_to((cork["x"], 0.0)) < CORK_AIM_MIN_DIST
    b.projectiles = [cork]
    b._update_projectiles(1 / 60)
    assert (cork["vx"], cork["vy"]) == pytest.approx((-320.0, 0.0))


# --------------------------------------------------------------- вихрь «67»
def _run_vortex(app, *, dash_at=None, blink_at=None):
    """Игрок стоит в центре воронки, с 0.3 с бежит вниз. Возвращает (бой, потеряно HP)."""
    b = _battle(app)
    b._respawn_fight_state()
    b.arena.props.clear()
    b.boss_attack_cd = b.comp_attack_cd = b.tiktok_timer = b.roulette_auto_timer = 9999.0
    b.boss_pos.update(-700.0, 0.0)
    b.player_pos.update(0.0, 0.0)
    b.invuln_timer = 0.0
    assert b.trigger_attack("vortex_67")
    assert [h["r"] for h in b.hazards] == [VORTEX_RADIUS]
    dt, t = 1 / 60, 0.0
    hp = b.player_hp
    while any(h["kind"] == "vortex" for h in b.hazards):
        app.input.begin_frame()
        if t >= 0.3:
            app.input.held_scancodes.add(pygame.KSCAN_S)
        if dash_at is not None and abs(t - dash_at) < dt / 2:
            app.input.pressed_scancodes.add(pygame.KSCAN_SPACE)
        if blink_at is not None and abs(t - blink_at) < dt / 2:
            assert b.try_blink((b.player_pos.x, b.player_pos.y + 900.0))
        b.update(dt, app.input)
        t += dt
    app.input.clear_all()
    return b, hp - b.player_hp


@pytest.mark.parametrize("escape", [{}, {"dash_at": 1.5}, {"blink_at": 1.5}, {"dash_at": 3.7}])
def test_vortex_cannot_be_left_on_foot_or_with_only_one_jump(app, escape):
    # dash_at=3.7: рывок в момент взрыва даёт неуязвимость, но из воронки не спасает.
    _, lost = _run_vortex(app, **escape)
    assert lost == pytest.approx(20.0 * ENEMY_DAMAGE_BASE_MULT), escape


@pytest.mark.parametrize("dash_at, blink_at", [(1.2, 1.4), (1.7, 1.5), (3.0, 3.2)])
def test_dash_and_blink_together_escape_the_vortex(app, dash_at, blink_at):
    _, lost = _run_vortex(app, dash_at=dash_at, blink_at=blink_at)
    assert lost == 0.0


def test_two_overlapping_vortexes_blow_up_as_one_hit(app):
    b = _battle(app)
    b.boss_phase = 3
    b.boss_pos.update(-700.0, 0.0)
    assert b.trigger_attack("vortex_67")
    first, second = [h for h in b.hazards if h["kind"] == "vortex"]
    b.player_pos.update((first["x"] + second["x"]) / 2, (first["y"] + second["y"]) / 2)
    for hz in (first, second):
        assert b.player_pos.distance_to((hz["x"], hz["y"])) <= hz["r"]
        hz["t"] = hz["warn_dur"] + hz["dur"]
    b.invuln_timer = 0.0
    hp = b.player_hp
    b._update_hazards(1 / 60)
    assert hp - b.player_hp == pytest.approx(20.0 * ENEMY_DAMAGE_BASE_MULT)


# --------------------------------------------------------------- Влад
@pytest.mark.parametrize("mode", [MODE_ANYA, MODE_FAMSUL])
def test_vlad_drains_240_while_sergey_is_stunned_for_five_seconds(app, mode):
    b = _battle(app, mode)
    b.cheat_god = True
    b.boss_pos.update(200.0, 0.0)
    assert b.trigger_attack("eye_lasers") and b.trigger_attack("bullet_ring")
    hp = b.boss_hp
    assert b.trigger_vlad_voice()
    assert b.boss_hp == hp, "никакого мгновенного удара"
    assert b.boss_stun == pytest.approx(5.0) and b._vlad_cd == pytest.approx(28.0)
    assert not [pf for pf in b.perfs if not pf.get("scripted")], "начатые приёмы брошены"

    b.boss_attack_cd = 0.0
    cast: list[str] = []
    b.trigger_attack = cast.append
    pos = pygame.Vector2(b.boss_pos)
    lost = [0.0]
    for _ in range(49):                       # 4.9 с: стоит, не колдует и теряет здоровье
        b._update_boss(0.1)
        b._update_vlad(0.1)
        lost.append(hp - b.boss_hp)
    assert not cast and b.boss_pos == pos and b.boss_stun > 0
    assert [now - was for was, now in zip(lost, lost[1:])] == pytest.approx([4.8] * 49)
    for _ in range(2):
        b._update_boss(0.1)
        b._update_vlad(0.1)
    assert cast and b.boss_stun == 0.0
    assert hp - b.boss_hp == pytest.approx(240.0)


def test_shooting_towards_the_vlad_badge_does_not_call_him(app):
    b = _battle(app)
    app.draw()
    app.input.mouse_pos = b.vlad_badge_rect.center
    app.input.pressed_mouse.add(1)
    app.input.held_mouse.add(1)
    app.step(1 / 60)
    assert b._vlad_cd == 0.0 and b._vlad_active_t == 0.0
    assert b.player_mana < b.max_player_mana, "это обычный выстрел"


def test_vlad_sends_red_sound_waves_into_sergey(app):
    b = _battle(app)
    b.cheat_god = True
    b.boss_pos.update(230.0, -40.0)
    red = (255, 58, 72, 255)

    def red_pixels():
        canvas = app.draw()
        return sum(canvas.get_at((x, y)) == red for x in range(0, 1280, 2) for y in range(0, 720, 2))

    assert red_pixels() == 0
    app.input.pressed_scancodes.add(pygame.KSCAN_V)
    for _ in range(60):
        app.step(1 / 60)
    assert red_pixels() > 200
    assert b._stun_source == "Влад", "HUD должен подписать стан как «оглушён (Влад)»"
    for _ in range(300):
        app.step(1 / 60)
    assert b._vlad_active_t > 0 and red_pixels() == 0, "волны кончаются вместе с оглушением"


def test_drop_groove_spawns_tinted_music_notes_from_rpgiab_pack(app):
    b = _battle(app, MODE_FAMSUL)
    app.music.song_time = 20.0  # внутри окна дропа №1 (17.30–31.66)
    variants = b._note_variant_arrays((255, 80, 130))
    assert variants is not None and len(variants) == 7, "нота из rpgiab-пакa должна краситься в угловые варианты"
    assert b._note_variant_arrays((255, 80, 130)) is variants, "варианты кэшируются по цвету"
    # Повёрнутая+отмасштабированная нота собирается БЕЗ pygame.transform (rotozoom на SDL 2.32
    # теряет SRCALPHA → чёрные квадраты): проверяем готовую поверхность как видит её blit.
    icon = b._note_surface((255, 80, 130), 20, 1.1, 220)
    assert icon is not None and icon.get_flags() & pygame.SRCALPHA, "нота обязана быть SRCALPHA (иначе чёрный фон)"
    assert icon.get_masks()[3] != 0, "у ноты обязан быть НАСТОЯЩИЙ канал альфы в масках формата (Surface(SRCALPHA) на XRGB его не даёт)"
    assert icon.get_at((0, 0))[3] == 0, "угол повёрнутой ноты прозрачный, а не чёрный квадрат"
    import numpy as _np
    assert int(_np.max(pygame.surfarray.array_alpha(icon))) == 220, "тело ноты непрозрачное (затухание 220 вшито в массив)"
    ghost = b._note_surface((255, 80, 130), 0, 1.0, 0)
    assert ghost is not None and int(_np.max(pygame.surfarray.array_alpha(ghost))) == 0, "затухание вшито в массив альфы (без set_alpha)"
    surf = pygame.Surface(app.canvas.get_size())
    b._draw_drop_rainbow_ring(surf)
    assert b._groove_notes, "на бите взлетают нотки-иконки"
    palette = ((255, 80, 130), (255, 190, 60), (120, 245, 95), (80, 215, 255), (175, 100, 255))
    assert all(n["color"] in palette for n in b._groove_notes)


def test_pause_buttons_have_distinct_rpgiab_icons_like_main_menu(app):
    from game.ui.widgets import Button
    for bid, icon_name in (("pause_resume", "arrow_play"), ("pause_restart", "arrow_refresh"),
                           ("pause_settings", "settings_gear"), ("pause_menu", "arrow_left")):
        btn = Button((0, 0, 400, 44), "Кнопка", lambda: None, button_id=bid)
        surf = pygame.Surface((420, 60), pygame.SRCALPHA)
        btn.draw(surf, app)
        assert Button._icons.get(icon_name) is not None, f"иконка {icon_name} для {bid} не загрузилась из пака"


def test_vlad_leaves_when_the_player_dies(app):
    b = _battle(app)
    assert b.trigger_vlad_voice()
    b._enter_death()
    assert b._vlad_active_t == 0.0
    b.press_retry()
    for _ in range(260):
        app.step(1 / 60)
    assert b.state == "fight" and b.boss_hp == b.boss_max_hp, "на новую жизнь урон не переносится"


# --------------------------------------------------------------- экраны конца боя
@pytest.mark.parametrize("ending", ["death", "victory"])
def test_death_and_victory_screens_have_no_emotes(app, ending):
    b = _battle(app)
    b._spawn_boss_emotes(["evil"], count=8)
    assert app.emote_sys.particles
    if ending == "death":
        b._enter_death()
    else:
        b.damage_boss(b.boss_hp + 1)
    for frame in range(240):                  # все фазы смерти / реплики победного диалога
        app.step(1 / 30)
        assert not app.emote_sys.particles, frame
        if ending == "victory" and frame % 40 == 39 and b.dialogue is not None:
            b.dialogue.advance()
    assert b.state == ("dead" if ending == "death" else "victory")


def test_main_menu_says_who_is_the_loser(app, monkeypatch):
    scene = app.scene
    scene.dismiss_tutorial()
    # Статичной надписи «кликаешь=лох» в главном меню больше нет:
    with capture_rendered_texts() as texts:
        app.draw()
    assert not any("кликаешь=лох" in text for text in texts)
    assert "кликаешь=лох" in POKE_PHRASES

    class _PokeRng:
        def choice(self, seq):
            return "кликаешь=лох" if tuple(seq) == POKE_PHRASES else seq[0]

    monkeypatch.setattr(scene, "rng", _PokeRng())
    for _ in range(3):
        scene.poke_sergey()
    assert scene.poke_bubble == "кликаешь=лох"
    with capture_rendered_texts() as texts:
        app.draw()
    assert any("кликаешь=лох" in text for text in texts)


# --------------------------------------------------------------- смерть
def test_death_screen_has_no_attacks_or_projectiles_left(app):
    b = _battle(app)
    for att in ("air_raid_hymn", "famsul_corks", "rocket_warning", "gas_cloud", "vortex_67"):
        assert b.trigger_attack(att)
    b.boss_attack_cd = 9999.0
    for _ in range(150):
        b.invuln_timer = 9999.0
        app.step(1 / 60)
    assert b.hazards and b.projectiles
    b.invuln_timer = b.parry_timer = b.shield_timer = 0.0
    b._spawn_enemy_proj("orb", b.player_pos.x, b.player_pos.y - 28, 0.0, 0.0, dmg=9999.0)

    for _ in range(3):                        # смерть прилетает посреди кадра
        app.step(1 / 60)
    assert b.state == "dead"
    for _ in range(120):
        app.step(1 / 60)
        assert not (b.projectiles or b.hazards or b.planes or b.perfs or b._field_attacks)
        assert not (b.fx.craters or b.fx.explosion_sprites or b.fx.waves)
    app.draw(app.canvas)
