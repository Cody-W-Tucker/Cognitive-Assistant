"""Put the bundled persona package on sys.path before importing ``core``."""

from __future__ import annotations

import sys
from pathlib import Path

_PERSONA_ROOT = Path(__file__).resolve().parents[1] / "persona"
if str(_PERSONA_ROOT) not in sys.path:
    sys.path.insert(0, str(_PERSONA_ROOT))
