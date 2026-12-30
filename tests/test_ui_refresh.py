import json
import pygame
import pytest

from game.core.settings import SettingsManager
from game.video_player import VideoOverlay, TIKTOK_REACTIONS
from tests.helpers import capture_rendered_texts


def click(app, pos):
    app.input.mouse_pos = pos
    app.input.pressed_mouse.add(1)
    app.step(1 / 60)


def test_difficulty_modal_from_menu_and_settings(app):
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    click(app, menu.difficulty_btn.rect.center)
    assert menu.difficulty_overlay is not None
    # Новичкам по умолчанию — самая первая сложность «Прогулка».
    assert app.settings.get('difficulty') == 'story'
    click(app, menu.difficulty_overlay.buttons[3].rect.center)
    assert menu.difficulty_overlay is None
    assert app.settings.get('difficulty') == 'hard'
    assert 'Хардкор' in menu.difficulty_btn.text
    assert json.loads(app.settings.path.read_text())['difficulty'] == 'hard'
    settings = app.open_section('settings')
    settings._make_tab_cb(2)()
    assert all(b.id != 'gameplay_tiktok_enabled' for b in settings.body_buttons)
    click(app, next(b for b in settings.body_buttons if b.id == 'gameplay_difficulty').rect.center)
    modal = settings.difficulty_overlay
    assert modal is not None
    click(app, modal.buttons[0].rect.center)
    assert settings.difficulty_overlay is None
    assert app.settings.get('difficulty') == 'story'
    click(app, next(b for b in settings.body_buttons if b.id == 'gameplay_difficulty').rect.center)
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    app.step(1 / 60)
    assert settings.difficulty_overlay is None and app.scene is settings
    assert app.settings.get('difficulty') == 'story'


def test_theme_default_preserves_saved_choice_and_buttons_adapt(app, tmp_path):
    assert app.settings.get('ui_theme') == 'bar'
    path = tmp_path / 'settings.json'
    path.write_text(json.dumps({'ui_theme': 'neon', 'tiktok_intensity': 2.5}))
    loaded = SettingsManager(path)
    assert loaded.get('ui_theme') == 'neon'
    assert loaded.get('tiktok_intensity') == 2.5
    btn = app.scene.grid_buttons[0]
    app.input.mouse_pos = (-100, -100)
    app.settings.set('ui_theme', 'bar')
    surf = pygame.Surface((1280, 720))
    btn.draw(surf, app)
    color_bar = surf.get_at((btn.rect.x + 5, btn.rect.centery))
    app.settings.set('ui_theme', 'grass')
    btn.draw(surf, app)
    assert surf.get_at((btn.rect.x + 5, btn.rect.centery)) != color_bar
    from game.ui.widgets import Button
    app.draw()
    assert all(Button._icons.get(name) for name in ('chest', 'star', 'script_text', 'book', 'settings_gear', 'shield'))


def test_museums_overlay_from_main_menu_and_removed_menus(app):
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    ids = {b.id for b in menu.all_buttons}
    assert "menu_museums" in ids
    assert "menu_practice" not in ids
    assert "menu_help" not in ids
    for key in ("practice", "practice_drops", "help"):
        with pytest.raises(KeyError):
            app.open_section(key)

    click(app, menu.museums_btn.rect.center)
    ov = menu.museums_overlay
    assert ov is not None
    assert [it["key"] for it in ov.items] == ["codex", "sergey", "endings", "cursors", "tiktok", "shop"]
    # Описание карточки «Магазин» — просто название магазина, без «из Дня 3».
    assert ov.items[-1]["desc"] == "Магазин Алексея Навального"
    # Обводка карточки «Магазин» и плашка «Зелья за монеты» — обязательный
    # красный COIN_RED (#e6482e), как все монеты.
    from game.core.config import COIN_RED
    assert ov.items[-1]["accent"] == COIN_RED == (230, 72, 46)
    # В свежем профиле (без пройденного Дня 3) магазинная карточка заперта.
    assert ov.items[-1]["enabled"] is False
    app.draw(app.canvas)

    # Esc закрывает оверлей обратно в главное меню
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    app.step(1 / 60)
    assert menu.museums_overlay is None and app.scene is menu

    # Клик по карточке открывает нужный раздел
    for idx, expected_scene in enumerate(("CodexScene", "SergeyStickersScene", "EndingsGalleryScene", "CursorsScene")):
        app.go_main_menu()
        menu = app.scene
        menu.dismiss_tutorial()
        menu.open_museums()
        click(app, menu.museums_overlay.card_rects[idx].center)
        assert type(app.scene).__name__ == expected_scene
        assert app.music.current_track == "menu"


