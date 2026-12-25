# -*- coding: utf-8 -*-
"""Сюжет дня 1 «Дача димаса ботяры» — реплики и цели.

Персонажи:
  SPEAKER_SERGEY      — Сергей (слабая форма)
  SPEAKER_PLAYER      — димас ботяра
  SPEAKER_ANYA        — Аня
  SPEAKER_FAMSUL      — Фам Суль
  SPEAKER_SAINT       — Святой Тун Тун Тун Сахур
"""
from __future__ import annotations

from game.core.config import SPEAKER_ANYA, SPEAKER_FAMSUL, SPEAKER_PLAYER, SPEAKER_SERGEY

SPEAKER_SAINT = "Святой Тун Тун Тун Сахур"

# ---------------------------------------------------------------------------
# 1. Сергей приходит с двумя девушками (после того как димас вошёл в арену)
# ---------------------------------------------------------------------------
SERGEY_ARRIVAL = [
    dict(who=SPEAKER_SERGEY, text="Эй, привет, димас ботяра.", mood="smug", emotes=["wink"]),
    dict(who=SPEAKER_PLAYER, text="дарова, Серег... не ожидал тебя увидеть", mood="serious", emotes=["SOshocked"]),
    dict(who=SPEAKER_PLAYER, text="что ты тут вообще делаешь? как ты меня нашёл блин?", mood="serious", emotes=["smilingwithsweat"]),
    dict(who=SPEAKER_SERGEY, text="Не против, если я тут поживу у тебя с моими девушками?", mood="smug", emotes=["smileupsidedown"]),
    dict(who=SPEAKER_SERGEY, text="Ну, где-то примерно несколько лет, мы довольно шумная компания, и днём... ну и ночью тоже", mood="crazy", emotes=["hot"]),
    dict(who=SPEAKER_SERGEY, text="... цены на жильё ты вообще видел!? я и на день аренду не потяну, реально, если тут не поселимся то нигде вообще", mood="nervous", emotes=["cry"]),
    dict(who=SPEAKER_SERGEY, text="на работу я тоже не хочу", mood="nervous", emotes=["cry"]),
    dict(who=SPEAKER_PLAYER, text="(так, нужно срочно придумать какую-нибудь хуйню, что у меня нет места или что-то типа того", mood="scared", emotes=["VERYscared"]),
    dict(who=SPEAKER_PLAYER, text="... несколько лет!?...", mood="scared", emotes=["VERYscared"]),
    dict(who=SPEAKER_PLAYER, text="он это серьезно вообще!? это какой-то рейджбейт или что!?", mood="angry", emotes=["pissedoff"]),
    dict(who=SPEAKER_PLAYER, text="ну, даже не знаю. кроватей может не хва...", mood="serious", emotes=["smileupsidedown"]),
    dict(who=SPEAKER_SERGEY, text="не волнуйся, мы на одной", mood="smug", emotes=["wink3"]),
    dict(who=SPEAKER_SERGEY, text="даже если кроватей не хватит, у тебя всё ещё есть подвал, ты можешь пожить там", mood="smug", emotes=["wink"]),
    dict(who=SPEAKER_PLAYER, text="(на ОДНОЙ кровати!? аа, и мне ещё В ПОДВАЛЕ жить!?- да я туда лет 5 не спускался! это вообще НИКАК не улучшает ситуацию, да и кровать у меня всего одна, она и меня еле выдерживает", mood="angry", emotes=["headache"]),
    dict(who=SPEAKER_PLAYER, text="ДУМАЙ-ДУМАЙ...!!)", mood="angry", emotes=["headache"]),
    dict(who=SPEAKER_PLAYER, text="надо спиздануть ПОЛНУЮ хуйню, срочно-срочно!", mood="scared", emotes=["veryscared"]),
    dict(who=SPEAKER_PLAYER, text="не, Серег, не могу, реально.", mood="serious", emotes=["judging"]),
    dict(who=SPEAKER_SERGEY, text="почему??", mood="nervous", emotes=["shocked"]),
    dict(who=SPEAKER_PLAYER, text="потому что я не ебаный хостел для безработных долбаёбов и не бордель на халяву. Так что валите-ка отсюда все трое нахуй", mood="angry", emotes=["VERYangry"]),
    dict(who=SPEAKER_SERGEY, text="о, так значит, я тебе по-братски пришёл, а ты меня сразу нахуй послал? ну, это было понятно по первому твоему ответу", mood="angry", emotes=["veryangryswearing"]),
    dict(who=SPEAKER_SERGEY, text="жильё пиздец дорогое, а работа для лохов за 30, я точно вижу что место у тебя есть, а две девочки - это вообще бонус, они тебе и первый раз организуют, и ещё и пыль протирать будут, если попросишь. Когда ещё будет такой шанс?", mood="angry", emotes=["pissedoff"]),
    dict(who=SPEAKER_SERGEY, text="так что или ты берешь себя в руки и говоришь, что мы можем чувствовать себя как дома, либо я тебе прямо сейчас такую ДВИЖУХУ устрою, что соседи подумают, что у тебя теракт начался", mood="angry", emotes=["pissedoff"]),
    dict(who=SPEAKER_PLAYER, text="...", mood="serious", emotes=["judging"],
         is_choice_prompt=True, choices=["давай попиздимся!", "пошли выскочим!"]),
]

