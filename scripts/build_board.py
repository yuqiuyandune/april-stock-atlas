"""The daily sector trend board at the top of the homepage (/): April's own reading of the market by her trading rules.

Data: data/board/latest.json, written after every US close by April's daily routine (prices read from her computer,
then committed here; .github/workflows/board.yml rebuilds and deploys the site on that push). Shape:
  {"rows":[{ticker,name,group,date,close,chg1d,chg1m,vs50,ma50dir,vs200,ma200dir,state,obv,udvol}],
   "market":{date,spy,ma5w,ma5wdir,state,turnUp,vs5w},
   "mac":[{item,value,change,light,meaning}],
   "notes":{asof,long,short,watch,avoid, optional en:{asof,long,short,watch,avoid}, optional tw:{...}},
   "levels":[{ticker,name,buyLo,buyHi,stop,trimLo,trimHi,onBuy,onStop,onTrim}] (optional; buyLo/buyHi null = not buying)}
Optional per level: grade A/B/C and gradeWhy (one Chinese sentence); when missing they are computed here from rows by the same rule:
  C = below the 200-day, OBV falling, U/D < 0.9; then B- (distribution) = OBV falling and U/D < 0.8, wherever the price is;
  A = above a rising 200-day, OBV not falling, U/D >= 1; otherwise B. B- is priority 3 at most.
Priority (optional priority 1/2/3, priorityWhy, rr, role, priorityOverride, overrideWhy; computed here when missing):
  only levels with a buy zone and grade not C; rr = (trimLo - buy-zone mid) / (mid - stop); 1 = A and rr >= 2, or B and rr >= 3 and a
  defensive sector or in trend; 2 = rr >= 2; 3 = the rest. priorityOverride (April's own) wins. Of several in the buy zone only the
  highest priority is "today's action", the others are backups; stops and trims are always actions.
Levels against the close: close < stop = stop hit; close >= trimLo = in the trim zone; buyLo <= close <= buyHi = in the buy zone.
Values of state / direction / obv / group / light are the fixed Chinese words of the rules below; they are translated here.
The notes are April's personal learning record, shown with a "not investment advice" line.

    box(E, tri) -> html of the whole section ("" when there is no data)
"""
import os, json

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PATH = os.path.join(ROOT, "data", "board", "latest.json")
LANGS = ("zh", "tw", "en")

STATE = {"趋势": ("趋势", "趨勢", "Trend"), "箱体": ("箱体", "箱體", "Range"), "反弹": ("反弹", "反彈", "Rebound"),
         "进攻": ("进攻", "進攻", "Offense"), "防守": ("防守", "防守", "Defense"), "震荡": ("震荡", "震盪", "Choppy")}
DIR = {"向上": ("向上", "向上", "rising"), "向下": ("向下", "向下", "falling"), "走平": ("走平", "走平", "flat"),
       "上升": ("上升", "上升", "rising"), "下降": ("下降", "下降", "falling")}
GROUP = {"指数": ("指数", "指數", "Index"), "进攻": ("进攻", "進攻", "Offense"), "防守": ("防守", "防守", "Defense")}
NAME = {"标普500": ("標普500", "S&P 500"), "纳指100": ("納指100", "Nasdaq 100"), "标普等权": ("標普等權", "S&P equal weight"),
        "小盘股": ("小型股", "Small caps"), "科技": ("科技", "Technology"), "半导体": ("半導體", "Semiconductors"), "软件": ("軟體", "Software"),
        "通信": ("通訊", "Communication"), "非必需消费": ("非必需消費", "Discretionary"), "金融": ("金融", "Financials"),
        "地区银行": ("區域銀行", "Regional banks"), "工业": ("工業", "Industrials"), "材料": ("原物料", "Materials"), "能源": ("能源", "Energy"),
        "医疗": ("醫療", "Health care"), "必需消费": ("必需消費", "Staples"), "公用事业": ("公用事業", "Utilities"), "地产": ("房地產", "Real estate")}
MAC = {"10 年期美债收益率": ("10 年期美債殖利率", "10-year Treasury yield"), "美元指数": ("美元指數", "US dollar index"),
       "信用：高收益债 ÷ 国债（HYG/IEF）": ("信用：高收益債 ÷ 公債（HYG/IEF）", "Credit: high yield ÷ Treasuries (HYG/IEF)"),
       "进攻 ÷ 防守（XLY/XLP）": ("進攻 ÷ 防守（XLY/XLP）", "Offense ÷ defense (XLY/XLP)"),
       "利率上行，压估值": ("利率上行，壓估值", "Rates rising, a weight on valuations"), "利率下行，对股票友好": ("利率下行，對股票友好", "Rates falling, friendly to stocks"),
       "变化不大": ("變化不大", "Little change"), "美元走强，资金收紧": ("美元走強，資金收緊", "Dollar stronger, money tighter"),
       "美元走弱，资金宽松": ("美元走弱，資金寬鬆", "Dollar weaker, money easier"), "没有明显方向": ("沒有明顯方向", "No clear direction"),
       "信用市场放心，风险偏好在": ("信用市場放心，風險偏好在", "Credit is calm, risk appetite is there"),
       "信用在变差，资金躲进国债": ("信用在變差，資金躲進公債", "Credit is worsening, money hiding in Treasuries"),
       "进攻板块占上风": ("進攻板塊佔上風", "Offensive sectors lead"), "防守板块占上风": ("防守板塊佔上風", "Defensive sectors lead")}