def test_cursor_trail_removed_even_for_old_setting(app):
    app.settings.set('cursor_trail', True)
    c = app.cursor_ctrl
    c.trail.append((50, 50, 1))
    c.update(0.01, (400, 400))
    assert c.trail == []
    c.update(0.01, (500, 500))
    assert c.trail == []


def test_tiktok_reactions_and_skip_in_battle(app):
    b = app.start_battle('anya')
    app.settings.set('tiktok_enabled', False)  # legacy setting no longer suppresses videos
    assert b.tiktok_enabled
    b.tiktok = VideoOverlay(app, '14', mode='tiktok')
    v = b.tiktok
    assert v.effective_limit_time() > 15
    app.draw()
    assert all(value == 0 for value in v.reaction_counts.values())
    for name, rect in v._reaction_rects(1280, 720):
        before = len(app.emote_sys.particles)
        click(app, rect.center)
        assert v.reaction_counts[name] == 1
        assert len(app.emote_sys.particles) > before
        assert any(p.flicker for p in app.emote_sys.particles)
    assert list(v.reaction_counts) == list(TIKTOK_REACTIONS)
    app.input.pressed_scancodes.add(pygame.KSCAN_ESCAPE)
    app.step(0.1)
    assert not v.closed
    # No stale click can skip early, even on the location of the skip button.
    click(app, v._skip_rect(1280, 720).center)
    assert not v.closed
    v.elapsed_real = 14.9
    app.step(0.11)
    app.draw()
    assert any(b.id == 'tiktok_skip' for b in v._buttons)
    click(app, v._skip_rect(1280, 720).center)
    assert v.closed and b.tiktok is None
    app.step(0.01)
    assert not app.music.paused


def test_short_tiktok_finishes_without_skip(app):
    v = VideoOverlay(app, 'homelander', mode='tiktok')
    assert v.effective_limit_time() < 15
    v.update(v.effective_limit_time() + 0.1, app.input)
    assert v.closed


def test_vhs_covers_all_vertical_regions_with_distorted_color_frame(app):
    b = app.start_battle('anya')
    b._enter_death()
    b.death_t = 2.0
    app.draw()
    for y0, y1 in ((0, 180), (180, 360), (360, 540), (540, 720)):
        assert any(app.canvas.get_at((x, y))[:3] != (0, 0, 0)
                   for y in range(y0, y1) for x in range(0, 1280, 4))

    # Проверяем полный проход отрисовки: арена остаётся видна во всех четвертях кадра.
    samples = [tuple(app.canvas.get_at((x, y))[:3])
               for y in range(0, 720, 12) for x in range(0, 1280, 12)]
    nonblack = sum(color != (0, 0, 0) for color in samples)
    assert nonblack / len(samples) > 0.65

    # На ровном кадре проявляются сами цветные разрывы/зерно, а не только детали арены.
    flat = pygame.Surface((1280, 720))
    flat.fill((96, 116, 88))
    before = flat.copy()
    b._draw_vhs_glitch(flat)
    glitch_samples = [tuple(flat.get_at((x, y))[:3])
                      for y in range(0, 720, 8) for x in range(0, 1280, 8)]
    changed = sum(flat.get_at((x, y))[:3] != before.get_at((x, y))[:3]
                  for y in range(0, 720, 8) for x in range(0, 1280, 8))
    assert changed / len(glitch_samples) > 0.95
    assert len(set(glitch_samples)) > 150


def test_emote_fade_keeps_transparent_corners_clean(app):
    system = app.emote_sys
    system.clear()
    system.emit('wink', 60, 60, count=1, spread_x=0, spread_y=0, speed=0, up_bias=0, life=1, grav=0, world_space=False)
    p = system.particles[0]
    p.life = 0.1
    p.rot = 25
    bg = (47, 166, 98)
    surface = pygame.Surface((120, 120)); surface.fill(bg)
    system.draw(surface, None, screen_layer=True)
    assert surface.get_at((40, 40))[:3] == bg
    assert any(surface.get_at((x, y))[:3] != bg for x in range(45, 75) for y in range(45, 75))


