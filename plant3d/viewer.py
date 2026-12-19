"""viewer.py – assembles ONE self-contained HTML page (three.js + OrbitControls + scene + app code)."""
import json
from pathlib import Path

STATIC = Path(__file__).parent / "static"


def build_html(scene: dict, init: dict | None = None) -> str:
    html = (STATIC / "viewer_template.html").read_text(encoding="utf-8")
    parts = {
        "/*THREE*/": (STATIC / "three.min.js").read_text(encoding="utf-8"),
        "/*ORBIT*/": (STATIC / "OrbitControls.js").read_text(encoding="utf-8"),
        "/*APP*/": (STATIC / "plant_viewer.js").read_text(encoding="utf-8"),
    }
    # JSON must not be able to close the <script> tag
    data = json.dumps(scene, ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("/*DATA*/null", data).replace("/*INIT*/null", json.dumps(init or {}))
    for k, v in parts.items():
        html = html.replace(k, v)
    return html
