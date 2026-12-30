# -*- coding: utf-8 -*-
"""Голосовые фразы Сергея из `assets/sergey/*.mp3`:

вихрь «67», 20% фраза после смерти (с цитатой), 10% «ботиночок» на суммарные 40,
«alien gambit» на шахматах, «а что с хитбоксами» на промахе мили, окно боли босса,
«тыщ-тыщ» на нейро-орбах, абилка на фембой-форме, СВО на таране и 30% аура/ловушка
на окне урона игроку. Логика окон/шансов — чистый `SergeyVoiceDirector`, звуки —
подготовленные офлайн `.ogg` клипы (как `sergey_stun`), в рантайме mp3 не играют.
"""
from __future__ import annotations

import json
from pathlib import Path

import pygame
import pytest

from game.core.config import ASSETS_DIR, MODE_ANYA
from game.game.battle import DISAPPOINTED_QUOTES
from game.game.chess_attack import SOUND_INTRO
from game.game.death_timing import DISAPPOINTED_AT
from game.game.sergey_voice import (
    AURA_PHRASES,
    BOSS_HURT_PHRASES,
    BOTINOK_CHANCE,
    BOTINOK_DAMAGE,
    BOTINOK_SPEC,
    DEATH_PHRASES,
    DEATH_PHRASE_CHANCE,
    PLAYER_AURA_CHANCE,
    SERGEY_VOICE_SPECS,
    VOICE_ALIEN_GAMBIT,
    VOICE_BOTINOK_40,
    VOICE_FEMBOY_ABILKA,
    VOICE_HITBOXES,
    VOICE_NEURO_ORBS,
    VOICE_TARAN_SVO,
    VOICE_TRAP,
    VOICE_VORTEX_67,
    SergeyVoiceDirector,
    sergey_voice_spec,
)
from tests.helpers import step

ROOT = Path(__file__).resolve().parent.parent

EXPECTED_FILENAMES = {
    "stun.mp3",
    "67.mp3",
    "200, петух 200.mp3",
    "ооооо братан кым карандаш 200.mp3",
    "изи и смеётся.mp3",
    "да ты лих просто.mp3",
    "пипец ты лих.mp3",
    "КАПЕЦ ТЫ БОТИНОК какой нафик 40 я тебе дал я тебе дал 38 и потом ещё 2 патрона попал.mp3",
    "alien gambit.mp3",
    "а что с хитбоксами.mp3",
    "а, нормально.mp3",
    "капец.mp3",
    "ой-ой-ой-ой нет нет нет.mp3",
    "такой сейчас возьму просто тыщ-тыщ-тыщ-тыщ.mp3",
    "он же реально потратил абилку, которая 30 секунд КДшится на меня.mp3",
    "потенциальная отправка на СВО, опа я вижу одного уже.mp3",
    "аурный, АУРНЫЙ КРИТ, оп-оп-оп-оп.mp3",
    "ооооо братан это ловушка была.mp3",
}


class _StubRng:
    """Очередь заданных `random()` + `choice()` по индексу — детерминированные броски."""

    def __init__(self, values=(), choice_index: int = 0) -> None:
        self.values = list(values)
        self.choice_index = int(choice_index)

    def random(self) -> float:
        assert self.values, "непредвиденный бросок RNG директора"
        return self.values.pop(0)

    def choice(self, seq):
        seq = tuple(seq)
        return seq[self.choice_index % len(seq)]


def _director(values=(), choice_index: int = 0) -> SergeyVoiceDirector:
    return SergeyVoiceDirector(_StubRng(values, choice_index))  # type: ignore[arg-type]