LIGHT = {"红": "bad", "黄": "warn", "绿": "ok"}
LIGHT_T = {"红": ("红灯", "紅燈", "red"), "黄": ("黄灯", "黃燈", "amber"), "绿": ("绿灯", "綠燈", "green")}
STC = {"趋势": "ok", "箱体": "warn", "反弹": "bad", "进攻": "ok", "震荡": "warn", "防守": "bad"}

T = {
    "zh": {"sbN": "股债对照：股跌债涨是正常避险（黄灯），股债同跌是危险（红灯）。按 1 个月涨跌 ±1% 判断。", "pri": "优先级：计划是 April 自己定的，不是每个都要买；几个同时进入低吸区时，只做优先级最高的那个，其余是备选。", "pL": "优先级", "rr": "盈亏比", "mine": "April 自己设的", "role": {"act": "今天的动作", "alt": "备选"}, "gr": "等级：A 触发低吸可正常仓位；B 只用半仓、等确认；B- 派发中（OBV 下降且 U/D 低于 0.8），要等 OBV 拐头向上才半仓买，优先级最多 3；C 不做低吸，只看止损和站回价。", "grW": {"above": "200 日线上", "below": "200 日线下", "up": "且向上", "nup": "但没向上", "obvD": "OBV 下降", "obvN": "OBV 不降"}, "lv": "关键价位：到了就按计划做", "lvP": "按最新收盘对照：跌破止损、到减仓区、进入低吸区的排在最前。", "lvTh": ["代码", "现在", "收盘", "低吸区", "止损", "减仓区"], "lvS": {"stop": "跌破止损", "trim": "到减仓区", "buy": "进入低吸区", "": "未触发"}, "noBuy": "不买", "plan": "计划",
           "lbl": "每日板块趋势看板", "h": "大盘{m}，{n} 个指数和板块里：趋势 {a}、箱体 {b}、反弹 {c}",
           "sell": "卖方主导（OBV 下降、上涨量不到下跌量的 0.8 倍）的有 {s} 个。", "asof": "数据日期 {d}",
           "mk": "大盘（SPY 周线）", "spy": "SPY 周收盘", "ma5": "5 周线", "vs5": "离 5 周线", "turn": "本周拐头价",
           "mkN": "周五收盘才算定。拐头价：本周收盘高过它，5 周线才会向上拐。",
           "act": "今天怎么做", "dis": "April 按自己的交易系统写的个人学习记录，不构成投资建议。",
           "map": "趋势地图：离 200 日线多远", "lg": ["趋势（线上 3% 以上且线向上）", "箱体（贴着 200 日线）", "反弹（线下 3% 以上）", "灰条：到 50 日线的距离"],
           "zero": "200 日线", "tbl": "明细", "th": ["代码", "名称", "状态", "离 200 日", "200 日方向", "离 50 日", "OBV", "U/D 量", "1 个月"],
           "tblN": "U/D 量：最近 50 天上涨日成交量 ÷ 下跌日成交量，大于 1 是买方多。OBV：最近 20 天能量潮的方向。",
           "mac": "宏观红绿灯", "rules": "状态怎么判断",
           "r": ["大盘：SPY 周收盘在 5 周线上且 5 周线向上是进攻，都在下面是防守，其余是震荡。",
                 "板块：高出 200 日线 3% 以上且 200 日线向上是趋势；低于 200 日线 3% 以上是反弹；中间是箱体。均线都用 SMA，看收盘价。",
                 "红绿灯：10 年期美债 1 个月升 0.25 个百分点以上为红；美元指数 1 个月涨 2% 以上为红；两个比值低于自己 50 日均线 1% 以上为红，高出 1% 以上为绿。"],
           "only": ""},
    "tw": {"sbN": "股債對照：股跌債漲是正常避險（黃燈），股債同跌是危險（紅燈）。按 1 個月漲跌 ±1% 判斷。", "pri": "優先級：計畫是 April 自己定的，不是每個都要買；幾個同時進入低吸區時，只做優先級最高的那個，其餘是備選。", "pL": "優先級", "rr": "盈虧比", "mine": "April 自己設的", "role": {"act": "今天的動作", "alt": "備選"}, "gr": "等級：A 觸發低吸可正常部位；B 只用半倉、等確認；B- 派發中（OBV 下降且 U/D 低於 0.8），要等 OBV 拐頭向上才半倉買，優先級最多 3；C 不做低吸，只看停損和站回價。", "grW": {"above": "200 日線上", "below": "200 日線下", "up": "且向上", "nup": "但沒向上", "obvD": "OBV 下降", "obvN": "OBV 不降"}, "lv": "關鍵價位：到了就按計畫做", "lvP": "按最新收盤對照：跌破停損、到減碼區、進入低吸區的排在最前。", "lvTh": ["代碼", "現在", "收盤", "低吸區", "停損", "減碼區"], "lvS": {"stop": "跌破停損", "trim": "到減碼區", "buy": "進入低吸區", "": "未觸發"}, "noBuy": "不買", "plan": "計畫",
           "lbl": "每日板塊趨勢看板", "h": "大盤{m}，{n} 個指數和板塊裡：趨勢 {a}、箱體 {b}、反彈 {c}",
           "sell": "賣方主導（OBV 下降、上漲量不到下跌量的 0.8 倍）的有 {s} 個。", "asof": "資料日期 {d}",
           "mk": "大盤（SPY 週線）", "spy": "SPY 週收盤", "ma5": "5 週線", "vs5": "離 5 週線", "turn": "本週拐頭價",
           "mkN": "週五收盤才算定。拐頭價：本週收盤高過它，5 週線才會向上拐。",
           "act": "今天怎麼做", "dis": "April 按自己的交易系統寫的個人學習紀錄，不構成投資建議。",
           "map": "趨勢地圖：離 200 日線多遠", "lg": ["趨勢（線上 3% 以上且線向上）", "箱體（貼著 200 日線）", "反彈（線下 3% 以上）", "灰條：到 50 日線的距離"],
           "zero": "200 日線", "tbl": "明細", "th": ["代碼", "名稱", "狀態", "離 200 日", "200 日方向", "離 50 日", "OBV", "U/D 量", "1 個月"],
           "tblN": "U/D 量：最近 50 天上漲日成交量 ÷ 下跌日成交量，大於 1 是買方多。OBV：最近 20 天能量潮的方向。",
           "mac": "總經紅綠燈", "rules": "狀態怎麼判斷",
           "r": ["大盤：SPY 週收盤在 5 週線上且 5 週線向上是進攻，都在下面是防守，其餘是震盪。",
                 "板塊：高出 200 日線 3% 以上且 200 日線向上是趨勢；低於 200 日線 3% 以上是反彈；中間是箱體。均線都用 SMA，看收盤價。",
                 "紅綠燈：10 年期美債 1 個月升 0.25 個百分點以上為紅；美元指數 1 個月漲 2% 以上為紅；兩個比值低於自己 50 日均線 1% 以上為紅，高出 1% 以上為綠。"],
           "only": ""},
    "en": {"sbN": "Stocks vs bonds: stocks down with bonds up is a normal flight to safety (amber); both falling is danger (red). Judged on 1-month moves of ±1%.", "pri": "Priority: these are April's own plans, not a list to buy. When several reach their buy zones together, only the top priority is acted on; the rest are backups.", "pL": "Priority", "rr": "reward/risk", "mine": "set by April", "role": {"act": "Today's action", "alt": "Backup"}, "gr": "Grades: A, a buy-zone trigger can take a normal position; B, half size and wait for confirmation; B-, distribution (OBV falling, U/D under 0.8): half size only after OBV turns up, priority 3 at most; C, no dip buying, only the stop and the reclaim price matter.", "grW": {"above": "above the 200-day", "below": "below the 200-day", "up": "and rising", "nup": "but not rising", "obvD": "OBV falling", "obvN": "OBV not falling"}, "lv": "Key levels: act on the plan when price gets there", "lvP": "Checked against the latest close: stop hit, trim zone and buy zone come first.", "lvTh": ["Ticker", "Now", "Close", "Buy zone", "Stop", "Trim zone"], "lvS": {"stop": "Stop hit", "trim": "Trim zone", "buy": "Buy zone", "": "No trigger"}, "noBuy": "not buying", "plan": "Plan",
           "lbl": "Daily sector trend board", "h": "Market: {m}. Of {n} indexes and sectors: {a} trend, {b} range, {c} rebound",
           "sell": "{s} are seller-led (OBV falling, up-day volume under 0.8x down-day volume).", "asof": "Data as of {d}",
           "mk": "Market (SPY, weekly)", "spy": "SPY weekly close", "ma5": "5-week SMA", "vs5": "From the 5-week SMA", "turn": "Turn-up price this week",
           "mkN": "Final at Friday's close. Turn-up price: a weekly close above it turns the 5-week SMA up.",
           "act": "What I do today", "dis": "April's personal learning notes by her own trading rules. Not investment advice.",
           "map": "Trend map: distance from the 200-day SMA", "lg": ["Trend (3%+ above a rising line)", "Range (near the 200-day)", "Rebound (3%+ below)", "Grey bar: to the 50-day"],
           "zero": "200-day", "tbl": "Details", "th": ["Ticker", "Name", "State", "vs 200-day", "200-day", "vs 50-day", "OBV", "U/D vol", "1 month"],
           "tblN": "U/D vol: up-day volume ÷ down-day volume over 50 days; above 1 means buyers lead. OBV: direction of on-balance volume over 20 days.",
           "mac": "Macro lights", "rules": "How the states are set",
           "r": ["Market: a SPY weekly close above a rising 5-week SMA is offense, below a falling one is defense, anything else is choppy.",
                 "Sectors: 3%+ above a rising 200-day SMA is trend; 3%+ below the 200-day is rebound; in between is range. Simple moving averages of closes.",
                 "Lights: red when the 10-year yield rose 0.25 pt+ in a month, the dollar index rose 2%+ in a month, or a ratio is 1%+ below its 50-day average; green when a ratio is 1%+ above it."],
           "only": "(Chinese only) "},
}

