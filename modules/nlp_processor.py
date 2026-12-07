import re
import nltk
from typing import Dict, Optional, Tuple
from models.cad_objects import CADObject
import time

# Download required NLTK data (run once)
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')
    nltk.download('averaged_perceptron_tagger')
    nltk.download('maxent_ne_chunker')
    nltk.download('words')


class NLPProcessor:
    """
    Processes natural language commands using NLTK and regex patterns
    """

    def __init__(self):
        # Define room types
        self.room_types = [
            'bedroom', 'kitchen', 'bathroom', 'living room', 'dining room',
            'pooja room', 'prayer room', 'study room', 'guest room', 'hall'
        ]

        # Define furniture types
        self.furniture_types = [
            'bed', 'sofa', 'couch', 'table', 'chair', 'desk', 'wardrobe',
            'stove', 'sink', 'cabinet', 'shelf', 'bookshelf'
        ]

        # Define opening types
        self.opening_types = ['door', 'window', 'main door', 'entrance']

        # Define directions
        self.directions = [
            'north', 'south', 'east', 'west',
            'northeast', 'northwest', 'southeast', 'southwest'
        ]

        # Define intents
        self.intents = ['add', 'create', 'place', 'put', 'remove', 'delete', 'modify', 'move']

    def process_command(self, text: str) -> Dict:
        """
        Process natural language command using NLTK and regex

        Args:
            text: Natural language command

        Returns:
            Dictionary with intent, entity, direction, dimensions, etc.
        """
        text_lower = text.lower().strip()

        # Tokenize the text
        tokens = nltk.word_tokenize(text_lower)

        # Extract intent
        intent = self._extract_intent(text_lower)

        # Extract entity (room, furniture, or opening)
        entity, entity_type = self._extract_entity(text_lower)

        # Extract direction
        direction = self._extract_direction(text_lower)

        # Extract dimensions
        dimensions = self._extract_dimensions(text_lower)

        # Calculate confidence
        confidence = self._calculate_confidence(intent, entity, direction, dimensions)

        return {
            'intent': intent,
            'entity': entity,
            'entity_type': entity_type,
            'direction': direction,
            'dimensions': dimensions,
            'confidence': confidence,
            'original_text': text
        }

    def _extract_intent(self, text: str) -> Optional[str]:
        """Extract user intent from text using regex"""
        for intent in self.intents:
            pattern = r'\b' + intent + r'\b'
            if re.search(pattern, text):
                # Map similar intents
                if intent in ['create', 'place', 'put']:
                    return 'add'
                elif intent in ['delete']:
                    return 'remove'
                return intent

        # Default intent if none found
        return 'add'

    def _extract_entity(self, text: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract entity (room/furniture/opening) using pattern matching"""
        # Check for rooms (prioritize multi-word matches)
        for room in sorted(self.room_types, key=len, reverse=True):
            pattern = r'\b' + room.replace(' ', r'\s+') + r'\b'
            if re.search(pattern, text):
                return (room, 'room')

        # Check for furniture
        for furniture in self.furniture_types:
            pattern = r'\b' + furniture + r'\b'
            if re.search(pattern, text):
                return (furniture, 'furniture')

        # Check for openings
        for opening in sorted(self.opening_types, key=len, reverse=True):
            pattern = r'\b' + opening.replace(' ', r'\s+') + r'\b'
            if re.search(pattern, text):
                return (opening, 'door' if 'door' in opening else 'window')

        return (None, None)

    def _extract_direction(self, text: str) -> Optional[str]:
        """Extract direction using regex"""
        # Check for compound directions first (northeast, etc.)
        for direction in sorted(self.directions, key=len, reverse=True):
            pattern = r'\b' + direction + r'\b'
            if re.search(pattern, text):
                return direction

        return None

    def _extract_dimensions(self, text: str) -> Dict[str, Optional[float]]:
        """Extract dimensions using regex patterns"""
        dimensions = {
            'width': None,
            'height': None,
            'unit': 'feet'  # Default unit
        }

        # Check for unit
        if re.search(r'\bmeters?\b|\bm\b', text):
            dimensions['unit'] = 'meters'

        # Extract width
        width_patterns = [
            r'(\d+\.?\d*)\s*(?:feet|ft|meters?|m)?\s*(?:wide|width)',
            r'width\s*(?:of\s*)?(\d+\.?\d*)',
            r'(\d+\.?\d*)\s*(?:feet|ft|meters?|m)?\s*wide'
        ]

        for pattern in width_patterns:
            match = re.search(pattern, text)
            if match:
                dimensions['width'] = float(match.group(1))
                break

        # Extract height/length
        height_patterns = [
            r'(\d+\.?\d*)\s*(?:feet|ft|meters?|m)?\s*(?:long|length|height|tall)',
            r'length\s*(?:of\s*)?(\d+\.?\d*)',
            r'height\s*(?:of\s*)?(\d+\.?\d*)',
            r'(\d+\.?\d*)\s*(?:feet|ft|meters?|m)?\s*(?:long|tall)'
        ]

        for pattern in height_patterns:
            match = re.search(pattern, text)
            if match:
                dimensions['height'] = float(match.group(1))
                break

        # Look for "X by Y" or "X x Y" pattern
        by_pattern = r'(\d+\.?\d*)\s*(?:by|x)\s*(\d+\.?\d*)'
        match = re.search(by_pattern, text)
        if match:
            if dimensions['width'] is None:
                dimensions['width'] = float(match.group(1))
            if dimensions['height'] is None:
                dimensions['height'] = float(match.group(2))

        return dimensions

    def _calculate_confidence(
            self,
            intent: Optional[str],
            entity: Optional[str],
            direction: Optional[str],
            dimensions: Dict
    ) -> float:
        """Calculate confidence score for the parsed command"""
        confidence = 0.0

        # Intent found
        if intent:
            confidence += 0.3

        # Entity found
        if entity:
            confidence += 0.4

        # Direction found
        if direction:
            confidence += 0.15

        # Dimensions found
        if dimensions['width'] or dimensions['height']:
            confidence += 0.15

        return min(confidence, 1.0)

    def get_default_dimensions(self, entity: str, entity_type: str) -> Dict[str, float]:
        """Get default dimensions for an entity"""
        # Default room sizes (in pixels, 1 foot = 10 pixels)
        default_room_sizes = {
            'bedroom': {'width': 200, 'height': 150},
            'kitchen': {'width': 150, 'height': 120},
            'bathroom': {'width': 80, 'height': 80},
            'living room': {'width': 250, 'height': 200},
            'pooja room': {'width': 80, 'height': 80},
            'dining room': {'width': 180, 'height': 150},
        }

        # Default furniture sizes
        default_furniture_sizes = {
            'bed': {'width': 150, 'height': 200},
            'sofa': {'width': 180, 'height': 80},
            'table': {'width': 120, 'height': 80},
            'chair': {'width': 50, 'height': 50},
            'stove': {'width': 60, 'height': 60},
            'sink': {'width': 80, 'height': 60},
            'wardrobe': {'width': 80, 'height': 200},
        }

        # Default opening sizes
        default_opening_sizes = {
            'door': {'width': 80, 'height': 10},
            'window': {'width': 100, 'height': 10},
            'main door': {'width': 90, 'height': 10},
        }

        if entity_type == 'room':
            return default_room_sizes.get(entity, {'width': 150, 'height': 150})
        elif entity_type == 'furniture':
            return default_furniture_sizes.get(entity, {'width': 80, 'height': 80})
        elif entity_type in ['door', 'window']:
            return default_opening_sizes.get(entity, {'width': 80, 'height': 10})

        return {'width': 100, 'height': 100}