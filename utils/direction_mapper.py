from typing import Tuple, Dict


class DirectionMapper:
    """Maps directions to canvas zones"""

    # Canvas dimensions
    CANVAS_WIDTH = 800
    CANVAS_HEIGHT = 600

    # Direction zones (x_min, x_max, y_min, y_max)
    ZONES = {
        'north': (200, 600, 0, 150),
        'northeast': (600, 800, 0, 150),
        'east': (600, 800, 150, 450),
        'southeast': (600, 800, 450, 600),
        'south': (200, 600, 450, 600),
        'southwest': (0, 200, 450, 600),
        'west': (0, 200, 150, 450),
        'northwest': (0, 200, 0, 150),
        'center': (300, 500, 200, 400)
    }

    @classmethod
    def get_zone(cls, direction: str) -> Tuple[int, int, int, int]:
        """Get zone boundaries for a direction"""
        direction_lower = direction.lower()
        return cls.ZONES.get(direction_lower, (0, cls.CANVAS_WIDTH, 0, cls.CANVAS_HEIGHT))

    @classmethod
    def get_direction_from_position(cls, x: float, y: float) -> str:
        """Determine direction based on position"""
        for direction, (x_min, x_max, y_min, y_max) in cls.ZONES.items():
            if x_min <= x <= x_max and y_min <= y <= y_max:
                return direction
        return 'center'

    @classmethod
    def get_default_position(cls, direction: str) -> Tuple[int, int]:
        """Get a default position within a direction zone"""
        x_min, x_max, y_min, y_max = cls.get_zone(direction)
        # Return center of zone with some padding
        x = x_min + 50
        y = y_min + 50
        return (x, y)