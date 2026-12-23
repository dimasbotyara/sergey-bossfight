import math
import random

import pygame
import pytest

from game.core.config import MODE_ANYA, MODE_FAMSUL
from game.data.drink_data import DRINKS
from game.game.roulette import RouletteRound
from game.game.sobriety import required_drinks, mana_surcharge


def finish_subround(app, o):
    """Прокручивает всю цепочку анимаций питья до следующего набора или закрытия бара."""
    for _ in range(400):
        if o.closed or not o.round.locked:
            return
        app.step(0.1)
        app.draw(app.canvas)


def projectile(b):
    return {'x': b.player_pos.x + 50, 'y': b.player_pos.y,
            'vx': -200, 'vy': 0, 'life': 2, 'r': 8, 'dmg': 5, 'from_player': False, 'age': 1.5}


def test_slash_reflection_follows_aim_and_small_assist(app, monkeypatch):
    b = app.start_battle(MODE_ANYA)
    b.player_pos.update(0, 0)
    b.boss_pos.update(0, -500)
    b.companion_pos.update(-600, 0)
    monkeypatch.setattr(b, 'mouse_world_pos', lambda: (500, 0))
    p = projectile(b); b.projectiles = [p]
    assert b.do_slash()
    assert p['reflected'] and p['vx'] > 500 and abs(p['vy']) < 1
    # Boss just off the aim ray: assist corrects towards the target.
    b.boss_pos.update(550, 10)
    b.slash_cd = 0
    p = projectile(b); b.projectiles = [p]
    assert b.do_slash()
    boss = pygame.Vector2(b.boss_pos.x, b.boss_pos.y - 72) - pygame.Vector2(p['x'], p['y'])
    assert abs(pygame.Vector2(p['vx'], p['vy']).angle_to(boss)) < .01
    # Parry R retains its former homing behaviour independently.
    b.boss_pos.update(0, -500)
    p = projectile(b); b._reflect_projectile(p)
    assert p['vy'] < -500


@pytest.mark.parametrize('value,count', [(100,1),(66,1),(65,2),(36,2),(35,3),(26,3),(25,5),(0,5)])
def test_drink_thresholds(value,count):
    assert required_drinks(value) == count


def test_multi_rounds_new_drinks_persist_and_do_not_unpause(app):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = 35
    o = b.start_roulette()
    assert o.drinks_required == 2
    o.round.deal(fixed_ids=['water','hellmouth','hellquila'])
    water = o.round.drink_ids().index('water')
    o.round.select(water); o.do_lock_in()
    assert o.round.locked
    before_time = b.battle_time
    finish_subround(app, o)
    assert b.roulette is o and not o.closed and o.drinks_completed == 1
    assert not o.round.locked and len(set(o.round.drink_ids())) == 3
    assert b.battle_time == before_time
    assert o.drinks_required == 2  # вода не отменяет уже начатое обязательство
    o.round.deal(fixed_ids=['water','hellmouth','hellquila'])
    o.round.select(o.round.drink_ids().index('water')); o.do_lock_in()
    finish_subround(app, o)
    assert o.closed and b.roulette is None


def test_crossing_threshold_during_bar_requires_another_glass(app):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = 30
    o = b.start_roulette()
    o.round.deal(fixed_ids=['hellmouth', 'hellquila', 'hellspirytus'])
    o.round.select(o.round.drink_ids().index('hellquila')); o.do_lock_in()
    assert b.sobriety == 55
    assert o.drinks_required == 2
    finish_subround(app, o)
    assert o.drinks_completed == 1 and not o.closed


def test_strong_drinks_weighting_and_no_duplicates():
    rng = random.Random(33)
    strong = 0
    for _ in range(500):
        r = RouletteRound(rng=rng, strong_bias=True)
        ids = r.drink_ids()
        assert len(set(ids)) == 3
        strong += sum(DRINKS[x]['abv'] >= 5 for x in ids)
    assert strong / 1500 > .65


