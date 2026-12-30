"""The two daily boxes near the top of the homepage: insider trades filed on the latest day, and US stocks up on heavy volume.

  insiders  the latest file in data/days, effective trades only (same definition as /insider/): largest buys, largest sells
  movers    data/movers.json (scripts/fetch_movers.py), by relative volume; the first SHOW rows, the rest behind a toggle

  track     data/movers_track.json (scripts/fetch_followup.py): what the stocks of the last 10 sessions' lists did since; full width below

A company in both boxes is marked in both. A mover whose officers or directors bought in the last BUY_DAYS days is marked too.
A volume spike had no edge of its own in April's backtest, so the box is worded as "find out why", never as a buy signal.

    box(days, h, pages) -> html ("" without data); h = the build_home module (its texts helpers), pages = tickers with a page
"""
import os, re, json, html, datetime as dt

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MOVERS = os.path.join(ROOT, "data", "movers.json")
TRACK = os.path.join(ROOT, "data", "movers_track.json")
SHOW, SHOW_INS, BUY_DAYS = 8, 5, 30
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

T = {
    "zh": {"insL": "每日内部人交易", "insH": "{d}申报：{b} 家有效买入，{s} 家有效卖出", "insAll": "全部 →",
           "insP": "只算高管和董事在公开市场的主动买卖，不含 10b5-1 计划、行权和缴税卖出。日期是向 SEC 申报的日子，成交通常早一两天。",
           "buy": "▲ 买入最多", "sell": "▼ 卖出最多", "noBuy": "这一天没有有效买入。", "noSell": "这一天没有有效卖出。", "ppl": "{n} 人", "sep": "、", "ins": "内部人",
           "mvL": "放量上涨", "mvH": "{d}：{n} 只股票放量上涨", "mvH0": "{d}：没有股票达到标准", "mvAll": "量价分析 →",
           "mvP": "这是值得去查原因的名单，不是买入信号。放量只说明有事发生，之后不一定继续涨。",
           "x": "{x} 倍量", "hi": "收在高位", "lo": "收在低位", "high52": "一年新高", "both": "当天也有内部人{k}", "kb": "买入", "ks": "卖出", "kbs": "买卖",
           "b30": "近 30 天内部人买入 {v}", "mvTag": "同日放量上涨", "why": "查新闻", "more": "再看 {n} 只",
           "rule": "标准：成交量至少是前 20 日均量的 {rvol} 倍，涨 {chg}% 以上，股价 {price} 美元以上，市值 {cap} 亿美元以上，成交额 {dollar} 万美元以上。按量的倍数排序。"},
    "tw": {"insL": "每日內部人交易", "insH": "{d}申報：{b} 家有效買入，{s} 家有效賣出", "insAll": "全部 →",
           "insP": "只算高管和董事在公開市場的主動買賣，不含 10b5-1 計畫、行權和繳稅賣出。日期是向 SEC 申報的日子，成交通常早一兩天。",
           "buy": "▲ 買入最多", "sell": "▼ 賣出最多", "noBuy": "這一天沒有有效買入。", "noSell": "這一天沒有有效賣出。", "ppl": "{n} 人", "sep": "、", "ins": "內部人",
           "mvL": "放量上漲", "mvH": "{d}：{n} 檔股票放量上漲", "mvH0": "{d}：沒有股票達到標準", "mvAll": "量價分析 →",
           "mvP": "這是值得去查原因的名單，不是買入訊號。放量只說明有事發生，之後不一定繼續漲。",
           "x": "{x} 倍量", "hi": "收在高位", "lo": "收在低位", "high52": "一年新高", "both": "當天也有內部人{k}", "kb": "買入", "ks": "賣出", "kbs": "買賣",
           "b30": "近 30 天內部人買入 {v}", "mvTag": "同日放量上漲", "why": "查新聞", "more": "再看 {n} 檔",
           "rule": "標準：成交量至少是前 20 日均量的 {rvol} 倍，漲 {chg}% 以上，股價 {price} 美元以上，市值 {cap} 億美元以上，成交額 {dollar} 萬美元以上。按量的倍數排序。"},
    "en": {"insL": "Daily insider trades", "insH": "Filed {d}: effective buying at {b} companies, selling at {s}", "insAll": "All →",
           "insP": "Officers' and directors' own open-market trades only: no 10b5-1 plans, option exercises or tax sales. The date is the SEC filing date; the trades are usually a day or two earlier.",
           "buy": "▲ Largest buys", "sell": "▼ Largest sells", "noBuy": "No effective buys that day.", "noSell": "No effective sells that day.", "ppl": "{n} people", "sep": ", ", "ins": "insider",
           "mvL": "Up on heavy volume", "mvH": "{d}: {n} stocks rose on heavy volume", "mvH0": "{d}: no stock met the rule", "mvAll": "Price and volume →",
           "mvP": "A list to look into, not a buy signal. Heavy volume only says something happened; the rise does not have to continue.",
           "x": "{x}x volume", "hi": "closed near the high", "lo": "closed near the low", "high52": "one-year high", "both": "insider {k} filed that day", "kb": "buying", "ks": "selling", "kbs": "buying and selling",
           "b30": "insiders bought {v} in 30 days", "mvTag": "up on heavy volume", "why": "News", "more": "{n} more",
           "rule": "Rule: volume at least {rvol} times the average of the previous 20 sessions, up {chg}% or more, price ${price}+, market value ${capM}M+, ${dollarM}M+ traded. Sorted by relative volume."},
}

