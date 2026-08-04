import pygame
from simulation import Simulation
from simulation.drone import Drone
from simulation.hub import Hub
from camera import Camera
from pathlib import Path
from parser import Parser


class Button:
    def __init__(self, rect: pygame.Rect, text: str,
                 font: pygame.font.Font) -> None:
        self.rect = rect
        self.text = text
        self.font = font

    def draw(self, screen: pygame.Surface) -> None:
        if self.rect.collidepoint(pygame.mouse.get_pos()):
            color = (120, 170, 255)
        else:
            color = (90, 130, 220)

        pygame.draw.rect(screen, color, self.rect, border_radius=12)
        pygame.draw.rect(screen, "black", self.rect, 3, border_radius=12)

        text = self.font.render(self.text, True, "white")
        screen.blit(text, text.get_rect(center=self.rect.center))

    def clicked(self, event: pygame.event.Event) -> bool:
        return (event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.rect.collidepoint(event.pos))


class Application:
    def __init__(self):
        pygame.init()
        info = pygame.display.Info()
        self.screen_w = info.current_w
        self.screen_h = info.current_h
        self.screen = pygame.display.set_mode(
            (self.screen_w, self.screen_h), pygame.FULLSCREEN)
        self.clock = pygame.time.Clock()
        self.state = MenuScreen(self)

        self.simulations: dict[Path, Simulation] = {}
        self._load_maps()

    def _load_maps(self):
        root = Path("maps")

        for path in root.rglob("*.txt"):
            parser = Parser()
            parser.parse_file(path)
            sim = parser.get_simulation()
            if sim is not None:
                self.simulations[path] = sim

    def run(self):
        while True:
            dt = self.clock.tick(60) / 1000
            if self.state.handle_events() != 0:
                break
            self.state.update(dt)
            self.state.draw(self.screen)
            pygame.display.update()

    def go_to_menu(self):
        self.state = MenuScreen(self)

    def go_to_simulation(self, sim: Simulation):
        if not sim.prepared:
            sim.prepare_simulation()
        else:
            sim.reset()
        self.state = SimScreen(sim, self.screen_w, self.screen_h, self)

    def go_to_maps(self):
        self.state = MapSelector(self)


class MenuScreen:
    def __init__(self, app: Application) -> None:
        self.app = app

        self.title_font = pygame.font.SysFont(None, 90)
        self.subtitle_font = pygame.font.SysFont(None, 40)
        self.button_font = pygame.font.SysFont(None, 50)

        button_w = 350
        button_h = 80

        x = (app.screen_w - button_w) // 2

        self.maps_button = Button(
            pygame.Rect(x, 320, button_w, button_h),
            "Select Map",
            self.button_font
        )

        self.exit_button = Button(
            pygame.Rect(x, 430, button_w, button_h),
            "Exit",
            self.button_font
        )

    def handle_events(self) -> int:
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                return 1
            if self.maps_button.clicked(event):
                self.app.go_to_maps()
            if self.exit_button.clicked(event):
                return 1

        return 0

    def update(self, dt: float):
        pass

    def draw(self, screen: pygame.Surface):

        screen.fill((235, 230, 215))

        title = self.title_font.render("Fly-in", True, "black")
        screen.blit(title, (40, 30))

        subtitle = self.subtitle_font.render(
            "a pathfinding and scheduling project",
            True,
            (70, 70, 70)
        )
        screen.blit(subtitle, (45, 120))

        self.maps_button.draw(screen)
        self.exit_button.draw(screen)


class MapSelector:
    def __init__(self, app: Application):
        self.app = app
        self.path = Path("maps")
        scroller_rect = pygame.Rect(app.screen_w * 2 / 3,
                                    app.screen_h / 5,
                                    app.screen_w / 3 - 15,
                                    app.screen_h * 3 / 5)
        self.scroller = ListBox(Path("maps"), scroller_rect)
        button_font = pygame.font.SysFont(None, 40)
        menu_rect = pygame.Rect(app.screen_w * 2 / 3,
                                app.screen_h * 4 / 5 + 10,
                                app.screen_w / 3 - 15,
                                button_font.get_height() + 20)
        self.menu_button = Button(menu_rect, "Main Menu", button_font)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return 1

            if event.type == pygame.MOUSEWHEEL:
                self.scroller.scroll(event.y)

            if self.menu_button.clicked(event):
                self.app.go_to_menu()

            clicked = self.scroller.click(event)

            if clicked is None:
                continue

            if clicked.is_dir():
                self.scroller.path = clicked
                self.scroller.reload()

            elif self.app.simulations.get(clicked, None) is not None:
                self.app.go_to_simulation(
                    self.app.simulations[clicked]
                )

        return 0

    def update(self, dt: float):
        pass

    def draw(self, screen: pygame.Surface):
        screen.fill("beige")
        self.scroller.draw(screen)
        self.menu_button.draw(screen)


