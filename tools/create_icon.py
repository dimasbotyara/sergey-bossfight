"""Generate the game icon from hand-drawn pixel geometry (no AI images)."""
from pathlib import Path
import pygame

ROOT = Path(__file__).resolve().parent.parent

def create_icon():
    # Draw at 64px and scale with nearest-neighbour to retain crisp pixel edges.
    im = pygame.Surface((64, 64), pygame.SRCALPHA)
    im.fill((26, 17, 40, 255))
    r = pygame.draw.rect
    c = pygame.draw.circle
    # Rounded night sky, grass and a few restrained stars.
    r(im, (49, 25, 58), (2, 2, 60, 60), border_radius=9)
    r(im, (88, 187, 108), (3, 48, 58, 13), border_bottom_left_radius=7, border_bottom_right_radius=7)
    for x, y in ((8, 9), (18, 5), (42, 8), (56, 18), (6, 28)):
        r(im, (255, 214, 112), (x, y, 2, 2))
    # Boss: a stylised human portrait in the upper-right.
    r(im, (24, 20, 34), (37, 8, 19, 27), border_radius=3)
    r(im, (247, 192, 155), (40, 13, 14, 16), border_radius=2)
    r(im, (57, 37, 38), (39, 10, 16, 6))
    r(im, (35, 25, 40), (42, 18, 3, 2)); r(im, (35, 25, 40), (49, 18, 3, 2))
    r(im, (138, 68, 76), (45, 24, 5, 2))
    r(im, (119, 162, 203), (38, 30, 18, 12), border_radius=2)
    # Player: blue-haired pixel hero at the lower-left.
    r(im, (22, 25, 42), (9, 32, 16, 23), border_radius=2)
    r(im, (75, 172, 225), (10, 30, 15, 8), border_radius=2)
    r(im, (247, 199, 168), (12, 37, 11, 9))
    r(im, (35, 25, 43), (19, 39, 2, 2))
    r(im, (78, 106, 206), (10, 46, 15, 9))
    # Bright mana projectile between the two characters.
    c(im, (61, 135, 195), (32, 33), 9)
    c(im, (72, 219, 244), (32, 33), 7)
    c(im, (228, 255, 253), (32, 33), 4)
    r(im, (247, 134, 185), (2, 2, 60, 60), width=2, border_radius=9)
    return pygame.transform.scale(im, (256, 256))

if __name__ == '__main__':
    pygame.image.save(create_icon(), str(ROOT / 'assets' / 'icon' / 'game_icon.png'))
