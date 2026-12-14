"""Vercel entrypoint for the existing FastAPI app.

Local development still starts ``uvicorn shadow_math.api:app`` from the
repository root. This module only puts ``backend/`` on the import path so
Vercel can load ``shadow_math`` without an editable install.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "backend"))

from shadow_math.api import app

__all__ = ["app"]
