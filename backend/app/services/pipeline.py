import io
import os
from typing import Optional, Dict, Any
from .text_extraction import extract_text_from_file
from .parsing import parse_resume, parse_jd
from .vector import VectorService
from .scoring import ScoringService
from .llm import LLMService
from ..core.config import get_settings
from .graph import AnalysisGraph
from ..schemas.models import EvaluationResponse, MissingElement

settings = get_settings()

vector_service = VectorService(settings)
llm_service = LLMService(settings)
scoring_service = ScoringService(vector_service, llm_service)
graph = AnalysisGraph(scoring_service)

async def evaluate_resume_against_jd(
    jd_bytes: bytes,
    jd_filename: str,
    resume_bytes: bytes,
    resume_filename: str,
    role: Optional[str],
    location: Optional[str],
) -> EvaluationResponse:
    jd_text = extract_text_from_file(jd_bytes, jd_filename)
    resume_text = extract_text_from_file(resume_bytes, resume_filename)

    state = graph.run({"role": role or "", "jd_text": jd_text, "resume_text": resume_text})
    jd_struct = state["jd_struct"]
    result = state["result"]

    return EvaluationResponse(
        score=result["score"],
        verdict=result["verdict"],
        missing=[MissingElement(**m) for m in result["missing"]],
        feedback=result["feedback"],
        job_role=jd_struct.get("role"),
        location=location,
        debug=result.get("debug"),
    )