TR = {
    "zh": {"lbl": "放量之后", "h": "{d}以来放量上涨的 {n} 只股票，现在怎样了", "date": "截至{d}收盘", "sum": "{a} 只高于放量日收盘价，{b} 只回落，{c} 只跌破放量日低点；{x} 只之后出现放量大跌。{w} 只跑赢同期标普 500。",
           "new": "名单从{d}开始记录，满 10 个交易日前会比较少。", "held": "◆ 有出货但守住（{k} 只守住，{w} 只观察中）", "none": "目前没有。", "rest": "其余股票",
           "up": "▲ 放量后上涨（{n} 只）", "dn": "▼ 放量后下跌（{n} 只）", "rose": "{d}放量涨 {c}%", "hold": "高于放量日收盘", "back": "回落", "low": "跌破放量日低点",
           "kept": "出货守住", "watch": "出货后第 {n} 天，观察中", "watch0": "刚出货，观察中", "sell": "{d} {x} 倍量，跌 {c}%", "sell0": "{d} {x} 倍量，跌不到 0.1%", "drop": "{d}放量大跌",
           "times": "上榜 {n} 次", "tail": "{n} 个交易日 · 同期标普 {s}%", "fail": "没拿到行情：{t}。",
           "rule": "只看最近 {window} 个交易日上榜的股票，涨跌从第一次上榜那天的收盘价算起。出货守住：之后有一天收跌，成交量至少是前 20 日均量的 {sell_rvol} 倍；从放量日到出货后第 {confirm} 个交易日，收盘价一直没跌破放量日的最低价，不满 {confirm} 天的算观察中。回落：低于放量日收盘价，但没跌破当天最低价。放量大跌：成交量至少 {drop_rvol} 倍，跌 {drop}% 以上。日线看不出是谁在卖，这是事后记录，不是买卖信号。"},
    "tw": {"lbl": "放量之後", "h": "{d}以來放量上漲的 {n} 檔股票，現在怎樣了", "date": "截至{d}收盤", "sum": "{a} 檔高於放量日收盤價，{b} 檔回落，{c} 檔跌破放量日低點；{x} 檔之後出現放量大跌。{w} 檔跑贏同期標普 500。",
           "new": "名單從{d}開始記錄，滿 10 個交易日前會比較少。", "held": "◆ 有出貨但守住（{k} 檔守住，{w} 檔觀察中）", "none": "目前沒有。", "rest": "其餘股票",
           "up": "▲ 放量後上漲（{n} 檔）", "dn": "▼ 放量後下跌（{n} 檔）", "rose": "{d}放量漲 {c}%", "hold": "高於放量日收盤", "back": "回落", "low": "跌破放量日低點",
           "kept": "出貨守住", "watch": "出貨後第 {n} 天，觀察中", "watch0": "剛出貨，觀察中", "sell": "{d} {x} 倍量，跌 {c}%", "sell0": "{d} {x} 倍量，跌不到 0.1%", "drop": "{d}放量大跌",
           "times": "上榜 {n} 次", "tail": "{n} 個交易日 · 同期標普 {s}%", "fail": "沒拿到行情：{t}。",
           "rule": "只看最近 {window} 個交易日上榜的股票，漲跌從第一次上榜那天的收盤價算起。出貨守住：之後有一天收跌，成交量至少是前 20 日均量的 {sell_rvol} 倍；從放量日到出貨後第 {confirm} 個交易日，收盤價一直沒跌破放量日的最低價，不滿 {confirm} 天的算觀察中。回落：低於放量日收盤價，但沒跌破當天最低價。放量大跌：成交量至少 {drop_rvol} 倍，跌 {drop}% 以上。日線看不出是誰在賣，這是事後記錄，不是買賣訊號。"},
    "en": {"lbl": "After the volume", "h": "{n} stocks rose on heavy volume since {d}: where they are now", "date": "Close of {d}", "sum": "Above the heavy-volume day's close: {a}. Below it: {b}. Below that day's low: {c}. Later fell hard on heavy volume: {x}. Ahead of the S&P 500 over the same days: {w}.",
           "new": "The record starts on {d}, so the list is short until 10 sessions have passed.", "held": "◆ Sold but held (held: {k}, watching: {w})", "none": "None right now.", "rest": "The others",
           "up": "▲ Up since ({n})", "dn": "▼ Down since ({n})", "rose": "up {c}% on {d}", "hold": "above that close", "back": "below that close", "low": "below that day's low",
           "kept": "sold but held", "watch": "day {n} after selling, watching", "watch0": "just sold, watching", "sell": "{d}: {x}x volume, down {c}%", "sell0": "{d}: {x}x volume, down under 0.1%", "drop": "heavy drop {d}",
           "times": "listed {n} times", "tail": "sessions: {n} · S&P 500 {s}%", "fail": "No prices for: {t}.",
           "rule": "Stocks listed in the last {window} sessions; moves count from the close of the first listing. Sold but held: a later down day on at least {sell_rvol} times the average volume of the 20 sessions before it, and no close below the heavy-volume day's low from that day through the {confirm}rd session after the selling; before that it is marked watching. Heavy drop: down {drop}% or more on at least {drop_rvol} times volume. Daily prices do not show who sold. This is a record, not a signal."},
}

