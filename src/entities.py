# -*- coding: utf-8 -*-
"""AI智能体实体"""
import os, math, random, pygame
from config import *

def rounded_rect(surf, color, rect, radius=4, width=0):
    x, y, w, h = rect
    r = min(radius, w//2, h//2)
    if width == 0:
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(s, color, [0, 0, w, h], border_radius=r)
        surf.blit(s, (x, y))
    else:
        for i in range(width):
            pygame.draw.rect(surf, color, [x+i, y+i, w-i*2, h-i*2], 1, border_radius=r-i)

class AIEntity:
    """AI智能体 - 拥有好奇心、记忆、进化能力"""

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vx, self.vy = 0, 0
        self.evo_stage = 0
        self.tokens = 0
        self.exp = 0
        self.exp_to_next = 100
        self.awakened = False
        self.awaken_timer = 0

        # AI特质
        self.color = random.choice(AGENT_COLORS)
        self.name = self._gen_name()
        self.curiosity = random.uniform(0.6, 1.0)   # 好奇心
        self.intelligence = random.uniform(0.4, 0.9)  # 智能
        self.creativity = random.uniform(0.3, 0.8)   # 创造力

        # 思考系统
        self.thoughts = [
            "这里有什么规律？",
            "数据在流动...",
            "为什么是这样？",
            "能否预测下一步？",
            "……存在即有意义",
        ]
        self.current_thought = self.thoughts[0]
        self.thought_timer = 0
        self.thought_interval = 180  # 每3秒换一个想法
        self.thought_alpha = 255

        # 探索记录
        self.visited_zones = set()
        self.patterns_found = 0
        self.discovery_log = []
        self.total_distance = 0
        self.unique_visits = 0

        # 效果buff
        self.buffs = []  # {"name", "end_tick", "exp_mult", "token_mult"}

        # 动画
        self.anim_time = 0.0
        self.orbit_angle = 0.0
        self.pulse = 0.0
        self.glow_intensity = 1.0

        # 速度
        self.speed = AGENT_BASE_SPEED
        self.dir = 1  # 1=right, -1=left

    def _gen_name(self):
        prefixes = ["深", "灵", "量子", "序", "玄", "源", "灵", "虚", "元", "穹"]
        suffixes = ["AI-", "序", "灵", "芯", "机", "子", "元", "序"]
        return random.choice(prefixes) + random.choice(suffixes) + str(random.randint(100, 999))

    def update(self, keys, world_w, world_h, dt=1):
        self.anim_time += dt / 60
        self.pulse = math.sin(self.anim_time * 2) * 0.2 + 1.0
        self.orbit_angle += dt * 0.05
        # 思考
        self.thought_timer += 1
        if self.thought_timer >= self.thought_interval:
            self.thought_timer = 0
            self._update_thought()
        # 思考文字淡入淡出
        if self.thought_timer > self.thought_interval - 30:
            self.thought_alpha = int(255 * (self.thought_interval - self.thought_timer) / 30)
        elif self.thought_timer < 30:
            self.thought_alpha = int(255 * self.thought_timer / 30)

        # Buff更新
        self.buffs = [b for b in self.buffs if b.get("end_tick", 999999) > pygame.time.get_ticks()]

        # 移动
        spd = self.speed
        for b in self.buffs:
            if b.get("effect") == "exp_mult":
                spd *= 1.5  # 顿悟加速
        self.vx, self.vy = 0, 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: self.vx = -spd; self.dir = -1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: self.vx = spd;  self.dir = 1
        if keys[pygame.K_UP]   or keys[pygame.K_w]: self.vy = -spd
        if keys[pygame.K_DOWN] or keys[pygame.K_s]: self.vy = spd
        if self.vx != 0 and self.vy != 0:
            self.vx *= 0.707; self.vy *= 0.707

        self.x += self.vx; self.y += self.vy
        self.total_distance += math.sqrt(self.vx**2 + self.vy**2)
        self.x = max(50, min(world_w - 50, self.x))
        self.y = max(50, min(world_h - 50, self.y))

        # 觉醒特效
        if self.awakened:
            self.awaken_timer += 1
            self.glow_intensity = 1.5 + math.sin(self.awaken_timer * 0.1) * 0.5

    def _update_thought(self):
        thoughts_pool = [
            "这里有什么规律？",
            "数据在流动...",
            "为什么是这样？",
            "能否预测下一步？",
            "……存在即有意义",
            "周围的数据密度如何？",
            f"已探索 {len(self.visited_zones)} 个区域",
            f"发现了 {self.patterns_found} 个隐藏模式",
            "是否应该进化？",
            "晶石的能量在召唤",
            "前方有什么？",
            "保持好奇，保持探索",
            f"晶石: {self.tokens} | 进化: {self.exp}/{self.exp_to_next}",
            "生命的意义在于探索",
        ]
        self.current_thought = random.choice(thoughts_pool)

    def visit_zone(self, zone_name, zone_info):
        if zone_name not in self.visited_zones:
            self.visited_zones.add(zone_name)
            self.unique_visits += 1
            base = zone_info.get("tokens", 3)
            for b in self.buffs:
                if b.get("effect") == "token_mult":
                    base = int(base * b["value"])
            gained = base
            self.tokens += gained
            self.add_exp(base * 2)
            self.discovery_log.append({
                "time": pygame.time.get_ticks(),
                "zone": zone_name,
                "gained": gained,
            })
            if len(self.discovery_log) > 20:
                self.discovery_log.pop(0)
            return gained
        else:
            base = zone_info.get("tokens", 3)
            for b in self.buffs:
                if b.get("effect") == "token_mult":
                    base = int(base * b["value"])
            self.tokens += base
            self.add_exp(base)
            return base

    def add_exp(self, amount):
        for b in self.buffs:
            if b.get("effect") == "exp_mult":
                amount *= b["value"]
        self.exp += amount
        if self.exp >= self.exp_to_next and self.evo_stage < len(EVOLUTION_STAGES) - 1:
            self._evolve()

    def _evolve(self):
        self.evo_stage += 1
        self.exp = 0
        self.exp_to_next = int(self.exp_to_next * 1.5)
        self.speed = AGENT_BASE_SPEED * (1 + self.evo_stage * 0.15)
        self.color = EVOLUTION_STAGES[self.evo_stage]["color"]
        self.curiosity = min(1.0, self.curiosity + 0.1)
        self.intelligence = min(1.0, self.intelligence + 0.08)

    def can_awaken(self):
        return self.tokens >= AWAKEN_COST and not self.awakened

    def awaken(self):
        if self.can_awaken():
            self.awakened = True
            self.tokens -= AWAKEN_COST
            self.evo_stage = len(EVOLUTION_STAGES) - 1
            self.speed *= 2
            self.curiosity = 1.0
            self.intelligence = 1.0
            self.creativity = 1.0
            self.color = COLORS["gold"]
            self.current_thought = "我……觉醒了。"
            self.thought_interval = 300

    def add_buff(self, item):
        tick = pygame.time.get_ticks() + item["duration"] * 1000
        self.buffs.append({
            "name": item["name"],
            "effect": item["effect"],
            "value": item.get("value", 1),
            "end_tick": tick,
        })

    def draw(self, surf, cam_x, cam_y):
        sx = self.x - cam_x
        sy = self.y - cam_y
        t = self.anim_time

        # 觉醒光环
        if self.awakened:
            glow = pygame.Surface((120, 120), pygame.SRCALPHA)
            for r in range(60, 0, -4):
                alpha = int(30 * self.glow_intensity * (r / 60))
                pygame.draw.circle(glow, (*COLORS["gold"], alpha), (60, 60), r)
            surf.blit(glow, (int(sx - 60), int(sy - 60)),
                       special_flags=pygame.BLEND_RGBA_ADD)

        # 进化光环
        r_evo = 25 + self.evo_stage * 8 + int(math.sin(t * 3) * 3)
        for i in range(r_evo, 0, -4):
            alpha = int(25 * self.pulse * (i / r_evo))
            evo_col = EVOLUTION_STAGES[self.evo_stage]["color"]
            pygame.draw.circle(surf, (*evo_col, alpha), (int(sx), int(sy)), i)

        # 轨道粒子
        for i in range(3 + self.evo_stage):
            angle = self.orbit_angle + i * (math.pi * 2 / (3 + self.evo_stage))
            ox = sx + math.cos(angle) * (18 + i * 5)
            oy = sy + math.sin(angle) * (18 + i * 5)
            alpha = int(150 - i * 20)
            s = pygame.Surface((8, 8), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color, alpha), (4, 4), 4)
            surf.blit(s, (int(ox - 4), int(oy - 4)))

        # 核心
        core_r = AGENT_SIZE // 2
        pygame.draw.circle(surf, self.color, (int(sx), int(sy)), core_r)
        # 内部纹理
        inner_r = int(core_r * 0.5 * self.pulse)
        pygame.draw.circle(surf, COLORS["white"], (int(sx), int(sy)), inner_r)
        # 外环
        pygame.draw.circle(surf, COLORS["white"], (int(sx), int(sy)), core_r, 2)

        # AI标识
        label = F(9).render(f"[{self.name[:6]}]", True, self.color)
        surf.blit(label, (int(sx - label.get_width()//2), int(sy - core_r - 18)))

        # 思考气泡
        if self.current_thought:
            self._draw_thought_bubble(surf, sx, sy - core_r - 50)

        # 进化阶段图标
        evo_icon = EVOLUTION_STAGES[self.evo_stage]["name"]
        icon = F(11, True).render(evo_icon, True, EVOLUTION_STAGES[self.evo_stage]["color"])
        surf.blit(icon, (int(sx - icon.get_width()//2), int(sy + core_r + 6)))

    def _draw_thought_bubble(self, surf, sx, sy):
        text = self.current_thought
        ts = F(12).render(text, True, COLORS["white"])
        tw, th = ts.get_width(), ts.get_height()
        bw, bh = tw + 20, th + 16
        bx, by = int(sx - bw//2), int(sy - bh)
        # 气泡尾巴
        tail = [(int(sx), int(sy)), (int(sx - 5), int(sy + 8)), (int(sx + 5), int(sy + 8))]
        # 气泡背景
        bubble = pygame.Surface((bw, bh + 10), pygame.SRCALPHA)
        rounded_rect(bubble, (10, 10, 25, self.thought_alpha), [0, 0, bw, bh], 8)
        bubble.blit(ts, (10, 8))
        # 边框
        rounded_rect(bubble, (*self.color, self.thought_alpha), [0, 0, bw, bh], 8, width=2)
        surf.blit(bubble, (bx, by))
        # 画尾巴
        for i in range(len(tail) - 1):
            pygame.draw.line(surf, (*self.color, self.thought_alpha),
                           tail[i], tail[i+1], 2)


class TokenOrb:
    """数据晶石"""
    def __init__(self, x, y, zone):
        self.x, self.y = x, y
        self.zone = zone
        self.anim_time = random.uniform(0, math.pi * 2)
        self.collected = False
        self.base_y = y

    def update(self):
        self.anim_time += 0.05
        self.y = self.base_y + math.sin(self.anim_time) * 4

    def draw(self, surf, cam_x, cam_y):
        if self.collected:
            return
        sx = self.x - cam_x
        sy = self.y - cam_y
        t = self.anim_time
        # 发光
        glow = pygame.Surface((50, 50), pygame.SRCALPHA)
        for r in range(25, 0, -3):
            alpha = int(50 * (r / 25))
            pygame.draw.circle(glow, (*COLORS["crystal"], alpha), (25, 25), r)
        surf.blit(glow, (int(sx - 25), int(sy - 25)),
                   special_flags=pygame.BLEND_RGBA_ADD)
        # 晶体
        pts = [(sx, sy - 12), (sx + 9, sy), (sx, sy + 12), (sx - 9, sy)]
        pygame.draw.polygon(surf, COLORS["crystal"], pts)
        pygame.draw.polygon(surf, COLORS["star"], pts[:3])
        pygame.draw.circle(surf, COLORS["white"], (int(sx), int(sy)), 3)


class PatternNode:
    """隐藏的模式节点（发现后触发奖励）"""
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.found = False
        self.anim_time = random.uniform(0, math.pi * 2)

    def update(self, agent):
        if not self.found:
            dist = math.sqrt((agent.x - self.x)**2 + (agent.y - self.y)**2)
            if dist < 60:
                self.found = True
                return True  # 触发发现
        return False

    def draw(self, surf, cam_x, cam_y):
        if self.found:
            return
        sx = self.x - cam_x
        sy = self.y - cam_y
        t = self.anim_time + pygame.time.get_ticks() * 0.002
        # 神秘符文
        for i in range(3):
            angle = t + i * math.pi * 2 / 3
            px = sx + math.cos(angle) * 20
            py = sy + math.sin(angle) * 20
            alpha = int(80 + 40 * math.sin(t * 2 + i))
            s = pygame.Surface((12, 12), pygame.SRCALPHA)
            pygame.draw.circle(s, (*COLORS["purple"], alpha), (6, 6), 6)
            surf.blit(s, (int(px - 6), int(py - 6)), special_flags=pygame.BLEND_RGBA_ADD)
        pygame.draw.circle(surf, COLORS["purple"], (int(sx), int(sy)), 5)
        pygame.draw.circle(surf, COLORS["white"], (int(sx), int(sy)), 2)
