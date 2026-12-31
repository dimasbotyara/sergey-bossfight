# -*- coding: utf-8 -*-
"""«Электрический стул» (ливень с молниями) и «Снег летом» (замедляющие сугробы)."""
import pygame
import pytest

from game.core.config import MODE_ANYA
from game.data.codex_data import COMMON_CODEX_IDS
from game.game import battle as B

DT = 1.0 / 60.0


@pytest.fixture()
def fight(app, monkeypatch):
    s = app.start_battle(MODE_ANYA, skip_intro=True)
    s.perfs = []
    s.hazards.clear()
    s.battle_time = 30.0
    s.boss_stun = 0.0
    s.invuln_timer = 0.0
    monkeypatch.setattr(s, "_cast_next_attack", lambda: None)
    monkeypatch.setattr(s, "_try_proximity_melee", lambda dt: False)
    return s


def tick(s, seconds):
    for _ in range(round(seconds / DT)):
        s._update_boss(DT)
        s._sync_snow_prep_sound()
        s._update_hazards(DT)


def test_chair_has_dozer_chance_and_is_out_of_the_common_pool(app, monkeypatch):
    s = app.start_battle(MODE_ANYA, skip_intro=True)
    s.battle_time = 30.0
    assert B.CHAIR_CHANCE == B.DOZER_CHANCE
    assert "electric_chair" not in COMMON_CODEX_IDS and "summer_snow" in COMMON_CODEX_IDS
    for name in ("_virus_can_occur", "_dozer_can_occur", "_chess_can_occur"):
        monkeypatch.setattr(s, name, lambda: False)
    monkeypatch.setattr(s.rng, "random", lambda: B.DOZER_CHANCE - 0.001)
    s._cast_next_attack()
    assert s._attack("electric_chair") and s._chair_count == 1
    assert not s._chair_can_occur()
    monkeypatch.undo()
    assert not s._dozer_can_occur(), "под молниями нельзя требовать стоять неподвижно"


def test_chair_lasts_ten_seconds_with_many_strikes_near_player(app, fight):
    s = fight
    s.cheat_god = True
    assert s.trigger_attack("electric_chair")
    pf, seen = s._attack("electric_chair"), {}
    for frame in range(660):
        tick(s, DT)
        for hz in s.hazards:
            seen.setdefault(id(hz["bends"]), (hz, s.player_pos.distance_to((hz["x"], hz["y"]))))
        if frame == 300:
            app.draw(app.canvas)
        if frame == 590:
            assert s._attack("electric_chair") is pf
    assert s._attack("electric_chair") is None and not s.hazards
    assert len(seen) >= 50 and all(hz["struck"] for hz, _ in seen.values())
    assert sum(dist <= 171 for _, dist in seen.values()) >= 25


def test_lightning_hits_only_after_warning_and_inside_mark(app, fight):
    s = fight
    s._spawn_lightning(near=True)
    hz = s.hazards[0]
    s.player_pos.update(hz["x"], hz["y"])
    hp = s.player_hp
    s._update_hazards(B.CHAIR_WARN - 0.05)
    assert s.player_hp == hp
    s._update_hazards(0.06)
    assert s.player_hp < hp


def test_snow_prep_loops_stun_then_snow_slows_and_hurts_five_per_second(app, fight, monkeypatch):
    s = fight
    calls = []

    class Channel:
        stopped = False

        def get_sound(self):
            return "stun"

        def stop(self):
            self.stopped = True

    ch = Channel()
    monkeypatch.setattr(s.app.sounds, "play_clip", lambda key, **kw: calls.append((key, kw)) or ch)
    assert s.trigger_attack("summer_snow")
    marks = [hz for hz in s.hazards if hz["kind"] == "snow"]
    assert len(marks) == B.SNOW_PUDDLES
    assert calls[0][0] == "sergey_stun" and calls[0][1]["loops"] > 0
    hp = s.player_hp
    app.draw(app.canvas)
    tick(s, 0.9)
    assert not ch.stopped and all(hz["phase"] == "mark" for hz in marks) and s.player_hp == hp
    tick(s, 0.2)
    assert ch.stopped and all(hz["phase"] == "fly" for hz in marks)
    app.draw(app.canvas)
    tick(s, 0.3)
    assert all(hz["phase"] == "snow" for hz in marks) and s._player_in_snow()
    app.draw(app.canvas)
    tick(s, 3.0)
    per_sec = B.SNOW_DPS * s._preset()["damage"]
    assert hp - s.player_hp == pytest.approx(3 * per_sec)
    tick(s, 2.0)
    assert not s.hazards and not s._player_in_snow()


def test_snow_halves_walking_speed(app, fight, monkeypatch):
    s = fight
    monkeypatch.setattr(app.input, "movement_vector", lambda bindings: pygame.Vector2(1, 0))
    monkeypatch.setattr(s.arena, "push_out", lambda pos, *a, **k: pos)

    def walked():
        s.player_pos.update(0, 0)
        s._update_player(DT, app.input)
        return s.player_pos.x

    normal = walked()
    s.hazards.append({"kind": "snow", "phase": "snow", "x": 0.0, "y": 0.0, "t": 0.0, "r": 98.0})
    assert walked() == pytest.approx(normal * B.SNOW_SLOW_MULT)


def test_stun_during_prep_cancels_snow(app, fight):
    s = fight
    s.trigger_attack("summer_snow")
    tick(s, 0.4)
    s._apply_stun(2.0, "парирование")
    s._interrupt_boss()
    tick(s, DT)
    assert not s.hazards and s._snow_prep_sound is None
