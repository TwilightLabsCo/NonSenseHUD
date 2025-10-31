# nonsense_hud_global.py
# NonSense HUD with global key/mouse detection, always-on-top overlay, click-through toggle.
# Works on Windows with pygame, pynput installed.

import os
import time
import ctypes
from ctypes import wintypes
import pygame
from pynput import keyboard, mouse

# --------------------------
# Configuration / Constants
# --------------------------
WINDOW_SIZE = 400
BUTTON_SIZE = 50
BUTTON_RADIUS = 14
MAX_HISTORY = 7
FONT_NAME = "Segoe UI"
RELOAD_COOLDOWN = 3000  # ms
TRANSPARENT_COLOR = (0, 1, 0)  # color-key
FPS_LIMIT = 90

# Colors (RGB)
ICE_LIGHT  = (180, 220, 255)
ICE_DARK   = (40, 80, 120)
ICE_GLOW   = (100, 200, 255)
SHADOW_COLOR = (20, 40, 60)
TEXT_COLOR = (255, 255, 255)
TEXT_PRESSED = (200, 240, 255)
IDLE_ALPHA = 80
PRESSED_ALPHA = 180

# Keys and positions
keys_wasd = ["W", "A", "S", "D"]
keys_ctrl = ["CTRL", "SHIFT", "SPACE", "LMB", "RMB"]
all_keys = keys_wasd + keys_ctrl

rx = WINDOW_SIZE - 3 * BUTTON_SIZE - 40
lx = 30
ty = 190
gapx = BUTTON_SIZE + 10
gapy = 18

wasd_pos = [
    (rx + gapx, ty),
    (rx, ty + BUTTON_SIZE + gapy),
    (rx + gapx, ty + BUTTON_SIZE + gapy),
    (rx + 2 * gapx, ty + BUTTON_SIZE + gapy),
]
ctrl_pos = [(lx, 40 + i * (BUTTON_SIZE + 15)) for i in range(len(keys_ctrl))]
pos_map = dict(zip(all_keys, wasd_pos + ctrl_pos))

# --------------------------
# Windows API setup
# --------------------------
user32 = ctypes.windll.user32

GWL_STYLE   = -16
GWL_EXSTYLE = -20
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040

WS_EX_LAYERED    = 0x00080000
WS_EX_TRANSPARENT= 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST    = 0x00000008
WS_EX_NOACTIVATE = 0x08000000

WS_MINIMIZEBOX = 0x00020000
WS_SYSMENU     = 0x00080000

LWA_COLORKEY = 0x00000001

# --------------------------
# HUD UI helpers
# --------------------------
press_history = []
keys_state = {k: False for k in all_keys}
last_reload = 0
click_through = True

def add_history(label):
    press_history.append((label, pygame.time.get_ticks()))
    if len(press_history) > MAX_HISTORY:
        press_history.pop(0)

def toggle_clickthrough():
    global click_through
    click_through = not click_through
    apply_window_styles()
    add_history(f"CT {'ON' if click_through else 'OFF'}")

def reload_hud():
    global last_reload
    for k in keys_state:
        keys_state[k] = False
    press_history.clear()
    last_reload = pygame.time.get_ticks()
    fade_message(screen, big_font, "NonSense HUD — Reloaded")

# --------------------------
# Window styles
# --------------------------
def RGB_dw(r, g, b):
    return r | (g << 8) | (b << 16)

def safe_set_layered_colorkey(hwnd_local, color_tuple):
    color = RGB_dw(*color_tuple)
    user32.SetLayeredWindowAttributes(hwnd_local, color, 0, LWA_COLORKEY)

def always_on_top(hwnd_local):
    user32.SetWindowPos(hwnd_local, wintypes.HWND(-1), 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW)

def apply_window_styles():
    ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    ex |= (WS_EX_LAYERED | WS_EX_TOPMOST | WS_EX_TOOLWINDOW)
    if click_through:
        ex |= WS_EX_TRANSPARENT
    else:
        ex &= ~WS_EX_TRANSPARENT
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex)

    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    style &= ~WS_MINIMIZEBOX
    style |= WS_SYSMENU
    user32.SetWindowLongW(hwnd, GWL_STYLE, style)

    safe_set_layered_colorkey(hwnd, TRANSPARENT_COLOR)
    always_on_top(hwnd)

