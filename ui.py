import pygame
import sys
from config import *
from utils import get_custom_font

class Button:
    def __init__(self, rect, text, font, normal_img=None, hover_img=None, press_img=None, color=(255,255,255)):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.font = font
        self.color = color
        self.normal_img = normal_img
        self.hover_img = hover_img
        self.press_img = press_img
        self.is_hovered = False
        self.is_pressed = False

    def update_hover(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered:
            self.is_pressed = True
            return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.is_pressed = False
        return False

    def draw(self, screen):
        if self.is_pressed and self.press_img:
            bg = self.press_img
        elif self.is_hovered and self.hover_img:
            bg = self.hover_img
        elif self.normal_img:
            bg = self.normal_img
        else:
            bg = None

        if bg:
            bg = pygame.transform.scale(bg, (self.rect.width, self.rect.height))
            screen.blit(bg, self.rect)
        else:
            color = (100, 200, 100) if self.is_hovered else (200, 200, 200)
            pygame.draw.rect(screen, color, self.rect, border_radius=8)
            pygame.draw.rect(screen, (255, 255, 255), self.rect, 2, border_radius=8)

        text_surf = self.font.render(self.text, True, self.color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)


class Slider:
    def __init__(self, rect, min_val, max_val, initial_val, font, label=""):
        self.rect = pygame.Rect(rect)
        self.min = min_val
        self.max = max_val
        self.val = initial_val
        self.label = label
        self.font = font
        self.handle_rect = pygame.Rect(0, 0, 12, self.rect.height + 4)
        self.dragging = False
        self._update_handle()

    def _update_handle(self):
        ratio = (self.val - self.min) / (self.max - self.min)
        handle_x = self.rect.x + int(ratio * self.rect.width) - self.handle_rect.width // 2
        self.handle_rect.centerx = handle_x
        self.handle_rect.centery = self.rect.centery

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.handle_rect.collidepoint(event.pos) or self.rect.collidepoint(event.pos):
                self.dragging = True
                self._set_from_pos(event.pos[0])
                return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        if event.type == pygame.MOUSEMOTION and self.dragging:
            self._set_from_pos(event.pos[0])
            return True
        return False

    def _set_from_pos(self, mouse_x):
        rel_x = max(self.rect.left, min(mouse_x, self.rect.right))
        ratio = (rel_x - self.rect.left) / self.rect.width
        self.val = self.min + ratio * (self.max - self.min)
        self.val = round(self.val, 2)
        self._update_handle()

    def draw(self, screen):
        pygame.draw.rect(screen, (50, 50, 50), self.rect, border_radius=4)
        fill_ratio = (self.val - self.min) / (self.max - self.min)
        fill_width = int(self.rect.width * fill_ratio)
        if fill_width > 0:
            fill_rect = pygame.Rect(self.rect.left, self.rect.top, fill_width, self.rect.height)
            pygame.draw.rect(screen, (0, 200, 100), fill_rect, border_radius=4)
        pygame.draw.rect(screen, (200, 200, 200), self.handle_rect, border_radius=4)
        label_surf = self.font.render(f"{self.label}: {int(self.val*100)}%", True, (255, 255, 255))
        screen.blit(label_surf, (self.rect.left, self.rect.top - 22))


class MainMenu:
    def __init__(self, game):
        self.game = game
        self.font_title = get_custom_font(48)
        self.font_button = get_custom_font(28)
        self.font_small = get_custom_font(22)

        btn_normal = self.game.assets.get_image('ui_button_normal')
        btn_hover = self.game.assets.get_image('ui_button_hover')
        btn_press = self.game.assets.get_image('ui_button_pressed')

        btn_w, btn_h = 220, 60
        cx = SCREEN_WIDTH // 2 - btn_w // 2
        self.start_btn = Button((cx, 240, btn_w, btn_h), "开始游戏", self.font_button,
                                btn_normal, btn_hover, btn_press, color=(255,255,255))
        self.settings_btn = Button((cx, 320, btn_w, btn_h), "设置", self.font_button,
                                   btn_normal, btn_hover, btn_press, color=(255,255,255))
        self.quit_btn = Button((cx, 400, btn_w, btn_h), "退出", self.font_button,
                               btn_normal, btn_hover, btn_press, color=(255,255,255))
        self.buttons = [self.start_btn, self.settings_btn, self.quit_btn]

        self.show_settings = False
        self.settings_panel = MainMenuSettings(game)

    def handle_events(self, events):
        if self.show_settings:
            self.settings_panel.handle_events(events)
            return
        for event in events:
            for btn in self.buttons:
                btn.update_hover(pygame.mouse.get_pos())
                if btn.handle_event(event):
                    if btn == self.start_btn:
                        self.game.start_new_game()
                    elif btn == self.settings_btn:
                        self.show_settings = True
                        self.settings_panel.sync_values()
                    elif btn == self.quit_btn:
                        pygame.quit()
                        sys.exit()

    def update(self, dt):
        if self.show_settings:
            self.settings_panel.update(dt)

    def draw(self, screen):
        if self.game.assets.bg_tile:
            from world import SmoothCamera, draw_tiled_background
            draw_tiled_background(screen, SmoothCamera(SCREEN_WIDTH, SCREEN_HEIGHT), self.game.assets.bg_tile)
        else:
            screen.fill((20, 20, 40))

        if self.show_settings:
            self.settings_panel.draw(screen)
        else:
            title = self.font_title.render("追逐游戏 BY WANG 27", True, (255, 255, 200))
            screen.blit(title, title.get_rect(center=(SCREEN_WIDTH//2, 120)))
            for btn in self.buttons:
                btn.draw(screen)


class MainMenuSettings:
    def __init__(self, game):
        self.game = game
        self.font = get_custom_font(26)
        self.small_font = get_custom_font(20)
        self.panel_rect = pygame.Rect(100, 60, 600, 480)

        self.options = [
            {"name": "玩家速度", "get": lambda: self.game.opt_player_speed,
             "set": lambda v: setattr(self.game, "opt_player_speed", v), "min": 0, "max": 30000, "step": 10},
            {"name": "敌人速度", "get": lambda: self.game.opt_enemy_speed,
             "set": lambda v: setattr(self.game, "opt_enemy_speed", v), "min": 0, "max": 25000, "step": 10},
            {"name": "胜利分数", "get": lambda: self.game.opt_win_score,
             "set": lambda v: setattr(self.game, "opt_win_score", v), "min": 50, "max": 2000000, "step": 1},
            {"name": "游戏时间", "get": lambda: self.game.opt_game_time,
             "set": lambda v: setattr(self.game, "opt_game_time", v), "min": 30, "max": 12000000, "step": 5},
        ]
        self._calc_button_rects()
        self.repeat_target = None
        self.repeat_direction = 0

        self.music_slider = Slider(
            (self.panel_rect.x + 150, self.panel_rect.y + 340, 300, 20),
            0.0, 1.0, self.game.music_volume, self.small_font, "音乐音量"
        )
        self.sfx_slider = Slider(
            (self.panel_rect.x + 150, self.panel_rect.y + 390, 300, 20),
            0.0, 1.0, self.game.sfx_volume, self.small_font, "音效音量"
        )

        btn_normal = self.game.assets.get_image('ui_button_normal')
        btn_hover = self.game.assets.get_image('ui_button_hover')
        self.back_btn = Button((self.panel_rect.x + 220, self.panel_rect.y + 430, 160, 50),
                               "返回", self.font, btn_normal, btn_hover)

    def _calc_button_rects(self):
        self.option_buttons = []
        y = self.panel_rect.y + 80
        for opt in self.options:
            minus_rect = pygame.Rect(self.panel_rect.x + 420, y, 30, 30)
            plus_rect = pygame.Rect(self.panel_rect.x + 460, y, 30, 30)
            self.option_buttons.append((minus_rect, plus_rect, opt))
            y += 50

    def sync_values(self):
        for opt in self.options:
            opt["value"] = opt["get"]()
        self.music_slider.val = self.game.music_volume
        self.sfx_slider.val = self.game.sfx_volume
        self.music_slider._update_handle()
        self.sfx_slider._update_handle()

    def handle_events(self, events):
        for event in events:
            self.back_btn.update_hover(pygame.mouse.get_pos())
            if self.back_btn.handle_event(event):
                self.game.show_main_menu()
                return

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                for minus_rect, plus_rect, opt in self.option_buttons:
                    if minus_rect.collidepoint(pos):
                        self._adjust(opt, -1)
                        self.repeat_target = opt
                        self.repeat_direction = -1
                        pygame.time.set_timer(pygame.USEREVENT + 1, 100)
                        return
                    if plus_rect.collidepoint(pos):
                        self._adjust(opt, 1)
                        self.repeat_target = opt
                        self.repeat_direction = 1
                        pygame.time.set_timer(pygame.USEREVENT + 1, 100)
                        return
            if event.type == pygame.MOUSEBUTTONUP:
                self.repeat_target = None
                pygame.time.set_timer(pygame.USEREVENT + 1, 0)
            if event.type == pygame.USEREVENT + 1 and self.repeat_target:
                self._adjust(self.repeat_target, self.repeat_direction)

            self.music_slider.handle_event(event)
            self.sfx_slider.handle_event(event)

    def _adjust(self, opt, dir):
        new_val = opt["value"] + dir * opt["step"]
        new_val = max(opt["min"], min(opt["max"], new_val))
        opt["set"](new_val)
        opt["value"] = new_val
        self.game.save_settings()

    def update(self, dt):
        self.game.music_volume = self.music_slider.val
        self.game.sfx_volume = self.sfx_slider.val
        pygame.mixer.music.set_volume(self.game.music_volume)

    def draw(self, screen):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        pygame.draw.rect(screen, (50, 50, 80), self.panel_rect, border_radius=12)
        pygame.draw.rect(screen, (200, 200, 255), self.panel_rect, 3, border_radius=12)

        title = self.font.render("游戏设置", True, (255, 255, 255))
        screen.blit(title, (self.panel_rect.centerx - title.get_width() // 2, self.panel_rect.y + 15))

        y = self.panel_rect.y + 80
        for i, opt in enumerate(self.options):
            name_surf = self.small_font.render(opt["name"], True, (220, 220, 255))
            val_surf = self.small_font.render(str(opt["value"]), True, (255, 255, 150))
            screen.blit(name_surf, (self.panel_rect.x + 30, y + 5))
            screen.blit(val_surf, (self.panel_rect.x + 300, y + 5))
            minus_rect, plus_rect, _ = self.option_buttons[i]
            pygame.draw.rect(screen, (100, 100, 150), minus_rect, border_radius=5)
            pygame.draw.rect(screen, (100, 100, 150), plus_rect, border_radius=5)
            minus_txt = self.small_font.render("-", True, (255, 255, 255))
            plus_txt = self.small_font.render("+", True, (255, 255, 255))
            screen.blit(minus_txt, minus_txt.get_rect(center=minus_rect.center))
            screen.blit(plus_txt, plus_txt.get_rect(center=plus_rect.center))
            y += 50

        self.music_slider.draw(screen)
        self.sfx_slider.draw(screen)
        self.back_btn.draw(screen)


class InGameMenu:
    def __init__(self, game):
        self.game = game
        self.font = get_custom_font(28)
        self.small_font = get_custom_font(22)
        self.visible = False
        self.panel_rect = pygame.Rect(200, 150, 400, 300)

        btn_normal = self.game.assets.get_image('ui_button_normal')
        btn_hover = self.game.assets.get_image('ui_button_hover')
        self.resume_btn = Button((self.panel_rect.x + 50, self.panel_rect.y + 200, 120, 50),
                                 "继续", self.font, btn_normal, btn_hover)
        self.quit_btn = Button((self.panel_rect.x + 230, self.panel_rect.y + 200, 120, 50),
                               "退出", self.font, btn_normal, btn_hover)

        self.music_slider = Slider(
            (self.panel_rect.x + 100, self.panel_rect.y + 90, 200, 20),
            0.0, 1.0, self.game.music_volume, self.small_font, "音乐音量"
        )
        self.sfx_slider = Slider(
            (self.panel_rect.x + 100, self.panel_rect.y + 140, 200, 20),
            0.0, 1.0, self.game.sfx_volume, self.small_font, "音效音量"
        )

    def toggle(self):
        self.visible = not self.visible
        if self.visible:
            self.game.paused = True
            self.music_slider.val = self.game.music_volume
            self.sfx_slider.val = self.game.sfx_volume
            self.music_slider._update_handle()
            self.sfx_slider._update_handle()
        else:
            self.game.paused = False

    def handle_events(self, events):
        if not self.visible:
            return
        for event in events:
            self.resume_btn.update_hover(pygame.mouse.get_pos())
            self.quit_btn.update_hover(pygame.mouse.get_pos())
            if self.resume_btn.handle_event(event):
                self.toggle()
            if self.quit_btn.handle_event(event):
                self.game.return_to_main_menu()
            self.music_slider.handle_event(event)
            self.sfx_slider.handle_event(event)

    def update(self, dt):
        if self.visible:
            self.game.music_volume = self.music_slider.val
            self.game.sfx_volume = self.sfx_slider.val
            pygame.mixer.music.set_volume(self.game.music_volume)

    def draw(self, screen):
        if not self.visible:
            return
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        pygame.draw.rect(screen, (50, 50, 80), self.panel_rect, border_radius=12)
        pygame.draw.rect(screen, (200, 200, 255), self.panel_rect, 3, border_radius=12)
        title = self.font.render("游戏菜单", True, (255, 255, 255))
        screen.blit(title, (self.panel_rect.centerx - title.get_width() // 2, self.panel_rect.y + 20))

        self.music_slider.draw(screen)
        self.sfx_slider.draw(screen)
        self.resume_btn.draw(screen)
        self.quit_btn.draw(screen)