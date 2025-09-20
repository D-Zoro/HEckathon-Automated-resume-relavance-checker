import re
from typing import Dict, List

SECTION_HEADERS = [
    r"skills", r"technical skills", r"experience", r"work experience",
    r"education", r"projects", r"certifications", r"summary", r"objective",
    r"requirements", r"responsibilities", r"qualifications", r"preferred",
]

# Split on commas, semicolons, pipes, bullets, or newlines; avoid splitting on hyphens (for scikit-learn)
SKILL_SPLIT = re.compile(r"[\,;\n\u2022\u2023\u25E6\u2043\u2219\|]+\s*")

# Curated skill vocabulary for robust extraction
SKILL_VOCAB = {
    # Python & data stack
    "python","numpy","pandas","matplotlib","seaborn","scipy","statsmodels",
    "jupyter","notebook","ipython","numba","cython",
    # ML/DL
    "scikit-learn","sklearn","pytorch","tensorflow","keras","xgboost","lightgbm","catboost",
    "nlp","spacy","nltk","transformers","huggingface","langchain","langgraph","langsmith",
    # backend/web
    "fastapi","flask","django","streamlit","gradio",
    # databases
    "sql","mysql","postgresql","sqlite","mongodb","redis","elasticsearch",
    # devops/cloud
    "docker","kubernetes","aws","gcp","azure","git","github","gitlab","ci/cd","airflow","dbt",
    # big data
    "spark","hadoop","hive","presto","trino","kafka","pyspark","databricks",
    # visualization / bi
    "tableau","power bi","looker","metabase",
    # languages commonly listed
    "java","c++","c#","scala","c",
}

VOCAB_PATTERNS = [
    (re.compile(r"\bscikit\s*[-]?\s*learn\b"), "scikit-learn"),
    (re.compile(r"\bsklearn\b"), "scikit-learn"),
    (re.compile(r"\bpower\s*bi\b"), "power bi"),
]

def extract_vocab_skills(text: str) -> List[str]:
    low = (text or "").lower()
    hits = set()
    for pat, norm in VOCAB_PATTERNS:
        if pat.search(low):
            hits.add(norm)
    # Simple token/phrase scan
    for term in SKILL_VOCAB:
        # escape spaces in term for regex word boundary handling
        if " " in term:
            if re.search(rf"\b{re.escape(term)}\b", low):
                hits.add(term)
        else:
            if re.search(rf"\b{re.escape(term)}\b", low):
                hits.add(term)
    return sorted(hits)

CONNECTOR_PREFIX = re.compile(r"^(and|or|with|in|of|on|to|for|the|a|an)\s+", re.IGNORECASE)
PHRASE_PREFIX = re.compile(r"^(knowledge of|experience with|proficiency in|familiarity with|strong|excellent|exceptional|hands[- ]on)\s+", re.IGNORECASE)
NOISE_SUBSTRINGS = [
    "per month","₹","rs","stipend","schedule:","job types:","monday","friday","day shift",
    "eligibility","graduates","pass-out","internship","fresher","permanent","full-time","part-time",
    "salary","benefits","notice period","immediate joiner","experience:" ,"job responsibilities:","skills:",
]

KEY_TERMS = {
    "python","sql","spark","pyspark","kafka","databricks","airflow","dbt","etl","elt",
    "numpy","pandas","matplotlib","scikit-learn","sklearn","tensorflow","pytorch","ml","machine learning",
    "docker","kubernetes","git","github","ci/cd","hadoop","hive","scala","java","c++","c#","scala",
}

def clean_skill_token(tok: str) -> str:
    t = (tok or "").strip()
    # strip bullets and trailing punctuation
    t = t.strip("-•●·•:;,. ")
    # remove heading-like prefixes
    t = CONNECTOR_PREFIX.sub("", t)
    t = PHRASE_PREFIX.sub("", t)
    # normalize whitespace
    t = re.sub(r"\s+", " ", t)
    # common aliases
    tl = t.lower()
    if tl in {"sklearn", "scikit learn"}:
        t = "scikit-learn"
    if tl == "pyplot":
        t = "matplotlib"
    if tl == "powerbi":
        t = "power bi"
    # normalize c++/c#
    if tl in {"c++","c#","java","scala","c"}:
        t = t.lower()
    return t

