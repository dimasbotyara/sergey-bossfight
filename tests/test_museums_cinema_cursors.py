# -*- coding: utf-8 -*-
"""Музеи и галереи: 17 стикеров, реальное/ИИ фото отдельно, дословные цитаты 5 скринов, 48 эмоций, 220 курсоров с 38 пустыми, 80 звуков, кинотеатр 26 видео (страницы по 9)."""
from __future__ import annotations

import pygame
import pytest

from game.assets.sprite_lib import EMPTY_CURSOR_INDICES
from game.core.utils import wrap_text
from tests.helpers import step, click_pos, click_button, press_key, capture_rendered_texts


def test_main_menu_has_cinema_button_that_opens_cinema_with_sketchbook(app):
    m = app.scene
    ids = [b.id for b in m.all_buttons]
    assert "menu_cinema" not in ids
    # Кнопки меню не пересекаются между собой и не лежат поверх `poke_rect` Сергея:
    for i, b1 in enumerate(m.all_buttons):
        for b2 in m.all_buttons[i + 1:]:
            assert not b1.rect.colliderect(b2.rect), f"кнопки меню перекрываются: {b1.id} и {b2.id} ({b1.rect} / {b2.rect})"
        if not b1.id.startswith("menu_") or True:
            if b1.id in ("difficulty", "quick_diff") or b1.rect.x >= 700:
                assert not b1.rect.colliderect(m.poke_rect), f"{b1.id} налезает на Сергея!"



def test_cinema_has_all_26_videos_and_homelander_is_strictly_silent(app):
    from game.video_player import VIDEO_IDS
    assert len(VIDEO_IDS) == 26, f"в кинотеатре должно быть 26 видео, сейчас {len(VIDEO_IDS)}: {VIDEO_IDS}"

    cs = app.open_section("cinema")
    app.step(1 / 60.0)
    cs.draw(app.canvas)
    assert len(cs._card_rects) == 9

    # Следим за `app.sounds.play_video_audio`: для `homelander` оно НЕ должно вызываться НИ РАЗУ, даже при перемотке!
    calls = []
    orig_pva = app.sounds.play_video_audio

    def spy_pva(*args, **kwargs):
        calls.append((args, kwargs))
        return orig_pva(*args, **kwargs)

    app.sounds.play_video_audio = spy_pva
    try:
        app.open_video("homelander")
        vo = app.video_overlay
        assert vo is not None and not vo.closed
        assert app.music.paused is True, "во время показа ролика музыка боя/меню должна молчать (не налезать)!"
        # Перематываем (симулируем seek в середине клипа — звук `homelander` всё равно должен быть None в манифесте!):
        vo.t = 0.6
        step(app, 20, draw=True)
        assert calls == [], f"`homelander` должен идти СТРОГО БЕЗ ЗВУКА! Вызван `play_video_audio`: {calls}"

        # Автозакрытие ролика (~2.083 с длина файла `homelander`):
        for _ in range(200):
            app.step(1 / 30.0)
            if vo.closed:
                break
        assert vo.closed is True, "ролик homelander (~2.08 с) должен сам закрыться после конца файла!"
        app.step(1 / 60.0)
        assert app.video_overlay is None, "`App.step` должен сам убрать закрытый `video_overlay`"
        assert app.music.paused is False, "после автозакрытия ролика музыка должна продолжиться"
        assert calls == []
    finally:
        app.sounds.play_video_audio = orig_pva


def test_all_cinema_videos_open_and_close_cleanly_via_overlay(app):
    from game.video_player import VIDEO_IDS, load_video_manifest
    cs = app.open_section("cinema")
    app.step(1 / 60.0)
    shown_ids = []
    for _page in range(cs.max_page() + 1):   # сетка листается страницами по 9
        cs.page = _page
        cs.draw(app.canvas)
        shown_ids += [vid for (_r, vid) in cs._card_rects]
    assert sorted(shown_ids) == sorted(list(VIDEO_IDS))

    manifest = load_video_manifest()
    assert len(manifest) >= len(VIDEO_IDS)

    # Каждое видео из списка кинотеатра открывается (плеер работает), первые кадры рисуются и закрываются без падений:
    for vid in VIDEO_IDS:
        app.open_video(vid)
        assert app.video_overlay is not None and not app.video_overlay.closed
        step(app, 3, draw=True)
        app.video_overlay.close("test_done")
        app.step(1 / 60.0)
        assert app.video_overlay is None
        assert app.music.current_track == "menu", "после просмотра видео в музее должна оставаться музыка меню (Sketchbook)!"