CSS = """
.dy-p{color:var(--muted);font-size:13.5px;line-height:1.6;margin:0 0 6px}
.dy .h2{font-size:19px}
.dy-r{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 12px;padding:10px 0;border-top:1px solid var(--line);line-height:1.5}
.dy-r .a{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dy-r .a a,.dy-r .a b{font-weight:700;color:var(--ink);text-decoration:none}.dy-r .a a:hover{color:var(--accent)}
.dy-r .a em{font-style:normal;color:var(--muted);font-size:14px}
.dy-r .v{font-weight:700;text-align:right;white-space:nowrap}
.dy-r .c{grid-column:1/-1;display:flex;flex-wrap:wrap;align-items:center;gap:4px 6px;font-size:13px;color:var(--muted)}
.dy-r .c .nw{margin-left:auto;font-weight:600;text-decoration:none;padding:3px 0 3px 10px}
.dy details summary{cursor:pointer;color:var(--accent);font-size:14px;font-weight:700;padding:10px 0;border-top:1px solid var(--line)}
.dy .rule{color:var(--muted);font-size:12.5px;line-height:1.6;margin:0;padding-top:10px;border-top:1px solid var(--line)}
.dy .tk2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 28px}
.dy .hd{background:color-mix(in srgb,var(--accent) 6%,transparent);border-radius:12px;padding:4px 14px 8px;margin:10px 0 14px}.dy .hd .dy-r{align-content:start}
.dy .rest{font-weight:700;margin:14px 0 0;color:var(--muted);font-size:14px}.dy-r .tl{margin-left:auto}
.dy .chip.g{background:color-mix(in srgb,#0b7a52 14%,transparent);color:inherit}.dy .chip.r{background:color-mix(in srgb,#c0362c 14%,transparent);color:inherit}
@media (max-width:900px){.dy .tk2{grid-template-columns:minmax(0,1fr)}}
"""

