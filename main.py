from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from typing import List
import json

from models.cad_objects import CADObject, CommandRequest, CommandResponse
from models.validation_reports import ValidationResponse
from modules import (
    VaastuValidator,
    PracticalValidator,
    NLPProcessor,
    RoomPlacementEngine,
    CADGenerator
)

# Initialize FastAPI app
app = FastAPI(
    title="Floorplan CAD API",
    description="Voice-controlled floorplan design with Vaastu and practical validation",
    version="2.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize modules
vaastu_validator = VaastuValidator()
practical_validator = PracticalValidator()
nlp_processor = NLPProcessor()
room_placement = RoomPlacementEngine()
cad_generator = CADGenerator()


# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "Floorplan CAD API with Vaastu & Practical Validation",
        "version": "2.0.0",
        "features": [
            "Natural Language Processing",
            "Voice Command Support",
            "Vaastu Compliance Checking",
            "Practical Design Validation",
            "Smart Room Placement",
            "CAD Export (DXF, OBJ, SVG, JSON)"
        ],
        "endpoints": {
            "process_command": "/api/process-command",
            "validate": "/api/validate",
            "vaastu_guidelines": "/api/vaastu-guidelines",
            "export_dxf": "/api/export/dxf",
            "export_obj": "/api/export/obj",
            "export_svg": "/api/export/svg",
            "export_json": "/api/export/json"
        }
    }


# Health check
@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "nlp_loaded": nlp_processor.nlp is not None,
        "modules": {
            "vaastu_validator": "ready",
            "practical_validator": "ready",
            "nlp_processor": "ready",
            "room_placement": "ready",
            "cad_generator": "ready"
        }
    }


