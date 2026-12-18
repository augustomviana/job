"""Configuração central: caminhos e variáveis do .env (lidas na hora do uso)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT_DIR / ".env"
DATA_DIR = ROOT_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "jobs.db"
CALIBRATION_FILE = DATA_DIR / "calibration.json"

DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_MODEL = "gemini-3.5-flash-lite"


def _reload_env() -> None:
    # override=True: se você editar o .env com o backend rodando, a próxima chamada já usa o valor novo.
    load_dotenv(ENV_FILE, override=True)


def gemini_api_key() -> str:
    _reload_env()
    return os.getenv("GEMINI_API_KEY", "").strip()


def gemini_model() -> str:
    _reload_env()
    return os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL


def llm_concurrency() -> int:
    _reload_env()
    try:
        return max(1, int(os.getenv("LLM_CONCURRENCY", "3")))
    except ValueError:
        return 3
