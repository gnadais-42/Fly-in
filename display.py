import pygame
from simulation import Simulation
from simulation.drone import Drone
from simulation.map import Map
from simulation.hub import Hub

class Camera:
    def __init__(self, screen_w: int, screen_h: int):
        self.x: int = 0
        self.y: int = 0
        self.scale: float = 40.0
        self.screen_w = screen_w
        self.screen_h = screen_h

    def world_to_screen(self, x: int, y: int) -> tuple[int, int]:
        return ((x - self.x) * self.scale + self.screen_w/2, (y - self.y) * self.scale + self.screen_h/2)

    def screen_to_world(self, x: int, y: int) -> tuple[int, int]:
        return (((x - self.screen_w/2) / self.scale) + self.x, ((y - self.screen_h/2)/ self.scale) + self.y)

    def pan(self, x: int, y: int) -> None:
        self.x -= x / self.scale
        self.y -= y / self.scale

    def zoom(self, y: int) -> None:
        if self.scale * (1.1 ** y) > 500:
            return
        if self.scale * (1.1 ** y) < 5:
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


class Visualizer:
    def __init__(self, sim: Simulation, screen: pygame.Surface, screen_w: int, screen_h: int):
        self.drone_spritesheet = pygame.image.load("drones/1/Idle.png")
        self.idle_frames = [self.drone_spritesheet.subsurface(i * 48, 0, 48, 48) for i in range(4)]
        self.sim: Simulation = sim
        self.camera = Camera(screen_w, screen_h)
        self.camera.fit_to_map(sim.map)
        self.screen: pygame.Surface = screen
        self.font = pygame.font.SysFont(None, 40)
        self.animation_progress: float = 1.0
        self.previous: dict[Drone, tuple[float, float]] = {d: d.location.coordinates for d in self.sim.drones}

    def draw_connections(self):
        for connection in self.sim.map.get_connections():
            h1, h2 = connection.nodes

            x1, y1 = self.camera.world_to_screen(*h1.coordinates)
            x2, y2 = self.camera.world_to_screen(*h2.coordinates)

            pygame.draw.line(self.screen, "black", (x1, y1), (x2, y2), 5)

    def draw_hubs(self, radius: int):
        for hub in self.sim.map.get_hubs():
            hub_surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(hub_surf, hub.color, (radius, radius), float(radius))
            hub_x, hub_y = self.camera.world_to_screen(hub.coordinates[0], hub.coordinates[1])
            hub_rect = hub_surf.get_rect(center=(hub_x, hub_y))
            self.screen.blit(hub_surf, hub_rect)

            if hub.is_restricted():
                text = "R"
            elif hub.is_priority():
                text = "P"
            elif hub.is_blocked():
                text = "B"
            else:
                text = "N"

            text_surf = self.font.render(text, False, "black" if not hub.color == "black" else "white")
            text_rect = text_surf.get_rect(center=(hub_x, hub_y))
            self.screen.blit(text_surf, text_rect)

            """ name_surface = self.font.render(hub.name, False, "black")
            name_rect = name_surface.get_rect(midtop=(hub_x, hub_y + radius + 5))
            self.screen.blit(name_surface, name_rect) """

    def draw_drones(self, frame: float):
        sprite: int = int (frame) % len(self.idle_frames)
        for drone in self.sim.drones:
            x, y = self._get_coordinates(drone)
            x_screen, y_screen = self.camera.world_to_screen(x, y)
            drone_surf = self.idle_frames[sprite]
            drone_rect = drone_surf.get_rect(center=(x_screen, y_screen))
            self.screen.blit(drone_surf, drone_rect)

    def prepare_animation(self) -> None:
        for drone in self.sim.drones:
            self.previous[drone] = drone.location.coordinates

        self.animation_progress = 0.0

    def _get_coordinates(self, drone: Drone) -> tuple[float, float]:
        if self.animation_progress >= 1.0:
            return drone.location.coordinates

        start = self.previous[drone]
        end = drone.location.coordinates

        t = 1 - (1 - self.animation_progress) ** 2
        x = start[0] + (end[0] - start[0]) * t
        y = start[1] + (end[1] - start[1]) * t

        return (x, y)
    
    def is_touching(self, x: int, y: int, hub: Hub, radius):
        x_hub, y_hub = hub.coordinates
        x_hub_screen, y_hub_screen = self.camera.world_to_screen(x_hub, y_hub)

        return (x_hub_screen - x) ** 2 + (y_hub_screen - y) ** 2 <= radius ** 2

    def draw_hub_info(self, hub: Hub):
        text_surfaces = [self.font.render(line, True, "white") for line in hub.info()]
        text_height = self.font.get_height()

        padding = 10
        width = max(surf.get_width() for surf in text_surfaces) + 2 * padding 
        height = text_height * len(text_surfaces) + 2 * padding

        x = self.camera.screen_w - width - 5
        y = self.camera.screen_h - height - 5

        background = pygame.Surface((width, height), pygame.SRCALPHA)
        background.fill((30, 30, 30, 180))
        self.screen.blit(background, (x, y))

        for i, surf in enumerate(text_surfaces):
            self.screen.blit(surf, (x + padding, y + padding + i * text_height))

def display_simulation(sim: Simulation) -> None:
    radius: int = 40

    pygame.init()
    info = pygame.display.Info()
    screen_w, screen_h = (info.current_w, info.current_h)
    screen = pygame.display.set_mode((screen_w - 30, screen_h - 30))
    clock = pygame.time.Clock()

    visualizer = Visualizer(sim, screen, screen_w - 30, screen_h - 30)

    running = True
    dragging = False

    frame: float = 0.0
    animation_speed: float = 0.2

    turn: int = 0
    self_running: bool = False

    while running:
        dt = clock.tick(60) / 1000

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                running = False
            if event.type == pygame.MOUSEBUTTONUP:
                dragging = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                dragging = True
            if event.type == pygame.MOUSEMOTION and dragging:
                x, y = event.rel
                visualizer.camera.pan(x, y)
            if event.type == pygame.MOUSEWHEEL:
                visualizer.camera.zoom(event.y)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT and not self_running:
                    if turn < sim.duration:
                        visualizer.prepare_animation()
                        turn += 1
                        sim.advance_turn()
                if event.key == pygame.K_LEFT and not self_running:
                    if turn > 0:
                        visualizer.prepare_animation()
                        turn -= 1
                        sim.recede_turn()
                if event.key == pygame.K_SPACE:
                    self_running = False if self_running else True
                if event.key == pygame.K_c:
                    visualizer.camera.fit_to_map(sim.map)
                if event.key == pygame.K_r:
                    visualizer.camera.fit_to_map(sim.map)
                    visualizer.prepare_animation()
                    sim.reset()
                    turn = 0
                    self_running = False

        if not running:
            break

        screen.fill("beige")
        visualizer.draw_connections()
        visualizer.draw_hubs(radius)
        visualizer.draw_drones(frame)

        frame += animation_speed
        if turn >= sim.duration:
            self_running = False
        if visualizer.animation_progress < 1.0:
            visualizer.animation_progress += dt / 0.5
        if self_running and visualizer.animation_progress >= 1.0:
            visualizer.prepare_animation()
            turn += 1
            sim.advance_turn()

        x, y = pygame.mouse.get_pos()
        for hub in sim.map.get_hubs():
            if visualizer.is_touching(x, y, hub, radius):
                visualizer.draw_hub_info(hub)
                break

        pygame.display.update()
