import pygame
import math
import random
from typing import List, Optional, Tuple
from config import *
from utils import _collides_with_obstacles, a_star_path

class GameObject:
    def __init__(self, x, y, image, radius=COLLIDE_RADIUS):
        self.x = x
        self.y = y
        self.image = image
        self.radius = radius
        self.rect = image.get_rect(center=(x, y)) if image else pygame.Rect(x - radius, y - radius, 2 * radius, 2 * radius)

    def update_rect(self):
        if self.image:
            self.rect.center = (self.x, self.y)
        else:
            self.rect.centerx = self.x
            self.rect.centery = self.y

    def draw(self, screen, camera):
        if self.image:
            screen.blit(self.image, camera.apply(self))
        else:
            pos = camera.apply_point((self.x, self.y))
            pygame.draw.circle(screen, (255, 0, 0), (int(pos[0]), int(pos[1])), self.radius, 2)


class Player(GameObject):
    def __init__(self, x, y, image, base_speed):
        super().__init__(x, y, image)
        self.base_speed = base_speed
        self.current_speed = base_speed
        self.speed_boost_end = 0.0
        self.invisible_end = 0.0
        self.shield_active = False
        self.shield_end = 0.0
        self.last_pos = (x, y)

    def update(self, dt, keys, obstacles, current_time):
        self.current_speed = self.base_speed * PLAYER_BOOST_FACTOR if current_time < self.speed_boost_end else self.base_speed

        dx, dy = 0, 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: dx = -1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx = 1
        if keys[pygame.K_UP] or keys[pygame.K_w]: dy = -1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: dy = 1
        if dx != 0 or dy != 0:
            norm = math.hypot(dx, dy)
            dx, dy = dx / norm, dy / norm

        new_x = self.x + dx * self.current_speed * dt
        new_y = self.y + dy * self.current_speed * dt
        if not _collides_with_obstacles(new_x, new_y, self.radius, obstacles):
            self.x, self.y = new_x, new_y
        else:
            if not _collides_with_obstacles(new_x, self.y, self.radius, obstacles):
                self.x = new_x
            if not _collides_with_obstacles(self.x, new_y, self.radius, obstacles):
                self.y = new_y
        self.last_pos = (self.x, self.y)
        self.update_rect()

    def get_velocity(self) -> Tuple[float, float]:
        dx = self.x - self.last_pos[0]
        dy = self.y - self.last_pos[1]
        length = math.hypot(dx, dy)
        if length < 0.001:
            return (0.0, 0.0)
        return (dx / length, dy / length)

    def collide_with_enemy(self, enemy: 'Enemy') -> bool:
        return math.hypot(self.x - enemy.x, self.y - enemy.y) < self.radius + enemy.radius


