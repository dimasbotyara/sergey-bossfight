import random

import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.data.codex_data import ALL_CODEX_IDS, CODEX_LIST
from game.data.drink_data import DRINKS
from game.game.roulette import RouletteRound


def test_original_sergey_photos_are_default_and_switchable(app):
    a = app.assets
    image = a.sergey['lasers']
    assert image.get_at((0, 0)).a == 255
    assert image.get_width() / image.get_height() == pytest.approx(672 / 1536, abs=0.02)
    x, y = a.eye_rel_in_img['lasers'][0]
    assert x == pytest.approx(310 / 672) and y == pytest.approx(617 / 1536)
    a.set_sergey_background(False)
    assert a.sergey['lasers'].get_at((0, 0)).a == 0
    a.set_sergey_background(True)
    assert a.sergey['lasers'] is image


def test_original_game_drinks_are_the_full_set_without_smells_or_colors():
    from collections import Counter
    expected = {
        "hellmouth": ("Хеллмаут", "Hellmouth", 1),
        "hellquila": ("Хеллкила", "Hellquila", 5),
        "water": ("Вода", "Water", -3),
        "hellspirytus": ("Хеллспиритус", "Hellspirytus", 9),
        "lucifabsinthe": ("Люцифабсент", "Lucifabsinthe", 1),
        "belphemead": ("Бельфемед", "Belphemead", 1),
        "asmoretto": ("Асморетто", "Asmoretto", 1),
        "satavodka": ("Сатаводка", "Satavodka", 5),
        "mammotreau": ("Маммотрё", "Mammotreau", 5),
        "leviavit": ("Левиавит", "Leviavit", 5),
        "beelzebourbon": ("Вельзебурбон", "Beelzebourbon", 5),
    }
    assert set(DRINKS) == set(expected)
    for did, (ru, en, abv) in expected.items():
        d = DRINKS[did]
        assert (d["name"], d["orig"], d["abv"]) == (ru, en, abv), did
        # Никаких запахов и цветов-различителей: все рюмки одинаковые!
        assert not ({"smell_honest", "smell_alt", "liquid", "rim", "glow", "glass", "ice", "steam"} & set(d)), did
    assert Counter(d["abv"] for d in DRINKS.values()) == {-3: 1, 1: 4, 5: 5, 9: 1}
    seen = set()
    rng = random.Random(13)
    for _ in range(200):
        r = RouletteRound(rng=rng)
        assert len(set(r.drink_ids())) == 3
        seen.update(r.drink_ids())
    assert seen == set(DRINKS)


def test_gas_attack_telegraphs_then_plays_sound_damages_and_expires(app, monkeypatch):
    b = app.start_battle(MODE_ANYA)
    sounds = []
    monkeypatch.setattr(app.sounds, 'play_meme', lambda name, **kw: sounds.append(name))
    assert b.trigger_attack('gas_cloud')
    assert 'gas_cloud' in b.app.profile.data['discovered_attacks']
    hp = b.player_hp
    b._update_hazards(1.0)
    assert b.player_hp == hp and not sounds
    b._update_hazards(0.21)
    assert len(sounds) == 1
    assert sounds[0].lower() in {'bark-fart_xrsy1he', 'perdezh-dlia-prankov-memnyi', 'perdezh_yq5l54b', 'wet-fart_1'}
    b._update_hazards(0.71)
    assert b.player_hp < hp
    b._update_hazards(4.0)
    assert not any(h['kind'] == 'gas' for h in b.hazards)
    assert len(sounds) == 1


def test_gas_trail_and_zigzag_are_registered_and_different(app):
    b = app.start_battle(MODE_ANYA)
    assert set(('gas_cloud', 'gas_trail', 'zigzag_fan')) <= set(ALL_CODEX_IDS)
    assert len(CODEX_LIST) == len(ALL_CODEX_IDS)
    assert b.trigger_attack('gas_trail')
    assert len([h for h in b.hazards if h['kind'] == 'gas']) == 3
    assert b.trigger_attack('zigzag_fan')
    b._tick_performance(1.01)
    assert len(b.projectiles) == 6
    b._tick_performance(0.6)
    assert len(b.projectiles) == 12


def test_drink_menu_animates_and_auto_closes_after_full_drink_animation(app):
    b = app.start_battle(MODE_FAMSUL)
    b.invuln_timer = 100
    overlay = b.start_roulette(by_player=True)
    assert overlay._visual_offset(720) == -720
    # Gameplay and music stay frozen while the menu enters.
    app.step(0.3)
    assert not overlay.round.locked
    assert overlay._visual_offset(720) != 0
    app.step(0.36)
    assert overlay._visual_offset(720) == 0
    # One click chooses and confirms the glass; the long drink animation starts.
    app.input.mouse_pos = (overlay._card_centers[0], overlay._card_top + 30)
    app.input.pressed_mouse.add(1)
    app.step(1 / 60)
    assert overlay.round.locked
    assert overlay.round.chosen_slot == 0
    assert not overlay._buttons
    assert not overlay.closed
    assert overlay.phase == "glass"
    # До самого конца цепочки (рюмка -> видео -> панель -> уход бара) не закрываемся:
    total = overlay.total_locked_duration()
    app.step(total - 1.0)
    assert not overlay.closed
    app.step(0.6)  # фаза done: бар уезжает вверх (offset < 0)
    assert not overlay.closed
    assert overlay._visual_offset(720) < 0
    app.step(1.0)
    assert overlay.closed and b.roulette is None
    assert not app.music.paused


def test_photo_setting_switches_immediately_and_persists(app):
    scene = app.open_section('settings')
    assert app.settings.get('sergey_background') is True
    scene._cycle_setting_cb('sergey_background', [True, False])()
    assert not app.settings.get('sergey_background')
    assert app.assets.sergey['lasers'].get_at((0, 0)).a == 0
    assert '"sergey_background": false' in app.settings.path.read_text(encoding='utf-8')
    scene._cycle_setting_cb('sergey_background', [True, False])()
    assert app.assets.sergey['lasers'].get_at((0, 0)).a == 255


def test_number_key_selects_drink_and_waits_for_auto_close(app):
    b = app.start_battle(MODE_FAMSUL)
    overlay = b.start_roulette(by_player=True)
    app.step(0.7)
    app.input.pressed_scancodes.add(pygame.KSCAN_3)
    app.step(1 / 60)
    assert overlay.round.locked and overlay.round.chosen_slot == 2
    for _ in range(400):
        if overlay.closed:
            break
        app.step(0.1)
    assert overlay.closed
