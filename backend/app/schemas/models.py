from pydantic import BaseModel, Field
from typing import List, Optional

class MissingElement(BaseModel):
    type: str
    item: str

class EvaluationResponse(BaseModel):
    score: float = Field(ge=0, le=100)
    verdict: str
    missing: List[MissingElement]
    feedback: str
    job_role: Optional[str] = None
    location: Optional[str] = None
    resume_id: Optional[int] = None
    job_id: Optional[int] = None
    debug: Optional[dict] = None
