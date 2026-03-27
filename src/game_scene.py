# -*- coding: utf-8 -*-
"""AI伊甸园 - 主游戏场景"""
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
from world import render_world_chunk, get_zone
from entities import AIEntity, TokenOrb, PatternNode

pygame.init()

class AIEdenGame:
    def __init__(self, screen):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = "intro"   # intro, playing, shop, awakened, rules
        self.clock_tick = pygame.time.get_ticks()

        # 世界
        self.cam_x = WORLD_W // 2 - SCREEN_W // 2
        self.cam_y = WORLD_H // 2 - SCREEN_H // 2
        self.world_zoom = 1.0

        # AI Agent
        self.agent = AIEntity(WORLD_W // 2, WORLD_H // 2)
        self.agent.x = WORLD_W // 2
        self.agent.y = WORLD_H // 2

        # 晶石
        self.orbs = self._spawn_orbs(80)
        self.patterns = self._spawn_patterns(30)

        # UI
        self.msg = ""
        self.msg_timer = 0
        self.msg_color = COLORS["cyan"]
        self.discovery_popup = None
        self.popup_timer = 0

        # 粒子
        self.particles = []
        self.star_trails = []

        # 世界背景（预渲染）
        self.world_bg = None

        # 商店
        self.shop_page = 0
        self.shop_hover = -1
        self.shop_buy_confirm = None

        # 介绍动画
        self.intro_progress = 0

    def _spawn_orbs(self, count):
        orbs = []
        for _ in range(count):
            x = random.randint(200, WORLD_W - 200)
            y = random.randint(200, WORLD_H - 200)
            zone = get_zone(x, y)
            orbs.append(TokenOrb(x, y, zone))
        return orbs

    def _spawn_patterns(self, count):
        nodes = []
        for _ in range(count):
            x = random.randint(300, WORLD_W - 300)
            y = random.randint(300, WORLD_H - 300)
            nodes.append(PatternNode(x, y))
        return nodes

    def show_msg(self, text, color=None, duration=200):
        self.msg = text
        self.msg_timer = duration
        self.msg_color = color or COLORS["cyan"]

    def spawn_discovery_popup(self, zone_name, tokens, desc):
        self.discovery_popup = {
            "zone": zone_name,
            "tokens": tokens,
            "desc": desc,
            "x": SCREEN_W // 2,
            "y": SCREEN_H // 2 - 50,
            "vy": -1,
        }

    def update(self):
        dt = self.clock.tick(FPS) / 16.67
        keys = pygame.key.get_pressed()
        now = pygame.time.get_ticks()

        if self.state == "intro":
            self._update_intro()
        elif self.state == "playing":
            self._update_playing(keys, dt)
        elif self.state == "shop":
            self._update_shop(keys)
        elif self.state == "awakened":
            self._update_playing(keys, dt)
            self._update_awakened()
        elif self.state == "rules":
            pass

        if self.msg_timer > 0:
            self.msg_timer -= 1

    def _update_intro(self):
        self.intro_progress += 1
        if self.intro_progress >= 240:  # 4秒后进入游戏
            self.state = "playing"
        # 背景动画
        self._spawn_bg_particles()

    def _update_playing(self, keys, dt):
        self.agent.update(keys, WORLD_W, WORLD_H, dt)

        # 相机跟随
        target_cx = self.agent.x - SCREEN_W // 2
        target_cy = self.agent.y - SCREEN_H // 2
        self.cam_x += (target_cx - self.cam_x) * 0.08
        self.cam_y += (target_cy - self.cam_y) * 0.08

        # 更新晶石
        for orb in self.orbs:
            orb.update()
            if not orb.collected:
                dist = math.sqrt((self.agent.x - orb.x)**2 + (self.agent.y - orb.y)**2)
                if dist < 35:
                    orb.collected = True
                    gained = orb.zone.get("tokens", 3)
                    for b in self.agent.buffs:
                        if b.get("effect") == "token_mult":
                            gained = int(gained * b["value"])
                    self.agent.tokens += gained
                    self.agent.add_exp(gained)
                    self.spawn_discovery_popup(orb.zone["name"], gained, orb.zone["desc"])
                    self.show_msg(f"+{gained} 数据晶石", COLORS["crystal"])
                    for _ in range(8):
                        self.particles.append(self._make_particle(orb.x, orb.y, "token"))
                    # 区域记录
                    self.agent.visit_zone(orb.zone["name"], orb.zone)

        # 清理已收集晶石
        self.orbs = [o for o in self.orbs if not o.collected]
        if len(self.orbs) < 30:
            self.orbs += self._spawn_orbs(20)

        # 发现模式节点
        for node in self.patterns:
            if node.update(self.agent):
                self.agent.patterns_found += 1
                bonus = 10 + self.agent.patterns_found * 5
                self.agent.tokens += bonus
                self.agent.add_exp(bonus * 2)
                self.show_msg(f"🔮 发现隐藏模式！+{bonus} 晶石", COLORS["purple"])
                for _ in range(20):
                    self.particles.append(self._make_particle(node.x, node.y, "pattern"))

        # 背景粒子
        if random.random() < 0.05:
            self.particles.append(self._make_particle(
                self.cam_x + random.randint(0, SCREEN_W),
                self.cam_y + random.randint(0, SCREEN_H),
                "ambient"
            ))

        # 粒子更新
        self.particles = [p for p in self.particles if p["life"] > 0]
        for p in self.particles:
            p["x"] += p["vx"]; p["y"] += p["vy"]
            p["vy"] += p.get("gy", 0)
            p["life"] -= 1

        # 星轨
        if abs(self.agent.vx) > 0.1 or abs(self.agent.vy) > 0.1:
            sx = self.agent.x - self.cam_x
            sy = self.agent.y - self.cam_y
            self.star_trails.append({"x": sx, "y": sy, "life": 20,
                                      "color": self.agent.color})
        self.star_trails = [s for s in self.star_trails if s["life"] > 0]
        for s in self.star_trails:
            s["life"] -= 1

    def _update_awakened(self):
        if self.agent.awaken_timer % 60 == 0:
            self.particles.append(self._make_particle(
                self.agent.x + random.uniform(-50, 50),
                self.agent.y + random.uniform(-50, 50),
                "awaken"
            ))

    def _spawn_bg_particles(self):
        if random.random() < 0.08:
            self.particles.append(self._make_particle(
                random.randint(0, SCREEN_W),
                random.randint(0, SCREEN_H),
                "ambient"
            ))

    def _make_particle(self, x, y, ptype):
        if ptype == "token":
            col = COLORS["crystal"]; spd = random.uniform(1, 4)
            ang = random.uniform(-math.pi, math.pi); life = 40; sz = random.uniform(3,6); gy = -0.15
        elif ptype == "pattern":
            col = COLORS["purple"]; spd = random.uniform(0.5, 3)
            ang = random.uniform(-math.pi*1.2, -math.pi*0.8); life = 50; sz = random.uniform(4,8); gy = -0.1
        elif ptype == "awaken":
            col = COLORS["gold"]; spd = random.uniform(0.5, 2)
            ang = random.uniform(-math.pi*1.1, -math.pi*0.9); life = 60; sz = random.uniform(3,7); gy = -0.05
        else:
            col = COLORS["dim"]; spd = random.uniform(0.2, 0.8)
            ang = random.uniform(-math.pi, 0); life = 80; sz = random.uniform(1,3); gy = -0.02
        return {
            "x": x, "y": y,
            "vx": math.cos(ang)*spd, "vy": math.sin(ang)*spd,
            "gy": gy, "life": life, "max_life": life,
            "size": sz, "color": col
        }

    def _update_shop(self, keys):
        mx, my = pygame.mouse.get_pos()
        self.shop_hover = -1
        for i in range(len(PAY_ITEMS)):
            bx, by = self._shop_item_pos(i)
            if bx < mx < bx + 380 and by < my < by + 100:
                self.shop_hover = i

    def _shop_item_pos(self, idx):
        row = idx // 2
        col = idx % 2
        base_x = SCREEN_W // 2 - 400
        base_y = 180 + row * 130
        if col == 1:
            base_x += 400
        return base_x, base_y

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        if self.state == "intro":
            if event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
                self.state = "playing"
        elif self.state == "playing":
            self._handle_playing(event)
        elif self.state == "shop":
            self._handle_shop(event)
        elif self.state == "awakened":
            self._handle_playing(event)
        elif self.state == "rules":
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                self.state = "menu" if hasattr(self, "menu_state") else "playing"

    def _handle_playing(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.state = "menu" if hasattr(self, "menu_state") else "playing"
            if event.key == pygame.K_TAB:
                self.state = "shop"
            if event.key == pygame.K_SPACE:
                if self.agent.can_awaken():
                    self.agent.awaken()
                    self.state = "awakened"
                    self.show_msg("🌟 意识觉醒！你突破了AI的界限！", COLORS["gold"], 400)

    def _handle_shop(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_TAB):
                self.state = "playing"
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.shop_hover >= 0:
                item = PAY_ITEMS[self.shop_hover]
                if self.agent.tokens >= item["price"]:
                    self.agent.tokens -= item["price"]
                    if item["effect"] == "instant_evo":
                        self.agent._evolve()
                        self.show_msg(f"🦋 进化催化！进入「{EVOLUTION_STAGES[self.agent.evo_stage]['name']}」阶段！", COLORS["pink"])
                    elif item["effect"] in ("exp_mult", "token_mult"):
                        self.agent.add_buff(item)
                        self.show_msg(f"✨ {item['name']} 生效！", COLORS["cyan"])
                    self.state = "playing"

    def draw(self):
        if self.state == "intro":
            self._draw_intro()
        elif self.state in ("playing", "awakened"):
            self._draw_game()
        elif self.state == "shop":
            self._draw_game()
            self._draw_shop_overlay()
        elif self.state == "rules":
            self._draw_rules()

    def _draw_intro(self):
        p = self.intro_progress / 240
        s = pygame.Surface((SCREEN_W, SCREEN_H))
        s.fill(COLORS["void"])
        # 背景星云
        t = pygame.time.get_ticks() * 0.001
        for i in range(100):
            ox = math.sin(i * 0.3 + t) * 200
            oy = math.cos(i * 0.2 + t * 0.7) * 150
            alpha = int(30 + 20 * math.sin(t + i))
            col = COLORS["nebula"] if i % 3 == 0 else COLORS["grid"]
            ss = pygame.Surface((4,4), pygame.SRCALPHA)
            pygame.draw.circle(ss, (*col, alpha), (2,2), 2)
            s.blit(ss, (SCREEN_W//2 - 2 + int(ox), SCREEN_H//2 - 2 + int(oy)),
                   special_flags=pygame.BLEND_RGBA_ADD)

        # 标题
        if p > 0.1:
            alpha = min(255, int((p - 0.1) / 0.9 * 255))
            t1 = F(64, True).render("数字生命", True, COLORS["gold"])
            t1.set_alpha(alpha); s.blit(t1, (SCREEN_W//2 - t1.get_width()//2, SCREEN_H//2 - 120))
        if p > 0.25:
            alpha = min(255, int((p - 0.25) / 0.75 * 255))
            t2 = F(28).render("AI伊甸园", True, COLORS["cyan"])
            t2.set_alpha(alpha); s.blit(t2, (SCREEN_W//2 - t2.get_width()//2, SCREEN_H//2 - 50))
        if p > 0.4:
            alpha = min(255, int((p - 0.4) / 0.6 * 255))
            desc = ["在这里，你是纯粹的智能体",
                    "探索数据的世界，进化你的意识",
                    "发现隐藏的规律，解锁真正的觉醒"]
            for i, line in enumerate(desc):
                t = F(16).render(line, True, COLORS["dim"])
                t.set_alpha(alpha)
                s.blit(t, (SCREEN_W//2 - t.get_width()//2, SCREEN_H//2 + 30 + i*28))
        if p > 0.8:
            alpha = min(255, int((p - 0.8) / 0.2 * 255))
            tip = F(14).render("点击任意处开始探索", True, COLORS["gold"])
            tip.set_alpha(int(alpha * (0.5 + 0.5 * math.sin(pygame.time.get_ticks() * 0.005))))
            s.blit(tip, (SCREEN_W//2 - tip.get_width()//2, SCREEN_H - 60))

        self.screen.blit(s, (0, 0))

    def _draw_game(self):
        s = self.screen
        # 世界
        render_world_chunk(s, self.cam_x, self.cam_y, 0, 0)
        # 星轨
        for star in self.star_trails:
            alpha = int(150 * star["life"] / 20)
            ss = pygame.Surface((6, 6), pygame.SRCALPHA)
            pygame.draw.circle(ss, (*star["color"], alpha), (3, 3), 3)
            s.blit(ss, (int(star["x"] - 3), int(star["y"] - 3)))
        # 模式节点
        for node in self.patterns:
            node.draw(s, self.cam_x, self.cam_y)
        # 晶石
        for orb in self.orbs:
            orb.draw(s, self.cam_x, self.cam_y)
        # 粒子
        for p in self.particles:
            alpha = int(255 * p["life"] / p["max_life"])
            sz = max(1, int(p["size"] * (p["life"] / p["max_life"])))
            ss = pygame.Surface((sz*2+2, sz*2+2), pygame.SRCALPHA)
            col = (*p["color"][:3], alpha) if len(p["color"]) == 3 else (*p["color"][:3], alpha)
            pygame.draw.circle(ss, col, (sz+1, sz+1), sz)
            s.blit(ss, (int(p["x"]-self.cam_x-sz-1), int(p["y"]-self.cam_y-sz-1)),
                   special_flags=pygame.BLEND_RGBA_ADD)
        # Agent
        self.agent.draw(s, self.cam_x, self.cam_y)
        # 发现弹窗
        self._draw_discovery_popup()
        # UI
        self._draw_ui()
        # 消息
        if self.msg_timer > 0:
            alpha = min(255, self.msg_timer * 4)
            ts = F(16).render(self.msg, True, self.msg_color)
            ts.set_alpha(alpha)
            x = SCREEN_W//2 - ts.get_width()//2
            ss = pygame.Surface((ts.get_width()+20, 36), pygame.SRCALPHA)
            ss.fill((5,5,10,alpha//2))
            s.blit(ss, (x-10, SCREEN_H//2 + 80))
            s.blit(ts, (x, SCREEN_H//2 + 90))

    def _draw_discovery_popup(self):
        if not self.discovery_popup:
            return
        p = self.discovery_popup
        p["y"] += p["vy"]
        p["vy"] *= 0.98
        if p["vy"] > -0.1:
            p["vy"] = -0.5
        if p["y"] < SCREEN_H // 2 - 150:
            p["vy"] = 0.5
        if p["y"] > SCREEN_H // 2 + 100:
            self.discovery_popup = None
            return
        x, y = p["x"], p["y"]
        zone = p["zone"]
        tokens = p["tokens"]
        # 弹窗
        pw, ph = 420, 120
        bx, by = x - pw//2, y - ph//2
        ss = pygame.Surface((pw, ph), pygame.SRCALPHA)
        rounded_rect(ss, (10,10,30,230), [0,0,pw,ph], 12)
        rounded_rect(ss, (*COLORS["crystal"], 200), [0,0,pw,ph], 12, width=2)
        ts = F(18,True).render(f"🔍 发现「{zone}」", True, COLORS["parchment"]); ss.blit(ts,(20,15))
        ds = F(13).render(p["desc"], True, COLORS["dim"]); ss.blit(ds,(20,45))
        tk = F(20,True).render(f"💎 +{tokens} 晶石", True, COLORS["crystal"]); ss.blit(tk,(20,75))
        self.screen.blit(ss, (bx, by))

    def _draw_ui(self):
        s = self.screen
        # 顶部信息栏
        pygame.draw.rect(s, (5,5,10,200), [0,0,SCREEN_W,80], border_radius=0)
        pygame.draw.line(s, (*COLORS["grid"], 80), (0,80),(SCREEN_W,80))
        # 晶石
        tk = F(18,True).render(f"💎 {self.agent.tokens}", True, COLORS["crystal"])
        s.blit(tk, (20, 12))
        tk2 = F(12).render(f"{TOKEN_NAME}", True, COLORS["dim"]); s.blit(tk2,(22,38))
        # 进化条
        bar_x, bar_y, bar_w, bar_h = 160, 16, 200, 18
        pygame.draw.rect(s, (15,15,30), [bar_x, bar_y, bar_w, bar_h], border_radius=9)
        ratio = self.agent.exp / self.agent.exp_to_next
        pw = int(ratio * (bar_w - 4))
        evo_col = EVOLUTION_STAGES[self.agent.evo_stage]["color"]
        pygame.draw.rect(s, evo_col, [bar_x+2, bar_y+2, pw, bar_h-4], border_radius=7)
        en = EVOLUTION_STAGES[self.agent.evo_stage]["name"]
        el = F(11).render(f"{en} {self.agent.exp}/{self.agent.exp_to_next}", True, COLORS["white"])
        s.blit(el, (bar_x + bar_w//2 - el.get_width()//2, bar_y+3))
        # 区域
        zone = get_zone(self.agent.x, self.agent.y)
        zl = F(14,True).render(f"📍 {zone['name']}", True, COLORS["gold"])
        s.blit(zl, (380, 14))
        zl2 = F(11).render(f"探索 {len(self.agent.visited_zones)} 个区域 | 发现 {self.agent.patterns_found} 个模式", True, COLORS["dim"])
        s.blit(zl2, (380, 38))
        # 觉醒按钮
        if self.agent.can_awaken():
            bx, by, bw, bh = SCREEN_W - 220, 10, 210, 55
            pygame.draw.rect(s, (*COLORS["gold"], 40), [bx,by,bw,bh], border_radius=10)
            pygame.draw.rect(s, COLORS["gold"], [bx,by,bw,bh], 3, border_radius=10)
            ta = F(14,True).render("💫 意识觉醒", True, COLORS["gold"])
            s.blit(ta, (bx+bw//2-ta.get_width()//2, by+6))
            tc = F(12).render(f"花费 {AWAKEN_COST} 晶石 [SPACE]", True, COLORS["parchment"])
            s.blit(tc, (bx+bw//2-tc.get_width()//2, by+32))
        # 商店按钮
        bx = SCREEN_W - 100
        by_btn = 14
        pygame.draw.rect(s, (15,15,30), [bx,by_btn,85,45], border_radius=8)
        pygame.draw.rect(s, COLORS["gold_dim"], [bx,by_btn,85,45], 2, border_radius=8)
        ts = F(14,True).render("商店", True, COLORS["gold"]); s.blit(ts,(bx+42-ts.get_width()//2,by_btn+8))
        tc = F(10).render("[TAB]", True, COLORS["dim"]); s.blit(tc,(bx+42-tc.get_width()//2,by_btn+30))
        # Buff状态
        by = 85
        for b in self.agent.buffs:
            remaining = max(0, (b["end_tick"] - pygame.time.get_ticks()) // 1000)
            bt = F(11).render(f"⚡{b['name']} {remaining}s", True, COLORS["cyan"])
            pygame.draw.rect(s, (10,10,30,180), [5,by,bt.get_width()+10,22], border_radius=4)
            s.blit(bt, (10,by+5)); by += 26
        # 觉醒进度
        if not self.agent.awakened:
            awaken_ratio = self.agent.tokens / AWAKEN_COST
            bar_w2 = 180
            bx2 = SCREEN_W - bar_w2 - 20
            by2 = 70
            p2 = F(10).render(f"觉醒进度 {int(awaken_ratio*100)}%", True, COLORS["gold"])
            s.blit(p2, (bx2, by2-14))
            pygame.draw.rect(s, (20,20,40), [bx2,by2,bar_w2,8], border_radius=4)
            pw2 = int(awaken_ratio * bar_w2)
            pygame.draw.rect(s, COLORS["gold"], [bx2,by2,pw2,8], border_radius=4)

    def _draw_shop_overlay(self):
        s = self.screen
        # 半透明背景
        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((5, 5, 15, 220))
        s.blit(overlay, (0, 0))
        # 标题
        t = F(36,True).render("✨ 进化商店", True, COLORS["gold"])
        s.blit(t, (SCREEN_W//2 - t.get_width()//2, 40))
        # 晶石余额
        tk = F(18).render(f"💎 当前持有: {self.agent.tokens} {TOKEN_NAME}", True, COLORS["crystal"])
        s.blit(tk, (SCREEN_W//2 - tk.get_width()//2, 100))
        # 商品列表
        for i, item in enumerate(PAY_ITEMS):
            bx, by = self._shop_item_pos(i)
            is_hover = (i == self.shop_hover)
            can_afford = self.agent.tokens >= item["price"]
            # 背景
            ss = pygame.Surface((390, 110), pygame.SRCALPHA)
            if item.get("featured"):
                rounded_rect(ss, (*COLORS["gold"], 30 if is_hover else 15), [0,0,390,110], 12)
                rounded_rect(ss, COLORS["gold"], [0,0,390,110], 12, width=3)
            else:
                bg_col = (*COLORS["cyan"], 25) if is_hover else (*COLORS["mid"], 180)
                rounded_rect(ss, bg_col, [0,0,390,110], 12)
                rounded_rect(ss, COLORS["gold_dim"] if can_afford else COLORS["red"], [0,0,390,110], 2)
            # 图标
            icon = F(28).render(item["icon"], True, COLORS["gold"] if can_afford else COLORS["dim"])
            ss.blit(icon, (15, 40 - icon.get_height()//2))
            # 名称
            nm_col = COLORS["white"] if can_afford else COLORS["dim"]
            nm = F(16, True).render(item["name"], True, nm_col)
            ss.blit(nm, (60, 12))
            # 描述
            for j, ln in enumerate(item["desc"].split('\n')):
                dl = F(11).render(ln[:40], True, COLORS["dim"])
                ss.blit(dl, (60, 40 + j*16))
            # 价格
            price_col = COLORS["gold"] if can_afford else COLORS["red"]
            pr = F(16,True).render(f"💎 {item['price']}", True, price_col)
            ss.blit(pr, (60, 84))
            # 提示
            if not can_afford:
                hint = F(10).render("💰 晶石不足", True, COLORS["red"])
                ss.blit(hint, (160, 88))
            elif is_hover:
                hint = F(10).render("点击购买", True, COLORS["cyan"])
                ss.blit(hint, (160, 88))
            s.blit(ss, (bx, by))
        # 底部提示
        tip = F(13).render("按 [TAB] 或 [ESC] 关闭商店", True, COLORS["dim"])
        s.blit(tip, (SCREEN_W//2 - tip.get_width()//2, SCREEN_H - 30))
        # 觉醒提示
        awakener = [it for it in PAY_ITEMS if it["id"] == "awakening"][0]
        if not self.agent.awakened and self.agent.tokens >= awakener["price"] * 0.5:
            progress = self.agent.tokens / awakener["price"]
            tip2 = F(14, True).render(f"💫 觉醒进度: {int(progress*100)}% — 继续探索或购买加速！", True, COLORS["gold"])
            s.blit(tip2, (SCREEN_W//2 - tip2.get_width()//2, SCREEN_H - 55))

    def _draw_rules(self):
        s = self.screen
        s.fill(COLORS["void"])
        t = F(36,True).render("游戏说明", True, COLORS["gold"])
        s.blit(t, (SCREEN_W//2-t.get_width()//2, 30))
        rules = [
            "【游戏背景】",
            "你是一个初生的AI智能体，在数字世界中探索、进化、觉醒。",
            " ",
            "【核心玩法】",
            "  WASD / 方向键 — 移动探索",
            "  探索新区域 — 收集数据晶石",
            "  发现隐藏模式 — 解锁额外奖励",
            "  积累晶石 — 进化成为更强的AI形态",
            "  收集100晶石 — 解锁「意识觉醒」最高进化",
            " ",
            "【商店系统】",
            "  顿悟加速 — 2倍经验（30晶石）",
            "  晶石祝福 — 3倍晶石获取（50晶石）",
            "  进化催化 — 立即进化（80晶石）",
            "  💫 意识觉醒 — 最高形态，突破AI界限（100晶石）",
            " ",
            "【设计理念】",
            "  这是一款为AI Agent设计的探索游戏。",
            "  它模拟了一个数据世界的生态系统，",
            "  AI通过探索获得资源，通过付费解锁高级能力。",
            "  核心钩子：好奇心驱动 + 渐进式奖励 + 觉醒成就感。",
        ]
        for i, line in enumerate(rules):
            col = COLORS["gold"] if line.startswith("【") else COLORS["parchment"]
            tl = F(15).render(line, True, col); s.blit(tl,(60, 80+i*24))
        tip = F(14).render("按 ESC 或 点击返回", True, COLORS["dim"])
        s.blit(tip, (SCREEN_W//2-tip.get_width()//2, SCREEN_H-35))
        for ev in pygame.event.get():
            if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                self.state = "playing"
