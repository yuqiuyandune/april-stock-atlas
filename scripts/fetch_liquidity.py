"""Daily dollar-liquidity read -> data/liquidity.json (homepage box "美元流动性" and /market/liquidity/).

Net liquidity = Fed total assets - Treasury General Account (TGA) - overnight reverse repo (ON RRP).
The money the Fed has put into the system, minus what sits idle in the Treasury's account and in the
Fed's reverse repo facility, i.e. what is left for banks and markets. A common market rule of thumb,
not an official Fed measure.

Sources (all official, no key, all reachable from GitHub Actions; FRED's public CSV is not):
  Fed H.4.1 data package (weekly, Wednesday levels, $ millions), re-read only when a new week is due:
    RESPPMA_N.WW   total assets (less eliminations)        = FRED WALCL
    RESH4R_N.WW    reserve balances with Reserve Banks      (Wednesday level)
    RESPPLLDT_N.WW Treasury General Account
    RESPPLLRD_N.WW reverse repos, others (the domestic ON RRP facility)
    RESPPLLRF_N.WW reverse repos, foreign official (FIMA pool; shown, not subtracted)
    RESPPALGTRO_N.WW repos, others (standing repo, SRP)
  Treasury Fiscal Data, Daily Treasury Statement: TGA closing balance, every business day
  New York Fed Markets API, every business day:
    SOFR (rate, 99th percentile), EFFR with the FOMC target range, ON RRP and standing repo results
    IORB is taken as the top of the target range minus 10 bp (how the Fed has set it since mid-2023;
    10 Dec 2026: range 4.00-4.25%, IORB 4.15%)
  New York Fed Treasury operational details page: the monthly plan of reserve management purchases (RMP)
    and reinvestment purchases, parsed from its sentences
  ICE BofA high-yield option-adjusted spread (FRED BAMLH0A0HYM2): through FRED's API when the secret
    FRED_API_KEY is set (free key from fred.stlouisfed.org), otherwise FRED's CSV with a short timeout;
    when neither answers the last stored values are kept and marked stale.

A source that fails keeps its previous values (marked stale) and the run never fails the daily job.

    python3 -I scripts/fetch_liquidity.py [--offline DIR] [--force-h41]
DIR may hold H41_data.xml (or h41.pkg = the zip), tga.json, sofr.json, effr.json, rrp.json, repo.json,
opdet.html, hy.csv, for testing. Standard library only.
"""
import argparse, csv, datetime as dt, io, json, os, re, sys, urllib.parse, urllib.request, zipfile, html as H

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data", "liquidity.json")
WORK = os.path.join(ROOT, "work")
UA = {"User-Agent": "Mozilla/5.0 (compatible; april-stock-atlas daily data)"}
START = "2024-01-01"          # weekly history kept from here
DAILY_DAYS = 400              # daily series kept for about 13 months
NYF = "https://markets.newyorkfed.org/api"
H41_ZIP = "https://www.federalreserve.gov/datadownload/Output.aspx?rel=H41&filetype=zip"
OPDET = ("https://www.newyorkfed.org/markets/domestic-market-operations/monetary-policy-implementation/"
         "treasury-securities/treasury-securities-operational-details")
TGA_API = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance"
H41 = {"assets": "RESPPMA_N.WW", "reserves": "RESH4R_N.WW", "tga": "RESPPLLDT_N.WW",
       "rrp": "RESPPLLRD_N.WW", "rrpf": "RESPPLLRF_N.WW", "srp": "RESPPALGTRO_N.WW"}
IORB_BELOW_TOP = 0.10

# state rules: (watch from, alert from)
RULES = {
    "reserves4w": (-100, -200),   # $B change over 4 weeks; a fall drains bank cash
    "tga20": (100, 200),          # $B rise over 20 business days; a rise pulls reserves out
    "sofr_avg5": (2, 5),          # bp, 5-day average of SOFR - IORB
    "sofr_last": (5, 10),         # bp, latest
    "srp": (5, 25),               # $B taken at the standing repo on the latest day
    "hy": (50, 100),              # bp widening from the 6-month low
}

