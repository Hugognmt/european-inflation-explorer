"""Make the project root importable so ``inflation`` / ``charts`` resolve
regardless of the current working directory."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
