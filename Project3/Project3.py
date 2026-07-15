import pygame
import random
import json
import os
import sys


pygame.init()
try:
    pygame.mixer.init()  # راه‌اندازی زیرسیستم صوتی 
except pygame.error:
    pass  # در صورت نبود سخت‌افزار صدا، بازی بدون صدا ادامه می‌یابد

# ******** تنظیمات ثابت اندازه و سرعت *********
CELL = 25                 # اندازه هر سلول شبکه بر حسب پیکسل
GRID_W, GRID_H = 30, 30   # ابعاد شبکه بر حسب تعداد سلول (عرض و ارتفاع)
BOARD_W, BOARD_H = GRID_W * CELL, GRID_H * CELL  # اندازه صفحه بازی (750×750)
SIDEBAR_W = 240           # عرض نوار کناری برای نمایش اطلاعات بازیکنان
WIDTH, HEIGHT = BOARD_W + SIDEBAR_W, BOARD_H     # اندازه کل پنجره
FPS = 60                  # نرخ فریم بر ثانیه  
MOVE_TIME = 115           # تأخیر بین حرکت‌های مار در حالت عادی
SCORE_FILE = "scores.json"   # فایل ذخیره امتیازات برتر

# **********پالت رنگی بازی **********
BG = (15, 18, 28)         
GRID_A = (38, 49, 58)     
GRID_B = (30, 40, 48)    
LINE = (62, 78, 90)       
PANEL = (22, 25, 38)      
PANEL2 = (33, 38, 55)    
WHITE = (245, 245, 235)   
MUTED = (150, 160, 170)   
BLACK = (0, 0, 0)        
GREEN = (105, 215, 125)  
GREEN2 = (65, 160, 90)   
BLUE = (100, 150, 245)    
YELLOW = (235, 210, 100)  
RED = (225, 90, 90)       
PINK = (235, 90, 130)    
PURPLE = (160, 115, 245)  

# ********* جهت‌های حرکت (بردارهای مختصات) *********
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)
# دیکشنری جهت مخالف: برای جلوگیری از برخورد مار به خود (مثلاً چرخش 180 درجه ممنوع)
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}


# ////////// توابع کمکی عمومی ///////////
def draw_text(surface, text, font, color, center=None, topleft=None):
    """
    پارامترها:
        surface: سطحی که متن روی آن رسم می‌شود
        text: محتوای متن
        font: فونت مورد استفاده
        color: رنگ متن اصلی
        center: مختصات مرکز (اختیاری)
        topleft: مختصات گوشه بالا-چپ (اختیاری)
    """
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = center
    if topleft:
        rect.topleft = topleft
    # رسم سایه مشکی 2 پیکسل پایین‌تر و راست‌تر
    shadow = font.render(text, True, BLACK)
    surface.blit(shadow, rect.move(2, 2))
    surface.blit(img, rect)


def grid_to_pixel(pos):
    """تبدیل مختصات شبکه (سلول) به مختصات پیکسلی روی صفحه."""
    return pos[0] * CELL, pos[1] * CELL


def inside_board(pos):
    #بررسی میکند که ایا مختصات ایکس و وای در صفحه بازی قرار دارد یا نه**
    x, y = pos
    return 0 <= x < GRID_W and 0 <= y < GRID_H


def random_empty_cell(blocked):
   
    while True:
        pos = (random.randint(0, GRID_W - 1), random.randint(0, GRID_H - 1))
        if pos not in blocked:
            return pos


def draw_pixel_box(surface, rect, fill, border):
    pygame.draw.rect(surface, border, rect)               # حاشیه خارجی
    pygame.draw.rect(surface, fill, rect.inflate(-4, -4)) # مستطیل داخلی کوچک‌تر


def draw_simple_panel(surface, rect, fill, border):
   
    pygame.draw.rect(surface, BLACK, rect.move(5, 5))          # سایه
    pygame.draw.rect(surface, border, rect)                    # حاشیه اصلی
    pygame.draw.rect(surface, fill, rect.inflate(-4, -4))      # سطح داخلی
    # نوار تزئینی در بالای پنل
    pygame.draw.rect(surface, (70, 82, 105), (rect.x + 4, rect.y + 4, rect.w - 8, 7))