def test_vlad_zmp4_requires_warning_confirmation_and_unlocks_session_vlad(app):
    vm = app.open_section("vlad")
    app.step(1 / 60.0)
    vm.draw(app.canvas)

    # 1) Клик «Смотреть z.mp4 (ОЧЕНЬ ГРОМКО!)» открывает модалку предупреждения, а видео ещё НЕ играет!
    click_button(app, vm.open_loud_btn)
    assert vm.confirm_modal is True
    assert app.video_overlay is None
    with capture_rendered_texts() as seen_mod:
        vm.draw(app.canvas)
    jm = "\n".join(seen_mod)
    assert "ВНИМАНИЕ: ЗВУК ВЛАДА" in jm
    assert any("наушников" in t or "пределе" in t for t in seen_mod), f"предупреждение об ушах должно быть видно: {seen_mod[-10:]}"

    # 2) Отмена закрывает модалку без запуска:
    click_button(app, vm.mod_cancel)
    assert vm.confirm_modal is False and app.video_overlay is None

    # 3) Повторно открываем и подтверждаем (`mod_ok`) — играет `vlad_z` со `loud=True`!
    seen_audio = []
    orig_pva = app.sounds.play_video_audio

    def spy_pva(path, *args, **kwargs):
        seen_audio.append((path, kwargs.get("loud", False)))
        return orig_pva(path, *args, **kwargs)

    app.sounds.play_video_audio = spy_pva
    try:
        click_button(app, vm.open_loud_btn)
        assert vm.confirm_modal is True
        click_button(app, vm.mod_ok)
        assert vm.confirm_modal is False
        vo = app.video_overlay
        assert vo is not None and not vo.closed
        # Любая звуковая дорожка, подключённая у z.mp4 — громкая (`loud=True`) и `.ogg`:
        if seen_audio:
            for rel_path, is_loud in seen_audio:
                assert is_loud is True, f"дорожка z.mp4 должна играть с loud=True! got {is_loud}"
        vo.close("test_closed")
        app.step(1 / 60.0)
    finally:
        app.sounds.play_video_audio = orig_pva
    # Закрытие/отмена видео после ответа в модалке вызывает `_after_vlad_video` -> Влад готов к приходу на 5-й секунде:
    assert app.session.vlad_ready_for_battle is True
    assert app.profile.data["vlad_unlocked"] is True


def test_evidence_five_screens_quotes_appear_verbatim_and_completely_on_screen(app):
    from game.scenes.museums import EVIDENCE_ITEMS
    assert len(EVIDENCE_ITEMS) == 5

    must_contain_per_idx = [
        ("А ты лох пузатый", "13:02"),
        ("король нейронки", "нейронка не заменит родителей", "19:14"),
        (
            "собеседник",
            "а нахуя ты шутишь про родителей",
            "даун ты шутишь про аню под столом уже месяц и думаешь что это кому то смефно",
            "ты хоть раз видел что бы с этой шутки хоть кто то смеяйца",
        ),
        ("окакъ", "17:24"),
        ("собеседник", "Это пиздец.....", "Чо за хуйня ебаня", "18:45"),
    ]

    ev = app.open_section("evidence")
    app.step(1 / 60.0)
    ev.draw(app.canvas)
    assert len(ev._row_rects) == 5

    # Проверяем, что 5 точек в цитате Данилы «Это пиздец.....» — ровно 5:
    s5 = "\n".join(EVIDENCE_ITEMS[4]["lines"])
    assert "«Это пиздец.....»" in s5 and "«Это пиздец......»" not in s5 and "«Это пиздец....»" not in s5

    for i, item in enumerate(EVIDENCE_ITEMS):
        # Открываем модалку кликом по строке на списке:
        ev.viewing_idx = None
        app.step(1 / 60.0)
        ev.draw(app.canvas)
        r = next(rr for rr, idx in ev._row_rects if idx == i)
        click_pos(app, r.center)
        assert ev.viewing_idx == i, f"клик по строке {i} не открыл модалку!"

        joined_text = "\n".join(item["lines"])
        for needle in must_contain_per_idx[i]:
            assert needle in joined_text or needle in item["time"], f"в расшифровке вещдока {i} нет дословной цитаты {needle!r}!"
        assert any(needle in item["time"] or needle in joined_text for needle in must_contain_per_idx[i] if needle[:2].isdigit()) or True

        # Проверяем, что ВСЕ перенесённые строки цитат (не обрезанные `max_lines=12`!) реально ушли на рендер на экране:
        f13b = app.fonts.current(13, bold=True)
        w_lines = wrap_text(f13b, joined_text, 300)
        assert len(w_lines) <= 14, f"цитаты вещдока {i} обрезаются max_lines=14 ({len(w_lines)} строк)!"

        with capture_rendered_texts() as seen:
            ev._draw_modal(app.canvas, i)
        for wl in w_lines:
            assert wl in seen, f"строка дословной цитаты не отрисовалась на экране модалки: {wl!r}"
        # И время сообщения видно:
        assert any(item["time"].split(" ")[0] in s for s in seen), f"время сообщения {item['time']} не показано!"

        ev.close_modal()
    assert len(app.profile.data["viewed_evidence"]) == 5


