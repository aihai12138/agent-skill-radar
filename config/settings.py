"""运行配置：路径、GitHub API 参数、采集上限。"""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "skills.db"
CATALOG_PATH = DATA_DIR / "catalog.json"
SNAPSHOT_DIR = DATA_DIR / "snapshots"
SKILL_CATALOG_PATH = ROOT / "skill-package" / "data" / "catalog.json"
CATALOG_MD_PATH = ROOT / "CATALOG.md"
RESULTS_DIR = ROOT / "experiments" / "results"

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()
GITHUB_API_BASE = os.getenv("GITHUB_API_BASE", "https://api.github.com").rstrip("/")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "20"))
MAX_REPOS = int(os.getenv("MAX_REPOS", "50"))
MAX_SKILLS_PER_REPO = int(os.getenv("MAX_SKILLS_PER_REPO", "50"))
USER_AGENT = os.getenv("USER_AGENT", "agent-skill-radar/0.1")

DISCOVERY_PATH = ROOT / "config" / "discovery.yaml"
CATEGORIES_PATH = ROOT / "config" / "categories.yaml"
RISK_PATTERNS_PATH = ROOT / "config" / "risk_patterns.yaml"

for directory in (DATA_DIR, SNAPSHOT_DIR, SKILL_CATALOG_PATH.parent, RESULTS_DIR):
    directory.mkdir(parents=True, exist_ok=True)
