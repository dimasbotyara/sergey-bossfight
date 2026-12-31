# -*- coding: utf-8 -*-
"""Тексты Дня 3 «Подвал больницы».

Цели дня (панель «ЗАДАНИЯ»). Диалоги в самой локации лежат прямо в карте
(`assets/maps/Локация_Дня_3.json`, триггеры) — это повторные разговоры у лавки
после первой встречи. Первая встреча (катсцена при первом входе в магазин)
живёт здесь, в `DAY3_FIRST_MEETING`: Алексей Навальный сам подходит к димасу
у входа, здоровается и говорит «Проходи!» — дальше димас идёт за ним
автопилотом вглубь магазина к лавке, и основной разговор (со второго
выбора в конце — «Посмотреть ассортимент» / «Не сейчас») идёт уже там,
а не на пороге.
Финального диалога у лестницы больше нет: димас просто поднимается по ней
наверх, экран гаснет и день засчитывается (см. `StoryDay3Scene._start_stairs_climb`).
"""
from __future__ import annotations

from game.core.config import SPEAKER_NAVALNIY, SPEAKER_PLAYER

# --- Цели дня: (заголовок, описание) в порядке прохождения -------------------
DAY3_GOALS: tuple[tuple[str, str], ...] = (
    ("Выйди из подвала", "Дойди до лестницы в конце подвала."),
    ("Загляни в магазин", "Алексей Навальный продаёт способности и улучшения за красные монеты. Шкафчики у лестницы — гардероб."),
    ("Выйди из подвала", "Выход — у лестницы после разговора с Навальным."),
)

# --- Первая встреча с Алексеем Навальным в магазине --------------------------
# Подписи финального выбора: по этим строкам сцена решает, открывать ли
# витрину после реплики «Так что, посмотришь, может, ассортимент?» (см.
# `StoryDay3Scene._on_first_meeting_dialogue`).
SHOP_OPEN_CHOICE = "Посмотреть ассортимент"
SHOP_DECLINE_CHOICE = "Не сейчас"

