from fastapi import APIRouter, UploadFile, File, Form, Depends
from typing import Optional, List
from ..services.pipeline import evaluate_resume_against_jd
from ..schemas.models import EvaluationResponse
from ..api.crud import get_session
from sqlmodel import Session
from ..models.db import Job, Resume, Evaluation
from sqlmodel import select
import json

router = APIRouter(prefix="/api")

@router.post("/evaluate", response_model=EvaluationResponse)
async def evaluate(
    jd_file: UploadFile = File(...),
    resume_file: UploadFile = File(...),
    role: Optional[str] = Form(None),
    location: Optional[str] = Form(None),
    session: Session = Depends(get_session),
):
    jd_bytes = await jd_file.read()
    resume_bytes = await resume_file.read()
    result = await evaluate_resume_against_jd(jd_bytes, jd_file.filename, resume_bytes, resume_file.filename, role, location)

    # Persist JD & Resume & Evaluation
    jd_text = jd_bytes.decode("utf-8", errors="ignore")
    res_text = resume_bytes.decode("utf-8", errors="ignore")
    job = Job(title=role or "", jd_text=jd_text, location=location)
    session.add(job)
    session.commit(); session.refresh(job)

    res = Resume(name=resume_file.filename, raw_text=res_text)
    session.add(res)
    session.commit(); session.refresh(res)

    ev = Evaluation(job_id=job.id, resume_id=res.id, score=result.score, verdict=result.verdict, feedback=result.feedback, missing=json.dumps([m.dict() for m in result.missing]))
    session.add(ev)
    session.commit(); session.refresh(ev)

    result.job_id = job.id
    result.resume_id = res.id
    return result


@router.post("/evaluate/batch", response_model=List[EvaluationResponse])
async def evaluate_batch(
    jd_file: UploadFile = File(...),
    resume_files: List[UploadFile] = File(...),
    role: Optional[str] = Form(None),
    location: Optional[str] = Form(None),
    session: Session = Depends(get_session),
):
    jd_bytes = await jd_file.read()
    jd_text = jd_bytes.decode("utf-8", errors="ignore")

    # Create a Job record once
    job = Job(title=role or "", jd_text=jd_text, location=location)
    session.add(job)
    session.commit(); session.refresh(job)

    results: List[EvaluationResponse] = []
    for rf in resume_files:
        resume_bytes = await rf.read()
        result = await evaluate_resume_against_jd(jd_bytes, jd_file.filename, resume_bytes, rf.filename, role, location)

        # Persist Resume + Evaluation
        res_text = resume_bytes.decode("utf-8", errors="ignore")
        res = Resume(name=rf.filename, raw_text=res_text)
        session.add(res)
        session.commit(); session.refresh(res)

        ev = Evaluation(
            job_id=job.id,
            resume_id=res.id,
            score=result.score,
            verdict=result.verdict,
            feedback=result.feedback,
            missing=json.dumps([m.dict() for m in result.missing]),
        )
        session.add(ev)
        session.commit(); session.refresh(ev)

        result.job_id = job.id
        result.resume_id = res.id
        results.append(result)

    return results