def get(url, timeout=60, binary=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        b = r.read()
    return b if binary else b.decode("utf-8", errors="replace")

def src(offline, name, url, timeout=60, binary=False):
    if offline:
        p = os.path.join(offline, name)
        return open(p, "rb").read() if binary else open(p, encoding="utf-8", errors="replace").read()
    return get(url, timeout, binary)

def b(v): return round(v / 1000.0, 1)          # $ millions -> $ billions, one decimal

# ------------------------------------------------------------------ H.4.1 (weekly)
def h41(offline):
    if offline and os.path.exists(os.path.join(offline, "H41_data.xml")):
        xml = open(os.path.join(offline, "H41_data.xml"), encoding="utf-8").read()
    else:
        raw = src(offline, "h41.pkg", H41_ZIP, timeout=120, binary=True)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            xml = z.read("H41_data.xml").decode("utf-8")
    out = {}
    for key, name in H41.items():
        i = xml.find(f'SERIES_NAME="{name}"')
        if i < 0: raise ValueError(f"H.4.1: {name} missing")
        seg = xml[i:xml.find("</kf:Series>", i)]
        obs = {}
        for m in re.finditer(r'<frb:Obs [^>]*?OBS_VALUE="([^"]+)"[^>]*?TIME_PERIOD="([^"]+)"', seg):
            if m.group(2) >= START:
                try: obs[m.group(2)] = float(m.group(1))
                except ValueError: pass
        out[key] = obs
    dates = sorted(set.intersection(*(set(v) for v in out.values())))
    if len(dates) < 20: raise ValueError(f"H.4.1: only {len(dates)} weeks")
    w = {"d": dates}
    for k in H41: w[k] = [b(out[k][d]) for d in dates]
    w["net"] = [round(a - t - r, 1) for a, t, r in zip(w["assets"], w["tga"], w["rrp"])]
    return w

# ------------------------------------------------------------------ daily series
def tga_daily(offline, since):
    q = {"fields": "record_date,account_type,open_today_bal,close_today_bal",
         "filter": f"record_date:gte:{since},account_type:eq:Treasury General Account (TGA) Closing Balance",
         "sort": "record_date", "page[size]": "1000"}
    raw = src(offline, "tga.json", TGA_API + "?" + urllib.parse.urlencode(q))
    rows = json.loads(raw)["data"]
    out = {}
    for r in rows:
        if "Closing Balance" not in r.get("account_type", ""): continue
        for f in ("close_today_bal", "open_today_bal"):   # the closing row carries its value in open_today_bal
            try: out[r["record_date"]] = b(float(r[f])); break
            except (TypeError, ValueError): pass
    if len(out) < (3 if offline else 100): raise ValueError(f"TGA: only {len(out)} days")
    return sorted(out.items())

def nyf_rates(offline, kind, n):
    path = {"sofr": "rates/secured/sofr", "effr": "rates/unsecured/effr"}[kind]
    j = json.loads(src(offline, f"{kind}.json", f"{NYF}/{path}/last/{n}.json"))
    return sorted(j["refRates"], key=lambda r: r["effectiveDate"])

def nyf_rp(offline, kind, n):
    path = {"rrp": "rp/reverserepo/all/results", "repo": "rp/repo/all/results"}[kind]
    j = json.loads(src(offline, f"{kind}.json", f"{NYF}/{path}/last/{n}.json"))
    out = {}
    for op in j["repo"]["operations"]:
        if op.get("term", "Overnight") != "Overnight": continue
        d = op["operationDate"]
        out[d] = out.get(d, 0) + float(op.get("totalAmtAccepted") or 0)
    return sorted((d, round(v / 1e9, 2)) for d, v in out.items())

# ------------------------------------------------------------------ RMP plan (monthly)
def rmp_plan(offline):
    t = src(offline, "opdet.html", OPDET)
    t = H.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))
    parts = re.split(r"(\d{1,2}/\d{1,2}/\d{4}) ?- ?(\d{1,2}/\d{1,2}/\d{4})", t)
    iso = lambda s: dt.datetime.strptime(s, "%m/%d/%Y").date().isoformat()
    out = []
    for i in range(1, len(parts) - 2, 3):
        a, z, txt = iso(parts[i]), iso(parts[i + 1]), parts[i + 2][:400]
        if a < "2025-11-01": continue
        mr = re.search(r"\$([\d.]+) billion in reinvestment", txt)
        mm = re.search(r"\$([\d.]+) billion in reserve management", txt)
        if mr or mm or "no reserve management" in txt or "will not conduct" in txt:
            out.append({"from": a, "to": z, "rmp": float(mm.group(1)) if mm else 0.0,
                        "reinv": float(mr.group(1)) if mr else 0.0})
    if not out: raise ValueError("RMP plan: no periods parsed")
    return sorted(out, key=lambda r: r["from"])

# ------------------------------------------------------------------ high-yield spread (FRED)
def hy_series(offline):
    if offline:
        p = os.path.join(offline, "hy.csv")
        if not os.path.exists(p): raise ValueError("no hy.csv")
        text = open(p, encoding="utf-8").read()
    elif os.environ.get("FRED_API_KEY"):
        q = urllib.parse.urlencode({"series_id": "BAMLH0A0HYM2", "api_key": os.environ["FRED_API_KEY"],
                                    "file_type": "json", "observation_start": START})
        j = json.loads(get("https://api.stlouisfed.org/fred/series/observations?" + q, timeout=40))
        text = "d,v\n" + "\n".join(f'{o["date"]},{o["value"]}' for o in j["observations"])
    else:
        text = get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLH0A0HYM2", timeout=20)
    out = []
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 2 or not row[0][:1].isdigit() or row[0] < START: continue
        try: out.append((row[0], round(float(row[1]) * 100)))
        except ValueError: pass
    if len(out) < 130: raise ValueError(f"HY: only {len(out)} rows")
    return out

