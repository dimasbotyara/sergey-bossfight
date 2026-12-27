# -*- coding: utf-8 -*-
"""Сюжет дня 1 «Дача димаса ботяры» — реплики и цели.

Формат реплики:
    dict(who=..., text="...", mood="...", emotes=[...], think=True/False)

* `think=True` — имя говорящего в окне диалога подписывается «(думает)».
* В тексте можно вставлять эмоции прямо в строку маркером `[emote:ИМЯ]` —
  они рисуются картинками в самом чате, как эмодзи.
"""
from __future__ import annotations

from game.core.config import SPEAKER_PLAYER, SPEAKER_SERGEY, SPEAKER_SAINT

# ---------------------------------------------------------------------------
# 1. Сергей приходит с Аней и Фам Суль
# ---------------------------------------------------------------------------
SERGEY_ARRIVAL = [
    dict(who=SPEAKER_SERGEY, text="Эй, привет, димас ботяра.", mood="smug"),
    dict(who=SPEAKER_PLAYER, text="дарова, Серег... не ожидал тебя увидеть [emote:SOshocked]", mood="serious"),
    dict(who=SPEAKER_PLAYER, text="что ты тут вообще делаешь? как ты меня нашёл блин? [emote:smilingwithsweat]", mood="serious"),
    dict(who=SPEAKER_SERGEY, text="Не против, если я тут поживу у тебя с моими девушками?", mood="smug"),
    dict(who=SPEAKER_SERGEY, text="Ну, где-то примерно несколько лет, мы довольно шумная компания, и днём... ну и ночью тоже [emote:hot]", mood="crazy"),
    dict(who=SPEAKER_SERGEY, text="... цены на жильё ты вообще видел!? я и на день аренду не потяну, реально, если тут не поселимся то нигде вообще [emote:cry]", mood="nervous"),
    dict(who=SPEAKER_SERGEY, text="на работу я тоже не хочу", mood="nervous"),
    dict(who=SPEAKER_PLAYER, think=True,
         text="(так, нужно срочно придумать какую-нибудь хуйню, что у меня нет места или что-то типа того [emote:very-scared]... несколько лет!?...",
         mood="scared"),
    dict(who=SPEAKER_PLAYER, think=True,
         text="он это серьезно вообще!? это какой-то рейджбейт или что!? [emote:pissedoff])",
         mood="angry"),
    dict(who=SPEAKER_PLAYER, text="ну, даже не знаю. кроватей может не хва...", mood="serious"),
    dict(who=SPEAKER_SERGEY, text="не волнуйся, мы на одной [emote:wink3]", mood="smug"),
    dict(who=SPEAKER_SERGEY, text="даже если кроватей не хватит, у тебя всё ещё есть подвал, ты можешь пожить там", mood="smug"),
    dict(who=SPEAKER_PLAYER, think=True,
         text="(на ОДНОЙ кровати!? аа, и мне ещё В ПОДВАЛЕ жить!?- да я туда лет 5 не спускался! это вообще НИКАК не улучшает ситуацию, да и кровать у меня всего одна, она и меня еле выдерживает [emote:headache]",
         mood="angry"),
    dict(who=SPEAKER_PLAYER, think=True, text="ДУМАЙ-ДУМАЙ...!!)", mood="angry"),
    dict(who=SPEAKER_PLAYER, think=True,
         text="надо спиздануть ПОЛНУЮ хуйню, срочно-срочно! [emote:veryscared]", mood="scared"),
    dict(who=SPEAKER_PLAYER, text="не, Серег, не могу, реально.", mood="serious"),
    dict(who=SPEAKER_SERGEY, text="почему??", mood="nervous"),
    dict(who=SPEAKER_PLAYER,
         text="потому что я не ебаный хостел для безработных долбаёбов и не бордель на халяву. Так что валите-ка отсюда все трое нахуй [emote:VERYangry]",
         mood="angry"),
    dict(who=SPEAKER_SERGEY,
         text="о, так значит, я тебе по-братски пришёл, а ты меня сразу нахуй послал? ну, это было понятно по первому твоему ответу [emote:veryangryswearing]",
         mood="angry"),
    dict(who=SPEAKER_SERGEY,
         text="жильё пиздец дорогое, а работа для лохов за 30, я точно вижу что место у тебя есть, а две девочки - это вообще бонус, они тебе и первый раз организуют, и ещё и пыль протирать будут, если попросишь. Когда ещё будет такой шанс?",
         mood="angry"),
    dict(who=SPEAKER_SERGEY,
         text="так что или ты берешь себя в руки и говоришь, что мы можем чувствовать себя как дома, либо я тебе прямо сейчас такую ДВИЖУХУ устрою, что соседи подумают, что у тебя теракт начался [emote:pissedoff]",
         mood="angry"),
    dict(who=SPEAKER_PLAYER, text="...", mood="serious",
         is_choice_prompt=True, choices=["давай попиздимся!", "пошли выскочим!"]),
]

