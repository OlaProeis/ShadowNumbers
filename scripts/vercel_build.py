"""Build the Vite studio into ``public/`` for a Vercel deploy.

Vercel serves ``public/`` from the CDN and the FastAPI app reads the same
files when a request reaches the function. ``web/dist`` stays the local
``npm run build`` output.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
PUBLIC = ROOT / "public"


def _npm(*args: str) -> None:
    subprocess.run(
        ["npm", *args],
        cwd=WEB,
        check=True,
        shell=os.name == "nt",
    )


def publish_public() -> None:
    dist = WEB / "dist"
    index = dist / "index.html"
    if not index.is_file():
        raise SystemExit(f"Vite build did not write {index}")
    if PUBLIC.exists():
        shutil.rmtree(PUBLIC)
    shutil.copytree(dist, PUBLIC)


def main() -> None:
    if os.environ.get("VERCEL") == "1" or not (WEB / "node_modules").is_dir():
        _npm("ci")
    _npm("run", "build")
    publish_public()


if __name__ == "__main__":
    main()
