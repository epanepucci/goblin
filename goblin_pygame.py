#!/usr/bin/env python3
"""Goblin — pygame re-implementation of the classic 1983 BASIC game.

Capture the sad-faced creatures with your goblin while dodging obstacles.
  O = move left   P = move right   Q = quit
"""

import sys
import math
import random
import collections

import pygame

# ── window / grid ─────────────────────────────────────────────────────────────
CELL = 40
COLS = 26
ROWS = 20
W, H = COLS * CELL, ROWS * CELL
FPS  = 60

# ── palette ───────────────────────────────────────────────────────────────────
BG      = (10,  10,  26)
GRID_C  = (20,  20,  44)
HUD_BG  = ( 5,   5,  18)
GOB_C   = (72,  199, 112)
GOB_DRK = (42,  140,  75)
SAD_C   = (255, 210,   0)
HAPPY_C = ( 0,  206, 209)
BLK_C   = (160,  40,  40)
BLK_HI  = (210,  80,  80)
BLK_SH  = (100,  20,  20)
TEXT_C  = (220, 220, 220)
DIM_C   = ( 90,  90, 110)
CRASH_C = (255,  80,  80)

# ── game constants ────────────────────────────────────────────────────────────
N_OBS    = 22
N_FACES  = 10
TICK0    = 220   # ms per upward step at score 0
TICK_MIN = 70    # fastest possible


def step_ms(score: int) -> int:
    return max(TICK_MIN, TICK0 - score * 5)


# ── field generation ──────────────────────────────────────────────────────────
def new_field() -> tuple[set, set]:
    """Random obstacles + sad faces; bottom two rows always clear."""
    rows  = list(range(2, ROWS - 2))
    cols  = list(range(1, COLS - 1))
    obs: set   = set()
    faces: set = set()
    while len(obs) < N_OBS:
        obs.add((random.choice(rows), random.choice(cols)))
    while len(faces) < N_FACES:
        p = (random.choice(rows), random.choice(cols))
        if p not in obs:
            faces.add(p)
    return obs, faces


# ── drawing helpers ───────────────────────────────────────────────────────────
def cell_xy(row: int, col: int) -> tuple[int, int]:
    return col * CELL, row * CELL


def draw_block(surf: pygame.Surface, row: int, col: int) -> None:
    x, y = cell_xy(row, col)
    pad  = CELL // 7
    rect = pygame.Rect(x + pad, y + pad, CELL - pad * 2, CELL - pad * 2)
    pygame.draw.rect(surf, BLK_C, rect, border_radius=4)
    pygame.draw.line(surf, BLK_HI, rect.topleft,    rect.topright,    2)
    pygame.draw.line(surf, BLK_HI, rect.topleft,    rect.bottomleft,  2)
    pygame.draw.line(surf, BLK_SH, rect.bottomleft, rect.bottomright, 2)
    pygame.draw.line(surf, BLK_SH, rect.topright,   rect.bottomright, 2)