# ------------------------------------------------------------------ спеки и клипы
def test_all_sergey_voice_files_and_prepared_clips_exist():
    assert {s.filename for s in SERGEY_VOICE_SPECS} == EXPECTED_FILENAMES
    assert len({s.key for s in SERGEY_VOICE_SPECS}) == len(SERGEY_VOICE_SPECS), "ключи клипов уникальны"
    for spec in SERGEY_VOICE_SPECS:
        assert (ASSETS_DIR / "sergey" / spec.filename).exists(), f"нет исходника {spec.filename}"

    assert DEATH_PHRASE_CHANCE == pytest.approx(0.20)
    assert BOTINOK_CHANCE == pytest.approx(0.10)
    assert BOTINOK_DAMAGE == pytest.approx(40.0)
    assert PLAYER_AURA_CHANCE == pytest.approx(0.30)
    assert [s.key for s in BOSS_HURT_PHRASES] == [
        "sergey_hurt_normalno", "sergey_hurt_kapets", "sergey_hurt_oyoyoy"]
    assert [s.key for s in AURA_PHRASES] == ["sergey_aura_crit", VOICE_TRAP]
    # Цитата фразы смерти — буквально расшифровка из названия файла.
    assert [s.quote_text for s in DEATH_PHRASES] == [s.stem for s in DEATH_PHRASES]

    manifest = json.loads((ROOT / "assets/generated/audio/manifest.json").read_text(encoding="utf-8"))
    for spec in SERGEY_VOICE_SPECS:
        entry = manifest["clips"][spec.key]
        assert entry["source"] == spec.filename
        assert (ROOT / "assets/generated/audio" / entry["file"]).exists(), spec.key
        assert -20.0 <= entry["rms_db"] <= -16.0, f"{spec.key} должен быть нормализован ~-18 dBFS: {entry}"
        limit = spec.max_duration if spec.max_duration is not None else float("inf")
        assert entry["duration"] <= limit + 0.05, f"{spec.key} длиннее среза подготовки: {entry}"

    trap = sergey_voice_spec(VOICE_TRAP)
    assert trap is not None and trap.max_duration == pytest.approx(5.0)
    assert manifest["clips"][VOICE_TRAP]["duration"] <= 5.05, "«ловушка» обрезана на 5-й секунде"


def test_soundbank_plays_sergey_voice_with_meme_volume_and_cooldown(app):
    app.sounds.preload_sergey_voices()
    app.settings.set("master_volume", 0.5)
    app.settings.set("meme_volume", 0.4)

    ch = app.sounds.play_sergey_voice(VOICE_VORTEX_67, cooldown=30.0)
    assert ch is not None
    assert abs(ch.get_volume() - 0.2) < 0.02, "громкость — master*meme, как у мем-звуков боя"
    assert app.sounds.last_played_meme == VOICE_VORTEX_67
    assert app.sounds.play_sergey_voice(VOICE_VORTEX_67, cooldown=30.0) is None, "кулдаун держит повтор"
    assert app.sounds.play_sergey_voice("sergey_no_such_phrase") is None

    trap_file = app.sounds._clips_rel[VOICE_TRAP]
    snd = app.sounds._load_rel(trap_file)
    assert snd is not None and snd.get_length() <= 5.05


# ------------------------------------------------------------------ директор: окна и шансы
def test_botinok_armed_once_per_battle_at_cumulative_40():
    d = _director([0.05])  # 0.05 < 10% — бой помечен в самом начале
    assert d.botinok_armed is True
    assert d.note_player_damage(25.0, 0.0) is None
    assert d.note_player_damage(14.0, 0.1) is None, "суммарно 39 < 40 — ещё рано"
    assert d.note_player_damage(1.0, 0.2) is BOTINOK_SPEC, "суммарно ровно 40 за весь бой"
    assert d.botinok_played is True
    assert d.player_damage_total == pytest.approx(40.0)

    # Второй раз за тот же бой — никогда (второй фронт окна ауры гасится неудачным броском).
    d.rng.values.append(0.99)  # type: ignore[attr-defined]
    assert d.note_player_damage(40.0, 100.0) is None

    not_armed = _director([0.99, 0.99])
    assert not_armed.botinok_armed is False
    assert not_armed.note_player_damage(40.0, 0.0) is None  # аура: бросок 0.99 мимо
    assert not_armed.botinok_played is False
    assert _director([0.10]).botinok_armed is False, "граница шанса строгая: random() < 0.10"