def test_blackout_after_bar_when_sobriety_hits_zero(app):
    b = app.start_battle(MODE_FAMSUL)
    b.boss_attack_cd = b.comp_attack_cd = b.tiktok_timer = b.roulette_auto_timer = 9999.0
    b.player_drunk = 90
    o = b.start_roulette()
    o.round.deal(fixed_ids=['hellmouth','hellquila','hellspirytus'])
    o.round.select(o.round.drink_ids().index('hellspirytus'))
    o.do_lock_in()
    # Сразу после Lock In игрок ЖИВ: идёт анимация питья, отключачка в баре не начинается.
    assert b.state == 'fight' and b.sobriety == 0 and b._blackout_t is None
    for _ in range(400):
        app.step(.1)
        if o.closed:
            break
    assert o.closed and b.roulette is None and b.state == 'fight'
    for _ in range(40):
        app.step(.1)
        if b._blackout_t is not None:
            break
    assert b._blackout_t is not None and b._blackout_t <= 10.0
    for _ in range(200):
        app.step(.1)
        if b.state == 'dead':
            break
    assert b.state == 'dead' and b._death_cause == 'blackout'


def test_zero_sobriety_starts_blackout_countdown_not_instant_death(app):
    b = app.start_battle(MODE_FAMSUL)
    b.boss_attack_cd = b.comp_attack_cd = b.tiktok_timer = b.roulette_auto_timer = 9999.0
    b.player_drunk = 100
    app.step(.1)
    assert b.state == 'fight' and b._blackout_t is not None and b._blackout_t <= 10.0
    for _ in range(150):
        app.step(.1)
        if b.state == 'dead':
            break
    assert b.state == 'dead' and b.player_hp == 0 and b._death_cause == 'blackout'


def test_mana_surcharge_only_at_threshold_for_all_actions(app, monkeypatch):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = 39
    assert mana_surcharge(b.sobriety) == 0
    assert b.do_slash() and b.player_mana == 100
    b.player_drunk = 40
    assert mana_surcharge(b.sobriety) == 3
    b.slash_cd = 0
    assert b.do_slash() and b.player_mana == 97
    assert b.do_parry() and b.player_mana == 94
    assert b.try_femboy_ult() and b.player_mana == 91
    b.shot_cd = 0
    assert b.try_shoot_mana((500, 0)) and b.player_mana == 83  # 5 + 3
    b.player_mana = 2
    b.slash_cd = 0
    assert not b.do_slash() and b.player_mana == 2


def test_rotation_faces_clockwise_but_fire_aims_at_target(app):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = 55
    for t, expected in [(0, (0,-1)), (.3, (1,0)), (.6, (0,1)), (.9,(-1,0))]:
        b.battle_time = t
        assert b._facing_direction() == pygame.Vector2(expected)
    b.battle_time = .3
    b.rng = random.Random(1)
    assert b.try_shoot_mana((-500, 0))
    p = b.projectiles[-1]
    target = pygame.Vector2(-500, 0) - b.player_pos
    shot = pygame.Vector2(p['vx'], p['vy'])
    assert p['vx'] < 0 and abs(target.angle_to(shot)) <= 5


def test_sobriety_effects_render_and_anya_unaffected(app):
    b = app.start_battle(MODE_FAMSUL)
    assert b.sobriety == 100
    for value in (90,80,75,70,65,60,55,50,45,40,35,30,25,15,1):
        b.player_drunk = 100 - value
        b.draw(app.canvas)
    b = app.start_battle(MODE_ANYA)
    b.player_drunk = 100
    assert b.sobriety == 100
    app.step(.01)
    assert b.state == 'fight'


def test_next_bar_redeals_distinct_set_even_when_random_repeats(app, monkeypatch):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = 35
    o = b.start_roulette()
    o.round.deal(fixed_ids=['water','hellmouth','hellquila'])
    original = set(o.round.drink_ids())
    o._next_round()
    assert set(o.round.drink_ids()) != original