CSS = """
.bd{display:flex;flex-direction:column;gap:16px}
.bd .h2{font-size:clamp(20px,2.4vw,24px)}
.bd-sub{color:var(--muted);font-size:14.5px;margin:2px 0 0;line-height:1.6}
.bd-top{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.7fr);gap:16px}
.bd-card{background:var(--surface-2);border:1px solid var(--line);border-radius:14px;padding:16px 18px;min-width:0}
.bd-card h3{margin:0 0 8px;font-size:14px;font-weight:700;color:var(--muted);font-family:var(--body)}
.bd-big{font:700 38px/1.1 var(--display);margin:2px 0 10px}
.bd .ok{color:#0b7a52}.bd .bad{color:#c0362c}.bd .warn{color:#a86b00}
.bd dl{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;margin:0;font-size:14px}.bd dt{color:var(--muted)}.bd dd{margin:0}
.bd-note{color:var(--muted);font-size:12.5px;line-height:1.55;margin:10px 0 0}
.bd-act p{margin:0 0 9px;font-size:15px;line-height:1.65}
.bd-dis{display:inline-block;font-size:12.5px;font-weight:600;color:var(--muted);background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:3px 10px;margin-top:4px}
.bd-lg{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12.5px;color:var(--muted);margin:0 0 8px}
.bd-dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;vertical-align:-1px}
.bd-dot.ok,.bd-pt.ok{background:#0b7a52}.bd-dot.warn,.bd-pt.warn{background:#d99a1e}.bd-dot.bad,.bd-pt.bad{background:#c0362c}
.bd-row{display:grid;grid-template-columns:9.5em minmax(0,1fr) 4em;align-items:center;height:26px;font-size:13px}
.bd-row .nm{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.bd-row .nm em{font-style:normal;color:var(--muted)}
.bd-row .v{text-align:right}
.bd-gh{font-size:12px;font-weight:700;color:var(--faint);letter-spacing:.06em;margin-top:8px;height:22px;line-height:22px}
.bd-trk{position:relative;height:100%}
.bd-zero{position:absolute;top:0;bottom:0;width:1px;background:var(--faint)}
.bd-bar{position:absolute;top:11px;height:4px;background:var(--line);border-radius:2px}
.bd-pt{position:absolute;top:7px;width:12px;height:12px;border-radius:50%;margin-left:-6px;border:2px solid var(--surface-2)}
.bd-ax{display:grid;grid-template-columns:9.5em minmax(0,1fr) 4em;font-size:11.5px;color:var(--faint);margin-top:4px}
.bd-ax .t{position:relative;height:16px}.bd-ax .t span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.bd-scroll{overflow-x:auto}
.bd table{border-collapse:collapse;width:100%;font-size:13.5px}
.bd th,.bd td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
.bd th:nth-child(-n+2),.bd td:nth-child(-n+2){text-align:left}.bd-lv th:nth-child(-n+2),.bd-lv td:nth-child(-n+2){text-align:left}.bd th{color:var(--muted);font-weight:600;font-size:12.5px}
.bd-lights{display:grid;grid-template-columns:repeat(auto-fit,minmax(14em,1fr));gap:14px}
.bd-lt{display:flex;gap:10px;align-items:flex-start;font-size:13px;color:var(--muted);line-height:1.5}
.bd-bulb{flex:none;width:14px;height:14px;border-radius:50%;margin-top:3px}
.bd-lt b{display:block;color:var(--ink);font-size:18px}.bd-lt span{display:block;color:var(--ink)}
.bd-lv td.pl{white-space:normal;text-align:left;color:var(--muted);font-size:13px;padding-top:0;line-height:1.55}
.bd-lv .lv-n{font-style:normal;color:var(--muted)}.bd-lv tr.hit td{border-bottom:0}.bd-tag{font-size:12px;font-weight:700;border-radius:999px;padding:2px 9px;white-space:nowrap}
.bd-tag.ok{background:color-mix(in srgb,#0b7a52 14%,transparent)}.bd-tag.bad{background:color-mix(in srgb,#c0362c 14%,transparent)}.bd-tag.warn{background:color-mix(in srgb,#d99a1e 18%,transparent)}.bd-tag.n{color:var(--faint)}
.bd-lv details{margin:0}.bd-lv details summary{font-weight:400;font-size:12.5px}
.bd-gr{display:inline-block;width:20px;height:20px;line-height:20px;text-align:center;border-radius:6px;font-size:12px;font-weight:800;color:#fff;margin-right:2px}
.bd-gr.gA{background:#0b7a52}.bd-gr.gB{background:#d99a1e}.bd-gr.gC{background:#c0362c}.bd-gr.gBm{background:#e0632a;width:auto;padding:0 4px}
.bd-p{display:inline-block;font-size:11.5px;font-weight:800;border:1.5px solid var(--line);border-radius:6px;padding:0 5px;line-height:17px;margin-right:2px;color:var(--muted)}.bd-p.p1{border-color:var(--accent);color:var(--accent)}
.bd-tag.role.act{background:var(--accent);color:#fff}.bd-tag.role.alt{background:var(--surface);border:1px solid var(--line);color:var(--muted)}.bd-meta{color:var(--ink)}
.bd details{font-size:13.5px;color:var(--muted)}.bd details summary{cursor:pointer;font-weight:600}.bd details p{margin:6px 0;line-height:1.6}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .bd .ok{color:#4fd69c}:root:not([data-theme=light]) .bd .bad{color:#ff8a80}:root:not([data-theme=light]) .bd .warn{color:#f0c060}}
@media (max-width:760px){.bd-top{grid-template-columns:1fr}.bd-row,.bd-ax{grid-template-columns:7.2em minmax(0,1fr) 3.6em}.bd-row .nm em{display:none}.bd-lv .lv-n{display:none}.bd-ax .t span.o{display:none}.bd-big{font-size:32px}}
"""


