from app.services.scoring import ScoringService
from app.services.vector import VectorService
from app.services.llm import LLMService
from app.core.config import Settings

class DummyLLM(LLMService):
    def __init__(self):
        pass
    def feedback(self, role, must, good, resume):
        return "Mock feedback"

class DummyVec(VectorService):
    def __init__(self):
        self.settings = Settings()
    def similarity(self, a, b):
        return 0.5


def test_scoring_basic():
    scorer = ScoringService(DummyVec(), DummyLLM())
    jd = {"raw":"data science role", "must_skills":["python","ml"], "good_skills":["nlp"], "qualifications":["b.tech"], "role":"Data Scientist"}
    resume = {"raw":"python and ml projects", "skills":["python","ml"], "education":["b.tech"]}
    res = scorer.evaluate(jd, resume)
    assert res["score"] > 50
    assert res["verdict"] in ("Medium","High")
