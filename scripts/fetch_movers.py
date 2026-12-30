"""US stocks that rose on heavy volume on the last session -> data/movers.json (the homepage's "up on heavy volume" box).

1. Nasdaq's public stock screener lists every US-listed stock with its last move, volume and market value (one request).
2. Those that pass the price, size and move filters get one year of daily prices (same reader as fetch_volume.py), and the
   move, relative volume, close in range and 52-week high are computed from that history.

RULE below is the whole definition; it is stored in the file so the page always states the numbers that were used.
A volume spike is a reason to look up what happened, not a buy signal: the page says so.

The session is the one data/volume.json is on (run fetch_volume.py first). Nothing is written when
  - that session is already stored (later runs of the same day exit at once), or
  - the screener is not on that session: its moves are checked against the key stocks in data/volume.json, or
  - too many of the histories fail.
The last two leave the previous list (with its own date) in place and a line in work/movers_problems.md.

    python3 -I scripts/fetch_movers.py [--force]
Standard library only.
"""
import argparse, datetime as dt, importlib.util, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "data", "movers.json")
HIST = os.path.join(ROOT, "data", "movers_hist")     # one copy per session, read by fetch_followup.py
VOLUME = os.path.join(ROOT, "data", "volume.json")
WORK = os.path.join(ROOT, "work")
SCREENER = "https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=25&offset=0&download=true"

RULE = {"rvol": 2.0,         # volume at least this many times the average of the 20 sessions before
        "chg": 3.0,          # % up on the day
        "price": 5.0,        # close, $
        "cap": 300e6,        # market value, $
        "dollar": 20e6}      # close x volume, $
SLACK = 0.5                  # the screener only pre-selects: let through moves this much (points) under the rule
MAX_FAILED = 0.2             # share of candidate histories that may fail
NOT_COMMON = re.compile(r"\bwarrants?\b|\brights?\b|\bpreferred\b|\bpreference\b|\bnotes? due\b|\d%|\bfund\b|\bunits?,? each\b", re.I)

def module(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def screener(num):
    req = urllib.request.Request(SCREENER, headers={"User-Agent": "Mozilla/5.0 (compatible; april-stock-atlas daily data)", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r: return parse(json.loads(r.read().decode("utf-8")), num)

def parse(j, num):
    data = j.get("data") or {}
    rows = data.get("rows") or (data.get("table") or {}).get("rows") or []
    return [{"t": r["symbol"].strip().replace("/", "."), "n": (r.get("name") or "").strip(), "price": num(r.get("lastsale")),
             "chg": num(str(r.get("pctchange") or "").replace("%", "")), "vol": num(r.get("volume")), "cap": num(r.get("marketCap")),
             "sector": (r.get("sector") or "").strip()} for r in rows]

def same_session(rows, vol):
    """Is the screener on the session of data/volume.json? Its key stocks must show the same move in both."""
    chg = {r["t"]: r["chg"] for r in rows}
    ref = [(i["chg"], chg[i["t"]]) for i in vol["items"] if i["g"] == "stock" and i["date"] == vol["date"] and chg.get(i["t"]) is not None]
    ok = sum(abs(a - b) <= 0.1 for a, b in ref)
    return len(ref) >= 6 and ok >= 0.8 * len(ref), f"{ok} of {len(ref)} key stocks agree"

def candidates(rows):
    return [r for r in rows if None not in (r["price"], r["chg"], r["vol"], r["cap"])
            and r["chg"] >= RULE["chg"] - SLACK and r["price"] >= RULE["price"] and r["cap"] >= RULE["cap"]
            and r["price"] * r["vol"] >= RULE["dollar"] * 0.8 and "^" not in r["t"] and not NOT_COMMON.search(r["n"])]

def passes(x):
    return ((x["rvol"] or 0) >= RULE["rvol"] and x["chg"] >= RULE["chg"] and x["close"] >= RULE["price"] and x["close"] * x["vol"] >= RULE["dollar"])

def problem(text):
    os.makedirs(WORK, exist_ok=True)
    with open(os.path.join(WORK, "movers_problems.md"), "w", encoding="utf-8") as f: f.write(text + "\n")
    print(text, file=sys.stderr)

def select(rows, day, analyse_one, pause=0.4):
    """rows of the screener -> (items, candidates, failed, left out). analyse_one(ticker) -> fetch_volume.analyse() result."""
    cand, items, failed, off = candidates(rows), [], [], []
    for r in cand:
        try: x = analyse_one(r["t"])
        except ValueError as ex:      # under 60 sessions (a new listing): no 20-day average worth comparing with
            off.append(r["t"]); print(f"{r['t']}: left out, {ex}"); continue
        except Exception as ex:
            failed.append(r["t"]); print(f"{r['t']}: FAILED {ex}", file=sys.stderr); continue
        finally: time.sleep(pause)
        # a history on another day, or one far from the screener (e.g. a split not yet adjusted), proves nothing;
        # a point or two apart is a dividend, which the screener adjusts for and the history does not
        if x["date"] != day or abs(x["chg"] - r["chg"]) > 3: off.append(r["t"]); continue
        if passes(x):
            items.append({"t": r["t"], "n": r["n"], "sector": r["sector"], "cap": int(r["cap"]),
                          **{k: x[k] for k in ("close", "chg", "vol", "rvol", "pos", "hi52", "flags")}})
    return sorted(items, key=lambda i: -i["rvol"]), cand, failed, off

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--force", action="store_true", help="read the session again even if it is stored")
    a = ap.parse_args()
    fv = module("fetch_volume")
    vol = json.load(open(VOLUME, encoding="utf-8")); day = vol["date"]
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    if old.get("date") == day and old.get("rule") == RULE and not a.force:
        print(f"{day}: already stored ({len(old['items'])} stocks)"); return
    kept = f"kept the list of {old['date']}" if old.get("date") else "no list yet"
    rows = screener(fv.num)
    ok, why = same_session(rows, vol)
    if not ok:
        problem(f"Stocks up on heavy volume: the screener is not on the {day} session ({why}, {len(rows)} rows); {kept}.")
        return
    items, cand, failed, off = select(rows, day, lambda t: fv.analyse(t, "stock", fv.fetch(t, "stocks")))
    if len(failed) > MAX_FAILED * len(cand):
        problem(f"Stocks up on heavy volume: {len(failed)} of {len(cand)} price histories failed for {day}; {kept}.")
        return
    out = {"date": day, "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "source": "Nasdaq", "rule": RULE,
           "screened": len(rows), "candidates": len(cand), "failed": failed, "left_out": off, "items": items}
    os.makedirs(HIST, exist_ok=True)
    for path in (OUT, os.path.join(HIST, f"{day}.json")):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, separators=(",", ":")); f.write("\n")
    os.makedirs(WORK, exist_ok=True); open(os.path.join(WORK, "movers_changed"), "w").write("1")
    print(f"{day}: {len(rows)} stocks screened, {len(cand)} candidates, {len(items)} up on heavy volume, failed {failed}, left out {off}")

if __name__ == "__main__":
    main()