class ListBox:
    def __init__(self, path: Path, rect: pygame.Rect) -> None:
        self.entries: list[Path] = []
        self.buttons: dict[Button, Path] = {}
        self.path = path
        self.root = path
        self.rect = rect
        self.scrolled: int = 0
        self.font = pygame.font.SysFont(None, 40)
        self.text_height = self.font.get_height()
        self.padding = 10
        self.max_buttons: int = (
            self.rect.height - self.padding) // (self.text_height +
                                                 self.padding * 3)
        self.max_scrolls: int = 0
        back_rect = pygame.Rect(rect.x,
                                rect.y - self.padding * 3 - self.text_height,
                                rect.width,
                                self.text_height + self.padding * 2)
        self.back_button = Button(back_rect, "Back", self.font)
        self.reload()

    def reload(self):
        self.entries = (
            sorted(
                [p for p in self.path.iterdir() if p.is_dir()],
                key=lambda p: p.name
            )
            +
            sorted(
                [p for p in self.path.iterdir() if p.suffix == ".txt"],
                key=lambda p: p.name
            )
        )

        self.max_scrolls = max(0, len(self.entries) - self.max_buttons)
        self.buttons.clear()

    def draw(self, screen: pygame.Surface):
        x = self.rect.x + self.padding
        y = self.rect.y + self.padding

        height = self.text_height + self.padding * 2
        width = self.rect.width - self.padding * 2

        pygame.draw.rect(screen, "black", self.rect, 3)

        if self.path != self.root:
            self.back_button.draw(screen)

        if len(self.buttons) != 0:
            for button in self.buttons:
                button.draw(screen)
        else:
            for i in range(self.max_buttons):

                index = i + self.scrolled

                if index >= len(self.entries):
                    break

                entry = self.entries[index]

                button_rect = pygame.Rect(
                    x,
                    y + i * (height + self.padding),
                    width,
                    height
                )

                button = Button(button_rect, entry.name, self.font)

                self.buttons[button] = entry

                button.draw(screen)

    def scroll(self, y: float) -> None:
        if y > 0 and self.scrolled > 0:
            self.scrolled -= 1
        elif y < 0 and self.scrolled < self.max_scrolls:
            self.scrolled += 1
        self.buttons.clear()

    def click(self, event) -> Path | None:
        if self.path != self.root and self.back_button.clicked(event):
            return self.path.parent

        for button, path in self.buttons.items():
            if button.clicked(event):
                return path

        return None


