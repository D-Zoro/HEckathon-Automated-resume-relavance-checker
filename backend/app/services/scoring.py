from typing import Dict, List
from difflib import SequenceMatcher
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from rank_bm25 import BM25Okapi
from .nlp.spacy_nltk import clean_tokens
import os

# Env-configurable weights (defaults emphasize LLM ~75%)
WEIGHTS_DEFAULT = {
    "llm": float(os.getenv("W_LLM", "0.75")),
    "hard": float(os.getenv("W_HARD", "0.12")),
    "good": float(os.getenv("W_GOOD", "0.02")),
    "edu": float(os.getenv("W_EDU", "0.01")),
    "tfidf": float(os.getenv("W_TFIDF", "0.03")),
    "bm25": float(os.getenv("W_BM25", "0.02")),
    "embed": float(os.getenv("W_EMBED", "0.05")),
    "projects": float(os.getenv("W_PROJECTS", "0.00")),
    "exp": float(os.getenv("W_EXP", "0.00")),
    "gpa": float(os.getenv("W_GPA", "0.00")),
}

def _normalize_weights(w: Dict[str, float]) -> Dict[str, float]:
    total = sum(max(0.0, v) for v in w.values()) or 1.0
    return {k: max(0.0, v) / total for k, v in w.items()}

