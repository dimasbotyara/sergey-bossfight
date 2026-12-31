# -*- coding: utf-8 -*-
"""Реплики-облачка Алексея Навального: события, стрики и подбор фраз.

Модуль не зависит от pygame: чистая логика состояния в профиле
(``profile.data["navalniy_barks"]``) и банк фраз по ситуациям. Сцена Дня 3
задаёт события через ``record_battle_outcome`` / ``queue_bark``, а при подходе
игрока забирает подходящую реплику через ``pop_bark`` и рисует её тем же
``game.ui.speech_bubble``, что и облачка в бою.

Ситуации (ключи `NAVALNIY_BARK_LINES`):
* ``welcome_back`` — игрок запустил игру и снова пришёл в магазин;
* ``win`` / ``win_first`` / ``win_cheats`` / ``win_hard`` / ``win_streak`` —
  победы (включая читерские и серии);
* ``low_streak`` — 2+ побед подряд на «Прогулке»/«Мягкой окакъ» (подкол
  перейти на сложность повыше);
* ``loss_story`` — поражение на первой сложности, даже с читами;
* ``loss_cheats`` / ``loss_close`` / ``loss`` / ``empty_attempt`` /
  ``surrender`` / ``abuse`` / ``loss_streak`` — остальные исходы боя;
* ``purchase`` / ``expensive_purchase`` / ``all_bought`` / ``reroll`` /
  ``wardrobe`` / ``shop_close`` — действия в магазине;
* ``approach`` / ``idle`` / ``rich`` / ``broke`` / ``full_loadout`` —
  контекстные реплики при подходе и в лавке.
"""
from __future__ import annotations

import random

from game.core.config import DIFFICULTY_LABELS

STATE_KEY = "navalniy_barks"
MAX_PENDING = 12
MAX_RECENT_LINES = 12

# Первая и вторая сложности: на них подкалываем за слишком долгий стрик побед.
LOW_DIFFICULTIES = frozenset({"story", "easy"})
HIGH_DIFFICULTIES = frozenset({"hard", "nightmare"})

# Чем больше приоритет, тем раньше реплика выстрелит из очереди pending.
# Самые «событийные» реплики не теряются за общим «approach».
PRIORITY: dict[str, int] = {
    "loss_story": 100,
    "win_cheats": 98,
    "abuse": 96,
    "loss_cheats": 94,
    "welcome_back": 92,
    "win_first": 90,
    "low_streak": 88,
    "win_hard": 86,
    "win_streak": 84,
    "all_bought": 82,
    "expensive_purchase": 80,
    "loss_close": 78,
    "empty_attempt": 76,
    "surrender": 74,
    "loss_streak": 72,
    "loss": 70,
    "win": 68,
    "purchase": 60,
    "reroll": 58,
    "chess_loss": 57,
    "chess_win": 56,
    "wardrobe": 56,
    "shop_close": 54,
    "rich": 40,
    "broke": 38,
    "full_loadout": 36,
    "idle": 24,
    "approach": 20,
}