class SimScreen:
    def __init__(self, sim: Simulation, screen_w: int, screen_h: int,
                 app: Application) -> None:
        self.drone_spritesheet = pygame.image.load("drones/1/Idle.png")
        self.idle_frames = [self.drone_spritesheet.subsurface(
            i * 48, 0, 48, 48) for i in range(4)]
        self.sim = sim
        self.camera = Camera(screen_w, screen_h)
        self.camera.fit_to_map(sim.map)
        self.font = pygame.font.SysFont(None, 40)
        self.animation_progress: float = 1.0
        self.frame: float = 0.0
        self.animation_speed: float = 0.2
        self.previous: dict[Drone, tuple[float, float]] = {
            d: d.location.coordinates for d in self.sim.drones}
        self.self_running: bool = False
        self.dragging: bool = False
        self.radius = 40
        self.app = app
        button_h = ((self.camera.screen_h * 3 / 5 - 20) / 5) - 20

        self.panel = pygame.Rect(
            self.camera.screen_w * 3 / 8,
            self.camera.screen_h / 5,
            self.camera.screen_w / 4,
            self.camera.screen_h * 3 / 5
        )

        self.menu_button = Button(
            pygame.Rect(screen_w - 70, 20, 50, 50),
            "≡",
            self.font
        )

        self.back_menu_button = Button(
            pygame.Rect(self.panel.x + 20, self.panel.y +
                        20, self.panel.width - 40, button_h),
            "Main Menu",
            self.font
        )

        self.back_maps_button = Button(
            pygame.Rect(self.panel.x + 20, self.panel.y + 20 +
                        (button_h + 20), self.panel.width - 40, button_h),
            "Map Selector",
            self.font
        )

        self.controls_button = Button(
            pygame.Rect(self.panel.x + 20, self.panel.y + 20 +
                        (button_h + 20) * 2, self.panel.width - 40, button_h),
            "Controls",
            self.font
        )

        self.output_button = Button(
            pygame.Rect(self.panel.x + 20, self.panel.y + 20 +
                        (button_h + 20) * 3, self.panel.width - 40, button_h),
            "Print Output",
            self.font
        )

        self.exit_button = Button(
            pygame.Rect(self.panel.x + 20, self.panel.y + 20 +
                        (button_h + 20) * 4, self.panel.width - 40, button_h),
            "Exit",
            self.font
        )

        self.menu_open: bool = False

    def handle_events(self) -> int:
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                return 1

            if self.menu_open:
                if self.menu_button.clicked(event):
                    self.menu_open = False
                if self.back_maps_button.clicked(event):
                    self.app.go_to_maps()
                if self.back_menu_button.clicked(event):
                    self.app.go_to_menu()
                if self.exit_button.clicked(event):
                    return 1
                if self.output_button.clicked(event):
                    print(self.sim.get_output())
                if event.type == pygame.KEYDOWN and (event.key ==
                                                     pygame.K_ESCAPE):
                    self.menu_open = False
                    self.dragging = False
                continue

            if self.menu_button.clicked(event):
                self.menu_open = True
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
                if event.key == pygame.K_ESCAPE:
                    self.menu_open = True
                    self.dragging = False

        return 0

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill("beige")
        self.draw_connections(screen)
        self.draw_hubs(screen)
        self.draw_drones(screen)

        if self.menu_open:
            self.draw_menu(screen)

        self.menu_button.draw(screen)

        x, y = pygame.mouse.get_pos()
        for hub in self.sim.map.get_hubs():
            if self.is_touching(x, y, hub):
                self.draw_hub_info(hub, screen)
                break

    def update(self, dt: float) -> None:
        if self.menu_open:
            return

        if self.self_running and self.sim.current_turn >= self.sim.duration:
            self.self_running = False

        if self.self_running and self.animation_progress >= 1.0:
            self.prepare_animation()
            self.sim.advance_turn()

        if self.animation_progress < 1.0:
            self.animation_progress += dt

        self.frame += self.animation_speed

    def draw_connections(self, screen: pygame.Surface) -> None:
        for connection in self.sim.map.get_connections():
            h1, h2 = connection.nodes

            x1, y1 = self.camera.world_to_screen(*h1.coordinates)
            x2, y2 = self.camera.world_to_screen(*h2.coordinates)

            pygame.draw.line(screen, "black", (x1, y1), (x2, y2), 5)

    def draw_hubs(self, screen: pygame.Surface):
        for hub in self.sim.map.get_hubs():
            hub_surf = pygame.Surface(
                (self.radius * 2, self.radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(hub_surf, hub.color,
                               (self.radius, self.radius), float(self.radius))
            hub_x, hub_y = self.camera.world_to_screen(
                hub.coordinates[0], hub.coordinates[1])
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

            text_surf = self.font.render(
                text, False, "black" if not hub.color == "black" else "white")
            text_rect = text_surf.get_rect(center=(hub_x, hub_y))
            screen.blit(text_surf, text_rect)

    def draw_drones(self, screen: pygame.Surface):
        sprite: int = int(self.frame) % len(self.idle_frames)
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

        x_squared = (x_hub_screen - x) ** 2
        y_squared = (y_hub_screen - y) ** 2

        return x_squared + y_squared <= self.radius ** 2

    def draw_hub_info(self, hub: Hub, screen: pygame.Surface):
        text_surfaces = [self.font.render(
            line, True, "white") for line in hub.info()]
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

    def draw_menu(self, screen: pygame.Surface) -> None:
        overlay = pygame.Surface(
            (self.camera.screen_w, self.camera.screen_h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        screen.blit(overlay, (0, 0))

        pygame.draw.rect(screen, "black", self.panel, 5, border_radius=12)
        self.back_menu_button.draw(screen)
        self.back_maps_button.draw(screen)
        self.controls_button.draw(screen)
        self.output_button.draw(screen)
        self.exit_button.draw(screen)