def is_noise(tok: str) -> bool:
    tl = (tok or "").lower()
    if not tl:
        return True
    if any(s in tl for s in NOISE_SUBSTRINGS):
        return True
    # reject long phrases
    if len(tl.split()) > 5:
        return True
    # reject items dominated by digits/symbols
    if re.search(r"[₹$€]|\d{2,}", tl):
        return True
    # headings like 'qualification:' 'responsibilities:' etc.
    if tl.endswith(":"):
        return True
    return False

def is_skillish(tok: str) -> bool:
    tl = (tok or "").lower()
    if tl in SKILL_VOCAB or tl in KEY_TERMS:
        return True
    if re.search(r"\b(sql|spark|kafka|pyspark|airflow|dbt|docker|kubernetes|pandas|numpy)\b", tl):
        return True
    return False


def normalize_text(text: str) -> str:
    text = text or ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_resume(text: str) -> Dict:
    text = text or ""
    low = text.lower()

    # crude skill extraction by section or keywords as MVP
    skills: List[str] = []
    m = re.search(r"skills[:\s\-]+(.{0,1500})", low, flags=re.DOTALL)
    if m:
        chunk = m.group(1)
        raw = [s.strip() for s in SKILL_SPLIT.split(chunk) if len(s.strip()) > 1]
        cleaned = [clean_skill_token(s) for s in raw]
        filtered = [s for s in cleaned if not is_noise(s) and is_skillish(s)]
        skills = filtered[:100]

    # augment with vocab-based scan across whole resume
    skills = list(dict.fromkeys(skills + extract_vocab_skills(text)))

    # Education
    edu = []
    for kw in ["b.tech", "btech", "b.e", "be ", "bsc", "m.tech", "mtech", "ms", "mca", "bca", "bachelor", "master", "phd"]:
        if kw in low:
            edu.append(kw)
    edu = list(dict.fromkeys(edu))

    # Projects
    proj = []
    if "project" in low:
        proj.append("project")

    return {
        "raw": text,
        "skills": skills,
        "education": edu,
        "projects": proj,
    }


def parse_jd(text: str, role_hint: str | None) -> Dict:
    t = text or ""
    low = t.lower()
    role = role_hint or (re.search(r"title[:\-\s]+(.+)", low) or re.search(r"role[:\-\s]+(.+)", low) or re.search(r"position[:\-\s]+(.+)", low))
    if not isinstance(role, str) and role:
        role = role.group(1)[:80]

    must_skills: List[str] = []
    m = re.search(r"(must[-\s]*have|requirements|required skills|responsibilities)[:\s\-]+(.{0,2000})", low, flags=re.DOTALL)
    if m:
        chunk = m.group(2)
        raw = [s.strip() for s in SKILL_SPLIT.split(chunk) if len(s.strip()) > 1]
        cleaned = [clean_skill_token(s) for s in raw]
        filtered = [s for s in cleaned if not is_noise(s) and is_skillish(s)]
        must_skills = filtered[:150]

    good_skills: List[str] = []
    m2 = re.search(r"(good[-\s]*to[-\s]*have|preferred|nice to have)[:\s\-]+(.{0,1500})", low, flags=re.DOTALL)
    if m2:
        chunk = m2.group(2)
        raw = [s.strip() for s in SKILL_SPLIT.split(chunk) if len(s.strip()) > 1]
        cleaned = [clean_skill_token(s) for s in raw]
        filtered = [s for s in cleaned if not is_noise(s) and is_skillish(s)]
        good_skills = filtered[:120]

    quals: List[str] = []
    for kw in ["b.tech", "btech", "b.e", "b.e.", "bsc", "m.tech", "mtech", "ms", "mca", "bca", "phd", "degree", "bachelor", "master"]:
        if kw in low:
            quals.append(kw)
    quals = list(dict.fromkeys(quals))

    # If must_skills empty, backfill from vocabulary across whole JD
    if not must_skills:
        must_skills = extract_vocab_skills(t)

    return {
        "raw": t,
        "role": (role or "").strip(),
        "must_skills": must_skills,
        "good_skills": good_skills,
        "qualifications": quals,
    }
