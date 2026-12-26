# -*- coding: utf-8 -*-
"""Шансовые мемы: хомяк в главном меню и «я очень устал, босс» после VHS.

Правила (как их сформулировал заказчик):
  * клик по Сергею в главном меню — 10% шанс мема-хомяка; сыграл — 30 секунд «иммунитета»;
  * «я очень устал, босс» выпадает ПОСЛЕ VHS с шансом 30%, но только когда количество
    попыток в текущем заходе больше 1 (т.е. игрок уже умирал и нажал «Попробовать ещё раз»);
  * за один заход этот мем выпадает максимум ОДИН раз; новый шанс — только после выхода
    в главное меню и новой «Играть».
"""
from __future__ import annotations

import time

from game.core.config import MODE_FAMSUL
from game.game.battle import USTAL_MEME_CHANCE, USTAL_MEME_STEM
from game.game.death_timing import DISAPPOINTED_AT, phase_at
from game.scenes.main_menu import HAMSTER_CHANCE, HAMSTER_IMMUNITY, HAMSTER_MEME


class _FixedRng:
    """Генератор с заданным «броском» — чтобы шанс в тестах был детерминированным."""

    def __init__(self, value: float) -> None:
        self.value = float(value)

    def random(self) -> float:
        return self.value


def _record_memes(app) -> list[str]:
    played: list[str] = []
    orig = app.sounds.play_meme

    def spy(name, *a, **kw):
        ch = orig(name, *a, **kw)
        if ch is not None:
            played.append(str(name).lower())
        return ch

    app.sounds.play_meme = spy
    return played


def _die(battle) -> None:
    battle.boss_max_hp = 9600.0
    battle.boss_hp = 9600.0
    battle._hurt_player(999.0, source="dozer", pierce_dodge=True)


def _to_disappointed(app, battle) -> None:
    """Промотать смерть до фазы после VHS (там и решается судьба мема)."""
    battle.death_t = DISAPPOINTED_AT + 0.05
    app.step(1.0 / 60.0)


def _wait_fight(app, battle, frames: int = 420) -> None:
    for _ in range(frames):
        app.step(1.0 / 60.0)
        if battle.state == "fight":
            return
    raise AssertionError(f"retry не вернул управление, state={battle.state}")


# ---------------------------------------------------------------- хомяк в меню
def test_hamster_meme_chances_and_immunity_constants():
    assert HAMSTER_MEME == "хомяк"
    assert abs(HAMSTER_CHANCE - 0.10) < 1e-9
    assert abs(HAMSTER_IMMUNITY - 30.0) < 1e-9
    assert abs(USTAL_MEME_CHANCE - 0.30) < 1e-9
    assert USTAL_MEME_STEM == "ia-ochen-ustal-boss_dTX7QDU"


def test_hamster_plays_on_ten_percent_roll_and_then_is_mute_for_30_seconds(app):
    scene = app.scene
    scene.dismiss_tutorial()
    played = _record_memes(app)
    scene.chance_rng = _FixedRng(0.0)          # бросок «выпал»

    scene.poke_sergey()
    assert played.count(HAMSTER_MEME) == 1, "хомяк должен звучать при удачном броске"
    left = app.session.hamster_meme_muted_until - time.monotonic()
    assert 29.0 < left <= 30.0, f"иммунитет должен быть 30 с, а осталось {left:.1f}"

    scene.poke_sergey()                        # бросок снова «удачный», но иммунитет держит
    assert played.count(HAMSTER_MEME) == 1, "во время иммунитета хомяк звучать не должен"

    app.session.hamster_meme_muted_until = 0.0  # как будто прошло 30 секунд
    scene.poke_sergey()
    assert played.count(HAMSTER_MEME) == 2, "после иммунитета хомяк снова может выпасть"


def test_hamster_never_plays_on_a_missed_roll(app):
    scene = app.scene
    scene.dismiss_tutorial()
    played = _record_memes(app)
    scene.chance_rng = _FixedRng(HAMSTER_CHANCE + 0.01)   # бросок «не выпал»
    for _ in range(5):
        scene.poke_sergey()
    assert HAMSTER_MEME not in played
    assert app.session.hamster_meme_muted_until == 0.0, "без звука иммунитет не включается"


# ------------------------------------------------- «я очень устал, босс» после VHS
def test_ustal_meme_waits_for_the_end_of_vhs(app):
    played = _record_memes(app)
    b = app.start_battle(MODE_FAMSUL)
    b._meme_rng = _FixedRng(0.0)               # шанс «выпал»
    app.session.next_attempt()                  # вторая попытка захода
    _die(b)

    b.death_t = DISAPPOINTED_AT - 0.2           # ещё крутится VHS
    app.step(1.0 / 60.0)
    assert phase_at(b.death_t) == "vhs"
    assert USTAL_MEME_STEM.lower() not in played, "мем не должен звучать во время VHS"

    _to_disappointed(app, b)
    assert USTAL_MEME_STEM.lower() in played, "после VHS мем должен зазвучать"
    assert app.session.ustal_meme_played is True