# Банк фраз: только живой русский текст, без разметки. {n} подставляется
# при форматировании (количество побед подряд на лёгкой сложности).
NAVALNIY_BARK_LINES: dict[str, tuple[str, ...]] = {
    "welcome_back": (
        "О, ты вернулся!",
        "Добро пожаловать снова!",
        "С возвращением!",
        "Ну здравствуй, брат. Снова за приключениями?",
        "Опять ты? Я уже думал, победил и ушёл на покой.",
        "Снова в подвале? Дверь-то помнишь, где?",
        "Алексей Навальный на связи. Что на этот раз сломаем?",
        "Вот и ты. Кофе остыл, витрина не разобрана.",
    ),
    "win": (
        "Как дела, чемпион?",
        "Здарова, победитель!",
        "Ну вот, а говорил, не получится!",
        "Сергей снова повержен. Я не удивлён, но приятно.",
        "Красиво вышло. Забирай монеты, не стесняйся.",
        "Победа! Можешь не притворяться скромным.",
        "Вот это результат. Надеюсь, без подсказок консоли?",
        "Гробовая тишина в подвале — значит, ты выиграл.",
        "Очередная победа. Сергей уже начал тебя узнавать.",
        "Славно поработал, брат. Монеты заслужены.",
    ),
    "win_first": (
        "О, первая победа! Запиши в дневник, завтра выгравируем на мраморе.",
        "Наконец-то! Я уже начал сомневаться в твоих руках.",
        "Первый раз — как первый раз. Дальше будет проще, обещаю.",
        "Вот ты и стал победителем. Дверь в лавку теперь твоя навсегда.",
        "Первая победа! Сергей, записывай в учебник: так не надо.",
    ),
    "win_cheats": (
        "Поздравляю с победой!... с читами...",
        "Осторожно, монет за это не дам. Я ВИДЕЛ консоль.",
        "Победил? Угу. А god mode выключать не забыл?",
        "Герой на бумаге, читер по жизни. Красиво, но не считается.",
        "Чит-коды — это не навык, брат. Но наглость впечатляет.",
        "Победа с читами — как шаурма без мяса: вроде еда, но обман.",
        "Тебе бы в музей курсоров, а не на арену. С читами-то легко.",
        "Я аплодирую... вежливо и крайне скептически.",
    ),
    "low_streak": (
        "О, {n} в ряд? Не думал выбрать уже сложность повыше?",
        "Уже {n} побед подряд на лёгкой... Сергей не обидится, если ты его пожалеешь?",
        "{n} в ряд — пора перестать жалеть босса, а?",
        "Стрик {n}, а всё ещё «Прогулка»? Похоже, тебе нравится лёгкая жизнь.",
        "{n} подряд на первой-второй сложности. «Честный 67» не кусается, честно.",
        "Опять лёгкая победа, {n} в ряд... Хоть бы раз потрогал сложность повыше!",
        "{n} в ряд и ни одного поражения? Подозрительно, брат. Попробуй хардкор.",
    ),
    "win_streak": (
        "Опять победа? У Сергея уже график по твоей вине.",
        "Стрик растёт, баланс растёт, а я всё торгую. Настоящая корпорация.",
        "Ты побеждаешь чаще, чем я успеваю пополнять витрину.",
        "Серия побед! Начни уже проигрывать, а то мне нечего тебе продавать.",
        "Ты в ударе, брат. Только не забудь монеты потратить у меня.",
    ),
    "win_hard": (
        "Вот это уже прилично. На хардкоре не каждый дотягивает до финала.",
        "Кошмар повержен?.. Ты либо очень хорошо играешь, либо очень упрямый. Уважаю.",
        "На такой сложности и без читов — респект. Монеты заслужены сполна.",
        "Сергей на высокой сложности проиграл честно. Редкое зрелище.",
        "За это можно не просто хвалиться, а требовать памятник.",
    ),
    "loss_story": (
        "Я это ВИДЕЛ. Тебе не отмыться после такого позора.",
        "Проиграл на «Прогулке»... Даже на прогулке умудрился упасть. Я это ВИДЕЛ.",
        "Первая сложность, а итог тот же. Ну и позор, брат.",
        "На «Прогулке» проиграть — это надо постараться. Я всё видел.",
        "Даже с читами не вывозишь на первой сложности? Запомню надолго.",
        "Сергей тебя там просто пожалел, а ты всё равно лёг. Позор.",
        "Я это ВИДЕЛ. И монет за позор не плачу, даже если читы были.",
    ),
    "loss_cheats": (
        "Проиграл, даже когда включил читы? Я это ВИДЕЛ. Вот это да...",
        "Читы не спасли. Ни монет, ни достоинства.",
        "С читами проиграть — новый уровень позора, брат.",
        "Год-мод включён, а ты всё равно на полу. Удивительно.",
        "Консоль открыл, а Сергей всё равно победил. Классика.",
    ),
    "loss": (
        "Опять в гости? Сергей тогда тоже был рад тебя видеть.",
        "Не вышло. Ничего, монеты за прогресс всё равно капают — гринди, брат.",
        "Снова смерть? Ну, хоть что-то в этом подвале стабильно.",
        "Пока не победил — значит, есть повод зайти ещё раз.",
        "Сергей снова на коне. А ты снова у меня в магазине.",
        "Смерть — не приговор, просто ещё одна попытка. Монеты не пропадают.",
        "Ты падаешь красиво. В этом есть свой стиль.",
        "Бой окончен, кошелёк чуть полнее. Продолжаем гриндить?",
    ),
    "loss_close": (
        "Ой, почти! Ещё чуть-чуть и Сергею пришлось бы туго.",
        "Почти всю полоску снёс и всё равно лёг? Обиднее всего, брат.",
        "Был в шаге от победы. Шаг, к сожалению, оказался последним.",
        "Так близко, что я уже достал пакетик под монеты... и убрал обратно.",
        "Сергей выжил на волоске. В следующий раз не тяни!",
    ),
    "loss_streak": (
        "Опять поражение? Это уже серия. Сергей ведёт счёт, я веду кассу.",
        "Несколько проигрышей подряд. Может, сменишь тактику?",
        "Ты проигрываешь стабильнее, чем я пополняю витрину. Почти.",
        "Серия поражений! Хоть бы раз для разнообразия победил, а?",
    ),
    "empty_attempt": (
        "Десяти процентов не снёс? За вход в бой даже монет не дам.",
        "Бой короче, чем я читаю ценник. Попробуй хоть царапнуть Сергея.",
        "Снёс меньше десятки — это не бой, это разминка перед боем.",
        "Ты даже Сергея не раздразнил. Попробуй не только Esc нажимать.",
        "Пустая попытка. Монеты за него не плачу, извини, брат.",
    ),
    "surrender": (
        "Сдался? Сергей даже не успел испугаться.",
        "Южный проём снова спас тебя... или просто спрятал от позора?",
        "Сдача — тоже стратегия. Не самая героическая, но стратегия.",
        "Ушёл через выход, не дожался? Я не осуждаю. Почти.",
        "Повторную сдачу не оплачиваю. Хоть честно до конца доходи.",
    ),
    "abuse": (
        "Анти-фарм сработал. Одинаковые короткие смерти — не гриндинг, а конвейер.",
        "Я вижу твои короткие смерти. Монеты за это не плачу, извини.",
        "Серия пустых попыток? Сергей тоже устал от повторений.",
        "Не обмани лавку, брат. Монеты добываются честным боем.",
    ),
    "purchase": (
        "Сделка состоялась. Монеты у меня, слава у тебя.",
        "Хороший выбор. Хуже, конечно, можно, но сегодня не надо.",
        "Купил? Не пожалеешь... я за свой товар всегда ручаюсь.",
        "О, ещё один клиент с приличным вкусом!",
        "Забирай, носить будет красиво. И не забывай про Сергея.",
        "Покупка за красные монеты — лучший подарок самому себе.",
    ),
    "expensive_purchase": (
        "Вот это размах! Похоже, ты всерьёз гриндил.",
        "Легендарка!.. Теперь у тебя нет оправданий, иди побеждать.",
        "Дорого? Победы бесплатные только в твоих мечтах.",
        "Такие вещи не просто покупают — ими гордятся. Не подведи.",
        "Солидные вложения. Жду от тебя солидных побед.",
    ),
    "all_bought": (
        "Ты выкупил весь каталог! Теперь я без работы.",
        "Всё скуплено до нитки. Осталось только применить это на практике.",
        "У тебя теперь всё, что я продавал. Вперёд к Сергею, брат.",
    ),
    "reroll": (
        "Свежая витрина, те же цены. Реролл — дело техники.",
        "Поменял товары? Деньги не вернутся, но надежда — да.",
        "Ещё немного монет в моём кармане. Красота.",
        "Не нашёл ничего по душе? Попробуй ещё раз, за свои деньги.",
        "Новые лица на витрине, старая цена. Проверяй!",
    ),
    "wardrobe": (
        "Гардероб у лестницы. Перетаскивай как хочешь, я не слежу... почти.",
        "Примеряешь? Главное — не запутаться, где рывок, где блинк.",
        "Снаряжение — дело вкуса. Победа — дело практики.",
        "Щёлкай слотами, перекладывай. Я пока посчитаю выручку.",
    ),
    "shop_close": (
        "Возвращайся, брат. Витрина никуда не денется.",
        "Удачи у лестницы. И не теряй монеты по дороге.",
        "Зайдёшь ещё — буду рад. Особенно с новыми монетами.",
        "Иди к Сергею, а я подожду. Монеты никуда не убегут.",
    ),
    "approach": (
        "Подходи, подходи, не кусаюсь. Пока что.",
        "Что, за товаром? Витрина на месте, цены на месте.",
        "У меня тут всё честно: способности, улучшения, подколы в комплекте.",
        "Не торопись, брат. Сергей никуда не денется, а я подожду.",
        "Слышал, ты опять ходил к Сергею? Вижу по пыли на ботинках.",
        "Подходи ближе, а то шептать придётся, а я не шепчу.",
        "Магазин открыт даже тогда, когда подвал на паузе.",
        "Эй, чемпион, не проходи мимо лавки!",
        "Загляни в гардероб, шкафчики у лестницы — пригодится.",
        "Красные монеты у тебя? Тогда ты мне очень нравишься.",
        "Ну что, димас, снова в бой или за улучшениями?",
    ),
    "idle": (
        "Ну что, долго будешь стоять и смотреть?",
        "Монеты сами себя не потратят.",
        "Сергей в другой комнате, я тут. Не бойся.",
        "Можешь нажать E, если рука не дрогнет.",
        "Стоишь — значит, думаешь. Редкое зрелище в этом подвале.",
        "Если что, я никуда не убегу. Торгую вечно.",
    ),
    "rich": (
        "О, у тебя прилично накопилось. Пора тратить, а не собирать пыль.",
        "С таким кошельком ты уже не просто димас, ты инвестор подвала.",
        "Монет столько, что Сергей мог бы открыть филиал.",
        "Гриндил, гриндил... и вот ходишь с мешком. Красиво.",
        "Богатый клиент! Для тебя у меня всегда лучший товар.",
    ),
    "broke": (
        "Монет не хватает? Иди к Сергею, он теперь тоже источник дохода.",
        "Пустой кошелёк — лучшая мотивация победить, брат.",
        "Ничего не купишь. Зато подскажу, где монеты: в бою, а не на диване.",
        "Денег нет, но вы держитесь. И побеждайте.",
        "Под копейку не торгую. Приходи после победы.",
    ),
    "full_loadout": (
        "Все пять слотов заполнены!.. Осталось только научиться играть.",
        "Экипировка полная. Теперь позор будет дорогим.",
        "Снаряжен как на парад. Сергей, готовься.",
        "Полный комплект! Я бы даже завидовал, если бы не продал всё это тебе.",
    ),
    "chess_win": (
        "Ты выиграл?! Не может быть. Я же НИКОГДА не проигрываю!",
        "Мат?.. Это была статистическая аномалия, монеты забирай.",
        "Ладно, бери монеты. В следующий раз я просто поставлю себе пат.",
        "14.88% винрейта не обманешь... видимо, сегодня играл не я, а мой двойник.",
        "Политик проиграл шахматисту. Так и запишем: монеты — твои.",
    ),
    "chess_loss": (
        "Вот видишь! Я НИКОГДА НЕ ПРОИГРЫВАЮ!",
        "Могло быть и хуже. Но за старание монеты всё равно получишь.",
        "Пат ставить умею, маты делать — тем более. Держи монетку.",
        "Шахматы — не твоя дисциплина, брат. Вот монеты за попытку.",
        "Я же предупреждал: бойся меня. Но монеты заплатил, я не жадный.",
    ),
}


