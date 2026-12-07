from typing import List, Tuple, Optional
from models.cad_objects import CADObject
from utils.direction_mapper import DirectionMapper
from utils.geometry import GeometryHelper
import random


class RoomPlacementEngine:
    """Intelligently positions rooms on canvas based on direction and existing objects"""

    CANVAS_WIDTH = 800
    CANVAS_HEIGHT = 600
    GRID_SIZE = 50  # Snap to 50-pixel grid
    MIN_SPACING = 20  # Minimum space between objects

    def __init__(self):
        self.direction_mapper = DirectionMapper()

    def suggest_position(
            self,
            room_type: str,
            direction: str,
            width: float,
            height: float,
            existing_objects: List[CADObject]
    ) -> Tuple[float, float]:
        """
        Suggest optimal position for a room based on direction and avoiding overlaps

        Args:
            room_type: Type of room (bedroom, kitchen, etc.)
            direction: Vaastu direction (north, south, etc.)
            width: Room width in pixels
            height: Room height in pixels
            existing_objects: List of existing CAD objects to avoid

        Returns:
            (x, y) coordinates for the room
        """
        # Get the zone for this direction
        x_min, x_max, y_min, y_max = self.direction_mapper.get_zone(direction)

        # Try to find a non-overlapping position
        max_attempts = 20
        for attempt in range(max_attempts):
            # Generate random position within the zone
            x = random.randint(x_min, min(x_max - int(width), self.CANVAS_WIDTH - int(width)))
            y = random.randint(y_min, min(y_max - int(height), self.CANVAS_HEIGHT - int(height)))

            # Snap to grid
            x, y = self.snap_to_grid(x, y)

            # Check if this position overlaps with existing objects
            temp_object = CADObject(
                id=0,
                type="room",
                name=room_type,
                x=x,
                y=y,
                width=width,
                height=height,
                color="#000000"
            )

            if not self._has_collision(temp_object, existing_objects):
                return (x, y)

        # If no position found, return default position in zone (may overlap)
        return self.direction_mapper.get_default_position(direction)

    def _has_collision(self, new_object: CADObject, existing_objects: List[CADObject]) -> bool:
        """Check if new object collides with any existing objects"""
        for existing in existing_objects:
            # Skip non-room objects for spacing
            if existing.type not in ['room', 'furniture']:
                continue

            # Check overlap with spacing
            expanded_existing = CADObject(
                id=existing.id,
                type=existing.type,
                name=existing.name,
                x=existing.x - self.MIN_SPACING,
                y=existing.y - self.MIN_SPACING,
                width=existing.width + 2 * self.MIN_SPACING,
                height=existing.height + 2 * self.MIN_SPACING,
                color=existing.color
            )

            if GeometryHelper.check_overlap(new_object, expanded_existing):
                return True

        return False

    def snap_to_grid(self, x: float, y: float) -> Tuple[float, float]:
        """Snap coordinates to grid for neat alignment"""
        snapped_x = round(x / self.GRID_SIZE) * self.GRID_SIZE
        snapped_y = round(y / self.GRID_SIZE) * self.GRID_SIZE

        # Ensure within canvas bounds
        snapped_x = max(0, min(snapped_x, self.CANVAS_WIDTH - self.GRID_SIZE))
        snapped_y = max(0, min(snapped_y, self.CANVAS_HEIGHT - self.GRID_SIZE))

        return (snapped_x, snapped_y)

    def auto_arrange_furniture(
            self,
            room: CADObject,
            furniture_list: List[CADObject]
    ) -> List[CADObject]:
        """
        Automatically arrange furniture within a room

        Args:
            room: The room CAD object
            furniture_list: List of furniture to place

        Returns:
            List of furniture objects with updated positions
        """
        arranged_furniture = []
        current_x = room.x + 20  # Start with padding
        current_y = room.y + 20
        row_height = 0

        for furniture in furniture_list:
            # Check if furniture fits in current row
            if current_x + furniture.width > room.x + room.width - 20:
                # Move to next row
                current_x = room.x + 20
                current_y += row_height + 20
                row_height = 0

            # Check if still within room bounds
            if current_y + furniture.height > room.y + room.height - 20:
                # Room is full, skip remaining furniture
                break

            # Position furniture
            furniture.x = current_x
            furniture.y = current_y

            arranged_furniture.append(furniture)

            # Update position for next item
            current_x += furniture.width + 20
            row_height = max(row_height, furniture.height)

        return arranged_furniture

    def suggest_furniture_position(
            self,
            furniture_type: str,
            room: CADObject,
            furniture_width: float,
            furniture_height: float,
            existing_furniture: List[CADObject]
    ) -> Tuple[float, float]:
        """Suggest position for furniture within a room"""
        # Furniture placement logic based on type
        placement_rules = {
            'bed': 'corner',  # Place beds in corners
            'sofa': 'wall',  # Place sofas against walls
            'table': 'center',  # Place tables in center
            'chair': 'near_table'  # Place chairs near tables
        }

        placement_type = placement_rules.get(furniture_type, 'random')

        if placement_type == 'corner':
            return self._place_in_corner(room, furniture_width, furniture_height, existing_furniture)
        elif placement_type == 'center':
            return self._place_in_center(room, furniture_width, furniture_height)
        else:
            return self._place_random(room, furniture_width, furniture_height, existing_furniture)

    def _place_in_corner(
            self,
            room: CADObject,
            width: float,
            height: float,
            existing: List[CADObject]
    ) -> Tuple[float, float]:
        """Place furniture in a corner of the room"""
        corners = [
            (room.x + 10, room.y + 10),  # Top-left
            (room.x + room.width - width - 10, room.y + 10),  # Top-right
            (room.x + 10, room.y + room.height - height - 10),  # Bottom-left
            (room.x + room.width - width - 10, room.y + room.height - height - 10)  # Bottom-right
        ]

        # Try each corner
        for x, y in corners:
            temp_obj = CADObject(
                id=0, type="furniture", name="temp",
                x=x, y=y, width=width, height=height, color="#000"
            )
            if not self._has_collision(temp_obj, existing):
                return (x, y)

        # If all corners occupied, use first corner
        return corners[0]

    def _place_in_center(self, room: CADObject, width: float, height: float) -> Tuple[float, float]:
        """Place furniture in center of room"""
        x = room.x + (room.width - width) / 2
        y = room.y + (room.height - height) / 2
        return (x, y)

    def _place_random(
            self,
            room: CADObject,
            width: float,
            height: float,
            existing: List[CADObject]
    ) -> Tuple[float, float]:
        """Place furniture randomly within room"""
        max_attempts = 10
        for _ in range(max_attempts):
            x = random.uniform(room.x + 10, room.x + room.width - width - 10)
            y = random.uniform(room.y + 10, room.y + room.height - height - 10)

            temp_obj = CADObject(
                id=0, type="furniture", name="temp",
                x=x, y=y, width=width, height=height, color="#000"
            )
            if not self._has_collision(temp_obj, existing):
                return (x, y)

        # Fallback position
        return (room.x + 10, room.y + 10)