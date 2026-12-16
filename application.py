"""Pygame interface: menus, map browser and simulation viewer."""

import pygame
from simulation import Simulation
from simulation.drone import Drone
from simulation.hub import Hub
from simulation.connection import Connection
from camera import Camera
from pathlib import Path
from parser import Parser
import math


def hub_color(name: str) -> pygame.Color:
    """Return the pygame color for a hub color name.

    Map files may use any single-word color, so names pygame does not
    know fall back to gray.

    Args:
        name: The color name from the map file.

    Returns:
        The matching pygame color, or gray if the name is unknown.
    """
    try:
        return pygame.Color(name)
    except ValueError:
        return pygame.Color("gray")


class Button:
    """A clickable rectangular button."""

    def __init__(self, rect: pygame.Rect, text: str,
                 font: pygame.font.Font) -> None:
        """Create a button.

        Args:
            rect: Area of the widget on screen.
            text: Label shown on the button.
            font: Font used for the label.
        """
        self.rect = rect
        self.text = text
        self.font = font

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the button, highlighted when hovered.

        Args:
            screen: Surface to draw on.
        """
        if self.rect.collidepoint(pygame.mouse.get_pos()):
            color = (120, 170, 255)
        else:
            color = (90, 130, 220)

        pygame.draw.rect(screen, color, self.rect, border_radius=12)
        pygame.draw.rect(screen, "black", self.rect, 3, border_radius=12)

        text = self.font.render(self.text, True, "white")
        screen.blit(text, text.get_rect(center=self.rect.center))

    def clicked(self, event: pygame.event.Event) -> bool:
        """Tell whether an event is a left click on the button.

        Args:
            event: The pygame event to check.

        Returns:
            True if the button was clicked.
        """
        return (event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.rect.collidepoint(event.pos))

    def hovered(self, x: int, y: int) -> bool:
        """Tell whether a point is over the button.

        Args:
            x: Mouse x in pixels.
            y: Mouse y in pixels.

        Returns:
            True if the point is inside the button.
        """
        return self.rect.collidepoint((x, y))


class Application:
    """The window, main loop and screen switching."""

    def __init__(self) -> None:
        """Open the window. Maps are loaded when the browser first opens."""
        pygame.init()
        self.window = pygame.Window(
            "Fly-in",
            size=(1920, 1080),
            fullscreen_desktop=True
        )

        self.screen = self.window.get_surface()
        self.screen_w, self.screen_h = self.screen.get_size()
        self.clock = pygame.time.Clock()
        self.state: MenuScreen | SimScreen | MapSelector = MenuScreen(self)

        self.simulations: dict[Path, Simulation] = {}
        self._maps_loaded: bool = False

    def _load_maps(self) -> None:
        """Parse every map under maps/ and keep the valid, solvable ones."""
        root = Path("maps")

        for path in root.rglob("*.txt"):
            parser = Parser()
            parser.parse_file(path)
            sim = parser.get_simulation()
            if sim is None:
                continue
            if not sim.solvable:
                print(f"Map {path} is unsolvable: no path connects "
                      f"'{sim.map.start}' to '{sim.map.end}'")
                continue
            self.simulations[path] = sim

    def run(self) -> None:
        """Run the main loop until the window is closed."""
        while True:
            dt = self.clock.tick(60) / 1000
            if self.state.handle_events() != 0:
                break
            self.state.update(dt)
            self.state.draw(self.screen)
            self.window.flip()

    def go_to_menu(self) -> None:
        """Show the main menu."""
        self.state = MenuScreen(self)

    def go_to_simulation(self, sim: Simulation) -> None:
        """Show a simulation, planning it first if needed.

        Args:
            sim: The simulation to use.
        """
        if not sim.prepared:
            sim.prepare_simulation()
        else:
            sim.reset()
        self.state = SimScreen(sim, self.screen_w, self.screen_h, self)

    def go_to_maps(self) -> None:
        """Show the map browser, loading the maps the first time."""
        if not self._maps_loaded:
            self._load_maps()
            self._maps_loaded = True
        self.state = MapSelector(self)


class MenuScreen:
    """The main menu."""

    def __init__(self, app: Application) -> None:
        """Create the main menu.

        Args:
            app: The running application.
        """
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
        """Handle clicks on the menu.

        Returns:
            1 to quit, 0 otherwise.
        """
        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                return 1
            if self.maps_button.clicked(event):
                self.app.go_to_maps()
            if self.exit_button.clicked(event):
                return 1

        return 0

    def update(self, dt: float) -> None:
        """Update the menu; it has no animation.

        Args:
            dt: Seconds since the last frame.
        """
        pass

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the main menu.

        Args:
            screen: Surface to draw on.
        """
        screen.fill("beige")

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
    """The map browser, with a preview of the hovered map."""

    def __init__(self, app: Application) -> None:
        """Create the map browser.

        Args:
            app: The running application.
        """
        self.app = app
        self.path = Path("maps")
        scroller_rect = pygame.Rect(app.screen_w * 2 / 3,
                                    app.screen_h / 5,
                                    app.screen_w / 3 - 15,
                                    app.screen_h * 3 / 5)
        self.scroller = ListBox(Path("maps"), scroller_rect, self.app)
        button_font = pygame.font.SysFont(None, 40)
        menu_rect = pygame.Rect(app.screen_w * 2 / 3,
                                app.screen_h * 4 / 5 + 10,
                                app.screen_w / 3 - 15,
                                button_font.get_height() + 20)
        self.menu_button = Button(menu_rect, "Main Menu", button_font)

        self.preview_rect = pygame.Rect(20,
                                        app.screen_h / 5,
                                        app.screen_w * 2 / 3 - 40,
                                        app.screen_h * 3 / 5)
        self.hub_radius = 30

        self.camera = Camera(self.preview_rect.width, self.preview_rect.height,
                             self.preview_rect.x, self.preview_rect.y,
                             self.hub_radius)

    def handle_events(self) -> int:
        """Handle scrolling, folder navigation and map selection.

        Returns:
            1 to quit, 0 otherwise.
        """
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
                self.scroller.scrolled = 0
                self.scroller.reload()

            elif self.app.simulations.get(clicked, None) is not None:
                self.app.go_to_simulation(
                    self.app.simulations[clicked]
                )

        return 0

    def update(self, dt: float) -> None:
        """Update the browser; it has no animation.

        Args:
            dt: Seconds since the last frame.
        """
        pass

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the browser and the map preview.

        Args:
            screen: Surface to draw on.
        """
        screen.fill("beige")
        self.scroller.draw(screen)
        self.menu_button.draw(screen)
        pygame.draw.rect(screen, (208, 191, 158), self.preview_rect,
                         border_radius=12)
        pygame.draw.rect(screen, "black", self.preview_rect, 3,
                         border_radius=12)
        x, y = pygame.mouse.get_pos()
        for button in self.scroller.buttons:
            if button.hovered(x, y):
                path = self.scroller.buttons[button]
                sim = self.app.simulations.get(path, None)
                self.draw_preview(screen, sim)
                break

    def draw_preview(self, screen: pygame.Surface,
                     sim: Simulation | None) -> None:
        """Draw a small preview of a map.

        Args:
            screen: Surface to draw on.
            sim: The map's simulation, or None to draw nothing.
        """
        if sim is None:
            return
        self.camera.fit_to_map(sim.map)
        self.draw_connections(screen, sim)
        self.draw_hubs(screen, sim)

    def draw_connections(self, screen: pygame.Surface,
                         sim: Simulation) -> None:
        """Draw the connections of the previewed map.

        Args:
            screen: Surface to draw on.
            sim: The simulation to use.
        """
        for connection in sim.map.get_connections():
            h1, h2 = connection.nodes

            x1, y1 = self.camera.world_to_screen(*h1.coordinates)
            x2, y2 = self.camera.world_to_screen(*h2.coordinates)

            pygame.draw.line(screen, "black", (x1, y1), (x2, y2), 5)

    def draw_hubs(self, screen: pygame.Surface, sim: Simulation) -> None:
        """Draw the hubs of the previewed map.

        Args:
            screen: Surface to draw on.
            sim: The simulation to use.
        """
        for hub in sim.map.get_hubs():
            hub_surf = pygame.Surface(
                (self.hub_radius * 2, self.hub_radius * 2), pygame.SRCALPHA)
            if hub.color == "rainbow":
                self.draw_rainbow_circle(hub_surf)
            else:
                pygame.draw.circle(hub_surf, hub_color(hub.color),
                                   (self.hub_radius, self.hub_radius),
                                   float(self.hub_radius))
            hub_x, hub_y = self.camera.world_to_screen(
                hub.coordinates[0], hub.coordinates[1])
            hub_rect = hub_surf.get_rect(center=(hub_x, hub_y))
            screen.blit(hub_surf, hub_rect)

    def draw_rainbow_circle(self, surface: pygame.Surface) -> None:
        """Draw a hub with the special 'rainbow' color.

        Args:
            surface: Surface to draw on.
        """
        colors = [
            "red",
            "orange",
            "yellow",
            "green",
            "blue",
            "indigo",
            "violet",
        ]

        for i, color in enumerate(colors):
            start = i * (2 * math.pi / len(colors))
            end = (i + 1) * (2 * math.pi / len(colors))

            pygame.draw.arc(
                surface,
                color,
                (0, 0, self.hub_radius * 2, self.hub_radius * 2),
                start,
                end,
                self.hub_radius
            )


class ListBox:
    """A scrollable list of folders and map files."""

    def __init__(self, path: Path, rect: pygame.Rect,
                 app: Application) -> None:
        """Create the list for a folder.

        Args:
            path: Folder whose maps are listed.
            rect: Area of the widget on screen.
            app: The running application.
        """
        self.app = app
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

    def reload(self) -> None:
        """Read the current folder again and rebuild the entries."""
        self.entries = (
            sorted(
                [p for p in self.path.iterdir() if p.is_dir()],
                key=lambda p: p.name
            )
            +
            sorted(
                [p for p in self.path.iterdir() if p.suffix == ".txt"
                 and self.app.simulations.get(p, None) is not None],
                key=lambda p: p.name
            )
        )

        self.max_scrolls = max(0, len(self.entries) - self.max_buttons)
        self.buttons.clear()

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the visible entries.

        Args:
            screen: Surface to draw on.
        """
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
        """Scroll the list by one entry.

        Args:
            y: Mouse wheel direction; positive scrolls up.
        """
        if y > 0 and self.scrolled > 0:
            self.scrolled -= 1
        elif y < 0 and self.scrolled < self.max_scrolls:
            self.scrolled += 1
        self.buttons.clear()

    def click(self, event: pygame.event.Event) -> Path | None:
        """Return the entry that an event clicked.

        Args:
            event: The pygame event to check.

        Returns:
            The clicked path, or None.
        """
        if self.path != self.root and self.back_button.clicked(event):
            return self.path.parent

        for button, path in self.buttons.items():
            if button.clicked(event):
                return path

        return None


