"""The two daily boxes near the top of the homepage: insider trades filed on the latest day, and US stocks up on heavy volume.

  insiders  the latest file in data/days, effective trades only (same definition as /insider/): largest buys, largest sells
  movers    data/movers.json (scripts/fetch_movers.py), by relative volume; the first SHOW rows, the rest behind a toggle

A company in both boxes is marked in both. A mover whose officers or directors bought in the last BUY_DAYS days is marked too.
A volume spike had no edge of its own in April's backtest, so the box is worded as "find out why", never as a buy signal.

    box(days, h, pages) -> html ("" without data); h = the build_home module (its texts helpers), pages = tickers with a page
"""
import os, re, json, html, datetime as dt

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MOVERS = os.path.join(ROOT, "data", "movers.json")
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

def box(days, h, pages):
    if not days: return ""
    mv = load(); day = max(days, key=lambda d: d["date"])
    up = {key(i["t"]) for i in mv["items"]} if mv and mv["date"] == day["date"] else set()
    a = insider_box(day, up, h)
    b = movers_box(mv, days, h, pages) if mv else ""
    return f'<div class="pair">{a}{b}</div>' if a and b else a or b