def E(s): return html.escape(str(s))
def day_txt(iso, l):
    _, m, d = (int(x) for x in iso.split("-"))
    return f"{MON[m - 1]} {d}" if l == "en" else f"{m}月{d}日"

def load():
    if not os.path.exists(MOVERS): return None
    return json.load(open(MOVERS, encoding="utf-8"))

def key(t): return re.sub(r"[^A-Z0-9]", "", (t or "").upper())      # BRK.B in one source is BRK-B in another

def stock_name(n, short):
    """The screener's "Cars.com Inc. Common Stock" -> "Cars.com"."""
    n = re.split(r"\s+(?:class [a-z]\b|common (?:stock|shares?|units?)|ordinary shares?|american depositary|depositary (?:shares?|receipts?)|subordinate voting|new common|common new)", n, maxsplit=1, flags=re.I)[0]
    return short(n)

def who(people, l, h):
    rs = [r[("zh", "tw", "en").index(l)].replace("the ", "") for r in h.roles(people)]
    if len(people) == 1: rs = [r if r == "vice presidents" else r.rstrip("s") for r in rs] if l == "en" else rs
    rs = ["vice president" if r == "vice presidents" and len(people) == 1 else r for r in rs]
    txt = T[l]["sep"].join(rs) or T[l]["ins"]
    return txt if len(people) <= 1 else f'{T[l]["ppl"].format(n=len(people))} · {txt}'

def insider_box(day, up, h):
    cos = [c for c in day["companies"] if c.get("ticker")]
    buys = sorted((c for c in cos if c.get("eff_buy_usd", 0) > 0), key=lambda c: -c["eff_buy_usd"])
    sells = sorted((c for c in cos if c.get("eff_sell_usd", 0) > 0), key=lambda c: -c["eff_sell_usd"])
    if not buys and not sells: return ""
    def rows(cs, usd, people, cls, l):
        # the largest ones, plus any company that is also in the other box
        pick = cs[:SHOW_INS] + [c for c in cs[SHOW_INS:] if key(c["ticker"]) in up]
        return "".join(
            f'<div class="dy-r"><span class="a"><a href="/s/{E(c["ticker"])}.html">{E(c["ticker"])}</a> <em>{E(h.short_name(c["name"]))}</em></span>'
            f'<span class="v num {cls}">{h.money(c[usd])}</span><span class="c">{E(who(c.get(people) or [], l, h))}'
            + (f'<span class="chip on">{T[l]["mvTag"]}</span>' if key(c["ticker"]) in up else "") + '</span></div>' for c in pick)
    def one(l):
        t = T[l]
        return (f'<div class="box-h"><p class="lbl">{t["insL"]}</p><a href="/insider/">{t["insAll"]}</a></div>'
                f'<h2 class="h2">{t["insH"].format(d=day_txt(day["date"], l), b=len(buys), s=len(sells))}</h2><p class="dy-p">{t["insP"]}</p>'
                f'<div class="lh up">{t["buy"]}</div>{rows(buys, "eff_buy_usd", "buyers", "up", l) or "<p class=empty>" + t["noBuy"] + "</p>"}'
                f'<div class="lh dn">{t["sell"]}</div>{rows(sells, "eff_sell_usd", "sellers", "dn", l) or "<p class=empty>" + t["noSell"] + "</p>"}')
    return f'<section class="box dy" id="daily-insiders">{h.tri(one)}</section>'

