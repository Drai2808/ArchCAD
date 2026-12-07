import math
from typing import Tuple, List
from models.cad_objects import CADObject


class GeometryHelper:
    """Helper class for geometric calculations"""

    @staticmethod
    def calculate_distance(obj1: CADObject, obj2: CADObject) -> float:
        """Calculate distance between centers of two objects"""
        cx1 = obj1.x + obj1.width / 2
        cy1 = obj1.y + obj1.height / 2
        cx2 = obj2.x + obj2.width / 2
        cy2 = obj2.y + obj2.height / 2

        return math.sqrt((cx2 - cx1) ** 2 + (cy2 - cy1) ** 2)

    @staticmethod
    def check_overlap(obj1: CADObject, obj2: CADObject) -> bool:
        """Check if two objects overlap"""
        return not (
                obj1.x + obj1.width <= obj2.x or
                obj2.x + obj2.width <= obj1.x or
                obj1.y + obj1.height <= obj2.y or
                obj2.y + obj2.height <= obj1.y
        )

    @staticmethod
    def is_inside(obj1: CADObject, obj2: CADObject) -> bool:
        """Check if obj1 is completely inside obj2"""
        return (
                obj1.x >= obj2.x and
                obj1.x + obj1.width <= obj2.x + obj2.width and
                obj1.y >= obj2.y and
                obj1.y + obj1.height <= obj2.y + obj2.height
        )

    @staticmethod
    def calculate_area(obj: CADObject) -> float:
        """Calculate area of object"""
        return obj.width * obj.height

    @staticmethod
    def get_center(obj: CADObject) -> Tuple[float, float]:
        """Get center coordinates of object"""
        return (obj.x + obj.width / 2, obj.y + obj.height / 2)

    @staticmethod
    def distance_to_point(obj: CADObject, px: float, py: float) -> float:
        """Calculate distance from object center to a point"""
        cx, cy = GeometryHelper.get_center(obj)
        return math.sqrt((px - cx) ** 2 + (py - cy) ** 2)