import json
from typing import Optional
from fastapi import APIRouter, Depends
from sqlmodel import SQLModel, create_engine, Session, select
from ..core.config import get_settings
from ..models.db import Job, Resume, Evaluation

settings = get_settings()
engine = create_engine(settings.DATABASE_URL, echo=False)
SQLModel.metadata.create_all(engine)

router = APIRouter(prefix="/api")

def get_session():
    with Session(engine) as session:
        yield session

@router.post("/job", response_model=Job)
def create_job(title: str, jd_text: str, location: Optional[str] = None, session: Session = Depends(get_session)):
    job = Job(title=title, jd_text=jd_text, location=location)
    session.add(job)
    session.commit()
    session.refresh(job)
    return job

@router.get("/jobs", response_model=list[Job])
def list_jobs(session: Session = Depends(get_session)):
    return session.exec(select(Job)).all()

@router.post("/resume", response_model=Resume)
def create_resume(name: Optional[str], raw_text: str, session: Session = Depends(get_session)):
    res = Resume(name=name, raw_text=raw_text)
    session.add(res)
    session.commit()
    session.refresh(res)
    return res

@router.get("/resumes", response_model=list[Resume])
def list_resumes(session: Session = Depends(get_session)):
    return session.exec(select(Resume)).all()

@router.post("/evaluation", response_model=Evaluation)
def create_evaluation(job_id: int, resume_id: int, score: float, verdict: str, feedback: str, missing_json: str, session: Session = Depends(get_session)):
    ev = Evaluation(job_id=job_id, resume_id=resume_id, score=score, verdict=verdict, feedback=feedback, missing=missing_json)
    session.add(ev)
    session.commit()
    session.refresh(ev)
    return ev

@router.get("/evaluations", response_model=list[Evaluation])
def list_evaluations(job_id: Optional[int] = None, min_score: Optional[float] = None, location: Optional[str] = None, role: Optional[str] = None, session: Session = Depends(get_session)):
    q = select(Evaluation)
    if job_id is not None:
        q = q.where(Evaluation.job_id == job_id)
    if min_score is not None:
        q = q.where(Evaluation.score >= min_score)
    res = session.exec(q).all()
    # Optional post-filter by joining Job (simple in-memory filter for SQLite MVP)
    if location or role:
        jobs = {j.id: j for j in session.exec(select(Job)).all()}
        def ok(ev: Evaluation):
            j = jobs.get(ev.job_id)
            if not j:
                return False
            if location and (j.location or "").lower() != location.lower():
                return False
            if role and role.lower() not in (j.title or "").lower():
                return False
            return True
        res = [ev for ev in res if ok(ev)]
    return res

@router.delete("/evaluations")
def delete_evaluations(job_id: Optional[int] = None, min_score: Optional[float] = None, location: Optional[str] = None, role: Optional[str] = None, session: Session = Depends(get_session)):
    # Select evaluations per simple filters
    q = select(Evaluation)
    if job_id is not None:
        q = q.where(Evaluation.job_id == job_id)
    if min_score is not None:
        q = q.where(Evaluation.score >= min_score)
    evs = session.exec(q).all()

    # Post-filter by role/location using Job join in memory (SQLite-safe)
    if role or location:
        jobs = {j.id: j for j in session.exec(select(Job)).all()}
        def ok(ev: Evaluation):
            j = jobs.get(ev.job_id)
            if not j:
                return False
            if location and (j.location or "").lower() != location.lower():
                return False
            if role and role.lower() not in (j.title or "").lower():
                return False
            return True
        evs = [ev for ev in evs if ok(ev)]

    count = 0
    for ev in evs:
        session.delete(ev)
        count += 1
    session.commit()
    return {"deleted": count}
