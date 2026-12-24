"""College Scorecard file -> data/colleges.json, the small table the finder uses.

Download first (24 MB, US Department of Education, updated Nov 2, 2026) and unzip into data/raw/:
https://ed-public-download.scorecard.network/downloads/Most-Recent-Cohorts-Institution_11022026.zip

Also grants and loans for 2022-23, final release (March 2026), from the IPEDS 2023-24 Access database (92 MB). Unzip it and
run src/aid_from_access.ps1 on it, which writes data/raw/sfa2223_final.csv:
https://nces.ed.gov/ipeds/tablefiles/zipfiles/IPEDS_2023-24_Final.zip
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "data/raw/Most-Recent-Cohorts-Institution.csv", low_memory=False,
                na_values=["PS", "NA", "NULL", "PrivacySuppressed"])

aid = pd.read_csv(ROOT / "data/raw/sfa2223_final.csv", low_memory=False)
aid.columns = [k.strip().upper() for k in aid.columns]
aid = aid.set_index("UNITID")[["ANYAIDP", "AGRNT_P", "IGRNT_P", "IGRNT_A", "PGRNT_P", "LOAN_P"]].apply(pd.to_numeric, errors="coerce")
d = d.merge(aid, how="left", left_on="UNITID", right_index=True, validate="one_to_one")  # first-time, full-time students

# Fields of study in plain words -> Scorecard CIP families (share of undergraduate awards)
FIELDS = {
    "Art, music and theater": [50], "Biology": [26], "Business": [52], "Communication and media": [9, 10],
    "Computer science": [11], "Criminal justice": [43], "Education and teaching": [13], "Engineering": [14, 15],
    "English and writing": [23], "Environment and natural resources": [3], "Farming and animals": [1],
    "History": [54], "Languages": [16], "Math and statistics": [27], "Nursing and health": [51],
    "Philosophy and religion": [38, 39], "Physics, chemistry and earth science": [40], "Psychology": [42],
    "Social work and public service": [44], "Economics, politics and social science": [45], "Sports and recreation": [31],
    "Architecture and design": [4], "Cultural and gender studies": [5], "Liberal arts and general studies": [24],
    "Interdisciplinary studies": [30], "Skilled trades": [46, 47, 48], "Culinary and personal services": [12],
}

# ---- which colleges ----
# Mostly bachelor's colleges, plus universities and health colleges that also award many shorter credentials.
four_year = (d.PREDDEG == 3) | ((d.HIGHDEG >= 3) & (d.PREDDEG < 4) & (d.CCBASIC.between(15, 22) | (d.CCBASIC == 26)))
keep = four_year & d.CONTROL.isin([1, 2]) & (d.UGDS >= 100) & (d.DISTANCEONLY != 1) & (d.CURROPER == 1) & d.ST_FIPS.le(56) & (d.CCBASIC != 24)
c = d[keep].copy()

# ---- graduation: six-year rate, first-time full-time students; pool two years when a class is under 30 ----
c["grad"] = c.C150_4.where(c.D150_4 >= 30, c.C150_4_POOLED.where(c.D150_4_POOLED >= 30))
c["cohort"] = c.D150_4.where(c.D150_4 >= 30, c.D150_4_POOLED)
c["grad_pell"] = c.C150_4_PELL
price = c.NPT4_PUB.where(c.CONTROL == 1, c.NPT4_PRIV)
c = c[c.grad.notna() | price.notna()]  # keep small colleges with no reliable rate; the page says "not reported"

# ---- expected graduation rate from who enrolls, not what the college does ----
X = pd.DataFrame({
    "pell": c.PCTPELL, "faminc": np.log(c.MD_FAMINC.clip(lower=5000)), "older": c.UG25ABV, "parttime": c.PPTUG_EF,
    "admit": c.ADM_RATE.where(c.OPENADMP != 1, 1.0), "size": np.log(c.UGDS), "public": (c.CONTROL == 1).astype(float),
    "sat": (c.SATVRMID + c.SATMTMID) / 100,
})
X["no_sat"] = X.sat.isna().astype(float)
X["older"] = X.older.fillna(0)
admit = X.admit.copy()
has = c.grad.notna().to_numpy()  # only colleges with a rate shape the benchmark
X = X.fillna(X[has].median())
Z = ((X - X[has].mean()) / X[has].std()).to_numpy()
Z = np.column_stack([np.ones(len(Z)), Z, Z[:, 0] ** 2, Z[:, 7] ** 2])
y = c.grad.to_numpy()
# Out-of-fold predictions, so a college never helps set its own benchmark.
fold = np.random.default_rng(7).integers(0, 10, len(y))
pred = np.empty(len(y))
for k in range(10):
    beta, *_ = np.linalg.lstsq(Z[has & (fold != k)], y[has & (fold != k)], rcond=None)
    pred[fold == k] = Z[fold == k] @ beta
c["expected"] = pred.clip(0, 1)
c["vs"] = c.grad - c.expected
r2 = 1 - ((y - pred)[has] ** 2).sum() / ((y - y[has].mean())[has] ** 2).sum()

pub = c.CONTROL == 1
net = lambda k: c[f"NPT4{k}_PUB"].where(pub, c[f"NPT4{k}_PRIV"])
num = lambda s, n=0: [None if pd.isna(v) else (round(float(v), n) if n else int(round(float(v)))) for v in s]
pct = lambda s: num(s * 100)


def url(u):
    if not isinstance(u, str) or not u.strip():
        return None
    u = u.strip()
    return u if u.lower().startswith("http") else "https://" + u


def big_class(c):
    return (c.PREDDEG == 3) & (c.D150_4 >= 30)  # on-time rate only where the class is big enough


def table(c, **own):
    return {
        "cc": own["cc"], "id": num(c.UNITID), "name": c.INSTNM.tolist(), "city": c.CITY.tolist(), "st": c.STABBR.tolist(),
    "pub": num((c.CONTROL == 1).astype(int)), "set": num(c.LOCALE // 10), "size": num(c.UGDS), "admit": own["admit"],
    "open": num((c.OPENADMP == 1).astype(int)), "grad": own["grad"], "moved": own["moved"], "exp": own["exp"], "gradp": own["gradp"], "few": own["few"],
    "pell": pct(c.PCTPELL), "ratio": num(c.STUFACR), "earn": num(c.MD_EARN_WNE_P10), "debt": num(c.GRAD_DEBT_MDN_SUPP),
    "lat": num(c.LATITUDE, 2), "lon": num(c.LONGITUDE, 2),
    "net": [list(t) for t in zip(*[num(c[f"NPT4{k}_PUB"].where(c.CONTROL == 1, c[f"NPT4{k}_PRIV"])) for k in ("", 1, 2, 3, 4, 5)])],
    "tuition": num(c.TUITIONFEE_IN), "aid": [list(t) for t in zip(*[num(c[k]) for k in ("ANYAIDP", "AGRNT_P", "IGRNT_P", "IGRNT_A", "PGRNT_P", "LOAN_P")])],
    "back": pct(c.RET_FT4.fillna(c.RET_FTL4)), "ontime": pct(c.C100_4.where(big_class(c))),
    "gap": num((c.TUITIONFEE_OUT - c.TUITIONFEE_IN).clip(lower=0).where(c.CONTROL == 1, 0)), "sticker": num(c.COSTT4_A),
    "test": num(c.ADMCON7), "hbcu": num(c.HBCU), "women": num(c.WOMENONLY), "men": num(c.MENONLY),
    "special": num(c.CCBASIC.between(24, 32).astype(int)), "watch": num(c.HCM2),
    "web": [url(u) for u in c.INSTURL], "calc": [url(u) for u in c.NPCURL],
    "f": [list(t) for t in zip(*[pct(c[[f"PCIP{k:02d}" for k in ks]].sum(axis=1)) for ks in FIELDS.values()])],
    }


four = table(c, cc=[0] * len(c), admit=pct(admit), grad=pct(c.grad), moved=[None] * len(c), gradp=pct(c.grad_pell),
             exp=pct(c.expected.where((c.MAIN == 1) & has & (c.cohort >= 100))), few=num((c.cohort.fillna(0) < 100).astype(int)))

# ---- community colleges and other two-year colleges ----
# Their yardstick: of everyone who started, part-time students included, the share who earned a credential within
# eight years, and the share who hadn't but had moved to another college. A plain graduation rate misses transfers.
two_year = d.PREDDEG.isin([1, 2, 3]) & ~d.UNITID.isin(c.UNITID) & (
    ((d.CONTROL == 1) & (d.CCBASIC.between(1, 14) | d.CCBASIC.isin([23, 33]) | ((d.ICLEVEL == 2) & (d.PREDDEG == 2))))
    | ((d.CONTROL == 2) & (d.ICLEVEL == 2) & (d.PREDDEG == 2) & d.CCBASIC.between(1, 14)))
t = d[two_year & (d.UGDS >= 100) & (d.CURROPER == 1) & d.ST_FIPS.le(56) & (d.DISTANCEONLY != 1)].copy()
none = [None] * len(t)
started = t[[f"OMACHT8_{g}" for g in ("FTFT", "PTFT", "FTNFT", "PTNFT")]].sum(axis=1)  # students behind the eight-year rate
two = table(t, cc=[1] * len(t), admit=none, grad=pct(t.OMAWDP8_ALL), moved=pct(t.OMENRAP_ALL), exp=none, gradp=none, few=num((started < 200).astype(int)))
cols = {k: four[k] + two[k] for k in four}
fit = c[(c.MAIN == 1) & (c.cohort >= 100)]
stats = {"n": len(c) + len(t), "four": len(c), "two": len(t), "r2": round(float(r2), 2), "miss": round(float(np.abs(fit.vs).mean() * 100)),
         "hbcu": round(float(fit.vs[fit.HBCU == 1].mean() * 100))}

# ---- bachelor's colleges that are left out, by state, with the reason, so nothing disappears quietly ----
rest = d[(d.HIGHDEG >= 3) & d.PREDDEG.isin([1, 2, 3]) & d.UGDS.notna() & d.ST_FIPS.le(56) & ~d.UNITID.isin(c.UNITID) & ~d.UNITID.isin(t.UNITID)]


def reason(r):
    if r.CURROPER != 1: return "not marked as operating in the federal data"
    if r.CONTROL == 3: return "for-profit"
    if r.DISTANCEONLY == 1: return "fully online"
    if r.UGDS < 100: return "fewer than 100 undergraduates"
    if r.CCBASIC == 24: return "seminary or Bible college"
    if r.UNITID in set(d.UNITID[keep]): return "no price or graduation rate reported"
    return "mostly awards shorter credentials or graduate degrees"


left = {}
for r in rest.sort_values("INSTNM").itertuples():
    left.setdefault(r.STABBR, []).append([r.INSTNM, r.CITY, reason(r)])
out = {"left": left, "stats": stats, "fields": list(FIELDS), "cols": list(cols), "rows": [list(r) for r in zip(*cols.values())]}
(ROOT / "data/colleges.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), "utf-8")

if __name__ == "__main__":
    print(f"{len(c)} four-year and {len(t)} two-year colleges of {int(four_year.sum())} four-year; benchmark R2 {r2:.2f}, typical miss {np.abs(c.vs).mean()*100:.1f} pts")
    print("price known", f"{net('').notna().mean():.0%}", "| file KB", (ROOT / "data/colleges.json").stat().st_size // 1024)
    print("raw grad vs admit rate corr", round(c.grad.corr(c.ADM_RATE), 2), "| vs-similar corr", round(c.vs.corr(c.ADM_RATE), 2),
          "| with pell", round(c.grad.corr(c.PCTPELL), 2), round(c.vs.corr(c.PCTPELL), 2))
    s = c[c.UGDS >= 1000].sort_values("vs")
    show = ["INSTNM", "STABBR", "UGDS", "grad", "expected", "vs"]
    print(s[show].tail(22).round(2).to_string(index=False)); print(s[show].head(12).round(2).to_string(index=False))
    for a, b in [("public", pub), ("private", ~pub), ("hbcu", c.HBCU == 1), ("<1000", c.UGDS < 1000), (">15000", c.UGDS > 15000), ("special", c.CCBASIC.between(24, 32))]:
        print(a, int(b.sum()), round(c.vs[b].mean() * 100, 1))
    print("net price below zero or missing sticker:", int((net("") <= 0).sum()), int(c.COSTT4_A.isna().sum()))
    print("no tuition gap though public:", int((pub & (c.TUITIONFEE_OUT == c.TUITIONFEE_IN)).sum()))