def _safe_int(value, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError, OverflowError):
        return default


def sanitize_navalniy_barks(raw) -> dict:
    """Привести сохранённое состояние реплик к безопасному виду."""
    fresh = {
        "win_streak": 0,
        "loss_streak": 0,
        "low_diff_streak": 0,
        "total_battles": 0,
        "total_wins": 0,
        "total_losses": 0,
        "last_outcome": {},
        "pending": [],
        "recent_lines": [],
        "last_situation": "",
    }
    if not isinstance(raw, dict):
        return fresh
    for key in ("win_streak", "loss_streak", "low_diff_streak",
                "total_battles", "total_wins", "total_losses"):
        fresh[key] = max(0, _safe_int(raw.get(key), 0))
    outcome = raw.get("last_outcome")
    if isinstance(outcome, dict):
        clean: dict = {}
        for k in ("win", "cheats_used", "surrendered", "abuse_detected",
                  "empty_attempt", "story_mode"):
            if k in outcome:
                clean[k] = bool(outcome[k])
        for k in ("pct_dealt", "battle_time"):
            if k not in outcome:
                continue
            try:
                v = float(outcome[k])
                if v == v and abs(v) != float("inf"):
                    clean[k] = v
            except (TypeError, ValueError, OverflowError):
                pass
        if isinstance(outcome.get("difficulty"), str):
            clean["difficulty"] = outcome["difficulty"]
        fresh["last_outcome"] = clean
    if isinstance(raw.get("pending"), list):
        fresh["pending"] = [str(s) for s in raw["pending"]
                            if isinstance(s, str) and s in NAVALNIY_BARK_LINES][-MAX_PENDING:]
    if isinstance(raw.get("recent_lines"), list):
        fresh["recent_lines"] = [str(s) for s in raw["recent_lines"]
                                 if isinstance(s, str)][-MAX_RECENT_LINES:]
    if isinstance(raw.get("last_situation"), str):
        fresh["last_situation"] = raw["last_situation"]
    return fresh


