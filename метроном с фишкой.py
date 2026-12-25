import math
import numpy as np
import pygame

pygame.mixer.pre_init(44100, -16, 2, 256)
pygame.init()

WIDTH, HEIGHT = 640, 440
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Metronome + Turtle Edition")
clock = pygame.time.Clock()

def make_click(freq, duration=0.045, vol=0.45):
    sr = 44100
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    env = np.exp(-t * 65.0)
    wave = np.sin(2 * np.pi * freq * t) * env * vol
    return pygame.sndarray.make_sound((np.column_stack((wave, wave)) * 32767).astype(np.int16))

snd_high = make_click(1150, 0.05, 0.55)
snd_low = make_click(760, 0.04, 0.40)

font_xl = pygame.font.SysFont("Arial", 54, bold=True)
font_lg = pygame.font.SysFont("Arial", 22, bold=True)
font_md = pygame.font.SysFont("Arial", 16, bold=True)
font_sm = pygame.font.SysFont("Arial", 14)

bpm = 120
is_playing = False
beats_per_bar = 4
current_beat = 0
last_tick_time = 0.0
flash_alpha = 0.0
turtle_x = -80.0
dragging_slider = False
knob_broken = False
knob_x, knob_y = 0.0, 0.0
knob_vx, knob_vy = 0.0, 0.0
dragging_free_knob = False
last_drag_pos = (0, 0)

def make_pop_sound():
    sr = 44100
    t = np.linspace(0, 0.08, int(sr * 0.08), endpoint=False)
    wave = np.sin(2 * np.pi * np.linspace(600, 180, len(t)) * t) * 0.35
    return pygame.sndarray.make_sound((np.column_stack((wave, wave)) * 32767).astype(np.int16))

snd_pop = make_pop_sound()
turtle_hurt_timer = 0.0

def make_ouch_sound():
    sr = 44100
    t = np.linspace(0, 0.14, int(sr * 0.14), endpoint=False)
    wave = np.sin(2 * np.pi * np.linspace(380, 560, len(t)) * t) * 0.3
    return pygame.sndarray.make_sound((np.column_stack((wave, wave)) * 32767).astype(np.int16))

snd_ouch = make_ouch_sound()

slider_rect = pygame.Rect(140, 205, 360, 12)
btn_minus = pygame.Rect(85, 193, 36, 36)
btn_plus = pygame.Rect(519, 193, 36, 36)
btn_play = pygame.Rect(220, 245, 200, 48)
btn_sig = pygame.Rect(WIDTH - 105, 18, 85, 32)
def set_bpm(val):
    global bpm
    bpm = max(30, min(240, int(val)))

def draw_turtle(surf, x, y, step_phase):
    leg_swing = math.sin(step_phase) * 5
    pygame.draw.circle(surf, (85, 175, 95), (int(x - 16 + leg_swing), int(y + 14)), 6)
    pygame.draw.circle(surf, (85, 175, 95), (int(x + 16 - leg_swing), int(y + 14)), 6)
    pygame.draw.polygon(surf, (85, 175, 95), [(x - 26, y + 6), (x - 36, y + 8), (x - 26, y + 11)])
    pygame.draw.circle(surf, (95, 195, 105), (int(x + 30), int(y + 4)), 9)
    pygame.draw.circle(surf, (20, 22, 26), (int(x + 33), int(y + 2)), 2)
    pygame.draw.arc(surf, (45, 125, 65), (x - 26, y - 16, 52, 42), 0, math.pi, 18)
    pygame.draw.ellipse(surf, (55, 145, 75), (x - 26, y - 14, 52, 26))
    pygame.draw.ellipse(surf, (35, 95, 50), (x - 26, y - 14, 52, 26), 2)
    pygame.draw.line(surf, (215, 195, 95), (x - 27, y + 10), (x + 27, y + 10), 4)