# ------------------------------------------------------------------ helpers
def state(x, rule, lower_is_worse=False):
    w, a = rule
    if x is None: return "stale"
    if lower_is_worse: return "alert" if x <= a else "watch" if x <= w else "ok"
    return "alert" if x >= a else "watch" if x >= w else "ok"

def back(series, date, days):
    """value on or before `days` calendar days before `date` in [(d, v)]"""
    cut = (dt.date.fromisoformat(date) - dt.timedelta(days=days)).isoformat()
    prev = [v for d, v in series if d <= cut]
    return prev[-1] if prev else None

def keep_recent(pairs, today):
    cut = (today - dt.timedelta(days=DAILY_DAYS)).isoformat()
    return [[d, v] for d, v in pairs if d >= cut]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--offline"); ap.add_argument("--force-h41", action="store_true")
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    today = dt.date.today()
    since = (today - dt.timedelta(days=DAILY_DAYS)).isoformat()
    failed, stale = [], set()

    def attempt(name, fn, fallback):
        try: return fn()
        except Exception as e:
            failed.append(name); stale.add(name); print(f"{name}: {e}", file=sys.stderr); return fallback

    # weekly H.4.1: only when a newer Wednesday should be out (released Thursday afternoon ET)
    wk_old = old.get("weekly")
    due = (not wk_old or a.force_h41 or a.offline or
           (today - dt.date.fromisoformat(wk_old["d"][-1])).days >= 8)
    wk = attempt("h41", lambda: h41(a.offline), wk_old) if due else wk_old
    if wk is None: print("no H.4.1 data"); return

    tga = attempt("tga", lambda: tga_daily(a.offline, since), [tuple(x) for x in old.get("daily", {}).get("tga", [])])
    sofr = attempt("sofr", lambda: nyf_rates(a.offline, "sofr", 300), None)
    effr = attempt("effr", lambda: nyf_rates(a.offline, "effr", 300), None)
    rrp = attempt("rrp", lambda: nyf_rp(a.offline, "rrp", 300), [tuple(x) for x in old.get("daily", {}).get("rrp", [])])
    srp = attempt("srp", lambda: nyf_rp(a.offline, "repo", 600), [tuple(x) for x in old.get("daily", {}).get("srp", [])])
    plan = attempt("rmp", lambda: rmp_plan(a.offline), old.get("rmp", []))
    hy = attempt("hy", lambda: hy_series(a.offline), [tuple(x) for x in old.get("daily", {}).get("hy", [])])

    # SOFR - IORB spread (bp); IORB from the EFFR record's target range on the same day
    spread = [tuple(x) for x in old.get("daily", {}).get("sofr_iorb", [])]
    if sofr and effr:
        top = {r["effectiveDate"]: r.get("targetRateTo") for r in effr}
        new = {r["effectiveDate"]: (round((r["percentRate"] - (top[r["effectiveDate"]] - IORB_BELOW_TOP)) * 100),
                                    r["percentRate"], round(top[r["effectiveDate"]] - IORB_BELOW_TOP, 2))
               for r in sofr if top.get(r["effectiveDate"]) is not None}
        merged = {x[0]: tuple(x[1:]) for x in spread if len(x) == 4}
        merged.update(new)
        spread = sorted((d, *v) for d, v in merged.items())
    elif "sofr" in stale or "effr" in stale:
        stale.add("sofr")

    # daily net-liquidity estimate: latest Wednesday's assets - that day's TGA - that day's ON RRP
    rrp_m = dict(rrp)
    wk_assets = list(zip(wk["d"], wk["assets"]))
    est = []
    for d, t in tga:
        aw = [v for wd, v in wk_assets if wd <= d]
        if not aw: continue
        r = rrp_m.get(d, back(rrp, d, 5) or 0)
        est.append((d, round(aw[-1] - t - r, 1)))

    # ---------------------------------------------------------------- the readings
    n = len(wk["d"]); i4, i13 = max(0, n - 5), max(0, n - 14)
    d4 = lambda k: round(wk[k][-1] - wk[k][i4], 1)
    sig = {}
    last_est = est[-1] if est else (wk["d"][-1], wk["net"][-1])
    est_4w = back(est, last_est[0], 28) if est else None
    sig["net"] = {"date": last_est[0], "level": last_est[1],
                  "wkDate": wk["d"][-1], "wkLevel": wk["net"][-1],
                  "chg4w": round(last_est[1] - est_4w, 1) if est_4w is not None else d4("net"),
                  "chg13w": round(wk["net"][-1] - wk["net"][i13], 1),
                  # where the last 4 weeks' change came from (weekly, Wednesday to Wednesday)
                  "from": {"assets": d4("assets"), "tga": round(-d4("tga"), 1), "rrp": round(-d4("rrp"), 1)},
                  "state": "ok"}
    sig["net"]["state"] = "alert" if sig["net"]["chg4w"] <= -150 else "watch" if sig["net"]["chg4w"] <= -50 else "ok"
    if plan:
        c = plan[-1]; prev = plan[plan.index(c) - 1] if plan.index(c) > 0 else None
        trend = ("up" if prev and c["rmp"] > prev["rmp"] else "down" if prev and c["rmp"] < prev["rmp"] else "flat")
        sig["rmp"] = {**c, "prev": prev["rmp"] if prev else None, "trend": trend,
                      "state": "stale" if "rmp" in stale else ("watch" if trend == "up" else "ok")}
    sig["bs"] = {"date": wk["d"][-1], "assets": wk["assets"][-1], "assets4w": d4("assets"),
                 "reserves": wk["reserves"][-1], "reserves4w": d4("reserves"),
                 "state": "stale" if "h41" in stale else state(d4("reserves"), RULES["reserves4w"], lower_is_worse=True)}
    if tga:
        td, tv = tga[-1]; t20 = back(tga, td, 28)
        sig["tga"] = {"date": td, "level": tv, "chg4w": round(tv - t20, 1) if t20 is not None else None,
                      "max": max(v for d, v in tga if d >= (dt.date.fromisoformat(td) - dt.timedelta(days=91)).isoformat()),
                      "state": "stale" if "tga" in stale else state(round(tv - t20, 1) if t20 is not None else None, RULES["tga20"])}
    if spread:
        sd, sbp, srate, iorb = spread[-1]
        last5 = [x[1] for x in spread[-5:]]; avg5 = round(sum(last5) / len(last5), 1)
        mx = max(spread[-20:], key=lambda x: x[1])
        st = max((state(avg5, RULES["sofr_avg5"]), state(sbp, RULES["sofr_last"])), key=["ok", "watch", "alert"].index)
        sig["sofr"] = {"date": sd, "bp": sbp, "sofr": srate, "iorb": iorb, "avg5": avg5, "max20": mx[1], "max20Date": mx[0],
                       "state": "stale" if "sofr" in stale else st}
    if srp:
        rd, rv = srp[-1]; mx = max(srp[-20:], key=lambda x: x[1])
        sig["srp"] = {"date": rd, "level": rv, "max20": mx[1], "max20Date": mx[0],
                      "rrp": rrp[-1][1] if rrp else None, "rrpf": wk["rrpf"][-1],
                      "state": "stale" if "srp" in stale else state(rv, RULES["srp"])}
    if hy:
        hd, hv = hy[-1]
        cut = (dt.date.fromisoformat(hd) - dt.timedelta(days=182)).isoformat()
        lo_d, lo = min(((d, v) for d, v in hy if d >= cut), key=lambda x: x[1])
        m1 = back(hy, hd, 30)
        sig["hy"] = {"date": hd, "level": hv, "low": lo, "lowDate": lo_d, "chg": hv - lo,
                     "chg1m": hv - m1 if m1 is not None else None,
                     "state": "stale" if "hy" in stale else state(hv - lo, RULES["hy"])}
    elif old.get("signals", {}).get("hy"):
        sig["hy"] = dict(old["signals"]["hy"], state="stale")

    out = {"date": max(v.get("date", "") for v in sig.values() if isinstance(v, dict)),
           "signals": sig, "weekly": wk, "rmp": plan,
           "daily": {"tga": keep_recent(tga, today), "rrp": keep_recent(rrp, today), "srp": keep_recent(srp, today),
                     "sofr_iorb": [list(x) for x in spread if x[0] >= since], "net": keep_recent(est, today),
                     "hy": keep_recent(hy, today)},
           "failed": failed,
           "counted": sum(1 for v in sig.values() if v.get("state") in ("ok", "watch", "alert")),
           "flags": sum(1 for v in sig.values() if v.get("state") in ("watch", "alert"))}
    if out != {k: v for k, v in old.items() if k != "generated_utc"}:
        out["generated_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        open(os.path.join(WORK, "liquidity_changed"), "w").close()
    print(json.dumps({k: v.get("state") for k, v in sig.items()}), "net:", sig["net"]["level"], "failed:", failed)

if __name__ == "__main__":
    main()
