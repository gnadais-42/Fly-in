import pygame
from simulation import Simulation
from simulation.drone import Drone
from simulation.hub import Hub
from camera import Camera

class Application:
    def __init__(self, screen_w: int, screen_h: int):
        self.state = MainMenu()
        self.screen_w = screen_w
        self.screen_h = screen_h

    def run(self):
        self.state.handle_events()
        self.state.draw()

    def go_to_menu(self):
        self.state = MainMenu()

    def go_to_simulation(self, sim: Simulation):
        self.state = SimScreen(sim)

    def go_to_maps(self):
        self.state = MapSelector()

class MainMenu:
    def __init__(self):
        pass

    def handle_events(self):
        pass

    def draw(self):
        pass

class SimScreen:
    def __init__(self, sim: Simulation, screen_w: int, screen_h: int) -> None:
        self.drone_spritesheet = pygame.image.load("drones/1/Idle.png")
        self.idle_frames = [self.drone_spritesheet.subsurface(i * 48, 0, 48, 48) for i in range(4)]
        self.sim = sim
        self.camera = Camera(screen_w, screen_h)
        self.camera.fit_to_map(sim.map)
        self.font = pygame.font.SysFont(None, 40)
        self.animation_progress: float = 1.0
        self.frame: float = 0.0
        self.animation_speed: float = 0.2
        self.previous: dict[Drone, tuple[float, float]] = {d: d.location.coordinates for d in self.sim.drones}
        self.self_running: bool = False
        self.dragging: bool = False
        self.radius = 40

    def handle_events(self) -> int:
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                return 1
            if event.type == pygame.MOUSEBUTTONUP:
                self.dragging = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                self.dragging = True
            if event.type == pygame.MOUSEMOTION and self.dragging:
                x, y = event.rel
                self.camera.pan(x, y)
            if event.type == pygame.MOUSEWHEEL:
                self.camera.zoom(event.y)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT and not self.self_running:
                    if self.sim.current_turn < self.sim.duration:
                        self.prepare_animation()
                        self.sim.advance_turn()
                if event.key == pygame.K_LEFT and not self.self_running:
                    if self.sim.current_turn > 0:
                        self.prepare_animation()
                        self.sim.recede_turn()
                if event.key == pygame.K_SPACE:
                    self.self_running = False if self.self_running else True
                if event.key == pygame.K_c:
                    self.camera.fit_to_map(self.sim.map)
                if event.key == pygame.K_r:
                    self.camera.fit_to_map(self.sim.map)
                    self.prepare_animation()
                    self.sim.reset()
                    self.self_running = False

        return 0

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill("beige")
        self.draw_connections(screen)
        self.draw_hubs(screen)
        self.draw_drones(screen)

        x, y = pygame.mouse.get_pos()
        for hub in self.sim.map.get_hubs():
            if self.is_touching(x, y, hub, self.radius):
                self.draw_hub_info(hub)
                break

    def update(self, dt: float) -> None:
        if self.animation_progress >= 1.0:
            if self.self_running:
                self.prepare_animation()
                self.sim.advance_turn()
        else:
            self.animation_progress += dt
        
        if self.self_running and self.sim.current_turn >= self.sim.duration:
            self.self_running = False

        self.frame += self.animation_speed

        
        

    def draw_connections(self, screen: pygame.Surface) -> None:
        for connection in self.sim.map.get_connections():
            h1, h2 = connection.nodes

            x1, y1 = self.camera.world_to_screen(*h1.coordinates)
            x2, y2 = self.camera.world_to_screen(*h2.coordinates)

            pygame.draw.line(screen, "black", (x1, y1), (x2, y2), 5)

    def draw_hubs(self, screen: pygame.Surface):
        for hub in self.sim.map.get_hubs():
            hub_surf = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(hub_surf, hub.color, (self.radius, self.radius), float(self.radius))
            hub_x, hub_y = self.camera.world_to_screen(hub.coordinates[0], hub.coordinates[1])
            hub_rect = hub_surf.get_rect(center=(hub_x, hub_y))
            screen.blit(hub_surf, hub_rect)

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
            screen.blit(text_surf, text_rect)

    def draw_drones(self, screen: pygame.Surface):
        sprite: int = int (self.frame) % len(self.idle_frames)
        for drone in self.sim.drones:
            x, y = self.get_coordinates(drone)
            x_screen, y_screen = self.camera.world_to_screen(x, y)
            drone_surf = self.idle_frames[sprite]
            drone_rect = drone_surf.get_rect(center=(x_screen, y_screen))
            screen.blit(drone_surf, drone_rect)

    def get_coordinates(self, drone: Drone) -> tuple[float, float]:
        if self.animation_progress >= 1.0:
            return drone.location.coordinates

        start = self.previous[drone]
        end = drone.location.coordinates

        t = 1 - (1 - self.animation_progress) ** 2
        x = start[0] + (end[0] - start[0]) * t
        y = start[1] + (end[1] - start[1]) * t

        return (x, y)

    def is_touching(self, x: int, y: int, hub: Hub):
        x_hub, y_hub = hub.coordinates
        x_hub_screen, y_hub_screen = self.camera.world_to_screen(x_hub, y_hub)

        return (x_hub_screen - x) ** 2 + (y_hub_screen - y) ** 2 <= self.radius ** 2

    def draw_hub_info(self, hub: Hub, screen: pygame.Surface):
        text_surfaces = [self.font.render(line, True, "white") for line in hub.info()]
        text_height = self.font.get_height()

        padding = 10
        width = max(surf.get_width() for surf in text_surfaces) + 2 * padding 
        height = text_height * len(text_surfaces) + 2 * padding

        x = self.camera.screen_w - width - 5
        y = self.camera.screen_h - height - 5

        background = pygame.Surface((width, height), pygame.SRCALPHA)
        background.fill((30, 30, 30, 180))
        screen.blit(background, (x, y))

        for i, surf in enumerate(text_surfaces):
            screen.blit(surf, (x + padding, y + padding + i * text_height))

    def prepare_animation(self) -> None:
            for drone in self.sim.drones:
                self.previous[drone] = drone.location.coordinates
    
            self.animation_progress = 0.0