running = True
while running:
    dt = clock.tick(60) / 1000.0
    now = pygame.time.get_ticks() / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_r and knob_broken:
                knob_broken = False
                dragging_free_knob = False
                set_bpm(60)
            elif event.key == pygame.K_SPACE:
                is_playing = not is_playing
                if is_playing:
                    current_beat = 0
                    last_tick_time = now - (60.0 / bpm)
            elif event.key == pygame.K_LEFT and not knob_broken:
                set_bpm(bpm - 1)
            elif event.key == pygame.K_RIGHT and not knob_broken:
                set_bpm(bpm + 1)
        elif event.type == pygame.MOUSEWHEEL and not knob_broken:
            set_bpm(bpm + event.y * 2)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if knob_broken and math.hypot(event.pos[0] - knob_x, event.pos[1] - knob_y) <= 26:
                dragging_free_knob = True
                knob_vx, knob_vy = 0.0, 0.0
                last_drag_pos = event.pos
            elif btn_minus.collidepoint(event.pos):
                knob_broken = False
                set_bpm(bpm - 5)
            elif btn_plus.collidepoint(event.pos):
                knob_broken = False
                set_bpm(bpm + 5)
            elif btn_play.collidepoint(event.pos):
                is_playing = not is_playing
                if is_playing:
                    current_beat = 0
                    last_tick_time = now - (60.0 / bpm)
            elif btn_sig.collidepoint(event.pos):
                beats_per_bar = {4: 3, 3: 2, 2: 6, 6: 4}[beats_per_bar]
                current_beat = 0
            elif not knob_broken and slider_rect.inflate(16, 20).collidepoint(event.pos):
                dragging_slider = True
                ratio = (event.pos[0] - slider_rect.x) / slider_rect.w
                set_bpm(30 + ratio * 210)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            dragging_slider = False
            dragging_free_knob = False
        elif event.type == pygame.MOUSEMOTION:
            if dragging_free_knob:
                knob_vx = (event.pos[0] - last_drag_pos[0]) / max(0.005, dt) * 0.65
                knob_vy = (event.pos[1] - last_drag_pos[1]) / max(0.005, dt) * 0.65
                knob_x, knob_y = float(event.pos[0]), float(event.pos[1])
                last_drag_pos = event.pos
            elif dragging_slider and not knob_broken:
                if event.pos[0] < slider_rect.x - 18:
                    knob_broken = True
                    dragging_slider = False
                    dragging_free_knob = True
                    knob_x, knob_y = float(event.pos[0]), float(slider_rect.centery)
                    last_drag_pos = event.pos
                    snd_pop.play()
                else:
                    ratio = (event.pos[0] - slider_rect.x) / slider_rect.w
                    set_bpm(30 + ratio * 210)

    if knob_broken and not dragging_free_knob:
        knob_vy += 1350.0 * dt
        knob_x += knob_vx * dt
        knob_y += knob_vy * dt
        knob_vx *= 0.992
        if knob_x < 12:
            knob_x, knob_vx = 12.0, abs(knob_vx) * 0.72
        elif knob_x > WIDTH - 12:
            knob_x, knob_vx = float(WIDTH - 12), -abs(knob_vx) * 0.72
        if knob_y > HEIGHT - 12:
            knob_y = float(HEIGHT - 12)
            knob_vy = -abs(knob_vy) * 0.68
            knob_vx *= 0.88
            if abs(knob_vy) < 45:
                knob_vy = 0.0
        elif knob_y < 12:
            knob_y, knob_vy = 12.0, abs(knob_vy) * 0.7

    turtle_hurt_timer = max(0.0, turtle_hurt_timer - dt)
    if knob_broken and bpm < 60:
        if math.hypot(knob_x - turtle_x, knob_y - 388) < 42:
            if turtle_hurt_timer <= 0.2:
                snd_ouch.play()
            turtle_hurt_timer = 1.6
            knob_vy = -max(260.0, abs(knob_vy) * 0.85)
            knob_vx = (knob_x - turtle_x) * 8.0
            knob_y = 344.0

    if is_playing:
        interval = 60.0 / bpm
        if now - last_tick_time >= interval:
            last_tick_time = now
            current_beat = (current_beat % beats_per_bar) + 1
            flash_alpha = 1.0
            if current_beat == 1: snd_high.play()
            else: snd_low.play()

    flash_alpha = max(0.0, flash_alpha - dt * 5.0)
    screen.fill((20, 22, 28))
    pygame.draw.rect(screen, (30, 33, 42), (24, 14, WIDTH - 48, 295), border_radius=14)
    screen.blit(font_md.render("METRONOME", True, (156, 163, 175)), (42, 25))

    pygame.draw.rect(screen, (42, 46, 58), btn_sig, border_radius=8)
    sig_txt = font_md.render(f"{beats_per_bar}/4" if beats_per_bar != 6 else "6/8", True, (243, 244, 246))
    screen.blit(sig_txt, (btn_sig.centerx - sig_txt.get_width() // 2, btn_sig.centery - sig_txt.get_height() // 2))

    dot_spacing = 46
    start_x = WIDTH // 2 - ((beats_per_bar - 1) * dot_spacing) // 2
    for b in range(1, beats_per_bar + 1):
        active = is_playing and (b == current_beat)
        col = (255, 0, 51) if (active and b == 1) else ((52, 211, 153) if active else (45, 50, 62))
        pygame.draw.circle(screen, col, (start_x + (b - 1) * dot_spacing, 72), 14 if active else 11)

    bpm_col = (255, 95, 95) if knob_broken else ((255, 195, 65) if bpm < 60 else (243, 244, 246))
    bpm_surf = font_xl.render("ERR" if knob_broken else f"{bpm}", True, bpm_col)
    screen.blit(bpm_surf, (WIDTH // 2 - bpm_surf.get_width() // 2, 102))
    lbl_txt = "ОЙ! ТЫ СЛОМАЛ ПОЛЗУНОК! [R] или [+] — починить" if knob_broken else "BPM (ударов в минуту)"
    lbl_bpm = font_sm.render(lbl_txt, True, (255, 140, 140) if knob_broken else (156, 163, 175))
    screen.blit(lbl_bpm, (WIDTH // 2 - lbl_bpm.get_width() // 2, 165))

    pygame.draw.rect(screen, (42, 46, 58), btn_minus, border_radius=8)
    pygame.draw.rect(screen, (42, 46, 58), btn_plus, border_radius=8)
    screen.blit(font_lg.render("-", True, (243, 244, 246)), (btn_minus.centerx - 4, btn_minus.centery - 13))
    screen.blit(font_lg.render("+", True, (243, 244, 246)), (btn_plus.centerx - 6, btn_plus.centery - 13))

    pygame.draw.rect(screen, (45, 50, 62), slider_rect, border_radius=6)
    if not knob_broken:
        kx = int(slider_rect.x + ((bpm - 30) / 210.0) * slider_rect.w)
        pygame.draw.rect(screen, (255, 0, 51), (slider_rect.x, slider_rect.y, kx - slider_rect.x, slider_rect.h), border_radius=6)
        pygame.draw.circle(screen, (255, 255, 255), (kx, slider_rect.centery), 10)

    play_col = (220, 38, 38) if is_playing else (255, 0, 51)
    pygame.draw.rect(screen, play_col, btn_play, border_radius=10)
    p_txt = font_lg.render("СТОП" if is_playing else "СТАРТ", True, (255, 255, 255))
    screen.blit(p_txt, (btn_play.centerx - p_txt.get_width() // 2, btn_play.centery - p_txt.get_height() // 2))

    if bpm < 60:
        turtle_x += (18.0 + (bpm / 60.0) * 14.0) * dt
        if turtle_x > WIDTH + 60:
            turtle_x = -60.0
        warn = font_lg.render("МОЖНО БЫСТРЕЕ!", True, (255, 195, 65))
        screen.blit(warn, (WIDTH // 2 - warn.get_width() // 2, 326))
        draw_turtle(screen, turtle_x, 388, turtle_x * 0.25)
        if turtle_hurt_timer > 0:
            ouch_surf = font_md.render("МНЕ БОЛЬНО!", True, (255, 85, 85))
            bx = int(max(10, min(WIDTH - ouch_surf.get_width() - 24, turtle_x - ouch_surf.get_width() // 2 - 6)))
            by = 342
            pygame.draw.rect(screen, (38, 22, 26), (bx, by, ouch_surf.get_width() + 14, 24), border_radius=6)
            pygame.draw.rect(screen, (255, 85, 85), (bx, by, ouch_surf.get_width() + 14, 24), 1, border_radius=6)
            screen.blit(ouch_surf, (bx + 7, by + 3))
    else:
        hint = font_sm.render("Пробел: Старт/Стоп  •  Стрелки / колесо: темп  •  Потяни ниже 30 BPM...", True, (120, 128, 142))
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, 365))

    if knob_broken:
        pygame.draw.circle(screen, (255, 0, 51), (int(knob_x), int(knob_y)), 12)
        pygame.draw.circle(screen, (255, 255, 255), (int(knob_x), int(knob_y)), 10)

    pygame.display.flip()

pygame.quit()
