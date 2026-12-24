"""College Scorecard file -> data/colleges.json, the small table the finder uses.

Download first (24 MB, US Department of Education, updated Nov 2, 2026) and unzip into data/raw/:
https://ed-public-download.scorecard.network/downloads/Most-Recent-Cohorts-Institution_11022026.zip

Also grants and loans for 2022-23, final release (March 2026), from the IPEDS 2023-24 Access database (92 MB). Unzip it and
run src/from_access.ps1 on it, which writes data/raw/sfa2223_final.csv:
https://nces.ed.gov/ipeds/tablefiles/zipfiles/IPEDS_2023-24_Final.zip

And applications for fall 2024, provisional release, the same way (67 MB), which writes data/raw/adm2024.csv:
https://nces.ed.gov/ipeds/tablefiles/zipfiles/IPEDS_2024-25_Provisional.zip
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT / "data/raw/Most-Recent-Cohorts-Institution.csv", low_memory=False,
                na_values=["PS", "NA", "NULL", "PrivacySuppressed"])

aid = pd.read_csv(ROOT / "data/raw/sfa2223_final.csv", low_memory=False)
aid.columns = [k.strip().upper() for k in aid.columns]
aid = aid.set_index("UNITID")[["ANYAIDP", "AGRNT_P", "IGRNT_P", "IGRNT_A", "PGRNT_P", "LOAN_P"]].apply(pd.to_numeric, errors="coerce")
d = d.merge(aid, how="left", left_on="UNITID", right_index=True, validate="one_to_one")  # first-time, full-time students

apps = pd.read_csv(ROOT / "data/raw/adm2024.csv").set_index("UNITID")[["APPLCN"]].apply(pd.to_numeric, errors="coerce")
d = d.merge(apps, how="left", left_on="UNITID", right_index=True, validate="one_to_one")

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

admit = c.ADM_RATE.where(c.OPENADMP != 1, 1.0)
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


def living(c):
    """[room and board, books, other, 1 if on campus]. On-campus costs where reported, otherwise renting off campus."""
    on = c.ROOMBOARD_ON.notna() & c.OTHEREXPENSE_ON.notna()
    room, other = c.ROOMBOARD_ON.where(on, c.ROOMBOARD_OFF), c.OTHEREXPENSE_ON.where(on, c.OTHEREXPENSE_OFF)
    return [list(t) for t in zip(num(room), num(c.BOOKSUPPLY), num(other), num(on.astype(int)))]


def table(c, **own):
    return {
        "cc": own["cc"], "id": num(c.UNITID), "name": c.INSTNM.tolist(), "city": c.CITY.tolist(), "st": c.STABBR.tolist(),
    "pub": num((c.CONTROL == 1).astype(int)), "set": num(c.LOCALE // 10), "size": num(c.UGDS), "admit": own["admit"],
    "open": num((c.OPENADMP == 1).astype(int)), "grad": own["grad"], "moved": own["moved"], "branch": own["branch"], "gradp": own["gradp"], "few": own["few"],
    "pell": pct(c.PCTPELL), "ratio": num(c.STUFACR), "earn": num(c.MD_EARN_WNE_P10), "debt": num(c.GRAD_DEBT_MDN_SUPP),
    "lat": num(c.LATITUDE, 2), "lon": num(c.LONGITUDE, 2),
    "net": [list(t) for t in zip(*[num(c[f"NPT4{k}_PUB"].where(c.CONTROL == 1, c[f"NPT4{k}_PRIV"])) for k in ("", 1, 2, 3, 4, 5)])],
    "tuition": num(c.TUITIONFEE_IN), "aid": [list(t) for t in zip(*[num(c[k]) for k in ("ANYAIDP", "AGRNT_P", "IGRNT_P", "IGRNT_A", "PGRNT_P", "LOAN_P")])],
    "back": pct(c.RET_FT4.fillna(c.RET_FTL4)), "ontime": pct(c.C100_4.where(big_class(c))),
    "gap": num((c.TUITIONFEE_OUT - c.TUITIONFEE_IN).clip(lower=0).where(c.CONTROL == 1, 0)), "live": living(c), "apps": num(c.APPLCN.where(c.ADM_RATE.notna())),
    "test": num(c.ADMCON7), "hbcu": num(c.HBCU), "women": num(c.WOMENONLY), "men": num(c.MENONLY),
    "special": num(c.CCBASIC.between(24, 32).astype(int)), "watch": num(c.HCM2),
    "web": [url(u) for u in c.INSTURL], "calc": [url(u) for u in c.NPCURL],
    "f": [list(t) for t in zip(*[pct(c[[f"PCIP{k:02d}" for k in ks]].sum(axis=1)) for ks in FIELDS.values()])],
    }


four = table(c, cc=[0] * len(c), admit=pct(admit), grad=pct(c.grad), moved=[None] * len(c), gradp=pct(c.grad_pell),
             branch=num((c.MAIN == 0).astype(int)), few=num((c.cohort.fillna(0) < 100).astype(int)))

# ---- community colleges and other two-year colleges ----
# Their yardstick: of everyone who started, part-time students included, the share who earned a credential within
# eight years, and the share who hadn't but had moved to another college. A plain graduation rate misses transfers.
two_year = d.PREDDEG.isin([1, 2, 3]) & ~d.UNITID.isin(c.UNITID) & (
    ((d.CONTROL == 1) & (d.CCBASIC.between(1, 14) | d.CCBASIC.isin([23, 33]) | ((d.ICLEVEL == 2) & (d.PREDDEG == 2))))
    | ((d.CONTROL == 2) & (d.ICLEVEL == 2) & (d.PREDDEG == 2) & d.CCBASIC.between(1, 14)))
t = d[two_year & (d.UGDS >= 100) & (d.CURROPER == 1) & d.ST_FIPS.le(56) & (d.DISTANCEONLY != 1)].copy()
none = [None] * len(t)
started = t[[f"OMACHT8_{g}" for g in ("FTFT", "PTFT", "FTNFT", "PTNFT")]].sum(axis=1)  # students behind the eight-year rate
two = table(t, cc=[1] * len(t), admit=none, grad=pct(t.OMAWDP8_ALL), moved=pct(t.OMENRAP_ALL), branch=[0] * len(t), gradp=none, few=num((started < 200).astype(int)))
cols = {k: four[k] + two[k] for k in four}
stats = {"n": len(c) + len(t), "four": len(c), "two": len(t)}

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
    print(f"{len(c)} four-year and {len(t)} two-year colleges; tuition known for {c.TUITIONFEE_IN.notna().mean():.0%} and {t.TUITIONFEE_IN.notna().mean():.0%}")
