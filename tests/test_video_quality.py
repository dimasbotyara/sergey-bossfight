# -*- coding: utf-8 -*-
"""Качество и ленивость подготовленных кадров ТикТоков."""
from __future__ import annotations

import pytest

from game.video_player import TIKTOK_VIDEO_IDS, VideoStream, load_video_manifest


def test_all_battle_tiktoks_use_sharp_lazy_frame_streams():
    manifest = load_video_manifest()
    assert len(TIKTOK_VIDEO_IDS) == 24

    for vid in TIKTOK_VIDEO_IDS:
        entry = manifest[vid]
        assert entry["fps"] == 12.0
        assert entry["frame_h"] >= 384, f"{vid}: слишком низкое разрешение"
        assert entry["count"] == len(entry["frames"]) > 0
        assert entry["duration"] == pytest.approx(entry["count"] / entry["fps"], abs=0.001)

        stream = VideoStream(vid, entry)
        try:
            # До первого обращения кадры не декодируются: память не растёт на всё видео.
            assert stream.last_index == -1 and stream.last_frame is None
            frame = stream.frame_at(0.0)
            assert frame is not None
            assert frame.get_size() == (entry["frame_w"], entry["frame_h"])
            assert stream.last_index == 0 and stream.last_frame is frame
        finally:
            stream.close()