def load():
    if not os.path.exists(PATH): return None
    d = json.load(open(PATH, encoding="utf-8"))
    if not d.get("rows") or not d.get("market"): return None
    if isinstance(d["market"], list): d["market"] = d["market"][0]
    if isinstance(d.get("notes"), list): d["notes"] = d["notes"][0]
    return d


def li(l): return LANGS.index(l)
def tr(word, table, l):
    v = table.get(word)
    return word if not v else v[li(l)] if len(v) == 3 else (word if l == "zh" else v[li(l) - 1])
def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None
def pct(v):
    n = num(v)
    return "—" if n is None else f"{'+' if n > 0 else ''}{n:.1f}%"


def md(l, iso):
    a = (iso or "").split("-")
    if len(a) != 3: return iso or ""
    return f"{int(a[1])}月{int(a[2])}日" if l != "en" else f"{'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[int(a[1]) - 1]} {int(a[2])}"


def box(E, tri):
    d = load()
    if not d: return ""
    rows, m, mac, notes = d["rows"], d["market"], d.get("mac") or [], d.get("notes") or {}
    cnt = {s: sum(1 for r in rows if r.get("state") == s) for s in ("趋势", "箱体", "反弹")}
    sellers = sum(1 for r in rows if r.get("obv") == "下降" and (num(r.get("udvol")) or 9) < 0.8)
    date = max((r.get("date") or "" for r in rows), default=m.get("date", ""))
    order = {"指数": 0, "进攻": 1, "防守": 2}
    srt = sorted(rows, key=lambda r: (order.get(r.get("group"), 3), -(num(r.get("vs200")) or 0)))
    vals = [v for r in rows for v in (num(r.get("vs200")), num(r.get("vs50"))) if v is not None] or [0]
    lo = min(-5, (int(min(vals) - 2) // 5) * 5); hi = max(5, -((-int(max(vals) + 2)) // 5) * 5)
    x = lambda v: (v - lo) / (hi - lo) * 100

    def head(l):
        t = T[l]; ms = tr(m.get("state", ""), STATE, l)
        a = md(l, date)
        if notes.get("asof") and l == "zh": a = f'{a}（{E(notes["asof"])}）'
        elif (notes.get(l) or {}).get("asof"): a = f'{a} ({E(notes[l]["asof"])})'
        return (f'<div><p class="lbl">{t["lbl"]}</p><h2 class="h2">{E(t["h"].format(m=ms, n=len(rows), a=cnt["趋势"], b=cnt["箱体"], c=cnt["反弹"]))}</h2>'
                f'<p class="bd-sub">{E(t["sell"].format(s=sellers))} {t["asof"].format(d=a)}</p></div>')

    def market(l):
        t = T[l]; st = m.get("state", "")
        return (f'<h3>{t["mk"]}</h3><div class="bd-big {STC.get(st, "")}">{E(tr(st, STATE, l))}</div><dl>'
                f'<dt>{t["spy"]}</dt><dd class="num">{num(m.get("spy")) or 0:.2f}</dd>'
                f'<dt>{t["ma5"]}</dt><dd class="num">{num(m.get("ma5w")) or 0:.2f}，{E(tr(m.get("ma5wdir", ""), DIR, l))}</dd>'
                f'<dt>{t["vs5"]}</dt><dd class="num">{pct(m.get("vs5w"))}</dd>'
                f'<dt>{t["turn"]}</dt><dd class="num">{num(m.get("turnUp")) or 0:.2f}</dd></dl><p class="bd-note">{t["mkN"]}</p>').replace("，", ", " if l == "en" else "，")

    def act(l):
        t = T[l]; src = notes.get(l) if isinstance(notes.get(l), dict) else None
        pre = "" if src or l != "en" else t["only"]
        src = src or notes
        ps = "".join(f'<p>{E(src[k])}</p>' for k in ("long", "short", "watch", "avoid") if src.get(k))
        return f'<h3>{t["act"]} <small>{pre.strip()}</small></h3>{ps}<span class="bd-dis">{t["dis"]}</span>'

    def tmap(l):
        t = T[l]; out = [f'<h3>{t["map"]}</h3><p class="bd-lg">' + "".join(
            f'<span><i class="bd-dot {c}"></i>{s}</span>' for c, s in zip(("ok", "warn", "bad", ""), t["lg"])).replace('<i class="bd-dot "></i>', "") + "</p>"]
        for g in ("指数", "进攻", "防守"):
            out.append(f'<div class="bd-gh">{tr(g, GROUP, l)}</div>')
            for r in [r for r in srt if r.get("group") == g]:
                v2, v5 = num(r.get("vs200")) or 0, num(r.get("vs50")) or 0
                a, b = min(v2, v5), max(v2, v5)
                tip = f'{r["ticker"]} · {tr(r.get("state", ""), STATE, l)} · 200d {pct(v2)} · 50d {pct(v5)} · OBV {tr(r.get("obv", ""), DIR, l)} · U/D {num(r.get("udvol")) or 0:.2f}'
                out.append(f'<div class="bd-row" title="{E(tip)}"><div class="nm"><b>{E(r["ticker"])}</b> <em>{E(tr(r.get("name", ""), NAME, l))}</em></div>'
                           f'<div class="bd-trk"><div class="bd-zero" style="left:{x(0):.2f}%"></div><div class="bd-bar" style="left:{x(a):.2f}%;width:{x(b) - x(a):.2f}%"></div>'
                           f'<div class="bd-pt {STC.get(r.get("state"), "")}" style="left:{x(v2):.2f}%"></div></div><div class="v num">{pct(v2)}</div></div>')
        ticks = "".join(f'<span{" class=o" if v % 10 else ""} style="left:{x(v):.2f}%">{t["zero"] if v == 0 else ("+" if v > 0 else "") + str(v) + "%"}</span>' for v in range(lo, hi + 1, 5))
        out.append(f'<div class="bd-ax"><div></div><div class="t">{ticks}</div><div></div></div>')
        return "".join(out)

    def table(l):
        t = T[l]
        body = ""
        for r in srt:
            st, ud = r.get("state", ""), num(r.get("udvol"))
            udc = "bad" if ud is not None and ud < 0.8 else "ok" if ud is not None and ud >= 1 else ""
            body += (f'<tr><td><b>{E(r["ticker"])}</b></td><td>{E(tr(r.get("name", ""), NAME, l))}</td><td class="{STC.get(st, "")}">{E(tr(st, STATE, l))}</td>'
                     f'<td class="num">{pct(r.get("vs200"))}</td><td>{E(tr(r.get("ma200dir", ""), DIR, l))}</td><td class="num">{pct(r.get("vs50"))}</td>'
                     f'<td class="{"bad" if r.get("obv") == "下降" else ""}">{E(tr(r.get("obv", ""), DIR, l))}</td><td class="num {udc}">{"—" if ud is None else f"{ud:.2f}"}</td>'
                     f'<td class="num">{pct(r.get("chg1m"))}</td></tr>')
        return (f'<details><summary>{t["tbl"]}</summary><div class="bd-scroll"><table><thead><tr>' + "".join(f"<th>{h}</th>" for h in t["th"]) +
                f'</tr></thead><tbody>{body}</tbody></table></div><p class="bd-note">{t["tblN"]}</p></details>')

    def sb(l, r):
        """The stock-bond row (ticker TLT): item, change and meaning written from its fields for tw / en."""
        tc, sc, v2, ud = num(r.get("chg1m")), num(r.get("spyChg1m")), num(r.get("vs200")), num(r.get("udvol"))
        if l == "zh" or tc is None or sc is None: return None
        sd, bd = (-1 if sc <= -1 else 1 if sc >= 1 else 0), (-1 if tc <= -1 else 1 if tc >= 1 else 0)
        k = "both" if sd < 0 and bd < 0 else "hedge" if sd < 0 and bd > 0 else "rot" if sd > 0 and bd < 0 else "ok"
        if l == "tw":
            item = "股債對照：長債 TLT vs 標普 SPY"
            ch = f"1 個月 TLT {pct(tc)}、SPY {pct(sc)}" + (f"；TLT 離 200 日線 {pct(v2)}，OBV {tr(r.get('obv', ''), DIR, l)}，U/D {ud:.2f}" if v2 is not None and ud is not None else "")
            m = {"both": "股債同跌：危險，資金在撤出", "hedge": "股跌債漲：正常避險，資金躲進長債", "rot": "股漲債跌：資金從債市轉進股市", "ok": "股債沒有反向的壓力"}[k]
        else:
            item = "Stocks vs bonds: TLT vs SPY"
            ch = f"1 month: TLT {pct(tc)}, SPY {pct(sc)}" + (f"; TLT {pct(v2)} from its 200-day, OBV {tr(r.get('obv', ''), DIR, l)}, U/D {ud:.2f}" if v2 is not None and ud is not None else "")
            m = {"both": "Stocks and bonds both falling: danger, money is leaving", "hedge": "Stocks down, bonds up: a normal flight to safety",
                 "rot": "Stocks up, bonds down: money rotating from bonds to stocks", "ok": "No stress between stocks and bonds"}[k]
        return item, ch, m

    def lights(l):
        t = T[l]
        def row(r):
            x = sb(l, r) if r.get("ticker") == "TLT" else None
            return dict(r, item=x[0], change=x[1], meaning=x[2], _raw=1) if x else r
        items = "".join(f'<div class="bd-lt"><i class="bd-bulb bd-pt {LIGHT.get(r.get("light"), "")}" style="position:static;margin-left:0" aria-label="{tr(r.get("light"), LIGHT_T, l)}"></i>'
                        f'<div>{E(tr(r.get("item", ""), MAC, l))}<b class="num">{E(r.get("value", ""))}</b>{E(r.get("change", "") if l != "en" else r.get("change", "").replace("个百分点", "pt").replace("（1 个月）", " (1 month)").replace("（相对 50 日均线）", " vs 50-day avg"))}'
                        f'<span>{E(tr(r.get("meaning", ""), MAC, l))}</span></div></div>' for r in map(row, mac))
        if l == "tw": items = items.replace("个百分点", "個百分點").replace("个月", "個月").replace("（相对 50 日均线）", "（相對 50 日均線）")
        note = f'<p class="bd-note">{t["sbN"]}</p>' if any(r.get("ticker") == "TLT" for r in mac) else ""
        return f'<h3>{t["mac"]}</h3><div class="bd-lights">{items}</div>{note}' if mac else ""

    closes = {r.get("ticker"): num(r.get("close")) for r in rows}
    lv = []
    for v in d.get("levels") or []:
        if not isinstance(v, dict) or not v.get("ticker"): continue
        c = closes.get(v["ticker"]); stop, tlo, blo, bhi = (num(v.get(k)) for k in ("stop", "trimLo", "buyLo", "buyHi"))
        st = "" if c is None else "stop" if stop is not None and c < stop else "trim" if tlo is not None and c >= tlo else "buy" if blo is not None and bhi is not None and blo <= c <= bhi else ""
        lv.append((v, c, st))
    rowmap = {r.get("ticker"): r for r in rows}
    def grade(v):
        r = rowmap.get(v["ticker"]) or {}
        v2, ud, obv = num(r.get("vs200")), num(r.get("udvol")), r.get("obv")
        g = v.get("grade") if v.get("grade") in ("A", "B", "B-", "C") else None
        if not g and v2 is not None:
            g = "C" if v2 < 0 and obv == "下降" and ud is not None and ud < 0.9 else "B-" if obv == "下降" and ud is not None and ud < 0.8 else "A" if v2 > 0 and r.get("ma200dir") == "向上" and obv != "下降" and ud is not None and ud >= 1 else "B"
        return g, r
    rank = {"stop": 0, "trim": 1, "buy": 2, "": 3}
    lv = [(v, c, st) + grade(v) for v, c, st in lv]
    pri = {}
    for v, c, st, g, r in lv:
        blo, bhi, stop, tlo = (num(v.get(k)) for k in ("buyLo", "buyHi", "stop", "trimLo"))
        rr = num(v.get("rr"))
        if rr is None and None not in (blo, bhi, stop, tlo) and (blo + bhi) / 2 > stop: rr = (tlo - (blo + bhi) / 2) / ((blo + bhi) / 2 - stop)
        p = v.get("priorityOverride") if v.get("priorityOverride") in (1, 2, 3) else v.get("priority") if v.get("priority") in (1, 2, 3) else None
        if p is None and "priority" not in v and blo is not None and g == "B-": p = 3
        if p is None and "priority" not in v and blo is not None and g in ("A", "B") and rr is not None:
            p = 1 if (g == "A" and rr >= 2) or (g == "B" and rr >= 3 and (r.get("group") == "防守" or r.get("state") == "趋势")) else 2 if rr >= 2 else 3
        pri[v["ticker"]] = (p, rr)
    buys = [pri[v["ticker"]][0] or 9 for v, c, st, g, r in lv if st == "buy"]
    top = min(buys) if buys else None
    def role(v, st):
        if v.get("role") in ("今天的动作", "备选"): return "act" if v["role"] == "今天的动作" else "alt"
        if st in ("stop", "trim"): return "act"
        if st == "buy": return "act" if (pri[v["ticker"]][0] or 9) == top else "alt"
        return ""
    lv.sort(key=lambda z: (rank[z[2]], pri[z[0]["ticker"]][0] or 9, ["A", "B", "B-", "C", "?"].index(z[3] or "?")))

    def why(l, v, r):
        if l == "zh" and v.get("gradeWhy"): return v["gradeWhy"]
        w = T[l]["grW"]; v2, ud = num(r.get("vs200")), num(r.get("udvol"))
        if v2 is None: return v.get("gradeWhy") or ""
        sep = ", " if l == "en" else "，"
        parts = [w["above"] + ("" if l == "en" else "") + (" " if l == "en" else "") + (w["up"] if r.get("ma200dir") == "向上" else w["nup"]) if v2 > 0 else w["below"],
                 w["obvD"] if r.get("obv") == "下降" else w["obvN"], f"U/D {ud:.2f}" if ud is not None else ""]
        hot = {"zh": "过热+派发", "tw": "過熱+派發", "en": "Overheated and distributing"}[l] if v2 > 10 and r.get("obv") == "下降" else ""
        dist = {"zh": "派发中，等 OBV 拐头向上才买", "tw": "派發中，等 OBV 拐頭向上才買", "en": "distribution: buy only after OBV turns up"}[l] if (v.get("grade") or "") == "B-" or (not v.get("grade") and r.get("obv") == "下降" and ud is not None and ud < 0.8 and not (v2 < 0 and ud < 0.9)) else ""
        return sep.join(p for p in [hot] + parts + [dist] if p)

    def levels(l):
        if not lv: return ""
        t = T[l]; only = T[l]["only"].strip()
        def rng(a, b):
            a, b = num(a), num(b)
            if a is None and b is None: return None
            if a is None or b is None or a == b: return f"{a if a is not None else b:g}"
            return f"{a:g}–{b:g}"
        out = ""
        for v, c, st, g, r in lv:
            tag = {"stop": "bad", "trim": "warn", "buy": "ok", "": "n"}[st]
            p, rr = pri[v["ticker"]]; ro = role(v, st)
            meta = " · ".join(x for x in (f'{t["pL"]} {p}' if p else "", f'{t["rr"]} {rr:.1f}' if rr is not None else "",
                                           (t["mine"] + (f'：{v["overrideWhy"]}' if v.get("overrideWhy") and l != "en" else "")) if v.get("priorityOverride") in (1, 2, 3) else "",
                                           v.get("priorityWhy") if l == "zh" and v.get("priorityWhy") else "") if x)
            act = {"stop": v.get("onStop"), "trim": v.get("onTrim"), "buy": v.get("onBuy")}.get(st)
            plans = "".join(f"<p>{E(x)}</p>" for x in (v.get("onBuy"), v.get("onStop"), v.get("onTrim")) if x)
            out += (f'<tr class="hit"><td>{f'<span class="bd-gr g{g.replace("-", "m")}">{g}</span> ' if g else ""}{f'<span class="bd-p p{p}">P{p}</span> ' if p else ""}<b>{E(v["ticker"])}</b> <em class="lv-n">{E(tr(v.get("name", ""), NAME, l))}</em></td><td><span class="bd-tag {tag}">{t["lvS"][st]}</span>{f' <span class="bd-tag role {ro}">{t["role"][ro]}</span>' if ro else ""}</td><td class="num">{"—" if c is None else f"{c:.2f}"}</td>'
                    f'<td class="num">{rng(v.get("buyLo"), v.get("buyHi")) or t["noBuy"]}</td><td class="num">{rng(v.get("stop"), None) or "—"}</td>'
                    f'<td class="num">{rng(v.get("trimLo"), v.get("trimHi")) or "—"}</td></tr>'
                    f'<tr><td class="pl" colspan="6">' + (f'<b>{E(act)}</b><br>' if act else "") + (f'<span>{E(why(l, v, r))}</span>' if g else "") + (f'<br><span class="bd-meta">{E(meta)}</span>' if meta else "") +
                    (f'<details><summary>{t["plan"]}{(" · " + only) if only else ""}</summary>{plans}</details>' if plans else "") + "</td></tr>")
        return (f'<h3>{t["lv"]}</h3><p class="bd-note" style="margin:0 0 8px">{t["lvP"]} {t["gr"]} {t["pri"]}</p><div class="bd-scroll"><table class="bd-lv"><thead><tr>' +
                "".join(f"<th>{h}</th>" for h in t["lvTh"]) + f'</tr></thead><tbody>{out}</tbody></table></div><span class="bd-dis">{t["dis"]}</span>')

    def rules(l):
        t = T[l]
        return f'<details><summary>{t["rules"]}</summary>' + "".join(f"<p>{p}</p>" for p in t["r"]) + "</details>"

    return (f'<section class="box bd" id="board" aria-label="Sector trend board">{tri(head)}'
            f'<div class="bd-top"><div class="bd-card">{tri(market)}</div><div class="bd-card bd-act">{tri(act)}</div></div>'
            + (f'<div class="bd-card">{tri(levels)}</div>' if lv else "") + f'<div class="bd-card">{tri(tmap)}</div><div class="bd-card">{tri(lights)}</div>{tri(table)}{tri(rules)}</section>')
