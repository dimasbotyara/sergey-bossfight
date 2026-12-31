# -*- coding: utf-8 -*-
"""Аналитическая карта трека DEMON'S SHOT: биты, дропы, нагнетание.

Как получены числа (см. также tools/analyze_music.py):
1. Декодирование аудиодорожки в моно 22050 Гц через ffmpeg.
2. Фильтр Баттерворта низких частот (<120 Гц) и спектральный поток в STFT.
3. Автокорреляция/фазовый гребень дали темп ровно 126.0 BPM (доля 0.4761905 с),
   а пики низкого баса и окна RMS показали выраженные выбросы энергии:
   - ~17.3 с: после «Let's drink until we die» — бас проваливался до −36 дБ и бил на −5.8 дБ;
   - 78.02 с: после «Come on, three, two, one, then down the hatch» — «Get loose»;
   - 108.57–123.74 с: в файле LYRICS стоит ПУСТАЯ метка [01:48.57], а следующая
     строка — только [02:03.74] «So, how 'bout another round?». Это чистый
     инструментальный участок с ровным тяжёлым басом (−5.8 dBFS). Идеальный дроп
     вообще без строк субтитров — всё плывёт 15 секунд!
   - 125.56–138.60 с: сразу после вопроса «Как насчёт ещё одного круга?» бас
     взлетает до −3.3 dBFS (самый жирный бас в треке).
   - 171.45–185.70 с: второй «Get loose» после «let's go insane».
   - 218.59–249.75 с: финальный мега-дроп (перед ним снова провал баса в −38.6 дБ,
     а заканчивается за пару секунд до смеха «Hahahahaha» на 4:12.10).
"""

BPM = 126.0
BEAT_SECONDS = 60.0 / BPM          # 0.476190476...
BEAT_OFFSET = 0.2309               # фаза бита, измеренная по всплескам onset
DEMONS_DURATION = 255.28
FIREFLIES_DURATION = 198.0

# Окна дропов (секунды, интенсивность расплывания 0..1, русский заголовок)
DROP_WINDOWS: list[dict] = [
    {
        "start": 17.30, "end": 31.66, "intensity": 1.0,
        "title": "Дроп №1 — «Пьём до смерти»",
        "source": "После строки «Let's drink until we die» (0:15.40): бас вырубается и пробивается на 17.3 с",
    },
    {
        "start": 78.02, "end": 92.85, "intensity": 0.92,
        "title": "Дроп №2 — «Расслабься!»",
        "source": "После отсчёта «три, два, один» (1:15.95), на строке Get loose (1:18.02)",
    },
    {
        "start": 108.57, "end": 123.50, "intensity": 1.0,
        "title": "Мега-дроп без слов — «Дно бутылки»",
        "source": "Пустая LRC-метка [01:48.57] до «So, how 'bout another round?» [02:03.74] — 15 с чистого баса",
    },
    {
        "start": 125.56, "end": 138.60, "intensity": 1.0,
        "title": "Бас-дроп — «Как насчёт ещё одного круга?»",
        "source": "После вопроса [02:03.74] пауза баса (~125.0 с, −25 дБ), затем удар баса на −3.3 dBFS",
    },
    {
        "start": 171.45, "end": 185.70, "intensity": 0.95,
        "title": "Дроп №5 — «Давай сойдём с ума»",
        "source": "После «три, два, один, давай сойдём с ума» (2:49.12), на [02:51.45]",
    },
    {
        "start": 218.59, "end": 249.75, "intensity": 1.0,
        "title": "ФИНАЛЬНЫЙ ДРОП — «Выпивай до конца»",
        "source": "После «So, tell me what you really thinkin' of» (3:36.79) и провала баса в 3:38 до аутро",
    },
]