def test_movement_slides_and_recovers_responsiveness(app, monkeypatch):
    b = app.start_battle(MODE_FAMSUL)
    b.arena.push_out = lambda pos, radius: pos
    inp = app.input
    monkeypatch.setattr(inp, 'movement_vector', lambda bindings: pygame.Vector2(1, 0))
    b.player_drunk = 24
    b._update_player(.1, inp)
    full_speed = b._drunk_velocity.x
    b.player_drunk = 25.5
    monkeypatch.setattr(inp, 'movement_vector', lambda bindings: pygame.Vector2(-1, 0))
    b._update_player(.1, inp)
    assert b._drunk_velocity.x > -full_speed  # остаточная инерция после разворота
    b._drunk_velocity.update(full_speed, 0)
    b.player_drunk = 30.5
    b._update_player(.1, inp)
    slower_turn = b._drunk_velocity.x
    b._drunk_velocity.update(full_speed, 0)
    b.player_drunk = 25.5
    b._update_player(.1, inp)
    assert slower_turn > b._drunk_velocity.x
    b.player_drunk = 0
    b._update_player(.1, inp)
    assert b._drunk_velocity.x == pytest.approx(-full_speed)


def test_echo_schedules_only_sfx_below_threshold_and_clears_on_death(app):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = 71
    app.step(.01)
    assert app.sounds.echo_enabled
    app.sounds.play_synth('slash', volume=.8)
    assert len(app.sounds._echo_queue) == 1
    app.sounds.play_synth('ui_click', category='ui')
    assert len(app.sounds._echo_queue) == 1
    b._enter_death()
    assert not app.sounds.echo_enabled and not app.sounds._echo_queue


@pytest.mark.parametrize('drunk, count', [(65,3), (75,5)])
def test_exact_number_of_sequential_bar_choices(app, drunk, count):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = drunk
    o = b.start_roulette()
    assert o.drinks_required == count
    for i in range(count):
        assert not o.closed
        o.round.deal(fixed_ids=['water','hellmouth','hellquila'])
        o.round.select(o.round.drink_ids().index('water'))
        o.do_lock_in()
        finish_subround(app, o)
        assert o.drinks_completed == i + 1
        if i + 1 < count:
            assert b.roulette is o and not o.round.locked
    assert o.closed and b.roulette is None


def test_zero_sobriety_cannot_enter_bar(app):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = 100
    assert b.start_roulette() is None
    # В бар при трезвости 0 не пускают, но и не убивают мгновенно — идёт отключачка.
    assert b.state == 'fight' and b._blackout_t is not None


def test_surcharge_shield_blink_dash(app, monkeypatch):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = 41
    inp = app.input
    monkeypatch.setattr(inp, 'action_pressed', lambda bindings, action: action == 'shield')
    b._update_player(.01, inp)
    assert b.shield_timer > 0 and b.player_mana == pytest.approx(77)
    monkeypatch.setattr(inp, 'action_pressed', lambda bindings, action: action == 'blink')
    b._update_player(.01, inp)
    assert b.blink_cd > 0 and b.player_mana == pytest.approx(62.03)
    monkeypatch.setattr(inp, 'action_pressed', lambda bindings, action: action == 'dash')
    b._update_player(.01, inp)
    assert b.dash_timer > 0 and b.player_mana == pytest.approx(59.06)


def test_sobriety_persists_without_passive_recovery_and_water_restores(app):
    b = app.start_battle(MODE_FAMSUL)
    b.player_drunk = 30
    for _ in range(120):
        b._update_player(.25, app.input)
    assert b.player_drunk == 30
    assert b.sobriety == 70

    overlay = b.start_roulette()
    overlay.round.deal(fixed_ids=['water', 'hellmouth', 'hellquila'])
    assert overlay.do_sin('wrath')['ok'] is False  # Гнев удалён по ТЗ: без эффекта
    assert b.sobriety == 70
    overlay.round.select(overlay.round.drink_ids().index('water'))
    b.player_hp = 100
    overlay.do_lock_in()
    assert b.player_hp == 108
    assert b.sobriety == 79
    overlay.close('test')
    b.roulette = None
    b._enter_death()
    b._respawn_fight_state()
    assert b.sobriety == 100


