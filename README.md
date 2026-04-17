# Clone of the classic Goblin game
This game was published in the **Compute** magazine
Issue 38, Vol.5, No.7 from July 1983.

Me and my brother implemented (copied) the Commodore VIC-20 version of it. Which we eventually modified to cheat the game.

## Screenshots
![Initial](./static/initial.png)
![Play](./static/play.png)


## Implementation
This version was created by Claude:

  1. You described the game — pasted the original 1983 "Goblin" BASIC game description (VIC-20, C64, Atari, TI, Apple II). Goblin moves     
  upward automatically, O/P control left/right, capture sad faces for points, avoid block obstacles, faces smile when you crash.
  2. Curses implementation (goblin.py) — I built a Python curses version using Unicode characters (♠ goblin, ☹/☺ faces, █ blocks), with a   
  move queue replicating the original GET-key delay effect, speed progression, high score, splash screen, and Y/N replay prompt.            
  3. Pygame re-implementation (goblin_pygame.py) — You asked to switch to pygame. I installed python3-pygame via apt, then rewrote the game
  with drawn graphics: goblin as a green ellipse with horn triangles and yellow slit eyes, faces as colored circles with arc mouths, blocks 
  as 3-D-shaded rectangles, overlaid on a dark grid.        
  4. Bug fix — You reported the faces were starting sad and becoming happy on death (correct behavior per the spec), but in practice the    
  mouth arcs were inverted — sin(t) over 0→π produces a U-shape (smile) in screen coordinates, not a frown. I swapped the angle ranges in   
  _mouth_pts so faces correctly frown during play and smile on crash.