def movers_box(mv, days, h, pages):
    items = mv["items"]; day = max(days, key=lambda d: d["date"])
    same = {key(c["ticker"]): c for c in day["companies"] if c.get("ticker")} if day["date"] == mv["date"] else {}
    since = (dt.date.fromisoformat(mv["date"]) - dt.timedelta(days=BUY_DAYS)).isoformat()
    b30 = {}
    for d in days:
        if since <= d["date"]:
            for c in d["companies"]: b30[key(c.get("ticker"))] = b30.get(key(c.get("ticker")), 0) + c.get("eff_buy_usd", 0)
    page = {key(p): p for p in pages}
    def row(i, l):
        t = T[l]; k = key(i["t"]); chips = []
        c = same.get(k, {}); b, s = c.get("eff_buy_usd", 0) > 0, c.get("eff_sell_usd", 0) > 0
        if b or s: chips.append(f'<span class="chip on">{t["both"].format(k=t["kbs" if b and s else "kb" if b else "ks"])}</span>')
        if b30.get(k, 0) > 0: chips.append(f'<span class="chip on">{t["b30"].format(v=h.money(b30[k]))}</span>')
        if i["pos"] >= 0.8: chips.append(f'<span class="chip tag">{t["hi"]}</span>')
        if i["pos"] <= 0.2: chips.append(f'<span class="chip tag">{t["lo"]}</span>')
        if "high52" in i["flags"]: chips.append(f'<span class="chip tag">{t["high52"]}</span>')
        tk = f'<a href="/s/{E(page[k])}.html">{E(i["t"])}</a>' if k in page else f'<b>{E(i["t"])}</b>'
        news = f'https://www.nasdaq.com/market-activity/stocks/{E(i["t"].lower())}/news-headlines'
        return (f'<div class="dy-r"><span class="a">{tk} <em>{E(stock_name(i["n"], h.short_name))}</em></span><span class="v num up">+{i["chg"]:.1f}%</span>'
                f'<span class="c"><b class="num">{t["x"].format(x=f"""{i["rvol"]:.1f}""")}</b>{"".join(chips)}'
                f'<a class="nw" href="{news}" target="_blank" rel="noopener" aria-label="{t["why"]} {E(i["t"])}">{t["why"]} ↗</a></span></div>')
    r = mv["rule"]
    nums = {"rvol": f'{r["rvol"]:g}', "chg": f'{r["chg"]:g}', "price": f'{r["price"]:g}', "cap": f'{r["cap"] / 1e8:g}', "dollar": f'{r["dollar"] / 1e4:g}',
            "capM": f'{r["cap"] / 1e6:g}', "dollarM": f'{r["dollar"] / 1e6:g}'}
    def one(l):
        t = T[l]; d = day_txt(mv["date"], l)
        head = t["mvH"].format(d=d, n=len(items)) if items else t["mvH0"].format(d=d)
        rest = items[SHOW:]
        return (f'<div class="box-h"><p class="lbl">{t["mvL"]}</p><a href="/market/volume/">{t["mvAll"]}</a></div><h2 class="h2">{head}</h2><p class="dy-p">{t["mvP"]}</p>'
                + "".join(row(i, l) for i in items[:SHOW])
                + (f'<details><summary>{t["more"].format(n=len(rest))}</summary>{"".join(row(i, l) for i in rest)}</details>' if rest else "")
                + f'<p class="rule">{t["rule"].format(**nums)}</p>')
    return f'<section class="box dy" id="daily-movers">{h.tri(one)}</section>'

