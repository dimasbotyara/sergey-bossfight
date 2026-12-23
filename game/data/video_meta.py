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
    '#AnimeSe #CapCut #fyp #benjaminnetanyahu #israel  [7686901639411764493].mp4': {'duration': 14.23, 'audio': True, 'video': True, 'rms_db': -16.32},
    '#creatorsearchinsights #mermaidgoddesspainting  подправил #fyp #школа... [7711334682582895892].mp4': {'duration': 37.37, 'audio': True, 'video': True, 'rms_db': -33.16},
    '#notsatire  [7701418615291022622].mp4': {'duration': 7.1, 'audio': True, 'video': True, 'rms_db': -18.97},
    '#лунтик #rytp #пуп #рутп #офники👿 #офник #fake #офник  [7697235986886987016].mp4': {'duration': 15.03, 'audio': True, 'video': True, 'rms_db': -17.49},
    'Bobby Theo von 😭🔥‼️ #xbycba #memes #triplet #fyp #foryou  [7598255233155812638].mp4': {'duration': 19.48, 'audio': True, 'video': True, 'rms_db': -23.42},
    'Bro said heath bar #lamesj #podcast  [7679962770338532639].mp4': {'duration': 9.9, 'audio': True, 'video': True, 'rms_db': -25.75},
    'Japan is turning talking Santa into electricity  [7717549572226125070].mp4': {'duration': 29.96, 'audio': True, 'video': True, 'rms_db': -12.93},
    'Lil bro doesn’t know…. #333 #larp #sinister #symbols #larping @𝖿𝗋౿౿ડო... [7690470103007169805].mp4': {'duration': 12.07, 'audio': True, 'video': True, 'rms_db': -15.8},
    'MO HATE NO CRUELTY LOVE EVERYONE  [7695375449039424781].mp4': {'duration': 6.01, 'audio': True, 'video': True, 'rms_db': -25.13},
    'Same shirt btw ｜ SONG： NAVA CAIDO - Slowed by Minx #tompearl #heyselc... [7698390497269746974].mp4': {'duration': 20.71, 'audio': True, 'video': True, 'rms_db': -6.63},
    'nick eh 30 tribute #nickeh30 #gta #gta6 #rockstargames #edit  [7716448020950289694].mp4': {'duration': 22.23, 'audio': True, 'video': True, 'rms_db': -22.3},
    'ts tik tok for da BOİZZZZ ☠️🥶👌 [7719738538987621645].mp4': {'duration': 27.07, 'audio': True, 'video': True, 'rms_db': -20.63},
    'буква z это движуха #движуха #троекратноеура  #путин  [7710574702653181197].mp4': {'duration': 23.5, 'audio': True, 'video': True, 'rms_db': -26.17},
    'было потненько #мопс #Roblox #семья #мем #УкрадиЯйцо #fyp #динозавры ... [7694317623886105887].mp4': {'duration': 17.6, 'audio': True, 'video': True, 'rms_db': -18.39},
    'какой милашка💕💕#Путин #путин #Россия #цундере #милашка #мили #эдитор ... [7700595508871531790].mp4': {'duration': 17.81, 'audio': True, 'video': True, 'rms_db': -10.69},
    'песня тамам для фанатов человечности #человечность  #мем [7686044157068021006].mp4': {'duration': 17.47, 'audio': True, 'video': True, 'rms_db': -10.78},
    'это ровно #марат #словопацана #настоящий #балди #эдит #красавамарат #... [7688069218952072455].mp4': {'duration': 15.17, 'audio': True, 'video': True, 'rms_db': -22.01},
}