class SimScreen:
    """The simulation viewer."""

    def __init__(self, sim: Simulation, screen_w: int, screen_h: int,
                 app: Application) -> None:
        """Create the viewer for a simulation.

        Args:
            sim: The simulation to use.
            screen_w: Screen width in pixels.
            screen_h: Screen height in pixels.
            app: The running application.
        """
        self.drone_spritesheet = pygame.image.load("drones/1/Idle.png")
        self.idle_frames = [self.drone_spritesheet.subsurface(
            i * 48, 0, 48, 48) for i in range(4)]
        self.sim = sim
        self.radius = 40
        self.camera = Camera(screen_w, screen_h, padding=self.radius)
        self.camera.fit_to_map(sim.map)
        self.font = pygame.font.SysFont(None, 40)
        self.animation_progress: float = 1.0
        self.frame: float = 0.0
        self.animation_speed: float = 0.2
        self.previous: dict[Drone, tuple[float, float]] = {
            d: d.location.coordinates for d in self.sim.drones}
        self.self_running: bool = False
        self.dragging: bool = False
        self.app = app
        button_h = ((self.camera.screen_h * 3 / 5 - 20) / 5) - 20

        self.panel: pygame.Rect = pygame.Rect(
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

        self.controls_rect = pygame.Rect(
            self.camera.screen_w * 7 / 16,
            self.camera.screen_h / 5,
            self.camera.screen_w / 2,
            self.camera.screen_h * 3 / 5
        )

        self.controls: dict[str, str] = {
            "Arrow keys": "Advance and recede turns",
            "Space key": "Start/Pause simulation",
            "Hover over hub": "Show hub info",
            "Esc key": "open/close pause menu",
            "R key": "Reset simulation",
            "C key": "Center simulation",
            "Click and drag": "Pan the camera",
            "Mouse wheel": "Zoom in/out"
        }

        self.menu_open: bool = False
        self.controls_displayed: bool = False

    def handle_events(self) -> int:
        """Handle the keyboard, mouse and pause menu.

        Returns:
            1 to quit, 0 otherwise.
        """
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                return 1

            if self.menu_open:
                if self.menu_button.clicked(event):
                    self.menu_open = False
                    self.change_control_panel()
                    self.controls_displayed = False
                if self.back_maps_button.clicked(event):
                    self.app.go_to_maps()
                if self.back_menu_button.clicked(event):
                    self.app.go_to_menu()
                if self.exit_button.clicked(event):
                    return 1
                if self.output_button.clicked(event):
                    print(self.sim.get_output())
                if self.controls_button.clicked(event):
                    self.controls_displayed = (False if self.controls_displayed
                                               else True)
                    self.change_control_panel()
                if event.type == pygame.KEYDOWN and (event.key ==
                                                     pygame.K_ESCAPE):
                    self.menu_open = False
                    self.dragging = False
                    self.controls_displayed = False
                    self.change_control_panel()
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
        """Draw the map, the drones and the overlays.

        Args:
            screen: Surface to draw on.
        """
        screen.fill("beige")
        self.draw_connections(screen)
        self.draw_hubs(screen)
        self.draw_drones(screen)

        if self.menu_open:
            self.draw_menu(screen)
        else:
            hub_drawn: bool = False
            x, y = pygame.mouse.get_pos()
            for hub in self.sim.map.get_hubs():
                if self.is_touching(x, y, hub):
                    self.draw_hub_info(hub, screen)
                    hub_drawn = True
                    break

            if not hub_drawn:
                for connection in self.sim.map.get_connections():
                    if self.is_touching_connection(x, y, connection):
                        self.draw_connection_info(connection, screen)
                        break
        self.menu_button.draw(screen)

        self.draw_turn_info(screen)

    def update(self, dt: float) -> None:
        """Advance animations and autoplay.

        Args:
            dt: Seconds since the last frame.
        """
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
        """Draw every connection.

        Args:
            screen: Surface to draw on.
        """
        for connection in self.sim.map.get_connections():
            h1, h2 = connection.nodes

            x1, y1 = self.camera.world_to_screen(*h1.coordinates)
            x2, y2 = self.camera.world_to_screen(*h2.coordinates)

            pygame.draw.line(screen, "black", (x1, y1), (x2, y2), 5)

    def draw_hubs(self, screen: pygame.Surface) -> None:
        """Draw every hub with its color and zone letter.

        Args:
            screen: Surface to draw on.
        """
        for hub in self.sim.map.get_hubs():
            hub_surf = pygame.Surface(
                (self.radius * 2, self.radius * 2), pygame.SRCALPHA)
            if hub.color == "rainbow":
                self.draw_rainbow_circle(hub_surf)
            else:
                pygame.draw.circle(hub_surf, hub_color(hub.color),
                                   (self.radius, self.radius),
                                   float(self.radius))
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

    def draw_rainbow_circle(self, surface: pygame.Surface) -> None:
        """Draw a hub with the special 'rainbow' color.

        Args:
            surface: Surface to draw on.
        """
        colors = [
            "red",
            "orange",
            "yellow",
            "green",
            "blue",
            "indigo",
            "violet",
        ]

        for i, color in enumerate(colors):
            start = i * (2 * math.pi / len(colors))
            end = (i + 1) * (2 * math.pi / len(colors))

            pygame.draw.arc(
                surface,
                color,
                (0, 0, self.radius * 2, self.radius * 2),
                start,
                end,
                self.radius
            )

    def draw_drones(self, screen: pygame.Surface) -> None:
        """Draw every drone at its animated position.

        Args:
            screen: Surface to draw on.
        """
        sprite: int = int(self.frame) % len(self.idle_frames)
        for drone in self.sim.drones:
            x, y = self.get_coordinates(drone)
            x_screen, y_screen = self.camera.world_to_screen(x, y)
            drone_surf = self.idle_frames[sprite]
            drone_rect = drone_surf.get_rect(center=(x_screen, y_screen))
            screen.blit(drone_surf, drone_rect)

    def get_coordinates(self, drone: Drone) -> tuple[float, float]:
        """Compute a drone's position during the move animation.

        Args:
            drone: The drone to use.

        Returns:
            The drone's map coordinates for this frame.
        """
        if self.animation_progress >= 1.0:
            return drone.location.coordinates

        start = self.previous[drone]
        end = drone.location.coordinates

        t = 1 - (1 - self.animation_progress) ** 2
        x = start[0] + (end[0] - start[0]) * t
        y = start[1] + (end[1] - start[1]) * t

        return (x, y)

    def is_touching(self, x: int, y: int, hub: Hub) -> bool:
        """Tell whether a screen point is over a hub.

        Args:
            x: Mouse x in pixels.
            y: Mouse y in pixels.
            hub: The hub to use.

        Returns:
            True if the point is inside the hub circle.
        """
        x_hub, y_hub = hub.coordinates
        x_hub_screen, y_hub_screen = self.camera.world_to_screen(x_hub, y_hub)

        x_squared = (x_hub_screen - x) ** 2
        y_squared = (y_hub_screen - y) ** 2

        return x_squared + y_squared <= self.radius ** 2

    def draw_hub_info(self, hub: Hub, screen: pygame.Surface) -> None:
        """Draw the hover panel for a hub.

        Args:
            hub: The hub to use.
            screen: Surface to draw on.
        """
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
        """Remember drone positions before a turn change."""
        for drone in self.sim.drones:
            self.previous[drone] = drone.location.coordinates

        self.animation_progress = 0.0

    def draw_menu(self, screen: pygame.Surface) -> None:
        """Draw the pause menu and the controls panel.

        Args:
            screen: Surface to draw on.
        """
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

        if self.controls_displayed:
            pygame.draw.rect(screen, "black", self.controls_rect, 5,
                             border_radius=12)
            for i, control in enumerate(self.controls.items()):
                key, description = control
                height = self.controls_rect.height // len(self.controls)
                rest = self.controls_rect.height % len(self.controls)
                y = int(self.controls_rect.y + rest/2 + height/2 + height * i)

                left_text = self.font.render(key, True, "white")
                dash_text = self.font.render(" - ", True, "white")
                right_text = self.font.render(description, True, "white")

                left_rect = left_text.get_rect()
                right_rect = right_text.get_rect()
                dash_rect = dash_text.get_rect()
                dash_rect.centerx = self.controls_rect.centerx
                dash_rect.centery = y

                left_rect.midright = (dash_rect.left, y)
                right_rect.midleft = (dash_rect.right, y)

                screen.blit(left_text, left_rect)
                screen.blit(dash_text, dash_rect)
                screen.blit(right_text, right_rect)

    def change_control_panel(self) -> None:
        """Move the pause menu when the controls panel opens or closes."""
        if self.controls_displayed:
            self.panel.x = int(self.camera.screen_w / 8)
        else:
            self.panel.x = int(self.camera.screen_w * 3 / 8)

        new_x = self.panel.x + 20
        self.exit_button.rect.x = new_x
        self.output_button.rect.x = new_x
        self.controls_button.rect.x = new_x
        self.back_maps_button.rect.x = new_x
        self.back_menu_button.rect.x = new_x

    def draw_turn_info(self, screen: pygame.Surface) -> None:
        """Draw the current turn counter.

        Args:
            screen: Surface to draw on.
        """
        text = f"Turn {self.sim.current_turn}/{self.sim.duration}"

        text_surf = self.font.render(text, True, "white")

        padding = 10
        width = text_surf.get_width() + padding * 2
        height = text_surf.get_height() + padding * 2

        x = 5
        y = self.camera.screen_h - height - 5

        background = pygame.Surface((width, height), pygame.SRCALPHA)
        background.fill((30, 30, 30, 180))

        screen.blit(background, (x, y))
        screen.blit(text_surf, (x + padding, y + padding))

    def is_touching_connection(
            self, x: int, y: int, connection: Connection
    ) -> bool:
        """Tell whether a screen point is over a connection.

        Args:
            x: Mouse x in pixels.
            y: Mouse y in pixels.
            connection: The connection to use.

        Returns:
            True if the point is within 10 pixels of the line.
        """
        h1, h2 = connection.nodes

        x1, y1 = self.camera.world_to_screen(*h1.coordinates)
        x2, y2 = self.camera.world_to_screen(*h2.coordinates)

        dx = x2 - x1
        dy = y2 - y1

        if dx == 0 and dy == 0:
            return False

        t = ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)

        t = max(0.0, min(1.0, t))

        closest_x = x1 + t * dx
        closest_y = y1 + t * dy

        distance_squared = (
            (x - closest_x) ** 2
            + (y - closest_y) ** 2
        )

        return distance_squared <= 10 ** 2

    def draw_connection_info(
            self,
            connection: Connection,
            screen: pygame.Surface
    ) -> None:
        """Draw the hover panel for a connection.

        Args:
            connection: The connection to use.
            screen: Surface to draw on.
        """
        text_surfaces = [
            self.font.render(line, True, "white")
            for line in connection.info()
        ]

        text_height = self.font.get_height()
        padding = 10

        width = max(
            surf.get_width() for surf in text_surfaces
        ) + 2 * padding

        height = (
            text_height * len(text_surfaces)
            + 2 * padding
        )

        x = self.camera.screen_w - width - 5
        y = self.camera.screen_h - height - 5

        background = pygame.Surface(
            (width, height),
            pygame.SRCALPHA
        )
        background.fill((30, 30, 30, 180))

        screen.blit(background, (x, y))

        for i, surf in enumerate(text_surfaces):
            screen.blit(
                surf,
                (x + padding, y + padding + i * text_height)
            )
