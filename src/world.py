# -*- coding: utf-8 -*-
"""程序化世界生成 - AI伊甸园"""
import os, math, random, pygame
from config import *

# ─── 分形噪声 ────────────────────────────────────────────────────
def noise(x, y, seed=42):
    n = math.sin(x * 0.01 + y * 0.013 + seed) * 43758.5453
    return n - math.floor(n)

def fbm(x, y, octaves=4, seed=42):
    v = 0; amp = 1; freq = 1; max_v = 0
    for _ in range(octaves):
        v += noise(x*freq, y*freq, seed) * amp
        max_v += amp; amp *= 0.5; freq *= 2
    return v / max_v

def get_zone(x, y):
    """根据坐标获取区域类型"""
    nx, ny = x / WORLD_W, y / WORLD_H
    h = fbm(x * 0.3, y * 0.3, 4)
    if h < 0.28: return ZONES[2]  # 水
    if h < 0.42: return ZONES[0]  # 草
    if h < 0.58: return ZONES[1]  # 林
    if h < 0.72: return ZONES[3]  # 山
    if h < 0.85: return ZONES[4]  # 沙
    return ZONES[5]  # 圣殿

def get_elevation(x, y):
    return fbm(x * 0.5, y * 0.5, 3)

def render_world_chunk(surf, cx, cy, cam_x, cam_y):
    """渲染世界区块（性能优化）"""
    # 背景星空
    surf.fill(COLORS["void"])
    random.seed(42)
    for _ in range(200):
        sx = random.randint(0, SCREEN_W)
        sy = random.randint(0, SCREEN_H)
        size = random.uniform(0.5, 2.5)
        alpha = random.randint(30, 150)
        s = pygame.Surface((int(size*4), int(size*4)), pygame.SRCALPHA)
        pygame.draw.circle(s, (*COLORS["star"], alpha), (int(size*2),int(size*2)), int(size))
        surf.blit(s, (sx - int(size*2), sy - int(size*2)),
                   special_flags=pygame.BLEND_RGBA_ADD)

    # 世界瓦片
    tile = 60
    ox = int(cam_x) % tile
    oy = int(cam_y) % tile
    for ty in range(-tile, SCREEN_H + tile, tile):
        for tx in range(-tile, SCREEN_W + tile, tile):
            wx = int(cam_x) + tx - ox
            wy = int(cam_y) + ty - oy
            zone = get_zone(wx, wy)
            elev = get_elevation(wx, wy)
            col = list(zone["color"])
            col[0] = min(255, col[0] + int(elev * 20 - 10))
            col[1] = min(255, col[1] + int(elev * 15 - 7))
            col[2] = min(255, col[2] + int(elev * 10 - 5))
            pygame.draw.rect(surf, tuple(col), [tx - ox, ty - oy, tile - 1, tile - 1])
            # 区域装饰
            if zone["item"] == "草" and random.random() < 0.3:
                _draw_grass(surf, tx - ox + tile//2, ty - oy + tile - 10)
            elif zone["item"] == "树" and random.random() < 0.2:
                _draw_tree(surf, tx - ox + tile//2, ty - oy + tile - 15)
            elif zone["item"] == "波":
                wave = math.sin(wx * 0.05 + random.random()) * 3
                if abs(wave) < 1:
                    pygame.draw.circle(surf, (80, 160, 255, 80),
                                     (tx - ox + tile//2, ty - oy + tile//2), 3)
            elif zone["item"] == "峰":
                h = int(elev * 15)
                pygame.draw.polygon(surf, (120 - h, 115 - h, 140 - h),
                                   [(tx-ox+tile//2, ty-oy+10),
                                    (tx-ox+tile//4, ty-oy+tile-5),
                                    (tx-ox+tile*3//4, ty-oy+tile-5)])
            elif zone["item"] == "晶" and random.random() < 0.15:
                _draw_crystal(surf, tx - ox + tile//2, ty - oy + tile - 20)
            elif zone["item"] == "星" and random.random() < 0.1:
                _draw_nebula(surf, tx - ox, ty - oy, tile, wx, wy)

    # 网格线
    for gx in range(0, SCREEN_W, 100):
        pygame.draw.line(surf, (*COLORS["grid"], 15), (gx, 0), (gx, SCREEN_H))
    for gy in range(0, SCREEN_H, 100):
        pygame.draw.line(surf, (*COLORS["grid"], 15), (0, gy), (SCREEN_W, gy))

    # 坐标轴
    center_x = SCREEN_W // 2 - int(cam_x) % 100
    center_y = SCREEN_H // 2 - int(cam_y) % 100
    pygame.draw.line(surf, (*COLORS["cyan"], 40), (center_x, 0), (center_x, SCREEN_H))
    pygame.draw.line(surf, (*COLORS["cyan"], 40), (0, center_y), (SCREEN_W, center_y))


def _draw_grass(surf, x, y):
    for i in range(3):
        h = random.randint(6, 12)
        ang = random.uniform(-0.3, 0.3)
        pygame.draw.line(surf, (40 + random.randint(0,30), 130 + random.randint(0,40), 60),
                       (x + i*4 - 4, y + 8), (x + i*4 - 4 + int(math.sin(ang)*h), y + 8 - h), 2)

def _draw_tree(surf, x, y):
    pygame.draw.rect(surf, (60, 45, 30), [x - 3, y + 10, 6, 14])
    pygame.draw.circle(surf, (10, 80, 30), (x, y + 5), 10)
    pygame.draw.circle(surf, (15, 100, 40), (x, y + 2), 7)

def _draw_crystal(surf, x, y):
    glow = pygame.Surface((30, 30), pygame.SRCALPHA)
    for r in range(15, 0, -2):
        pygame.draw.polygon(glow, (*COLORS["crystal"], 40 - r*2),
                           [(15, 0), (28, 15), (15, 30), (2, 15)])
    surf.blit(glow, (x - 15, y - 5), special_flags=pygame.BLEND_RGBA_ADD)
    pygame.draw.polygon(surf, COLORS["crystal"], [(x, y - 12), (x + 10, y + 5), (x, y + 8), (x - 10, y + 5)])
    pygame.draw.polygon(surf, (150, 230, 255), [(x, y - 8), (x + 6, y + 3), (x, y + 5), (x - 6, y + 3)])

def _draw_nebula(surf, tx, ty, tile, wx, wy):
    t = pygame.time.get_ticks() * 0.001
    for i in range(4):
        ox = math.sin(t + i * 1.5 + wx * 0.001) * 15
        oy = math.cos(t * 0.7 + i * 1.2 + wy * 0.001) * 15
        alpha = int(30 + 20 * math.sin(t + i))
        s = pygame.Surface((tile, tile), pygame.SRCALPHA)
        pygame.draw.circle(s, (*COLORS["nebula"], alpha), (int(tile//2 + ox), int(tile//2 + oy)), tile//3)
        surf.blit(s, (tx, ty), special_flags=pygame.BLEND_RGBA_ADD)
