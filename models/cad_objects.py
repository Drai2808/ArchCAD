from pydantic import BaseModel
from typing import Optional, Dict, Any, List

class CADObject(BaseModel):
    id: int
    type: str  # 'room', 'furniture', 'door', 'window'
    name: str
    x: float
    y: float
    width: float
    height: float
    depth: Optional[float] = None  # For 3D
    direction: Optional[str] = None
    color: str
    metadata: Optional[Dict[str, Any]] = None

class CommandRequest(BaseModel):
    text: str
    context: Optional[Dict[str, Any]] = None

class CommandResponse(BaseModel):
    success: bool
    objects: List[CADObject]
    message: str
    confidence: Optional[float] = None