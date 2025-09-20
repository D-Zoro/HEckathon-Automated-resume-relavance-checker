from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import routes
from .api import crud
from .api import weights

app = FastAPI(title="Automated Resume Relevance Check API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router)
app.include_router(crud.router)
app.include_router(weights.router)

@app.get("/health")
def health():
    return {"status": "ok"}
