# -*- coding: utf-8 -*-
"""Лес погони: стена леса без щелей + крики Сергея облачками, как в настоящем бою.

Закрываем две просьбы:

* **Выхода за карту не видно.** Раньше между деревьями были дырки, а за концом тропы
  вообще стоял чистый луг — казалось, что можно уйти за край карты. Теперь по обеим
  сторонам тропы сплошные стены из двух рядов деревьев (шаг 68 px при кроне ~88 px),
  а вход и финиш перекрыты отдельными стенами. Плюс игрока всё равно держит коридор
  тропы (`clamp_to_trail`).
* **Сергей кричит вслед Святому.** Та же система облачков, что у героев в бою
  (`game.ui.speech_bubble`): фраза над головой + эмоции-частицы рядом.
"""
from __future__ import annotations

import pygame
import pytest

from game.game import forest_chase as F


# ---------------------------------------------------------------------------
# Стена леса
# ---------------------------------------------------------------------------
def test_wall_rows_are_dense_enough_to_never_show_a_gap():
    """Первый ряд стены — плотный: шаг меньше кроны, соседние деревья всегда перекрываются."""
    crown = F.TREE_RADIUS * 2.0 + 36.0        # крона заметно шире «ствола» (радиуса коллизии)
    inner_extra, inner_spacing = F._TREE_WALL_ROWS[0]
    assert inner_extra == pytest.approx(0.0), "первый ряд должен стоять прямо за кромкой тропы"
    assert inner_spacing < crown, f"первый ряд с шагом {inner_spacing:.0f} px при кроне ~{crown:.0f} px даёт щели"
    # Второй ряд идёт вглубь (лес не «плоский») и перекрывает просветы между стволами первого:
    assert len(F._TREE_WALL_ROWS) >= 2, "стена из одного ряда — между стволами видно луг"
    assert F._TREE_WALL_ROWS[1][0] > 0.0, "второй ряд должен быть глубже первого"


def test_every_point_of_the_wall_has_a_tree_nearby():
    """Вдоль всей стены (по её собственной длине) нет «дыр» — ни на поворотах, ни на разворотах."""
    trees = [pos for pos, _v in F._TREES]
    for side in (-1.0, 1.0):
        line = F._wall_polyline(side, F._TREE_WALL_ROWS[0][0])
        worst = 0.0
        worst_at = None
        for v in line:
            best = min((t - v).length() for t in trees)
            if best > worst:
                worst, worst_at = best, v
        assert worst < 100.0, (
            f"в стене (сторона {side:+.0f}) щель {worst:.0f} px у {tuple(round(c) for c in worst_at)} — "
            "между деревьями видно пустой луг"
        )


def test_nothing_to_exit_at_the_trail_ends():
    """За входом и за финишем — глухая чаща: тропа упирается в лес, а не в край карты."""
    trees = [pos for pos, _v in F._TREES]

    end = F.trail_pos(F._TOTAL)
    d = F.trail_dir(F._TOTAL)
    behind_end = end + d * 170.0
    assert sum(1 for t in trees if (t - behind_end).length() <= 400.0) > 25, \
        "за концом тропы пусто — кажется, что можно уйти за карту"

    start = F.trail_pos(0.0)
    behind_start = start - d * 0.0 + pygame.Vector2(0.0, 170.0)
    assert sum(1 for t in trees if (t - behind_start).length() <= 400.0) > 25, \
        "за входом в лес пусто — видно край карты"


def test_player_is_leashed_to_the_trail():
    """Даже если бы деревьев не было, выйти из коридора нельзя: позицию жёстко зажимает тропа."""
    for pos in (pygame.Vector2(4000, 4000), pygame.Vector2(-3000, 500),
                F.trail_pos(F._TOTAL) + pygame.Vector2(0, -2000)):
        clamped = F.clamp_to_trail(pos)
        _s, d = F.closest_s(clamped)
        assert d <= F.TRAIL_HALF_WIDTH + 1e-6, "игрока можно увести с тропы в лес"
        # И его всегда возвращает на тропу, а не в случайное место:
        assert clamped.distance_to(F.trail_pos(F.closest_s(pos)[0])) <= F.TRAIL_HALF_WIDTH + 1e-6


def test_trail_itself_is_walkable():
    """Деревья не стоят на дороге: осевая линия тропы всегда свободна."""
    for pos, _v in F._TREES:
        _s, d = F.closest_s(pos)
        assert d > F.TREE_RADIUS + 20.0, f"дерево в {d:.0f} px от оси тропы — оно стоит на дороге"


def test_tree_grid_gives_the_same_trees_as_the_full_list():
    """Пространственная сетка (защита от просадок fps) ничего не теряет и не выдумывает."""
    cam = pygame.Vector2(-300.0, -2400.0)
    half_w, half_h = 640.0, 360.0
    got = F.visible_trees(cam, half_w, half_h)
    got_pos = {id(t) for t, _v in got}
    full = {(id(t)): (t, v) for t, v in F._TREES}
    # Всё, что реально в кадре (с запасом на кроны), обязано попасть в выборку:
    for t, _v in F._TREES:
        if abs(t.x - cam.x) <= half_w + 200.0 and abs(t.y - cam.y) <= half_h + 200.0:
            assert id(t) in got_pos, "сетка потеряла дерево из кадра"
    assert all(id(t) in full for t, _v in got), "сетка выдумала деревья"
    assert len(got) < len(F._TREES), "сетка не отсекает ничего — смысл оптимизации потерян"


