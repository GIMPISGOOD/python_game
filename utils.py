import math
import os
import json
import pygame
from typing import Dict, List, Optional, Tuple, Set
from config import *

FONT_PATH = os.path.join("fonts", "霞鹜漫黑.ttf")
if not os.path.exists(FONT_PATH):
    FONT_PATH = None

SAVE_FILE = "saves/config.json"

def _collides_with_obstacles(x, y, radius, obstacles):
    test_rect = pygame.Rect(x - radius, y - radius, 2 * radius, 2 * radius)
    for obs in obstacles:
        if test_rect.colliderect(obs.rect):
            return True
    return False

def a_star_path(start: Tuple[float, float], goal: Tuple[float, float], obstacles: List['Obstacle'],
                cell_size: int = ASTAR_CELL_SIZE) -> Optional[List[Tuple[float, float]]]:
    def cell(pos):
        return int(pos[0] // cell_size), int(pos[1] // cell_size)

    start_cell = cell(start)
    goal_cell = cell(goal)

    if start_cell == goal_cell:
        return [goal]

    blocked = set()
    for obs in obstacles:
        left = int(obs.rect.left // cell_size)
        right = int(obs.rect.right // cell_size)
        top = int(obs.rect.top // cell_size)
        bottom = int(obs.rect.bottom // cell_size)
        for cx in range(left, right + 1):
            for cy in range(top, bottom + 1):
                blocked.add((cx, cy))

    open_set = {start_cell}
    came_from = {}
    g_score = {start_cell: 0.0}
    f_score = {start_cell: _heuristic(start_cell, goal_cell)}

    while open_set:
        current = min(open_set, key=lambda c: f_score.get(c, float('inf')))
        if current == goal_cell:
            return _reconstruct_path(came_from, current, cell_size, start, goal)
        open_set.remove(current)
        if len(g_score) > ASTAR_MAX_SEARCH:
            break
        for neighbor in _get_neighbors(current, blocked):
            tentative_g = g_score[current] + _heuristic(current, neighbor)
            if tentative_g < g_score.get(neighbor, float('inf')):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f_score[neighbor] = tentative_g + _heuristic(neighbor, goal_cell)
                if neighbor not in open_set:
                    open_set.add(neighbor)
    return None

def _heuristic(a: Tuple[int, int], b: Tuple[int, int]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])

def _get_neighbors(cell: Tuple[int, int], blocked: Set[Tuple[int, int]]) -> List[Tuple[int, int]]:
    neighbors = []
    for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0),
                   (1, 1), (1, -1), (-1, 1), (-1, -1)]:
        nx, ny = cell[0] + dx, cell[1] + dy
        if (nx, ny) not in blocked:
            neighbors.append((nx, ny))
    return neighbors

def _reconstruct_path(came_from: Dict, current: Tuple[int, int], cell_size: int,
                      start: Tuple[float, float], goal: Tuple[float, float]) -> List[Tuple[float, float]]:
    path = []
    while current in came_from:
        cx, cy = current
        path.append((cx * cell_size + cell_size // 2, cy * cell_size + cell_size // 2))
        current = came_from[current]
    path.reverse()
    if not path or math.hypot(path[-1][0] - goal[0], path[-1][1] - goal[1]) > 5:
        path.append(goal)
    simplified = []
    if path:
        simplified.append(path[0])
        for i in range(1, len(path) - 1):
            prev = simplified[-1]
            curr = path[i]
            nxt = path[i + 1]
            if _distance_point_to_line(curr, prev, nxt) > 10:
                simplified.append(curr)
        simplified.append(path[-1])
    return simplified

def _distance_point_to_line(point: Tuple[float, float], line_start: Tuple[float, float],
                            line_end: Tuple[float, float]) -> float:
    px, py = point
    ax, ay = line_start
    bx, by = line_end
    dx = bx - ax
    dy = by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)

def get_custom_font(size: int) -> pygame.font.Font:
    if FONT_PATH and os.path.exists(FONT_PATH):
        try:
            return pygame.font.Font(FONT_PATH, size)
        except:
            pass
    return pygame.font.SysFont("simhei", size)

def load_prefs():
    try:
        with open(SAVE_FILE, 'r') as f:
            return json.load(f)
    except:
        return {}

def save_prefs(data):
    os.makedirs("saves", exist_ok=True)
    with open(SAVE_FILE, 'w') as f:
        json.dump(data, f, indent=2)