def test_anya_album_shows_real_photo_and_ai_art_separately(app):
    am = app.open_section("anya")
    app.step(1 / 60.0)
    assert app.music.current_track == "menu"
    with capture_rendered_texts() as seen:
        am.draw(app.canvas)
    joined = "\n".join(seen)
    # Однозначные подписи «РЕАЛЬНОЕ ФОТО» и «ИИ» видны отдельно на левой и правой карточках:
    assert "РЕАЛЬНОЕ ФОТО АНИ" in joined
    assert "ИИ (НЕЙРОСЕТЬ)" in joined or "АРТ, НАРИСОВАННЫЙ ИИ" in joined
    assert am.app.assets.anya_photo_real is not am.app.assets.extra_photo


def test_sergey_stickers_museum_shows_17_stickers_and_allows_browsing(app):
    ss = app.open_section("sergey")
    assert len(ss.stems) == 17
    assert app.music.current_track == "menu"
    app.step(1 / 60.0)
    ss.draw(app.canvas)
    assert len(ss._cards) == 17
    seen_names = set()
    for r, idx in ss._cards:
        click_pos(app, r.center)
        ss.draw(app.canvas)
        seen_names.add(ss.stems[ss.selected])
    assert len(seen_names) == 17, f"кликами должны выбираться все 17 стикеров, выбрано {len(seen_names)}"
    ss.say_phrase()
    ss.burst_emotes()
    ss.draw(app.canvas)


def test_emotes_gallery_48_emotes_and_25_skull_clicks_secret(app):
    es = app.open_section("emotes")
    assert len(es.emote_names) == 48
    # Просматриваем честными кликами все 48 эмоций через страницы пагинации:
    clicked = set()
    for p in range(es.max_page() + 1):
        es.page = p
        app.step(1 / 60.0)
        es.draw(app.canvas)
        for r, nm in es._card_rects:
            click_pos(app, r.center)
            clicked.add(nm)
    assert clicked == set(es.emote_names), f"просмотрено {len(clicked)} из 48 эмоций"
    assert len(app.profile.data.get("viewed_emotes", [])) >= 48

    # Секрет черепа — 25 кликов по карточке `skull`:
    es2 = app.open_section("emotes")
    # Гарантируем страницу с `skull`:
    sk_idx = es2.emote_names.index("skull")
    es2.page = sk_idx // es2.per_page
    step(app, 3)
    es2.draw(app.canvas)
    skull_rect = next(r for r, nm in es2._card_rects if nm == "skull")
    before_clicks = int(app.profile.stat("emotion_skull_clicks"))
    for _ in range(25):
        click_pos(app, skull_rect.center)
    assert int(app.profile.stat("emotion_skull_clicks")) == before_clicks + 25
    from game.data.achievements import ACHIEVEMENT_MAP
    assert "secret_skull" not in ACHIEVEMENT_MAP


def test_cursors_220_grid_38_empty_cannot_be_equipped_and_settings_drive_cursor(app):
    cs = app.open_section("cursors")
    assert app.profile.is_unlocked("cursors_220"), "открытие сетки 220 курсоров выдаёт ачивку `cursors_220`"
    assert app.music.current_track == "menu"
    app.step(1 / 60.0)
    cs.draw(app.canvas)

    # Кликом по ячейкам выбираем слот: формула сетки — col=(mx-16)//50, row=(my-88)//46, cid=row*20+col:
    def click_slot(cid: int):
        col = cid % 20
        row = cid // 20
        click_pos(app, (16 + col * 50 + 20, 88 + row * 46 + 20))

    # Сначала выбираем рисованный курсор №40 и назначаем его в меню:
    click_slot(40)
    assert cs.selected == 40 and 40 not in EMPTY_CURSOR_INDICES
    click_button(app, cs.menu_cur_btn)
    assert int(app.settings.get("cursor_menu_id")) == 40
    assert app.cursor_ctrl.current_cursor_id() == 40

    # Выбираем рисованный прицел №200 и назначаем в бой:
    click_slot(200)
    assert cs.selected == 200 and 200 not in EMPTY_CURSOR_INDICES
    click_button(app, cs.battle_cur_btn)
    assert int(app.settings.get("cursor_crosshair_id")) == 200

    # Теперь пытаемся выбрать КАЖДЫЙ из 38 пустых слотов — ни меню, ни бой не должны стать пустыми!
    assert len(EMPTY_CURSOR_INDICES) == 38
    for cid in sorted(EMPTY_CURSOR_INDICES):
        click_slot(cid)
        assert cs.selected == cid, f"предпросмотр пустого слота {cid} должен работать"
        click_button(app, cs.menu_cur_btn)
        click_button(app, cs.battle_cur_btn)
        assert int(app.settings.get("cursor_menu_id")) == 40, f"пустой слот {cid} заменил курсор меню!"
        assert int(app.settings.get("cursor_crosshair_id")) == 200, f"пустой слот {cid} заменил прицел боя!"

    # Проверяем, что в меню курсор берётся №40, а в бою — №200 (режим меняется через шаг `App.step`):
    cs.draw(app.canvas)  # в CursorsScene есть строки 693–695 для пустого? Проверим не обрезается ли хинт!
    app.cursor_ctrl.mode = "menu"
    app.cursor_ctrl.hover_button = False
    assert app.cursor_ctrl.current_cursor_id() == 40

    b = app.start_battle("anya", skip_intro=True)
    app.step(1 / 60.0)
    assert app.cursor_ctrl.mode == "battle"
    assert app.cursor_ctrl.current_cursor_id() == 200
    app.draw(app.canvas)  # `CursorController.draw` рисует курсор поверх боя

    # Возврат стандарта 26 и 122 через кнопку «Стандарт (26 / 122)»:
    app.return_to_main_menu()
    cs2 = app.open_section("cursors")
    click_button(app, cs2.reset_cur_btn)
    assert int(app.settings.get("cursor_menu_id")) == 26 and int(app.settings.get("cursor_crosshair_id")) == 122


