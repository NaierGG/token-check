"""One self-contained page with the demo set baked in — it works with no server and no key."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "web" / "index.html"
PLACEHOLDER = "/*__DATA__*/null"


def render(snapshot: dict) -> str:
    template = TEMPLATE.read_text(encoding="utf-8")
    blob = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return template.replace(PLACEHOLDER, blob)


def write(snapshot: dict, path=None) -> Path:
    target = Path(path) if path else ROOT / "docs" / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(snapshot), encoding="utf-8")
    return target
