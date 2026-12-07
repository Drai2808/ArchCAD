from typing import List, Dict, Optional
from models.cad_objects import CADObject
import time
import json
import ezdxf
from io import BytesIO


class CADGenerator:
    """
    Generates CAD objects from parsed NLP commands and exports to various formats
    """

    SCALE_FACTOR = 10  # 10 pixels = 1 foot

    # Color schemes for different object types
    COLORS = {
        'bedroom': '#e8f4f8',
        'kitchen': '#fff4e6',
        'bathroom': '#f0f9ff',
        'living room': '#f5f5f5',
        'pooja room': '#fffbeb',
        'dining room': '#fef2f2',
        'study room': '#f0fdf4',

        # Furniture colors
        'bed': '#4a5568',
        'sofa': '#8b4513',
        'table': '#d2691e',
        'chair': '#654321',
        'stove': '#dc2626',
        'sink': '#3b82f6',
        'wardrobe': '#78350f',

        # Openings
        'door': '#8b4513',
        'main door': '#92400e',
        'window': '#87ceeb',

        # Default
        'default': '#cccccc'
    }

    def create_room(
            self,
            name: str,
            direction: Optional[str],
            width: float,
            height: float,
            x: float,
            y: float
    ) -> CADObject:
        """Create a room CAD object"""
        return CADObject(
            id=self._generate_id(),
            type='room',
            name=name,
            x=x,
            y=y,
            width=width,
            height=height,
            depth=240,  # Standard ceiling height in cm (~8 feet)
            direction=direction,
            color=self.COLORS.get(name, self.COLORS['default']),
            metadata={
                'area_sqft': (width * height) / (self.SCALE_FACTOR ** 2),
                'room_type': name
            }
        )

    def create_furniture(
            self,
            name: str,
            direction: Optional[str],
            width: float,
            height: float,
            x: float,
            y: float
    ) -> CADObject:
        """Create a furniture CAD object"""
        # Standard furniture depths
        depths = {
            'bed': 200,
            'sofa': 90,
            'table': 75,
            'chair': 50,
            'stove': 60,
            'sink': 60,
            'wardrobe': 60
        }

        return CADObject(
            id=self._generate_id(),
            type='furniture',
            name=name,
            x=x,
            y=y,
            width=width,
            height=height,
            depth=depths.get(name, 50),
            direction=direction,
            color=self.COLORS.get(name, self.COLORS['default']),
            metadata={
                'furniture_type': name
            }
        )

    def create_opening(
            self,
            name: str,
            opening_type: str,  # 'door' or 'window'
            direction: Optional[str],
            width: float,
            height: float,
            x: float,
            y: float
    ) -> CADObject:
        """Create a door or window CAD object"""
        return CADObject(
            id=self._generate_id(),
            type=opening_type,
            name=name,
            x=x,
            y=y,
            width=width,
            height=height,
            depth=10,  # Thin depth for openings
            direction=direction,
            color=self.COLORS.get(name, self.COLORS.get(opening_type, self.COLORS['default'])),
            metadata={
                'opening_type': opening_type
            }
        )

    def export_to_json(self, objects: List[CADObject], include_validation: bool = False) -> str:
        """Export floorplan to JSON format"""
        data = {
            'version': '1.0',
            'units': 'feet',
            'scale_factor': self.SCALE_FACTOR,
            'timestamp': time.time(),
            'objects': [obj.dict() for obj in objects]
        }

        return json.dumps(data, indent=2)

    def export_to_svg(self, objects: List[CADObject], width: int = 800, height: int = 600) -> str:
        """Export floorplan to SVG format"""
        svg_content = f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">\n'
        svg_content += f'  <rect width="{width}" height="{height}" fill="#ffffff"/>\n'

        # Draw grid
        svg_content += '  <g id="grid" opacity="0.1">\n'
        for i in range(0, width, 50):
            svg_content += f'    <line x1="{i}" y1="0" x2="{i}" y2="{height}" stroke="#000" stroke-width="1"/>\n'
        for i in range(0, height, 50):
            svg_content += f'    <line x1="0" y1="{i}" x2="{width}" y2="{i}" stroke="#000" stroke-width="1"/>\n'
        svg_content += '  </g>\n'

        # Draw objects
        for obj in objects:
            svg_content += f'  <g id="{obj.type}_{obj.id}">\n'
            svg_content += f'    <rect x="{obj.x}" y="{obj.y}" width="{obj.width}" height="{obj.height}" '
            svg_content += f'fill="{obj.color}" stroke="#333" stroke-width="2"/>\n'
            svg_content += f'    <text x="{obj.x + 5}" y="{obj.y + 20}" font-family="Arial" font-size="12" fill="#333">'
            svg_content += f'{obj.name}'
            if obj.direction:
                svg_content += f' ({obj.direction})'
            svg_content += '</text>\n'
            svg_content += '  </g>\n'

        svg_content += '</svg>'
        return svg_content

    def export_to_dxf(self, objects: List[CADObject]) -> bytes:
        """Export floorplan to DXF format (AutoCAD compatible)"""
        doc = ezdxf.new('R2010')
        msp = doc.modelspace()

        for obj in objects:
            # Convert pixels to real-world units (feet)
            x_ft = obj.x / self.SCALE_FACTOR
            y_ft = obj.y / self.SCALE_FACTOR
            width_ft = obj.width / self.SCALE_FACTOR
            height_ft = obj.height / self.SCALE_FACTOR

            # Create layer for object type
            layer_name = obj.type.upper()
            if layer_name not in doc.layers:
                doc.layers.new(name=layer_name)

            # Draw rectangle
            points = [
                (x_ft, y_ft),
                (x_ft + width_ft, y_ft),
                (x_ft + width_ft, y_ft + height_ft),
                (x_ft, y_ft + height_ft),
                (x_ft, y_ft)  # Close the loop
            ]

            msp.add_lwpolyline(points, close=True, dxfattribs={'layer': layer_name})

            # Add text label
            text_x = x_ft + width_ft / 2
            text_y = y_ft + height_ft / 2
            label = f"{obj.name}"
            if obj.direction:
                label += f" ({obj.direction})"

            msp.add_text(
                label,
                dxfattribs={
                    'layer': layer_name,
                    'height': 0.5,
                    'insert': (text_x, text_y),
                    'halign': ezdxf.enums.TextEntityAlignment.CENTER
                }
            )

        # Write to bytes
        buffer = BytesIO()
        doc.write(buffer)
        return buffer.getvalue()

    def export_to_obj(self, objects: List[CADObject]) -> str:
        """Export floorplan to OBJ 3D format"""
        obj_content = "# Floorplan 3D Model\n"
        obj_content += "# Generated by Floorplan CAD System\n\n"

        vertex_index = 1

        for cad_obj in objects:
            obj_content += f"o {cad_obj.name.replace(' ', '_')}_{cad_obj.id}\n"

            # Convert to feet
            x = cad_obj.x / self.SCALE_FACTOR
            y = cad_obj.y / self.SCALE_FACTOR
            z = 0
            w = cad_obj.width / self.SCALE_FACTOR
            h = cad_obj.height / self.SCALE_FACTOR
            d = (cad_obj.depth or 100) / 30.48  # Convert cm to feet

            # Define 8 vertices of a box
            vertices = [
                (x, y, z),  # 1: bottom-front-left
                (x + w, y, z),  # 2: bottom-front-right
                (x + w, y + h, z),  # 3: bottom-back-right
                (x, y + h, z),  # 4: bottom-back-left
                (x, y, z + d),  # 5: top-front-left
                (x + w, y, z + d),  # 6: top-front-right
                (x + w, y + h, z + d),  # 7: top-back-right
                (x, y + h, z + d)  # 8: top-back-left
            ]

            # Write vertices
            for v in vertices:
                obj_content += f"v {v[0]:.3f} {v[1]:.3f} {v[2]:.3f}\n"

            # Define faces (using vertex indices)
            faces = [
                [1, 2, 3, 4],  # Bottom
                [5, 8, 7, 6],  # Top
                [1, 5, 6, 2],  # Front
                [2, 6, 7, 3],  # Right
                [3, 7, 8, 4],  # Back
                [5, 1, 4, 8]  # Left
            ]

            # Write faces
            for face in faces:
                indices = [str(vertex_index + i - 1) for i in face]
                obj_content += f"f {' '.join(indices)}\n"

            vertex_index += 8
            obj_content += "\n"

        return obj_content

    def _generate_id(self) -> int:
        """Generate unique ID for CAD objects"""
        return int(time.time() * 1000)