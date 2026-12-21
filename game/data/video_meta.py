# -*- coding: utf-8 -*-
"""Заранее измеренные параметры видео (ffmpeg, анализ RMS аудио).

Используются для быстрого выбора лимита показа и нормализации звука,
а также понимания, какие видео короче 10 секунд и закроются по окончанию.
"""

VIDEO_INFO = {
    'z.mp4': {'duration': 11.88, 'audio': True, 'video': True, 'rms_db': -1.57},
    '10.ogv': {'duration': 14.7, 'audio': True, 'video': True, 'rms_db': -22.89},
    '14.ogv': {'duration': 55.2, 'audio': True, 'video': True, 'rms_db': -21.98},
    '15.ogv': {'duration': 45.58, 'audio': True, 'video': True, 'rms_db': -21.98},
    '16.ogv': {'duration': 23.85, 'audio': True, 'video': True, 'rms_db': -22.02},
    '17.ogv': {'duration': 28.54, 'audio': True, 'video': True, 'rms_db': -22.08},
    '5.ogv': {'duration': 11.57, 'audio': True, 'video': True, 'rms_db': -23.42},
    '9.ogv': {'duration': 10.2, 'audio': True, 'video': True, 'rms_db': -20.64},
    'homelander-laugh.mp4': {'duration': 2.1, 'audio': False, 'video': True, 'rms_db': None},
}
