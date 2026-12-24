"""Run the finished page in headless Chrome and compare it with a separate pandas calculation from the raw file."""
import html
import json
import re
import subprocess
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    dict(st="OH", inc="3", bud="20000", fld="-1", siz="0", geo="n", set="0", pri="finish", half=False),
    dict(st="TX", inc="1", bud="15000", fld="4", siz="3", geo="s", set="1", pri="cost", half=True),
    dict(st="NC", inc="5", bud="20000", fld="-1", siz="0", geo="s", set="0", pri="finish", half=False),
    dict(st="VT", inc="5", bud="40000", fld="0", siz="1", geo="a", set="3", pri="small", half=False),
    dict(st="CA", inc="0", bud="0", fld="14", siz="0", geo="a", set="0", pri="pay", half=False),
    dict(st="HI", inc="2", bud="10000", fld="22", siz="1", geo="s", set="4", pri="in", half=True),
    dict(st="GA", inc="4", bud="30000", fld="7", siz="2", geo="n", set="2", pri="in", half=False),
]
JS = """<script>window.onerror=(m)=>document.title='ERR '+m;(async()=>{const out=[];for(const c of %s){
for(const k in c)if(k!=='half')document.getElementById(k).value=c[k];document.getElementById('half').checked=c.half;
document.getElementById('say').dispatchEvent(new Event('change'));const m=document.getElementById('more');while(!m.hidden)m.click();const cm=document.getElementById('cmore');while(!cm.hidden&&!document.getElementById('closebox').hidden)cm.click();
const close=[...document.querySelectorAll('#close [data-open]')].map(e=>+e.dataset.open);const L0=document.getElementById('close').innerText;
const L=[...document.querySelectorAll('#list .cf-c')];const ids=L.map(e=>+(e.querySelector('[data-open]')||{dataset:{}}).dataset.open).filter(Boolean);
const price=ids.map(i=>CF.price(CF.C.find(c=>c.id===i)).v);let bad=0;
for(const i of ids.slice(0,60)){document.querySelector(`[data-open="${i}"]`).click();if(/NaN|undefined|null|Infinity/.test(document.getElementById('list').innerText))bad++;}
out.push({close,cbad:/NaN|undefined|null|Infinity/.test(L0),home:CF.C.filter(x=>x.st===c.st).map(x=>x.id),n:document.getElementById('n').textContent,ids,price,bad});}
document.body.innerHTML='<pre id=o>'+JSON.stringify(out)+'</pre>'})()</script></body>"""
chrome = next(p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe") if Path(p).exists())
tmp = Path(tempfile.mkdtemp())
(tmp / "t.html").write_text((ROOT / "index.html").read_text("utf-8").replace("</body>", JS % json.dumps(CASES)), "utf-8")
dom = subprocess.run([chrome, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp/'u'}", "--virtual-time-budget=60000", "--dump-dom", (tmp / "t.html").as_uri()],
                     capture_output=True, timeout=110).stdout.decode("utf-8", "replace")
got = json.loads(html.unescape(re.search(r'<pre id="o">(.*?)</pre>', dom, re.S)[1]))

d = pd.read_csv(ROOT / "data/raw/Most-Recent-Cohorts-Institution.csv", low_memory=False, na_values=["PS", "NA", "NULL"]).set_index("UNITID")
ids = [r[0] for r in json.loads((ROOT / "data/colleges.json").read_text("utf-8"))["rows"]]
d = d.loc[ids]
CIP = [[50],[26],[52],[9,10],[11],[43],[13],[14,15],[23],[3],[1],[54],[16],[27],[51],[38,39],[40],[42],[44],[45],[31],[4],[5]]
NEXT = {"OH": "IN KY MI PA WV", "GA": "AL FL NC SC TN"}
for c, g in zip(CASES, got):
    pub, k = d.CONTROL == 1, "" if c["inc"] == "0" else c["inc"]
    net = d[f"NPT4{k}_PUB"].where(pub, d[f"NPT4{k}_PRIV"]).fillna(d.NPT4_PUB.where(pub, d.NPT4_PRIV))
    away = pub & (d.STABBR != c["st"])
    net = net.round() + ((d.TUITIONFEE_OUT - d.TUITIONFEE_IN).clip(lower=0).fillna(0)).where(away, 0)
    m = pd.Series(True, d.index)
    if c["geo"] != "a": m &= d.STABBR.isin([c["st"]] + (NEXT[c["st"]].split() if c["geo"] == "n" else []))
    if c["bud"] != "0": m &= net <= int(c["bud"])
    if c["siz"] != "0": m &= {"1": d.UGDS < 3000, "2": d.UGDS.between(3000, 10000), "3": d.UGDS > 10000}[c["siz"]]
    if c["set"] != "0": m &= d.LOCALE // 10 == int(c["set"])
    if c["half"]: m &= (d.ADM_RATE.where(d.OPENADMP != 1, 1) * 100).round() >= 50
    m &= (~d.CCBASIC.between(24, 32)) if c["fld"] == "-1" else ((d[[f"PCIP{x:02d}" for x in CIP[int(c["fld"])]]].sum(axis=1) * 100).round() >= 1)
    want = set(d.index[m])
    assert set(g["ids"]) == want, (c, len(g["ids"]), len(want), list(set(g["ids"]) ^ want)[:5])
    assert int(g["n"].replace(",", "")) == len(want) and g["bad"] == 0, (g["n"], g["bad"])
    assert all(p is None and pd.isna(net[i]) or abs(p - net[i]) <= 1 for i, p in zip(g["ids"], g["price"]))
    assert set(g["home"]) <= set(g["ids"]) | set(g["close"]), "a home-state college is hidden"
    assert not set(g["ids"]) & set(g["close"]) and not g["cbad"]
    print("ok", len(want), "colleges", c)
