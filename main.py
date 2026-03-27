#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数字生命：AI伊甸园 - 主程序"""
import sys, os, pygame

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "src"))

from config import SCREEN_W, SCREEN_H, TITLE, F
from game_scene import AIEdenGame

def main():
    os.environ["SDL_VIDEO_CENTERED"] = "1"
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption(TITLE)
    pygame.mouse.set_visible(True)

    # 图标
    icon = pygame.Surface((64, 64), pygame.SRCALPHA)
    pygame.draw.circle(icon, (60, 220, 200), (32, 32), 28)
    pygame.draw.circle(icon, (240, 238, 250), (32, 32), 12)
    pygame.display.set_icon(icon)

    game = AIEdenGame(screen)

    while game.running:
        for event in pygame.event.get():
            game.handle_event(event)
        game.update()
        game.draw()
        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
