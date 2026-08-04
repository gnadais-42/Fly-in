from simulation.map import Map


class Camera:
    def __init__(self, screen_w: int, screen_h: int):
        self.x: int = 0
        self.y: int = 0
        self.scale: float = 40.0
        self.screen_w = screen_w
        self.screen_h = screen_h

    def world_to_screen(self, x: int, y: int) -> tuple[int, int]:
        return ((x - self.x) * self.scale + self.screen_w/2,
                (y - self.y) * self.scale + self.screen_h/2)

    def screen_to_world(self, x: int, y: int) -> tuple[int, int]:
        return (((x - self.screen_w/2) / self.scale) + self.x,
                ((y - self.screen_h/2) / self.scale) + self.y)

    def pan(self, x: int, y: int) -> None:
        self.x -= x / self.scale
        self.y -= y / self.scale

    def zoom(self, y: int) -> None:
        if self.scale * (1.1 ** y) > 500 and y > 0:
            return
        if self.scale * (1.1 ** y) < 5 and y < 0:
            return
        self.scale *= 1.1 ** y

    def fit_to_map(self, map: Map):
        x = [hub.coordinates[0] for hub in map.get_hubs()]
        y = [hub.coordinates[1] for hub in map.get_hubs()]

        max_x = max(x)
        min_x = min(x)

        max_y = max(y)
        min_y = min(y)

        map_w = max(max_x - min_x, 1)
        map_h = max(max_y - min_y, 1)

        scale_x = self.screen_w / map_w
        scale_y = self.screen_h / map_h
        self.scale = min(scale_x, scale_y) * 0.9

        self.x = (min_x + max_x) / 2
        self.y = (min_y + max_y) / 2
