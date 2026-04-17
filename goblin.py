#!/usr/bin/env python3
"""Goblin — terminal adaptation of the classic 1983 BASIC game.

Capture the sad faces with your goblin (♠) while dodging obstacles (█).
O = move left   P = move right   Q = quit
"""

import curses
import random
import time
import collections

GOBLIN = '♠'
SAD    = '☹'
HAPPY  = '☺'
BLOCK  = '█'

N_OBS    = 18
N_FACES  = 8
TICK0    = 0.20   # seconds per upward step at score 0
TICK_MIN = 0.07   # fastest possible step


def step_delay(score: int) -> float:
    return max(TICK_MIN, TICK0 - score * 0.005)


def new_field(h: int, w: int) -> tuple[set, set]:
    """Random obstacles + sad faces, keeping the bottom two rows clear."""
    rows  = list(range(2, h - 2))
    cols  = list(range(1, w - 1))
    obs: set   = set()
    faces: set = set()
    if not rows or not cols:
        return obs, faces
    for _ in range(N_OBS * 30):
        if len(obs) >= N_OBS:
            break
        obs.add((random.choice(rows), random.choice(cols)))
    for _ in range(N_FACES * 30):
        if len(faces) >= N_FACES:
            break
        p = (random.choice(rows), random.choice(cols))
        if p not in obs:
            faces.add(p)
    return obs, faces


def draw(scr, score: int, best: int,
         obs: set, faces: set,
         grow: int, gcol: int,
         h: int, w: int,
         pal: dict, crashed: bool = False) -> None:
    scr.erase()
    # Status bar
    try:
        scr.addstr(0, 0, f' Score: {score:<5} Best: {best:<5}', pal['info'])
        hint = ' O←  P→  Q:quit '
        scr.addstr(0, max(0, w - len(hint) - 1), hint, pal['info'])
    except curses.error:
        pass
    # Obstacles
    for r, c in obs:
        if 0 < r < h and 0 < c < w - 1:
            try:
                scr.addch(r, c, BLOCK, pal['block'])
            except curses.error:
                pass
    # Faces
    face_ch  = HAPPY       if crashed else SAD
    face_pal = pal['happy'] if crashed else pal['sad']
    for r, c in faces:
        if 0 < r < h and 0 < c < w - 1:
            try:
                scr.addch(r, c, face_ch, face_pal)
            except curses.error:
                pass
    # Goblin
    if 0 < grow < h and 0 < gcol < w - 1:
        ch  = 'X'          if crashed else GOBLIN
        col = pal['crash'] if crashed else pal['gob']
        try:
            scr.addch(grow, gcol, ch, col)
        except curses.error:
            pass
    scr.refresh()


def splash(scr, pal: dict) -> None:
    h, w = scr.getmaxyx()
    scr.clear()
    art = [
        f'  {GOBLIN}   G O B L I N   {GOBLIN}  ',
        '',
        f'  Capture the {SAD} sad faces  ',
        f'  Avoid the  {BLOCK} obstacles  ',
        '',
        '  O = move left',
        '  P = move right',
        '  Q = quit',
        '',
        '  ── Press any key to begin ──',
    ]
    top = h // 2 - len(art) // 2
    for i, ln in enumerate(art):
        col  = max(0, w // 2 - len(ln) // 2)
        attr = pal['gob'] | curses.A_BOLD if i == 0 else pal['info']
        try:
            scr.addstr(top + i, col, ln, attr)
        except curses.error:
            pass
    scr.refresh()
    scr.nodelay(False)
    scr.getch()


def ask_again(scr, h: int, w: int, pal: dict) -> bool:
    msg = '─── Play again?  Y / N ───'
    try:
        scr.addstr(h // 2, max(0, w // 2 - len(msg) // 2),
                   msg, pal['gob'] | curses.A_BOLD)
    except curses.error:
        pass
    scr.refresh()
    scr.nodelay(False)
    while True:
        k = scr.getch()
        if k in (ord('y'), ord('Y')):
            return True
        if k in (ord('n'), ord('N'), ord('q'), ord('Q'), 27):
            return False


def play_round(scr, best: int, pal: dict) -> tuple[int | None, set, set, int, int]:
    """
    Returns (score, obs, faces, grow, gcol).
    score is None if the player quit with Q.
    """
    scr.nodelay(True)
    h, w = scr.getmaxyx()

    gcol  = w // 2
    grow  = h - 2
    obs, faces = new_field(h, w)
    score = 0
    moves: collections.deque = collections.deque()
    tick  = time.monotonic()

    draw(scr, score, best, obs, faces, grow, gcol, h, w, pal)

    while True:
        # Drain all pending keypresses into the move queue
        while True:
            k = scr.getch()
            if k == -1:
                break
            if   k in (ord('o'), ord('O')):
                moves.append(-1)
            elif k in (ord('p'), ord('P')):
                moves.append(1)
            elif k in (ord('q'), ord('Q')):
                return None, obs, faces, grow, gcol
            elif k == curses.KEY_RESIZE:
                h, w = scr.getmaxyx()

        now = time.monotonic()
        if now - tick >= step_delay(score):
            tick = now

            # One horizontal step from the queue (the "GET" delay effect)
            if moves:
                gcol = max(1, min(w - 2, gcol + moves.popleft()))

            # Move goblin up; wrap top → bottom
            grow -= 1
            if grow < 1:
                grow = h - 2

            pos = (grow, gcol)

            if pos in obs:                          # crash!
                return score, obs, faces, grow, gcol

            if pos in faces:                        # capture
                faces.discard(pos)
                score += 1
                if not faces:                       # board cleared → fresh field
                    obs, faces = new_field(h, w)
                    grow = h - 2

            draw(scr, score, max(score, best), obs, faces, grow, gcol, h, w, pal)

        time.sleep(0.01)


def main(scr) -> None:
    curses.curs_set(0)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_WHITE,  -1)   # info bar
    curses.init_pair(2, curses.COLOR_GREEN,  -1)   # goblin
    curses.init_pair(3, curses.COLOR_YELLOW, -1)   # sad face
    curses.init_pair(4, curses.COLOR_RED,    -1)   # obstacle / crash
    curses.init_pair(5, curses.COLOR_CYAN,   -1)   # happy face

    pal = {
        'info':  curses.color_pair(1),
        'gob':   curses.color_pair(2) | curses.A_BOLD,
        'sad':   curses.color_pair(3) | curses.A_BOLD,
        'block': curses.color_pair(4),
        'happy': curses.color_pair(5) | curses.A_BOLD,
        'crash': curses.color_pair(4) | curses.A_BOLD,
    }

    splash(scr, pal)

    best = 0
    while True:
        score, obs, faces, grow, gcol = play_round(scr, best, pal)

        h, w = scr.getmaxyx()

        if score is None:           # player quit with Q
            break

        if score > best:
            best = score

        # Show the crash: obstacles stay, sad faces smile
        draw(scr, score, best, obs, faces, grow, gcol, h, w, pal, crashed=True)
        time.sleep(0.9)

        if not ask_again(scr, h, w, pal):
            break


if __name__ == '__main__':
    curses.wrapper(main)
