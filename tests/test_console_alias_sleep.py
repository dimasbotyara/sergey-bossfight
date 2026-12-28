# -*- coding: utf-8 -*-
"""Регрессии команд `alias`/`unalias`/`print`/`sleep` внутриигровой консоли.

Покрывает баги, найденные при аудите:
- у этих 4 команд не было справок в COMMANDS_DOC (`help alias` и т.д. отвечали «Нет справки»);
- самовызов мульти-алиаса (`alias x "x; print 1"`) закручивал бесконечный цикл в очереди
  команд и вешал игру — глубина рекурсии теперь едет вместе с записью очереди;
- отдельно закрепляем ЗАДУМАННОЕ поведение `sleep`: пока консоль открыта, игра на паузе
  и таймер ожидания НЕ тикает (помечено комментариями в App.step и GameConsole.update).
"""
from __future__ import annotations


def _open_console(app):
    c = app.console
    if not c.is_open:
        c.toggle()
    c.lines.clear()
    return c


def test_print_echo_and_quote_stripping(app):
    c = _open_console(app)
    c.execute("print Привет из консоли")
    assert "Привет из консоли" in c.lines
    c.execute('print "в кавычках"')
    assert "в кавычках" in c.lines
    c.execute("echo синоним работает")
    assert "синоним работает" in c.lines


def test_alias_define_use_and_unalias(app):
    c = _open_console(app)
    c.execute("alias greet print Здравствуйте")
    assert c.user_aliases.get("greet") == "print Здравствуйте"
    c.execute("greet")
    assert "Здравствуйте" in c.lines
    c.execute("alias greet")
    assert any("greet = print Здравствуйте" in line for line in c.lines)
    c.execute("unalias greet")
    assert "greet" not in c.user_aliases
    c.execute("greet")
    assert "Неизвестн" in c.lines[-1] or "Unknown" in c.lines[-1]


def test_multi_command_alias_runs_through_queue(app):
    c = _open_console(app)
    c.execute('alias pair "print Первая; print Вторая"')
    assert c.user_aliases.get("pair") == "print Первая; print Вторая"
    c.execute("pair")
    # Мульти-алиас не выполняется синхронно, а встаёт в очередь на следующий update().
    assert c._cmd_queue
    c.update(0.016)
    assert "Первая" in c.lines and "Вторая" in c.lines
    assert not c._cmd_queue


def test_self_referential_multi_alias_terminates_instead_of_hanging(app):
    c = _open_console(app)
    c.execute('alias loopm "loopm; print X"')
    c.execute("loopm")
    for _ in range(30):
        c.update(0.016)
    joined = "\n".join(c.lines)
    assert "Превышена глубина" in joined or "depth exceeded" in joined
    assert not c.is_busy()
    # Хвостовых `print X` из уровней рекурсии — не больше лимита глубины 10.
    assert sum(1 for line in c.lines if line == "X") <= 10


def test_sleep_rejects_negative_and_non_finite(app):
    c = _open_console(app)
    for bad in ("sleep -1", "sleep nan", "sleep inf"):
        c.execute(bad)
        assert "ERROR" in c.lines[-1]
        assert c._sleep_timer == 0.0
    c.execute("sleep 0")
    assert not c.is_busy()


def test_sleep_timer_frozen_while_console_open_by_design(app):
    """ЗАДУМАНО: при открытой консоли `sleep` не тикает (игра на паузе).

    Ожидание идёт только после закрытия консоли, когда App снова вызывает
    console.update(). Поведение помечено в коде (App.step / GameConsole.update),
    этот тест не даёт «починить» его обратно случайно.
    """
    c = _open_console(app)
    c.execute("sleep 0.2; print AFTER_SLEEP_TOKEN")
    timer_before = c._sleep_timer
    assert timer_before > 0
    for _ in range(60):
        app.step(1 / 60)
    assert c._sleep_timer == timer_before
    assert "AFTER_SLEEP_TOKEN" not in c.lines
    assert c.is_busy()

    c.toggle()  # закрыть консоль — теперь step() снова зовёт console.update()
    for _ in range(60):
        app.step(1 / 60)
    assert "AFTER_SLEEP_TOKEN" in c.lines
    assert not c.is_busy()


def test_help_pages_exist_for_alias_unalias_print_sleep(app):
    c = _open_console(app)
    topics = {
        "alias": ["alias", "назначить", "алиас"],
        "unalias": ["unalias", "удалить_алиас"],
        "print": ["print", "echo", "печать"],
        "sleep": ["sleep", "wait", "ждать"],
    }
    for canon, names in topics.items():
        for name in names:
            c.lines.clear()
            c.execute(f"help {name}")
            out = "\n".join(c.lines)
            assert "Нет справки" not in out and "No help found" not in out, name
            assert canon in out, name
            assert "Алиасы" in out or "Aliases" in out, name
