import os
from dotenv import load_dotenv
from functools import lru_cache

load_dotenv()  # load .env from project root when running locally

class Settings:
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./data.db")
    VECTOR_STORE_DIR: str = os.getenv("VECTOR_STORE_DIR", "./vectorstore")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")
    LANGCHAIN_TRACING_V2: str = os.getenv("LANGCHAIN_TRACING_V2", "false")
    LANGCHAIN_PROJECT: str = os.getenv("LANGCHAIN_PROJECT", "resume-relevance")
    LANGCHAIN_API_KEY: str = os.getenv("LANGCHAIN_API_KEY", "")

@lru_cache()
def get_settings() -> Settings:
    return Settings()
