"""Interface do LLM. Para trocar de provedor, reimplemente estas funções em outro módulo e troque o import."""
from .gemini import (  # noqa: F401
    ExtractionError,
    LLMError,
    MissingKeyError,
    extract_profile,
    extract_requirements,
    pdf_to_text,
)
