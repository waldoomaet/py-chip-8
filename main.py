import pygame
import sys
from chip_8 import Chip8
from pathlib import Path

WIDTH, HEIGHT, SCALE = 64, 32, 10
pygame.init()
screen = pygame.display.set_mode((WIDTH * SCALE, HEIGHT * SCALE))
canvas = pygame.Surface((WIDTH, HEIGHT))


def refresh():
    screen.blit(pygame.transform.scale(
        canvas, screen.get_size()), (0, 0))
    pygame.display.flip()


def clean():
    canvas.fill((0, 0, 0))
    refresh()


def get_pixel(x, y) -> bool:
    if 0 < x < WIDTH and 0 < y < HEIGHT:
        pixel = canvas.get_at((x, y))
        return pixel[:3] == (255, 255, 255)
    return False


def set_pixel(x, y, value: bool):
    if x < 0 or y < 0:
        raise Exception("Negative number")
    if x < WIDTH and y < HEIGHT:
        color = (255, 255, 255) if value else (0, 0, 0)
        canvas.set_at((x, y), color)
        refresh()


graphics = {
    "clean": clean,
    "get_pixel": get_pixel,
    "set_pixel": set_pixel
}

core = Chip8(graphics)
core.load(Path("roms/4-flags.ch8"))

while True:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
    inst = core.fetch()
    core.decode_and_execute(inst)