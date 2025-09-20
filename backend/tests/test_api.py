import os
import io
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_evaluate_text_fallback(monkeypatch):
    jd = io.BytesIO(b"Title: Data Scientist\nRequirements: python, ml")
    resume = io.BytesIO(b"Skills: python, ml\nProjects: ML pipeline")
    # Avoid real LLM call by patching scoring LLM feedback
    from app.services.scoring import ScoringService
    orig = ScoringService.evaluate
    def fake_eval(self, jd_s, res_s):
        return {"score": 80.0, "verdict": "High", "missing": [], "feedback": "Good fit"}
    monkeypatch.setattr(ScoringService, "evaluate", fake_eval)

    files = {
        "jd_file": ("jd.txt", jd.getvalue(), "text/plain"),
        "resume_file": ("resume.txt", resume.getvalue(), "text/plain"),
    }
    r = client.post("/api/evaluate", files=files)
    assert r.status_code == 200
    data = r.json()
    assert data["score"] == 80.0
    assert data["verdict"] == "High"
