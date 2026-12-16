"""Camera that maps map coordinates to screen pixels."""

from simulation.map import Map


class Camera:
    """Convert between map coordinates and screen pixels."""

    def __init__(self, screen_w: int, screen_h: int,
                 offset_x: float = 0.0, offset_y: float = 0.0,
                 padding: int = 0):
        """Create a camera for a view of the given size.

        Args:
            screen_w: Screen width in pixels.
            screen_h: Screen height in pixels.
            offset_x: Horizontal offset of the view on screen.
            offset_y: Vertical offset of the view on screen.
            padding: Margin kept around the map when fitting it.

        Returns:
            {'x': '', 'y': ''}
        """
        self.x: float = 0.0
        self.y: float = 0.0
        self.scale: float = 40.0
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.offset_x = offset_x
        self.offset_y = offset_y
        self.padding = padding

    def world_to_screen(self, x: float, y: float) -> tuple[float, float]:
        """Convert map coordinates to screen pixels.

        Args:
            x: Horizontal coordinate.
            y: Vertical coordinate.

        Returns:
            The screen position.
        """
        return ((x - self.x) * self.scale + self.screen_w / 2 + self.offset_x,
                (y - self.y) * self.scale + self.screen_h / 2 + self.offset_y)

    def screen_to_world(self, x: float, y: float) -> tuple[float, float]:
        """Convert screen pixels to map coordinates.

        Args:
            x: Horizontal coordinate.
            y: Vertical coordinate.

        Returns:
            The map position.
        """
        return (((x - self.screen_w/2 - self.offset_x) / self.scale) + self.x,
                ((y - self.screen_h/2 - self.offset_y) / self.scale) + self.y)

    def pan(self, x: int, y: int) -> None:
        """Move the view by a mouse drag.

        Args:
            x: Horizontal drag in pixels.
            y: Vertical drag in pixels.
        """
        self.x -= x / self.scale
        self.y -= y / self.scale

    def zoom(self, y: int) -> None:
        """Zoom in or out, within fixed limits.

        Args:
            y: Mouse wheel steps; positive zooms in.
        """
        if self.scale * (1.1 ** y) > 500 and y > 0:
            return
        if self.scale * (1.1 ** y) < 5 and y < 0:
            return
        self.scale *= 1.1 ** y

    def fit_to_map(self, map: Map) -> None:
        """Center and scale the view so the whole map fits.

        Args:
            map: The map to use.
        """
        x = [hub.coordinates[0] for hub in map.get_hubs()]
        y = [hub.coordinates[1] for hub in map.get_hubs()]

        max_x = max(x)
        min_x = min(x)

        max_y = max(y)
        min_y = min(y)

        map_w = max(max_x - min_x, 1)
        map_h = max(max_y - min_y, 1)

        scale_x = (self.screen_w - self.padding*2) / map_w
        scale_y = (self.screen_h - self.padding*2) / map_h
        self.scale = min(scale_x, scale_y)

        self.x = (min_x + max_x) / 2
        self.y = (min_y + max_y) / 2
