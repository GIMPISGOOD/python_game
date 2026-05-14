import json
import os
import pygame
from typing import Dict

class SubtitleManager:
    def __init__(self, config_path: str = "subtitles/subtitles.json", fonts_folder: str = "fonts"):
        self.active_entries = []
        self.fonts_cache: Dict[tuple, pygame.font.Font] = {}
        self.config = self._load_config(config_path)
        self.fonts_folder = fonts_folder
        if self.config:
            for entry in self.config:
                font_name = entry.get("font", None)
                size = entry.get("size", 36)
                self._get_font(font_name, size)

    def _load_config(self, path: str) -> list:
        if not os.path.exists(path):
            print(f"字幕配置未找到: {path}")
            return []
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            subtitles = data.get("subtitles", [])
            subtitles.sort(key=lambda x: x.get("time", 0.0))
            return subtitles
        except Exception as e:
            print(f"加载字幕配置出错: {e}")
            return []

    def _get_font(self, font_name: str, size: int) -> pygame.font.Font:
        key = (font_name, size)
        if key not in self.fonts_cache:
            font = None
            if font_name:
                font_path = os.path.join(self.fonts_folder, font_name)
                if os.path.exists(font_path):
                    try:
                        font = pygame.font.Font(font_path, size)
                    except:
                        pass
            if font is None:
                font = pygame.font.Font(None, size)
            self.fonts_cache[key] = font
        return self.fonts_cache[key]

    def update(self, dt: float, game_time: float):
        if not self.config:
            return
        while self.config and self.config[0]["time"] <= game_time:
            entry = self.config.pop(0)
            duration = entry.get("duration", 5.0)
            fade_in = entry.get("fade_in", 0.5)
            fade_out = entry.get("fade_out", 0.5)
            font_name = entry.get("font", None)
            size = entry.get("size", 36)
            color = tuple(entry.get("color", [255, 255, 255]))
            text = entry.get("text", "")
            position = entry.get("position", "center")
            font = self._get_font(font_name, size)
            active = {
                "start_time": game_time,
                "end_time": game_time + duration,
                "duration": duration,
                "fade_in": fade_in,
                "fade_out": fade_out,
                "font": font,
                "color": color,
                "text": text,
                "position": position,
            }
            self.active_entries.append(active)
        self.active_entries = [e for e in self.active_entries if game_time <= e["end_time"]]

    def get_active_subtitles(self, game_time: float) -> list:
        result = []
        for entry in self.active_entries:
            elapsed = game_time - entry["start_time"]
            alpha = 255
            if elapsed < entry["fade_in"]:
                alpha = int(255 * (elapsed / entry["fade_in"]))
            elif entry["duration"] - elapsed < entry["fade_out"]:
                fade_out_start = entry["duration"] - entry["fade_out"]
                alpha = int(255 * ((entry["duration"] - elapsed) / entry["fade_out"]))
            alpha = max(0, min(255, alpha))
            color_rgb = entry["color"][:3]
            result.append({
                "text": entry["text"],
                "font": entry["font"],
                "color_rgb": color_rgb,
                "alpha": alpha,
                "position": entry["position"],
            })
        return result

    def draw(self, screen: pygame.Surface, game_time: float):
        active = self.get_active_subtitles(game_time)
        screen_rect = screen.get_rect()
        for sub in active:
            text_surf = sub["font"].render(sub["text"], True, sub["color_rgb"])
            text_surf.set_alpha(sub["alpha"])
            pos = sub["position"]
            if pos == "center":
                rect = text_surf.get_rect(center=screen_rect.center)
            elif pos == "top":
                rect = text_surf.get_rect(midtop=(screen_rect.centerx, 20))
            elif pos == "bottom":
                rect = text_surf.get_rect(midbottom=(screen_rect.centerx, screen_rect.height - 20))
            elif isinstance(pos, dict):
                rect = text_surf.get_rect(center=(pos.get("x", screen_rect.centerx), pos.get("y", screen_rect.centery)))
            else:
                rect = text_surf.get_rect(center=screen_rect.center)
            screen.blit(text_surf, rect)