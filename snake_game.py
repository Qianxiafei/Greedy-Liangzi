import pygame
import random
import sys
import os

# 初始化
pygame.init()

# 常量
CELL_SIZE = 30
GRID_WIDTH = 28
GRID_HEIGHT = 20
STATUS_BAR = 40
WINDOW_WIDTH = CELL_SIZE * GRID_WIDTH
WINDOW_HEIGHT = CELL_SIZE * GRID_HEIGHT + STATUS_BAR
FPS = 10
POWERUP_DURATION = 20  # 道具持续秒数

# 颜色
BLACK = (0, 0, 0)
GREEN = (0, 255, 0)
DARK_GREEN = (0, 180, 0)
RED = (255, 0, 0)
WHITE = (255, 255, 255)
GRAY = (40, 40, 40)
YELLOW = (255, 215, 0)
GOLD = (255, 200, 0)

# 方向
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# ──── 图片加载 ────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(SCRIPT_DIR, "snake_images")


def try_load_image(filename):
    path = os.path.join(IMG_DIR, filename)
    if os.path.exists(path):
        img = pygame.image.load(path)
        return pygame.transform.scale(img, (CELL_SIZE, CELL_SIZE))
    return None


HEAD_IMG = try_load_image("head.png")
BODY_IMG = try_load_image("body.png")
FRUIT_IMGS = [try_load_image(f"fruit_{i}.png") for i in range(1, 6)]

# ──── 音效加载 ────
def try_load_sound(filename):
    path = os.path.join(IMG_DIR, filename)
    if os.path.exists(path):
        return pygame.mixer.Sound(path)
    return None


EAT_SOUNDS = [try_load_sound(f"eat_{i}.wav") for i in range(1, 6)]

# BGM
def try_load_bgm():
    path = os.path.join(IMG_DIR, "bgm.wav")
    if os.path.exists(path):
        return path
    path = os.path.join(IMG_DIR, "bgm.mp3")
    if os.path.exists(path):
        return path
    return None

BGM_PATH = try_load_bgm()

# ──── 背景图片加载 ────
def try_load_bg(filename):
    path = os.path.join(IMG_DIR, filename)
    if os.path.exists(path):
        return pygame.image.load(path)
    return None

MENU_BG = try_load_bg("menu_bg.png")
GAME_BG = try_load_bg("game_bg.png")

# 道具音效
POWERUP_SOUND = try_load_sound("powerup.wav")
FRUIT_COLORS = [
    (220, 30, 30),
    (255, 150, 0),
    (255, 220, 0),
    (30, 180, 80),
    (80, 120, 255),
]
# 果实分数：fruit1=20, fruit2=20, fruit3=30, fruit4=10, fruit5=10
FRUIT_SCORES = [20, 20, 30, 10, 10]


class Snake:
    def __init__(self):
        self.body = [(GRID_WIDTH // 2, GRID_HEIGHT // 2)]
        self.direction = RIGHT
        self.grow_flag = False

    def move(self):
        head = self.body[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])
        self.body.insert(0, new_head)
        if not self.grow_flag:
            self.body.pop()
        else:
            self.grow_flag = False

    def grow(self):
        self.grow_flag = True

    def check_collision(self):
        head = self.body[0]
        if head[0] < 0 or head[0] >= GRID_WIDTH or head[1] < 0 or head[1] >= GRID_HEIGHT:
            return True
        if head in self.body[1:]:
            return True
        return False

    def draw(self, screen):
        for i, segment in enumerate(self.body):
            x = segment[0] * CELL_SIZE
            y = segment[1] * CELL_SIZE
            if i == 0 and HEAD_IMG:
                screen.blit(HEAD_IMG, (x, y))
            elif i > 0 and BODY_IMG:
                screen.blit(BODY_IMG, (x, y))
            else:
                rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)
                color = GREEN if i == 0 else DARK_GREEN
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, BLACK, rect, 1)


