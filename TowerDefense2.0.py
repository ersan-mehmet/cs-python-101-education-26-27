import pygame,sys,random

# sabitler
WIDTH = 900
HEIGHT = 700
HP_INCREASE = 1.18
MAX_WAVE = 25
DIFFICULTIES = {
    "easy": {"name":"Kolay","speed":0.9,"lives":15,"hp":0.85},
    "normal" :{"name":"Normal","speed":1,"lives":10,"hp":1},
    "hard": {"name":"Zor","speed":1.3,"lives": 7,"hp":1.5}
}
MAPS = [                           
    {"name": "Yilan Yolu", "grass": (84, 150, 70), "seed": 1,
     "points": [(-30, 150), (740, 150), (740, 300), (160, 300), (160, 450), (740, 450), (740, 600), (860, 600)]},
    {"name": "Vadi", "grass": (110, 150, 60), "seed": 2,
     "points": [(-30, 360), (170, 360), (170, 150), (400, 150), (400, 560), (630, 560), (630, 240), (860, 240)]},
    {"name": "Spiral","grass": (70, 140, 100), "seed": 3,
     "points": [(-30, 150), (830, 150), (830, 610), (70, 610), (70, 300), (600, 300), (600, 460), (330, 460)]},
]
ENEMY_TYPES = {
    "goblin": {"health": 70,   "speed": 70,  "color": (90, 200, 90),   "reward": 6,  "lives": 1, "radius": 12},
    "wolf":   {"health": 45,   "speed": 130, "color": (170, 170, 185), "reward": 7,  "lives": 1, "radius": 11},
    "orc":    {"health": 240,  "speed": 55,  "color": (210, 100, 55),  "reward": 14, "lives": 2, "radius": 15},
    "golem":  {"health": 1000, "speed": 38,  "color": (150, 70, 200),  "reward": 45, "lives": 4, "radius": 19},
}
TOWER_TYPES = {                          
    "archer": {"name": "Okçu",    "tower_cost": 50,  "tower_damage": 12, "tower_range": 130, "reload_time": 0.5, "color": (230, 200, 40)},
    "mage":   {"name": "Büyücü",  "tower_cost": 80,  "tower_damage": 45, "tower_range": 110, "reload_time": 1.2, "color": (70, 110, 240)},
    "sniper": {"name": "Nişanci", "tower_cost": 120, "tower_damage": 90, "tower_range": 200, "reload_time": 1.8, "color": (50, 170, 90)},
}
TOWER_KEYS = {pygame.K_1: "archer", pygame.K_2: "mage", pygame.K_3: "sniper"}   
MAP_KEYS = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2} 

CARD_RECTS = [pygame.Rect(56 + i * 281, 210, 225, 175) for i in range(3)] 

def distance( a, b,p):#uzunluk fonksiyonu placement için kullanılmış
    """Bir noktanın (p) yol çizgisine (a-b) olan en kısa mesafesini hesaplar."""
    ab = b - a
    ap = p - a
    if ab.length_squared() == 0:
        return ap.length()
    t = max(0.0, min(1.0, ap.dot(ab) / ab.length_squared()))
    closest = a + ab * t
    return p.distance_to(closest)
def is_avalible(pos,towers,path):
    r =16
    if not (r<=pos.x<=WIDTH-r and 60+r <= pos.y <= HEIGHT-r):
        return False
    for i in range(len(path) - 1):
        if distance(path[i], path[i + 1], pos) < 40:
            return False
    return all(pos.distance_to(t.position) >=38 for t in towers)
class Enemy:
    def __init__(self,health,speed,color,reward,path,lives_cost=1,radius=14):
        self.max_hp=self.hp=health
        self.speed= speed
        self.color= color
        self.reward = reward
        self.path = path
        self.lives_cost = lives_cost
        self.radius = radius
        self.alive = True
        self.reached_end= False
        self.index=1
        self.position=pygame.math.Vector2(path[0])
    def draw(self,screen):
        x,y=int(self.position.x),int(self.position.y)
        w = max(self.radius*2,24)
        pygame.draw.circle(screen, self.color, (x, y), self.radius)        
        pygame.draw.rect(screen, (120, 20, 20), (x - w / 2, y - self.radius - 10, w, 5))   
        pygame.draw.rect(screen, (76, 175, 80), (x - w / 2, y - self.radius - 10, w * max(0, self.hp / self.max_hp), 5)) 
    def update(self,dt):
        if not self.alive:
            return None
        target = self.path[self.index]
        step= self.speed*dt
        direction = target-self.position
        if direction.length() > step:     
            self.position += step*direction.normalize()
        else :
            self.position=pygame.math.Vector2(target)
            self.index +=1
            if self.index >= len(self.path):
                self.alive = False
                self.reached_end = True
