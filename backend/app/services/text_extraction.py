import io
from typing import Optional

import docx2txt

# Try multiple PDF libs
_pdf_backends = []
try:
    import fitz  # PyMuPDF
    _pdf_backends.append("pymupdf")
except Exception:
    pass

try:
    import pdfplumber  # type: ignore
    _pdf_backends.append("pdfplumber")
except Exception:
    pass


def extract_text_from_pdf(data: bytes) -> str:
    for backend in _pdf_backends:
        try:
            if backend == "pymupdf":
                import fitz  # type: ignore

                text = []
                with fitz.open(stream=data, filetype="pdf") as doc:
                    for page in doc:
                        text.append(page.get_text("text"))
                return "\n".join(text)
            if backend == "pdfplumber":
                import pdfplumber  # type: ignore

                text = []
                with pdfplumber.open(io.BytesIO(data)) as pdf:
                    for page in pdf.pages:
                        try:
                            text.append(page.extract_text() or "")
                        except Exception:
                            continue
                return "\n".join(text)
        except Exception:
            continue
    # Fallback
    return ""


def extract_text_from_docx(data: bytes) -> str:
    # docx2txt works with file paths, so write to temp in-memory-like
    try:
        # Simple fallback using python-docx is heavier, so prefer docx2txt via temp file
        import tempfile

        with tempfile.NamedTemporaryFile(suffix=".docx", delete=True) as tmp:
            tmp.write(data)
            tmp.flush()
            return docx2txt.process(tmp.name) or ""
    except Exception:
        return ""


def extract_text_from_file(data: bytes, filename: str) -> str:
    name = (filename or "").lower()
    if name.endswith(".pdf"):
        return extract_text_from_pdf(data)
    if name.endswith(".docx"):
        return extract_text_from_docx(data)
    # Plain text fallback
    try:
        return data.decode("utf-8", errors="ignore")
    except Exception:
        return ""