# --------------------------
# Global key/mouse listeners
# --------------------------
def start_global_listeners():
    key_map = {
        keyboard.Key.ctrl_l: "CTRL",
        keyboard.Key.shift: "SHIFT",
        keyboard.Key.space: "SPACE",
        keyboard.Key.f8: "F8",
        keyboard.KeyCode.from_char('`'): "GRAVE",
    }
    for c in "WASD":
        key_map[keyboard.KeyCode.from_char(c.lower())] = c
        key_map[keyboard.KeyCode.from_char(c.upper())] = c

    def on_press(k):
        lbl = key_map.get(k, None)
        if lbl and not keys_state.get(lbl, False):
            keys_state[lbl] = True
            add_history(lbl)
            if lbl == "F8":
                toggle_clickthrough()
            elif lbl == "GRAVE" and pygame.time.get_ticks() - last_reload >= RELOAD_COOLDOWN:
                reload_hud()

    def on_release(k):
        lbl = key_map.get(k, None)
        if lbl:
            keys_state[lbl] = False

    kb_listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    kb_listener.daemon = True
    kb_listener.start()

    def on_click(x, y, button, pressed):
        if button == mouse.Button.left:
            keys_state["LMB"] = pressed
            if pressed: add_history("LMB")
        elif button == mouse.Button.right:
            keys_state["RMB"] = pressed
            if pressed: add_history("RMB")

    mouse_listener = mouse.Listener(on_click=on_click)
    mouse_listener.daemon = True
    mouse_listener.start()

# --------------------------
# Drawing
# --------------------------
def draw_button(surf, col, rect, rad, pressed):
    x, y, w, h = rect
    sh = pygame.Surface((w+4, h+4), pygame.SRCALPHA)
    pygame.draw.rect(sh, (*SHADOW_COLOR, 100), (0, 0, w+4, h+4), border_radius=rad)
    surf.blit(sh, (x+3, y+3))

    g_alpha = 40 if pressed else 30
    g_col = ICE_DARK if pressed else ICE_GLOW
    gl = pygame.Surface((w+8, h+8), pygame.SRCALPHA)
    pygame.draw.rect(gl, (*g_col, g_alpha), (0, 0, w+8, h+8), border_radius=rad+2)
    surf.blit(gl, (x-4, y-4))

    btn = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(btn, (*col, PRESSED_ALPHA if pressed else IDLE_ALPHA), (0, 0, w, h), border_radius=rad)
    border = ICE_GLOW if not pressed else ICE_DARK
    pygame.draw.rect(btn, (*border, 200), (0, 0, w, h), width=2, border_radius=rad)
    surf.blit(btn, (x, y))

def render_text(surf, txt, rect, fnt, pressed):
    col = TEXT_PRESSED if pressed else TEXT_COLOR
    sh = fnt.render(txt, True, SHADOW_COLOR)
    sh.set_alpha(150)
    t = fnt.render(txt, True, col)
    cx = rect[0] + rect[2] // 2
    cy = rect[1] + rect[3] // 2
    surf.blit(sh, sh.get_rect(center=(cx+1, cy+1)))
    surf.blit(t, t.get_rect(center=(cx, cy)))

def draw_fps(screen, fps_font, clock):
    txt = f"FPS: {int(clock.get_fps())}"
    sh = fps_font.render(txt, True, SHADOW_COLOR)
    sh.set_alpha(150)
    rend = fps_font.render(txt, True, TEXT_COLOR)
    screen.blit(sh, (WINDOW_SIZE - 69, 11))
    screen.blit(rend, (WINDOW_SIZE - 70, 10))

def draw_history(screen, hist_font):
    x0, y0 = WINDOW_SIZE - 220, 35
    now = pygame.time.get_ticks()
    for i, (lbl, t) in enumerate(reversed(press_history)):
        sec = (now - t) // 1000
        txt = f"{lbl} pressed {sec}s ago" if sec else f"{lbl} pressed"
        sh = hist_font.render(txt, True, SHADOW_COLOR)
        sh.set_alpha(150)
        rend = hist_font.render(txt, True, TEXT_COLOR)
        y = y0 + i * 20
        screen.blit(sh, (x0 + 1, y + 1))
        screen.blit(rend, (x0, y))

