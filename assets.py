import os
import pygame
from typing import Dict, Optional, Tuple, List
from config import *

class AssetManager:
    def __init__(self, folder: str = "assets"):
        self.folder = folder
        self.images: Dict[str, pygame.Surface] = {}
        self.sounds: Dict[str, pygame.mixer.Sound] = {}
        self.bg_tile: Optional[pygame.Surface] = None

        self._defaults = {
            'player': ((0, 255, 0), SIZE_PLAYER),
            'enemy': ((255, 0, 0), SIZE_ENEMY),
            'wall': ((100, 100, 100), SIZE_WALL),
            POWERUP_SPEED: ((255, 255, 0), SIZE_POWERUP),
            POWERUP_SLOW: ((0, 255, 255), SIZE_POWERUP),
            POWERUP_POINT: ((255, 165, 0), SIZE_POWERUP),
            POWERUP_TRAP: ((128, 0, 128), SIZE_POWERUP),
            POWERUP_INVISIBLE: ((200, 200, 200), SIZE_POWERUP),
            POWERUP_TELEPORT: ((0, 128, 255), SIZE_POWERUP),
            POWERUP_TIMEFREEZE: ((0, 0, 255), SIZE_POWERUP),
            POWERUP_SHIELD: ((255, 215, 0), SIZE_POWERUP),
        }

    def load_all(self):
        for key, (color, size) in self._defaults.items():
            img = self._load_image(key if key in ('player', 'enemy', 'wall') else f'powerup_{key}')
            if img is None:
                img = self._create_default_image(size, color)
            self.images[key] = img

        self.bg_tile = self._load_image('background')
        if self.bg_tile is None:
            self.bg_tile = self._load_image('tile')
        if self.bg_tile is None:
            self.bg_tile = self._create_default_image((TILE_SIZE, TILE_SIZE), (40, 40, 60))

        self._load_ui_images()
        self._load_music()

        sound_names = [f'pickup_{t}' for t in POWERUP_WEIGHTS] + ['warning', 'gameover', 'victory']
        for name in sound_names:
            snd = self._load_sound(name)
            if snd:
                self.sounds[name] = snd

    def _load_ui_images(self):
        ui_names = ['button_normal', 'button_hover', 'button_pressed', 'slider_bg', 'slider_handle']
        for name in ui_names:
            img = self._load_image_from_subfolder('ui', name, scale_to=None)
            if img is None:
                img = self._create_default_image((200, 50), (80, 80, 80))
            self.images[f'ui_{name}'] = img

    def _load_image(self, name: str, scale_to: Optional[Tuple[int, int]] = None) -> Optional[pygame.Surface]:
        return self._load_image_from_subfolder('images', name, scale_to)

    def _load_image_from_subfolder(self, subfolder: str, name: str,
                                   scale_to: Optional[Tuple[int, int]] = None) -> Optional[pygame.Surface]:
        for ext in ('.png', '.jpg', '.jpeg'):
            path = os.path.join(self.folder, subfolder, f'{name}{ext}')
            if not os.path.exists(path):
                path = os.path.join(self.folder, f'{name}{ext}')
            if os.path.exists(path):
                try:
                    img = pygame.image.load(path).convert_alpha()
                    if scale_to:
                        return pygame.transform.scale(img, scale_to)
                    if name == 'player' or name.startswith('player'):
                        return pygame.transform.scale(img, SIZE_PLAYER)
                    elif name == 'enemy' or name.startswith('enemy'):
                        return pygame.transform.scale(img, SIZE_ENEMY)
                    elif name in ('wall',) or name.startswith('wall'):
                        return pygame.transform.scale(img, SIZE_WALL)
                    elif name.startswith('powerup_'):
                        return pygame.transform.scale(img, SIZE_POWERUP)
                    elif name in ('background', 'tile'):
                        return pygame.transform.scale(img, (TILE_SIZE, TILE_SIZE))
                    return img
                except Exception:
                    pass
        return None

    def _create_default_image(self, size: Tuple[int, int], color: Tuple[int, int, int]) -> pygame.Surface:
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill(color)
        return surf

    def _load_sound(self, name: str) -> Optional[pygame.mixer.Sound]:
        for ext in ('.wav', '.ogg'):
            path = os.path.join(self.folder, 'sounds', f'{name}{ext}')
            if not os.path.exists(path):
                path = os.path.join(self.folder, f'{name}{ext}')
            if os.path.exists(path):
                try:
                    return pygame.mixer.Sound(path)
                except:
                    pass
        return None

    def _load_music(self):
        for name in ('bg_music', 'background'):
            for ext in ('.mp3', '.ogg'):
                path = os.path.join(self.folder, 'music', f'{name}{ext}')
                if not os.path.exists(path):
                    path = os.path.join(self.folder, f'{name}{ext}')
                if os.path.exists(path):
                    try:
                        pygame.mixer.music.load(path)
                        pygame.mixer.music.set_volume(DEFAULT_MUSIC_VOLUME)
                        pygame.mixer.music.play(-1)
                        return
                    except:
                        pass

    def get_image(self, key: str) -> pygame.Surface:
        return self.images.get(key, self._create_default_image((50, 50), (255, 0, 0)))

    def get_sound(self, key: str) -> Optional[pygame.mixer.Sound]:
        return self.sounds.get(key)

    def get_images_with_prefix(self, prefix: str) -> List[pygame.Surface]:
        imgs: List[pygame.Surface] = []
        search_dir = os.path.join(self.folder, 'images')
        if not os.path.isdir(search_dir):
            search_dir = self.folder
        try:
            for fname in os.listdir(search_dir):
                low = fname.lower()
                if low.startswith(prefix.lower() + "_"):
                    path = os.path.join(search_dir, fname)
                    try:
                        img = pygame.image.load(path).convert_alpha()
                        if prefix == 'player':
                            img = pygame.transform.scale(img, SIZE_PLAYER)
                        elif prefix == 'enemy':
                            img = pygame.transform.scale(img, SIZE_ENEMY)
                        elif prefix == 'wall':
                            img = pygame.transform.scale(img, SIZE_WALL)
                        elif low.startswith('powerup_'):
                            img = pygame.transform.scale(img, SIZE_POWERUP)
                        imgs.append(img)
                    except Exception:
                        pass
        except Exception:
            pass
        return imgs