def navalniy_barks_state(profile) -> dict:
    """Живое состояние реплик в профиле (создаётся при первом обращении)."""
    data = getattr(profile, "data", None)
    if not isinstance(data, dict):
        return sanitize_navalniy_barks(None)
    state = data.get(STATE_KEY)
    if not isinstance(state, dict) or set(state) != set(sanitize_navalniy_barks(None)):
        state = sanitize_navalniy_barks(state if isinstance(state, dict) else None)
        data[STATE_KEY] = state
    return state


def _save(profile, save: bool = True) -> None:
    if save and profile is not None and hasattr(profile, "save"):
        try:
            profile.save()
        except Exception:
            pass


def is_returning_player(profile) -> bool:
    """Приветствие «ты вернулся» — только если за профилем уже есть история."""
    data = getattr(profile, "data", None)
    if not isinstance(data, dict):
        return False
    stats = data.get("stats") or {}
    if any(_safe_int(stats.get(k), 0) > 0
           for k in ("battles_started", "deaths", "wins_anya", "wins_famsul")):
        return True
    coins = data.get("coins") or {}
    if _safe_int(coins.get("total_earned"), 0) > 0:
        return True
    story = data.get("story") or {}
    if isinstance(story, dict) and (_safe_int(story.get("day"), 1) > 1 or story.get("completed")):
        return True
    state = data.get(STATE_KEY) or {}
    return _safe_int(state.get("total_battles"), 0) > 0


