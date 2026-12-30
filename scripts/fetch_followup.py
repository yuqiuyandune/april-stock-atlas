"""What happened after the heavy-volume days -> data/movers_track.json (the homepage's "After the volume" box).

Reads the stored lists (data/movers_hist/<date>.json, written by fetch_movers.py) of the WINDOW sessions before the latest one and
one price history per stock (same reader as fetch_volume.py). A stock listed more than once is followed from its first
listing in the window. Everything is measured on closing prices:

  since     % from the heavy-volume day's close to the last close; spy = the same for SPY
  state     hold: last close at or above the heavy-volume day's close; back: below it, but not below that day's low; low: below that day's low
  sell      the first later session that closed down on SELL_RVOL x volume or more
  held      kept: after such a session, no close below the heavy-volume day's low since the heavy-volume day, and CONFIRM sessions have
            passed; watch: the same, but fewer sessions have passed; none otherwise
  drop      the latest later session down DROP % or more on DROP_RVOL x volume

A record of what happened, not a signal: in 10 years of large caps the "held" stocks did slightly better, within the margin of error.
Runs once per session (after fetch_movers.py); if too many histories fail, the previous file stays.

    python3 -I scripts/fetch_followup.py [--force]
Standard library only.
"""
import argparse, datetime as dt, importlib.util, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
HIST = os.path.join(ROOT, "data", "movers_hist")
OUT = os.path.join(ROOT, "data", "movers_track.json")
WORK = os.path.join(ROOT, "work")
RULE = {"window": 10, "sell_rvol": 1.5, "confirm": 3, "drop": 3.0, "drop_rvol": 2.0}
MAX_FAILED = 0.3

def problem(text):
    os.makedirs(WORK, exist_ok=True)
    with open(os.path.join(WORK, "movers_problems.md"), "a", encoding="utf-8") as f: f.write(text + "\n")
    print(text, file=sys.stderr)

def lists(before, sessions):
    """the stored lists of the last RULE["window"] sessions before `before`, oldest first"""
    win = [d for d in sessions if d < before][-RULE["window"]:]
    out = []
    for d in win:
        p = os.path.join(HIST, f"{d}.json")
        if os.path.exists(p): out.append(json.load(open(p, encoding="utf-8")))
    return out, win

def picks(ls):
    out = {}
    for m in ls:
        for i in m["items"]:
            if i["t"] in out: out[i["t"]]["times"] += 1
            else: out[i["t"]] = {"t": i["t"], "n": i["n"], "day": m["date"], "chg": i["chg"], "rvol": i["rvol"], "times": 1}
    return list(out.values())

def follow(p, rows, spy, day):
    """rows, spy: fetch_volume.fetch() results, [(date, open, high, low, close, volume)]"""
    rows = [r for r in rows if r[0] <= day]; dates = [r[0] for r in rows]
    if dates[-1] != day: raise ValueError(f"history ends {dates[-1]}, not {day}")
    s = dates.index(p["day"])     # ValueError when the day is missing
    low, close = rows[s][3], rows[s][4]
    def rv(k):
        a = sum(r[5] for r in rows[k - 20:k]) / 20
        return rows[k][5] / a if a else 0
    def ch(k): return (rows[k][4] / rows[k - 1][4] - 1) * 100
    after = range(s + 1, len(rows)); last = rows[-1][4]
    sell = next((k for k in after if rv(k) >= RULE["sell_rvol"] and ch(k) < 0), None)
    drops = [k for k in after if rv(k) >= RULE["drop_rvol"] and ch(k) <= -RULE["drop"]]
    held = None
    if sell is not None and min(rows[k][4] for k in after) >= low:
        held = "kept" if len(rows) - 1 - sell >= RULE["confirm"] else "watch"
    sp = {r[0]: r[4] for r in spy}
    return {**p, "close0": close, "low0": low, "close": last, "since": round((last / close - 1) * 100, 2),
            "spy": round((sp[day] / sp[p["day"]] - 1) * 100, 2), "sessions": len(rows) - 1 - s,
            "state": "hold" if last >= close else "back" if last >= low else "low", "held": held,
            "sell": {"date": dates[sell], "rvol": round(rv(sell), 2), "chg": round(ch(sell), 2), "ago": len(rows) - 1 - sell} if sell is not None else None,
            "drop": dates[drops[-1]] if drops else None,
            "jump": max((abs(ch(k)) for k in after), default=0)}

def build(day, fetch, pause=0.4):
    """-> the file's content, or None when there is nothing to follow or too much failed"""
    spy = [r for r in fetch("SPY", "etf") if r[0] <= day]
    if spy[-1][0] != day: problem(f"After the volume: SPY's history ends {spy[-1][0]}, not {day}; kept the previous box."); return None
    ls, win = lists(day, [r[0] for r in spy])
    ps = picks(ls)
    if not ps: print(f"{day}: no stored list in the window"); return None
    items, failed = [], []
    for p in ps:
        try: items.append(follow(p, fetch(p["t"], "stocks"), spy, day))
        except Exception as ex: failed.append(p["t"]); print(f"{p['t']}: FAILED {ex}", file=sys.stderr)
        time.sleep(pause)
    if len(failed) > MAX_FAILED * len(ps):
        problem(f"After the volume: {len(failed)} of {len(ps)} price histories failed for {day} ({', '.join(failed)}); kept the previous box."); return None
    # a real collapse and a split the source has not adjusted yet look alike: show it, and ask for a look
    odd = [i["t"] for i in items if i.pop("jump") >= 45]
    if odd: problem(f"After the volume, {day}: one-day moves of 45% or more in {', '.join(odd)}; check for an unadjusted split.")
    return {"date": day, "generated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "source": "Nasdaq", "rule": RULE,
            "since": ls[0]["date"], "complete": ls[0]["date"] == win[0], "failed": failed,
            "items": sorted(items, key=lambda i: -i["since"])}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--force", action="store_true"); a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("fetch_volume", os.path.join(HERE, "fetch_volume.py"))
    fv = importlib.util.module_from_spec(spec); spec.loader.exec_module(fv)
    day = json.load(open(os.path.join(ROOT, "data", "volume.json"), encoding="utf-8"))["date"]
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    if old.get("date") == day and old.get("rule") == RULE and not a.force: print(f"{day}: already stored"); return
    out = build(day, fv.fetch)
    if not out: return
    with open(OUT, "w", encoding="utf-8") as f: json.dump(out, f, ensure_ascii=False, separators=(",", ":")); f.write("\n")
    os.makedirs(WORK, exist_ok=True); open(os.path.join(WORK, "track_changed"), "w").write("1")
    print(f"{day}: {len(out['items'])} stocks followed since {out['since']}, failed {out['failed']}")
    for i in out["items"]: print(f"  {i['t']:6s} {i['day']} {i['since']:+7.2f}% SPY {i['spy']:+.2f}% {i['state']} held={i['held']} sell={i['sell']} drop={i['drop']}")

if __name__ == "__main__":
    main()