class Tower:
    def __init__(self,position,tower_damage,tower_range,tower_cost,color,name,level=1,reload_time=1):
        self.tower_damage=tower_damage
        self.tower_range=tower_range
        self.tower_cost=self.spent=tower_cost
        self.position=pygame.math.Vector2(position)
        self.level=level
        self.name=name
        self.reload_time = reload_time
        self.color= color
        self.timer= 0
    def upgrade_cost(self):
        return int(self.tower_cost*(1+0.5*self.level))
    def upgrade(self):
        if self.level < 3:
            self.spent+= self.upgrade_cost()
            self.level +=1
            self.tower_damage *=1.4
            self.tower_range *= 1.15
            self.reload_time *=0.9
    def draw(self,screen):
        r = pygame.Rect(0, 0,32,32)       
        r.center = (int(self.position.x), int(self.position.y)) 
        pygame.draw.rect(screen, self.color, r, border_radius=6)       
        pygame.draw.rect(screen, (30, 30, 30), r, 3, border_radius=6)  
        pygame.draw.circle(screen, (30, 30, 30), r.center, 8)          
        for i in range(self.level):         #  beyaz nokta
            pygame.draw.circle(screen, (255, 255, 255), (int(self.position.x + (i - (self.level - 1) / 2) * 9), int(self.position.y + 24)), 3)
    def update(self,dt,enemies,projectiles):
        self.timer -= dt
        if self.timer <= 0:
            for e in enemies:
                if e.alive and self.position.distance_squared_to(e.position) <= self.tower_range**2:
                    projectiles.append(Projectiles(self.position,e,self.tower_damage,self.color))
                    self.timer = self.reload_time
                    break
class Projectiles:
    def __init__(self,start,target,damage,color):
        self.position = pygame.math.Vector2(start)
        self.target = target
        self.damage = damage
        self.color= color
        self.speed= 460
        self.alive = True
    def draw(self,screen):
        pygame.draw.circle(screen,self.color,(int(self.position.x), int(self.position.y)),5)    
    def update(self,dt):
        if self.target.alive == False:
            self.alive = False
            return None
        direction = self.target.position - self.position
        if direction.length()<= 10:
            self.alive =False
            self.target.hp -= self.damage
            if self.target.hp <= 0:
                self.target.alive = False
        else :
            self.position += direction.normalize()*self.speed*dt
def  add_enemy(state,kind):
    spec=ENEMY_TYPES[kind]
    diff=DIFFICULTIES[state["difficulty"]]         
    scale = HP_INCREASE**(state["wave"] -1)
    state["enemies"].append(Enemy(
                                spec["health"] * diff["hp"] * scale,
                                spec["speed"] * diff["speed"], spec["color"],
                                int(spec["reward"]), 
                                state["path"], spec["lives"], spec["radius"]))