# ---------------------------------------------------------------------------
# 2. Победа над слабым Сергеем
# ---------------------------------------------------------------------------
SERGEY_DEFEAT = [
    dict(who=SPEAKER_SERGEY, text="вот и живи в своей ебаной дыре, конченный инцел! потрогай женщину хотя бы раз в реальной жизни!", mood="defeat", emotes=["headache"]),
    dict(who=SPEAKER_PLAYER, text="давай, пошёл отсюда, отпизжен как ребёнок", mood="smug", emotes=["laughing"]),
]

# ---------------------------------------------------------------------------
# 3. Лес: Святой Тун Тун Тун Сахур
# ---------------------------------------------------------------------------
SAINT_DIALOGUE = [
    dict(who=SPEAKER_SERGEY, text="Здравствуйте...", mood="nervous", emotes=["shocked"]),
    dict(who=SPEAKER_SERGEY, text="Это вы, Бог Тройной Т?", mood="nervous", emotes=["shocked"]),
    dict(who=SPEAKER_SAINT, text="Да! Это я!", mood="smug", emotes=["em_outline_shadow_83"]),
    dict(who=SPEAKER_SAINT, text="Вы, ребята, выглядите очень расстроенными! Что-то случилось?", mood="smug", emotes=["em_outline_shadow_83"]),
    dict(who=SPEAKER_SERGEY, text="(пизда ублюдку!)", mood="angry", emotes=["pissedoff"]),
    dict(who=SPEAKER_SERGEY, text="да, случилось ужасное!", mood="nervous", emotes=["cry"]),
    dict(who=SPEAKER_SERGEY, text="друг выгнал нас из собственного дома! Нам нужна Ваша помощь, Святой Тройной Т!", mood="nervous", emotes=["headache"]),
    dict(who=SPEAKER_SAINT, text="Конечно, я наделю вас силой! Надеюсь, вы не будете использовать не по назначению!", mood="smug", emotes=["em_outline_shadow_83"]),
    dict(who=SPEAKER_SAINT, text="Вы всегда можете вернуться ко мне, чтобы я забрал у вас силу обратно, но...", mood="smug", emotes=["em_outline_shadow_83"]),
    dict(who=SPEAKER_SERGEY, text="(да давай же уже быстрее!", mood="angry", emotes=["tireed"]),
    dict(who=SPEAKER_SAINT, text="ладно, наверное я вас утомил, давайте приступим к усилению!", mood="smug", emotes=["em_outline_shadow_83"]),
    dict(who=SPEAKER_SERGEY, text="ага", mood="angry", emotes=["judging"]),
]

# ---------------------------------------------------------------------------
# Цели дня 1
# ---------------------------------------------------------------------------
DAY1_GOALS = [
    ("Взять инструменты в сарае", "Зайди в сарай слева от дома. Смена инструмента — Enter."),
    ("Вскопать грядки", "Правая часть участка, за ареной. Нужна лопата или мотыга."),
    ("Набрать воды в тазик", "Тазик с водой стоит рядом с сараем."),
    ("Войти в арену", "Встань на арену — Сергей уже идёт."),
]