def test_botinok_wins_over_aura_on_same_hit_without_consuming_aura_roll():
    d = _director([0.0])  # помечен; очередь бросков после конструктора пуста
    assert d.note_player_damage(40.0, 0.0) is BOTINOK_SPEC
    assert d.rng.values == []  # type: ignore[attr-defined]  # бросок ауры не делался вообще


def test_boss_hurt_burst_window_threshold_cooldown_and_expiry():
    d = _director([0.99], choice_index=1)
    assert d.note_boss_damage(0.0, 0.0) is None
    assert d.note_boss_damage(60.0, 0.0) is None
    assert d.note_boss_damage(59.0, 1.0) is None, "119 за окно < 120"
    spec = d.note_boss_damage(1.0, 2.0)
    assert spec is not None and spec.key == "sergey_hurt_kapets", "ровно 120 за 3 с"
    assert d.note_boss_damage(200.0, 2.1) is None, "внутри отката 12 с фраза не спамится"
    assert d.note_boss_damage(120.0, 20.0) is not None, "после отката окно снова может сработать"

    expired = _director([0.99])
    assert expired.note_boss_damage(119.0, 0.0) is None
    assert expired.note_boss_damage(119.0, 10.0) is None, "первое попадание уже вне окна 3 с"
    assert expired.note_boss_damage(1.0, 10.1) is not None


def test_player_aura_burst_30_percent_boundary_and_consumed_front():
    hit = _director([0.99, 0.29], choice_index=1)
    spec = hit.note_player_damage(40.0, 0.0)
    assert spec is not None and spec.key == VOICE_TRAP

    boundary = _director([0.99, 0.30])
    assert boundary.note_player_damage(40.0, 0.0) is None, "граница строгая: random() < 0.30"
    boundary.rng.values.append(0.0)  # type: ignore[attr-defined]
    assert boundary.note_player_damage(40.0, 1.0) is None, "фронт уже потреблён откатом/очисткой окна"
    assert boundary.rng.values == [0.0]  # type: ignore[attr-defined]  # и бросок не делался

    below = _director([0.99, 0.0])
    assert below.note_player_damage(39.0, 0.0) is None
    assert below.note_player_damage(39.0, 10.0) is None, "окно 3 с протухло — суммарные 78 ауру не дают"
    assert below.rng.values == [0.0]  # type: ignore[attr-defined]


def test_death_phrase_roll_20_percent_and_all_five_quotes():
    for idx, expected in enumerate(DEATH_PHRASES):
        d = _director([0.99, 0.19], choice_index=idx)  # первый бросок — конструктор (10%)
        got = d.roll_death_phrase()
        assert got is expected
        assert got.quote_text == got.stem, "цитата = расшифровка из названия файла"
    assert _director([0.99, 0.20]).roll_death_phrase() is None, "граница строгая: random() < 0.20"
    assert _director([0.99, 0.99]).roll_death_phrase() is None


def test_reset_windows_keeps_botinok_total_but_clears_bursts():
    d = _director([0.0])
    assert d.note_player_damage(30.0, 0.0) is None
    d.reset_windows()
    assert d.player_damage_total == pytest.approx(30.0), "сумма за весь бой переживает retry"
    assert d.note_player_damage(10.0, 0.0) is BOTINOK_SPEC

    d2 = _director([0.99])
    assert d2.note_boss_damage(119.0, 0.0) is None
    d2.reset_windows()
    assert d2.note_boss_damage(119.0, 0.0) is None, "окно боли очищено — 119 больше не суммируется со старым"
    assert d2.note_boss_damage(1.0, 0.0) is not None


