from typing import List, Dict
from models.cad_objects import CADObject
from models.validation_reports import VaastuReport, ValidationIssue, ValidationSuggestion
from utils.geometry import GeometryHelper
class VaastuValidator:
    VAASTU_RULES = {
        'bedroom': {
            'ideal_directions': ['south', 'southwest', 'west'],
            'avoid_directions': ['north', 'northeast'],
            'description': 'Master bedroom in southwest brings stability and peace'
        },
        'kitchen': {
            'ideal_directions': ['southeast', 'northwest'],
            'avoid_directions': ['northeast', 'southwest'],
            'description': 'Kitchen in southeast (Agni corner) ensures health and prosperity'
        },
        'bathroom': {
            'ideal_directions': ['northwest', 'west', 'south'],
            'avoid_directions': ['northeast', 'east'],
            'description': 'Bathrooms in west or northwest prevent negative energy'
        },
        'living room': {
            'ideal_directions': ['north', 'northeast', 'east'],
            'avoid_directions': ['southwest'],
            'description': 'Living room in north or east attracts positive energy and guests'
        },
        'pooja room': {
            'ideal_directions': ['northeast', 'east', 'north'],
            'avoid_directions': ['south', 'southwest'],
            'description': 'Prayer room in northeast (Ishanya corner) brings spiritual growth'
        },
        'main door': {
            'ideal_directions': ['north', 'northeast', 'east'],
            'avoid_directions': ['south', 'southwest'],
            'description': 'Main entrance in north or east brings prosperity'
        },
        'stove': {
            'ideal_directions': ['southeast'],
            'avoid_directions': ['northwest', 'northeast'],
            'description': 'Stove in southeast ensures good health and wealth'
        },
        'sink': {
            'ideal_directions': ['northeast', 'north'],
            'avoid_directions': ['southwest'],
            'description': 'Sink in northeast ensures positive water flow'
        },
        'bed': {
            'ideal_directions': ['south', 'east'],
            'avoid_directions': ['north'],
            'description': 'Head towards south or east ensures good sleep and health'
        }
    }
    def validate(self, objects: List[CADObject]) -> VaastuReport:
        """Validate all objects for Vaastu compliance"""
        issues = []
        suggestions = []
        score = 100
        rooms = [obj for obj in objects if obj.type == 'room']
        furniture = [obj for obj in objects if obj.type == 'furniture']
        doors = [obj for obj in objects if obj.type == 'door']
        # Validate rooms
        room_score = self._validate_rooms(rooms, issues, suggestions)
        score += room_score
        # Validate furniture
        furniture_score = self._validate_furniture(furniture, issues, suggestions)
        score += furniture_score
        # Validate doors
        door_score = self._validate_doors(doors, issues, suggestions)
        score += door_score
        # Check Brahmasthan (center)
        center_score = self._check_brahmasthan(objects, issues, suggestions)
        score += center_score
        # Ensure score is within bounds
        score = max(0, min(100, score))
        return VaastuReport(
            score=score,
            issues=issues,
            suggestions=suggestions,
            compliant=score >= 70
        )
    def _validate_rooms(self, rooms: List[CADObject], issues: List, suggestions: List) -> float:
        """Validate room placements"""
        score_delta = 0
        for room in rooms:
            if room.name not in self.VAASTU_RULES:
                continue
            rules = self.VAASTU_RULES[room.name]

            if not room.direction:
                continue

            if room.direction in rules['avoid_directions']:
                issues.append(ValidationIssue(
                    severity='error',
                    item=room.name,
                    message=f"{room.name.title()} in {room.direction} is highly unfavorable. {rules['description']}"
                ))
                score_delta -= 20

            elif room.direction not in rules['ideal_directions']:
                issues.append(ValidationIssue(
                    severity='warning',
                    item=room.name,
                    message=f"{room.name.title()} in {room.direction} is acceptable but not ideal. Best directions: {', '.join(rules['ideal_directions'])}"
                ))
                score_delta -= 10

            else:
                suggestions.append(ValidationSuggestion(
                    type='positive',
                    item=room.name,
                    message=f"{room.name.title()} in {room.direction} is excellent! {rules['description']}"
                ))

        return score_delta

    def _validate_furniture(self, furniture: List[CADObject], issues: List, suggestions: List) -> float:
        """Validate furniture placements"""
        score_delta = 0

        for item in furniture:
            if item.name not in self.VAASTU_RULES:
                continue

            rules = self.VAASTU_RULES[item.name]

            if not item.direction:
                continue

            if item.direction in rules['avoid_directions']:
                issues.append(ValidationIssue(
                    severity='error',
                    item=item.name,
                    message=f"{item.name.title()} in {item.direction} is unfavorable. {rules['description']}"
                ))
                score_delta -= 15

            elif item.direction in rules['ideal_directions']:
                suggestions.append(ValidationSuggestion(
                    type='positive',
                    item=item.name,
                    message=f"{item.name.title()} placement in {item.direction} is perfect!"
                ))

        return score_delta

    def _validate_doors(self, doors: List[CADObject], issues: List, suggestions: List) -> float:
        """Validate door placements"""
        score_delta = 0

        main_door = next((d for d in doors if 'main' in d.name.lower()), None)

        if main_door and main_door.direction:
            rules = self.VAASTU_RULES['main door']

            if main_door.direction not in rules['ideal_directions']:
                issues.append(ValidationIssue(
                    severity='warning',
                    item='main door',
                    message=f"Main entrance in {main_door.direction} is workable but {', '.join(rules['ideal_directions'])} is more auspicious"
                ))
                score_delta -= 8
            else:
                suggestions.append(ValidationSuggestion(
                    type='positive',
                    item='main door',
                    message=f"Main entrance in {main_door.direction} is excellent for prosperity!"
                ))

        return score_delta

    def _check_brahmasthan(self, objects: List[CADObject], issues: List, suggestions: List) -> float:
        """Check if center (Brahmasthan) is kept open"""
        score_delta = 0
        center_x, center_y = 400, 300
        center_radius = 100

        objects_in_center = [
            obj for obj in objects
            if GeometryHelper.distance_to_point(obj, center_x, center_y) < center_radius
        ]

        if objects_in_center:
            issues.append(ValidationIssue(
                severity='warning',
                item='center',
                message='Brahmasthan (center) should be kept open and free of heavy structures for positive energy flow'
            ))
            score_delta -= 12
        else:
            suggestions.append(ValidationSuggestion(
                type='positive',
                item='center',
                message='Brahmasthan (center) is open - excellent for energy circulation!'
            ))

        return score_delta