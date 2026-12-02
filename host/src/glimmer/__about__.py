from pathlib import Path

NAME = "glimmer"
VERSION = "0.0.1"

ROOT = Path(__spec__.origin).parent
MONOREPO_ROOT = (ROOT / ".." / ".." / "..").resolve()