# ---------------------------------------------------------------------------
# Крики Сергея (облачка как в бою)
# ---------------------------------------------------------------------------
def test_chase_cries_are_the_ones_the_story_asks_for():
    from game.data.dialogue_lines import SERGEY_CHASE_CRIES

    texts = [t for t, _e in SERGEY_CHASE_CRIES]
    for phrase in ("Стой, пожалуйста!", "Кто ты?!", "Пожалуйста, остановись!",
                   "Стой, нам нужна помощь!", "Пожалуйста!"):
        assert phrase in texts, f"пропала реплика погони: {phrase!r}"
    for text, emotes in SERGEY_CHASE_CRIES:
        assert text and emotes, f"у реплики {text!r} нет эмоций — она не «выстрелит» частицами"


def _forest_scene(make_app, monkeypatch):
    """Сцена леса без запекания травы (графика в тесте не нужна — только логика)."""
    app = make_app()
    monkeypatch.setattr(F, "_load_forest_grass", lambda: pygame.Surface((8, 8)))
    scene = F.ForestChaseScene(app)
    app.set_scene(scene)
    return app, scene


def test_cry_shows_bubble_and_emotes_near_sergey(make_app, monkeypatch):
    app, scene = _forest_scene(make_app, monkeypatch)
    scene.phase = "chase"
    app.emote_sys.clear()

    scene._cry()

    bubble = scene.bubbles.get("Сергей")
    assert bubble is not None, "крик не появился облачком"
    assert bubble["text"], "облачко пустое"
    assert bubble["life"] > 0.0
    particles = [p for p in app.emote_sys.particles]
    assert particles, "крик без эмоций-частиц"
    assert all(not p.flicker for p in particles), "эмоции в лесу должны быть мировыми (не экранными)"
    # Частицы — рядом с Сергеем, а не в углу экрана:
    for p in particles:
        assert abs(p.y - (scene.pos.y - 58.0)) < 120.0


def test_cries_never_repeat_the_same_phrase_twice_in_a_row(make_app, monkeypatch):
    app, scene = _forest_scene(make_app, monkeypatch)
    scene.phase = "chase"
    seen = []
    for _ in range(12):
        scene._cry()
        seen.append(scene.bubbles["Сергей"]["text"])
    for a, b in zip(seen, seen[1:]):
        assert a != b, f"Сергей два раза подряд крикнул {a!r}"


def test_cries_fire_only_during_the_chase_with_a_pause(make_app, monkeypatch):
    app, scene = _forest_scene(make_app, monkeypatch)
    dt = 1.0 / 60.0

    # В подходе к Святому Сергей молчит:
    scene.phase = "approach"
    scene._cry_cd = 0.0
    for _ in range(120):
        scene._update_bubbles(dt)
    assert not scene.bubbles, "Сергей кричит ещё до погони"

    # В погоне — кричит, но с паузой (облачко не живёт вечно и не спамит):
    scene.phase = "chase"
    scene._update_bubbles(dt)
    assert scene.bubbles.get("Сергей"), "в погоне Сергей молчит"
    assert 3.0 <= scene._cry_cd <= 7.2, f"пауза между криками {scene._cry_cd:.2f} с"

    # Пока облачко живо, второго крика нет:
    first = scene.bubbles["Сергей"]["text"]
    scene._update_bubbles(0.5)
    assert scene.bubbles["Сергей"]["text"] == first

    # Облачко истекло, пауза прошла — новый крик:
    scene._cry_cd = 0.0
    scene.bubbles.clear()
    scene._update_bubbles(dt)
    assert scene.bubbles.get("Сергей"), "после паузы крик не повторился"


def test_bubbles_do_not_cover_the_chase_hud(make_app, monkeypatch):
    """Облачко облетает верхнюю панель погони — иначе текст реплики читать невозможно."""
    app, scene = _forest_scene(make_app, monkeypatch)
    scene.phase = "chase"
    # Ставим Сергея под самой панелью (худший случай):
    scene.pos = pygame.Vector2(scene.camera.screen_to_world_xy(150.0, 90.0))
    scene.camera.center = pygame.Vector2(scene.pos)
    scene.say("Сергей", "Пожалуйста, остановись!", life=3.0)

    drawn: list[pygame.Rect] = []
    original = F.draw_bubble

    def spy(surf, rect, who, lines, font):  # noqa: ANN001
        drawn.append(pygame.Rect(rect))
        return original(surf, rect, who, lines, font)

    monkeypatch.setattr(F, "draw_bubble", spy)
    surf = pygame.Surface((1280, 720))
    scene._draw_bubbles(surf)

    assert drawn, "облачко вообще не нарисовалось"
    hud = pygame.Rect(16, 8, 496, 104)
    for r in drawn:
        assert not r.colliderect(hud), f"облачко {tuple(r)} залезло на панель погони"
        assert r.left >= 0 and r.top >= 0 and r.right <= 1280 and r.bottom <= 720, \
            f"облачко {tuple(r)} вылезло за экран"