# Process natural language command
@app.post("/api/process-command", response_model=CommandResponse)
async def process_command(request: CommandRequest):
    """
    Process natural language command and generate CAD objects
    """
    try:
        # Parse command with NLP
        parsed = nlp_processor.process_command(request.text)

        if parsed['confidence'] < 0.4:
            return CommandResponse(
                success=False,
                objects=[],
                message="Could not understand command. Please try rephrasing.",
                confidence=parsed['confidence']
            )

        # Extract details
        intent = parsed['intent']
        entity = parsed['entity']
        entity_type = parsed['entity_type']
        direction = parsed['direction'] or 'center'
        dimensions = parsed['dimensions']

        if not entity:
            return CommandResponse(
                success=False,
                objects=[],
                message="Could not identify what to add. Please specify a room or furniture.",
                confidence=parsed['confidence']
            )

        # Get dimensions (use provided or defaults)
        defaults = nlp_processor.get_default_dimensions(entity, entity_type)

        if dimensions['width']:
            width = dimensions['width'] * cad_generator.SCALE_FACTOR
        else:
            width = defaults['width']

        if dimensions['height']:
            height = dimensions['height'] * cad_generator.SCALE_FACTOR
        else:
            height = defaults['height']

        # Get existing objects from context (if provided)
        existing_objects = []
        if request.context and 'existing_objects' in request.context:
            existing_objects = [
                CADObject(**obj) for obj in request.context['existing_objects']
            ]

        # Suggest position based on direction and existing objects
        x, y = room_placement.suggest_position(
            entity,
            direction,
            width,
            height,
            existing_objects
        )

        # Create CAD object
        if entity_type == 'room':
            cad_object = cad_generator.create_room(entity, direction, width, height, x, y)
        elif entity_type == 'furniture':
            cad_object = cad_generator.create_furniture(entity, direction, width, height, x, y)
        elif entity_type in ['door', 'window']:
            cad_object = cad_generator.create_opening(entity, entity_type, direction, width, height, x, y)
        else:
            raise ValueError(f"Unknown entity type: {entity_type}")

        return CommandResponse(
            success=True,
            objects=[cad_object],
            message=f"Successfully created {entity} in {direction}",
            confidence=parsed['confidence']
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Validate floorplan
@app.post("/api/validate", response_model=ValidationResponse)
async def validate_floorplan(objects: List[CADObject]):
    """
    Validate floorplan for both Vaastu compliance and practical design
    """
    try:
        vaastu_report = vaastu_validator.validate(objects)
        practical_report = practical_validator.validate(objects)

        return ValidationResponse(
            vaastu=vaastu_report,
            practical=practical_report
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Get Vaastu guidelines
@app.get("/api/vaastu-guidelines")
async def get_vaastu_guidelines():
    """
    Get comprehensive Vaastu guidelines for reference
    """
    return {
        "guidelines": VaastuValidator.VAASTU_RULES,
        "directions": {
            "north": {
                "element": "Water",
                "deity": "Kubera (God of Wealth)",
                "benefits": "Wealth, opportunities, prosperity",
                "suitable_for": ["Living room", "Entrance", "Safe/Locker"]
            },
            "northeast": {
                "element": "Water + Air",
                "deity": "Ishanya",
                "benefits": "Spirituality, clarity, positive energy",
                "suitable_for": ["Pooja room", "Meditation space", "Water features"]
            },
            "east": {
                "element": "Air",
                "deity": "Indra (King of Gods)",
                "benefits": "Health, growth, enlightenment",
                "suitable_for": ["Living room", "Study room", "Windows"]
            },
            "southeast": {
                "element": "Fire",
                "deity": "Agni (Fire God)",
                "benefits": "Energy, vitality, prosperity",
                "suitable_for": ["Kitchen", "Electrical items", "Stove"]
            },
            "south": {
                "element": "Earth",
                "deity": "Yama (God of Death)",
                "benefits": "Fame, recognition, stability",
                "suitable_for": ["Bedroom", "Heavy furniture"]
            },
            "southwest": {
                "element": "Earth",
                "deity": "Nairutya",
                "benefits": "Stability, strength, grounding",
                "suitable_for": ["Master bedroom", "Heavy items", "Storage"]
            },
            "west": {
                "element": "Space",
                "deity": "Varuna (Water God)",
                "benefits": "Gains, profits, satisfaction",
                "suitable_for": ["Dining room", "Children's room"]
            },
            "northwest": {
                "element": "Air",
                "deity": "Vayu (Wind God)",
                "benefits": "Movement, change, relationships",
                "suitable_for": ["Guest room", "Bathroom", "Garage"]
            }
        },
        "general_principles": [
            "Keep the center (Brahmasthan) open and uncluttered",
            "Main entrance should face north, east, or northeast",
            "Sleep with head towards south or east, never north",
            "Kitchen in southeast with stove in southeast corner",
            "Pooja room in northeast corner",
            "Heavy furniture in south and west",
            "More open space in north and east than south and west"
        ]
    }


# Export to DXF
@app.post("/api/export/dxf")
async def export_dxf(objects: List[CADObject]):
    """Export floorplan to DXF format (AutoCAD compatible)"""
    try:
        dxf_bytes = cad_generator.export_to_dxf(objects)
        return Response(
            content=dxf_bytes,
            media_type="application/dxf",
            headers={"Content-Disposition": "attachment; filename=floorplan.dxf"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Export to OBJ
@app.post("/api/export/obj")
async def export_obj(objects: List[CADObject]):
    """Export floorplan to OBJ 3D format"""
    try:
        obj_content = cad_generator.export_to_obj(objects)
        return Response(
            content=obj_content,
            media_type="application/obj",
            headers={"Content-Disposition": "attachment; filename=floorplan.obj"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Export to SVG
@app.post("/api/export/svg")
async def export_svg(objects: List[CADObject]):
    """Export floorplan to SVG format"""
    try:
        svg_content = cad_generator.export_to_svg(objects)
        return Response(
            content=svg_content,
            media_type="image/svg+xml",
            headers={"Content-Disposition": "attachment; filename=floorplan.svg"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Export to JSON
@app.post("/api/export/json")
async def export_json(objects: List[CADObject]):
    """Export floorplan to JSON format"""
    try:
        json_content = cad_generator.export_to_json(objects)
        return Response(
            content=json_content,
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=floorplan.json"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Run the application
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)