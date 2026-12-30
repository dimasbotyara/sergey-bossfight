# -*- coding: utf-8 -*-
"""Голосовые фразы Сергея из `assets/sergey/*.mp3` — чистые спецификации и логика-триггеры.

Модуль специально БЕЗ pygame (как `death_timing.py`): здесь только
имя файла рядом со спрайтами Сергея, ключ подготовленного офлайн-клипа
(`assets/generated/audio/clips/<key>.ogg`, см. `tools/prepare_assets.py`),
цитата для экрана смерти и пороговые окна урона обоих направлений.

Правила (номера — пункты ТЗ на голос Сергея):
1. Вихрь «67» (`vortex_67`) — фраза «67».
2. После смерти игрока с шансом 20% вместо разочарованного мем-клипа звучит
   одна из пяти фраз Сергея; выбранная фраза становится и цитатой на экране
   смерти (в названии файла буквально расшифровка сказанного).
3. В начале боя с шансом 10% бой помечается «ботиночным»: когда Сергей
   суммарно наносит игроку 40 урона за весь бой — один раз звучит
   «КАПЕЦ ТЫ БОТИНОК...».
4. Появление шахматной атаки — «alien gambit».
5. Промах ближней атакой Сергея (`_boss_melee_missed`) — «а что с хитбоксами».
6. Сергей получил много урона за короткое время — случайная фраза из трёх.
7. Атака `neuro_orbs` — «такой сейчас возьму просто тыщ-тыщ-тыщ-тыщ».
8. Игрок превратился в фембой-форму — ВСЕГДА фраза про потраченную абилку на 30 с КД.
9. Таран «Сергей на звуке» (`charge_dash`) — фраза про отправку на СВО.
10. Сергей нанёс игроку много урона за короткое время — с шансом 30% случайная
    фраза («аурный крит» / «это ловушка была»); файл «ловушка» режется на
    5 секундах ещё при офлайн-подготовке (дальше там тишина).

Пороги «много за короткое время» (п.6 и п.10) — скользящее окно 3 секунды:
боссу ≥120 урона, игроку ≥40 HP. Срабатывание — по фронту пересечения порога:
окно очищается, дальше действует откат 12 с (повторный фронт внутри отката
подавляется и тоже очищает окно), чтобы фразы не спамили на каждом тике урона
(лучи / Влад / веер сердечек) и не перекрывали друг друга.
"""
from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class SergeyVoiceSpec:
    """Один голосовой файл Сергея: ключ клипа, исходный mp3 и (опция) цитата/срез."""

    key: str
    filename: str
    # Цитата для экрана смерти; None — цитатой считается стем файла
    # (в названии буквально расшифровано, что говорит Сергей).
    quote: str | None = None
    # Макс. длительность исходника при офлайн-подготовке клипа (None = целиком).
    max_duration: float | None = None

    @property
    def stem(self) -> str:
        return self.filename[:-4] if self.filename.lower().endswith(".mp3") else self.filename

    @property
    def quote_text(self) -> str:
        return self.quote if self.quote is not None else self.stem


VOICE_STUN = "sergey_stun"
VOICE_VORTEX_67 = "sergey_vortex_67"
VOICE_BOTINOK_40 = "sergey_botinyok_40"
VOICE_ALIEN_GAMBIT = "sergey_alien_gambit"
VOICE_HITBOXES = "sergey_hitboxes"
VOICE_NEURO_ORBS = "sergey_neuro_orbs_tyssh"
VOICE_FEMBOY_ABILKA = "sergey_femboy_abilka"
VOICE_TARAN_SVO = "sergey_taran_svo"
VOICE_AURA_CRIT = "sergey_aura_crit"
VOICE_TRAP = "sergey_trap"

