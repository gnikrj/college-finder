"""Fill src/template.html with data/colleges.json and the site's styles -> index.html"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "site"
raw = (ROOT / "data/colleges.json").read_text("utf-8")
s = json.loads(raw)["stats"]
css = "".join((SITE / f).read_text("utf-8") for f in ("tokens.css", "style.css"))
v = {"css": css, "data": raw.replace("</", "<\\/"), "n": f"{s['n']:,}", "miss": str(s["miss"]), "hbcu": str(abs(s["hbcu"]))}
html = re.sub(r"\{\{(\w+)\}\}", lambda m: v[m[1]], (ROOT / "src/template.html").read_text("utf-8"))
(ROOT / "index.html").write_text(html, "utf-8", newline="\n")
print("wrote index.html", len(html) // 1024, "KB", s)
