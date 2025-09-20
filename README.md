# Automated Resume Relevance Check System

Production-ready MVP with FastAPI backend, Streamlit frontend, LangChain/LangGraph pipeline, Chroma vector store, and Docker Compose.

## Features
- Upload JD and Resume (PDF/DOCX/TXT)
- Parse text, extract sections
- Hybrid scoring: keyword overlap + embedding semantic similarity
- LLM feedback (OpenAI) with actionable suggestions
- Verdict and missing elements
- Store Jobs/Resumes/Evaluations in SQLite (easy switch to Postgres)
- Search/filter evaluations
- Streamlit dashboard

## Tech Stack
- Backend: FastAPI, SQLModel/SQLAlchemy, LangChain, Chroma, OpenAI
- NLP: PyMuPDF, pdfplumber, docx2txt, spaCy
- Frontend: Streamlit
- Vector store: ChromaDB (persisted)
- Docker: separate containers + compose

## Quickstart (Docker)
1. Create `.env` from example and set `OPENAI_API_KEY`.
2. Run:
```bash
cp .env.example .env
# set OPENAI_API_KEY in .env
docker compose up -d --build
```
3. Open:
- Backend API: http://localhost:8000/docs
- Frontend: http://localhost:8501

## Local Dev
Backend:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
export OPENAI_API_KEY=...  # or set in env
uvicorn app.main:app --reload
```
Frontend:
```bash
cd frontend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export API_URL=http://localhost:8000
streamlit run streamlit_app/app.py
```

Windows notes:
- If spaCy model isn't found, run: `python -m spacy download en_core_web_sm`.
- If NLTK stopwords missing, first run the app once; it will auto-download.

## Notes on Models
- Default embedding: `text-embedding-3-small`
- Default chat model: `gpt-4o-mini`
- You can change via env vars or docker-compose.

## Next Steps
- Replace basic parsing with spaCy pipelines for entities
- Add LangGraph for step orchestration and LangSmith for tracing
- Switch DB to Postgres in compose for multi-user scale
- Add auth and RBAC for placement team roles
- Enhance scoring formula and weight tuning; add BM25/TF-IDF
- Batch evaluation and async queues (Celery/RQ)

## Postgres (optional)
Switch `DATABASE_URL` to something like `postgresql+psycopg2://user:pass@db:5432/resume` and add a `db` service in `docker-compose.yml`.
