# -*- coding: utf-8 -*-"""Эффект ультрасупер-эпичного добивания Сергея при победе."""from __future__ import annotations

import math
import random

import pygame

from game.assets.sprite_lib import ensure_srcalpha
from game.core.config import asset
from game.core.utils import clamp, get_smooth_scaled

# Тайминги дропов в песнях (секунды от начала трека)
DROP_TIMING = {
    "dark_aura_funk": 9.975,   # DARK AURA FUNK (Super Slowed).m4a
    "montagem_piranha": 8.90,  # MONTAGEM PIRANHA - Slowed.m4a
}

# Длительность эффектов
PRE_DROP_DELAY = 5.0       # музыка включается за 5 сек до дропа
PRE_DROP_APPEAR_DELAY = 1.0  # Дима появляется за 1 сек до дропа
PRE_DROP_WHITEN_DELAY = 0.1  # белый экран за 0.1 сек до дропа
INVERT_DURATION = 0.2      # длительность инверсии мира
SHATTER_DELAY = 0.5        # Сергей рассыпается через 0.5 сек после дропа
PLAYER_SPEED_MULT = 5.0    # скорость игрока во время добивания
CAMERA_ZOOM_FACTOR = 0.35  # отдаление камеры (относительно нормального)


class FinisherState:
    """Состояние эффекта добивания."""
    def __init__(self, app, mode: str):
        self.app = app
        self.mode = mode
        self.start_time = 0.0
        self.song_choice = None  # None = выбрать случайно, или "dark_aura_funk" / "montagem_piranha"
        self.song_path = None
        self.song_duration = 0.0
        self.drop_time = 0.0  # абсолютное время в сцене, когда наступает дроп
        
        # Фазы эффекта
        self.phase = "waiting"  # waiting | playing | white_flash | invert | post_invert | shattering | done
        self.phase_time = 0.0
        
        # Движение игрока
        self.player_angle = 0.0
        self.player_speed = 0.0
        
        # Сергей-осколки
        self.shards = []
        self.shard_surfaces = []
        
        # Камера
        self.original_zoom_factor = 1.0
        
        # Позиция Димы (появляется слева от Сергея)
        self.dima_pos = pygame.Vector2(0, 0)
        self.dima_visible = False
        
        # Эффекты цвета
        self.whiten_alpha = 0.0
        self.invert_active = False
        self.post_invert_alpha = 0.0
        
    def setup(self, song_choice: str | None = None):
        """Подготовить эффект: выбрать песню, рассчитать тайминги."""
        if song_choice is None or song_choice == "random":
            # Случайный выбор песни
            song_choice = random.choice(list(DROP_TIMING.keys()))
        self.song_choice = song_choice
        self.drop_time = DROP_TIMING[song_choice]
        
        # Получить путь к файлу
        song_filename = {
            "dark_aura_funk": "DARK AURA FUNK (Super Slowed).m4a",
            "montagem_piranha": "MONTAGEM PIRANHA - Slowed.m4a",
        }[song_choice]
        
        ogg_path = asset("music", "FINISH", song_filename.replace(".m4a", ".ogg"))
        m4a_path = asset("music", "FINISH", song_filename)
        
        if ogg_path.exists():
            self.song_path = ogg_path
        else:
            self.song_path = m4a_path
            
        # Оценить длительность (приблизительно, реальная будет из файла)
        self.song_duration = self.drop_time + 15.0  # после дропа еще играет
    
    def start(self, current_time: float):
        """Запустить эффект с текущего времени."""
        self.start_time = current_time
        self.phase = "waiting"
        self.phase_time = 0.0
        self.player_angle = random.uniform(0, math.pi * 2)
        self.player_speed = PLAYER_SPEED_MULT
        self.whiten_alpha = 0.0
        self.invert_active = False
        self.post_invert_alpha = 0.0
        self.dima_visible = False
        self.shards = []
        
        # Рассчитать позицию Димы (слева от Сергея)
        boss_pos = self.app.scene.boss_pos if hasattr(self.app.scene, 'boss_pos') else pygame.Vector2(0, 0)
        self.dima_pos = boss_pos + pygame.Vector2(-80, 0)
        
    def update(self, dt: float, current_time: float):
        """Обновить состояние эффекта."""
        if self.phase == "done":
            return
            
        self.phase_time = current_time - self.start_time
        
        # Определить текущую фазу по времени
        time_to_drop = self.drop_time - self.phase_time
        
        if self.phase == "waiting":
            # Фаза ожидания: музыка играет, игрок мчится
            if time_to_drop <= PRE_DROP_APPEAR_DELAY:
                self.phase = "pre_shatter"
                self.dima_visible = True
            # Игрок продолжает мчаться
            
        elif self.phase == "pre_shatter":
            # За 0.1 сек до дропа - всё становится белым
            if time_to_drop <= PRE_DROP_WHITEN_DELAY:
                self.phase = "white_flash"
                self.whiten_alpha = 1.0
            # Димаすでに видим
            
        elif self.phase == "white_flash":
            # В момент дропа - инверсия
            if time_to_drop <= 0:
                self.phase = "invert"
                self.invert_active = True
                self.whiten_alpha = 1.0
                
        elif self.phase == "invert":
            # Инверсия длится 0.2 сек
            if self.phase_time - (self.drop_time) >= INVERT_DURATION:
                self.phase = "post_invert"
                self.invert_active = False
                self.post_invert_alpha = 1.0
                
        elif self.phase == "post_invert":
            # После инверсии - плавное затухание белого
            self.post_invert_alpha = max(0.0, self.post_invert_alpha - dt * 2.0)
            if self.post_invert_alpha <= 0.01:
                self.post_invert_alpha = 0.0
                # Через 0.5 сек после дропа - рассыпание Сергея
                if self.phase_time >= self.drop_time + SHATTER_DELAY:
                    self.phase = "shattering"
                    self._create_shards()
                    
        elif self.phase == "shattering":
            # Двигаем осколки
            for shard in self.shards:
                shard["life"] -= dt
                shard["x"] += shard["vx"] * dt
                shard["y"] += shard["vy"] * dt
                shard["rot"] += shard["vr"] * dt
                shard["vy"] += 200.0 * dt  # гравитация осколков
            # Оставаться в этой фазе вечно (пока не выйдет игрок)
            
        if self.phase == "done":
            return
            
    def _create_shards(self):
        """Создать осколки Сергея."""
        boss_pos = self.app.scene.boss_pos if hasattr(self.app.scene, 'boss_pos') else pygame.Vector2(0, 0)
        
        # Попробовать получить спрайт Сергея для создания осколков
        sergey_surf = None
        try:
            if hasattr(self.app.scene, 'app') and hasattr(self.app.scene.app, 'assets'):
                assets = self.app.scene.app.assets
                sergey_surf = assets.sergey.get("chill2") or assets.sergey.get("tryingnottolaugh")
        except Exception:
            pass
        
        if sergey_surf is None:
            # Создать простой прямоугольный осколок
            sergey_surf = pygame.Surface((60, 90), pygame.SRCALPHA)
            sergey_surf.fill((200, 50, 50, 255))
        
        shard_count = 40
        for i in range(shard_count):
            # Создать осколок из частей спрайта
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(100, 400)
            size = random.uniform(0.3, 1.0)
            
            shard_w = int(sergey_surf.get_width() * size * random.uniform(0.5, 1.0))
            shard_h = int(sergey_surf.get_height() * size * random.uniform(0.5, 1.0))
            
            if shard_w > 5 and shard_h > 5:
                shard_surf = get_smooth_scaled(sergey_surf, (shard_w, shard_h))
                if shard_surf is None:
                    shard_surf = pygame.Surface((shard_w, shard_h), pygame.SRCALPHA)
                    shard_surf.fill((180, 40, 40, 200))
            else:
                shard_surf = pygame.Surface((max(5, shard_w), max(5, shard_h)), pygame.SRCALPHA)
                shard_surf.fill((180, 40, 40, 200))
            
            self.shards.append({
                "x": boss_pos.x + random.uniform(-30, 30),
                "y": boss_pos.y + random.uniform(-50, 30),
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed - 100,
                "rot": random.uniform(0, math.pi * 2),
                "vr": random.uniform(-5, 5),
                "surface": shard_surf,
                "life": float('inf'),  # не исчезают
                "alpha": 255,
            })
    
    def get_player_target_pos(self) -> pygame.Vector2:
        """Позиция, куда должен двигаться игрок для эффекта мчащегося."""
        if not hasattr(self.app.scene, 'boss_pos'):
            return pygame.Vector2(0, 0)
            
        boss_pos = self.app.scene.boss_pos
        
        # Игрок движется по кругу вокруг Сергея с большой скоростью
        self.player_angle += self.player_speed * 0.15 * 60 / 1000  # угловая скорость
        radius = 200 + math.sin(self.player_angle * 0.5) * 50  # небольшая вариация радиуса
        
        target = boss_pos + pygame.Vector2(
            math.cos(self.player_angle) * radius,
            math.sin(self.player_angle) * radius
        )
        return target
    
    def draw_overlay(self, surf: pygame.Surface):
        """Рисовать эффекты поверх экрана."""
        if self.phase == "done":
            return
            
        # Белый оверлей
        if self.whiten_alpha > 0.01:
            alpha = int(self.whiten_alpha * 255)
            white_surf = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            white_surf.fill((255, 255, 255, alpha))
            surf.blit(white_surf, (0, 0))
        
        # После инверсии - держим белый фон
        if self.post_invert_alpha > 0.01 and self.phase in ("post_invert", "shattering"):
            alpha = int(self.post_invert_alpha * 255)
            white_surf = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            white_surf.fill((255, 255, 255, alpha))
            surf.blit(white_surf, (0, 0))
        
        # Рисуем осколки Сергея
        if self.phase in ("shattering", "done") and self.shards:
            for shard in self.shards:
                if shard["surface"] is not None:
                    # Рисуем осколок с вращением
                    rotated = pygame.transform.rotate(shard["surface"], math.degrees(shard["rot"]))
                    shard_rect = rotated.get_rect(center=(
                        int(shard["x"]), int(shard["y"])
                    ))
                    
                    # Преобразуем мировые координаты в экранные
                    try:
                        camera = self.app.scene.camera
                        screen_pos = camera.world_to_screen(pygame.Vector2(shard["x"], shard["y"]))
                        shard_rect.center = screen_pos
                    except Exception:
                        pass
                    
                    # Чёрные осколки на белом фоне
                    if self.whiten_alpha > 0.5 or self.post_invert_alpha > 0.5:
                        # Инвертируем цвета осколка для контраста
                        black_surf = pygame.Surface(rotated.get_size(), pygame.SRCALPHA)
                        black_surf.fill((0, 0, 0, 200))
                        surf.blit(black_surf, shard_rect.topleft)
                    else:
                        surf.blit(rotated, shard_rect.topleft)
        
        # Рисуем Диму рядом с Сергеем (если видим)
        if self.dima_visible and self.phase in ("pre_shatter", "white_flash", "invert", "post_invert", "shattering"):
            try:
                camera = self.app.scene.camera
                dima_screen_pos = camera.world_to_screen(self.dima_pos)
                
                # Рисуем простой спрайт Димы (прямоугольник как заглушка)
                dima_surf = pygame.Surface((40, 80), pygame.SRCALPHA)
                dima_surf.fill((100, 150, 255, 200))
                
                # Если есть реальный спрайт в ассетах
                if hasattr(self.app.scene, 'app') and hasattr(self.app.scene.app, 'assets'):
                    assets = self.app.scene.app.assets
                    dima_real = assets.dimasbotyara.get("stand") if hasattr(assets, 'dimasbotyara') else None
                    if dima_real is not None:
                        dima_surf = get_smooth_scaled(dima_real, (40, 80))
                
                screen_pos = (dima_screen_pos[0] - 20, dima_screen_pos[1] - 40)
                if self.whiten_alpha > 0.5 or self.post_invert_alpha > 0.5:
                    black_surf = pygame.Surface(dima_surf.get_size(), pygame.SRCALPHA)
                    black_surf.fill((0, 0, 0, 200))
                    surf.blit(black_surf, screen_pos)
                else:
                    surf.blit(dima_surf, screen_pos)
            except Exception:
                pass
