# -*- coding: utf-8 -*-
"""Сюжетный бой дня 1: у Сергея ТОЛЬКО ближний удар — и он реально бьёт.

Раньше в сюжетный бой пролезали Дозер, шахматы, вирус, ТикТок и скриптовые атаки
трека Фам Суль (`cork_salute` и т.п.): они запускаются не через обычную ротацию,
а своими роллами/таймерами, поэтому «ближний удар» в `_pick_next_attack` их не
отсекал. Плюс ближний удар в сюжете мазал: направление фиксировалось в начале
замаха, и стоя вплотную Сергей бил в пустоту.
"""
from __future__ import annotations

import pygame

from game.core.config import MODE_ANYA, MODE_FAMSUL


class _Day1Stub:
    def on_story_fight_return(self, result):  # noqa: D401 - заглушка сцены дня 1
        pass


def _story_fight(app, mode=MODE_ANYA):
    app.settings.set("companion_choice", mode)
    b = app.start_story_fight(_Day1Stub())
    app.scene = b
    return b


def _run(app, frames: int, *, draw_every: int = 10) -> None:
    """Крутим кадры; рисуем не каждый (тестам важна логика, а не картинка — так быстрее)."""
    for i in range(frames):
        app.step(1.0 / 60.0)
        if draw_every and i % draw_every == 0:
            app.draw(app.canvas)


def test_story_fight_never_rolls_dozer_or_chess(app, monkeypatch):
    b = _story_fight(app)
    b.battle_time = 60.0           # все тайминги редких атак уже открыты
    calls: list[str] = []
    orig = b.trigger_attack

    def spy(att_id, **kw):
        calls.append(att_id)
        return orig(att_id, **kw)

    monkeypatch.setattr(b, "trigger_attack", spy)
    # Даже если бы ролл сработал, сами гейты редких атак закрыты:
    assert b._dozer_can_occur() is False
    assert b._chess_can_occur() is False
    assert b._virus_can_occur() is False
    for _ in range(120):
        b._cast_next_attack()
        b.perfs.clear()
    assert set(calls) == {"melee_smack"}, f"в сюжетном бою полезли другие атаки: {set(calls)}"


def test_story_fight_long_run_has_only_melee(app):  # ~75 с игрового времени
    b = _story_fight(app)
    b.cheat_god = True              # не умираем — смотрим, что Сергей делает за 2 минуты
    seen: set[str] = set()
    tiktok_frames = 0
    for i in range(60 * 75):
        app.step(1.0 / 60.0)
        if i % 15 == 0:
            app.draw(app.canvas)
        seen.update(pf["id"] for pf in b.perfs)
        if b.tiktok is not None:
            tiktok_frames += 1
    assert seen == {"melee_smack"}, f"за 75 секунд сюжетного боя появились атаки: {sorted(seen)}"
    assert tiktok_frames == 0, "в сюжетный бой пришёл ТикТок"
    assert b.state == "fight"


def test_story_fight_ignores_tiktok_even_when_timer_fires(app):
    b = _story_fight(app)
    assert b.trigger_tiktok() is None, "ТикТок не должен запускаться в сюжетном бою"
    b.tiktok_timer = -1.0
    _run(app, 5)
    assert b.tiktok is None
    assert b.tiktok_timer < 0.0, "таймер вторжений в сюжете даже не тикает"


def test_song_scripted_attacks_do_not_fire_in_story_famsul_fight(app):
    b = _story_fight(app, MODE_FAMSUL)
    b._song_script_prev = 0.0
    app.music.song_time = 30.0
    b.battle_time = 60.0
    b._update_song_script(0.016)
    b._update_music_drops(0.016)
    assert b.perfs == [], "скриптовые атаки трека Фам Суль не должны включаться в сюжете"
    assert b._field_attacks == []


def test_companion_does_not_attack_in_the_story_fight(app):
    """Аня/Фам Суль в сюжетном бою не кидают помидоры, барьеры и головы — дуэль 1 на 1."""
    b = _story_fight(app)
    b.comp_attack_cd = 0.0
    b.cheat_god = True
    b.player_pos.update(b.boss_pos.x, b.boss_pos.y + 520)   # не прячем компаньонку за Сергеем
    ids: set[str] = set()
    for i in range(60 * 30):
        app.step(1.0 / 60.0)
        if i % 20 == 0:
            app.draw(app.canvas)
        ids.update(pf["id"] for pf in b.perfs)
    assert ids == {"melee_smack"}, f"компаньонка полезла в сюжетный бой: {sorted(ids)}"
    assert b.hazards == [], "в сюжетном бою появились помидоры/барьеры/бомбы"