# СКРИПТОВЫЕ атаки по таймингу песни (ТОЛЬКО DEMON'S SHOT / режим Фам Суль!):
# срабатывают ровно при пересечении указанных секунд песни, а не в случайной ротации.
SONG_SCRIPT_CUES: list[dict] = [
    {"t": 17.30, "attack": "cork_salute",
     "label": "Салют пробок — «Пьём до смерти»!"},
    {"t": 75.95, "attack": "countdown_slams",
     "label": "Обратный отсчёт — три, два, один!"},
    {"t": 78.02, "attack": "cork_salute",
     "label": "Салют пробок — Get loose!"},
    {"t": 108.57, "attack": "lemonade_flood",
     "label": "Лимонадный потоп — дно бутылки!"},
    {"t": 125.56, "attack": "lemonade_flood",
     "label": "Лимонадный потоп — «Ещё по одному?»"},
    {"t": 171.45, "attack": "cork_salute",
     "label": "Салют пробок — «Сойдём с ума»!"},
    {"t": 218.59, "attack": "cork_salute",
     "label": "ФИНАЛЬНЫЙ салют пробок!"},
    {"t": 232.0, "attack": "rave_spiral",
     "label": "Рейв-спираль — финальный дроп!"},
]

def beat_pulse(song_time: float) -> float:
    """Возвращает 0..1 (1 ровно на доле, плавно спадает между долями)."""
    phase = ((song_time - BEAT_OFFSET) % BEAT_SECONDS) / BEAT_SECONDS
    return max(0.0, (1.0 - phase) ** 3)


def in_drop(song_time: float) -> dict | None:
    for w in DROP_WINDOWS:
        if w["start"] <= song_time < w["end"]:
            return w
    return None


def drop_progress(song_time: float, window: dict) -> float:
    span = max(0.001, window["end"] - window["start"])
    return max(0.0, min(1.0, (song_time - window["start"]) / span))


def drop_fx_level(song_time: float, smooth: float = 1.0) -> tuple[float, float]:
    """Возвращает (текущий_уровень_мельтефекта, сила_нагнетания_перед_дропом).

    Нагнетание — мягкий подъём за 2.8 секунды до дропа; сам эффект включается
    резко на границе дропа (0.08 с атака, чтобы ощущался именно УДАР!), а при
    выходе из дропа сглаживается на smooth секунд (по умолчанию около 1.0 с).
    """
    t = song_time % DEMONS_DURATION
    for w in DROP_WINDOWS:
        if w["start"] <= t < w["end"]:
            p = (t - w["start"]) / max(0.01, w["end"] - w["start"])
            # Лёгкая органическая волна настроения внутри длинного дропа, но базово 1.0
            wave = 0.92 + 0.08 * __import__("math").sin(p * 12.566)
            return float(w["intensity"]) * wave, 0.0
    # Ближайший следующий дроп
    for w in DROP_WINDOWS:
        pre_start = w["start"] - 2.8
        if pre_start <= t < w["start"]:
            pr = (t - pre_start) / 2.8
            return 0.0, pr * pr
    return 0.0, 0.0


def next_drop_info(song_time: float) -> tuple[float, dict] | None:
    """Через сколько секунд начнётся следующий дроп и его описание."""
    t = song_time % DEMONS_DURATION
    for w in DROP_WINDOWS:
        if w["start"] > t:
            return w["start"] - t, w
    # в текущем цикле дропов больше не будет до повтора песни (если индекс кончается рано)
    w = DROP_WINDOWS[0]
    return (DEMONS_DURATION - t) + w["start"], w

# ---------------------------------------------------------------------------
# Добивание Сергея после победы (ULTRA SUPER EPIC FINISHER)
# ---------------------------------------------------------------------------
# Точки дропа в исходных песнях (секунды от начала файла). Обе песни запускаются
# не с нуля, а за FINISHER_LEAD секунд до дропа (start = drop - lead), поэтому
# дроп в сцене наступает ровно через FINISHER_LEAD секунд после победы.
FINISHER_DROP_TIMING: dict[str, float] = {
    "dark_aura_funk": 9.975,   # DARK AURA FUNK (Super Slowed)
    "montagem_piranha": 8.90,  # MONTAGEM PIRANHA - Slowed
}
FINISHER_LEAD = 5.0              # музыка стартует за 5 с до дропа
FINISHER_STAND_BEFORE_DROP = 1.0  # за 1 с до дропа «димас ботяра» встаёт слева от Сергея
FINISHER_WHITE_BEFORE_DROP = 0.1  # за 0.1 с до дропа мир белый, герои чёрные
FINISHER_INVERT_DURATION = 0.2    # инверсия мира в момент дропа
FINISHER_SHATTER_DELAY = 0.5      # через 0.5 с после эффектов Сергей рассыпается стеклом
FINISHER_MENU_AFTER_DROP = 5.0    # через 5 с после эффекта появляется меню победы