class ScoringService:
    def __init__(self, vector_service, llm_service):
        self.vs = vector_service
        self.llm = llm_service
        self._weights = dict(WEIGHTS_DEFAULT)

    def get_weights(self) -> Dict[str, float]:
        return dict(self._weights)

    def set_weights(self, w: Dict[str, float]):
        if isinstance(w, dict):
            for k, v in w.items():
                try:
                    self._weights[k] = float(v)
                except Exception:
                    continue

    def reset_weights(self):
        self._weights = dict(WEIGHTS_DEFAULT)

    def _skill_norm(self, s: str) -> str:
        s = (s or "").strip().lower()
        # unify separators and common aliases
        s = s.replace("scikit learn", "scikit-learn").replace("sklearn", "scikit-learn")
        s = s.replace("tf ", "tensorflow ").replace(" tf", " tensorflow")
        s = s.replace("torch", "pytorch") if s in {"torch", "pytorch"} else s
        s = s.replace("powerbi", "power bi")
        # pyplot often implies matplotlib
        if s == "pyplot":
            s = "matplotlib"
        return s

    def _jaccard(self, a: List[str], b: List[str]) -> float:
        sa = set([self._skill_norm(x) for x in a if (x or "").strip()])
        sb = set([self._skill_norm(x) for x in b if (x or "").strip()])
        if not sa or not sb:
            return 0.0
        return len(sa & sb) / max(1, len(sa | sb))

    def _fuzzy(self, a: str, b: str) -> float:
        return SequenceMatcher(None, (a or "").lower(), (b or "").lower()).ratio()

    def evaluate(self, jd: Dict, resume: Dict) -> Dict:
        # Optionally enrich with LLM-extracted factors
        jd_raw, res_raw = jd.get("raw", ""), resume.get("raw", "")
        llm_jd = self.llm.extract_jd_factors(jd_raw) or {}
        llm_res = self.llm.extract_resume_factors(res_raw) or {}

        # Merge skills: parser first, then add LLM extras
        jd_must = list(dict.fromkeys((jd.get("must_skills", []) or []) + (llm_jd.get("must_skills", []) or [])))
        jd_good = list(dict.fromkeys((jd.get("good_skills", []) or []) + (llm_jd.get("good_skills", []) or [])))
        res_sk = list(dict.fromkeys((resume.get("skills", []) or []) + (llm_res.get("skills", []) or [])))

        # normalize inputs once
        jd_must_n = [self._skill_norm(x) for x in jd_must]
        jd_good_n = [self._skill_norm(x) for x in jd_good]
        res_sk_n = [self._skill_norm(x) for x in res_sk]

        hard_skill = self._jaccard(jd_must_n, res_sk_n)
        good_skill = self._jaccard(jd_good_n, res_sk_n)
        # Education/qualifications
        edu_match = self._jaccard(
            list(dict.fromkeys((jd.get("qualifications", []) or []) + (llm_jd.get("qualifications", []) or []))),
            list(dict.fromkeys((resume.get("education", []) or []) + (llm_res.get("education", []) or [])))
        )

        # TF-IDF on raw texts
        tfidf_sim = 0.0
        try:
            vec = TfidfVectorizer(min_df=1, stop_words='english')
            X = vec.fit_transform([jd_raw, res_raw])
            tfidf_sim = float(cosine_similarity(X[0], X[1])[0][0])
        except Exception:
            tfidf_sim = 0.0

        # BM25 using tokens
        bm25_score = 0.0
        try:
            res_tokens = clean_tokens(res_raw)
            jd_tokens = clean_tokens(jd_raw)
            if res_tokens and jd_tokens:
                bm25 = BM25Okapi([res_tokens])
                bm25_score = float(bm25.get_scores(jd_tokens)[0])
                # Normalize BM25 to 0-1 by a heuristic cap
                bm25_score = min(1.0, bm25_score / 10.0)
        except Exception:
            bm25_score = 0.0

        # Semantic via embeddings
        sem1 = self.vs.similarity(jd_raw, res_raw)

        # LLM reasoning score (soft match)
        llm_judgement = self.llm.judge_score(jd.get("role", ""), jd_must_n, jd_good_n, jd_raw, res_raw)
        llm_score = llm_judgement.get("score")
        if llm_score is None:
            llm_score_norm = 0.0
        else:
            llm_score_norm = float(llm_score) / 100.0

        # Additional soft signals: projects, experience, GPA
        projects = llm_res.get("projects") if isinstance(llm_res.get("projects"), int) else 0
        exp_years = float(llm_res.get("years_experience") or 0.0)
        gpa = llm_res.get("gpa")
        gpa_norm = 0.0
        try:
            if gpa is not None:
                g = float(gpa)
                # normalize 0-10 or 0-4 scales to 0-1 by guessing the scale
                if g > 5:
                    gpa_norm = min(1.0, g / 10.0)
                else:
                    gpa_norm = min(1.0, g / 4.0)
        except Exception:
            gpa_norm = 0.0

        # Overlap count for must-have skills to provide a small base boost
        overlap = len(set(jd_must_n) & set(res_sk_n))

        # Build weights (normalize to 1.0). If LLM unavailable, redistribute its weight to embed+hard.
        weights = dict(self._weights)
        if llm_score is None:
            moved = weights.get("llm", 0.0)
            weights["llm"] = 0.0
            weights["embed"] = weights.get("embed", 0.0) + moved / 2.0
            weights["hard"] = weights.get("hard", 0.0) + moved / 2.0
        weights = _normalize_weights(weights)

        projects_norm = min(1.0, (projects or 0) / 5.0)
        exp_norm = min(1.0, (exp_years or 0.0) / 5.0)

        # Weighted normalized sum (0..1)
        normalized_sum = (
            weights["hard"] * hard_skill +
            weights["good"] * good_skill +
            weights["edu"] * edu_match +
            weights["tfidf"] * tfidf_sim +
            weights["bm25"] * bm25_score +
            weights["embed"] * sem1 +
            weights["llm"] * llm_score_norm +
            weights["projects"] * projects_norm +
            weights["exp"] * exp_norm +
            weights["gpa"] * gpa_norm
        )

        score = normalized_sum * 100.0

        # Add a small boost per must-skill overlap (max 20)
        score += min(20, overlap * 4)
        score = max(0.0, min(100.0, score))

        # Missing elements (skills only; cap for readability)
        missing = []
        must = set([x for x in jd_must_n if 1 <= len(x) <= 40])
        have = set([x for x in res_sk_n if 1 <= len(x) <= 40])
        for s in sorted(must - have):
            missing.append({"type": "skill", "item": s})
        if len(missing) > 30:
            missing = missing[:30]

        # Simple feedback
        feedback = self.llm.feedback(jd.get("role", ""), jd.get("must_skills", []), jd.get("good_skills", []), resume.get("raw", ""))

        verdict = "Low"
        if score >= 67:
            verdict = "High"
        elif score >= 35:
            verdict = "Medium"

        return {
            "score": round(score, 2),
            "verdict": verdict,
            "missing": missing,
            "feedback": feedback,
            "debug": {
                "hard_skill": hard_skill,
                "good_skill": good_skill,
                "edu_match": edu_match,
                "tfidf": tfidf_sim,
                "bm25": bm25_score,
                "semantic": sem1,
                "llm_score": llm_score,
                "llm_rationale": llm_judgement.get("rationale"),
                "overlap_count": overlap,
                "jd_must": jd_must_n,
                "jd_good": jd_good_n,
                "resume_skills": res_sk_n,
                "projects": projects,
                "experience_years": exp_years,
                "gpa_norm": gpa_norm,
                "llm_jd": llm_jd,
                "llm_resume": llm_res,
                "weights_used": weights,
                "score_base": round(normalized_sum * 100.0, 2),
            }
        }