def _mouth_pts(cx: int, cy: int, rad: int, happy: bool) -> list[tuple[int, int]]:
    """Arc points for a mouth. happy=True → smile, False → frown."""
    mr  = rad // 2
    my  = cy + rad // 3          # mouth centre y (below face centre)
    # t from 0→π: sin positive → arc dips downward on screen = frown
    # t from π→2π: sin negative → arc rises upward on screen = smile
    sa  = math.pi if happy else 0.0
    ea  = 2 * math.pi if happy else math.pi
    pts = []
    for i in range(13):
        t   = sa + (ea - sa) * i / 12
        pts.append((int(cx + mr * math.cos(t)),
                    int(my + (mr // 2) * math.sin(t))))
    return pts


def draw_face(surf: pygame.Surface, row: int, col: int,
              color: tuple, happy: bool = False) -> None:
    x, y = cell_xy(row, col)
    cx   = x + CELL // 2
    cy   = y + CELL // 2
    rad  = CELL // 3

    pygame.draw.circle(surf, color, (cx, cy), rad)
    pygame.draw.circle(surf, BG, (cx, cy), rad, 2)  # outline

    # eyes
    ey = cy - rad // 4
    er = max(2, rad // 5)
    pygame.draw.circle(surf, BG, (cx - rad // 3, ey), er)
    pygame.draw.circle(surf, BG, (cx + rad // 3, ey), er)

    # mouth
    pts   = _mouth_pts(cx, cy, rad, happy)
    thick = max(2, rad // 5)
    if len(pts) >= 2:
        pygame.draw.lines(surf, BG, False, pts, thick)


def draw_goblin(surf: pygame.Surface, row: int, col: int,
                crashed: bool = False) -> None:
    x, y = cell_xy(row, col)
    cx   = x + CELL // 2
    cy   = y + CELL // 2
    br   = CELL // 3

    if crashed:
        m = CELL // 5
        pygame.draw.line(surf, CRASH_C, (x + m, y + m),        (x + CELL - m, y + CELL - m), 4)
        pygame.draw.line(surf, CRASH_C, (x + CELL - m, y + m), (x + m,        y + CELL - m), 4)
        return

    # horns
    pygame.draw.polygon(surf, GOB_DRK, [
        (cx - br,           cy - br // 2),
        (cx - br - br // 2, cy - br * 3 // 2),
        (cx - br // 3,      cy - br // 2),
    ])
    pygame.draw.polygon(surf, GOB_DRK, [
        (cx + br,           cy - br // 2),
        (cx + br + br // 2, cy - br * 3 // 2),
        (cx + br // 3,      cy - br // 2),
    ])

    # body
    pygame.draw.ellipse(surf, GOB_C,
                        (cx - br, cy - br // 2, br * 2, br + br // 2))

    # eyes (yellow slits)
    ey = cy
    er = max(2, br // 4)
    for ex in (cx - br // 3, cx + br // 3):
        pygame.draw.circle(surf, (255, 230, 0), (ex, ey), er)
        pygame.draw.circle(surf, BG,            (ex, ey), max(1, er // 2))


def draw_grid(surf: pygame.Surface) -> None:
    for r in range(1, ROWS):
        pygame.draw.line(surf, GRID_C, (0, r * CELL), (W, r * CELL))
    for c in range(1, COLS):
        pygame.draw.line(surf, GRID_C, (c * CELL, CELL), (c * CELL, H))


def draw_hud(surf: pygame.Surface, font: pygame.font.Font,
             score: int, best: int) -> None:
    pygame.draw.rect(surf, HUD_BG, (0, 0, W, CELL))
    surf.blit(font.render(f'SCORE  {score:>5}', True, TEXT_C), (14, 10))
    hint = font.render('O ←    P →    Q quit', True, DIM_C)
    surf.blit(hint, (W // 2 - hint.get_width() // 2, 10))
    bt = font.render(f'BEST  {best:>5}', True, DIM_C)
    surf.blit(bt, (W - bt.get_width() - 14, 10))


def render_frame(surf: pygame.Surface, font: pygame.font.Font,
                 score: int, best: int,
                 obs: set, faces: set,
                 grow: int, gcol: int,
                 crashed: bool = False) -> None:
    surf.fill(BG)
    draw_grid(surf)
    for r, c in obs:
        draw_block(surf, r, c)
    fc = HAPPY_C if crashed else SAD_C
    for r, c in faces:
        draw_face(surf, r, c, fc, happy=crashed)
    draw_goblin(surf, grow, gcol, crashed=crashed)
    draw_hud(surf, font, score, best)


# ── screens ───────────────────────────────────────────────────────────────────
def splash_screen(surf: pygame.Surface,
                  font: pygame.font.Font,
                  big_font: pygame.font.Font) -> None:
    surf.fill(BG)

    title = big_font.render('G O B L I N', True, GOB_C)
    surf.blit(title, (W // 2 - title.get_width() // 2, 60))

    # Draw a small goblin, sad face, and block as icons
    _icon_row = 7   # centred in the middle band
    draw_goblin(surf, _icon_row, COLS // 2)

    # instruction lines
    lines = [
        ('Capture the sad faces', SAD_C),
        ('Avoid the obstacles',   BLK_C),
        ('',                      DIM_C),
        ('O = move left',         TEXT_C),
        ('P = move right',        TEXT_C),
        ('Q = quit',              TEXT_C),
        ('',                      DIM_C),
        ('--- press any key ---', DIM_C),
    ]
    # draw icons alongside first two lines
    label_y = _icon_row * CELL + CELL + 20
    # sad face icon
    ix = W // 2 - 130
    draw_face(surf, 0, 0, SAD_C)   # dummy call to warm up; real ones below
    # draw icons at fixed pixel positions
    _face_surf = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
    _blk_surf  = pygame.Surface((CELL, CELL), pygame.SRCALPHA)

    y = label_y
    for i, (text, color) in enumerate(lines):
        rendered = font.render(text, True, color)
        surf.blit(rendered, (W // 2 - rendered.get_width() // 2, y))
        y += font.get_height() + 6

    # Draw small icons inline with first two lines (capture / avoid)
    icon_y0 = label_y
    # sad face — left of "Capture" line
    pygame.draw.circle(surf, SAD_C,
                       (W // 2 - 135, icon_y0 + font.get_height() // 2), 10)
    pygame.draw.circle(surf, BG,
                       (W // 2 - 140, icon_y0 + font.get_height() // 2 - 3), 2)
    pygame.draw.circle(surf, BG,
                       (W // 2 - 130, icon_y0 + font.get_height() // 2 - 3), 2)
    # block — left of "Avoid" line
    icon_y1 = label_y + font.get_height() + 6
    pygame.draw.rect(surf, BLK_C,
                     (W // 2 - 141, icon_y1 + 3, 14, 14), border_radius=2)

    pygame.display.flip()
    _wait_key()


def ask_play_again(surf: pygame.Surface, font: pygame.font.Font,
                   big_font: pygame.font.Font) -> bool:
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 170))
    surf.blit(overlay, (0, 0))
    m1 = big_font.render('C R A S H !', True, CRASH_C)
    m2 = font.render('Play again?   Y / N', True, TEXT_C)
    surf.blit(m1, (W // 2 - m1.get_width() // 2, H // 2 - 55))
    surf.blit(m2, (W // 2 - m2.get_width() // 2, H // 2 + 10))
    pygame.display.flip()
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                _quit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_y:
                    return True
                if ev.key in (pygame.K_n, pygame.K_q, pygame.K_ESCAPE):
                    return False


def _wait_key() -> None:
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                _quit()
            if ev.type == pygame.KEYDOWN:
                return


def _quit() -> None:
    pygame.quit()
    sys.exit()


# ── game round ────────────────────────────────────────────────────────────────
def play_round(surf: pygame.Surface,
               font: pygame.font.Font,
               clock: pygame.time.Clock,
               best: int) -> int | None:
    """
    Play one round; returns final score, or None if the player pressed Q.
    """
    gcol  = COLS // 2
    grow  = ROWS - 2
    obs, faces = new_field()
    score = 0
    moves: collections.deque = collections.deque()
    last_step = pygame.time.get_ticks()

    while True:
        clock.tick(FPS)

        # input
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                _quit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_o:
                    moves.append(-1)
                elif ev.key == pygame.K_p:
                    moves.append(1)
                elif ev.key in (pygame.K_q, pygame.K_ESCAPE):
                    return None

        # step
        now = pygame.time.get_ticks()
        if now - last_step >= step_ms(score):
            last_step = now

            # one queued horizontal move (the "GET delay" effect)
            if moves:
                gcol = max(1, min(COLS - 2, gcol + moves.popleft()))

            # move goblin up; wrap at top
            grow -= 1
            if grow < 1:
                grow = ROWS - 2

            pos = (grow, gcol)

            if pos in obs:                      # crash!
                render_frame(surf, font, score, max(score, best),
                             obs, faces, grow, gcol, crashed=True)
                pygame.display.flip()
                pygame.time.wait(800)
                return score

            if pos in faces:                    # captured a face
                faces.discard(pos)
                score += 1
                if not faces:                   # cleared the board
                    obs, faces = new_field()
                    grow = ROWS - 2

        render_frame(surf, font, score, max(score, best),
                     obs, faces, grow, gcol)
        pygame.display.flip()


# ── entry point ───────────────────────────────────────────────────────────────
def main() -> None:
    pygame.init()
    surf  = pygame.display.set_mode((W, H))
    pygame.display.set_caption('Goblin')
    clock = pygame.time.Clock()

    font     = pygame.font.SysFont('monospace', 20, bold=True)
    big_font = pygame.font.SysFont('monospace', 44, bold=True)

    splash_screen(surf, font, big_font)

    best = 0
    while True:
        score = play_round(surf, font, clock, best)
        if score is None:
            break
        if score > best:
            best = score
        if not ask_play_again(surf, font, big_font):
            break

    _quit()


if __name__ == '__main__':
    main()
