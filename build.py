"""Build with the current interpreter; install requirements-dev.txt separately."""
import os
from pathlib import Path
import subprocess
import sys


PROJECT_ROOT = Path(__file__).resolve().parent
EXCLUDED_DIRS = {".git", ".venv", "node_modules", "__pycache__", "data", "logs"}


def resource_files(root=PROJECT_ROOT):
    """Preserve frontend/plugins paths without bundling local state or secrets."""
    root = Path(root).resolve()
    result = []
    for asset in ("frontend", "plugins"):
        base = root / asset
        if base.is_symlink() or not base.is_dir():
            continue
        for directory, dirs, files in os.walk(base, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS
                             and not d.startswith(".")
                             and not (Path(directory) / d).is_symlink())
            for name in sorted(files):
                path = Path(directory) / name
                if (path.is_symlink() or name.startswith(".")
                        or path.suffix.lower() in {".pyc", ".pyo", ".pem", ".key"}):
                    continue
                result.append((str(path), path.parent.relative_to(root).as_posix()))
    return result


def build_executable():
    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
         str(PROJECT_ROOT / "PrivateAgent.spec")],
        cwd=PROJECT_ROOT, check=True,
    )


if __name__ == "__main__":
    build_executable()
