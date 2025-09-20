from typing import List
from langchain_openai import ChatOpenAI
import os
import hashlib

SYSTEM_FEEDBACK = (
    "You are an expert career mentor. Given job requirements and a candidate resume, provide concise, actionable feedback to improve fit, including missing skills, projects, and certifications. Focus on specifics and prioritize the top 5 actions."
)

class LLMService:
    def __init__(self, settings):
        # Store settings; initialize client lazily
        self.settings = settings
        self._llm = None
        # Simple in-memory caches
        self._cache_jd: dict[str, dict] = {}
        self._cache_res: dict[str, dict] = {}
        self._cache_judge: dict[str, dict] = {}
        # LangSmith tracing support if env provided
        if settings.LANGCHAIN_TRACING_V2.lower() == "true":
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            if settings.LANGCHAIN_PROJECT:
                os.environ["LANGCHAIN_PROJECT"] = settings.LANGCHAIN_PROJECT
            if getattr(settings, "LANGCHAIN_API_KEY", ""):
                os.environ["LANGCHAIN_API_KEY"] = settings.LANGCHAIN_API_KEY

    @property
    def llm(self):
        if self._llm is None and self.settings.OPENAI_API_KEY:
            try:
                self._llm = ChatOpenAI(model=self.settings.LLM_MODEL, api_key=self.settings.OPENAI_API_KEY, temperature=0.2)
            except Exception:
                self._llm = None
        return self._llm

    def feedback(self, role: str, must_skills: List[str], good_skills: List[str], resume_summary: str) -> str:
        prompt = f"System: {SYSTEM_FEEDBACK}\nRole: {role}\nMust Skills: {', '.join(must_skills)}\nGood Skills: {', '.join(good_skills)}\nResume: {resume_summary[:3000]}\nInstructions: Return bullet points with concrete recommendations."
        # Simple call; in production, use structured output
        if not self.llm:
            # Graceful fallback if API not configured
            return "LLM feedback unavailable (missing or invalid OpenAI configuration). Focus on covering must-have skills and add 1-2 relevant projects/certifications."
        resp = self.llm.invoke(prompt)
        return getattr(resp, 'content', str(resp))

    def judge_score(self, role: str, must_skills: List[str], good_skills: List[str], jd_text: str, resume_text: str) -> dict:
        """Ask the LLM to provide a 0-100 relevance score and short rationale.
        Returns: { 'score': float 0-100, 'rationale': str }
        """
        if not self.llm:
            # No LLM available; return neutral influence
            return {"score": None, "rationale": "LLM scoring unavailable."}
        prompt = (
            "You are an objective evaluator. Compare the Job Description and Resume and output a single JSON line with keys: score (0-100 float) and rationale (string).\n"
            "Scoring guidance: Use the full 0–100 range. Strong alignment with most must-have skills → 85–100. Partial alignment (some must-haves missing) → 40–70. Minimal alignment → 0–20.\n"
            "Prioritize must-have skills and directly relevant experience; consider semantic alignment, projects, and tools. Penalize unrelated content and vague claims. Avoid clustering all candidates in the 60–70 band.\n"
            f"Role: {role}\nMust Skills: {', '.join(must_skills)}\nGood Skills: {', '.join(good_skills)}\n"
            "Job Description:\n" + jd_text[:5000] + "\n"
            "Resume:\n" + resume_text[:5000] + "\n"
            "Return JSON only, e.g., {\"score\": 72.5, \"rationale\": \"...\"}."
        )
        try:
            key = hashlib.sha256((role + "|" + ",".join(must_skills) + "|" + ",".join(good_skills) + "|" + jd_text + "|" + resume_text).encode("utf-8", errors="ignore")).hexdigest()
            if key in self._cache_judge:
                return self._cache_judge[key]
            resp = self.llm.invoke(prompt)
            content = getattr(resp, 'content', str(resp))
            import json
            data = json.loads(content.strip())
            score = float(max(0.0, min(100.0, data.get('score', 0.0))))
            rationale = str(data.get('rationale', ''))
            out = {"score": score, "rationale": rationale}
            if len(self._cache_judge) > 512:
                self._cache_judge.clear()
            self._cache_judge[key] = out
            return out
        except Exception:
            return {"score": None, "rationale": "Parse error or model response invalid."}

    def extract_jd_factors(self, text: str) -> dict:
        """Use LLM to extract structured JD factors: role, must_skills, good_skills, qualifications.
        Returns keys similar to parsing.py but LLM-derived.
        """
        if not self.llm:
            return {}
        prompt = (
            "Extract from the following Job Description a concise JSON object with keys:"
            " role (string), must_skills (string[]), good_skills (string[]), qualifications (string[])."
            " Only return JSON. Avoid generic HR phrases; keep technical skills short.\nJD:\n" + text[:6000]
        )
        try:
            key = hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()
            if key in self._cache_jd:
                return self._cache_jd[key]
            resp = self.llm.invoke(prompt)
            import json
            data = json.loads(getattr(resp, 'content', str(resp)).strip())
            if len(self._cache_jd) > 512:
                self._cache_jd.clear()
            self._cache_jd[key] = data
            return data
        except Exception:
            return {}

    def extract_resume_factors(self, text: str) -> dict:
        """Use LLM to extract resume factors: skills, education (degrees), projects (count), years_experience (float), gpa (float|null)."""
        if not self.llm:
            return {}
        prompt = (
            "Extract from the following Resume a concise JSON object with keys:"
            " skills (string[]), education (string[]), projects (integer), years_experience (number), gpa (number|null)."
            " Only return JSON; approximate if needed; set values null if absent.\nResume:\n" + text[:6000]
        )
        try:
            key = hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()
            if key in self._cache_res:
                return self._cache_res[key]
            resp = self.llm.invoke(prompt)
            import json
            data = json.loads(getattr(resp, 'content', str(resp)).strip())
            # light normalization
            if isinstance(data.get('projects'), str):
                import re
                m = re.search(r"\d+", data['projects'])
                data['projects'] = int(m.group(0)) if m else 0
            if len(self._cache_res) > 512:
                self._cache_res.clear()
            self._cache_res[key] = data
            return data
        except Exception:
            return {}
