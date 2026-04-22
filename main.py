import os
import sys
import math
import random
import pygame

from hand_tracking import HandTracker
from game_logic import (
    load_image,
    draw_text,
    draw_button,
    wrap_text,
    load_sound,
    play_sound,
    load_high_score,
    save_high_score,
    load_save_data,
    save_progress,
    spawn_object,
    check_collision,
    check_boss_collision,
    SliceTrail,
    Bomb,
    Boss,
    FloatingText,
    SlashEffect,
    current_spawn_delay,
    get_combo_bonus,
)
from settings import *


def asset_path(name):
    current_dir = os.path.dirname(os.path.abspath(__file__))

    candidates = [
        os.path.join(current_dir, name),
        os.path.join(current_dir, "assets", name),
    ]

    for path in candidates:
        if os.path.exists(path):
            return path

    return candidates[0]


def play_bgm(filename="bgm.mp3", volume=0.45):
    try:
        pygame.mixer.music.load(asset_path(filename))
        pygame.mixer.music.set_volume(volume)
        pygame.mixer.music.play(-1)
    except Exception as e:
        print("Loi phat nhac nen:", e)


def stop_bgm():
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass


pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()

try:
    pygame.mixer.init()
    mixer_ok = True
except Exception as e:
    print("Loi khoi tao mixer:", e)
    mixer_ok = False

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(TITLE)
clock = pygame.time.Clock()

font_title = pygame.font.SysFont("arial", 54, bold=True)
font_big = pygame.font.SysFont("arial", 36, bold=True)
font_mid = pygame.font.SysFont("arial", 28, bold=True)
font_small = pygame.font.SysFont("arial", 22, bold=True)
font_tiny = pygame.font.SysFont("arial", 18, bold=True)

background = load_image(
    asset_path("bg.jpg"),
    (WIDTH, HEIGHT),
    fallback_color=(40, 25, 15),
    fallback_size=(WIDTH, HEIGHT)
)

menu_bg = load_image(
    asset_path("menu_bg.jpg"),
    (WIDTH, HEIGHT),
    fallback_color=(30, 30, 40),
    fallback_size=(WIDTH, HEIGHT)
)

tao_img = load_image(asset_path("tao.png"), (74, 74), fallback_color=(255, 60, 60))
dua_img = load_image(asset_path("dua.png"), (90, 90), fallback_color=(255, 220, 0))
fruit_extra = load_image(asset_path("fruit.png"), (74, 74), fallback_color=(255, 180, 60))
bomb_img = load_image(asset_path("bomb.png"), (74, 74), fallback_color=(50, 50, 50))
boss_img = load_image(asset_path("bomb.png"), (170, 170), fallback_color=(120, 0, 0), fallback_size=(170, 170))

heart_red = load_image(asset_path("heart_red.png"), (40, 40), fallback_color=(255, 0, 0), fallback_size=(40, 40))
heart_black = load_image(asset_path("heart_black.png"), (40, 40), fallback_color=(80, 80, 80), fallback_size=(40, 40))

cam_icon = load_image(asset_path("cam.png"), (24, 24), fallback_color=(100, 180, 255), fallback_size=(24, 24))
lightning_icon = load_image(asset_path("lightning.png"), (30, 30), fallback_color=(255, 255, 0), fallback_size=(30, 30))
ice_icon = load_image(asset_path("ice.png"), (30, 30), fallback_color=(150, 255, 255), fallback_size=(30, 30))

fruit_images = [tao_img, dua_img, fruit_extra]

slash_sound = load_sound(asset_path("slash.mp3")) if mixer_ok else None
hit_sound = load_sound(asset_path("hit.mp3")) if mixer_ok else None
bomb_sound = load_sound(asset_path("bomb.mp3")) if mixer_ok else None
game_over_sound = load_sound(asset_path("game_over.mp3")) if mixer_ok else None

if slash_sound:
    slash_sound.set_volume(0.7)
if hit_sound:
    hit_sound.set_volume(0.8)
if bomb_sound:
    bomb_sound.set_volume(0.8)
if game_over_sound:
    game_over_sound.set_volume(0.9)

if mixer_ok:
    play_bgm("bgm.mp3", 0.45)

high_score = load_high_score(HIGH_SCORE_FILE)
saved_best_score = load_save_data(SAVE_FILE)

tracker = None
objects = []
floating_texts = []
slash_effects = []
trail = SliceTrail(max_points=14)
boss = None