def test_companion_still_attacks_in_the_normal_fight(app):
    """Обычный бой не сломан: компаньонка продолжает помогать Сергею."""
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    app.scene = b
    b.cheat_god = True
    b.comp_attack_cd = 0.0
    b.player_pos.update(b.boss_pos.x, b.boss_pos.y + 520)   # компаньонка выходит из-за спины
    kinds: set[str] = set()
    # Рывок Ани (`anya_rush`) НЕ оставляет записи в `perfs`/`hazards` — он идёт через
    # собственный стейт-машину `b.anya_rush` (см. `_anya_rush`/`_update_anya_rush`). Поэтому
    # ловим его отдельно, иначе тест падает, когда обе атаки компаньонки за 12 с выпадают рывком.
    saw_rush = False
    for i in range(60 * 12):
        app.step(1.0 / 60.0)
        if i % 20 == 0:
            app.draw(app.canvas)
        kinds.update(pf["id"] for pf in b.perfs)
        kinds.update(h["kind"] for h in b.hazards)
        if b.anya_rush is not None:
            saw_rush = True
    # Аня бьёт помидорами (`tomato_drop`), рывком и контролем зоны (`anya_zone_control`):
    assert (kinds & {"tomato_drop", "anya_rush", "anya_zone_control"}) or saw_rush, \
        f"в обычном бою компаньонка замолчала: {sorted(kinds)}"


def test_melee_actually_hurts_the_player(app):
    b = _story_fight(app)
    hp0 = b.player_hp
    _run(app, 60 * 25)              # стоим на месте — Сергей подходит и бьёт
    assert b.player_hp < hp0, "ближний удар Сергея не наносит урона"
    assert b.damage_taken > 0.0


def test_melee_strikes_on_harder_difficulties_with_two_attack_slots(app):
    """Регресс: на сложности с 2-3 слотами атак замах ближнего удара не доигрывал.

    Каждые 0.5 с в свободный слот бросался новый `melee_smack`, а атака конфликтует
    сама с собой — текущая вытеснялась, замах 0.72 с начинался заново. Итог: Сергей
    махал и НИ РАЗУ не бил (урон ровно 0) — то, что видел игрок в сюжетном бою.
    """
    app.settings.set("difficulty", "normal")           # 2 слота атак
    b = _story_fight(app)
    assert b._preset()["attacks"] >= 2
    hp0 = b.player_hp
    strikes = 0
    seen_phase: dict[int, str] = {}
    for i in range(60 * 25):
        app.step(1.0 / 60.0)
        if i % 20 == 0:
            app.draw(app.canvas)
        melee = [pf for pf in b.perfs if pf["id"] == "melee_smack"]
        assert len(melee) <= 1, "в сюжете одновременно висят два ближних удара"
        for pf in melee:
            ph = pf.get("phase")
            if seen_phase.get(id(pf)) != ph:
                seen_phase[id(pf)] = ph
                if ph == "strike":
                    strikes += 1
    assert strikes > 0, "Сергей так и не нанёс ни одного ближнего удара"
    assert b.player_hp < hp0, "удары есть, а урона нет"


def test_melee_turns_to_face_the_player_during_windup(app):
    """Сергей доворачивается на игрока в замахе — иначе в упор он бил в пустоту."""
    b = _story_fight(app)
    b.trigger_attack("melee_smack")
    pf = b._attack("melee_smack")
    assert pf is not None
    # Игрок стоит с противоположной стороны от направления удара:
    b.boss_pos.update(0.0, 0.0)
    b.player_pos.update(0.0, 90.0)
    pf["dir"] = pygame.Vector2(0.0, -1.0)      # замах направлен вверх, игрок снизу
    hp0 = b.player_hp
    for _ in range(int(60 * (pf["windup"] + 0.3))):
        app.step(1.0 / 60.0)
        app.draw(app.canvas)
    assert b.player_hp < hp0, "удар в упор снова прошёл мимо игрока"


def test_normal_fight_still_has_other_attacks(app):
    """Обычный бой не сломан: ротация по-прежнему выдаёт не только ближний удар."""
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    app.scene = b
    picks = {b._pick_next_attack() for _ in range(40)}
    assert len(picks) > 3, f"ротация обычного боя схлопнулась: {picks}"
    # Ближний удар остался в пуле обычного боя (его никто не выкидывал):
    from game.game.battle import COMMON_CODEX_IDS
    assert "melee_smack" in COMMON_CODEX_IDS
    # А в сюжете ротация принудительно сужена до него одного:
    b.story_mode = True
    assert b._pick_next_attack() == "melee_smack"