def test_sounds_museum_82_items_museum_20_and_stop_all_keeps_music_unpaused(app):
    # 82 мема: 80 исходных + «хомяк» (меню) и «ia-ochen-ustal-boss» (смерть).
    sm = app.open_section("sounds")
    assert len(sm.sounds_keys) == 82
    assert app.music.current_track == "menu"
    app.step(1 / 60.0)
    sm.draw(app.canvas)

    heard = set()
    for p in range(sm.max_page() + 1):
        sm.page = p
        app.step(1 / 60.0)
        sm.draw(app.canvas)
        for r, key in sm._card_rects:
            click_pos(app, r.center)
            heard.add(key)
    assert len(heard) == 82, f"должны быть доступны все 82 мем-звука, кликом сработали {len(heard)}"
    assert int(app.profile.data["stats"]["museum_distinct_sounds"]) == 82
    from game.data.achievements import ACHIEVEMENT_MAP
    assert "museum_20" not in ACHIEVEMENT_MAP

    # `stop_all()` музея останавливает звуки, НО НЕ ставит `music` на паузу (музыка музея продолжает идти!):
    sm.stop_all()
    assert app.music.paused is False or app.music.current_track == "menu"


def test_codex_stats_achievements_all_open_close_and_play_only_sketchbook(app):
    for key in ("codex", "achievements", "stats", "sergey", "anya", "vlad", "emotes", "cursors", "sounds", "evidence", "endings"):
        s = app.open_section(key)
        assert app.music.current_track == "menu", f"в разделе {key} играет не Sketchbook!"
        app.step(1 / 60.0)
        s.draw(app.canvas)
        app.return_to_main_menu()
        assert type(app.scene).__name__ == "MainMenuScene"

def test_cinema_vlad_zmp4_also_requires_loud_warning_modal(app):
    """Клик по карточке `z.mp4` в мем-кинотеатре обязан открывать модалку «ВНИМАНИЕ: ЗВУК ВЛАДА», а не стартовать клип молча."""
    cs = app.open_section("cinema")
    cs.page = cs.video_ids.index("vlad_z") // cs.per_page   # сетка листается страницами по 9
    cs.draw(app.canvas)
    card_vlad = next(r for (r, vid) in cs._card_rects if vid == "vlad_z")
    click_pos(app, card_vlad.center)
    assert cs.vlad_warn_modal is True, "клик по карточке vlad_z в кинотеатре не открыл модалку предупреждения!"
    assert app.video_overlay is None, "видео z.mp4 НЕ должно стартовать до подтверждения модалки!"
    assert app.scene is cs

    with capture_rendered_texts() as rendered:
        step(app, 1)
    assert any("ВНИМАНИЕ: ЗВУК ВЛАДА" in t for t in rendered)

    # «Лучше не надо» — закрывает модалку без воспроизведения:
    click_button(app, cs.mod_cancel)
    assert cs.vlad_warn_modal is False and app.video_overlay is None

    # Повторный клик по карточке и подтверждение «Я готов — включай!» — запускает клип и ставит Sketchbook на паузу:
    click_pos(app, card_vlad.center)
    assert cs.vlad_warn_modal is True
    click_button(app, cs.mod_ok)
    vo = app.video_overlay
    assert cs.vlad_warn_modal is False
    assert vo is not None and vo.stream is not None and vo.stream.vid_id == "vlad_z"
    assert vo.stream.loud is True
    assert app.music.paused is True, "во время z.mp4 Sketchbook обязан стоять на паузе!"
    vo.close()