SERGEY_VOICE_SPECS: tuple[SergeyVoiceSpec, ...] = (
    SergeyVoiceSpec(VOICE_STUN, "stun.mp3"),
    SergeyVoiceSpec(VOICE_VORTEX_67, "67.mp3"),
    SergeyVoiceSpec("sergey_death_petukh200", "200, петух 200.mp3"),
    SergeyVoiceSpec("sergey_death_kym_karandash200", "ооооо братан кым карандаш 200.mp3"),
    SergeyVoiceSpec("sergey_death_ezi", "изи и смеётся.mp3"),
    SergeyVoiceSpec("sergey_death_lih_prosto", "да ты лих просто.mp3"),
    SergeyVoiceSpec("sergey_death_pipets_lih", "пипец ты лих.mp3"),
    SergeyVoiceSpec(
        VOICE_BOTINOK_40,
        "КАПЕЦ ТЫ БОТИНОК какой нафик 40 я тебе дал я тебе дал 38 и потом ещё 2 патрона попал.mp3",
    ),
    SergeyVoiceSpec(VOICE_ALIEN_GAMBIT, "alien gambit.mp3"),
    SergeyVoiceSpec(VOICE_HITBOXES, "а что с хитбоксами.mp3"),
    SergeyVoiceSpec("sergey_hurt_normalno", "а, нормально.mp3"),
    SergeyVoiceSpec("sergey_hurt_kapets", "капец.mp3"),
    SergeyVoiceSpec("sergey_hurt_oyoyoy", "ой-ой-ой-ой нет нет нет.mp3"),
    SergeyVoiceSpec(VOICE_NEURO_ORBS, "такой сейчас возьму просто тыщ-тыщ-тыщ-тыщ.mp3"),
    SergeyVoiceSpec(
        VOICE_FEMBOY_ABILKA,
        "он же реально потратил абилку, которая 30 секунд КДшится на меня.mp3",
    ),
    SergeyVoiceSpec(VOICE_TARAN_SVO, "потенциальная отправка на СВО, опа я вижу одного уже.mp3"),
    SergeyVoiceSpec(VOICE_AURA_CRIT, "аурный, АУРНЫЙ КРИТ, оп-оп-оп-оп.mp3"),
    # Дальше 5-й секунды — тишина: клип режется ещё при подготовке (см. prepare_assets).
    SergeyVoiceSpec(VOICE_TRAP, "ооооо братан это ловушка была.mp3", max_duration=5.0),
)

SERGEY_VOICE_BY_KEY: dict[str, SergeyVoiceSpec] = {s.key: s for s in SERGEY_VOICE_SPECS}


def sergey_voice_spec(key: str) -> SergeyVoiceSpec | None:
    return SERGEY_VOICE_BY_KEY.get(str(key))


# П.2: фразы после смерти игрока (цитата на экране = стем файла).
DEATH_PHRASES: tuple[SergeyVoiceSpec, ...] = tuple(
    SERGEY_VOICE_BY_KEY[k]
    for k in (
        "sergey_death_petukh200",
        "sergey_death_kym_karandash200",
        "sergey_death_ezi",
        "sergey_death_lih_prosto",
        "sergey_death_pipets_lih",
    )
)
DEATH_PHRASE_CHANCE = 0.20

# П.3: «ботиночный» бой.
BOTINOK_CHANCE = 0.10
BOTINOK_DAMAGE = 40.0
BOTINOK_SPEC = SERGEY_VOICE_BY_KEY[VOICE_BOTINOK_40]

# П.6: Сергей получил много урона за короткое время.
BOSS_HURT_WINDOW_SEC = 3.0
BOSS_HURT_DAMAGE = 120.0
BOSS_HURT_COOLDOWN_SEC = 12.0
BOSS_HURT_PHRASES: tuple[SergeyVoiceSpec, ...] = tuple(
    SERGEY_VOICE_BY_KEY[k]
    for k in ("sergey_hurt_normalno", "sergey_hurt_kapets", "sergey_hurt_oyoyoy")
)

# П.10: Сергей нанёс игроку много урона за короткое время.
PLAYER_AURA_WINDOW_SEC = 3.0
PLAYER_AURA_DAMAGE = 40.0
PLAYER_AURA_CHANCE = 0.30
PLAYER_AURA_COOLDOWN_SEC = 12.0
AURA_PHRASES: tuple[SergeyVoiceSpec, ...] = tuple(
    SERGEY_VOICE_BY_KEY[k] for k in (VOICE_AURA_CRIT, VOICE_TRAP)
)