# Сценарий катсцены первого входа в магазин. Первые две реплики — приветствие
# у входа: после «Проходи!» сцена ведёт димаса автопилотом за Навальным
# к лавке (см. `_on_meeting_intro_done` в day3.py) и продолжает сценарий
# уже в глубине магазина. Формат реплики — как в Дне 1
# (`game/data/story_day1.py`): who/text/mood/emotes, think=True подписывает
# говорящего «(думает)». Настроения Навального чередуют все три фото из
# `assets/navalniy/` (soft/cheer/smug → худи, serious/angry → за решёткой,
# default → клетчатая рубашка; см. NAVALNIY_MOOD_ASSET в dialogue_system.py).
#
# Первый выбор («Твоё лицо кажется знакомым» / «Я не знаю тебя») — с ветками
# choice_branches: выбранная реплика димаса вставляется сразу после вопроса,
# а дальше диалог идёт общей веткой при любом ответе. Финальный выбор —
# терминальный: контроллер завершает диалог с choice_index/choice_text, и
# сцена по нему открывает магазин или отпускает игрока без покупок.
DAY3_FIRST_MEETING: list[dict] = [
    dict(who=SPEAKER_NAVALNIY, mood="soft", emotes=["smileupsidedown", "wink"],
         text="О, явился! Привет! Не зря я тебя тащил через эти катакомбы, ты ведь реально очнулся."),
    dict(who=SPEAKER_NAVALNIY, mood="cheer", emotes=["yay", "wink3"],
         text="Проходи!"),
    dict(who=SPEAKER_PLAYER, mood="scared", think=True, emotes=["SOshocked", "shocked"],
         text="(бля, кто этот мужик... и почему он говорит так, будто мы знакомы...)"),
    dict(who=SPEAKER_NAVALNIY, mood="default", emotes=["suspicious"],
         text="Наверное, спросишь, почему же я тебя отвёл в далёкую заброшенную больницу, а не оставил тут?"),
    dict(who=SPEAKER_NAVALNIY, mood="serious", emotes=["judging"],
         text="Ну, во-первых, ты истекал кровью — ты бы мне всё тут заляпал."),
    dict(who=SPEAKER_NAVALNIY, mood="soft", emotes=["nerd", "smilingwithsweat"],
         text="Во-вторых, когда ты спишь, организму легче себя восстанавливать, потому что ты не двигаешься, поэтому я следовал логике, что если заставлю тебя идти по длинной дороге, то есть шанс, что ты упадёшь в обморок и поспишь ещё некоторое время."),
    dict(who=SPEAKER_PLAYER, mood="serious", emotes=["suspicious"],
         text="Так кто ты такой?"),
    dict(who=SPEAKER_PLAYER, mood="serious", emotes=["SOshocked"],
         text="Погоди-ка...",
         is_choice_prompt=True,
         choices=["Твоё лицо кажется знакомым", "Я не знаю тебя"],
         choice_branches=[
             [dict(who=SPEAKER_PLAYER, mood="serious", emotes=["suspicious"],
                   text="Твоё лицо кажется знакомым...")],
             [dict(who=SPEAKER_PLAYER, mood="scared", emotes=["shocked"],
                   text="Я не знаю тебя.")],
         ]),
    dict(who=SPEAKER_NAVALNIY, mood="default", emotes=["laughing", "wink3"],
         text="Ну, это сложно не знать меня! Мы точно встречались, но не напрямую."),
    dict(who=SPEAKER_PLAYER, mood="shocked", emotes=["SOshocked", "wtf-headblow"],
         text="ПОГОДИ ПОГОДИ, это ты, у которого порвался тромб, ну или отравили... ну, я так и не разобрался..."),
    dict(who=SPEAKER_NAVALNIY, mood="serious", emotes=["smilingwithsweat"],
         text="Ну, я хоть и живу под землёй, вполне живой, как видишь."),
    dict(who=SPEAKER_NAVALNIY, mood="default", emotes=["pissedoff"],
         text="У меня из-за этого Сергея все стены тут дрожат. Я могу помочь избавиться от него с твоего участка."),
    dict(who=SPEAKER_NAVALNIY, mood="soft", emotes=["yay", "smileupsidedown"],
         text="Я могу тебе давать деньги за минуты тишины, пока он будет в отключке, но и даже если он тебя вырубит, то платить тоже буду за попытку."),
    dict(who=SPEAKER_NAVALNIY, mood="default", emotes=["greedy", "laughing"],
         text="А то знаешь, уже как несколько лет ко мне никто не приходит из клиентов. А так хоть кто-нибудь будет приходить, хоть за мой счёт, правда! Знаешь, как ролевая игра, где я даю тебе свои деньги, ты выбираешь, куда их тратить, и за покупки я забираю деньги обратно себе!"),
    dict(who=SPEAKER_PLAYER, mood="smug", emotes=["showingtongue", "wink"],
         text="О, типа кэшбек?"),
    dict(who=SPEAKER_NAVALNIY, mood="soft", emotes=["smileupsidedown"],
         text="Ну да."),
    dict(who=SPEAKER_NAVALNIY, mood="default", emotes=["wink", "yay"],
         text="Так что, посмотришь, может, ассортимент?"),
    dict(who=SPEAKER_PLAYER, mood="serious", emotes=["suspicious"],
         text="...",
         is_choice_prompt=True,
         choices=[SHOP_OPEN_CHOICE, SHOP_DECLINE_CHOICE]),
]

# Короткое имя для импортов рядом с остальными сценариями дней (DAY1/D2-стиль).
FIRST_MEETING_DIALOGUE = DAY3_FIRST_MEETING

# --- Одноразовый диалог про шахматы ------------------------------------------
# Показывается ровно один раз за всю игру при выборе «Шахматы» в меню
# Навального (см. `StoryDay3Scene._maybe_chess_intro`): флаг
# `chess_intro_seen` живёт в профиле, поэтому после первого просмотра диалог
# автоматически пропускается при каждом следующем выборе — сразу партия.
DAY3_CHESS_INTRO: list[dict] = [
    dict(who=SPEAKER_NAVALNIY, mood="cheer", emotes=["rizz", "wink3"],
         text="О, шахматы? Я играю очень сильно, я ведь политик."),
    dict(who=SPEAKER_NAVALNIY, mood="angry", emotes=["pissedoff", "evil"],
         text="Я играю против себя, мой винрейт в этой игре составляет 14.88%, "
              "и остальное время я ставлю себе пат, но НИКОГДА НЕ ПРОИГРЫВАЮ, "
              "слышишь? Бойся меня!"),
]
