# -*- coding: utf-8 -*-
"""Имена тайлов прямо в tile_definitions.json: ручная правка файла + перечитывание (R).

Главный сценарий пользователя: открыть JSON, вписать имя в запись тайла
(``tiles["300"].name``), вернуться в редактор и нажать R — имя подхватилось
и находится поиском. Загрузчик толерантный: строка вместо объекта, алиасы
label/title, отдельный раздел ``names``, тип по-русски.
"""
from __future__ import annotations

import json

import pytest

import game.tile_identifier as ti
from game.tile_identifier import TileIdentifierScene


@pytest.fixture
def ident(app, tmp_path, monkeypatch):
    """Сцена идентификатора с подменённым (временным) файлом определений."""
    path = tmp_path / "tile_definitions.json"
    monkeypatch.setattr(ti, "DEF_PATH", path)
    return TileIdentifierScene(app), path


def _write(path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_names_given_manually_in_json_are_loaded(ident):
    scene, path = ident
    _write(path, {
        "tiles": {
            "5": {"type": "wall", "solid": True, "name": "Стена замка"},
            "7": "Трава у дороги",                      # краткая форма: строка = имя
            "9": {"label": "Дверь в подвал"},            # алиас label
            "11": {"type": "Стены", "name": "Стена по-русски"},  # тип по-русски
        },
        "names": {"13": "Факел"},                        # отдельный раздел имён
    })

    assert scene._reload_defs() is True
    assert scene._name_of(5) == "Стена замка"
    assert scene._name_of(7) == "Трава у дороги"
    assert scene._name_of(9) == "Дверь в подвал"
    assert scene._name_of(13) == "Факел"
    # Тип по-русски распознан, коллизия выведена из типа:
    assert scene._is_classified(11)
    assert scene._rec(11)["type"] == "wall"
    assert scene._rec(11)["solid"] is True

    # Имена находятся поиском (даже у ещё не разобранных тайлов):
    for text, expected in (("дверь", 9), ("факел", 13), ("трава", 7)):
        scene.search_text = text
        scene._run_search()
        assert scene.search_results and scene.search_results[0] == expected, text


def test_reload_picks_external_edits_and_broken_json_keeps_old_data(ident):
    scene, path = ident
    _write(path, {"tiles": {"5": {"type": "wall", "name": "Старое имя"}}})
    assert scene._reload_defs() is True
    assert scene._name_of(5) == "Старое имя"

    # Внешняя правка файла подхватывается без перезапуска редактора:
    _write(path, {"tiles": {"5": {"type": "wall", "name": "Новое имя"}}})
    assert scene._reload_defs() is True
    assert scene._name_of(5) == "Новое имя"

    # Битый JSON: перечитывание честно отказывает, данные в памяти целы:
    path.write_text("{ это не json", encoding="utf-8")
    assert scene._reload_defs() is False
    assert scene._name_of(5) == "Новое имя"


def test_save_writes_full_table_with_names(ident):
    scene, path = ident
    _write(path, {"tiles": {"5": {"type": "wall", "name": "Стена замка"}}})
    assert scene._reload_defs() is True

    scene._save_defs(quiet=True)
    data = json.loads(path.read_text(encoding="utf-8"))

    # Полная таблица: у каждого тайла есть куда вписать имя прямо в файле:
    assert len(data["tiles"]) == scene.N == 1078
    assert data["tiles"]["5"] == {"type": "wall", "solid": True, "name": "Стена замка"}
    assert data["tiles"]["0"] == {"type": None, "solid": None, "name": ""}
    assert data["tile_name_field"] == 'tiles["<номер тайла>"].name'
