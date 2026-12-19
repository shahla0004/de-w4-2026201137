"""Bütün parametrlər bir yerdə. Müdafiədə retry/timeout dəyişmək üçün env və ya CLI istifadə edin."""
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDENT_ID = os.getenv("STUDENT_ID", "2026201137")       # M2026201137 (API üçün rəqəmsal hissə)
STUDENT_NAME = os.getenv("STUDENT_NAME", "Həsənova Şəhla")

# 127.0.0.1 (localhost əvəzinə): Windows-da requests əvvəl ::1-i yoxlayır və hər sorğuya ~2 san itirir
BASE_URL = os.getenv("API_URL", "http://127.0.0.1:8000/v1/readings")
PER_PAGE = int(os.getenv("PER_PAGE", "20"))
TIMEOUT = float(os.getenv("TIMEOUT", "5"))            # saniyə (connect+read)
MAX_ATTEMPTS = int(os.getenv("MAX_ATTEMPTS", "8"))    # bir səhifə üçün maksimum cəhd
BASE_DELAY = float(os.getenv("BASE_DELAY", "1"))      # backoff başlanğıcı (san)
MAX_DELAY = float(os.getenv("MAX_DELAY", "20"))       # backoff tavanı (san)
PM25_LIMIT = 35.0

DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data"))
BRONZE = DATA_DIR / "bronze"
SILVER = DATA_DIR / "silver"
GOLD = DATA_DIR / "gold"
DB_PATH = DATA_DIR / "warehouse.duckdb"
LOG_FILE = ROOT / "logs" / "pipeline.log"


def _find_duckdb() -> str:
    """DuckDB CLI (duckdb.exe) yolunu tapır: DUCKDB_EXE env və ya PATH və ya standart quraşdırma yeri."""
    exe = os.getenv("DUCKDB_EXE")
    if exe and Path(exe).exists():
        return exe
    found = shutil.which("duckdb")
    if found:
        return found
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "duckdb" / "duckdb.exe",
        Path("C:/duckdb/duckdb.exe"),
        ROOT / "tools" / "duckdb.exe",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    raise FileNotFoundError(
        "duckdb.exe tapılmadı. DUCKDB_EXE env dəyişəni ilə yolunu göstərin və ya "
        "https://github.com/duckdb/duckdb/releases ünvanından yükləyin."
    )


DUCKDB_BIN = _find_duckdb()