# ********* مدیریت صدا **********
class SoundManager:
    """مدیریت بارگذاری و پخش افکت‌های صوتی. در صورت نبود فایل، بی‌صدا ادامه می‌دهد."""
    def __init__(self):
        self.sounds = {}
        base_dir = os.path.dirname(os.path.abspath(__file__))
        sound_dir = os.path.join(base_dir, "sounds")   
        for name in ["eat", "power", "crash", "select", "hover"]:
            path = os.path.join(sound_dir, name + ".wav")
            try:
                if os.path.exists(path):
                    self.sounds[name] = pygame.mixer.Sound(path)
                    self.sounds[name].set_volume(0.8)
                else:
                    self.sounds[name] = None
            except pygame.error:
                self.sounds[name] = None

    def play(self, name):
        """پخش صدای مورد نظر اگر بارگذاری شده باشد."""
        sound = self.sounds.get(name)
        if sound:
            sound.play()


# ********امتیازات برتر *********
class Scoreboard:
    """ذخیره و بازیابی ۱۰ امتیاز برتر از فایل """
    def __init__(self):
        self.scores = self.load()

    def load(self):
        if not os.path.exists(SCORE_FILE):
            return []
        try:
            with open(SCORE_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except:
            return []   # در صورت خرابی فایل، لیست خالی برگردان

    def add_score(self, name, score, mode):
        """افزودن امتیاز جدید، مرتب‌سازی و نگهداری فقط ۱۰ رکورد برتر."""
        if score <= 0:
            return
        self.scores.append({"name": name, "score": score, "mode": mode})
        self.scores.sort(key=lambda item: item["score"], reverse=True)
        self.scores = self.scores[:10]
        with open(SCORE_FILE, "w", encoding="utf-8") as file:
            json.dump(self.scores, file, indent=2)

    def top_scores(self):
        return self.scores[:10]


# *******کلاس مار *********
class Snake:

    def __init__(self, start, color, head_color, keys, name):
        self.body = [start]          # لیست مختصات سلول‌های بدن (اولی سر است)
        self.direction = RIGHT       # جهت فعلی حرکت
        self.next_direction = RIGHT  # جهتی که در حرکت بعدی اعمال می‌شود
        self.color = color           # رنگ بدنه
        self.head_color = head_color # رنگ سر
        self.keys = keys             # دیکشنری کلیدهای کنترل 
        self.name = name
        self.score = 0
        self.alive = True
        self.shield_until = 0        # زمان پایان اثر سپر (میلی‌ثانیه)
        self.speed_until = 0         # زمان پایان اثر سرعت

    def head(self):
        return self.body[0]

    def set_direction(self, direction):
        """تنظیم جهت بعدی، به شرطی که مخالف جهت فعلی نباشد (قانون ۱۸۰ درجه ممنوع)."""
        if OPPOSITE[direction] != self.direction:
            self.next_direction = direction

    def has_shield(self):
        return pygame.time.get_ticks() < self.shield_until

    def has_speed(self):
        return pygame.time.get_ticks() < self.speed_until

    def give_power(self, power):
        """اعمال اثر پاورآپ: سپر (۵ ثانیه)، سرعت (۵ ثانیه) یا جایزه (+۵ امتیاز و افزایش طول)."""
        now = pygame.time.get_ticks()
        if power == "shield":
            self.shield_until = now + 5000
        elif power == "speed":
            self.speed_until = now + 5000
        elif power == "bonus":
            self.score += 5
            # اضافه کردن ۵ قطعه به انتهای مار (بدون حرکت)
            tail = self.body[-1]
            for _ in range(5):
                self.body.append(tail)

    def next_head(self):

        dx, dy = self.next_direction
        x, y = self.head()
        return x + dx, y + dy

    def move(self, grow=False):

        self.direction = self.next_direction
        self.body.insert(0, self.next_head())
        if not grow:
            self.body.pop()

    def draw(self, surface):
        """رسم مار روی سطح داده شده، با افکت ویژه در زمان فعال بودن سپر."""
        shield_active = self.has_shield()

        for i, part in enumerate(self.body):
            x, y = grid_to_pixel(part)
            # اندازه سر کمی بزرگتر از بقیه قطعات
            size = CELL - 5 if i == 0 else CELL - 7

            if shield_active:
                # در زمان سپر، مار زردرنگ می‌شود
                color = YELLOW if i == 0 else (180, 190, 95)
            else:
                color = self.head_color if i == 0 else self.color

            rect = pygame.Rect(x + (CELL - size) // 2, y + (CELL - size) // 2, size, size)

            pygame.draw.rect(surface, BLACK, rect.move(2, 2))   # سایه

            # حاشیه آبی دور مار در زمان سپر (افکت محافظ)
            if shield_active:
                pygame.draw.rect(surface, BLUE, rect.inflate(4, 4))

            pygame.draw.rect(surface, color, rect)
            pygame.draw.rect(surface, BLACK, rect, 1)               # حاشیه سیاه
            pygame.draw.rect(surface, WHITE, (rect.x + 4, rect.y + 4, 6, 6))  # درخشش چشم

            # رسم چشم‌های ساده روی سر
            if i == 0:
                pygame.draw.rect(surface, BLACK, (rect.x + rect.w - 9, rect.y + 6, 3, 3))
                pygame.draw.rect(surface, BLACK, (rect.x + rect.w - 9, rect.y + rect.h - 9, 3, 3))


# ////////// کلاس اصلی بازی  ///////////
class Game:
    """مدیریت حلقه بازی، منطق برخوردها، غذا، پاورآپ، موانع و وضعیت مارها."""
    def __init__(self, app, mode="single", hard=False):
        self.app = app                # ارجاع به برنامه اصلی
        self.mode = mode              # "single" یا "duo"
        self.hard = hard              # آیا حالت سخت (با مانع) فعال است؟
        self.sound = app.sound
        self.scoreboard = app.scoreboard
        self.paused = False
        self.finished = False
        self.finish_time = 0
        self.saved_score = False      # جلوگیری از ذخیره مکرر امتیازات
        self.message = ""             # پیام موقت روی نوار کناری 
        self.last_move = pygame.time.get_ticks()

        # کلیدهای پیش‌فرض برای بازیکن اول (WASD)
        keys1 = {"up": pygame.K_w, "down": pygame.K_s, "left": pygame.K_a, "right": pygame.K_d}
        # کلیدهای بازیکن دوم (فلش‌ها)
        keys2 = {"up": pygame.K_UP, "down": pygame.K_DOWN, "left": pygame.K_LEFT, "right": pygame.K_RIGHT}

        self.snakes = [Snake((5, GRID_H // 2), GREEN2, GREEN, keys1, "Player 1")]

        if mode == "duo":
            s2 = Snake((GRID_W - 6, GRID_H // 2), BLUE, (145, 205, 255), keys2, "Player 2")
            s2.direction = LEFT
            s2.next_direction = LEFT
            self.snakes.append(s2)

        self.food = None
        self.power_box = None
        self.power_created = pygame.time.get_ticks()
        self.power_expire = 0
        self.obstacles = []
        self.spawn_food()                # ایجاد اولین غذا

        if self.hard:
            self.create_obstacles()      # ایجاد موانع اولیه در حالت سخت

    # ******** توابع وضعیت سلول‌ها **********
    def occupied_cells(self):
        """مجموعه تمام سلول‌های اشغال شده (بدن مارهای زنده، غذا، پاورآپ، موانع)."""
        cells = set()
        for snake in self.snakes:
            if snake.alive:
                cells.update(snake.body)
        if self.food:
            cells.add(self.food)
        if self.power_box:
            cells.add(self.power_box)
        cells.update(self.obstacles)
        return cells

    def spawn_food(self):
        """یک سلول خالی تصادفی برای غذا انتخاب می‌کند."""
        self.food = random_empty_cell(self.occupied_cells())

    def spawn_power(self):
        """یک سلول خالی تصادفی برای جعبه قدرت انتخاب می‌کند و زمان انقضای ۸ ثانیه تعیین می‌کند."""
        self.power_box = random_empty_cell(self.occupied_cells())
        self.power_created = pygame.time.get_ticks()
        self.power_expire = pygame.time.get_ticks() + 8000   #   هشت ثانیه عمر دارد

    def create_obstacles(self):
      
        self.obstacles = []
        count = 10   # تعداد ثابت موانع (چه تک‌نفره چه دو نفره)
        while len(self.obstacles) < count:
            cell = random_empty_cell(self.occupied_cells())
            self.obstacles.append(cell)

    # -------------------- مدیریت رویدادها --------------------
    def handle_event(self, event):
        """پردازش رویدادهای صفحه کلید (تغییر جهت، مکث، بازگشت به منو)."""
        if event.type != pygame.KEYDOWN:
            return

        if event.key == pygame.K_ESCAPE:
            self.app.goto_menu()
            return

        if event.key == pygame.K_p:
            self.paused = not self.paused
            return

        # بعد از پایان بازی، پس از ۲ ثانیه هر کلیدی باعث بازگشت به منو می‌شود
        if self.finished:
            if pygame.time.get_ticks() - self.finish_time > 2000:
                self.app.goto_menu()
            return

        for snake in self.snakes:
            if not snake.alive:
                continue
            keys = snake.keys
            if event.key == keys["up"]:
                snake.set_direction(UP)
            elif event.key == keys["down"]:
                snake.set_direction(DOWN)
            elif event.key == keys["left"]:
                snake.set_direction(LEFT)
            elif event.key == keys["right"]:
                snake.set_direction(RIGHT)

    # ******* حلقه بروزرسانی منطق بازی ********
    def update(self):

        if self.paused or self.finished:
            return

        now = pygame.time.get_ticks()

        # ایجاد پاورآپ جدید هر ۹ ثانیه در صورت نبودن
        if self.power_box is None and now - self.power_created > 9000:
            self.spawn_power()

        # حذف پاورآپ پس از انقضا
        if self.power_box is not None and now > self.power_expire:
            self.power_box = None
            self.power_created = now

        # محاسبه تأخیر حرکت بر اساس سرعت مارها 
        delay = MOVE_TIME
        for snake in self.snakes:
            if snake.alive and snake.has_speed():
                delay = 75   # حرکت سریع‌تر
                break

        if now - self.last_move >= delay:
            self.last_move = now
            self.step()

    def step(self):
       
        for snake in self.snakes:
            if not snake.alive:
                continue

            new_head = snake.next_head()
            ate_food = new_head == self.food
            got_power = self.power_box is not None and new_head == self.power_box

            # 1. برخورد با دیوار
            if not inside_board(new_head):
                if snake.has_shield():
                    continue
                self.kill(snake)
                continue

            # 2. برخورد با موانع (فقط در حالت Hard)
            if self.hard and new_head in self.obstacles:
                if snake.has_shield():
                    continue
                self.kill(snake)
                continue

            # 3. برخورد با بدن خود یا مار دیگر
            body_cells = set()
            for other in self.snakes:
                if other.alive:
                    body_cells.update(other.body)

            if new_head in body_cells:
                if snake.has_shield():
                    continue
                self.kill(snake)
                continue

            # حرکت مار ( باشد رشد میکندate_food == True اگر )
            snake.move(grow=ate_food)

            # 4. اگر غذا خورده شده
            if ate_food:
                snake.score += 1
                self.sound.play("eat")
                self.spawn_food()
                # در حالت سخت، پس از هر بار خوردن غذا، موانع جابه‌جا می‌شوند (تغییر مکان)
                if self.hard:
                    self.create_obstacles()   # همه موانع به مکان‌های جدید می‌روند

            # 5. اگر پاورآپ خورده شده
            if got_power:
                power = random.choice(["shield", "speed", "bonus"])
                snake.give_power(power)
                self.sound.play("power")
                if power == "shield":
                    self.message = f"{snake.name}: SHIELD"
                elif power == "speed":
                    self.message = f"{snake.name}: SPEED"
                else:
                    self.message = f"{snake.name}: BONUS"
                self.power_box = None
                self.power_created = pygame.time.get_ticks()

        self.check_game_over()

    def kill(self, snake):

        snake.alive = False
        self.sound.play("crash")
        self.check_game_over()

    def check_game_over(self):

        living = [snake for snake in self.snakes if snake.alive]
        if self.mode == "single":
            end_game = len(living) == 0
        else:
            end_game = len(living) <= 1

        if end_game and not self.finished:
            self.finished = True
            self.finish_time = pygame.time.get_ticks()
            self.save_scores()

    def save_scores(self):
        """ذخیره امتیاز تمام مارها در جدول رکوردها (فقط یک بار)."""
        if self.saved_score:
            return
        self.saved_score = True
        mode_name = "Hard" if self.hard else "Normal"
        if self.mode == "duo":
            mode_name = "Duo " + mode_name
        for snake in self.snakes:
            self.scoreboard.add_score(snake.name, snake.score, mode_name)

    # -------------------- توابع رسم (رندرینگ) --------------------
    def draw_grid(self, surface):
        """رسم پس‌زمینه شطرنجی با خطوط جداکننده."""
        for y in range(GRID_H):
            for x in range(GRID_W):
                rect = pygame.Rect(x * CELL, y * CELL, CELL, CELL)
                color = GRID_A if (x + y) % 2 == 0 else GRID_B
                pygame.draw.rect(surface, color, rect)
                pygame.draw.rect(surface, LINE, rect, 1)

    def draw_food(self, surface):
        """رسم غذا (سیب) با جزئیات پیکسلی (ساقه، برگ، برق)."""
        x, y = grid_to_pixel(self.food)
        rect = pygame.Rect(x + 5, y + 7, CELL - 10, CELL - 10)
        pygame.draw.rect(surface, BLACK, rect.move(3, 3))   # سایه
        pygame.draw.rect(surface, RED, rect)                # بدنه قرمز
        pygame.draw.rect(surface, BLACK, rect, 2)           # حاشیه
        # قسمت پایینی تیره‌تر برای حجم
        bottom = pygame.Rect(rect.x, rect.y + rect.h // 2, rect.w, rect.h // 2)
        pygame.draw.rect(surface, (185, 60, 70), bottom)
        pygame.draw.rect(surface, BLACK, rect, 2)
        # برق روی سیب
        pygame.draw.rect(surface, WHITE, (rect.x + 4, rect.y + 4, 6, 6))
        # ساقه
        stem = pygame.Rect(rect.centerx - 2, rect.y - 6, 4, 7)
        pygame.draw.rect(surface, (120, 80, 45), stem)
        # برگ
        leaf = pygame.Rect(rect.centerx + 2, rect.y - 5, 9, 5)
        pygame.draw.rect(surface, GREEN, leaf)
        pygame.draw.rect(surface, BLACK, leaf, 1)

    def draw_power_box(self, surface):
        """رسم جعبه قدرت (مربع زرد با علامت سوال)."""
        if self.power_box is None:
            return
        x, y = grid_to_pixel(self.power_box)
        rect = pygame.Rect(x + 5, y + 5, CELL - 10, CELL - 10)
        pygame.draw.rect(surface, BLACK, rect.move(2, 2))
        pygame.draw.rect(surface, YELLOW, rect)
        pygame.draw.rect(surface, BLACK, rect, 2)
        draw_text(surface, "?", self.app.font_small, BLACK, center=rect.center)

    def draw_obstacles(self, surface):
        """رسم موانع بنفش"""
        for cell in self.obstacles:
            x, y = grid_to_pixel(cell)
            rect = pygame.Rect(x + 4, y + 4, CELL - 8, CELL - 8)
            pygame.draw.rect(surface, PURPLE, rect)
            pygame.draw.rect(surface, BLACK, rect, 2)

    def draw_sidebar(self, surface):
        """رسم نوار کناری شامل نام بازیکنان، امتیاز، وضعیت و راهنما."""
        x = BOARD_W
        pygame.draw.rect(surface, PANEL, (x, 0, SIDEBAR_W, HEIGHT))
        pygame.draw.line(surface, BLUE, (x, 0), (x, HEIGHT), 3)
        draw_text(surface, "PIXEL SNAKE", self.app.font_mid, YELLOW, center=(x + SIDEBAR_W // 2, 50))

        y = 115
        for snake in self.snakes:
            box = pygame.Rect(x + 20, y, SIDEBAR_W - 40, 85)
            draw_pixel_box(surface, box, PANEL2, snake.head_color)
            draw_text(surface, snake.name, self.app.font_small, WHITE, topleft=(box.x + 15, box.y + 13))
            draw_text(surface, f"Score: {snake.score}", self.app.font_small, YELLOW, topleft=(box.x + 15, box.y + 43))
            status = "ALIVE" if snake.alive else "OUT"
            color = GREEN if snake.alive else RED
            if snake.alive and snake.has_shield():
                status = "SHIELD"
                color = YELLOW
            draw_text(surface, status, self.app.font_tiny, color, topleft=(box.x + 150, box.y + 46))
            y += 105

        mode_text = "DUO" if self.mode == "duo" else "SINGLE"
        hard_text = "HARD" if self.hard else "NORMAL"
        draw_text(surface, f"Mode: {mode_text}", self.app.font_small, MUTED, topleft=(x + 25, y + 15))
        draw_text(surface, f"Level: {hard_text}", self.app.font_small, MUTED, topleft=(x + 25, y + 45))

        if self.message:
            draw_text(surface, self.message[:20], self.app.font_small, PINK, center=(x + SIDEBAR_W // 2, HEIGHT - 115))

        draw_text(surface, "P: Pause", self.app.font_small, MUTED, topleft=(x + 25, HEIGHT - 70))
        draw_text(surface, "ESC: Menu", self.app.font_small, MUTED, topleft=(x + 25, HEIGHT - 42))

    def draw_pause_screen(self, surface):
        """نمایش صفحه مکث با نیمه شفاف و آیکون دو خط عمودی."""
        if not self.paused:
            return
        overlay = pygame.Surface((BOARD_W, BOARD_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        surface.blit(overlay, (0, 0))

        box = pygame.Rect(0, 0, 360, 190)
        box.center = (BOARD_W // 2, BOARD_H // 2)
        pygame.draw.rect(surface, BLACK, box.move(6, 6))
        pygame.draw.rect(surface, PANEL, box)
        pygame.draw.rect(surface, BLUE, box, 3)

        icon_y = box.y + 38
        pygame.draw.rect(surface, YELLOW, (box.centerx - 22, icon_y, 14, 42))
        pygame.draw.rect(surface, YELLOW, (box.centerx + 8, icon_y, 14, 42))
        draw_text(surface, "PAUSED", self.app.font_big, YELLOW, center=(box.centerx, box.y + 108))
        draw_text(surface, "Press P to continue", self.app.font_small, MUTED, center=(box.centerx, box.y + 150))

    def draw_game_over(self, surface):
        """نمایش صفحه پایان بازی با نوار پیشرفت و تعیین برنده."""
        if not self.finished:
            return
        overlay = pygame.Surface((BOARD_W, BOARD_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 165))
        surface.blit(overlay, (0, 0))

        now = pygame.time.get_ticks()
        elapsed = now - self.finish_time
        progress = min(1, elapsed / 2000)   # نوار پیشرفت طی ۲ ثانیه پر می‌شود

        living = [snake for snake in self.snakes if snake.alive]
        if self.mode == "duo" and living:
            title = f"{living[0].name} WINS!"
            color = YELLOW
        else:
            title = "GAME OVER"
            color = RED

        score = max(snake.score for snake in self.snakes)
        box = pygame.Rect(0, 0, 430, 220)
        box.center = (BOARD_W // 2, BOARD_H // 2)

        pygame.draw.rect(surface, BLACK, box.move(6, 6))
        pygame.draw.rect(surface, PANEL, box)
        pygame.draw.rect(surface, color, box, 3)

        draw_text(surface, title, self.app.font_big, color, center=(box.centerx, box.y + 60))
        draw_text(surface, f"Score: {score}", self.app.font_mid, WHITE, center=(box.centerx, box.y + 115))

        bar = pygame.Rect(box.x + 80, box.y + 150, box.w - 160, 12)
        pygame.draw.rect(surface, PANEL2, bar)
        pygame.draw.rect(surface, color, (bar.x, bar.y, int(bar.w * progress), bar.h))

        if elapsed < 2000:
            draw_text(surface, "Please wait...", self.app.font_small, MUTED, center=(box.centerx, box.y + 185))
        else:
            draw_text(surface, "Press any key", self.app.font_small, YELLOW, center=(box.centerx, box.y + 185))

    def draw(self, surface):
        """رسم کل صحنه بازی در یک فریم."""
        surface.fill(BG)
        self.draw_grid(surface)
        self.draw_food(surface)
        self.draw_power_box(surface)
        self.draw_obstacles(surface)
        for snake in self.snakes:
            if snake.alive:
                snake.draw(surface)
        self.draw_sidebar(surface)
        self.draw_pause_screen(surface)
        self.draw_game_over(surface)


# ///////// منوی اصلی /////////
class Menu:
    """ساخت منوی اصلی با دکمه‌های تعاملی، پس‌زمینه پیکسلی و نمایش رکوردها."""
    def __init__(self, app):
        self.app = app
        self.buttons = []
        w, h = 280, 70
        gap = 18
        start_x = BOARD_W // 2 - w - gap // 2
        start_y = 270

        
        self.buttons.append((pygame.Rect(start_x, start_y, w, h), "1 PLAYER", ("game", "single", False)))
        self.buttons.append((pygame.Rect(start_x + w + gap, start_y, w, h), "1 PLAYER HARD", ("game", "single", True)))
        self.buttons.append((pygame.Rect(start_x, start_y + h + gap, w, h), "2 PLAYERS", ("game", "duo", False)))
        self.buttons.append((pygame.Rect(start_x + w + gap, start_y + h + gap, w, h), "2 PLAYERS HARD", ("game", "duo", True)))
        self.buttons.append((pygame.Rect(start_x, start_y + (h + gap) * 2, w, h), "HALL OF FAME", ("scores",)))
        self.buttons.append((pygame.Rect(start_x + w + gap, start_y + (h + gap) * 2, w, h), "QUIT", ("quit",)))
        self.show_scores = False

    def handle_event(self, event):
        """پردازش رویدادهای منو: کلیک روی دکمه‌ها یا بستن صفحه رکوردها."""
        if self.show_scores:
            if event.type in [pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN]:
                self.show_scores = False
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            for rect, title, action in self.buttons:
                if rect.collidepoint(event.pos):
                    self.app.sound.play("select")
                    if action[0] == "game":
                        _, mode, hard = action
                        self.app.start_game(mode, hard)
                    elif action[0] == "scores":
                        self.show_scores = True
                    elif action[0] == "quit":
                        pygame.quit()
                        sys.exit()

    def draw_background(self, surface):
        """رسم پس‌زمینه منو با ستاره‌های پیکسلی، خورشید و کوه."""
        surface.fill(BG)
        # ستاره‌ها
        for i in range(120):
            x = (i * 89) % BOARD_W
            y = (i * 47) % HEIGHT
            color = BLUE if i % 2 == 0 else YELLOW
            pygame.draw.rect(surface, color, (x, y, 2, 2))
        # خورشید
        sun_x = BOARD_W // 2
        pygame.draw.rect(surface, PINK, (sun_x - 60, 62, 120, 120))
        pygame.draw.rect(surface, YELLOW, (sun_x - 44, 78, 88, 88))
        for yy in range(100, 160, 12):
            pygame.draw.line(surface, BG, (sun_x - 52, yy), (sun_x + 52, yy), 2)
        # کوه‌ها
        back_mountain = [(0, HEIGHT), (0, 510), (120, 455), (240, 505), (390, 440), (540, 510), (BOARD_W, 465), (BOARD_W, HEIGHT)]
        front_mountain = [(0, HEIGHT), (0, 580), (130, 535), (270, 575), (430, 520), (570, 585), (BOARD_W, 540), (BOARD_W, HEIGHT)]
        pygame.draw.polygon(surface, (22, 28, 42), back_mountain)
        pygame.draw.polygon(surface, (14, 18, 30), front_mountain)
        # قاب دور بخش اصلی
        frame = pygame.Rect(28, 28, BOARD_W - 56, HEIGHT - 56)
        pygame.draw.rect(surface, BLUE, frame, 2)
        pygame.draw.rect(surface, (70, 82, 105), frame.inflate(-10, -10), 1)

    def draw_buttons(self, surface):

        mouse = pygame.mouse.get_pos()
        for rect, title, action in self.buttons:
            hover = rect.collidepoint(mouse)
            border = YELLOW if hover else BLUE
            fill = (45, 52, 72) if hover else PANEL2
            draw_simple_panel(surface, rect, fill, border)
            # نوار رنگی سمت چپ
            pygame.draw.rect(surface, border, (rect.x + 10, rect.y + 12, 6, rect.h - 24))
            # مربع تزئینی کوچک
            pygame.draw.rect(surface, border, (rect.x + 24, rect.centery - 8, 16, 16))
            pygame.draw.rect(surface, BLACK, (rect.x + 28, rect.centery - 4, 8, 8))
            # متن دکمه
            draw_text(surface, title, self.app.font_mid, WHITE, center=(rect.centerx + 18, rect.centery))
            if hover:
                pygame.draw.rect(surface, YELLOW, (rect.x + 58, rect.bottom - 13, rect.w - 90, 4))

    def draw_scores(self, surface):
        """نمایش پنجره Hall of Fame"""
        if not self.show_scores:
            return
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        surface.blit(overlay, (0, 0))
        box = pygame.Rect(0, 0, 600, 500)
        box.center = (WIDTH // 2, HEIGHT // 2)
        pygame.draw.rect(surface, PANEL, box)
        pygame.draw.rect(surface, YELLOW, box, 3)
        draw_text(surface, "HALL OF FAME", self.app.font_big, YELLOW, center=(box.centerx, box.y + 55))
        y = box.y + 110
        scores = self.app.scoreboard.top_scores()
        if not scores:
            draw_text(surface, "No scores yet", self.app.font_mid, MUTED, center=box.center)
        else:
            for i, score in enumerate(scores, 1):
                line = f"{i}. {score['name']}  {score['score']}  {score['mode']}"
                draw_text(surface, line, self.app.font_small, WHITE, topleft=(box.x + 70, y))
                y += 35
        draw_text(surface, "Press any key to close", self.app.font_small, MUTED, center=(box.centerx, box.bottom - 40))

    def draw(self, surface):
        """رسم کل منو."""
        self.draw_background(surface)
        # عنوان
        title_box = pygame.Rect(BOARD_W // 2 - 190, 95, 380, 110)
        draw_simple_panel(surface, title_box, PANEL, PINK)
        draw_text(surface, "PIXEL", self.app.font_big, YELLOW, center=(BOARD_W // 2, 125))
        draw_text(surface, "SNAKE", self.app.font_big, GREEN, center=(BOARD_W // 2, 178))
        pygame.draw.rect(surface, BLUE, (BOARD_W // 2 - 90, 210, 180, 4))
        pygame.draw.rect(surface, YELLOW, (BOARD_W // 2 - 20, 204, 40, 16))
        self.draw_buttons(surface)
        # نوار کناری منو (راهنما)
        x = BOARD_W
        pygame.draw.rect(surface, PANEL, (x, 0, SIDEBAR_W, HEIGHT))
        pygame.draw.line(surface, BLUE, (x, 0), (x, HEIGHT), 3)
        side_box = pygame.Rect(x + 22, 50, SIDEBAR_W - 44, 260)
        draw_simple_panel(surface, side_box, PANEL2, BLUE)
        draw_text(surface, "CONTROLS", self.app.font_mid, YELLOW, center=(side_box.centerx, side_box.y + 42))
        draw_text(surface, "P1: W A S D", self.app.font_small, MUTED, center=(side_box.centerx, side_box.y + 95))
        draw_text(surface, "P2: ARROWS", self.app.font_small, MUTED, center=(side_box.centerx, side_box.y + 135))
        draw_text(surface, "P: Pause", self.app.font_small, MUTED, center=(side_box.centerx, side_box.y + 180))
        draw_text(surface, "ESC: Menu", self.app.font_small, MUTED, center=(side_box.centerx, side_box.y + 218))
        info_box = pygame.Rect(x + 22, 350, SIDEBAR_W - 44, 120)
        draw_simple_panel(surface, info_box, PANEL2, YELLOW)
        draw_text(surface, "MODES", self.app.font_mid, YELLOW, center=(info_box.centerx, info_box.y + 35))
        draw_text(surface, "Single / Duo", self.app.font_small, MUTED, center=(info_box.centerx, info_box.y + 72))
        draw_text(surface, "Normal / Hard", self.app.font_small, MUTED, center=(info_box.centerx, info_box.y + 96))
        self.draw_scores(surface)


# ///////// کلاس اصلی برنامه //////////
class App:
    """مدیریت حلقه اصلی برنامه، جابجایی بین صحنه‌های منو و بازی."""
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Pixel Snake")
        self.clock = pygame.time.Clock()

        # فونت‌های استایل کانسولاس برای حس رترو
        self.font_big = pygame.font.SysFont("consolas", 50, bold=True)
        self.font_mid = pygame.font.SysFont("consolas", 28, bold=True)
        self.font_small = pygame.font.SysFont("consolas", 18, bold=True)
        self.font_tiny = pygame.font.SysFont("consolas", 13, bold=True)

        self.sound = SoundManager()
        self.scoreboard = Scoreboard()
        self.scene = "menu"
        self.menu = Menu(self)
        self.game = None

    def start_game(self, mode, hard):
        """شروع یک بازی جدید با حالت مشخص."""
        self.game = Game(self, mode, hard)
        self.scene = "game"

    def goto_menu(self):
        """بازگشت به منوی اصلی."""
        self.scene = "menu"
        self.menu = Menu(self)   # ایجاد مجدد منو برای ریست وضعیت

    def run(self):
        """حلقه بی‌نهایت اصلی که برنامه را اجرا می‌کند."""
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if self.scene == "menu":
                    self.menu.handle_event(event)
                elif self.scene == "game":
                    self.game.handle_event(event)

            if self.scene == "menu":
                self.menu.draw(self.screen)
            elif self.scene == "game":
                self.game.update()
                self.game.draw(self.screen)

            pygame.display.update()
            self.clock.tick(FPS)


# -------------------- نقطه ورود برنامه --------------------
app = App()
app.run()