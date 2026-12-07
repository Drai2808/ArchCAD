from typing import List, Dict
from models.cad_objects import CADObject
from models.validation_reports import PracticalReport, ValidationIssue, ValidationSuggestion
from utils.geometry import GeometryHelper


class PracticalValidator:
    """Validates floorplan for practical, functional, and building code compliance"""

    # Minimum room sizes (in feet)
    MIN_ROOM_SIZES = {
        'bedroom': {'width': 10, 'height': 10, 'area': 100},
        'kitchen': {'width': 8, 'height': 8, 'area': 64},
        'bathroom': {'width': 5, 'height': 5, 'area': 25},
        'living room': {'width': 12, 'height': 12, 'area': 144},
        'pooja room': {'width': 4, 'height': 4, 'area': 16}
    }

    # Ideal proportions
    MAX_ASPECT_RATIO = 2.5  # Length:Width
    MIN_CEILING_HEIGHT = 8  # feet

    # Canvas dimensions
    CANVAS_WIDTH = 800
    CANVAS_HEIGHT = 600
    SCALE_FACTOR = 10  # 10 pixels = 1 foot

    def validate(self, objects: List[CADObject]) -> PracticalReport:
        """Validate all objects for practical design"""
        issues = []
        suggestions = []
        score = 100

        rooms = [obj for obj in objects if obj.type == 'room']
        doors = [obj for obj in objects if obj.type == 'door']
        windows = [obj for obj in objects if obj.type == 'window']

        # Validate room sizes
        size_score = self._validate_room_sizes(rooms, issues, suggestions)
        score += size_score

        # Validate room proportions
        proportion_score = self._validate_proportions(rooms, issues, suggestions)
        score += proportion_score

        # Validate ventilation
        ventilation_score = self._validate_ventilation(rooms, windows, issues, suggestions)
        score += ventilation_score

        # Check for entrance
        entrance_score = self._check_entrance(doors, issues, suggestions)
        score += entrance_score

        # Check for overlaps
        overlap_score = self._check_overlaps(rooms, issues, suggestions)
        score += overlap_score

        # Check circulation space
        circulation_score = self._check_circulation(rooms, issues, suggestions)
        score += circulation_score

        # Check accessibility
        accessibility_score = self._check_accessibility(rooms, issues, suggestions)
        score += accessibility_score

        # Ensure score is within bounds
        score = max(0, min(100, score))

        return PracticalReport(
            score=score,
            issues=issues,
            suggestions=suggestions,
            practical=score >= 70
        )

    def _validate_room_sizes(self, rooms: List[CADObject], issues: List, suggestions: List) -> float:
        """Validate minimum room sizes"""
        score_delta = 0

        for room in rooms:
            if room.name not in self.MIN_ROOM_SIZES:
                continue

            # Convert pixels to feet
            width_ft = room.width / self.SCALE_FACTOR
            height_ft = room.height / self.SCALE_FACTOR
            area_sqft = width_ft * height_ft

            min_size = self.MIN_ROOM_SIZES[room.name]

            if width_ft < min_size['width'] or height_ft < min_size['height']:
                issues.append(ValidationIssue(
                    severity='error',
                    item=room.name,
                    message=f"{room.name.title()} is too small ({width_ft:.1f}ft × {height_ft:.1f}ft). Minimum recommended: {min_size['width']}ft × {min_size['height']}ft"
                ))
                score_delta -= 15

            elif area_sqft < min_size['area'] * 1.2:
                issues.append(ValidationIssue(
                    severity='warning',
                    item=room.name,
                    message=f"{room.name.title()} ({area_sqft:.0f} sq.ft) is within minimum but could be more spacious for comfort"
                ))
                score_delta -= 7

            else:
                suggestions.append(ValidationSuggestion(
                    type='positive',
                    item=room.name,
                    message=f"{room.name.title()} has adequate space ({area_sqft:.0f} sq.ft)"
                ))

        return score_delta

    def _validate_proportions(self, rooms: List[CADObject], issues: List, suggestions: List) -> float:
        """Validate room proportions (aspect ratio)"""
        score_delta = 0

        for room in rooms:
            ratio = max(room.width, room.height) / min(room.width, room.height)

            if ratio > self.MAX_ASPECT_RATIO:
                issues.append(ValidationIssue(
                    severity='warning',
                    item=room.name,
                    message=f"{room.name.title()} is too elongated (ratio {ratio:.1f}:1). Consider more balanced proportions for better functionality"
                ))
                score_delta -= 8

        return score_delta

    def _validate_ventilation(self, rooms: List[CADObject], windows: List[CADObject],
                              issues: List, suggestions: List) -> float:
        """Validate natural ventilation"""
        score_delta = 0

        for room in rooms:
            room_windows = [w for w in windows if GeometryHelper.is_inside(w, room)]

            if len(room_windows) == 0 and room.name != 'bathroom':
                issues.append(ValidationIssue(
                    severity='error',
                    item=room.name,
                    message=f"{room.name.title()} lacks natural ventilation. Add at least one window for air circulation"
                ))
                score_delta -= 12

            elif len(room_windows) == 1 and room.name in ['living room', 'bedroom']:
                issues.append(ValidationIssue(
                    severity='warning',
                    item=room.name,
                    message=f"{room.name.title()} should have cross-ventilation (2+ windows) for better air quality"
                ))
                score_delta -= 6

            elif len(room_windows) >= 2:
                suggestions.append(ValidationSuggestion(
                    type='positive',
                    item=room.name,
                    message=f"{room.name.title()} has good cross-ventilation with {len(room_windows)} windows"
                ))

        return score_delta

    def _check_entrance(self, doors: List[CADObject], issues: List, suggestions: List) -> float:
        """Check for main entrance"""
        score_delta = 0

        if not doors:
            issues.append(ValidationIssue(
                severity='error',
                item='entrance',
                message='No entrance door detected. Every home needs a main entry point'
            ))
            score_delta -= 20
        else:
            main_door = next((d for d in doors if 'main' in d.name.lower()), None)
            if main_door:
                suggestions.append(ValidationSuggestion(
                    type='positive',
                    item='entrance',
                    message='Main entrance door is present'
                ))

        return score_delta

    def _check_overlaps(self, rooms: List[CADObject], issues: List, suggestions: List) -> float:
        """Check for overlapping rooms"""
        score_delta = 0

        for i, room1 in enumerate(rooms):
            for room2 in rooms[i + 1:]:
                if GeometryHelper.check_overlap(room1, room2):
                    issues.append(ValidationIssue(
                        severity='error',
                        item='layout',
                        message=f"{room1.name.title()} and {room2.name.title()} are overlapping. Adjust positions to prevent structural conflicts"
                    ))
                    score_delta -= 15

        return score_delta

    def _check_circulation(self, rooms: List[CADObject], issues: List, suggestions: List) -> float:
        """Check circulation space"""
        score_delta = 0

        total_room_area = sum(GeometryHelper.calculate_area(r) for r in rooms)
        building_area = self.CANVAS_WIDTH * self.CANVAS_HEIGHT
        circulation_ratio = (building_area - total_room_area) / building_area

        if circulation_ratio < 0.15:
            issues.append(ValidationIssue(
                severity='warning',
                item='circulation',
                message=f'Only {circulation_ratio * 100:.0f}% circulation space. Consider 15-25% for corridors, hallways, and ease of movement'
            ))
            score_delta -= 10

        elif circulation_ratio > 0.40:
            issues.append(ValidationIssue(
                severity='info',
                item='circulation',
                message=f'{circulation_ratio * 100:.0f}% empty space. Consider adding more rooms or features to optimize space utilization'
            ))
            score_delta -= 5

        else:
            suggestions.append(ValidationSuggestion(
                type='positive',
                item='circulation',
                message=f'Good circulation space ({circulation_ratio * 100:.0f}%) for comfortable movement'
            ))

        return score_delta

    def _check_accessibility(self, rooms: List[CADObject], issues: List, suggestions: List) -> float:
        """Check room accessibility and placement logic"""
        score_delta = 0

        kitchen = next((r for r in rooms if r.name == 'kitchen'), None)
        bathroom = next((r for r in rooms if r.name == 'bathroom'), None)

        if kitchen and bathroom:
            distance = GeometryHelper.calculate_distance(kitchen, bathroom)

            if distance < 50:  # Too close (50 pixels = 5 feet)
                issues.append(ValidationIssue(
                    severity='warning',
                    item='layout',
                    message='Kitchen and bathroom are very close. Maintain proper separation for hygiene and building codes'
                ))
                score_delta -= 8

        return score_delta