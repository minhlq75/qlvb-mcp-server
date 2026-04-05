"""Configuration loader for QLVB MCP Server."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Project root = parent of qlvb-mcp-server/
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load .env from project root
load_dotenv(PROJECT_ROOT / ".env")

# QLVB Credentials
QLVB_USERNAME = os.getenv("QLVB_USERNAME", "")
QLVB_PASSWORD = os.getenv("QLVB_PASSWORD", "")

# QLVB System URLs
BASE_URL = "https://quanlyvanban.hanoi.gov.vn"
URL_MAIN = f"{BASE_URL}/qlvbdh/main?lang=vi"
URL_DWR_DATA = f"{BASE_URL}/qlvbdh/dwr/exec/DataRemoting.getDoc.dwr"
URL_DWR_NEO = f"{BASE_URL}/qlvbdh/dwr/exec/NEORemoting.getRSet.dwr"
URL_DWR_NEO_DOC = f"{BASE_URL}/qlvbdh/dwr/exec/NEORemoting.getDoc.dwr"
URL_CAPTCHA = f"{BASE_URL}/qlvbdh/public/captcha.jsp?type=create"
URL_DOWNLOAD = f"{BASE_URL}/qlvbdh/smartoffice/jbm/download.jsp"

# Agent/Unit IDs
AGENT_ID = "9643"
UNIT_EMP_ID = "U122"

# CLIProxy for OCR fallback
CLIPROXY_BASE_URL = os.getenv("CLIPROXY_BASE_URL", "http://localhost:8317")
CLIPROXY_MODEL = os.getenv("CLIPROXY_MODEL", "gpt-4o")

# Cache DB
CACHE_DB_PATH = str(PROJECT_ROOT / "qlvb_cache.db")

# Config files
SKIP_PHRASES_FILE = str(PROJECT_ROOT / "skip_phrases.txt")
HAN_KEYWORDS_FILE = str(PROJECT_ROOT / "han_keywords.txt")
SKH_CORRECTIONS_FILE = str(PROJECT_ROOT / "skh_corrections.txt")
FIXED_MAPPINGS_FILE = str(PROJECT_ROOT / "fixed_mappings.txt")
CAPTCHA_SOLVER_PATH = str(PROJECT_ROOT / "captcha_solver" / "main.py")

TRANG_THAI_MAP = {"1": "Đã xử lý", "0": "Chưa xử lý", "2": "Đang xử lý"}


def load_text_lines(filepath: str) -> list[str]:
    """Load non-empty, non-comment lines from a text file."""
    lines = []
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    lines.append(line)
    return lines


def load_skip_phrases() -> list[str]:
    return load_text_lines(SKIP_PHRASES_FILE)


def load_han_keywords() -> list[str]:
    return [kw.lower() for kw in load_text_lines(HAN_KEYWORDS_FILE)]


def load_skh_corrections() -> dict[str, str]:
    """Load SKH corrections: SAI → ĐÚNG."""
    corrections = {}
    for line in load_text_lines(SKH_CORRECTIONS_FILE):
        if "→" in line:
            parts = line.split("→", 1)
        elif "->" in line:
            parts = line.split("->", 1)
        else:
            continue
        if len(parts) == 2:
            corrections[parts[0].strip()] = parts[1].strip()
    return corrections


def load_fixed_mappings() -> dict[str, str]:
    """Load fixed mappings: VB_đi_SKH → VB_đến_SKH."""
    mappings = {}
    for line in load_text_lines(FIXED_MAPPINGS_FILE):
        if "→" in line:
            parts = line.split("→", 1)
        elif "->" in line:
            parts = line.split("->", 1)
        else:
            continue
        if len(parts) == 2:
            mappings[parts[0].strip()] = parts[1].strip()
    return mappings
