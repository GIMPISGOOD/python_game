import pygame
import random
import math
import sys
from typing import List, Dict, Tuple, Optional
from config import *
from utils import _collides_with_obstacles, get_custom_font, load_prefs, save_prefs
from assets import AssetManager
from ui import MainMenu, InGameMenu
from entities import Player, Enemy, Obstacle, PowerUp, Particle, EnemyAlt
from world import (SmoothCamera, draw_tiled_background, draw_minimap,
                   generate_chunk_obstacles, get_visible_chunks)
from subtitle import SubtitleManager

class Game:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("追逐游戏 BY WANG 27")
        self.clock = pygame.time.Clock()
        self.font = get_custom_font(22)
        self.big_font = get_custom_font(36)

        self.assets = AssetManager("assets")
        self.assets.load_all()

        self.player_img = self.assets.get_image('player')
        self.enemy_img = self.assets.get_image('enemy')
        imgs = self.assets.get_images_with_prefix('wall')
        if not imgs:
            imgs = [self.assets.get_image('wall')]
        self.wall_imgs = imgs
        self.bg_tile = self.assets.bg_tile
        self.sound_mgr = self.assets

        prefs = load_prefs()
        settings = prefs.get("settings", {})
        self.opt_player_speed = settings.get("player_speed", DEFAULT_PLAYER_SPEED)
        self.opt_enemy_speed = settings.get("enemy_speed", DEFAULT_ENEMY_SPEED)
        self.opt_win_score = settings.get("win_score", DEFAULT_WIN_SCORE)
        self.opt_game_time = settings.get("game_time", DEFAULT_GAME_TIME)
        self.music_volume = settings.get("music_volume", DEFAULT_MUSIC_VOLUME)
        self.sfx_volume = settings.get("sfx_volume", DEFAULT_SFX_VOLUME)
        self.high_scores = prefs.get("high_scores", [])

        pygame.mixer.music.set_volume(self.music_volume)

        self.player: Optional[Player] = None
        self.enemy: Optional[Enemy] = None
        self.obstacles: Dict[Tuple[int, int], List[Obstacle]] = {}
        self._obstacles_flat: List[Obstacle] = []
        self._obstacles_dirty = True
        self._last_difficulty_for_chunks = 1.0
        self.powerups: List[PowerUp] = []
        self.particles: List[Particle] = []
        self.score = 0
        self.elapsed_time = 0.0
        self.game_over = False
        self.victory = False
        self.paused = False
        self.camera = SmoothCamera(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.subtitle_manager = SubtitleManager("subtitles/subtitles.json", "fonts")
        self.time_freeze_end = 0.0
        self.difficulty_multiplier = 1.0
        self.warning_cooldown = 0.0

        self.state = "main_menu"
        self.main_menu = MainMenu(self)
        self.in_game_menu = InGameMenu(self)

    def save_settings(self):
        data = {
            "high_scores": self.high_scores,
            "settings": {
                "player_speed": self.opt_player_speed,
                "enemy_speed": self.opt_enemy_speed,
                "win_score": self.opt_win_score,
                "game_time": self.opt_game_time,
                "music_volume": self.music_volume,
                "sfx_volume": self.sfx_volume,
            },
        }
        save_prefs(data)

    def start_new_game(self):
        self.state = "playing"
        self.game_over = False
        self.victory = False
        self.paused = False
        self.score = 0
        self.elapsed_time = 0.0
        self.player = Player(0, 0, self.player_img, self.opt_player_speed)
        self.enemy = Enemy(200, 200, self.enemy_img, self.opt_enemy_speed)
        self.player.speed_boost_end = 0.0
        self.player.invisible_end = 0.0
        self.player.shield_active = False
        self.player.shield_end = 0.0
        self.enemy.slow_end = 0.0
        self.enemy.frozen_end = 0.0
        self.enemy._path.clear()
        self.enemy._last_target = None
        self.time_freeze_end = 0.0
        self.particles.clear()
        self.camera = SmoothCamera(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.obstacles.clear()
        self._obstacles_flat.clear()
        self._obstacles_dirty = True
        self._last_difficulty_for_chunks = 1.0
        self.powerups.clear()
        self.subtitle_manager = SubtitleManager("subtitles/subtitles.json", "fonts")
        self.refresh_chunks(force=True)
        self.regenerate_powerups()
        self.extra_enemies = []
        self.spawned_level = 0          # 已经触发了多少次“30分生成”

    def return_to_main_menu(self):
        self.state = "main_menu"
        self.player = None
        self.enemy = None
        self.obstacles.clear()
        self._obstacles_flat.clear()
        self.powerups.clear()
        self.particles.clear()
        self.game_over = False
        self.paused = False
        self.in_game_menu.visible = False
        pygame.mixer.music.play(-1)

    def show_main_menu(self):
        self.main_menu.show_settings = False

    def handle_events(self):
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        if self.state == "main_menu":
            self.main_menu.handle_events(events)
        elif self.state == "playing":
            for event in events:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.in_game_menu.toggle()
                    if event.key == pygame.K_p:
                        self.paused = not self.paused
                    if self.game_over and event.key == pygame.K_r:
                        self.start_new_game()
            self.in_game_menu.handle_events(events)

    def update(self, dt):
        if self.state == "main_menu":
            self.main_menu.update(dt)
            return
        if self.state != "playing" or self.game_over or self.paused or self.in_game_menu.visible:
            return

        current_time = pygame.time.get_ticks() / 1000.0
        self.elapsed_time += dt

        if self.score >= self.opt_win_score:
            self.end_game(True)
            return
        if self.elapsed_time >= self.opt_game_time:
            self.end_game(False)
            return

        self.difficulty_multiplier = 1.0 + self.elapsed_time / 60.0 + self.score * 0.1
        self.difficulty_multiplier = min(self.difficulty_multiplier, 2.5)

        if abs(self.difficulty_multiplier - self._last_difficulty_for_chunks) > 0.3:
            self.obstacles.clear()
            self._obstacles_dirty = True
            self._last_difficulty_for_chunks = self.difficulty_multiplier

        self.clear_distant_powerups()
        obstacles = self.get_all_obstacles()
        if self.player is None or self.enemy is None:
            return
        keys = pygame.key.get_pressed()
        self.player.update(dt, keys, obstacles, current_time)
        self.enemy.update(dt, self.player, obstacles, self.difficulty_multiplier, current_time)
        for e in self.extra_enemies:
            e.update(dt, self.player, obstacles, self.difficulty_multiplier, current_time)
        new_powerups = []
        for p in self.powerups:
            if math.hypot(self.player.x - p.x, self.player.y - p.y) < self.player.radius + p.radius:
                self.score += 1 if p.type != POWERUP_POINT else 2
                self.spawn_particles(p.x, p.y, (255, 255, 100))
                self._play_sound(f'pickup_{p.type}')

                if p.type == POWERUP_SPEED:
                    self.player.speed_boost_end = current_time + BOOST_DURATION

                elif p.type == POWERUP_SLOW:
                    self.enemy.slow_end = current_time + SLOW_DURATION
                    for e in self.extra_enemies:
                        e.slow_end = current_time + SLOW_DURATION

                elif p.type == POWERUP_TRAP:
                    self.enemy.frozen_end = current_time + TRAP_DURATION
                    for e in self.extra_enemies:
                        e.frozen_end = current_time + TRAP_DURATION
                    self.camera.add_shake(8, 0.3)

                elif p.type == POWERUP_INVISIBLE:
                    self.player.invisible_end = current_time + INVISIBLE_DURATION

                elif p.type == POWERUP_TELEPORT:
                    angle = random.uniform(0, 2 * math.pi)
                    dist = random.randint(400, 700)
                    self.enemy.x = self.player.x + dist * math.cos(angle)
                    self.enemy.y = self.player.y + dist * math.sin(angle)
                    self.spawn_particles(self.enemy.x, self.enemy.y, (100, 100, 255), 10)
                    for _ in range(12):
                        vx = random.uniform(-30, 30)
                        vy = random.uniform(-180, -60)
                        self.particles.append(Particle(
                            self.enemy.x, self.enemy.y,
                            (150, 150, 255), (vx, vy), 0.8
                        ))

                elif p.type == POWERUP_TIMEFREEZE:
                    self.time_freeze_end = current_time + TIME_FREEZE_DURATION
                    self.enemy.frozen_end = current_time + TIME_FREEZE_DURATION
                    for e in self.extra_enemies:
                        e.frozen_end = current_time + TIME_FREEZE_DURATION
                    self.spawn_particles(self.player.x, self.player.y, (0, 0, 255), 15)

                elif p.type == POWERUP_SHIELD:
                    self.player.shield_active = True
                    self.player.shield_end = current_time + SHIELD_DURATION
                continue
            new_powerups.append(p)
        self.powerups = new_powerups
        while self.score >= 30 * (self.spawned_level + 1):
            self._spawn_extra_enemy()
            self.spawned_level += 1

        if len(self.powerups) < NUM_POWERUPS:
            self.regenerate_powerups()

        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]

        if self.player.collide_with_enemy(self.enemy):
            if self.player.shield_active and current_time < self.player.shield_end:
                self.player.shield_active = False
                self.spawn_particles(self.player.x, self.player.y, (255, 255, 0), 10)
                self.camera.add_shake(5, 0.2)
            else:
                self.end_game(False)
        for e in self.extra_enemies:
            if self.player.collide_with_enemy(e):
                if self.player.shield_active and current_time < self.player.shield_end:
                    self.player.shield_active = False
                    self.spawn_particles(self.player.x, self.player.y, (255, 255, 0), 10)
                    self.camera.add_shake(5, 0.2)
                # 可选：撞掉额外敌人后是否移除它？这里选择不移除。
                    break
                else:
                    self.end_game(False)
                    return

        self.camera.update(self.player.x, self.player.y, dt)
        self.refresh_chunks()
        self.subtitle_manager.update(dt, self.elapsed_time)

        min_dist = math.hypot(self.player.x - self.enemy.x, self.player.y - self.enemy.y)
        for e in self.extra_enemies:
            d = math.hypot(self.player.x - e.x, self.player.y - e.y)
            if d < min_dist:
                min_dist = d

        if min_dist < 150 and current_time - self.warning_cooldown > 1.0:
            self._play_sound('warning')
            self.warning_cooldown = current_time

    def refresh_chunks(self, force=False):
        if not self.player:
            return
        cx_range = get_visible_chunks(self.camera.x, self.camera.y, SCREEN_WIDTH, SCREEN_HEIGHT)
        needed = set((cx, cy) for cx in range(cx_range[0], cx_range[1]) for cy in range(cx_range[2], cx_range[3]))
        removed = False
        for key in list(self.obstacles):
            if key not in needed:
                del self.obstacles[key]
                removed = True
        extra = int(self.difficulty_multiplier * 2)
        added = False
        for cx, cy in needed:
            if (cx, cy) not in self.obstacles:
                self.obstacles[(cx, cy)] = generate_chunk_obstacles(cx, cy, self.wall_imgs, extra_density=extra)
                added = True
        if removed or added or force:
            self._obstacles_dirty = True

    def rebuild_flat_obstacles(self):
        self._obstacles_flat = [obs for lst in self.obstacles.values() for obs in lst]
        self._obstacles_dirty = False

    def get_all_obstacles(self):
        if self._obstacles_dirty:
            self.rebuild_flat_obstacles()
        return self._obstacles_flat

    def regenerate_powerups(self):
        if not self.player:
            return
        needed = NUM_POWERUPS - len(self.powerups)
        if needed <= 0:
            return
        spawn_radius = 800
        attempts = 0
        max_attempts = needed * 15
        while needed > 0 and attempts < max_attempts:
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(100, spawn_radius)
            x = self.player.x + dist * math.cos(angle)
            y = self.player.y + dist * math.sin(angle)
            if not _collides_with_obstacles(x, y, 15, self.get_all_obstacles()):
                typ = random.choices(list(POWERUP_WEIGHTS.keys()), weights=list(POWERUP_WEIGHTS.values()))[0]
                img = self.assets.get_image(typ)
                self.powerups.append(PowerUp(x, y, img, typ))
                needed -= 1
            attempts += 1
    def _spawn_extra_enemy(self):
        """在玩家周围随机位置生成一个使用不同AI的敌人"""
        import random, math

        assert self.player is not None and self.enemy is not None
        for _ in range(50):
            angle = random.uniform(0, 2 * math.pi)
            dist = random.uniform(400, 700)
            x = self.player.x + math.cos(angle) * dist
            y = self.player.y + math.sin(angle) * dist
            if not _collides_with_obstacles(x, y, self.enemy.radius, self.get_all_obstacles()):
                e = EnemyAlt(x, y, self.enemy_img, self.opt_enemy_speed)
                self.extra_enemies.append(e)
                return
    # 实在找不到位置就放在远处不障碍的地方
        e = EnemyAlt(self.player.x + 500, self.player.y, self.enemy_img, self.opt_enemy_speed)
        self.extra_enemies.append(e)

    def clear_distant_powerups(self):
        if not self.player:
            return
        max_dist = POWERUP_MAX_DIST
        self.powerups = [p for p in self.powerups if math.hypot(p.x - self.player.x, p.y - self.player.y) < max_dist]

    def spawn_particles(self, x, y, color, count=6):
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(50, 150)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            self.particles.append(Particle(x, y, color, (vx, vy), 0.5))

    def end_game(self, victory: bool):
        self.game_over = True
        self.victory = victory
        if victory:
            self._play_sound('victory')
        else:
            self._play_sound('gameover')
        self._update_high_scores()

    def _play_sound(self, name):
        snd = self.sound_mgr.get_sound(name)
        if snd:
            snd.set_volume(self.sfx_volume)
            snd.play()

    def _update_high_scores(self):
        self.high_scores.append(self.score)
        self.high_scores = sorted(self.high_scores, reverse=True)[:5]
        self.save_settings()

    def draw(self):
        if self.state == "main_menu":
            self.main_menu.draw(self.screen)
            pygame.display.flip()
            return

        if self.player is None or self.enemy is None:
            return

        draw_tiled_background(self.screen, self.camera, self.bg_tile)
        obstacles = self.get_all_obstacles()
        for obs in obstacles:
            obs.draw(self.screen, self.camera)
        for p in self.powerups:
            p.draw(self.screen, self.camera)
        self.player.draw(self.screen, self.camera)
        self.enemy.draw(self.screen, self.camera)
        for e in self.extra_enemies:
            e.draw(self.screen, self.camera)

        current_time = pygame.time.get_ticks() / 1000.0
        if self.player.shield_active and current_time < self.player.shield_end:
            player_pos = self.camera.apply_point((self.player.x, self.player.y))
            ring_radius = 35
            num_particles = 12
            rotation_speed = 3.0
            angle_offset = current_time * rotation_speed
            for i in range(num_particles):
                angle = angle_offset + i * 2 * math.pi / num_particles
                px = player_pos[0] + ring_radius * math.cos(angle)
                py = player_pos[1] + ring_radius * math.sin(angle)
                pygame.draw.circle(self.screen, (255, 215, 0), (int(px), int(py)), 3)

        for p in self.particles:
            p.draw(self.screen, self.camera)

        remaining = max(0, self.opt_game_time - self.elapsed_time)
        score_text = self.font.render(f"得分: {self.score}/{self.opt_win_score}", True, (255, 255, 255))
        time_text = self.font.render(f"时间: {int(remaining)}s", True, (255, 255, 255))
        diff_text = self.font.render(f"难度: {self.difficulty_multiplier:.1f}x", True, (200, 200, 100))
        self.screen.blit(score_text, (10, 10))
        self.screen.blit(time_text, (10, 35))
        self.screen.blit(diff_text, (10, 60))

        effect_strs = []
        if current_time < self.player.speed_boost_end:
            effect_strs.append("加速")
        if current_time < self.player.invisible_end:
            effect_strs.append("隐身")
        if self.player.shield_active and current_time < self.player.shield_end:
            effect_strs.append("护盾")
        if current_time < self.enemy.slow_end:
            effect_strs.append("敌人减速")
        if current_time < self.enemy.frozen_end:
            effect_strs.append("敌人冻结")
        if current_time < self.time_freeze_end:
            effect_strs.append("时间冻结")
        if effect_strs:
            eff_text = self.font.render(" | ".join(effect_strs), True, (200, 200, 50))
            self.screen.blit(eff_text, (10, 85))
        if current_time < self.player.speed_boost_end:
            bar_width = 100
            progress = (self.player.speed_boost_end - current_time) / BOOST_DURATION
            pygame.draw.rect(self.screen, (50, 50, 50), (10, 110, bar_width, 8))
            pygame.draw.rect(self.screen, (0, 255, 0), (10, 110, int(bar_width * progress), 8))

        draw_minimap(self.screen, self, obstacles)
        dist = math.hypot(self.player.x - self.enemy.x, self.player.y - self.enemy.y)
        dist_text = self.font.render(f"距离: {int(dist)}", True, (255, 255, 255))
        self.screen.blit(dist_text, (10, 125))

        if not self.game_over and not self.in_game_menu.visible and not self.paused:
            self.subtitle_manager.draw(self.screen, self.elapsed_time)

        if current_time < self.time_freeze_end:
            freeze_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            freeze_overlay.fill((128, 128, 128, 100))  # 灰色半透明，可调整 alpha
            self.screen.blit(freeze_overlay, (0, 0))
            
        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            msg = "胜利！你逃脱了！" if self.victory else "失败！被抓住了！"
            text = self.big_font.render(msg, True, (255, 255, 0))
            rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40))
            self.screen.blit(text, rect)
            if self.high_scores:
                high_text = self.font.render(f"最高分: {max(self.high_scores)}", True, (255, 255, 255))
                self.screen.blit(high_text, (SCREEN_WIDTH // 2 - high_text.get_width() // 2, SCREEN_HEIGHT // 2))
            restart_text = self.font.render("按 ESC 重新开始", True, (200, 200, 200))
            self.screen.blit(restart_text, restart_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 40)))

        if self.paused and not self.game_over and not self.in_game_menu.visible:
            pause_text = self.big_font.render("暂停", True, (255, 255, 255))
            self.screen.blit(pause_text, pause_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)))

        self.in_game_menu.draw(self.screen)
        pygame.display.flip()

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            self.handle_events()
            self.update(dt)
            self.draw()