# ------------------------------------------------------------------ интеграция в бой
def _battle(app, difficulty: str = "normal"):
    app.settings.set("difficulty", difficulty, save=False)
    b = app.start_battle(MODE_ANYA, skip_intro=True)
    b.boss_attack_cd = 9999.0
    b.comp_attack_cd = 9999.0
    b.tiktok_timer = 9999.0
    b.invuln_timer = 0.0
    return b


def _spy_voices(app) -> list[str]:
    played: list[str] = []
    orig = app.sounds.play_sergey_voice

    def spy(key, *args, **kwargs):
        ch = orig(key, *args, **kwargs)
        if ch is not None:
            played.append(str(key))
        return ch

    app.sounds.play_sergey_voice = spy
    return played


def _spy_memes(app) -> list[str]:
    played: list[str] = []
    orig = app.sounds.play_meme

    def spy(name, *args, **kwargs):
        ch = orig(name, *args, **kwargs)
        if ch is not None:
            played.append(str(name).lower())
        return ch

    app.sounds.play_meme = spy
    return played


def test_attack_triggers_play_sergey_voice_over_existing_memes(app):
    voices = _spy_voices(app)
    memes = _spy_memes(app)
    chess_sounds: list[str] = []
    orig_chess = app.sounds.play_chess_sound

    def spy_chess(filename, *args, **kwargs):
        ch = orig_chess(filename, *args, **kwargs)
        if ch is not None:
            chess_sounds.append(str(filename))
        return ch

    app.sounds.play_chess_sound = spy_chess

    b = _battle(app)
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(200, 100)

    assert b.trigger_attack("vortex_67")
    assert voices == [VOICE_VORTEX_67]

    voices.clear(); memes.clear()
    assert b.trigger_attack("neuro_orbs")
    assert voices == [VOICE_NEURO_ORBS]
    assert "rezultaty-po-zaprosu-robloks" in memes, "старый мем нейро-орб не заменяется, а дополняется"

    voices.clear()
    assert b.trigger_attack("charge_dash")
    assert voices == [VOICE_TARAN_SVO]

    voices.clear(); chess_sounds.clear()
    assert b.trigger_attack("chess_game")
    assert voices == [VOICE_ALIEN_GAMBIT]
    assert SOUND_INTRO in chess_sounds, "шахматное интро продолжает играть как раньше"


def test_femboy_ult_always_plays_abilka_phrase(app):
    voices = _spy_voices(app)
    b = _battle(app)
    b.femboy_timer = 0.0
    b.ult_cd = 0.0
    assert b.try_femboy_ult() is True
    assert voices == [VOICE_FEMBOY_ABILKA]
    assert b.try_femboy_ult() is False, "повторное превращение невозможно (форма уже активна)"
    assert voices == [VOICE_FEMBOY_ABILKA]


def test_melee_miss_plays_hitboxes_over_parry_meme(app):
    voices = _spy_voices(app)
    memes = _spy_memes(app)
    b = _battle(app, "story")
    b.boss_pos = pygame.Vector2(0, 0)
    b.player_pos = pygame.Vector2(120, 0)
    b._melee_proximity_cd = 0.0
    b._update_boss(1 / 60)
    assert b._attack("melee_smack") is not None
    b.player_pos = pygame.Vector2(-150, 0)  # ушёл из сектора во время замаха
    for _ in range(70):
        b._update_boss(1 / 60)
    assert b.player_hp == b.max_player_hp, "удар действительно промахнулся"
    assert voices == [VOICE_HITBOXES]
    assert "parry-ultrakill" in memes, "старый мем промаха продолжает играть"


def test_boss_damage_burst_plays_hurt_phrase_once(app):
    voices = _spy_voices(app)
    b = _battle(app)
    b.damage_boss(60.0)
    assert voices == []
    b.damage_boss(60.0)
    assert len(voices) == 1 and voices[0] in {s.key for s in BOSS_HURT_PHRASES}
    b.damage_boss(120.0)
    assert len(voices) == 1, "тот же battle_time — откат 12 с не даёт второй фразы подряд"


