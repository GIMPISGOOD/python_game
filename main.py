#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from game import Game
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    print("又有新游戏玩了，我无疑是兴奋的!")
    print("移动: 方向键/WASD | 暂停: P | 菜单: ESC | 重玩: R")
    Game().run()