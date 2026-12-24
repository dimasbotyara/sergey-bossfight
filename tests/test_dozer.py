"""Атака «Дозер»: покачивание с закрытыми глазами, открытая секунда без движения,
смертный приговор за нарушение, скрытая ачивка «rip grace» и Дозер на VHS-экране смерти."""

import pygame
import pytest

from game.data.achievements import ACHIEVEMENT_DEFS, ACHIEVEMENT_MAP
from game.core.config import MODE_ANYA
from game.game import battle as B


@pytest.fixture()
def fight(app):
    s = app.start_battle(MODE_ANYA, skip_intro=True)
    s.state = "fight"
    s.perf = None
    s.perfs = []
    s.battle_time = 30.0
    s.boss_stun = 0.0
    s._dozer_count = 0
    return s


def _start_dozer(s):
    s._start_dozer()
    return s._attack("dozer")


def test_dozer_sway_schedule_and_eyes_timing(app, fight):
    s = fight
    pf = _start_dozer(s)
    assert pf is not None and pf["t"] == 0.0 and pf["angle"] == 0.0
    assert s._dozer_count == 1

    def tick_to(target):
        while pf["t"] < target:
            step = min(0.05, target - pf["t"])
            pf["t"] += step
            s._tick_dozer(pf, step)

    tick_to(0.1)
    assert pf["angle"] == 0.0 and not pf["eyes_open"]
    tick_to(0.26)
    assert -25.0 <= pf["angle"] <= 25.0
    tick_to(1.4)
    assert not pf["eyes_open"] and pf["doomed_t"] is None
    tick_to(1.55)
    assert pf["eyes_open"] and pf["anchor"] is not None


def test_dozer_still_player_survives_and_grants_rip_grace(app, fight, monkeypatch):
    s = fight
    pf = _start_dozer(s)
    granted = []
    monkeypatch.setattr(s.app.achievements, "grant", lambda aid: granted.append(aid) or True)
    s.time = 0.0
    pf["t"] = 1.5
    s._tick_dozer(pf, 0.1)  # глаза открываются, якорь = текущая позиция
    assert pf["eyes_open"]
    pf["t"] = 2.49
    s._tick_dozer(pf, 0.1)
    assert not pf["resolved"] and "rip_grace" not in granted
    pf["t"] = 2.5
    s._tick_dozer(pf, 0.1)
    assert pf["resolved"] and granted == ["rip_grace"]
    assert s.app.profile.data.get("stats", {}).get("dozer_survived", 0) >= 1


def test_dozer_moving_player_dies_after_delay(app, fight):
    s = fight
    pf = _start_dozer(s)
    s.time = 10.0
    pf["t"] = 1.5
    s._tick_dozer(pf, 0.1)  # глаза открылись, якорь установлен
    anchor = pygame.Vector2(pf["anchor"])
    s.player_pos = anchor + pygame.Vector2(50, 0)
    s._tick_dozer(pf, 0.1)
    assert pf["doomed_t"] is not None
    assert abs(pf["doomed_t"] - (s.time + B.DOZER_DEATH_DELAY)) < 1e-9
    assert s.state == "fight"
    s.time = pf["doomed_t"] + 0.01
    s._tick_dozer(pf, 0.1)
    assert s.state == "dead" and s._death_cause == "dozer"
    assert not s.app.profile.is_unlocked("rip_grace")


def test_dozer_moving_before_eyes_open_is_safe(app, fight):
    s = fight
    pf = _start_dozer(s)
    s.time = 0.0
    s.player_pos = pygame.Vector2(s.player_pos) + pygame.Vector2(200, 0)
    pf["t"] = 0.5
    s._tick_dozer(pf, 0.1)
    assert pf["doomed_t"] is None and not pf["eyes_open"]