class SergeyVoiceDirector:
    """Состояние голосовых триггеров одного боя (сцены `BattleScene`).

    Время `now` передаёт вызывающий код — это часы боя (`battle_time`),
    поэтому окна и откаты замирают на паузе/видео/рулетке вместе с боем.
    Генератор случайностей — отдельный от общего RNG сцены и от `_meme_rng`:
    броски голосовых фраз не должны ломать «шансовые» мемы (хомяк/устал).
    """

    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng: random.Random = rng if rng is not None else random.Random()
        # П.3: бросок «помечен ли бой» делается один раз в начале боя.
        self.botinok_armed: bool = self.rng.random() < BOTINOK_CHANCE
        self.botinok_played: bool = False
        # Суммарно урона, который Сергей нанёс игроку за весь бой (после щита).
        self.player_damage_total: float = 0.0
        self._boss_hits: deque[tuple[float, float]] = deque()
        self._player_hits: deque[tuple[float, float]] = deque()
        self._boss_hurt_cd_until: float = float("-inf")
        self._player_aura_cd_until: float = float("-inf")

    def reset_windows(self) -> None:
        """Сброс окон урона и откатов после смерти (часы боя обнулились в респавне).

        «Ботиночная» пометка и суммарный урон за весь бой НЕ сбрасываются:
        бой (сцена) продолжается после retry, а фраза по ТЗ — одна за бой.
        """
        self._boss_hits.clear()
        self._player_hits.clear()
        self._boss_hurt_cd_until = float("-inf")
        self._player_aura_cd_until = float("-inf")

    @staticmethod
    def _note_burst(
        hits: deque[tuple[float, float]],
        amount: float,
        now: float,
        window_sec: float,
        threshold: float,
    ) -> bool:
        """Добавляет урон в скользящее окно; True — только на фронте пересечения порога.

        При пересечении окно очищается, чтобы следующее срабатывание требовало
        свежего накопления урона, а не держалось на старом хвосте окна.
        """
        cutoff = float(now) - float(window_sec)
        while hits and hits[0][0] < cutoff:
            hits.popleft()
        prev_total = sum(d for (_t, d) in hits)
        hits.append((float(now), float(amount)))
        if prev_total < threshold <= prev_total + float(amount):
            hits.clear()
            return True
        return False

    def roll_death_phrase(self) -> SergeyVoiceSpec | None:
        """П.2: 20% на фразу Сергея после смерти; какая именно — всегда случайно."""
        if self.rng.random() >= DEATH_PHRASE_CHANCE:
            return None
        return self.rng.choice(DEATH_PHRASES)

    def note_boss_damage(self, amount: float, now: float) -> SergeyVoiceSpec | None:
        """П.6: Сергей получил много урона за короткое время — случайная фраза."""
        dmg = float(amount)
        if dmg <= 0.0:
            return None
        crossed = self._note_burst(
            self._boss_hits, dmg, now, BOSS_HURT_WINDOW_SEC, BOSS_HURT_DAMAGE)
        if not crossed:
            return None
        if float(now) < self._boss_hurt_cd_until:
            return None  # откат: фронт всё равно «съеден» очисткой окна выше
        self._boss_hurt_cd_until = float(now) + BOSS_HURT_COOLDOWN_SEC
        return self.rng.choice(BOSS_HURT_PHRASES)

    def note_player_damage(self, amount: float, now: float) -> SergeyVoiceSpec | None:
        """П.3 + п.10 по фактическому урону игрока (HP, после щита).

        Приоритет у редкого «ботиночного» за весь бой: если в этот же удар
        пересеклись и суммарные 40 за бой, и окно ауры — звучит «ботиночок»,
        а аура-фронт потреблён (окно очищено, откат взведён), чтобы две фразы
        Сергея не орали одновременно. Откат ауры взводится и при неудачном
        30% броске: следующий шанс — на следующем отдельном фронте окна.
        """
        dmg = float(amount)
        if dmg <= 0.0:
            return None
        self.player_damage_total += dmg
        crossed = self._note_burst(
            self._player_hits, dmg, now, PLAYER_AURA_WINDOW_SEC, PLAYER_AURA_DAMAGE)
        botinok_now = (
            self.botinok_armed
            and not self.botinok_played
            and self.player_damage_total >= BOTINOK_DAMAGE
        )
        if botinok_now:
            self.botinok_played = True
        if not crossed:
            return BOTINOK_SPEC if botinok_now else None
        if float(now) < self._player_aura_cd_until:
            return BOTINOK_SPEC if botinok_now else None
        self._player_aura_cd_until = float(now) + PLAYER_AURA_COOLDOWN_SEC
        if botinok_now:
            return BOTINOK_SPEC
        if self.rng.random() < PLAYER_AURA_CHANCE:
            return self.rng.choice(AURA_PHRASES)
        return None
