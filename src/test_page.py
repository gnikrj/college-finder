"""Run the finished page in headless Chrome and compare it with a separate pandas calculation from the raw file."""
import html
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    dict(kind="4", near="", st="OH", bud="20000", fld="-1", siz="0", geo="n", set="0", pri="finish", half=False),
    dict(kind="4", near="", st="TX", bud="15000", fld="4", siz="3", geo="s", set="1", pri="cost", half=True),
    dict(kind="4", near="", st="NC", bud="20000", fld="-1", siz="0", geo="s", set="0", pri="finish", half=False),
    dict(kind="4", near="", st="VT", bud="40000", fld="0", siz="1", geo="a", set="3", pri="small", half=False),
    dict(kind="4", near="", st="CA", bud="0", fld="14", siz="0", geo="a", set="0", pri="pay", half=False),
    dict(kind="4", near="", st="HI", bud="10000", fld="22", siz="1", geo="s", set="4", pri="in", half=True),
    dict(kind="4", near="", st="GA", bud="30000", fld="7", siz="2", geo="n", set="2", pri="in", half=False),
    dict(kind="4", near="Durham", st="NC", bud="0", fld="-1", siz="0", geo="150", set="0", pri="near", half=False),
    dict(kind="4", near="Durham", st="NC", bud="30000", fld="4", siz="0", geo="a", set="0", pri="near", half=False),
    dict(kind="2", near="Durham", st="NC", bud="10000", fld="-1", siz="3", geo="a", set="2", pri="near", half=True),
    dict(kind="2", near="", st="TX", bud="0", fld="25", siz="0", geo="a", set="0", pri="finish", half=False),
]
JS = """<script>window.onerror=(m)=>document.title='ERR '+m;(async()=>{const out=[];for(const c of %s){
for(const k in c)if(k!=='half')document.getElementById(k).value=c[k];document.getElementById('half').checked=c.half;
document.getElementById('say').dispatchEvent(new Event('change'));for(let z=0;z<2;z++){for(const k in c)if(k!=='half')document.getElementById(k).value=c[k];document.getElementById('say').dispatchEvent(new Event('change'));}document.getElementById('say').dispatchEvent(new Event('change'));const m=document.getElementById('more');while(!m.hidden)m.click();const cm=document.getElementById('cmore');while(!cm.hidden&&!document.getElementById('closebox').hidden)cm.click();
const close=[...document.querySelectorAll('#close [data-open]')].map(e=>+e.dataset.open);const L0=document.getElementById('close').innerText;
const L=[...document.querySelectorAll('#list .cf-c')];const ids=L.map(e=>+(e.querySelector('[data-open]')||{dataset:{}}).dataset.open).filter(Boolean);
const price=ids.map(i=>CF.price(CF.C.find(c=>c.id===i)).v);let bad=0;
for(const i of ids.slice(0,60)){document.querySelector(`[data-open="${i}"]`).click();if(/NaN|undefined|null|Infinity/.test(document.getElementById('list').innerText))bad++;}
out.push({close,cbad:/NaN|undefined|null|Infinity/.test(L0),home:CF.C.filter(x=>x.st===c.st&&x.cc===(c.kind==='2'?1:0)).map(x=>x.id),n:document.getElementById('n').textContent,ids,price,bad});}
const $=i=>document.getElementById(i),ev=()=>$('say').dispatchEvent(new Event('change')),P=(a,n)=>[...document.querySelectorAll('#prof [data-p='+a+']')].find(b=>!n||b.dataset.name===n);
const set=o=>{for(let z=0;z<3;z++){for(const k in o)$(k).value=o[k];ev();}},lists=()=>[...document.querySelectorAll('#saved [data-save]')].map(b=>+b.dataset.save);lists().forEach(i=>document.querySelector('#saved [data-save="'+i+'"]').click());
set({kind:'2',st:'NC',near:'Durham',pri:'near',fld:'-1'});document.querySelector('#list [data-save]').click();const A=lists(),nA=$('n').textContent;$('pname').value='<b>Sam';P('save').click();
set({kind:'4',st:'TX',near:'Austin',geo:'300',siz:'3'});document.querySelector('#list [data-save]').click();const B=lists();$('pname').value='Two';P('save').click();const inj=document.querySelectorAll('#prof b').length;
P('open','<b>Sam').click();const back=[JSON.stringify(lists())===JSON.stringify(A),$('n').textContent===nA,$('kind').value==='2',$('near').value==='Durham',$('pri').value==='near',B.length===2,inj===0];
P('drop').click();const left=Object.keys(JSON.parse(localStorage.getItem('college-finder-profiles')));P('open','Two').click();back.push(left.join()==='Two',lists().length===2,$('st').value==='TX',$('near').value==='Austin',$('geo').value==='300');P('drop').click();back.push(localStorage.getItem('college-finder-profiles')===null);
lists().forEach(i=>document.querySelector('#saved [data-save="'+i+'"]').click());set({kind:'4',st:'NC',near:'',geo:'s',siz:'0',pri:'finish'});
const body=()=>decodeURIComponent($('mail').href.split('&body=')[1]),names=()=>[...document.querySelectorAll('#saved thead th')].slice(1).map(e=>e.firstChild.textContent),mails=[];let k=0;
while($('more')&&!$('more').hidden)$('more').click();for(const n of [2,6,14,45]){while(k<n)document.querySelectorAll('#list [data-save]')[k++].click();const b=body(),N=names(),miss=N.filter(x=>!b.includes('\\n'+x+',')).length,more=+((/and ([0-9]+) more/.exec(b)||[0,0])[1]);
mails.push([n,$('mail').href.length,miss]);back.push(N.length===n,$('mail').href.length<=1800,miss===more,!/undefined|null|NaN/.test(b),$('mail').href.startsWith('mailto:?subject='));}
set({kind:'4',st:'NC',near:'',geo:'s',siz:'0',bud:'0',pri:'finish'});while(!$('more').hidden)$('more').click();const row=i=>[...document.querySelector('#list [data-open="'+i+'"]').closest('li').querySelectorAll('.cf-f')].map(e=>e.querySelector('b').textContent+' '+e.querySelector('.lab').textContent),duke=row(198419),cols=[...document.querySelectorAll('#list .cf-cols span')].map(e=>e.textContent).filter(Boolean);const live=CF.C.map(c=>[c.id,c.live,CF.full(c),CF.price(c).extra]),apps=CF.C.map(c=>[c.id,c.apps]),shown=document.querySelector('#list [data-open="198419"]').closest('li').querySelector('.cf-f:nth-child(5)').textContent;document.querySelector('#list [data-open="198419"]').click();const bill=[...document.querySelectorAll('#list .cf-cost td')].map(e=>e.textContent);const aid=CF.C.map(c=>[c.id,c.aid,c.back,c.ontime]);document.body.innerHTML='<pre id=o>'+JSON.stringify({out,back,aid,mails,duke,cols,live,bill,apps,shown}).replace(/</g,'')+'</pre>'})()</script></body>"""
chrome = next(p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe") if Path(p).exists())
tmp = Path(tempfile.mkdtemp())
(tmp / "t.html").write_text((ROOT / "index.html").read_text("utf-8").replace("</body>", JS % json.dumps(CASES)), "utf-8")
dom = subprocess.run([chrome, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp/'u'}", "--virtual-time-budget=60000", "--dump-dom", (tmp / "t.html").as_uri()],
                     capture_output=True, timeout=110).stdout.decode("utf-8", "replace")
res = json.loads(html.unescape(re.search(r'<pre id="o">(.*?)</pre>', dom, re.S)[1]))
got = res["out"]
assert all(res["back"]), ("profiles or email", res["back"], res["mails"])
print("ok profiles save, reopen and delete; email drafts [colleges, length, names cut]:", res["mails"])

assert res["duke"] == ["$72,800 Tuition and fees", "56% Got financial aid", "96% Graduated", "6% Admitted"], res["duke"]
assert [x.split(" ", 1)[1] for x in res["duke"]] == res["cols"], res["cols"]
print("ok Duke reads", res["duke"])

d = pd.read_csv(ROOT / "data/raw/Most-Recent-Cohorts-Institution.csv", low_memory=False, na_values=["PS", "NA", "NULL"]).set_index("UNITID")
raw = d
J = json.loads((ROOT / "data/colleges.json").read_text("utf-8"))
kind = {r[J["cols"].index("id")]: r[J["cols"].index("cc")] for r in J["rows"]}
d = d.loc[list(kind)]
nc = raw[(raw.STABBR == "NC") & (raw.CONTROL == 1) & (raw.ICLEVEL == 2) & (raw.UGDS >= 100) & (raw.CURROPER == 1)]
assert len(nc) == 58 and all(kind.get(i) == 1 for i in nc.index), "an NC community college is missing"
out = {n for v in J["left"].values() for n, *_ in v}
ba = raw[(raw.HIGHDEG >= 3) & raw.PREDDEG.isin([1, 2, 3]) & raw.UGDS.notna() & (raw.ST_FIPS <= 56)]
assert all(i in kind or n in out for i, n in ba.INSTNM.items()), "a bachelor's college is neither shown nor named"
print("ok every bachelor's college is shown or named; NC:", sum(ba.STABBR == "NC"), "=", sum(i in kind for i in ba.index[ba.STABBR == "NC"]), "+", len(J["left"]["NC"]))
CIP = [[50],[26],[52],[9,10],[11],[43],[13],[14,15],[23],[3],[1],[54],[16],[27],[51],[38,39],[40],[42],[44],[45],[31],[4],[5],[24],[30],[46,47,48],[12]]
NEXT = {"OH": "IN KY MI PA WV", "GA": "AL FL NC SC TN"}
full = d
sfa = pd.read_csv(ROOT / "data/raw/sfa2223_final.csv", low_memory=False, index_col=0)
sfa.columns = [k.strip() for k in sfa.columns]
same = lambda a, b: (a is None and pd.isna(b)) or (a is not None and abs(a - float(b)) <= 0.51)
num = lambda v: pd.to_numeric(v, errors="coerce")
sfa = sfa[["ANYAIDP", "AGRNT_P", "IGRNT_P", "IGRNT_A", "PGRNT_P", "LOAN_P"]].apply(num).reindex(full.index)
small = dict(zip(*[[r[J["cols"].index(k)] for r in J["rows"]] for k in ("id", "few")]))
group = full[["OMACHT8_FTFT", "OMACHT8_PTFT", "OMACHT8_FTNFT", "OMACHT8_PTNFT"]].fillna(0).sum(axis=1)
assert all(small[i] == int(group[i] < 200) for i in kind if kind[i] == 1), "small-group note"
adm = pd.read_csv(ROOT / "data/raw/adm2024.csv").set_index("UNITID")
for i, n in res["apps"]:
    if n is None: assert pd.isna(full.ADM_RATE[i]) or i not in adm.index or pd.isna(adm.APPLCN[i]), i
    else: assert n == adm.APPLCN[i] and abs(adm.ADMSSN[i] / n - full.ADM_RATE[i]) < .001, i
assert res["shown"] == "6%Admittedof 51,795 applicants", res["shown"]
print("ok applications match admission rates for", sum(n is not None for _, n in res["apps"]), "colleges")
totals = 0
for i, (room, books, other, on), total, extra in res["live"]:
    r = full.loc[i]; side = "ON" if pd.notna(r.ROOMBOARD_ON) and pd.notna(r.OTHEREXPENSE_ON) else "OFF"
    want = r.TUITIONFEE_IN + r["ROOMBOARD_" + side] + r.BOOKSUPPLY + r["OTHEREXPENSE_" + side]
    assert on == (side == "ON") and same(total and total - extra, want), (i, total, want); totals += total is not None
assert res["bill"] == ["$72,800", "$19,200", "$500", "$3,300", "$95,900"], res["bill"]
print("ok yearly costs add up for", totals, "colleges")
for i, a, back, ontime in res["aid"]:
    assert all(same(x, y) for x, y in zip(a, sfa.loc[i])), (i, a, list(sfa.loc[i]))
    r = full.loc[i]
    assert same(back, 100 * (r.RET_FT4 if pd.notna(r.RET_FT4) else r.RET_FTL4)) and (ontime is None or same(ontime, 100 * r.C100_4)), i
print("ok aid, return and on-time figures for", len(res["aid"]), "colleges")


def away_from(city, st):  # law of cosines, a different formula from the page's
    at, r = full[(full.CITY == city) & (full.STABBR == st)], np.radians
    a, o, la, lo = r(at.LATITUDE.mean()), r(at.LONGITUDE.mean()), r(full.LATITUDE), r(full.LONGITUDE)
    return 3959 * np.arccos((np.sin(a) * np.sin(la) + np.cos(a) * np.cos(la) * np.cos(lo - o)).clip(-1, 1))


for c, g in zip(CASES, got):
    d = full[[kind[i] == (c["kind"] == "2") for i in full.index]]
    away = (d.CONTROL == 1) & (d.STABBR != c["st"])
    net = d.TUITIONFEE_IN + ((d.TUITIONFEE_OUT - d.TUITIONFEE_IN).clip(lower=0).fillna(0)).where(away, 0)
    m = pd.Series(True, d.index)
    if c["kind"] == "2":
        net = d.TUITIONFEE_IN
        c = c | dict(geo="s", bud="0", siz="0", set="0", half=False)
    far = away_from(c["near"], c["st"]) if c["near"] else None
    if c["geo"].isdigit(): m &= far.reindex(d.index) <= int(c["geo"])
    elif c["geo"] != "a": m &= d.STABBR.isin([c["st"]] + (NEXT[c["st"]].split() if c["geo"] == "n" else []))
    if c["bud"] != "0": m &= net <= int(c["bud"])
    if c["siz"] != "0": m &= {"1": d.UGDS < 3000, "2": d.UGDS.between(3000, 10000), "3": d.UGDS > 10000}[c["siz"]]
    if c["set"] != "0": m &= d.LOCALE // 10 == int(c["set"])
    if c["half"]: m &= (d.ADM_RATE.where(d.OPENADMP != 1, 1) * 100).round() >= 50
    m &= (~d.CCBASIC.between(24, 32) | (d.STABBR == c["st"])) if c["fld"] == "-1" else ((d[[f"PCIP{x:02d}" for x in CIP[int(c["fld"])]]].sum(axis=1) * 100).round() >= 1)
    want = set(d.index[m])
    assert set(g["ids"]) == want, (c, len(g["ids"]), len(want), list(set(g["ids"]) ^ want)[:5])
    if c["pri"] == "finish" and c["kind"] == "4":  # highest rate first, then colleges with under 100 students measured
        n = d.D150_4.where(d.D150_4 >= 30, d.D150_4_POOLED); rate = d.C150_4.where(d.D150_4 >= 30, d.C150_4_POOLED.where(d.D150_4_POOLED >= 30))
        rank = [(1, rate[i]) if n[i] >= 100 and pd.notna(rate[i]) else (0, rate[i] if pd.notna(rate[i]) else -1) for i in g["ids"]]
        assert all(a[0] > b[0] or (a[0] == b[0] and a[1] >= b[1] - .0101) for a, b in zip(rank, rank[1:])), "not sorted by graduation rate"
    if c["pri"] == "near": assert all(x <= y + 1.5 for x, y in zip(far[g["ids"]], far[g["ids"][1:]])), "not nearest first"
    assert int(g["n"].replace(",", "")) == len(want) and g["bad"] == 0, (g["n"], g["bad"])
    assert all(p is None and pd.isna(net[i]) or abs(p - net[i]) <= 1 for i, p in zip(g["ids"], g["price"]))
    assert set(g["home"]) <= set(g["ids"]) | set(g["close"]), "a home-state college is hidden"
    assert not set(g["ids"]) & set(g["close"]) and not g["cbad"]
    print("ok", len(want), "colleges", c)

# A shared link opens the same list, ignores unknown colleges, and never carries income.
dom = subprocess.run([chrome, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp/'v'}", "--virtual-time-budget=4000", "--dump-dom",
                      (ROOT / "index.html").as_uri() + "#list=NC.198385-198419-1-198385"], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
assert "2 colleges on my list" in dom and "Opened a list from a link" in dom
assert re.findall(r'<th scope="col">([^<$]+)<br>', dom) == ["Davidson College", "Duke University"]
print("ok a list link opens the same colleges")