def test_ustal_meme_needs_more_than_one_attempt(app):
    played = _record_memes(app)
    b = app.start_battle(MODE_FAMSUL)
    b._meme_rng = _FixedRng(0.0)
    assert app.session.run_attempts == 1
    _die(b)
    _to_disappointed(app, b)
    assert USTAL_MEME_STEM.lower() not in played, "на первой попытке мема быть не должно"

    # «Попробовать ещё раз» — теперь попыток больше одной, мем может выпасть:
    b.press_retry()
    assert app.session.run_attempts == 2
    _wait_fight(app, b)
    b._meme_rng = _FixedRng(0.0)
    _die(b)
    _to_disappointed(app, b)
    assert USTAL_MEME_STEM.lower() in played, "со второй попытки мем должен выпасть"


def test_ustal_meme_plays_only_once_per_run(app):
    played = _record_memes(app)
    b = app.start_battle(MODE_FAMSUL)
    b._meme_rng = _FixedRng(0.0)
    app.session.next_attempt()
    _die(b)
    _to_disappointed(app, b)
    assert played.count(USTAL_MEME_STEM.lower()) == 1

    for _ in range(2):                          # ещё две смерти в том же заходе
        b.press_retry()
        _wait_fight(app, b)
        b._meme_rng = _FixedRng(0.0)
        _die(b)
        _to_disappointed(app, b)
    assert played.count(USTAL_MEME_STEM.lower()) == 1, "в одном заходе мем выпадает только раз"


def test_ustal_meme_returns_after_a_new_run_from_the_menu(app):
    played = _record_memes(app)
    b = app.start_battle(MODE_FAMSUL)
    b._meme_rng = _FixedRng(0.0)
    app.session.next_attempt()
    _die(b)
    _to_disappointed(app, b)
    assert played.count(USTAL_MEME_STEM.lower()) == 1

    # Вышли в меню и нажали «Играть» — это новый заход: попытки снова с первой.
    b2 = app.start_battle(MODE_FAMSUL)
    assert app.session.run_attempts == 1 and app.session.ustal_meme_played is False
    b2._meme_rng = _FixedRng(0.0)
    _die(b2)
    _to_disappointed(app, b2)
    assert played.count(USTAL_MEME_STEM.lower()) == 1, "на первой попытке нового захода мема нет"

    b2.press_retry()
    _wait_fight(app, b2)
    b2._meme_rng = _FixedRng(0.0)
    _die(b2)
    _to_disappointed(app, b2)
    assert played.count(USTAL_MEME_STEM.lower()) == 2, "в новом заходе мем должен выпасть снова"


def test_ustal_meme_can_miss_thirty_percent_roll(app):
    played = _record_memes(app)
    b = app.start_battle(MODE_FAMSUL)
    b._meme_rng = _FixedRng(USTAL_MEME_CHANCE + 0.01)   # бросок «не выпал»
    app.session.next_attempt()
    _die(b)
    _to_disappointed(app, b)
    assert USTAL_MEME_STEM.lower() not in played
    assert app.session.ustal_meme_played is False, "неудачный бросок не сжигает шанс захода"


def test_ustal_meme_never_plays_on_surrender(app):
    """Сдача — не смерть: мем «я очень устал, босс» за неё не выпадает."""
    played = _record_memes(app)
    b = app.start_battle(MODE_FAMSUL)
    b._meme_rng = _FixedRng(0.0)
    app.session.next_attempt()
    b._enter_death(surrendered=True)
    app.step(1.0 / 60.0)
    assert USTAL_MEME_STEM.lower() not in played
    assert app.session.ustal_meme_played is False


# ---------------------------------------------------------------------------
# Громкость самого файла мема-хомяка (просили «сделать хомяк.m4a погромче»)
# ---------------------------------------------------------------------------
def test_hamster_meme_audio_is_boosted_over_other_memes():
    """В манфесте хомяк громче обычных мемов (-18 dBFS) и без пустого хвоста."""
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    manifest = json.loads((root / "assets/generated/audio/manifest.json").read_text(encoding="utf-8"))
    by_stem = {m["stem"]: m for m in manifest["memes"]}
    ham = by_stem[HAMSTER_MEME]
    assert (root / "assets/generated/audio" / ham["file"]).exists()
    assert ham["rms_db"] >= -15.0, "хомяк должен быть заметно громче общего -18 dBFS"
    assert ham["duration"] <= 5.2, "тихий хвост исходника (~1.3 с) срезан"
    others = sorted(m["rms_db"] for stem, m in by_stem.items() if stem != HAMSTER_MEME)
    median = others[len(others) // 2]
    assert ham["rms_db"] > median + 2.0, "и громче медианного мема"