def test_removed_greed_does_not_buff_water():
    # Жадность удалена по ТЗ: вода работает базово (+9 трезвости, +8 HP).
    r = RouletteRound(rng=random.Random(1), player_drunk=40,
                      fixed_ids=['water', 'hellmouth', 'hellquila'])
    assert r.use_sin('greed')['ok'] is False
    result = r.lock_in(r.drink_ids().index('water'))
    assert r.player_drunk == 31
    assert result['player_drink_delta'] == -9
    assert any(e['type'] == 'player_heal' and e['amount'] == 8 for e in r.events)


def test_ghost_trail_is_longer_denser_and_brighter(app):
    from game.game.battle import GHOST_TRAIL_ALPHA, GHOST_TRAIL_LIFE, GHOST_TRAIL_MAX
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.boss_attack_cd = b.comp_attack_cd = b.tiktok_timer = b.roulette_auto_timer = 9999.0
    b.arena.props.clear()
    b.boss_pos.update(-700.0, 0.0)
    b.companion_pos.update(-760.0, 0.0)
    b.player_pos.update(0.0, 0.0)
    b.player_drunk = 70.0                       # sobriety 30: призраки активны
    app.input.held_scancodes.add(pygame.KSCAN_D)
    for _ in range(90):                         # 1.5 с движения вправо
        app.step(1 / 60)
    app.input.held_scancodes.discard(pygame.KSCAN_D)
    assert 7 < len(b._ghost_trail) <= GHOST_TRAIL_MAX   # длиннее и плотнее старого капа в 7 копий
    ages = [b.time - born for _p, _d, born in b._ghost_trail]
    assert max(ages) <= GHOST_TRAIL_LIFE + 0.05 and min(ages) < 0.1
    # свежая копия заметно ярче старой: тот же пиксель спрайта при age≈0 почти не просвечивает фоном
    ghost_pos = b.player_pos + pygame.Vector2(-170, 0)   # в стороне: настоящего игрока там нет
    surf_new = pygame.Surface((1280, 720)); surf_new.fill((100, 160, 90))
    b._ghost_trail = [(ghost_pos.copy(), "down", b.time)]
    b.camera.setup_surface(surf_new)
    b._draw_player(surf_new)
    gx, gy = b.camera.world_to_screen_xy(ghost_pos.x, ghost_pos.y)
    sprite = app.assets.bob_sprite("down", True, b.time)
    probe = (gx, gy - sprite.get_height() // 2)
    fresh = surf_new.get_at(probe)[:3]
    surf_old = pygame.Surface((1280, 720)); surf_old.fill((100, 160, 90))
    b._ghost_trail = [(ghost_pos.copy(), "down", b.time - GHOST_TRAIL_LIFE * 0.92)]
    b._draw_player(surf_old)
    stale = surf_old.get_at(probe)[:3]
    assert sum(abs(fresh[i] - stale[i]) for i in range(3)) > 25, f"свежий призрак неотличим от старого: {fresh} vs {stale}"
    assert GHOST_TRAIL_ALPHA > 110
    # трейл полностью затухает, когда движение прекратилось и время жизни вышло
    b._ghost_trail = [(b.player_pos.copy(), "down", b.time)]
    for _ in range(int((GHOST_TRAIL_LIFE + 1.5) * 60)):   # инерция пьяного шага затухнет, потом вымрут и копии
        app.step(1 / 60)
    assert b._ghost_trail == []


def test_ghost_trail_stale_entry_does_not_crash_draw(app):
    """Регрессия краша: копия трейла старше GHOST_TRAIL_LIFE (время убежало без
    _update_player — рулетка/видео/пауза) раньше давала (отрицательное)**0.75 =
    complex и TypeError в int() прямо в _draw_player. Дробь теперь клампится."""
    from game.game.battle import GHOST_TRAIL_LIFE
    b = app.start_battle(MODE_FAMSUL, skip_intro=True)
    b.player_drunk = 70.0  # sobriety 30: призраки рисуются
    b._ghost_trail = [(b.player_pos.copy(), "down", b.time - GHOST_TRAIL_LIFE * 3.0),
                      (b.player_pos.copy(), "down", b.time + 60.0)]
    surf = pygame.Surface((1280, 720))
    surf.fill((100, 160, 90))
    b.camera.setup_surface(surf)
    b._draw_player(surf)  # не должен падать
