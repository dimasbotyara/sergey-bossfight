# -*- coding: utf-8 -*-
"""Консольные команды зачёта прохождения дней сюжета: passday и passall."""
from __future__ import annotations

from game.ui.console_docs import COMMANDS_DOC


def test_passday_and_passall_are_documented():
    for cmd in ("passday", "passall"):
        assert cmd in COMMANDS_DOC


def test_passday_credits_story_day_and_saves(app):
    c = app.console
    assert app.profile.data.get("story", {}).get("completed") == []

    c.execute("passday 2")
    story = app.profile.data["story"]
    assert 2 in story["completed"]
    assert story["day"] >= 3
    assert any("День 2" in line and "зачтён" in line for line in c.lines)

    # Повторный зачёт — сообщение, что день уже зачтён, профиль не дублируется:
    c.execute("passday 2")
    assert story["completed"].count(2) == 1
    assert any("уже зачтён" in line for line in c.lines)


def test_passday_russian_aliases(app):
    c = app.console
    c.execute("пройти_день 1")
    assert 1 in app.profile.data["story"]["completed"]

    c.execute("зачёт 3")
    assert 3 in app.profile.data["story"]["completed"]

    c.execute("деньпройден 2")
    assert 2 in app.profile.data["story"]["completed"]


def test_passday_validates_day(app):
    c = app.console
    c.execute("passday")
    assert any("Синтаксис" in line for line in list(c.lines)[-3:])

    c.execute("passday 4")
    assert any("Недопустимый день" in line for line in list(c.lines)[-3:])

    c.execute("passday нет")
    assert any("ждёт номер дня" in line for line in list(c.lines)[-3:])
    assert app.profile.data.get("story", {}).get("completed", []) == []


def test_passall_credits_all_three_days(app):
    c = app.console
    c.execute("passall")
    completed = app.profile.data["story"]["completed"]
    assert completed == [1, 2, 3]
    assert any("Зачтены дни сюжета" in line for line in c.lines)

    # Повторный зачёт всех дней — ничего не меняется:
    c.execute("passall")
    assert app.profile.data["story"]["completed"] == [1, 2, 3]
    assert any("уже зачтены" in line for line in c.lines)

    c.execute("пройти_все")
    assert app.profile.data["story"]["completed"] == [1, 2, 3]


def test_passall_rejects_arguments(app):
    c = app.console
    c.execute("passall 1")
    assert any("Синтаксис" in line for line in list(c.lines)[-3:])
    assert app.profile.data.get("story", {}).get("completed", []) == []


def test_passday_help_and_unlocks_next_day(app):
    c = app.console
    c.execute("help passday")
    out = "\n".join(c.lines)
    assert "passday" in out and "Алиасы" in out

    c.execute("help passall")
    out = "\n".join(c.lines)
    assert "passall" in out and "Алиасы" in out

    # После зачёта Дня 1 Day 2 становится доступным в профиле:
    c.execute("passday 1")
    assert app.is_story_day_completed(1)
    assert not app.is_story_day_completed(2)
    c.execute("passday 2")
    assert app.is_story_day_completed(2)


def test_passday_saves_to_disk(app):
    c = app.console
    c.execute("passday 3")
    from pathlib import Path
    profile_path = Path(app.data_dir) / "profile.json"
    assert profile_path.exists()
    import json
    data = json.loads(profile_path.read_text(encoding="utf-8"))
    assert 3 in data["story"]["completed"]
