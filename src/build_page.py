"""Fill src/template.html with data/colleges.json and the site's styles -> index.html (draft) and site.html (published version)"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "site"
raw = (ROOT / "data/colleges.json").read_text("utf-8")
s = json.loads(raw)["stats"]
css = "".join((SITE / f).read_text("utf-8") for f in ("tokens.css", "style.css"))
font = re.search(r'@import url\("([^"]+)"\);', css)  # loaded after the page works, so a slow font server never holds it up
css = css.replace(font[0], "")
v = {"css": css, "font": font[1], "data": raw.replace("</", "<\\/"), "n": f"{s['n']:,}", "miss": str(s["miss"]), "hbcu": str(abs(s["hbcu"]))}
html = re.sub(r"\{\{(\w+)\}\}", lambda m: v[m[1]], (ROOT / "src/template.html").read_text("utf-8"))
(ROOT / "index.html").write_text(html, "utf-8", newline="\n")
print("wrote index.html", len(html) // 1024, "KB", s)

# Published version: the site's own header and footer, link previews, no draft banner. Styles stay inline so fonts never block it.
URL = "https://jeffreyrking.com/work/college-finder/"
title, desc = "Find a college that fits", re.search(r'name="description" content="([^"]+)"', html)[1]
story = (SITE / "work/durham-homelessness/index.html").read_text("utf-8")
head = f"""<link rel="canonical" href="{URL}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:url" content="{URL}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="https://jeffreyrking.com/img/og.png">
<meta name="twitter:card" content="summary_large_image">
<style>"""
part = lambda tag, text: re.search(rf"<{tag}\b.*?</{tag}>", text, re.S)[0]
for old, new in [('<meta name="robots" content="noindex">\n', ""), ("<style>", head), ('<div class="cf-draft">Draft for review. Not published.</div>\n', ""),
                 (part("header", html), part("header", story)), ("</main>", "</main>\n" + part("footer", story))]:
    assert html.count(old) == 1, old
    html = html.replace(old, new)
(ROOT / "site.html").write_text(html, "utf-8", newline="\n")