# ---------------------------------------------------------------------------
# 2. Победа над слабым Сергеем
# ---------------------------------------------------------------------------
SERGEY_DEFEAT = [
    dict(who=SPEAKER_SERGEY,
         text="вот и живи в своей ебаной дыре, конченный инцел! потрогай женщину хотя бы раз в реальной жизни! [emote:headache]",
         mood="defeat"),
    dict(who=SPEAKER_PLAYER,
         text="давай, пошёл отсюда, отпизжен как ребёнок [emote:laughing]",
         mood="smug"),
]

# ---------------------------------------------------------------------------
# 3. Лес: Святой Тун Тун Тун Сахур
# ---------------------------------------------------------------------------
SAINT_DIALOGUE = [
    dict(who=SPEAKER_SERGEY, text="Здравствуйте...", mood="nervous"),
    dict(who=SPEAKER_SERGEY, text="Это вы, Бог Тройной Т? [emote:shocked]", mood="nervous"),
    dict(who=SPEAKER_SAINT, text="Да! Это я! [emote:em_outline_shadow_83]", mood="smug"),
    dict(who=SPEAKER_SAINT, text="Вы, ребята, выглядите очень расстроенными! Что-то случилось?", mood="smug"),
    dict(who=SPEAKER_SERGEY, think=True, text="(пизда ублюдку!)", mood="angry"),
    dict(who=SPEAKER_SERGEY, text="да, случилось ужасное! [emote:cry]", mood="nervous"),
    dict(who=SPEAKER_SERGEY,
         text="друг выгнал нас из собственного дома! Нам нужна Ваша помощь, Святой Тройной Т! [emote:headache]",
         mood="nervous"),
    dict(who=SPEAKER_SAINT,
         text="Конечно, я наделю вас силой! Надеюсь, вы не будете использовать не по назначению! [emote:em_outline_shadow_83]",
         mood="smug"),
    dict(who=SPEAKER_SAINT, text="Вы всегда можете вернуться ко мне, чтобы я забрал у вас силу обратно, но...", mood="smug"),
    dict(who=SPEAKER_SERGEY, think=True, text="(да давай же уже быстрее! [emote:tireed]", mood="angry"),
    dict(who=SPEAKER_SAINT, text="ладно, наверное я вас утомил, давайте приступим к усилению!", mood="smug"),
    dict(who=SPEAKER_SERGEY, text="ага [emote:judging]", mood="angry"),
]

# ---------------------------------------------------------------------------
# Цели дня 1 — без спойлеров
# ---------------------------------------------------------------------------
DAY1_GOALS = [
    ("Взять инструменты", "Сходи в сарай: подойди к двери и нажми E."),
    ("Вскопать грядки", "Правая часть участка, за ареной."),
    ("Полить растения", "Одно ведро воды хватает на 2 грядки. Нужно ходить к тазику дважды."),
    ("Встать на арену", "Центр круглой арены. Руки должны быть пусты."),
]
