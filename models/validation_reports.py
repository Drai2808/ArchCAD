from pydantic import BaseModel
from typing import List

class ValidationIssue(BaseModel):
    severity: str  # 'error', 'warning', 'info'
    item: str
    message: str

class ValidationSuggestion(BaseModel):
    type: str  # 'positive', 'neutral'
    item: str
    message: str

class VaastuReport(BaseModel):
    score: float
    issues: List[ValidationIssue]
    suggestions: List[ValidationSuggestion]
    compliant: bool

class PracticalReport(BaseModel):
    score: float
    issues: List[ValidationIssue]
    suggestions: List[ValidationSuggestion]
    practical: bool

class ValidationResponse(BaseModel):
    vaastu: VaastuReport
    practical: PracticalReport