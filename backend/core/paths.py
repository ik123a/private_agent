"""Separate bundled read-only resources from persistent user state."""
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESOURCE_ROOT = Path(getattr(sys, '_MEIPASS', PROJECT_ROOT))
if getattr(sys, 'frozen', False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent

# Load .env before reading PRIVATE_AGENT_* configuration without overriding explicit env vars.
try:
    from dotenv import load_dotenv

    _dotenv_file = PROJECT_ROOT / '.env'
    if _dotenv_file.is_file():
        load_dotenv(_dotenv_file, override=False)
except ImportError:
    pass

DATA_DIR = Path(os.getenv('PRIVATE_AGENT_DATA_DIR', str(PROJECT_ROOT / 'data'))).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
FRONTEND_DIR = RESOURCE_ROOT / 'frontend'
PLUGINS_DIR = RESOURCE_ROOT / 'plugins'


def workspace_root():
    return Path(os.getenv('PRIVATE_AGENT_WORKSPACE', str(PROJECT_ROOT))).resolve()