def fade_message(screen, big_font, text):
    start = pygame.time.get_ticks()
    lc = pygame.time.Clock()
    while pygame.time.get_ticks() - start < 2100:
        elapsed = pygame.time.get_ticks() - start
        if elapsed < 700:
            alpha = int(255 * (elapsed / 700))
        elif elapsed < 1400:
            alpha = 255
        else:
            alpha = max(0, int(255 * (1 - (elapsed - 1400) / 700)))
        screen.fill(TRANSPARENT_COLOR)
        sh = big_font.render(text, True, SHADOW_COLOR)
        sh.set_alpha(int(alpha * 0.6))
        msg = big_font.render(text, True, ICE_GLOW)
        msg.set_alpha(alpha)
        sr = sh.get_rect(center=(WINDOW_SIZE // 2 + 2, WINDOW_SIZE // 2 + 2))
        mr = msg.get_rect(center=(WINDOW_SIZE // 2, WINDOW_SIZE // 2))
        screen.blit(sh, sr)
        screen.blit(msg, mr)
        pygame.display.update()
        lc.tick(60)

# --------------------------
# Main
# --------------------------
def main():
    global hwnd, screen, big_font

    os.environ['SDL_VIDEO_WINDOW_POS'] = "0,680"
    pygame.init()
    clock = pygame.time.Clock()

    screen = pygame.display.set_mode((WINDOW_SIZE, WINDOW_SIZE), pygame.NOFRAME | pygame.SRCALPHA)
    pygame.display.set_caption("NonSense HUD")

    font = pygame.font.SysFont(FONT_NAME, int(BUTTON_SIZE * 0.46), bold=True)
    fps_font = pygame.font.SysFont(FONT_NAME, 18, bold=True)
    hist_font = pygame.font.SysFont(FONT_NAME, 16)
    big_font = pygame.font.SysFont(FONT_NAME, 22, bold=True)
    vac_font = pygame.font.SysFont(FONT_NAME, 16)

    hwnd = pygame.display.get_wm_info().get('window')
    if not hwnd:
        print("Could not get window handle. Exiting.")
        pygame.quit()
        return

    apply_window_styles()

    fade_message(screen, big_font, "NonSense HUD — Ready")

    running = True
    try:
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            screen.fill(TRANSPARENT_COLOR)

            for lbl in all_keys:
                pos = pos_map[lbl]
                pressed = keys_state.get(lbl, False)
                col = ICE_DARK if pressed else ICE_LIGHT
                rect = (pos[0], pos[1], BUTTON_SIZE, BUTTON_SIZE)
                draw_button(screen, col, rect, BUTTON_RADIUS, pressed)
                render_text(screen, lbl, rect, font, pressed)

            # branding
            cx = rx + gapx * 1.5
            by = ty + BUTTON_SIZE * 2 + gapy + 35
            sh1 = big_font.render("NonSense HUD", True, SHADOW_COLOR)
            sh1.set_alpha(150)
            sh2 = vac_font.render("Don't get VAC'd", True, SHADOW_COLOR)
            sh2.set_alpha(150)
            br1 = big_font.render("NonSense HUD", True, ICE_GLOW)
            br2 = vac_font.render("Don't get VAC'd", True, TEXT_COLOR)
            screen.blit(sh1, sh1.get_rect(center=(cx + 1, by + 1)))
            screen.blit(br1, br1.get_rect(center=(cx, by)))
            screen.blit(sh2, sh2.get_rect(center=(cx + 1, by + 23)))
            screen.blit(br2, br2.get_rect(center=(cx, by + 22)))

            draw_fps(screen, fps_font, clock)
            draw_history(screen, hist_font)

            pygame.display.update()
            always_on_top(hwnd)
            clock.tick(FPS_LIMIT)

    except KeyboardInterrupt:
        pass
    finally:
        pygame.quit()

if __name__ == "__main__":
    start_global_listeners()
    main()
