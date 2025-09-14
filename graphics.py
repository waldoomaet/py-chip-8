import pygame


class Graphics:
    WIDTH, HEIGHT = 64, 32
    SCALE = 15  # how big each pixel should appear on screen
    WINDOW_SIZE = (WIDTH * SCALE, HEIGHT * SCALE)

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode(Graphics.WINDOW_SIZE, display=0)
        pygame.display.set_caption("CHIP-8")
        self.canvas = pygame.Surface((Graphics.WIDTH, Graphics.HEIGHT))

    def refresh(self):
        pygame.event.pump()
        self.screen.blit(pygame.transform.scale(
            self.canvas, self.screen.get_size()), (0, 0))
        pygame.display.flip()

    def clean(self):
        self.canvas.fill((0, 0, 0))
        self.refresh()

    def get_pixel(self, x, y) -> bool:
        if 0 < x < self.WIDTH and 0 < y < self.HEIGHT:
            pixel = self.canvas.get_at((x, y))
            return pixel[:3] == (255, 255, 255)
        return False

    def set_pixel(self, x, y, value: bool):
        if x < 0 or y < 0:
            raise Exception("Negative number")
        if x < self.WIDTH and y < self.HEIGHT:
            color = (255, 255, 255) if value else (0, 0, 0)
            self.canvas.set_at((x, y), color)
            # self.canvas.set_at((x + offset + 1, y + offset), color)
            # self.canvas.set_at((x + offset, y + offset + 1), color)
            # self.canvas.set_at((x + offset + 1, y + offset + 1), color)
            self.refresh()

if __name__ == "__main__":
    from time import sleep
    gpx = Graphics()
    for i in range(64):
        for j in range(32):
            gpx.set_pixel(i, j, 1)
            sleep(1)