"""Build the window icon from Sergey's original in-game photo, keeping its background."""
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'assets' / 'sergey' / 'areyouserious.jpg'
# Square portrait: includes Sergey's face and the original classroom background.
PORTRAIT = pygame.Rect(85, 35, 580, 580)


def create_icon():
    source = pygame.image.load(str(SOURCE))
    return pygame.transform.smoothscale(source.subsurface(PORTRAIT), (256, 256))


if __name__ == '__main__':
    pygame.image.save(create_icon(), str(ROOT / 'assets' / 'icon' / 'game_icon.png'))