def test_tiktok_keyboard_skip_after_fifteen_and_clock_freezes(app):
    b = app.start_battle('famsul')
    b.tiktok = VideoOverlay(app, '14', mode='tiktok')
    overlay = b.tiktok
    before = b.battle_time
    app.step(5)
    assert b.battle_time == before
    app.input.pressed_scancodes.add(pygame.KSCAN_SPACE)
    app.step(0.01)
    assert not overlay.closed
    overlay.elapsed_real = 14.99
    app.input.pressed_scancodes.add(pygame.KSCAN_SPACE)
    app.step(0.02)
    assert overlay.closed and b.tiktok is None
    app.step(0.1)
    assert b.battle_time > before


def test_tiktok_reactions_work_before_first_draw(app):
    b = app.start_battle('anya')
    b.tiktok = VideoOverlay(app, '14', mode='tiktok')
    v = b.tiktok
    name, rect = v._reaction_rects(1280, 720)[2]
    click(app, rect.center)
    assert v.reaction_counts[name] == 1


@pytest.mark.parametrize('life', [0.9, 0.4, 0.1, 0.01])
def test_emote_animation_transparency_across_fade(app, life):
    system = app.emote_sys
    system.clear()
    system.emit('wink', 80, 80, count=1, spread_x=0, spread_y=0,
                speed=0, up_bias=0, life=1, grav=0, world_space=False)
    p = system.particles[0]
    p.max_life = 1  # emit randomises the lifetime; keep this fade test deterministic.
    p.life = life
    p.rot = 25
    p.scale0 = p.scale1 = 1.0
    rotated = pygame.transform.rotate(p.surf, p.rot)
    r = rotated.get_rect(center=(80, 80))
    background = (47, 166, 98)
    canvas = pygame.Surface((160, 160)); canvas.fill(background)
    system.draw(canvas, screen_layer=True)
    for y in range(rotated.get_height()):
        for x in range(rotated.get_width()):
            if rotated.get_at((x, y)).a == 0:
                assert canvas.get_at((r.x + x, r.y + y))[:3] == background


def test_main_menu_header_and_footer_are_clean(app):
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    with capture_rendered_texts() as texts:
        menu.draw(app.canvas)
    joined = "\n".join(texts)
    assert "Музыка меню" not in joined
    assert "Ты — димас ботяра" not in joined
    assert "Ачивки" in joined and "Кодекс" in joined and "Концовки" in joined
    # Счётчики теперь под названием игры (x=30), а не в правом нижнем углу.
    assert any("Ачивки" in t for t in texts)


def test_main_menu_hides_okak_hint_after_unlock(app):
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    app.profile.unlock("okak_secret")
    with capture_rendered_texts() as texts:
        menu.draw(app.canvas)
    assert "Секрет: набери «окакъ»" not in "\n".join(texts)


def test_museums_overlay_skips_background_menu_draw(app):
    menu = app.scene
    menu.dismiss_audio_setup()
    menu.dismiss_tutorial()
    menu.open_museums()
    menu.museums_overlay.open_t = menu.museums_overlay.open_duration + 1.0
    with capture_rendered_texts() as texts:
        menu.draw(app.canvas)
    joined = "\n".join(texts)
    # Фон меню не рисуется: иначе Fira Code заставлял бы каждый кадр
    # затемнять полноэкранный native-оверлей и ронять FPS.
    assert "СЕРГЕЙ БОССФАЙТ" not in joined
    assert "Музеи" in joined


def test_cursor_follows_mouse_in_console_and_wipe_confirm(app):
    app.console.toggle()
    app.input.mouse_pos = (500, 300)
    app.step(1 / 60)
    assert app.cursor_ctrl.last_mouse == (500, 300)
    app.input.mouse_pos = (700, 400)
    app.step(1 / 60)
    assert app.cursor_ctrl.last_mouse == (700, 400)

    from game.ui.wipe_confirm import WipeConfirmOverlay
    app.console.toggle()
    app.wipe_confirm_overlay = WipeConfirmOverlay(app)
    app.input.mouse_pos = (320, 240)
    app.step(1 / 60)
    assert app.cursor_ctrl.last_mouse == (320, 240)