def test_dozer_using_ability_with_open_eyes_is_doomed(app, fight):
    s = fight
    pf = _start_dozer(s)
    s.time = 5.0
    pf["t"] = 1.6
    pf["eyes_open"] = True
    pf["anchor"] = pygame.Vector2(s.player_pos)
    s._dozer_note_action()
    assert pf["doomed_t"] == s.time + B.DOZER_DEATH_DELAY
    # закрытая фаза способностей не карает
    pf2 = {"id": "dozer", "eyes_open": False, "doomed_t": None}
    s.time = 6.0
    orig = s._attack
    s._attack = lambda pid: pf2 if pid == "dozer" else orig(pid)  # type: ignore[method-assign]
    try:
        s._dozer_note_action()
    finally:
        s._attack = orig  # type: ignore[method-assign]
    assert pf2["doomed_t"] is None


def test_dozer_max_twice_per_battle(app, fight):
    s = fight
    assert s._dozer_can_occur()
    s._dozer_count = 2
    assert not s._dozer_can_occur()


def test_dozer_surface_and_achievement_exist(app, fight):
    s = fight
    closed = s._dozer_surface(False)
    opened = s._dozer_surface(True)
    assert closed is not None and opened is not None
    assert closed.get_width() == 360
    assert ACHIEVEMENT_MAP["rip_grace"]["title"] == "rip grace"
    assert any(a["id"] == "rip_grace" and a["secret"] for a in ACHIEVEMENT_DEFS)


def test_dozer_rotated_variants_are_prebuilt():
    """Наклоны готовы офлайн: открытие глаз не делает runtime rotate/smoothscale."""
    from game.core.config import asset

    for state in ("closed", "open"):
        for angle in range(-25, 26, 5):
            assert asset("dozer", "rot", f"{state}_{angle:+d}.png").exists()


def test_dozer_drawn_on_vhs_death_screen(app, fight):
    s = fight
    s._death_cause = "dozer"
    surf = pygame.Surface((1280, 720))
    surf.fill((20, 20, 30))
    s._draw_vhs_glitch(surf)
    # в центре кадра должен остаться след Дозера (светлый пиксель смайлика)
    center = surf.get_at((640, 360))
    assert center.r > 0 or center.g > 0 or center.b > 0, f"центр кадра пуст: {center}"


def test_dozer_drawn_on_battle_frame(app, fight):
    s = fight
    pf = _start_dozer(s)
    surf = pygame.Surface((1280, 720))
    surf.fill((30, 30, 45))
    pf["angle"] = 20.0
    s._draw_dozer(surf)
    yellowish = surf.get_at((640, 195))  # центр смайлика чуть выше середины экрана
    assert yellowish.r > 150 and yellowish.g > 150, f"Дозер не нарисован по центру: {yellowish}"
    pf["eyes_open"] = True
    s._draw_dozer(surf)  # открытая текстура — без падений на ротации/блите


def test_dozer_drawn_above_trees(app, fight):
    s = fight
    _start_dozer(s)
    tree = next((p for p in s.arena.props if p.kind == "tree"), None)
    assert tree is not None
    wx, wy = s.camera.screen_to_world_xy(640, 235)   # точка привязки кроны — под центром Дозера
    tree.x, tree.y = wx, wy
    surf = pygame.Surface((1280, 720))
    s.draw(surf)
    px = surf.get_at((640, 195))   # центр смайлика чуть выше середины экрана
    assert px.r > 150 and px.g > 150, f"Дозер оказался под деревом: {px}"


def test_dozer_in_codex_and_discovered_on_appearance(app, fight):
    from game.data.codex_data import ALL_CODEX_IDS, COMMON_CODEX_IDS, CODEX_MAP
    assert "dozer" in ALL_CODEX_IDS and CODEX_MAP["dozer"]["title"] == "Дозер"
    assert "dozer" not in COMMON_CODEX_IDS   # спец-атака вне случайного пула
    assert "dozer" not in app.profile.data["discovered_attacks"]
    _start_dozer(fight)                      # реальное появление в бою открывает карточку
    assert "dozer" in app.profile.data["discovered_attacks"]
    assert fight.trigger_attack("dozer")     # и через штатный запуск — без ошибок
