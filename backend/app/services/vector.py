from typing import List, Optional
import os
import numpy as np
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma

class VectorService:
    def __init__(self, settings):
        self.settings = settings
        os.makedirs(self.settings.VECTOR_STORE_DIR, exist_ok=True)
        self._emb: Optional[OpenAIEmbeddings] = None
        self._chroma: Optional[Chroma] = None

    @property
    def emb(self) -> Optional[OpenAIEmbeddings]:
        if self._emb is None and self.settings.OPENAI_API_KEY:
            self._emb = OpenAIEmbeddings(model=self.settings.EMBEDDING_MODEL, openai_api_key=self.settings.OPENAI_API_KEY)
        return self._emb

    @property
    def chroma(self) -> Optional[Chroma]:
        if self._chroma is None and self.emb is not None:
            self._chroma = Chroma(collection_name="resume_jd", embedding_function=self.emb, persist_directory=self.settings.VECTOR_STORE_DIR)
        return self._chroma

    def embed(self, texts: List[str]) -> List[List[float]]:
        if self.emb is None:
            # Fallback: zero vectors
            return [[0.0] * 10 for _ in texts]
        return self.emb.embed_documents(texts)

    def similarity(self, a: str, b: str) -> float:
        vecs = self.embed([a or "", b or ""]) 
        v1, v2 = np.array(vecs[0], dtype=float), np.array(vecs[1], dtype=float)
        denom = (np.linalg.norm(v1) * np.linalg.norm(v2)) or 1e-9
        return float(np.dot(v1, v2) / denom)

    def add_texts(self, texts: List[str], metadatas: List[dict] | None = None):
        if self.chroma is not None:
            self.chroma.add_texts(texts, metadatas=metadatas or [])
            self.chroma.persist()

    def search(self, query: str, k: int = 5):
        if self.chroma is None:
            return []
        return self.chroma.similarity_search(query, k=k)