score = 0
combo = 0
lives = START_LIVES
spawn_timer = 0
spawn_delay = SPAWN_DELAY_START
game_state = "menu"
prev_hand_pos = None

story_played = set()
current_story_index = 0
screen_shake = 0
skill_energy = 0

btn_play = pygame.Rect(WIDTH // 2 - 125, 190, 250, 52)
btn_continue = pygame.Rect(WIDTH // 2 - 125, 255, 250, 52)
btn_chapter = pygame.Rect(WIDTH // 2 - 125, 320, 250, 52)
btn_boss = pygame.Rect(WIDTH // 2 - 125, 385, 250, 52)
btn_help = pygame.Rect(WIDTH // 2 - 125, 450, 250, 52)
btn_story = pygame.Rect(WIDTH // 2 - 125, 515, 250, 52)
btn_back = pygame.Rect(30, 30, 150, 46)
btn_restart = pygame.Rect(WIDTH // 2 - 125, HEIGHT // 2 + 135, 250, 58)
btn_menu = pygame.Rect(WIDTH // 2 - 125, HEIGHT // 2 + 205, 250, 58)

chapter_buttons = [
    pygame.Rect(120, 180, 320, 70),
    pygame.Rect(560, 180, 320, 70),
    pygame.Rect(120, 300, 320, 70),
    pygame.Rect(560, 300, 320, 70),
    pygame.Rect(340, 420, 320, 70),
]

chapters = [
    {
        "title": "Chapter 1 - Khu Vuon Thuc Tinh",
        "score_needed": 0,
        "story": (
            "Duoi tan Cay Co Dai, Linh Hon Mua Gat dang hap hoi. "
            "Nhung trai cay bi bong toi lam dien loan, bay vut len troi nhu muon thoat khoi loi nguyen. "
            "Ban la truyen nhan cuoi cung cua Lua Dao Anh Sang."
        )
    },
    {
        "title": "Chapter 2 - Bong Den Tren Dong Vang",
        "score_needed": 15,
        "story": (
            "Mau sang tu nhung nhat cat dau tien da khien bong toi noi gian. "
            "Nhung qua bom tro tan xuat hien nhu loi canh bao cua Ten Thuat Si Tro Tan. "
            "Khu vuon khong con chi la noi thu hoach, ma da tro thanh chien truong."
        )
    },
    {
        "title": "Chapter 3 - Bao To Truyen Thuyet",
        "score_needed": 35,
        "story": (
            "Moi lan ban vut tay, khong gian de lai duong dao xanh biec. "
            "Nguoi xua goi do la Loi Cat Thien Menh. "
            "Trai cay bay nhanh hon, du hon, vi anh sang va bong toi dang xung dot cuc do."
        )
    },
    {
        "title": "Chapter 4 - Lanh Dia Bang Gia",
        "score_needed": 55,
        "story": (
            "Gio lanh tran qua khu vuon, dong cung ca nhung manh anh sang cuoi cung. "
            "Ten Thuat Si Tro Tan da mo phong an co xua. "
            "Chi can mot nhip chem lung lay, ca mua vang se chim vao toi tam."
        )
    },
    {
        "title": "Final Chapter - Trai Tim Mua Vang",
        "score_needed": 75,
        "story": (
            "Trai Tim Mua Vang dang dap tro lai, nhung cung luc do Vua Bong Toi dang de mat toi ban. "
            "Cac linh qua cau xin duoc giai phong lan cuoi. "
            "Neu ban vut tay dung luc nay, huyen thoai se duoc viet lai."
        )
    }
]


def get_chapter_index_from_score(current_score):
    index = 0
    for i, chap in enumerate(chapters):
        if current_score >= chap["score_needed"]:
            index = i
    return index


def get_chapter_name():
    if boss is not None:
        return "Boss Battle - Vua Bong Toi"
    return chapters[get_chapter_index_from_score(score)]["title"]


def hand_speed(p1, p2):
    if p1 is None or p2 is None:
        return 0
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def reset_runtime():
    global objects, floating_texts, slash_effects, trail, boss
    global score, combo, lives, spawn_timer, spawn_delay, prev_hand_pos
    global story_played, current_story_index, screen_shake, skill_energy

    objects = []
    floating_texts = []
    slash_effects = []
    trail = SliceTrail(max_points=14)
    boss = None

    score = 0
    combo = 0
    lives = START_LIVES
    spawn_timer = 0
    spawn_delay = SPAWN_DELAY_START
    prev_hand_pos = None
    screen_shake = 0
    skill_energy = 0

    story_played = set()
    current_story_index = 0


def start_game():
    global game_state
    reset_runtime()
    game_state = "intro"


def start_from_chapter(chapter_index):
    global score, game_state, story_played, current_story_index, skill_energy
    reset_runtime()
    score = chapters[chapter_index]["score_needed"]
    current_story_index = chapter_index
    story_played = set(range(chapter_index))
    skill_energy = min(100, score)
    game_state = "story"


def start_boss_mode():
    global score, boss, objects, game_state, skill_energy, story_played
    reset_runtime()
    score = max(BOSS_TRIGGER_SCORE, 100)
    story_played = set(range(len(chapters)))
    objects.clear()
    boss = Boss(boss_img)
    skill_energy = 100
    game_state = "boss_intro"


def continue_from_save():
    global objects, floating_texts, slash_effects, trail, boss
    global score, combo, lives, spawn_timer, spawn_delay, prev_hand_pos
    global story_played, current_story_index, screen_shake, skill_energy, game_state

    objects = []
    floating_texts = []
    slash_effects = []
    trail = SliceTrail(max_points=14)
    boss = None

    score = saved_best_score
    combo = 0
    lives = START_LIVES
    spawn_timer = 0
    spawn_delay = SPAWN_DELAY_START
    prev_hand_pos = None
    screen_shake = 0
    skill_energy = min(100, saved_best_score)

    story_played = set(i for i, c in enumerate(chapters) if saved_best_score >= c["score_needed"])
    current_story_index = get_chapter_index_from_score(score)
    game_state = "playing"


def ensure_hand_tracker():
    global tracker

    if tracker is not None:
        return True

    tracker = HandTracker(screen_width=WIDTH, screen_height=HEIGHT)
    if not tracker.camera_ready():
        tracker = None
        return False
    return True


def start_with_camera_mode():
    global game_state, prev_hand_pos
    ok = ensure_hand_tracker()
    if not ok:
        game_state = "menu"
        return
    prev_hand_pos = None
    start_game()


def continue_with_camera_mode():
    global game_state, prev_hand_pos
    ok = ensure_hand_tracker()
    if not ok:
        game_state = "menu"
        return
    prev_hand_pos = None
    continue_from_save()


def start_chapter_with_camera_mode(chapter_index):
    global game_state, prev_hand_pos
    ok = ensure_hand_tracker()
    if not ok:
        game_state = "menu"
        return
    prev_hand_pos = None
    start_from_chapter(chapter_index)


def start_boss_with_camera_mode():
    global game_state, prev_hand_pos
    ok = ensure_hand_tracker()
    if not ok:
        game_state = "menu"
        return
    prev_hand_pos = None
    start_boss_mode()


def add_floating_text(text, x, y, color, size=28, life=30):
    floating_texts.append(FloatingText(text, x, y, color, size=size, life=life))


def add_slash_effect(x, y, critical=False, color=None):
    slash_effects.append(SlashEffect(x, y, critical=critical, color=color))


def update_effects():
    for effect in slash_effects[:]:
        effect.update()
        if not effect.alive():
            slash_effects.remove(effect)

    for text_obj in floating_texts[:]:
        text_obj.update()
        if not text_obj.alive():
            floating_texts.remove(text_obj)


def draw_effects(offset):
    for effect in slash_effects:
        effect.draw(screen, offset=offset)

    for text_obj in floating_texts:
        text_obj.draw(screen, offset=offset)


def draw_camera_preview():
    if tracker is None:
        draw_text(screen, "CAMERA OFF", font_tiny, RED, WIDTH - 150, 35)
        return

    surface = tracker.get_preview_surface(CAMERA_PREVIEW_W, CAMERA_PREVIEW_H)
    if surface is None:
        draw_text(screen, "CAMERA NOT READY", font_tiny, RED, WIDTH - 210, 35)
        return

    x = WIDTH - CAMERA_PREVIEW_W - 20
    y = 20
    screen.blit(surface, (x, y))
    pygame.draw.rect(screen, WHITE, (x, y, CAMERA_PREVIEW_W, CAMERA_PREVIEW_H), 2)
    screen.blit(cam_icon, (x + 8, y + 8))
    draw_text(screen, "CAM", font_tiny, WHITE, x + 40, y + 10)


def draw_hearts():
    for i in range(START_LIVES):
        if i < lives:
            screen.blit(heart_red, (20 + i * 45, 230))
        else:
            screen.blit(heart_black, (20 + i * 45, 230))


def draw_energy_bar():
    pygame.draw.rect(screen, (40, 40, 55), (20, 350, 220, 22), border_radius=10)
    pygame.draw.rect(screen, WHITE, (20, 350, 220, 22), 2, border_radius=10)
    fill = int(216 * (skill_energy / 100))
    pygame.draw.rect(screen, PURPLE, (22, 352, fill, 18), border_radius=10)
    draw_text(screen, "Soul Slash (F)", font_tiny, WHITE, 20, 325)


def draw_boss_hp():
    if boss is None:
        return
    bar_w = 420
    x = WIDTH // 2 - bar_w // 2
    y = 25
    pygame.draw.rect(screen, (50, 20, 20), (x, y, bar_w, 28), border_radius=12)
    pygame.draw.rect(screen, WHITE, (x, y, bar_w, 28), 2, border_radius=12)
    fill = int((bar_w - 4) * (boss.hp / boss.max_hp))
    pygame.draw.rect(screen, RED, (x + 2, y + 2, fill, 24), border_radius=10)
    draw_text(screen, "VUA BONG TOI", font_small, WHITE, WIDTH // 2, y - 18, center=True)


def draw_hud(speed):
    draw_text(screen, f"Score: {score}", font_big, WHITE, 20, 20)
    draw_text(screen, f"Combo: {combo}", font_big, BLUE, 20, 65)
    draw_text(screen, f"High Score: {high_score}", font_mid, YELLOW, 20, 115)
    draw_text(screen, f"Speed: {int(speed)}", font_small, WHITE, 20, 160)
    draw_text(screen, get_chapter_name(), font_small, GREEN, 20, 190)

    screen.blit(lightning_icon, (20, 270))
    draw_text(screen, "Critical Slash", font_tiny, YELLOW, 58, 277)

    screen.blit(ice_icon, (20, 305))
    draw_text(screen, "Miss fruit = mat 1 mang", font_tiny, CYAN, 58, 312)

    draw_hearts()
    draw_energy_bar()
    draw_boss_hp()
    draw_text(screen, "Control: Hand Tracking", font_tiny, WHITE, 20, 385)


def draw_menu():
    screen.blit(menu_bg, (0, 0))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 90))
    screen.blit(overlay, (0, 0))

    draw_text(screen, "LEGEND OF THE SACRED FRUITS", font_title, WHITE, WIDTH // 2, 80, center=True)
    draw_text(screen, f"High Score: {high_score}", font_big, YELLOW, WIDTH // 2, 135, center=True)
    draw_text(screen, f"Saved Progress Score: {saved_best_score}", font_small, CYAN, WIDTH // 2, 170, center=True)

    draw_button(screen, btn_play, "PLAY", font_mid, (30, 120, 70), WHITE)
    draw_button(screen, btn_continue, "CONTINUE", font_mid, (40, 110, 120), WHITE)
    draw_button(screen, btn_chapter, "CHAPTER SELECT", font_mid, (90, 70, 150), WHITE)
    draw_button(screen, btn_boss, "BOSS MODE", font_mid, (140, 60, 60), WHITE)
    draw_button(screen, btn_help, "HOW TO PLAY", font_mid, (60, 90, 160), WHITE)
    draw_button(screen, btn_story, "LORE", font_mid, (120, 70, 140), WHITE)

    draw_text(screen, "Phim tat: 1-5 vao tung chapter | 9 vao boss", font_small, WHITE, WIDTH // 2, 595, center=True)
    draw_text(screen, "SPACE de bat dau tu dau | C de continue", font_small, WHITE, WIDTH // 2, 625, center=True)


def draw_chapter_select():
    screen.blit(menu_bg, (0, 0))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    screen.blit(overlay, (0, 0))

    draw_text(screen, "CHAPTER SELECT", font_title, YELLOW, WIDTH // 2, 80, center=True)

    labels = [
        "Chapter 1",
        "Chapter 2",
        "Chapter 3",
        "Chapter 4",
        "Final Chapter",
    ]

    for i, rect in enumerate(chapter_buttons):
        draw_button(screen, rect, labels[i], font_mid, (70, 80, 130), WHITE)
        draw_text(screen, chapters[i]["title"], font_tiny, WHITE, rect.centerx, rect.bottom + 18, center=True)

    draw_text(screen, "Chon man de vao thang phan do", font_small, WHITE, WIDTH // 2, 560, center=True)
    draw_button(screen, btn_back, "BACK", font_small, (80, 80, 120), WHITE)


def draw_help():
    screen.blit(menu_bg, (0, 0))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    screen.blit(overlay, (0, 0))

    draw_text(screen, "HOW TO PLAY", font_title, WHITE, WIDTH // 2, 90, center=True)

    lines = [
        "1. Nhan PLAY de bat dau bang camera.",
        "2. Dua ngon tro vao camera de dieu khien.",
        "3. Chem nhanh qua trai cay de ghi diem.",
        "4. Chem bom se mat 1 mang.",
        "5. Bo lo trai cay se mat 1 mang.",
        "6. Combo cao se duoc cong them diem.",
        "7. Quet tay rat nhanh de tao critical slash.",
        "8. Nhan F khi day nang luong de kich hoat Soul Slash.",
        "9. P de tam dung, ESC de ve menu."
    ]

    y = 165
    for line in lines:
        draw_text(screen, line, font_mid, WHITE, WIDTH // 2, y, center=True)
        y += 38

    draw_button(screen, btn_back, "BACK", font_small, (80, 80, 120), WHITE)


def draw_lore():
    screen.blit(menu_bg, (0, 0))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 135))
    screen.blit(overlay, (0, 0))

    draw_text(screen, "THE LEGEND", font_title, YELLOW, WIDTH // 2, 80, center=True)

    lore = (
        "Ngay xua, Khu Vuon Co Dai duoc nuoi boi Trai Tim Mua Vang. "
        "Nhung Ten Thuat Si Tro Tan da danh cap anh sang, gieo bom bong toi vao bau troi, "
        "lam linh qua phat dien va bien mua gat thanh bi kich. "
        "Ban la truyen nhan cuoi cung cua Lua Dao Anh Sang. "
        "Moi lan ban cat trung mot linh qua, ban dang giai phong mot linh hon."
    )

    y = 175
    for line in wrap_text(lore, 48):
        draw_text(screen, line, font_mid, WHITE, WIDTH // 2, y, center=True)
        y += 42

    draw_button(screen, btn_back, "BACK", font_small, (80, 80, 120), WHITE)


def draw_intro():
    screen.blit(menu_bg, (0, 0))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 150))
    screen.blit(overlay, (0, 0))

    draw_text(screen, "PROLOGUE", font_title, YELLOW, WIDTH // 2, 90, center=True)

    intro = (
        "Dem truoc mua gat lon nhat trong mot the ky, tro tan roi nhu mua tren Khu Vuon Co Dai. "
        "Ban thuc giac ben duoi than cay linh thien, trong tay la Lua Dao Anh Sang da ngu quen tram nam. "
        "Tu tren bau troi, nhung linh qua bi loi nguyen bay vut len, keo theo tieng cuoi xa xam cua Vua Bong Toi. "
        "Dem nay, neu ban khong dung day, se khong con binh minh nao cho mua vang nua."
    )

    y = 190
    for line in wrap_text(intro, 54):
        draw_text(screen, line, font_mid, WHITE, WIDTH // 2, y, center=True)
        y += 42

    draw_text(screen, "Nhan ENTER de bat dau hanh trinh", font_small, GREEN, WIDTH // 2, 585, center=True)


def draw_story_screen(chapter_index):
    screen.blit(background, (0, 0))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((5, 8, 18, 185))
    screen.blit(overlay, (0, 0))

    chapter = chapters[chapter_index]
    draw_text(screen, chapter["title"], font_title, YELLOW, WIDTH // 2, 95, center=True)

    box = pygame.Rect(110, 165, WIDTH - 220, 330)
    pygame.draw.rect(screen, (20, 20, 35), box, border_radius=18)
    pygame.draw.rect(screen, WHITE, box, 2, border_radius=18)

    y = 220
    for line in wrap_text(chapter["story"], 55):
        draw_text(screen, line, font_mid, WHITE, WIDTH // 2, y, center=True)
        y += 42

    draw_text(screen, "Nhan ENTER de tiep tuc", font_small, GREEN, WIDTH // 2, 570, center=True)


def draw_boss_intro():
    screen.blit(background, (0, 0))
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((20, 0, 0, 190))
    screen.blit(overlay, (0, 0))

    draw_text(screen, "BOSS BATTLE", font_title, RED, WIDTH // 2, 95, center=True)
    draw_text(screen, "Vua Bong Toi da xuat hien", font_big, WHITE, WIDTH // 2, 155, center=True)

    text = (
        "Tu tam Cay Linh Thien, bong toi vo ra thanh mot sinh vat khong lo. "
        "No khoac len minh vo bom tro tan, hut sach anh sang cua khu vuon va cuoi vao mat ban. "
        "Neu no sup do, Trai Tim Mua Vang se thuc tinh."
    )

    y = 250
    for line in wrap_text(text, 55):
        draw_text(screen, line, font_mid, WHITE, WIDTH // 2, y, center=True)
        y += 42

    draw_text(screen, "Nhan ENTER de khai chien", font_small, YELLOW, WIDTH // 2, 570, center=True)


def draw_pause():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 140))
    screen.blit(overlay, (0, 0))
    draw_text(screen, "PAUSED", font_title, WHITE, WIDTH // 2, HEIGHT // 2 - 20, center=True)
    draw_text(screen, "Nhan P de tiep tuc", font_mid, WHITE, WIDTH // 2, HEIGHT // 2 + 40, center=True)


def draw_game_over():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 165))
    screen.blit(overlay, (0, 0))

    draw_text(screen, "GAME OVER", font_title, RED, WIDTH // 2, HEIGHT // 2 - 80, center=True)
    draw_text(screen, f"Diem cua ban: {score}", font_big, WHITE, WIDTH // 2, HEIGHT // 2 - 10, center=True)
    draw_text(screen, f"High Score: {high_score}", font_mid, YELLOW, WIDTH // 2, HEIGHT // 2 + 35, center=True)
    draw_text(screen, "Bong toi tam thoi lan at khu vuon...", font_small, WHITE, WIDTH // 2, HEIGHT // 2 + 80, center=True)

    draw_button(screen, btn_restart, "RESTART", font_mid, (30, 120, 70), WHITE)
    draw_button(screen, btn_menu, "MENU", font_mid, (120, 60, 60), WHITE)


def draw_victory():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 150))
    screen.blit(overlay, (0, 0))

    draw_text(screen, "VICTORY", font_title, YELLOW, WIDTH // 2, 95, center=True)
    draw_text(screen, "Trai Tim Mua Vang da thuc tinh!", font_big, GREEN, WIDTH // 2, 150, center=True)

    ending = (
        "Khi Vua Bong Toi tan vo trong vet cat cuoi cung, tro tan tan bien vao gio som. "
        "Trai Tim Mua Vang dap tro lai, dong lua xa xam ruc len sac mat troi, "
        "va cac linh qua tro ve vong song cua mua gat. Ten cua ban se duoc khac len than Cay Co Dai "
        "nhu ke da cuu ca mot the gioi khoi dem den."
    )

    y = 245
    for line in wrap_text(ending, 54):
        draw_text(screen, line, font_mid, WHITE, WIDTH // 2, y, center=True)
        y += 42

    draw_text(screen, f"Final Score: {score}", font_big, YELLOW, WIDTH // 2, 525, center=True)
    draw_button(screen, btn_restart, "PLAY AGAIN", font_mid, (30, 120, 70), WHITE)
    draw_button(screen, btn_menu, "MENU", font_mid, (120, 60, 60), WHITE)


def get_screen_offset():
    if screen_shake <= 0:
        return (0, 0)
    return (random.randint(-screen_shake, screen_shake), random.randint(-screen_shake, screen_shake))


def trigger_skill():
    global skill_energy, objects, combo, score
    if skill_energy < 100:
        return

    skill_energy = 0
    removed = 0

    for obj in objects[:]:
        if isinstance(obj, Bomb):
            continue
        add_slash_effect(obj.x, obj.y, critical=True, color=PURPLE)
        add_floating_text("SOUL SLASH", obj.x, obj.y, PURPLE, size=22, life=24)
        objects.remove(obj)
        removed += 1

    if removed > 0:
        combo += removed
        score += removed * 2


running = True

while running:
    dt = clock.tick(FPS)
    mouse_pos = pygame.mouse.get_pos()

    if screen_shake > 0:
        screen_shake -= 1

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if game_state == "menu" and event.key == pygame.K_SPACE:
                start_with_camera_mode()
            elif game_state == "menu" and event.key == pygame.K_c:
                continue_with_camera_mode()
            elif game_state == "menu" and event.key == pygame.K_1:
                start_chapter_with_camera_mode(0)
            elif game_state == "menu" and event.key == pygame.K_2:
                start_chapter_with_camera_mode(1)
            elif game_state == "menu" and event.key == pygame.K_3:
                start_chapter_with_camera_mode(2)
            elif game_state == "menu" and event.key == pygame.K_4:
                start_chapter_with_camera_mode(3)
            elif game_state == "menu" and event.key == pygame.K_5:
                start_chapter_with_camera_mode(4)
            elif game_state == "menu" and event.key == pygame.K_9:
                start_boss_with_camera_mode()

            elif game_state == "intro" and event.key == pygame.K_RETURN:
                game_state = "story"

            elif game_state == "game_over" and event.key == pygame.K_r:
                start_game()

            elif game_state == "playing" and event.key == pygame.K_p:
                game_state = "pause"

            elif game_state == "pause" and event.key == pygame.K_p:
                game_state = "playing"

            elif game_state == "story" and event.key == pygame.K_RETURN:
                story_played.add(current_story_index)
                game_state = "playing"

            elif game_state == "boss_intro" and event.key == pygame.K_RETURN:
                game_state = "playing"

            elif game_state == "playing" and event.key == pygame.K_f:
                trigger_skill()

            elif event.key == pygame.K_LEFTBRACKET and mixer_ok:
                pygame.mixer.music.set_volume(max(0.0, pygame.mixer.music.get_volume() - 0.1))

            elif event.key == pygame.K_RIGHTBRACKET and mixer_ok:
                pygame.mixer.music.set_volume(min(1.0, pygame.mixer.music.get_volume() + 0.1))

            elif event.key == pygame.K_ESCAPE:
                game_state = "menu"

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if game_state == "menu":
                if btn_play.collidepoint(mouse_pos):
                    start_with_camera_mode()
                elif btn_continue.collidepoint(mouse_pos):
                    continue_with_camera_mode()
                elif btn_chapter.collidepoint(mouse_pos):
                    game_state = "chapter_select"
                elif btn_boss.collidepoint(mouse_pos):
                    start_boss_with_camera_mode()
                elif btn_help.collidepoint(mouse_pos):
                    game_state = "help"
                elif btn_story.collidepoint(mouse_pos):
                    game_state = "lore"

            elif game_state == "chapter_select":
                for i, rect in enumerate(chapter_buttons):
                    if rect.collidepoint(mouse_pos):
                        start_chapter_with_camera_mode(i)
                if btn_back.collidepoint(mouse_pos):
                    game_state = "menu"

            elif game_state in ("help", "lore"):
                if btn_back.collidepoint(mouse_pos):
                    game_state = "menu"

            elif game_state == "game_over":
                if btn_restart.collidepoint(mouse_pos):
                    start_game()
                elif btn_menu.collidepoint(mouse_pos):
                    game_state = "menu"

            elif game_state == "victory":
                if btn_restart.collidepoint(mouse_pos):
                    start_game()
                elif btn_menu.collidepoint(mouse_pos):
                    game_state = "menu"

    if game_state == "menu":
        draw_menu()

    elif game_state == "chapter_select":
        draw_chapter_select()

    elif game_state == "help":
        draw_help()

    elif game_state == "lore":
        draw_lore()

    elif game_state == "intro":
        draw_intro()

    elif game_state == "story":
        draw_story_screen(current_story_index)

    elif game_state == "boss_intro":
        draw_boss_intro()

    elif game_state in ("playing", "pause", "game_over", "victory"):
        hand_pos = tracker.get_hand_position() if tracker else None
        speed = hand_speed(prev_hand_pos, hand_pos)
        offset = get_screen_offset()

        screen.blit(background, offset)

        if game_state == "playing":
            chapter_index = get_chapter_index_from_score(score)

            if boss is None and score >= BOSS_TRIGGER_SCORE:
                boss = Boss(boss_img)
                objects.clear()
                game_state = "boss_intro"

            if boss is None:
                spawn_delay = current_spawn_delay(score, SPAWN_DELAY_START, SPAWN_DELAY_MIN, chapter_index + 1)

                if chapter_index not in story_played:
                    current_story_index = chapter_index
                    game_state = "story"
                else:
                    spawn_timer += dt
                    if spawn_timer >= spawn_delay:
                        spawn_timer = 0
                        objects.append(spawn_object(fruit_images, bomb_img, score, chapter_index + 1))

                        if score >= 18 and len(objects) < 2 and score % 4 == 0:
                            objects.append(spawn_object(fruit_images, bomb_img, score, chapter_index + 1))

                        if score >= 40 and len(objects) < 3 and score % 6 == 0:
                            objects.append(spawn_object(fruit_images, bomb_img, score, chapter_index + 1))
            else:
                boss.update()
                extra_spawn = 120 - boss.phase * 20
                if boss.spawn_timer >= extra_spawn:
                    boss.spawn_timer = 0
                    objects.append(spawn_object(fruit_images, bomb_img, score, 5))
                    if boss.phase >= 2:
                        objects.append(spawn_object(fruit_images, bomb_img, score, 5))

            for obj in objects:
                obj.update()

            if hand_pos is not None and speed >= SLASH_SPEED_THRESHOLD:
                critical = speed >= CRITICAL_SPEED_THRESHOLD

                if speed >= SKILL_SPEED_THRESHOLD:
                    skill_energy = min(100, skill_energy + 4)
                else:
                    skill_energy = min(100, skill_energy + 1)

                hit_something = False

                for obj in objects[:]:
                    if check_collision(obj, hand_pos):
                        hit_something = True
                        add_slash_effect(obj.x, obj.y, critical=critical)

                        if isinstance(obj, Bomb):
                            play_sound(bomb_sound)
                            lives -= 1
                            combo = 0
                            screen_shake = 10
                            add_floating_text("BOMB!", obj.x, obj.y, RED, size=30, life=35)
                        else:
                            play_sound(slash_sound or hit_sound)
                            combo += 1
                            gained = 1 + get_combo_bonus(combo)
                            if critical:
                                gained += 1
                                add_floating_text("CRITICAL!", obj.x, obj.y - 35, YELLOW, size=24, life=25)

                            score += gained
                            add_floating_text(f"+{gained}", obj.x, obj.y, WHITE, size=30, life=28)

                        objects.remove(obj)

                if boss is not None and check_boss_collision(boss, hand_pos):
                    if boss.can_take_hit():
                        hit_something = True
                        damage = 2 if critical else 1
                        boss.take_hit(damage)
                        play_sound(hit_sound or slash_sound)
                        screen_shake = 6
                        add_slash_effect(boss.x, boss.y, critical=critical, color=RED)
                        add_floating_text(f"-{damage} HP", boss.x, boss.y - 80, YELLOW, size=26, life=20)
                        score += damage
                        skill_energy = min(100, skill_energy + 3)

                if not hit_something:
                    add_slash_effect(hand_pos[0], hand_pos[1], critical=critical, color=CYAN)

            for obj in objects[:]:
                if obj.is_offscreen():
                    if not isinstance(obj, Bomb):
                        lives -= 1
                        combo = 0
                        add_floating_text("MISS", obj.x, HEIGHT - 60, ORANGE, size=24, life=22)
                    objects.remove(obj)

            if boss is not None and boss.defeated():
                score += 20
                game_state = "victory"

            if score > high_score:
                high_score = score
                save_high_score(HIGH_SCORE_FILE, high_score)

            if score > saved_best_score:
                saved_best_score = score
                save_progress(SAVE_FILE, saved_best_score)

            if lives <= 0:
                play_sound(game_over_sound)
                game_state = "game_over"

        update_effects()

        for obj in objects:
            obj.draw(screen, offset=offset)

        if boss is not None:
            boss.draw(screen, offset=offset)

        trail.update(hand_pos)
        trail.draw(screen, offset=offset)
        draw_effects(offset)

        if hand_pos:
            pygame.draw.circle(screen, WHITE, (hand_pos[0] + offset[0], hand_pos[1] + offset[1]), 8)
            pygame.draw.circle(screen, BLUE, (hand_pos[0] + offset[0], hand_pos[1] + offset[1]), 18, 2)

        if tracker is not None and hand_pos is None and game_state == "playing":
            draw_text(screen, "Khong nhan dien duoc tay", font_small, RED, WIDTH // 2, HEIGHT - 30, center=True)

        draw_hud(speed)
        draw_camera_preview()

        prev_hand_pos = hand_pos

        if game_state == "pause":
            draw_pause()
        elif game_state == "game_over":
            draw_game_over()
        elif game_state == "victory":
            draw_victory()

    pygame.display.flip()

if tracker:
    tracker.release()

pygame.quit()
sys.exit()