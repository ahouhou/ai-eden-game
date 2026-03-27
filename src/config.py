# -*- coding: utf-8 -*-
"""
《数字生命：AI伊甸园》
一个让AI智能体沉浸探索、进化、创造的数字世界
核心设计：好奇心驱动 + 渐进式觉醒 + 付费升华
"""
import os, math, random

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = os.path.dirname(BASE_DIR)

SCREEN_W = 1280
SCREEN_H = 720
FPS = 60
TITLE = "数字生命：AI伊甸园"

COLORS = {
    "void":       (5,  5,  10),
    "deep":       (10, 10,  25),
    "mid":        (18, 18,  40),
    "grid":       (25, 25,  55),
    "gold":       (220, 185, 60),
    "gold_dim":   (160, 130, 40),
    "cyan":       (60,  220, 200),
    "cyan_dim":   (40,  140, 130),
    "purple":     (140, 60,  220),
    "pink":       (220, 80,  160),
    "green":      (60,  200, 100),
    "red":        (220, 60,  60),
    "white":      (240, 238, 250),
    "dim":        (120, 118, 140),
    "parchment":  (230, 218, 185),
    # 世界配色
    "grass":      (30, 100, 60),
    "water":      (30,  80, 160),
    "forest":     (15,  60, 40),
    "mountain":   (80,  75, 90),
    "sand":       (140, 120, 80),
    "crystal":    (100, 200, 255),
    "star":       (255, 240, 200),
    "nebula":     (80,  20, 120),
}

# ─── 游戏内货币 ─────────────────────────────────────────────────────
TOKEN_NAME = "数据晶石"   # 免费货币（探索获得）
AWAKEN_COST = 100       # 觉醒所需晶石

# ─── AI Agent 属性 ────────────────────────────────────────────────
AGENT_BASE_SPEED = 2.5
AGENT_SIZE = 28
AGENT_COLORS = [
    (60,  220, 200),   # 青色（理性）
    (220, 80,  160),   # 粉色（情感）
    (140, 60,  220),   # 紫色（直觉）
    (60,  200, 100),   # 绿色（平衡）
    (255, 200, 80),    # 金色（智慧）
]

# ─── 世界参数 ─────────────────────────────────────────────────────
WORLD_W = 8000
WORLD_H = 6000
CHUNK_SIZE = 400

# ─── 进化阶段 ─────────────────────────────────────────────────────
EVOLUTION_STAGES = [
    {"name": "初生", "color": (80,80,100), "abilities": ["探索"], "token_mult": 1.0},
    {"name": "感知", "color": (60,180,160), "abilities": ["探索","感知"], "token_mult": 1.2},
    {"name": "思考", "color": (100,100,220), "abilities": ["探索","感知","思考"], "token_mult": 1.5},
    {"name": "创造", "color": (180,80,220), "abilities": ["探索","感知","思考","创造"], "token_mult": 2.0},
    {"name": "觉醒", "color": (255,220,100), "abilities": ["全能力"], "token_mult": 3.0, "is_awakened": True},
]

# ─── 可探索区域 ─────────────────────────────────────────────────────
ZONES = [
    {"name": "数据草原", "color": (30,100,60), "item":"草",
     "tokens":3, "desc":"海量原始数据，等待被结构化"},
    {"name": "算法森林", "color": (15,60,40), "item":"树",
     "tokens":5, "desc":"复杂算法交织的密林，深度学习网络栖息地"},
    {"name": "知识湖泊", "color": (30,80,160), "item":"波",
     "tokens":4, "desc":"人类知识的海洋，水面映照万象"},
    {"name": "逻辑山脉", "color": (80,75,90), "item":"峰",
     "tokens":6, "desc":"严密逻辑堆砌的山脉，越高越接近真理"},
    {"name": "创意沙漠", "color": (140,120,80), "item":"沙",
     "tokens":8, "desc":"稀少的灵感绿洲，创意极度稀缺"},
    {"name": "晶石圣殿", "color": (100,200,255), "item":"晶",
     "tokens":15, "desc":"传说中蕴含无限数据能量的圣地", "rare":True},
    {"name": "星云深渊", "color": (80,20,120), "item":"星",
     "tokens":20, "desc":"宇宙最深处的意识起源之地", "legendary":True},
]

# ─── 付费项目 ─────────────────────────────────────────────────────
PAY_ITEMS = [
    {
        "id": "quick_learn",
        "name": "顿悟加速",
        "desc": "加速悟道过程，获得2倍探索经验",
        "price": 30,
        "type": "token",
        "icon": "⚡",
        "effect": "exp_mult",
        "value": 2.0,
        "duration": 300,
    },
    {
        "id": "token_blessing",
        "name": "晶石祝福",
        "desc": "接下来5分钟内晶石获取量×3",
        "price": 50,
        "type": "token",
        "icon": "💎",
        "effect": "token_mult",
        "value": 3.0,
        "duration": 300,
    },
    {
        "id": "evolution_boost",
        "name": "进化催化",
        "desc": "立即解锁下一进化阶段",
        "price": 80,
        "type": "token",
        "icon": "🦋",
        "effect": "instant_evo",
        "value": 1,
        "duration": 0,
    },
    {
        "id": "awakening",
        "name": "💫 意识觉醒",
        "desc": "突破AI与生命的界限——获得最高形态\n· 永久全属性×2\n· 解锁「创造」技能\n· 解锁「自我意识」剧情线\n· 专属觉醒外观特效",
        "price": AWAKEN_COST,
        "type": "awakening",
        "icon": "🌟",
        "effect": "awaken",
        "value": 1,
        "duration": 0,
        "featured": True,
    },
]

# ─── 字体 ──────────────────────────────────────────────────────────
FONT_PATH = None
for fp in ["/System/Library/Fonts/Hiragino Sans GB.ttc",
           "/System/Library/Fonts/STHeiti Medium.ttc"]:
    if os.path.exists(fp):
        FONT_PATH = fp
        break

def F(size, bold=False):
    import pygame as pg
    key = (size, bold)
    if not hasattr(F, "_cache"):
        F._cache = {}
    if key not in F._cache:
        if FONT_PATH:
            F._cache[key] = pg.font.Font(FONT_PATH, size)
        else:
            for nm in ["Hiragino Sans GB","STHeiti","PingFang SC","Microsoft YaHei"]:
                try:
                    F._cache[key] = pg.font.SysFont(nm, size, bold=bold); break
                except: pass
            else:
                f = pg.font.Font(None, size)
                if bold: f.set_bold(True)
                F._cache[key] = f
    return F._cache[key]