def _enqueue(state: dict, situations) -> None:
    pending = state.setdefault("pending", [])
    for s in situations:
        if s in NAVALNIY_BARK_LINES and s not in pending:
            pending.append(s)
    state["pending"] = pending[-MAX_PENDING:]


def queue_bark(profile, situation: str) -> None:
    """Поставить событие в очередь реплик Навального."""
    if situation not in NAVALNIY_BARK_LINES:
        return
    state = navalniy_barks_state(profile)
    _enqueue(state, (situation,))
    _save(profile)


def record_battle_outcome(
    profile,
    *,
    win: bool,
    cheats_used: bool,
    difficulty: str,
    surrendered: bool = False,
    pct_dealt: float = 100.0,
    battle_time: float = 0.0,
    abuse_detected: bool = False,
    empty_attempt: bool = False,
    story_mode: bool = False,
) -> list[str]:
    """Записать итог боя и подготовить подходящие реплики для следующей встречи.

    Возвращает список ситуаций, добавленных в очередь. Вызывается один раз за
    завершённый не-сюжетный бой (из ``award_battle_coin_reward``).
    """
    if story_mode:
        return []
    state = navalniy_barks_state(profile)
    diff = str(difficulty or "normal")
    pct = max(0.0, min(100.0, float(pct_dealt)))
    state["total_battles"] = _safe_int(state.get("total_battles")) + 1
    state["last_outcome"] = {
        "win": bool(win),
        "cheats_used": bool(cheats_used),
        "surrendered": bool(surrendered),
        "abuse_detected": bool(abuse_detected),
        "empty_attempt": bool(empty_attempt),
        "difficulty": diff,
        "pct_dealt": pct,
        "battle_time": max(0.0, float(battle_time)),
    }
    situations: list[str] = []
    if win:
        state["win_streak"] = _safe_int(state.get("win_streak")) + 1
        state["loss_streak"] = 0
        state["total_wins"] = _safe_int(state.get("total_wins")) + 1
        if diff in LOW_DIFFICULTIES and not cheats_used:
            state["low_diff_streak"] = _safe_int(state.get("low_diff_streak")) + 1
        else:
            state["low_diff_streak"] = 0
        if cheats_used:
            situations.append("win_cheats")
        else:
            if state["total_wins"] == 1:
                situations.append("win_first")
            if state["low_diff_streak"] >= 2:
                situations.append("low_streak")
            if diff in HIGH_DIFFICULTIES:
                situations.append("win_hard")
            if state["win_streak"] >= 3:
                situations.append("win_streak")
            situations.append("win")
    else:
        state["loss_streak"] = _safe_int(state.get("loss_streak")) + 1
        state["win_streak"] = 0
        state["low_diff_streak"] = 0
        state["total_losses"] = _safe_int(state.get("total_losses")) + 1
        # Поражение на ПЕРВОЙ сложности — позор даже с читами (приоритет выше).
        if diff == "story":
            situations.append("loss_story")
        elif abuse_detected:
            situations.append("abuse")
        elif surrendered:
            situations.append("surrender")
        elif empty_attempt:
            situations.append("empty_attempt")
        elif cheats_used:
            situations.append("loss_cheats")
        elif pct >= 85.0:
            situations.append("loss_close")
        else:
            situations.append("loss")
        if state["loss_streak"] >= 3:
            situations.append("loss_streak")
    _enqueue(state, situations)
    _save(profile)
    return situations


