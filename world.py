import pygame
import random
import math
from typing import List, Tuple
from config import *
from entities import Obstacle

def generate_chunk_obstacles(chunk_cx, chunk_cy, wall_images, seed_base=42, extra_density=0):
    rng = random.Random(seed_base + chunk_cx * 73856093 + chunk_cy * 19349663)
    obstacles = []
    target_count = OBSTACLES_PER_CHUNK + extra_density
    attempts = 0
    while len(obstacles) < target_count and attempts < 200:
        x = rng.uniform(chunk_cx * CHUNK_SIZE, (chunk_cx + 1) * CHUNK_SIZE)
        y = rng.uniform(chunk_cy * CHUNK_SIZE, (chunk_cy + 1) * CHUNK_SIZE)
        too_close = any(math.hypot(obs.x - x, obs.y - y) < 80 for obs in obstacles)
        if not too_close:
            img = rng.choice(wall_images)
            obstacles.append(Obstacle(x, y, img))
        attempts += 1
    return obstacles

def get_visible_chunks(camera_x, camera_y, view_w, view_h):
    margin = 200
    left = camera_x - margin
    right = camera_x + view_w + margin
    top = camera_y - margin
    bottom = camera_y + view_h + margin
    start_cx = int(left // CHUNK_SIZE)
    end_cx = int(right // CHUNK_SIZE) + 1
    start_cy = int(top // CHUNK_SIZE)
    end_cy = int(bottom // CHUNK_SIZE) + 1
    return (start_cx, end_cx, start_cy, end_cy)


class SmoothCamera:
    def __init__(self, width, height, smooth_factor=CAMERA_SMOOTH):
        self.width = width
        self.height = height
        self.x = 0.0
        self.y = 0.0
        self.smooth = smooth_factor
        self.shake_intensity = 0
        self.shake_duration = 0.0

    def add_shake(self, intensity, duration):
        self.shake_intensity = intensity
        self.shake_duration = duration

    def update(self, target_x, target_y, dt):
        target_cam_x = target_x - self.width // 2
        target_cam_y = target_y - self.height // 2
        self.x += (target_cam_x - self.x) * self.smooth
        self.y += (target_cam_y - self.y) * self.smooth
        if self.shake_duration > 0:
            self.shake_duration -= dt
            if self.shake_duration <= 0:
                self.shake_intensity = 0

    def apply(self, obj):
        dx = random.uniform(-self.shake_intensity, self.shake_intensity) if self.shake_duration > 0 else 0
        dy = random.uniform(-self.shake_intensity, self.shake_intensity) if self.shake_duration > 0 else 0
        return obj.rect.move(-int(self.x) + dx, -int(self.y) + dy)

    def apply_point(self, point):
        dx = random.uniform(-self.shake_intensity, self.shake_intensity) if self.shake_duration > 0 else 0
        dy = random.uniform(-self.shake_intensity, self.shake_intensity) if self.shake_duration > 0 else 0
        return (point[0] - self.x + dx, point[1] - self.y + dy)


def draw_tiled_background(screen, camera, tile_surf):
    if tile_surf is None:
        screen.fill((40, 40, 60))
        return
    tile_w, tile_h = tile_surf.get_size()
    offset_x = camera.x % tile_w
    offset_y = camera.y % tile_h
    start_x = -tile_w + int(offset_x)
    start_y = -tile_h + int(offset_y)
    for y in range(start_y, SCREEN_HEIGHT + tile_h, tile_h):
        for x in range(start_x, SCREEN_WIDTH + tile_w, tile_w):
            screen.blit(tile_surf, (x - int(offset_x), y - int(offset_y)))


def draw_minimap(screen, game, obstacles):
    map_w, map_h = 260, 220
    map_surf = pygame.Surface((map_w, map_h), pygame.SRCALPHA)
    map_surf.fill((0, 0, 0, 100))
    scale = 0.08
    cx, cy = game.player.x, game.player.y

    for obs in obstacles:
        dx = (obs.x - cx) * scale
        dy = (obs.y - cy) * scale
        if -map_w / 2 < dx < map_w / 2 and -map_h / 2 < dy < map_h / 2:
            pygame.draw.circle(map_surf, (100, 100, 100),
                               (int(map_w // 2 + dx), int(map_h // 2 + dy)), 1)
    for p in game.powerups:
        dx = (p.x - cx) * scale
        dy = (p.y - cy) * scale
        if -map_w / 2 < dx < map_w / 2 and -map_h / 2 < dy < map_h / 2:
            color = (255, 255, 0) if p.type == POWERUP_SPEED else (0, 255, 255)
            map_surf.set_at((int(map_w // 2 + dx), int(map_h // 2 + dy)), color)

    dx = (game.enemy.x - cx) * scale
    dy = (game.enemy.y - cy) * scale
    dist = math.hypot(dx, dy)
    if dist > 0:
        angle = math.atan2(dy, dx)
        max_radius = min(map_w // 2 - 3, map_h // 2 - 3)
        if dist > max_radius:
            dx = max_radius * math.cos(angle)
            dy = max_radius * math.sin(angle)
            color = (255, 165, 0)
        else:
            color = (255, 0, 0)
        pygame.draw.circle(map_surf, color, (int(map_w // 2 + dx), int(map_h // 2 + dy)), 3)

    pygame.draw.circle(map_surf, (0, 255, 0), (map_w // 2, map_h // 2), 3)
    if hasattr(game, 'extra_enemies'):
        for e in game.extra_enemies:
            edx = (e.x - cx) * scale
            edy = (e.y - cy) * scale
            edist = math.hypot(edx, edy)
            if edist > 0:
                angle_e = math.atan2(edy, edx)
                max_radius = min(map_w // 2 - 3, map_h // 2 - 3)
                if edist > max_radius:
                    edx = max_radius * math.cos(angle_e)
                    edy = max_radius * math.sin(angle_e)
                    color = (255, 100, 100)  # 额外敌人用不同颜色
                else:
                    color = (200, 50, 50)
                pygame.draw.circle(map_surf, color, (int(map_w // 2 + edx), int(map_h // 2 + edy)), 2)
    screen.blit(map_surf, (SCREEN_WIDTH - 280, 10))