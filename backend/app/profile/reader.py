"""Lê o texto do currículo: PDF (pypdf; se vier vazio, o Gemini transcreve o PDF), DOCX, MD e TXT."""
import io

from docx import Document
from pypdf import PdfReader

from .. import llm

ALLOWED = {".pdf", ".docx", ".md", ".txt"}
MIN_PDF_CHARS = 200


def _decode(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _docx_text(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    return "\n".join(p for p in parts if p.strip())


async def read_resume(filename: str, data: bytes) -> tuple[str, str]:
    """Retorna (texto, método)."""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED:
        raise ValueError(f"Formato não suportado: {ext or 'sem extensão'}. Use PDF, DOCX, MD ou TXT.")
    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        except Exception:
            text = ""
        if len(text) >= MIN_PDF_CHARS:
            return text, "pypdf"
        # PDF sem camada de texto (escaneado/imagem): fallback no Gemini
        text = await llm.pdf_to_text(data)
        if not text:
            raise ValueError("Não foi possível extrair texto do PDF.")
        return text, "gemini_pdf"
    if ext == ".docx":
        return _docx_text(data), "docx"
    return _decode(data), "texto"