def track_box(tr, h, pages):
    items = tr["items"]
    if not items: return ""
    page = {key(p): p for p in pages}
    held = sorted((i for i in items if i["held"]), key=lambda i: (i["held"] != "kept", -i["since"]))
    rest = [i for i in items if not i["held"]]
    ups = [i for i in rest if i["since"] >= 0]; dns = [i for i in rest if i["since"] < 0][::-1]
    def row(i, l):
        t = TR[l]; k = key(i["t"]); s = i["sell"]; chips = []
        def chip(c, x): chips.append(f'<span class="chip tag{c}">{x}</span>')
        if i["held"]:
            if i["held"] == "kept": chip(" g", t["kept"])
            else: chip("", t["watch"].format(n=s["ago"]) if s["ago"] else t["watch0"])
            chip("", t["sell" if s["chg"] <= -0.05 else "sell0"].format(d=day_txt(s["date"], l), x=f'{s["rvol"]:.1f}', c=f'{abs(s["chg"]):.1f}'))
        else: chip({"hold": " g", "back": "", "low": " r"}[i["state"]], t[i["state"]])
        if i["drop"] and not (i["held"] and i["drop"] == s["date"]): chip(" r", t["drop"].format(d=day_txt(i["drop"], l)))
        if i["times"] > 1: chip("", t["times"].format(n=i["times"]))
        nm = E(stock_name(i["n"], h.short_name))
        tk = f'<a href="/s/{E(page[k])}.html" title="{nm}">{E(i["t"])}</a>' if k in page else f'<b title="{nm}">{E(i["t"])}</b>'
        return (f'<div class="dy-r"><span class="a">{tk} <em>{t["rose"].format(d=day_txt(i["day"], l), c=f"""{i["chg"]:.1f}""")}</em></span>'
                f'<span class="v num {"up" if i["since"] >= 0 else "dn"}">{i["since"]:+.1f}%</span>'
                f'<span class="c">{"".join(chips)}<span class="tl num">{t["tail"].format(n=i["sessions"], s=f"""{i["spy"]:+.1f}""")}</span></span></div>')
    def col(l, k, cls, rs):
        more = f'<details><summary>{T[l]["more"].format(n=len(rs) - SHOW_INS)}</summary>{"".join(row(i, l) for i in rs[SHOW_INS:])}</details>' if len(rs) > SHOW_INS else ""
        return f'<div><div class="lh {cls}">{TR[l][k].format(n=len(rs))}</div>{"".join(row(i, l) for i in rs[:SHOW_INS])}{more}</div>'
    n = {s: sum(i["state"] == s for i in items) for s in ("hold", "back", "low")}
    def one(l):
        t = TR[l]; d0 = day_txt(tr["since"], l)
        text = t["sum"].format(a=n["hold"], b=n["back"], c=n["low"], x=sum(bool(i["drop"]) for i in items), w=sum(i["since"] > i["spy"] for i in items))
        if not tr["complete"]: text += (" " if l == "en" else "") + t["new"].format(d=d0)
        k = sum(i["held"] == "kept" for i in held)
        fail = t["fail"].format(t=E(", ".join(tr["failed"]))) + (" " if l == "en" else "") if tr["failed"] else ""
        return (f'<div class="box-h"><p class="lbl">{t["lbl"]}</p><span class="dy-p">{t["date"].format(d=day_txt(tr["date"], l))}</span></div>'
                f'<h2 class="h2">{t["h"].format(d=d0, n=len(items))}</h2><p class="dy-p">{text}</p>'
                f'<div class="hd"><div class="lh">{t["held"].format(k=k, w=len(held) - k)}</div>'
                + (f'<div class="tk2">{"".join(row(i, l) for i in held)}</div>' if held else f'<p class="dy-p">{t["none"]}</p>') + '</div>'
                + (f'<div class="rest">{t["rest"]}</div><div class="tk2">{col(l, "up", "up", ups)}{col(l, "dn", "dn", dns)}</div>' if rest else "")
                + f'<p class="rule">{fail}{t["rule"].format(**{a: f"{b:g}" for a, b in tr["rule"].items()})}</p>')
    return f'<section class="box dy" id="daily-track">{h.tri(one)}</section>'

def box(days, h, pages):
    if not days: return ""
    mv = load(); day = max(days, key=lambda d: d["date"])
    up = {key(i["t"]) for i in mv["items"]} if mv and mv["date"] == day["date"] else set()
    a = insider_box(day, up, h)
    b = movers_box(mv, days, h, pages) if mv else ""
    c = track_box(json.load(open(TRACK, encoding="utf-8")), h, pages) if os.path.exists(TRACK) else ""
    return (f'<div class="pair">{a}{b}</div>' if a and b else a or b) + c