def test_player_botinok_and_aura_integration(app):
    voices = _spy_voices(app)

    b = _battle(app)
    d = b._sergey_voices
    d.botinok_armed = True
    d.botinok_played = False
    d.player_damage_total = 0.0
    d.reset_windows()
    assert b._hurt_player(20.0, source="test_voice") is True
    assert voices == []
    b.invuln_timer = 0.0
    assert b._hurt_player(20.0, source="test_voice") is True
    assert voices == [VOICE_BOTINOK_40], "суммарные 40 за бой в помеченном бою"
    b.invuln_timer = 0.0
    assert b._hurt_player(20.0, source="test_voice") is True
    assert voices == [VOICE_BOTINOK_40], "только один раз за бой"

    voices.clear()
    b2 = _battle(app)
    d2 = b2._sergey_voices
    d2.botinok_armed = False
    d2.botinok_played = False
    d2.player_damage_total = 0.0
    d2.reset_windows()
    stub = _StubRng([0.0], choice_index=1)
    b2._sergey_voice_rng = stub
    d2.rng = stub
    assert b2._hurt_player(40.0, source="test_voice") is True
    assert voices == [VOICE_TRAP]
    assert sergey_voice_spec(VOICE_TRAP).max_duration == pytest.approx(5.0)


def _to_disappointed_phase(app, battle) -> None:
    battle.death_t = DISAPPOINTED_AT + 0.05
    app.step(1.0 / 60.0)


def test_death_phrase_replaces_disappointed_clip_and_quote(app):
    voices = _spy_voices(app)
    disapp: list[str] = []
    orig_dis = app.sounds.play_disappointed

    def spy_dis(key, *args, **kwargs):
        disapp.append(str(key))
        return orig_dis(key, *args, **kwargs)

    app.sounds.play_disappointed = spy_dis

    b = _battle(app)
    stub = _StubRng([0.0], choice_index=2)  # 20% выпал, фраза — третья из пяти
    b._sergey_voice_rng = stub
    b._sergey_voices.rng = stub
    b._enter_death()
    _to_disappointed_phase(app, b)

    expected = DEATH_PHRASES[2]
    assert voices == [expected.key]
    assert disapp == [], "мем-клип разочарования заменён фразой Сергея"
    assert b._sergey_death_spec is expected
    assert b._death_quote == expected.quote_text
    assert b.bubbles["Сергей"]["text"] == expected.quote_text

    step(app, 30)
    assert voices == [expected.key], "фраза звучит ровно один раз на смерть"


def test_death_phrase_miss_keeps_disappointed_clip_and_pool_quote(app):
    voices = _spy_voices(app)
    disapp: list[str] = []
    orig_dis = app.sounds.play_disappointed

    def spy_dis(key, *args, **kwargs):
        disapp.append(str(key))
        return orig_dis(key, *args, **kwargs)

    app.sounds.play_disappointed = spy_dis

    b = _battle(app)
    stub = _StubRng([0.99])  # 20% не выпал
    b._sergey_voice_rng = stub
    b._sergey_voices.rng = stub
    b._enter_death()
    _to_disappointed_phase(app, b)

    assert voices == []
    assert len(disapp) == 1
    assert b._sergey_death_spec is None
    assert b._death_quote in DISAPPOINTED_QUOTES


def test_death_phrase_never_rolls_on_surrender(app):
    voices = _spy_voices(app)
    b = _battle(app)
    stub = _StubRng([0.0])
    b._sergey_voice_rng = stub
    b._sergey_voices.rng = stub
    b._enter_death(surrendered=True)
    step(app, 3)
    assert voices == []
    assert b._sergey_death_spec is None
    assert stub.values == [0.0], "при сдаче бросок 20% вообще не делается"