def bark_text(situation: str, state: dict | None = None,
              difficulty: str = "", rng: random.Random | None = None) -> str:
    """Выбрать одну фразу по ситуации, подставив числа и исключив повторы."""
    pool = NAVALNIY_BARK_LINES.get(situation)
    if not pool:
        return ""
    st = state or {}
    recent = set(st.get("recent_lines") or ())
    candidates = [line for line in pool if line not in recent] or list(pool)
    line = (rng or random).choice(candidates)
    n = max(2, _safe_int(st.get("low_diff_streak"), 2))
    wins = max(1, _safe_int(st.get("win_streak"), 1))
    losses = max(1, _safe_int(st.get("loss_streak"), 1))
    label = DIFFICULTY_LABELS.get(difficulty, difficulty)
    return line.format(n=n, wins=wins, losses=losses, difficulty=label)


def pop_bark(profile, *, allowed: set[str] | frozenset[str] | None = None,
             rng: random.Random | None = None) -> tuple[str, str] | None:
    """Достать самую приоритетную отложенную реплику и вернуть (ситуация, текст)."""
    state = navalniy_barks_state(profile)
    pending = state.get("pending") or []
    if not pending:
        return None
    choices = [s for s in pending if allowed is None or s in allowed]
    if not choices:
        return None
    # Стабильная сортировка: при равном приоритете раньше уходит более свежая.
    situation = max(choices, key=lambda s: PRIORITY.get(s, 10))
    pending.remove(situation)
    state["pending"] = pending
    state["last_situation"] = situation
    text = bark_text(situation, state,
                     difficulty=str((state.get("last_outcome") or {}).get("difficulty", "")),
                     rng=rng)
    recent = state.setdefault("recent_lines", [])
    recent.append(text)
    state["recent_lines"] = recent[-MAX_RECENT_LINES:]
    _save(profile)
    return situation, text