def wawe(wave):
    standart = ["goblin"] * (3+wave*2)
    if wave >=2: 
        standart += ["wolf"]*(wave*2)
    if wave >= 4:
        standart += ["orc"]*(wave//2+1)
    if wave %5 == 0:
        standart+= ["golem"]*(wave//5)
    random.shuffle(standart)
    return standart
def reset_game(index=0,difficulty="normal"):
    d= DIFFICULTIES[difficulty]
    return {
        "map": index,
        "difficulty": difficulty,
        "gold": 100,
        "lives": d["lives"],
        "wave": 1,
        "path": [pygame.math.Vector2(p) for p in MAPS[index]["points"]],
        "spawn_queue": wawe(1),
        "spawn_timer":1,
        "wave_timer": None,
        "enemies": [],
        "towers": [],
        "projectiles": [], 
        "game_over": False, 
        "won": False,
        # "message": "", 
        # "message_timer": 0.0
    }
def find_tower_at(state, pos):                
    for t in state["towers"]:
        if t.position.distance_to(pos) <= 20: return t
def control(state,key,pos):
    tower = find_tower_at(state,pos)
    if key in TOWER_KEYS:                    
        spec = TOWER_TYPES[TOWER_KEYS[key]]
        if state["gold"] < spec["tower_cost"]: say(state, "Yetersiz altın!")
        elif not is_avalible(pos, state["towers"], state["path"]): say(state, "Buraya kule kurulamaz!")
        else: state["towers"].append(Tower(pos, **spec)); state["gold"] -= spec["tower_cost"] 
    elif key in (pygame.K_e, pygame.K_x):    
        if tower is None: say(state, "İmleci bir kulenin üstüne getir")
        elif key == pygame.K_x:             
            state["gold"] += int(tower.spent * 0.7); state["towers"].remove(tower)
        elif tower.level >= 3: say(state, "Kule zaten en yüksek seviyede!")
        elif state["gold"] < tower.upgrade_cost(): say(state, "Yetersiz altın!")
        else: state["gold"] -= tower.upgrade_cost(); tower.upgrade()
def say(state,text):
    pass
def draw_menu(screen,diff,mouse,font):
    screen.fill((50,50,50))
    draw_text(screen, font["big"], "TOWER DEFENCE", (WIDTH // 2, 70), (255, 215, 0))
    draw_text(screen, font["normal"], f"Zorluk: {DIFFICULTIES[diff]['name']}   (D tuşu ile değiştir)", (WIDTH // 2, 140)) 
    for i,rect in enumerate(CARD_RECTS):
        m = MAPS[i]
        pygame.draw.rect(screen,m["grass"], rect)  
        pts = [(rect.x + x * 0.25, rect.y + y * 0.25) for x, y in m["points"]]   
        screen.set_clip(rect)             
        pygame.draw.lines(screen,( 10,10,10), False, pts, 8)
        for p in pts: pygame.draw.circle(screen, (10,10,10), (int(p[0]), int(p[1])), 4)  
        screen.set_clip(None)
        pygame.draw.rect(screen, (255, 215, 0) if rect.collidepoint(mouse.x, mouse.y) else (200, 200, 200), rect, 3)#sarı çerçeve
        draw_text(screen, font["normal"], f"{i + 1} - {m['name']}", (rect.centerx, rect.bottom + 24))
    draw_text(screen, font["small"], "Karta tıkla veya 1 / 2 / 3 tuşuna bas.   Oyunda: 1/2/3 kur   E yükselt   X sat   M menü", (WIDTH // 2, 560), (180, 190, 210))
def draw_map(screen, m):
    screen.fill((45, 50, 60))                                  
    pts = [(int(x), int(y)) for x, y in m["points"]]
    pygame.draw.lines(screen, (170, 135, 90), False, pts, 44) 
    for p in pts: pygame.draw.circle(screen, (170, 135, 90), p, 22) 
def draw_game(screen,state,mouse,fonts):
    draw_map(screen,MAPS[state["map"]])
    for obj in state["towers"] + state["enemies"] + state["projectiles"]: obj.draw(screen) #çiz
    finiş = state["game_over"] or state["won"]
    t=find_tower_at(state,mouse) 
    if t:                                      
        pygame.draw.circle(screen, (255, 255, 255), (int(t.position.x), int(t.position.y)), int(t.tower_range), 1)
        info = f"{t.name} Sv.{t.level} Hasar:{int(t.tower_damage)} | X: Sat (+{int(t.spent * 0.7)})"#kule bilgileri
        info += f" | E: Yükselt ({t.upgrade_cost()})" if t.level < 3 else " | MAX"
        draw_text(screen, fonts["small"], info, (min(max(t.position.x, 230), WIDTH - 230), max(t.position.y - 40, 60 + 14)), bg=(20, 20, 20))
    elif not finiş:                     
        box = pygame.Rect(0, 0, 32, 32) #fare kutusu
        box.center = (int(mouse.x), int(mouse.y))
        pygame.draw.rect(screen, (90, 230, 90) if is_avalible(mouse, state["towers"], state["path"]) else (230, 70, 70), box, 2, border_radius=6)
    pygame.draw.rect(screen, (30, 34, 44), (0, 0, WIDTH,60))   # üst panel
    draw_text(screen, fonts["normal"], f"Altın: {state['gold']}   Can: {state['lives']}   Dalga: {state['wave']}/{MAX_WAVE}   Düşman: {len(state['enemies']) + len(state['spawn_queue'])}", (10, 6), (255, 215, 0), "left")
    draw_text(screen, fonts["normal"], f"{MAPS[state['map']]['name']} | {DIFFICULTIES[state['difficulty']]['name']}", (WIDTH - 10, 6), (200, 200, 200), "right")
    help_txt = "   ".join(f"{i + 1}: {s['name']} ({s['tower_cost']})" for i, s in enumerate(TOWER_TYPES.values()))
    draw_text(screen, fonts["small"], help_txt + "   E: Yükselt   X: Sat   M: Menü", (10, 36), (180, 190, 210), "left")
    if finiş:                                   # oyun bitti
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))
        draw_text(screen, fonts["big"], "KAZANDIN!" if state["won"] else "OYUN BİTTİ", (WIDTH // 2, HEIGHT // 2 - 20), (120, 230, 120) if state["won"] else (230, 80, 80))
        draw_text(screen, fonts["normal"], "R: Yeniden başla     M: Menü", (WIDTH // 2, HEIGHT // 2 + 40))  

def draw_text(screen,font,text,pos,color=(255,255,255),align="center",bg = None):
    img = font.render(text,True,color)
    block = img.get_rect()#resime dönüştür
    setattr(block, {"left": "topleft", "center": "center", "right": "topright"}[align], pos)# hizala
    if bg: pygame.draw.rect(screen, bg, block.inflate(14, 8), border_radius=5)  
    screen.blit(img, block)   

def uptade(state,dt):
    if state["game_over"] or state["won"]: return
    if state["spawn_queue"]:
        state["spawn_timer"] -=dt
        if state["spawn_timer"] <= 0:
            add_enemy(state, state["spawn_queue"].pop())   
            state["spawn_timer"] = 0.8 
    elif not state["enemies"]:
        if state["wave_timer"] is None:
            state["gold"] += 30*state["wave"]+10
            state["won"]= state["wave"]>= 25
            state["wave_timer"] = 4
            say(state,"dalga tamamlandı")
        else:
            state["wave_timer"] -= dt
            if state["wave_timer"] <= 0:
                state["wave"] +=1
                state["spawn_queue"] = wawe(state["wave"])
                state["spawn_timer"] = 0.5
                state["wave_timer"]  = None
    for tower in state["towers"]:
        tower.update(dt,state["enemies"],state["projectiles"])
    for project in state["projectiles"]:
        project.update(dt)
    for enemy in state["enemies"]:
        enemy.update(dt)
    for e in state["enemies"]:   
        if e.reached_end: 
            state["lives"] -= e.lives_cost     
        elif not e.alive:
            state["gold"] += e.reward         
    state["enemies"] = [e for e in state["enemies"] if e.alive]     
    state["projectiles"] = [p for p in state["projectiles"] if p.alive] 
    if state["lives"] <= 0:
        state["lives"]=0
        state["game_over"] =  True  
 




    

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH,HEIGHT))
    pygame.display.set_caption("Tower Defense")
    clock = pygame.time.Clock()
    scene="menu"
    difficulty = "normal"
    font = {k: pygame.font.SysFont("tahoma", s, bold=True) for k, s in (("normal", 20), ("small", 16), ("big", 56))} 
    state = None
    while True:
        dt = clock.tick(60)/1000
        imleç =pygame.math.Vector2(pygame.mouse.get_pos())
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                key=event.key
            else: key= None
            if event.type ==pygame.QUIT or key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()
            if scene == "menu":
                choosen = MAP_KEYS.get(key)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:   # sol tık
                    for i, rect in enumerate(CARD_RECTS):
                        if rect.collidepoint(event.pos): choosen = i##
                if pygame.K_d == key :#sabit olamaz liste olmalı
                    harita = list(DIFFICULTIES)
                    difficulty = harita[(harita.index(difficulty)+1)%3]
                if choosen is not None:
                    state = reset_game(choosen,difficulty)
                    scene = "play"
            elif key is not None:
                finish = state["game_over"] or state["won"]
                if key in (pygame.K_m, pygame.K_ESCAPE):  
                    scene= "menu"
                elif key == pygame.K_r and finish: 
                    state = reset_game(state["map"], state["difficulty"]) 
                elif not finish :
                    control(state,key,imleç)
        if scene == "menu" :
            draw_menu(screen,difficulty,imleç,font)
        else:
            uptade(state,dt)
            draw_game(screen,state, imleç, font)   
        pygame.display.flip()




if __name__ == "__main__":
    main()


























