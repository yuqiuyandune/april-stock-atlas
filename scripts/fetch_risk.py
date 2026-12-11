"""Daily "2018 check" read -> data/risk.json (the homepage box "和 2018 年 Q4 对照" reads it).

Late 2018 fell hard because prices, earnings, growth and credit all turned together. This tracks the
macro signals that would show the same thing happening now. Public, macro only (no single stocks,
no technical signals), rule-based, nothing written by hand except the weekly earnings number.

From FRED (public CSV, no key; ICE BofA option-adjusted spreads and Treasury constant-maturity yields):
  hy    BAMLH0A0HYM2   high-yield spread: widening from its 6-month low, against the +136 bp of Q4 2018
  ccc   BAMLH0A3HYC    CCC-and-lower spread: change over ~3 months
  ig    BAMLC0A0CM     investment-grade spread: widening from its 6-month low
  curve DGS2, DGS10    10Y-2Y over the last 20 sessions: bull flattening (long yields falling faster,
                       the market starting to price a slowdown) is the step that followed in late 2018
From data/risk_manual.json (April, weekly, from FactSet Earnings Insight on Fridays):
  eps   change in the S&P 500 next-quarter EPS estimate since the quarter began (Q4 2018: -3.8%)

Each signal gets a state: ok / watch / alert ("like 2018"). Thresholds are in RULES below.
A series that fails keeps its previous value (marked stale); the run never fails the daily job.

    python3 -I scripts/fetch_risk.py [--offline DIR]   (DIR holds <SERIES>.csv FRED files, for testing)
Standard library only.
"""
import argparse, csv, datetime as dt, io, json, os, sys, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data", "risk.json")
MANUAL = os.path.join(ROOT, "data", "risk_manual.json")
WORK = os.path.join(ROOT, "work")
SERIES = ("BAMLH0A0HYM2", "BAMLH0A3HYC", "BAMLC0A0CM", "DGS2", "DGS10")

# thresholds in basis points (eps in %); (watch from, alert from); spreads widen = worse
RULES = {
    "hy": (50, 100),      # Q4 2018 widened about 136 bp
    "ccc": (150, 300),    # 3-month change
    "ig": (15, 30),       # Q4 2018 IG CDX widened about 32 bp
    "eps": (0.0, -2.0),   # watch below 0, alert below -2 (Q4 2018: -3.8)
    "curve_bp": 10,       # a 20-session flattening of at least this much counts
}
HY_2018 = 136
EPS_STALE_DAYS = 10

def fred(sid, offline=None):
    if offline:
        text = open(os.path.join(offline, f"{sid}.csv"), encoding="utf-8").read()
    else:
        req = urllib.request.Request(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}",
                                     headers={"User-Agent": "Mozilla/5.0 (compatible; april-stock-atlas daily data)"})
        with urllib.request.urlopen(req, timeout=60) as r:
            text = r.read().decode("utf-8")
    out = []
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 2 or not row[0][:1].isdigit(): continue
        try: out.append((row[0], float(row[1])))
        except ValueError: pass   # "." = no value that day
    if len(out) < 130: raise ValueError(f"{sid}: only {len(out)} rows")
    return out

def back(s, date, days):
    """last value on or before `days` calendar days before `date`"""
    cut = (dt.date.fromisoformat(date) - dt.timedelta(days=days)).isoformat()
    prev = [v for d, v in s if d <= cut]
    return prev[-1] if prev else s[0][1]

def state(x, rule, lower_is_worse=False):
    w, a = rule
    if lower_is_worse: return "alert" if x <= a else "watch" if x < w else "ok"
    return "alert" if x >= a else "watch" if x >= w else "ok"

def spread_from_low(s, key):
    d, last = s[-1]
    cut = (dt.date.fromisoformat(d) - dt.timedelta(days=182)).isoformat()
    lo_d, lo = min(((x, v) for x, v in s if x >= cut), key=lambda t: t[1])
    bp = round((last - lo) * 100)
    return {"date": d, "level": round(last * 100), "low": round(lo * 100), "lowDate": lo_d, "chg": bp,
            "chg1m": round((last - back(s, d, 30)) * 100), "state": state(bp, RULES[key])}

def curve(s2, s10):
    m10 = dict(s10); both = [(d, v, m10[d]) for d, v in s2 if d in m10]
    d, y2, y10 = both[-1]
    _, a2, a10 = both[-21] if len(both) > 20 else both[0]
    d2, d10 = round((y2 - a2) * 100), round((y10 - a10) * 100)
    dsp = d10 - d2
    flat, steep = dsp <= -RULES["curve_bp"], dsp >= RULES["curve_bp"]
    shape = ("bullFlat" if flat and d10 < 0 else "bearFlat" if flat else
             "bullSteep" if steep and d2 < 0 else "bearSteep" if steep else "flat")
    st = {"bullFlat": "alert", "bearFlat": "watch", "bullSteep": "watch"}.get(shape, "ok")
    return {"date": d, "y2": round(y2, 2), "y10": round(y10, 2), "spread": round((y10 - y2) * 100),
            "d2": d2, "d10": d10, "dSpread": dsp, "shape": shape, "state": st}

def eps(today):
    if not os.path.exists(MANUAL): return None
    m = json.load(open(MANUAL, encoding="utf-8")).get("eps")
    if not m or m.get("chg") is None: return None
    age = (today - dt.date.fromisoformat(m["asof"])).days
    return dict(m, stale=age > EPS_STALE_DAYS,
                state="stale" if age > EPS_STALE_DAYS else state(m["chg"], RULES["eps"], lower_is_worse=True))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--offline"); a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    data, failed = {}, []
    for sid in SERIES:
        try: data[sid] = fred(sid, a.offline)
        except Exception as e: failed.append(sid); print(f"{sid}: {e}", file=sys.stderr)
    sig = {}
    for key, sid in (("hy", "BAMLH0A0HYM2"), ("ccc", "BAMLH0A3HYC"), ("ig", "BAMLC0A0CM")):
        if sid in data:
            s = spread_from_low(data[sid], key)
            if key == "ccc":
                s["chg"] = round((data[sid][-1][1] - back(data[sid], s["date"], 91)) * 100)
                s["state"] = state(s["chg"], RULES["ccc"])
            if key == "hy": s["of2018"] = round(100 * max(s["chg"], 0) / HY_2018)
            sig[key] = s
        elif key in old.get("signals", {}): sig[key] = dict(old["signals"][key], stale=True)
    if "DGS2" in data and "DGS10" in data: sig["curve"] = curve(data["DGS2"], data["DGS10"])
    elif "curve" in old.get("signals", {}): sig["curve"] = dict(old["signals"]["curve"], stale=True)
    e = eps(dt.date.today())
    if e: sig["eps"] = e
    if not sig: print("no risk data"); return
    dates = [v["date"] for k, v in sig.items() if k != "eps" and "date" in v]
    out = {"date": max(dates) if dates else old.get("date", ""), "signals": sig, "failed": failed,
           "like2018": sum(1 for v in sig.values() if v.get("state") == "alert"),
           "counted": sum(1 for v in sig.values() if v.get("state") in ("ok", "watch", "alert"))}
    if out != {k: v for k, v in old.items() if k != "generated_utc"}:
        out["generated_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(os.path.join(WORK, "risk_changed"), "w").close()
    print(json.dumps({k: v.get("state") for k, v in sig.items()}), "like2018:", out["like2018"], "failed:", failed)

if __name__ == "__main__":
    main()