class Enemy(GameObject):
    def __init__(self, x, y, image, base_speed):
        super().__init__(x, y, image)
        self.base_speed = base_speed
        self.current_speed = base_speed
        self.slow_end = 0.0
        self.frozen_end = 0.0
        self._path: List[Tuple[float, float]] = []
        self._last_target: Optional[Tuple[float, float]] = None

    def update(self, dt, player: Player, obstacles, difficulty, current_time):
        self.current_speed = self.base_speed * difficulty
        if current_time < self.slow_end:
            self.current_speed *= ENEMY_SLOW_FACTOR
        if current_time < self.frozen_end:
            return

        vx, vy = player.get_velocity()
        lookahead = 0.3
        pred_x = player.x + vx * player.current_speed * lookahead
        pred_y = player.y + vy * player.current_speed * lookahead
        target = (pred_x, pred_y)

        need_repath = True
        if self._last_target:
            if math.hypot(target[0] - self._last_target[0], target[1] - self._last_target[1]) < ASTAR_REPATH_DIST:
                if self._path and len(self._path) > 0:
                    need_repath = False
        if need_repath:
            path = a_star_path((self.x, self.y), target, obstacles, ASTAR_CELL_SIZE)
            if path:
                self._path = path
            else:
                self._path = []
            self._last_target = target

        moved = False
        if self._path:
            waypoint = self._path[0]
            dx = waypoint[0] - self.x
            dy = waypoint[1] - self.y
            dist = math.hypot(dx, dy)
            if dist < ASTAR_WAYPOINT_RADIUS:
                self._path.pop(0)
                if self._path:
                    waypoint = self._path[0]
                    dx = waypoint[0] - self.x
                    dy = waypoint[1] - self.y
                    dist = math.hypot(dx, dy)
                else:
                    return
            if dist > 0:
                dx /= dist
                dy /= dist
                step = self.current_speed * dt
                new_x = self.x + dx * step
                new_y = self.y + dy * step
                if not _collides_with_obstacles(new_x, new_y, self.radius, obstacles):
                    self.x, self.y = new_x, new_y
                else:
                    if not _collides_with_obstacles(new_x, self.y, self.radius, obstacles):
                        self.x = new_x
                    if not _collides_with_obstacles(self.x, new_y, self.radius, obstacles):
                        self.y = new_y
                moved = True

        if not moved:
            if current_time < player.invisible_end:
                dx = random.uniform(-1, 1)
                dy = random.uniform(-1, 1)
                length = math.hypot(dx, dy)
                if length > 0:
                    dx /= length
                    dy /= length
                new_x = self.x + dx * self.current_speed * dt * 0.5
                new_y = self.y + dy * self.current_speed * dt * 0.5
            else:
                dx = target[0] - self.x
                dy = target[1] - self.y
                length = math.hypot(dx, dy)
                if length > 0:
                    dx /= length
                    dy /= length
                best_x, best_y = self.x, self.y
                for offset_angle in [0, -50, 50, -100, 100]:
                    ang = math.atan2(dy, dx) + math.radians(offset_angle)
                    test_x = self.x + math.cos(ang) * self.current_speed * dt
                    test_y = self.y + math.sin(ang) * self.current_speed * dt
                    if not _collides_with_obstacles(test_x, test_y, self.radius, obstacles):
                        best_x, best_y = test_x, test_y
                        break
                new_x, new_y = best_x, best_y
            if not _collides_with_obstacles(new_x, new_y, self.radius, obstacles):
                self.x, self.y = new_x, new_y
            else:
                if not _collides_with_obstacles(new_x, self.y, self.radius, obstacles):
                    self.x = new_x
                if not _collides_with_obstacles(self.x, new_y, self.radius, obstacles):
                    self.y = new_y
        self.update_rect()


class Obstacle(GameObject):
    def __init__(self, x, y, image):
        super().__init__(x, y, image)


class PowerUp(GameObject):
    def __init__(self, x, y, image, power_type):
        super().__init__(x, y, image, radius=15)
        self.type = power_type


class Particle:
    def __init__(self, x, y, color, velocity, lifetime):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.alive = True

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.alive = False

    def draw(self, screen, camera):
        pos = camera.apply_point((self.x, self.y))
        alpha = max(0, int(255 * self.lifetime / self.max_lifetime))
        size = 4
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        s.fill((*self.color, alpha))
        screen.blit(s, (pos[0] - size // 2, pos[1] - size // 2))

# 在 entities.py 末尾添加（import math, random 已在文件头部）

class EnemyAlt(Enemy):
    def update(self, dt, player, obstacles, difficulty, current_time):
        # 速度处理（与原敌人相同）
        self.current_speed = self.base_speed * difficulty
        if current_time < self.slow_end:
            self.current_speed *= ENEMY_SLOW_FACTOR
        if current_time < self.frozen_end:
            return

        # 直接瞄准玩家当前位置（不预测）
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy)
        if dist > 0:
            dx /= dist
            dy /= dist

        step = self.current_speed * dt
        new_x = self.x + dx * step
        new_y = self.y + dy * step

        # 尝试移动，遇障先尝试单轴滑动，不行就随机试探几个方向
        if not _collides_with_obstacles(new_x, new_y, self.radius, obstacles):
            self.x, self.y = new_x, new_y
        else:
            moved = False
            if not _collides_with_obstacles(new_x, self.y, self.radius, obstacles):
                self.x = new_x
                moved = True
            if not _collides_with_obstacles(self.x, new_y, self.radius, obstacles):
                self.y = new_y
                moved = True
            if not moved:
                # 随机尝试8个方向
                for _ in range(8):
                    angle = random.uniform(0, 2 * math.pi)
                    test_x = self.x + math.cos(angle) * step
                    test_y = self.y + math.sin(angle) * step
                    if not _collides_with_obstacles(test_x, test_y, self.radius, obstacles):
                        self.x, self.y = test_x, test_y
                        break

        self.update_rect()