class Food:
    def __init__(self):
        self.position = (0, 0)
        self.fruit_type = 0
        self.spawn()

    def spawn(self):
        self.position = (random.randint(0, GRID_WIDTH - 1),
                         random.randint(0, GRID_HEIGHT - 1))
        self.fruit_type = random.randint(0, 4)

    def get_score(self):
        return FRUIT_SCORES[self.fruit_type]

    def draw(self, screen):
        x = self.position[0] * CELL_SIZE
        y = self.position[1] * CELL_SIZE
        fruit_img = FRUIT_IMGS[self.fruit_type]
        if fruit_img:
            screen.blit(fruit_img, (x, y))
        else:
            color = FRUIT_COLORS[self.fruit_type]
            pygame.draw.circle(screen, color,
                               (x + CELL_SIZE // 2, y + CELL_SIZE // 2),
                               CELL_SIZE // 2 - 1)
            highlight = tuple(min(c + 80, 255) for c in color)
            pygame.draw.circle(screen, highlight,
                               (x + CELL_SIZE // 2 - 3, y + CELL_SIZE // 2 - 3), 3)


class PowerUp:
    """分数翻倍道具"""
    def __init__(self):
        self.position = (-1, -1)  # -1 表示未激活
        self.active = False

    def spawn(self, snake_body, food_pos):
        """在空地生成道具"""
        for _ in range(100):
            pos = (random.randint(0, GRID_WIDTH - 1),
                   random.randint(0, GRID_HEIGHT - 1))
            if pos not in snake_body and pos != food_pos:
                self.position = pos
                self.active = True
                return
        self.active = False

    def draw(self, screen, flash_tick):
        if not self.active:
            return
        x = self.position[0] * CELL_SIZE
        y = self.position[1] * CELL_SIZE
        cx = x + CELL_SIZE // 2
        cy = y + CELL_SIZE // 2
        r = CELL_SIZE // 2 - 2
        # 闪烁效果：闪烁周期内亮度交替
        bright = abs((flash_tick % 20) - 10) / 10.0
        color = (255, int(200 * bright + 55), 0)
        # 星形
        points = []
        for i in range(10):
            angle = i * 36 - 90
            rad = r if i % 2 == 0 else r * 0.45
            import math
            px = cx + rad * math.cos(math.radians(angle))
            py = cy + rad * math.sin(math.radians(angle))
            points.append((px, py))
        pygame.draw.polygon(screen, color, points)
        pygame.draw.polygon(screen, YELLOW, points, 1)

    def collect(self):
        self.active = False
        self.position = (-1, -1)


def draw_grid(screen):
    for x in range(0, WINDOW_WIDTH, CELL_SIZE):
        pygame.draw.line(screen, (180, 180, 180), (x, 0), (x, CELL_SIZE * GRID_HEIGHT))
    for y in range(0, CELL_SIZE * GRID_HEIGHT, CELL_SIZE):
        pygame.draw.line(screen, (180, 180, 180), (0, y), (WINDOW_WIDTH, y))


def draw_text_outlined(screen, font, text, color, center=None, topleft=None, t_center=None, outline=1):
    """绘制白底黑边（或自定义颜色描边）文字"""
    text_surf = font.render(text, True, color)
    outline_surf = font.render(text, True, BLACK)
    rect = text_surf.get_rect()
    if center:
        rect.center = center
    elif t_center:
        rect.center = t_center
    elif topleft:
        rect.topleft = topleft
    for dx, dy in [(-outline, 0), (outline, 0), (0, -outline), (0, outline),
                   (-outline, -outline), (outline, outline), (-outline, outline), (outline, -outline)]:
        screen.blit(outline_surf, rect.move(dx, dy))
    screen.blit(text_surf, rect)


def main():
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("贪吃良")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("simhei", 22)
    small_font = pygame.font.SysFont("simhei", 18)
    title_font = pygame.font.SysFont("simhei", 42)

    # 难度配置: (名称, FPS)
    difficulties = [
        ("简单", 6),
        ("中等", 8),
        ("困难", 10),
    ]

    state = "menu"          # menu / playing
    selected_diff = 1       # 默认选中"中等"
    bgm_volume = 0.5        # BGM音量 0.0~1.0
    game_fps = FPS
    snake = None
    food = None
    powerup = None
    score = 0
    eat_count = 0
    double_until = 0
    flash_tick = 0
    running = True
    game_over = False

    # 播放BGM
    if BGM_PATH:
        pygame.mixer.music.load(BGM_PATH)
        pygame.mixer.music.set_volume(bgm_volume)
        pygame.mixer.music.play(-1)

    while running:
        dt = clock.tick(game_fps if state == "playing" else 30)
        flash_tick += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                # ──── 菜单按键 ────
                if state == "menu":
                    if event.key == pygame.K_UP:
                        selected_diff = (selected_diff - 1) % 3
                    elif event.key == pygame.K_DOWN:
                        selected_diff = (selected_diff + 1) % 3
                    elif event.key == pygame.K_LEFT:
                        bgm_volume = max(0.0, bgm_volume - 0.1)
                        pygame.mixer.music.set_volume(bgm_volume)
                    elif event.key == pygame.K_RIGHT:
                        bgm_volume = min(1.0, bgm_volume + 0.1)
                        pygame.mixer.music.set_volume(bgm_volume)
                    elif event.key == pygame.K_RETURN:
                        game_fps = difficulties[selected_diff][1]
                        snake = Snake()
                        food = Food()
                        powerup = PowerUp()
                        score = 0
                        eat_count = 0
                        double_until = 0
                        game_over = False
                        state = "playing"

                # ──── 游戏按键 ────
                elif state == "playing":
                    if event.key == pygame.K_UP and snake.direction != DOWN:
                        snake.direction = UP
                    elif event.key == pygame.K_DOWN and snake.direction != UP:
                        snake.direction = DOWN
                    elif event.key == pygame.K_LEFT and snake.direction != RIGHT:
                        snake.direction = LEFT
                    elif event.key == pygame.K_RIGHT and snake.direction != LEFT:
                        snake.direction = RIGHT
                    elif event.key == pygame.K_r:
                        snake = Snake()
                        food = Food()
                        powerup = PowerUp()
                        score = 0
                        eat_count = 0
                        double_until = 0
                        game_over = False
                        if BGM_PATH:
                            pygame.mixer.music.set_volume(bgm_volume)
                            pygame.mixer.music.play(-1)
                    elif event.key == pygame.K_q:
                        pygame.mixer.music.stop()
                        running = False
                    elif event.key == pygame.K_ESCAPE:
                        state = "menu"
                        pygame.mixer.music.stop()
                        if BGM_PATH:
                            pygame.mixer.music.set_volume(bgm_volume)
                            pygame.mixer.music.play(-1)
                    elif event.key == pygame.K_MINUS or event.key == pygame.K_KP_MINUS:
                        bgm_volume = max(0.0, bgm_volume - 0.1)
                        pygame.mixer.music.set_volume(bgm_volume)
                    elif event.key == pygame.K_EQUALS or event.key == pygame.K_KP_PLUS:
                        bgm_volume = min(1.0, bgm_volume + 0.1)
                        pygame.mixer.music.set_volume(bgm_volume)

            # 鼠标点击（菜单）
            if event.type == pygame.MOUSEBUTTONDOWN and state == "menu":
                mx, my = event.pos
                for i in range(3):
                    bx = WINDOW_WIDTH // 2 - 80
                    by = 200 + i * 50
                    if bx <= mx <= bx + 160 and by <= my <= by + 36:
                        selected_diff = i
                        game_fps = difficulties[selected_diff][1]
                        snake = Snake()
                        food = Food()
                        powerup = PowerUp()
                        score = 0
                        eat_count = 0
                        double_until = 0
                        game_over = False
                        state = "playing"

        # ──── 游戏逻辑 ────
        if state == "playing" and not game_over:
            snake.move()

            if snake.check_collision():
                game_over = True
                pygame.mixer.music.stop()

            if snake.body[0] == food.position:
                snake.grow()
                points = food.get_score()
                now_ticks = pygame.time.get_ticks()
                if now_ticks < double_until:
                    points *= 2
                score += points
                sound = EAT_SOUNDS[food.fruit_type]
                if sound:
                    sound.play()
                eat_count += 1
                food.spawn()
                while food.position in snake.body:
                    food.spawn()
                if eat_count % 5 == 0 and not powerup.active:
                    powerup.spawn(snake.body, food.position)

            if powerup.active and snake.body[0] == powerup.position:
                powerup.collect()
                if POWERUP_SOUND:
                    POWERUP_SOUND.play()
                double_until = pygame.time.get_ticks() + POWERUP_DURATION * 1000

        # ──── 绘制 ────
        screen.fill(BLACK)
        if state == "menu" and MENU_BG:
            scaled = pygame.transform.scale(MENU_BG, (WINDOW_WIDTH, WINDOW_HEIGHT))
            screen.blit(scaled, (0, 0))
        elif state == "playing" and GAME_BG:
            scaled = pygame.transform.scale(GAME_BG, (WINDOW_WIDTH, WINDOW_HEIGHT))
            scaled.set_alpha(102)
            screen.blit(scaled, (0, 0))

        if state == "menu":
            # 标题（白字黑边，2px 描边）
            draw_text_outlined(screen, title_font, "贪 吃 良", WHITE,
                               center=(WINDOW_WIDTH // 2, 80), outline=2)

            # 副标题
            draw_text_outlined(screen, small_font, "选择难度", WHITE,
                               center=(WINDOW_WIDTH // 2, 150))

            # 难度按钮
            for i, (name, fps_val) in enumerate(difficulties):
                bx = WINDOW_WIDTH // 2 - 80
                by = 200 + i * 50
                is_selected = (i == selected_diff)

                color = YELLOW if is_selected else GRAY
                bg_color = (60, 60, 60) if is_selected else (30, 30, 30)
                rect = pygame.Rect(bx, by, 160, 36)
                pygame.draw.rect(screen, bg_color, rect, border_radius=6)
                pygame.draw.rect(screen, color, rect, 2, border_radius=6)

                label = f"{'▶ ' if is_selected else '  '}{name}"
                draw_text_outlined(screen, font, label, WHITE,
                                   center=(WINDOW_WIDTH // 2, by + 18))

            # 音量调节
            draw_text_outlined(screen, small_font, "BGM音量", WHITE,
                               topleft=(WINDOW_WIDTH // 2 - 130, 360))

            # 音量条背景
            bar_x = WINDOW_WIDTH // 2 - 40
            bar_y = 360
            bar_w = 180
            bar_h = 20
            pygame.draw.rect(screen, (60, 60, 60), (bar_x, bar_y, bar_w, bar_h), border_radius=4)
            # 音量条填充
            fill_w = int(bar_w * bgm_volume)
            if fill_w > 0:
                pygame.draw.rect(screen, GREEN, (bar_x, bar_y, fill_w, bar_h), border_radius=4)
            # 音量百分比
            draw_text_outlined(screen, small_font, f"{int(bgm_volume * 100)}%", WHITE,
                               topleft=(WINDOW_WIDTH // 2 + 130, 360))

            # 底部提示（白字黑边）
            draw_text_outlined(screen, small_font,
                               "↑↓ 选择  ← → 音量  Enter 确认  鼠标点击", WHITE,
                               center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 25))

        else:
            draw_grid(screen)
            snake.draw(screen)
            food.draw(screen)
            powerup.draw(screen, flash_tick)

            draw_text_outlined(screen, font, f"分数: {score} KG", WHITE,
                               topleft=(10, 6))

            draw_text_outlined(screen, small_font, f"音量: {int(bgm_volume * 100)}%", WHITE,
                               topleft=(WINDOW_WIDTH - 130, 8))

            now_ticks = pygame.time.get_ticks()
            is_doubled = now_ticks < double_until

            status_y = CELL_SIZE * GRID_HEIGHT
            pygame.draw.line(screen, (180, 180, 180), (0, status_y), (WINDOW_WIDTH, status_y))

            if is_doubled:
                remaining = max(0, (double_until - now_ticks) / 1000)
                status_text = f"x2 翻倍中  剩余 {remaining:.1f} 秒"
            elif powerup.active:
                status_text = "场地上有道具! 吃到可翻倍 20 秒"
            else:
                status_text = f"再吃 {5 - eat_count % 5} 个果实出现翻倍道具"

            draw_text_outlined(screen, small_font, status_text, WHITE,
                               topleft=(10, status_y + 10))

            if game_over:
                overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
                overlay.set_alpha(180)
                overlay.fill(BLACK)
                screen.blit(overlay, (0, 0))

                # 评价
                if score < 70:
                    rank = "任丘周杰伦"
                elif score < 200:
                    rank = "小胃袋"
                elif score < 500:
                    rank = "中胃袋"
                elif score < 1000:
                    rank = "大胃袋"
                else:
                    rank = "良子本人"

                draw_text_outlined(screen, font,
                                   "游戏结束! 按 R 重新开始 / Esc 返回菜单 / Q 退出", WHITE,
                                   center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 40))
                draw_text_outlined(screen, title_font, rank, GOLD,
                                   center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 20), outline=2)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
