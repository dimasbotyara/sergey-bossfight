import pygame

from game.scenes.main_menu import (
    FREE_BATTLE_LABEL,
    _strip_seryag_black_background,
)
from tests.helpers import capture_rendered_texts


def _locked_menu(app):
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    menu.day3_completed = False
    menu.refresh_lock_state()
    return menu


def test_locked_menu_is_transparent_and_masks_equal_length_text(app):
    # Отдельный синтетический кадр проверяет именно удаление чёрного фона,
    # а не только внешний вид готовой анимации.
    source = pygame.Surface((4, 4), pygame.SRCALPHA)
    source.fill((0, 0, 0, 255))
    source.fill((128, 128, 128, 255), (1, 1, 2, 2))
    stripped = _strip_seryag_black_background(source)
    assert stripped.get_at((0, 0)).a == 0
    assert stripped.get_at((1, 1)).a == 255

    menu = _locked_menu(app)
    assert len(menu._companion_locked_name) == len(menu._free_battle_text)
    assert len(menu._companion_locked_name_alt) == len(menu._free_battle_text)
    assert [label for _value, label in menu.companion_dropdown.options] == [
        menu._companion_locked_name,
        menu._companion_locked_name_alt,
    ]
    assert all(label not in ("Аня", "Фам Суль") for _value, label in menu.companion_dropdown.options)

    with capture_rendered_texts() as seen:
        menu.draw(pygame.Surface((1280, 720)))
    assert FREE_BATTLE_LABEL in seen
    assert menu._free_battle_text in seen


def test_leaving_menu_does_not_snapshot_companion_name(app):
    menu = _locked_menu(app)
    menu.day3_completed = True
    menu.refresh_lock_state()
    app.draw()

    with capture_rendered_texts() as seen:
        app.open_section("settings")

    assert not any("Аня" in text or "Фам Суль" in text for text in seen)
    # leave() тоже оставляет старую сцену замаскированной.
    assert menu._hide_companion_name is True
