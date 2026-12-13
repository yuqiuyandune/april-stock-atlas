"""Dollar liquidity: the homepage box "美元流动性 / Dollar liquidity" and the page /market/liquidity/.

Reads data/liquidity.json (scripts/fetch_liquidity.py). The homepage box is plain HTML built here (one
sparkline as inline SVG); the page's charts are drawn in the browser from the same data (one small
renderer: lines, bars, stacked bars, a crosshair tooltip), so they follow the language switch.

    home_box() -> (html, css)        build(out, page) -> "market/liquidity/" or None
    card(l)    -> (title, summary) for the Market watch page, or None
Standard library only.
"""
import os, json, html

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "data", "liquidity.json")
LANGS = ("zh", "tw", "en")
LOC = {"zh": "zh-CN", "tw": "zh-TW", "en": "en"}
E = html.escape

def load():
    return json.load(open(DATA, encoding="utf-8")) if os.path.exists(DATA) else None

# ------------------------------------------------------------------ number formats ($ billions in)
def money(l, v, sign=False):
    if v is None: return "–"
    s = ("+" if v > 0 else "−" if v < 0 else "") if sign else ("−" if v < 0 else "")
    a = abs(v)
    if a < 0.05: return "$0" if l == "en" else "0"
    if l == "en":
        return f"{s}${a / 1000:.2f}T" if a >= 1000 else f"{s}${a:.1f}B" if a < 10 else f"{s}${a:.0f}B"
    yi = a * 10    # 1 billion = 10 亿
    tr, hm = ("兆", "億") if l == "tw" else ("万亿", "亿")
    return f"{s}{a / 1000:.2f} {tr}美元" if a >= 1000 else (f"{s}{yi:.0f} {hm}美元" if yi >= 10 or yi == 0 else f"{s}{yi:.1f} {hm}美元")

def bp(v, sign=True):
    if v is None: return "–"
    return (f"{'+' if v > 0 else '−' if v < 0 else ''}{abs(v):g}" if sign else f"{v:g}") + "bp"

def md(l, iso):
    a = (iso or "").split("-")
    if len(a) != 3: return iso or ""
    return f"{int(a[1])}月{int(a[2])}日" if l != "en" else f"{'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[int(a[1]) - 1]} {int(a[2])}"

def mdn(l, iso):   # short: 11/30
    a = (iso or "").split("-")
    return f"{int(a[1])}/{int(a[2])}" if len(a) == 3 else ""

# ------------------------------------------------------------------ text
T = {
    "zh": {"lbl": "美元流动性", "all": "图表和算法 →",
           "h": "净流动性约 {lv}，近 4 周 {c4}",
           "p": "美联储放出来的钱，扣掉趴在财政部账户（TGA）和逆回购里不动的部分，剩下的才在银行和市场里流动。下面是影响它的几项指标，按固定规则判断，每个交易日更新。",
           "st": {"ok": "正常", "watch": "留意", "alert": "紧张", "stale": "待更新"},
           "rmp": "准备金管理购买（RMP）", "rmpV": "{f}–{t} 计划买 {rmp}（上期 {prev}），另有再投资 {reinv}（只是到期再买，不增加准备金）",
           "rmpUp": "，规模在扩大", "rmpDown": "，规模在缩小",
           "bs": "美联储资产负债表", "bsV": "总资产 {a}，近 4 周 {a4}；银行准备金 {r}，近 4 周 {r4}",
           "tga": "财政部账户（TGA）", "tgaV": "{lv}，近 4 周 {c4}（上升会从银行抽走准备金，下降则把钱放回去）；近 3 个月最高 {mx}",
           "sofr": "SOFR − IORB 利差", "sofrV": "{bp}（SOFR {s}%，准备金利率 IORB {i}%），5 日平均 {a5}；近 20 日最高 {mx}（{mxd}）。持续为正说明回购市场缺钱",
           "srp": "常设回购（SRP）使用量", "srpV": "最新 {lv}；近 20 日最高 {mx}（{mxd}）。国内隔夜逆回购只剩 {rrp}，缓冲基本用完",
           "hy": "高收益债信用利差", "hyV": "{lv}，比半年低点 {chg}，近 1 个月 {c1}。流动性改善但利差继续走阔，说明问题在信用而不在资金",
           "asof": "截至 {d}",
           "src": "净流动性 = 美联储总资产 − TGA − 隔夜逆回购，是市场常用的口径，不是美联储的官方指标。数据：美联储 H.4.1、财政部每日报表、纽约联储；信用利差来自 ICE BofA（FRED）。只是公开数据的汇总，不构成投资建议。"},
    "tw": {"lbl": "美元流動性", "all": "圖表和算法 →",
           "h": "淨流動性約 {lv}，近 4 週 {c4}",
           "p": "聯準會放出來的錢，扣掉留在財政部帳戶（TGA）和逆回購裡不動的部分，剩下的才在銀行和市場裡流動。下面是影響它的幾項指標，按固定規則判斷，每個交易日更新。",
           "st": {"ok": "正常", "watch": "留意", "alert": "緊張", "stale": "待更新"},
           "rmp": "準備金管理購買（RMP）", "rmpV": "{f}–{t} 計畫買 {rmp}（上期 {prev}），另有再投資 {reinv}（只是到期再買，不增加準備金）",
           "rmpUp": "，規模在擴大", "rmpDown": "，規模在縮小",
           "bs": "聯準會資產負債表", "bsV": "總資產 {a}，近 4 週 {a4}；銀行準備金 {r}，近 4 週 {r4}",
           "tga": "財政部帳戶（TGA）", "tgaV": "{lv}，近 4 週 {c4}（上升會從銀行抽走準備金，下降則把錢放回去）；近 3 個月最高 {mx}",
           "sofr": "SOFR − IORB 利差", "sofrV": "{bp}（SOFR {s}%，準備金利率 IORB {i}%），5 日平均 {a5}；近 20 日最高 {mx}（{mxd}）。持續為正代表回購市場缺錢",
           "srp": "常設回購（SRP）使用量", "srpV": "最新 {lv}；近 20 日最高 {mx}（{mxd}）。國內隔夜逆回購只剩 {rrp}，緩衝基本用完",
           "hy": "高收益債信用利差", "hyV": "{lv}，比半年低點 {chg}，近 1 個月 {c1}。流動性改善但利差繼續擴大，代表問題在信用而不在資金",
           "asof": "截至 {d}",
           "src": "淨流動性 = 聯準會總資產 − TGA − 隔夜逆回購，是市場常用的口徑，不是聯準會的官方指標。資料：聯準會 H.4.1、財政部每日報表、紐約聯準銀行；信用利差來自 ICE BofA（FRED）。只是公開資料的彙總，不構成投資建議。"},
    "en": {"lbl": "Dollar liquidity", "all": "Charts and method →",
           "h": "Net liquidity about {lv}, {c4} in 4 weeks",
           "p": "The money the Fed has put into the system, minus what sits idle in the Treasury's account (TGA) and in reverse repos, is what is left to move through banks and markets. These readings drive it. Fixed rules, updated every trading day.",
           "st": {"ok": "Normal", "watch": "Watch", "alert": "Tight", "stale": "Needs update"},
           "rmp": "Reserve management purchases (RMP)", "rmpV": "{f}–{t}: {rmp} planned (previous {prev}), plus {reinv} of reinvestment (rollovers, no new reserves)",
           "rmpUp": ", pace rising", "rmpDown": ", pace falling",
           "bs": "Fed balance sheet", "bsV": "Total assets {a}, {a4} in 4 weeks; bank reserves {r}, {r4} in 4 weeks",
           "tga": "Treasury General Account (TGA)", "tgaV": "{lv}, {c4} in 4 weeks (a rise pulls reserves out of banks, a fall puts them back); 3-month high {mx}",
           "sofr": "SOFR minus IORB", "sofrV": "{bp} (SOFR {s}%, interest on reserves {i}%), 5-day average {a5}; 20-day high {mx} ({mxd}). Staying above zero means repo is short of cash",
           "srp": "Standing repo (SRP) use", "srpV": "Latest {lv}; 20-day high {mx} ({mxd}). Domestic overnight reverse repo is down to {rrp}: the buffer is used up",
           "hy": "High-yield credit spread", "hyV": "{lv}, {chg} from its 6-month low, {c1} in 1 month. If liquidity improves while spreads keep widening, the problem is credit, not funding",
           "asof": "As of {d}",
           "src": "Net liquidity = Fed total assets − TGA − overnight reverse repo, a common market measure, not an official Fed one. Data: Fed H.4.1, Daily Treasury Statement, New York Fed; credit spread from ICE BofA (FRED). A summary of public data, not investment advice."},
}

def rows(l, d):
    t, s = T[l], d["signals"]; out = []
    def row(k, v, st):
        out.append(f'<div class="rk"><b>{t[k]}</b><span>{E(v)}</span><em class="rs {st}">{t["st"][st]}</em></div>')
    if (r := s.get("rmp")):
        v = t["rmpV"].format(f=mdn(l, r["from"]), t=mdn(l, r["to"]), rmp=money(l, r["rmp"]), prev=money(l, r["prev"] or 0), reinv=money(l, r["reinv"]))
        row("rmp", v + (t["rmpUp"] if r["trend"] == "up" else t["rmpDown"] if r["trend"] == "down" else ""), r["state"])
    if (r := s.get("bs")):
        row("bs", t["bsV"].format(a=money(l, r["assets"]), a4=money(l, r["assets4w"], True), r=money(l, r["reserves"]), r4=money(l, r["reserves4w"], True)), r["state"])
    if (r := s.get("tga")):
        row("tga", t["tgaV"].format(lv=money(l, r["level"]), c4=money(l, r["chg4w"], True), mx=money(l, r["max"])), r["state"])
    if (r := s.get("sofr")):
        row("sofr", t["sofrV"].format(bp=bp(r["bp"]), s=f'{r["sofr"]:.2f}', i=f'{r["iorb"]:.2f}', a5=bp(r["avg5"]), mx=bp(r["max20"]), mxd=mdn(l, r["max20Date"])), r["state"])
    if (r := s.get("srp")):
        row("srp", t["srpV"].format(lv=money(l, r["level"]), mx=money(l, r["max20"]), mxd=mdn(l, r["max20Date"]), rrp=money(l, r["rrp"])), r["state"])
    if (r := s.get("hy")):
        row("hy", t["hyV"].format(lv=bp(r["level"], False), chg=bp(r["chg"]), c1=bp(r.get("chg1m"))), r["state"])
    return "".join(out)

def spark(vals, w=180, h=44):
    if len(vals) < 2: return ""
    lo, hi = min(vals), max(vals); p = 4
    pts = " ".join(f"{i / (len(vals) - 1) * w:.1f},{h - p - (0.5 if hi == lo else (v - lo) / (hi - lo)) * (h - 2 * p):.1f}" for i, v in enumerate(vals))
    x, y = pts.split(" ")[-1].split(",")
    return (f'<svg class="lq-sp" viewBox="0 0 {w} {h}" aria-hidden="true"><polyline points="{pts}" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{x}" cy="{y}" r="4" fill="currentColor" stroke="var(--surface)" stroke-width="2"/></svg>')

HOME_CSS = """
.lq-top{display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.lq-sp{width:180px;height:44px;color:var(--accent);flex:none}
.lq-sub{color:var(--faint);font-size:12.5px;margin:2px 0 0}
@media (max-width:640px){#liquidity .box-h{flex-direction:column;align-items:flex-start;gap:8px}}
"""

def home_box():
    d = load()
    if not d or "net" not in d.get("signals", {}): return "", ""
    n = d["signals"]["net"]
    vals = [v for _, v in d["daily"].get("net", [])][-130:] or d["weekly"]["net"][-26:]
    sp = spark(vals)
    def inner(l):
        t = T[l]
        return (f'<div class="box-h"><div><p class="lbl">{t["lbl"]}</p><h2 class="h2">{E(t["h"].format(lv=money(l, n["level"]), c4=money(l, n["chg4w"], True)))}</h2>'
                f'<p class="lq-sub">{t["asof"].format(d=md(l, n["date"]))}</p></div>{sp}</div>'
                f'<p class="sig-p">{t["p"]}</p>{rows(l, d)}'
                f'<p class="rk-f">{t["src"]} <a href="/market/liquidity/">{t["all"]}</a></p>')
    box = "".join(f'<div data-l="{l}" lang="{LOC[l]}">{inner(l)}</div>' for l in LANGS)
    return f'<section class="box" id="liquidity">{box}</section>', HOME_CSS

# ------------------------------------------------------------------ the page
P = {
    "zh": {"title": "美元流动性", "back": "← 市场观察",
           "card": "美联储放出来的钱，减去财政部账户和逆回购里闲着的部分，还剩多少在市场里流动。净流动性估算、来源拆分，以及 RMP、TGA、回购利率、信用利差的走势图。",
           "sub": "美联储 2026 年 12 月重启准备金管理购买（RMP）。这里把跟美元流动性有关的指标放在一起：先算出市场里大概有多少钱，再看钱从哪里来、往哪里去，回购市场有没有缺钱，信用有没有出问题。",
           "calcH": "怎么算", "calc": [
               "<b>净流动性 = 美联储总资产 − 财政部一般账户（TGA）− 隔夜逆回购（ON RRP）</b>",
               "美联储买债、放贷，钱就进了银行体系，所以总资产是“放出来的钱”。财政部收税、发债以后把现金存在美联储的 TGA 里，这部分钱暂时离开了银行体系；货币基金把钱放进美联储的隔夜逆回购，也一样不在市场里流动。两项扣掉，剩下的才是银行和市场能用的。",
               "总资产和准备金来自美联储每周四公布的 H.4.1（周三数据）；TGA 和逆回购每天都有，所以“每日估算”用最近一个周三的总资产，减去当天的 TGA 和逆回购。这是市场常用的口径，不是美联储的官方指标，绝对水平意义不大，<b>看它的变化方向和来源</b>更有用。"],
           "nowH": "现在的读数", "nowP": "首页“美元流动性”框里的六项，规则相同。",
           "c": {"net": ["净流动性（每日估算）", "美联储总资产 − TGA − 隔夜逆回购"],
                 "dec": ["每周变化来自哪里", "正数是往市场里加钱，负数是抽钱。TGA 和逆回购取反号：TGA 上升记为负。"],
                 "rmp": ["RMP 和再投资：每月计划购买额", "RMP 增加准备金；再投资只是到期证券换新，不增加准备金。"],
                 "tga": ["财政部账户（TGA）余额", "缴税日、发债集中时上升，把准备金从银行抽走。"],
                 "res": ["银行准备金（每周三）", "准备金是银行之间结算用的钱。下降太快，回购利率就会往上冲。"],
                 "sofr": ["SOFR − IORB 利差", "回购利率高出准备金利率，说明银行宁可借出准备金去回购市场赚利差，也就是回购市场缺钱。月末、季末常见尖峰。"],
                 "srp": ["常设回购（SRP）每日使用量", "美联储按利率区间上限借钱给交易商。平时接近零，有人去借说明市场上借不到更便宜的钱。"],
                 "hy": ["高收益债信用利差（ICE BofA）", "流动性管的是“有没有钱”，信用利差管的是“借钱的人还不还得起”。两者分开看。"]},
           "names": {"assets": "总资产变化", "tga": "TGA（取反）", "rrp": "逆回购（取反）", "rmp": "RMP", "reinv": "再投资",
                     "net": "净流动性", "tgaL": "TGA", "res": "准备金", "sofr": "利差", "srp": "SRP", "hy": "利差", "total": "合计"},
           "noHy": "信用利差的数据源（FRED）暂时连不上，图表待恢复后显示。",
           "readH": "怎么读这些指标", "read": [
               "<b>流动性修复不等于信用风险消失。</b>美联储能通过买债、回购把钱补进银行体系，但没法替企业创造利润。所以要把“钱”和“信用”分开看：净流动性、TGA、回购利率说的是钱；高收益债利差说的是信用。",
               "<b>RMP 是技术性补水，不是 QE。</b>RMP 买的是短期国债，目的是让准备金保持充足、短期利率不失控；美联储也说明它不代表货币政策立场改变。真正要看的是规模会不会从每月 100 亿继续往 250 亿、400 亿走，以及会不会同时动用其他工具。",
               "<b>比 RMP 更大的是 TGA。</b>RMP 每月几百亿，TGA 一周就能变动上千亿。缴税日、月底发债会让 TGA 冲高，把准备金抽走；隔夜逆回购已经接近零，没有缓冲，这种时候回购利率最容易冲高。",
               "<b>同时出现才算数。</b>流动性改善、信用利差收窄、企业盈利预期企稳三件事一起出现时，反弹才有更扎实的基础。只有流动性改善、利差还在走阔，往往只是政策带来的阶段性反弹。"],
           "fine": "数据：美联储 H.4.1 数据包、美国财政部每日报表（Fiscal Data）、纽约联储 Markets API（SOFR、EFFR、逆回购、常设回购）和公开市场操作计划；高收益债利差来自 ICE BofA（经 FRED）。IORB 按利率区间上限减 10bp 计算（2023 年年中以来美联储的设定方式）。每个交易日更新，只是公开数据的汇总，不构成投资建议。",
           "asof": "数据截至"},
    "tw": {"title": "美元流動性", "back": "← 市場觀察",
           "card": "聯準會放出來的錢，減去財政部帳戶和逆回購裡閒著的部分，還剩多少在市場裡流動。淨流動性估算、來源拆分，以及 RMP、TGA、回購利率、信用利差的走勢圖。",
           "sub": "聯準會 2026 年 12 月重啟準備金管理購買（RMP）。這裡把跟美元流動性有關的指標放在一起：先算出市場裡大概有多少錢，再看錢從哪裡來、往哪裡去，回購市場有沒有缺錢，信用有沒有出問題。",
           "calcH": "怎麼算", "calc": [
               "<b>淨流動性 = 聯準會總資產 − 財政部一般帳戶（TGA）− 隔夜逆回購（ON RRP）</b>",
               "聯準會買債、放款，錢就進了銀行體系，所以總資產是「放出來的錢」。財政部收稅、發債以後把現金存在聯準會的 TGA 裡，這部分錢暫時離開了銀行體系；貨幣基金把錢放進聯準會的隔夜逆回購，也一樣不在市場裡流動。兩項扣掉，剩下的才是銀行和市場能用的。",
               "總資產和準備金來自聯準會每週四公布的 H.4.1（週三資料）；TGA 和逆回購每天都有，所以「每日估算」用最近一個週三的總資產，減去當天的 TGA 和逆回購。這是市場常用的口徑，不是聯準會的官方指標，絕對水準意義不大，<b>看它的變化方向和來源</b>更有用。"],
           "nowH": "現在的讀數", "nowP": "首頁「美元流動性」框裡的六項，規則相同。",
           "c": {"net": ["淨流動性（每日估算）", "聯準會總資產 − TGA − 隔夜逆回購"],
                 "dec": ["每週變化來自哪裡", "正數是往市場裡加錢，負數是抽錢。TGA 和逆回購取反號：TGA 上升記為負。"],
                 "rmp": ["RMP 和再投資：每月計畫購買額", "RMP 增加準備金；再投資只是到期證券換新，不增加準備金。"],
                 "tga": ["財政部帳戶（TGA）餘額", "繳稅日、發債集中時上升，把準備金從銀行抽走。"],
                 "res": ["銀行準備金（每週三）", "準備金是銀行之間結算用的錢。下降太快，回購利率就會往上衝。"],
                 "sofr": ["SOFR − IORB 利差", "回購利率高出準備金利率，代表銀行寧可借出準備金去回購市場賺利差，也就是回購市場缺錢。月底、季底常見尖峰。"],
                 "srp": ["常設回購（SRP）每日使用量", "聯準會按利率區間上限借錢給交易商。平時接近零，有人去借代表市場上借不到更便宜的錢。"],
                 "hy": ["高收益債信用利差（ICE BofA）", "流動性管的是「有沒有錢」，信用利差管的是「借錢的人還不還得起」。兩者分開看。"]},
           "names": {"assets": "總資產變化", "tga": "TGA（取反）", "rrp": "逆回購（取反）", "rmp": "RMP", "reinv": "再投資",
                     "net": "淨流動性", "tgaL": "TGA", "res": "準備金", "sofr": "利差", "srp": "SRP", "hy": "利差", "total": "合計"},
           "noHy": "信用利差的資料來源（FRED）暫時連不上，圖表待恢復後顯示。",
           "readH": "怎麼讀這些指標", "read": [
               "<b>流動性修復不等於信用風險消失。</b>聯準會能透過買債、回購把錢補進銀行體系，但沒辦法替企業創造利潤。所以要把「錢」和「信用」分開看：淨流動性、TGA、回購利率說的是錢；高收益債利差說的是信用。",
               "<b>RMP 是技術性補水，不是 QE。</b>RMP 買的是短期公債，目的是讓準備金保持充足、短期利率不失控；聯準會也說明它不代表貨幣政策立場改變。真正要看的是規模會不會從每月 100 億繼續往 250 億、400 億走，以及會不會同時動用其他工具。",
               "<b>比 RMP 更大的是 TGA。</b>RMP 每月幾百億，TGA 一週就能變動上千億。繳稅日、月底發債會讓 TGA 衝高，把準備金抽走；隔夜逆回購已經接近零，沒有緩衝，這種時候回購利率最容易衝高。",
               "<b>同時出現才算數。</b>流動性改善、信用利差收窄、企業獲利預期企穩三件事一起出現時，反彈才有更扎實的基礎。只有流動性改善、利差還在擴大，往往只是政策帶來的階段性反彈。"],
           "fine": "資料：聯準會 H.4.1 資料包、美國財政部每日報表（Fiscal Data）、紐約聯準銀行 Markets API（SOFR、EFFR、逆回購、常設回購）和公開市場操作計畫；高收益債利差來自 ICE BofA（經 FRED）。IORB 按利率區間上限減 10bp 計算（2023 年年中以來聯準會的設定方式）。每個交易日更新，只是公開資料的彙總，不構成投資建議。",
           "asof": "資料截至"},
    "en": {"title": "Dollar liquidity", "back": "← Market watch",
           "card": "How much of the money the Fed has put in is still moving through markets once the Treasury's account and reverse repos are taken out. A net-liquidity estimate, where its changes come from, and charts of RMP, the TGA, repo rates and credit spreads.",
           "sub": "The Fed restarted reserve management purchases (RMP) in December 2026. This page puts the dollar-liquidity readings in one place: roughly how much money is in the system, where it is coming from and going, whether repo is short of cash, and whether credit is cracking.",
           "calcH": "How it is calculated", "calc": [
               "<b>Net liquidity = Fed total assets − Treasury General Account (TGA) − overnight reverse repo (ON RRP)</b>",
               "When the Fed buys securities or lends, money enters the banking system, so total assets are the money put in. When the Treasury collects taxes or sells debt, it parks the cash in its TGA at the Fed, out of the banking system for now; money funds' cash in the Fed's overnight reverse repo is idle too. Take both out and what is left is what banks and markets can use.",
               "Total assets and reserves come from the Fed's weekly H.4.1 (Wednesday levels, out on Thursday). The TGA and reverse repo are daily, so the daily estimate uses the latest Wednesday's assets minus that day's TGA and reverse repo. It is a common market measure, not an official Fed one; the level means little on its own, <b>the direction and the source of the change</b> are what matter."],
           "nowH": "Current readings", "nowP": "The six readings in the homepage box, same rules.",
           "c": {"net": ["Net liquidity (daily estimate)", "Fed total assets − TGA − overnight reverse repo"],
                 "dec": ["Where each week's change came from", "Positive adds money to markets, negative drains it. TGA and reverse repo are sign-flipped: a rising TGA counts as negative."],
                 "rmp": ["RMP and reinvestment: monthly planned purchases", "RMP adds reserves; reinvestment only replaces maturing securities and adds none."],
                 "tga": ["Treasury General Account (TGA)", "Rises around tax dates and heavy debt sales, pulling reserves out of banks."],
                 "res": ["Bank reserves (Wednesdays)", "The cash banks settle with. When it falls too fast, repo rates jump."],
                 "sofr": ["SOFR minus IORB", "Repo paying more than reserves earn means banks would rather lend their reserves into repo: repo is short of cash. Month and quarter ends often spike."],
                 "srp": ["Standing repo (SRP) daily use", "The Fed lends to dealers at the top of its range. Normally near zero; use means cheaper money is not available."],
                 "hy": ["High-yield credit spread (ICE BofA)", "Liquidity is about whether there is money; the credit spread is about whether borrowers can pay. Read them separately."]},
           "names": {"assets": "Total assets", "tga": "TGA (flipped)", "rrp": "Reverse repo (flipped)", "rmp": "RMP", "reinv": "Reinvestment",
                     "net": "Net liquidity", "tgaL": "TGA", "res": "Reserves", "sofr": "Spread", "srp": "SRP", "hy": "Spread", "total": "Total"},
           "noHy": "The credit-spread source (FRED) cannot be reached right now; the chart returns when it does.",
           "readH": "How to read them", "read": [
               "<b>Liquidity repaired is not credit risk gone.</b> The Fed can put money back into banks by buying securities and lending through repo, but it cannot create company profits. So read money and credit separately: net liquidity, the TGA and repo rates are about money; the high-yield spread is about credit.",
               "<b>RMP is technical topping-up, not QE.</b> RMP buys Treasury bills to keep reserves ample and short-term rates in line, and the Fed says it does not signal a change in policy stance. What matters is whether the pace climbs from $10B a month toward $25B or $40B, and whether other tools are used alongside it.",
               "<b>The TGA is bigger than RMP.</b> RMP is a few tens of billions a month; the TGA can swing by over $100B in a week. Tax dates and month-end debt settlements push it up and drain reserves. With overnight reverse repo near zero there is no buffer, and that is when repo rates spike.",
               "<b>It counts when it comes together.</b> A rebound has firmer footing when liquidity improves, credit spreads narrow and earnings expectations steady at the same time. Liquidity improving while spreads keep widening is often just a policy-driven bounce."],
           "fine": "Data: Fed H.4.1 data package, US Treasury Daily Treasury Statement (Fiscal Data), New York Fed Markets API (SOFR, EFFR, reverse repo, standing repo) and its open market operation plans; high-yield spread from ICE BofA (via FRED). IORB is the top of the target range minus 10 bp (how the Fed has set it since mid-2023). Updated every trading day; a summary of public data, not investment advice.",
           "asof": "Data as of"},
}

def card(l):
    return (P[l]["title"], P[l]["card"]) if os.path.exists(DATA) else None

PAGE_CSS = """
.lq{--c1:#2c49c9;--c2:#d9772b;--c3:#0e8f86}
@media (prefers-color-scheme:dark){.lq{--c1:#6f8bf0;--c2:#d98540;--c3:#1f9e94}}
.lq .lead{color:var(--muted);margin:0 0 14px;font-size:15px;max-width:72ch}
.lq-sec{background:var(--surface);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow);padding:clamp(16px,3vw,26px);margin:0 0 18px}
.lq-sec>div>h2,.lq-sec h2{border:0;padding:0;margin:0 0 6px}
.lq-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
@media (max-width:860px){.lq-grid{grid-template-columns:1fr}}
.lq-ch{margin:0;background:var(--surface);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow);padding:16px 18px 12px;min-width:0}
.lq-ch.wide{grid-column:1/-1}
.lq-ch h3{margin:0 0 2px;font-size:16px}.lq-ch .cap{color:var(--muted);font-size:13.5px;line-height:1.55;margin:0 0 8px}
.lq-leg{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12.5px;color:var(--muted);margin:0 0 4px}
.lq-leg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.lq-plot{position:relative;height:210px;touch-action:pan-y}
.lq-plot svg{display:block;width:100%;height:100%;overflow:visible}
.lq-plot .ax{fill:var(--faint);font-size:11px;font-family:var(--body)}
.lq-plot .gr{stroke:var(--line);stroke-width:1}
.lq-plot .zero{stroke:var(--faint);stroke-width:1}
.lq-plot .rule{stroke:var(--faint);stroke-width:1;stroke-dasharray:3 3}
.lq-tip{position:absolute;top:0;pointer-events:none;background:var(--surface);border:1px solid var(--line);border-radius:10px;box-shadow:var(--shadow);padding:7px 10px;font-size:12.5px;line-height:1.5;white-space:nowrap;z-index:3}
.lq-tip b{display:block;font-size:12px;color:var(--muted);font-weight:600}
.lq-tip i{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:5px}
.lq-msg{color:var(--muted);font-size:14px;padding:30px 0;text-align:center}
.lq-calc p{margin:0 0 12px}.lq-calc p:first-child{font-size:17px}
.rk{display:grid;grid-template-columns:minmax(150px,1fr) minmax(0,3fr) auto;gap:6px 16px;align-items:baseline;padding:11px 0;border-top:1px solid var(--line)}
.rk b{font-size:14.5px}.rk span{color:var(--muted);font-size:14px;line-height:1.6}
.rs{font-style:normal;font-size:12px;font-weight:700;border-radius:999px;padding:2px 10px;white-space:nowrap}
.rs.ok{background:color-mix(in srgb,#0b7a52 14%,transparent);color:#0b7a52}
.rs.watch{background:color-mix(in srgb,#c98a00 18%,transparent);color:#8a5d00}
.rs.alert{background:color-mix(in srgb,#c0362c 14%,transparent);color:#c0362c}
.rs.stale{background:var(--surface-2);color:var(--faint)}
@media (prefers-color-scheme:dark){.rs.ok{color:#4fd69c}.rs.watch{color:#f2c14e}.rs.alert{color:#ff8a80}}
@media (max-width:640px){.rk{grid-template-columns:minmax(0,1fr) auto}.rk span{grid-column:1/-1;grid-row:2}}
"""

JS = r"""<script>
(function(){
var CH=__CH__,P=__P__,L="zh";
function $(id){return document.getElementById(id)}
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
var MON="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
function dl(d){var a=d.split("-");return L==="en"?MON[+a[1]-1]+" "+(+a[2])+", "+a[0]:a[0]+"年"+(+a[1])+"月"+(+a[2])+"日"}
function ml(d,y){var a=d.split("-"),yr=y||a[1]==="01";return L==="en"?MON[+a[1]-1]+(yr?" "+a[0].slice(2):""):(yr?a[0].slice(2)+"年":"")+(+a[1])+"月"}
function fmt(v,u){if(v==null||isNaN(v))return "–";var s=v<0?"−":"",a=Math.abs(v);if(a<0.05)return "0";
 if(u==="bp")return s+(Math.round(a*10)/10)+"bp";
 if(L==="en")return s+(a>=1000?"$"+(a/1000).toFixed(2)+"T":"$"+(a>=100?a.toFixed(0):a.toFixed(1))+"B");
 var tr=L==="tw"?"兆":"万亿",hm=L==="tw"?"億":"亿";return s+(a>=1000?(a/1000).toFixed(2)+tr:(a*10>=100?(a*10).toFixed(0):(a*10).toFixed(1))+hm)}
function nice(lo,hi,n){var r=hi-lo||Math.abs(hi)||1,st=Math.pow(10,Math.floor(Math.log10(r/n))),e=r/n/st;st*=e>5?10:e>2?5:e>1?2:1;
 var a=Math.floor(lo/st)*st,b=Math.ceil(hi/st)*st,o=[];for(var v=a;v<=b+st/2;v+=st)o.push(+v.toFixed(6));return o}
function draw(id){var c=CH[id],box=$("lq-"+id);if(!box)return;var pl=box.querySelector(".lq-plot"),lg=box.querySelector(".lq-leg");
 if(!c||!c.x.length){pl.innerHTML='<p class="lq-msg">'+esc(P[L].noHy)+'</p>';return}
 var N=P[L].names;lg.innerHTML=c.s.length>1?c.s.map(function(s){return '<span><i style="background:var(--'+s.c+')"></i>'+esc(N[s.n])+'</span>'}).join(""):"";
 var W=pl.clientWidth||600,H=pl.clientHeight||210,ml0=c.u==="bp"?40:58,mr=8,mt=8,mb=24,iw=W-ml0-mr,ih=H-mt-mb,n=c.x.length;
 var lo=Infinity,hi=-Infinity;
 if(c.k==="stack"){for(var i=0;i<n;i++){var p=0,q=0;c.s.forEach(function(s){var v=s.v[i]||0;if(v>0)p+=v;else q+=v});hi=Math.max(hi,p);lo=Math.min(lo,q)}}
 else c.s.forEach(function(s){s.v.forEach(function(v){if(v!=null){lo=Math.min(lo,v);hi=Math.max(hi,v)}})});
 if(c.k!=="line"||c.z){lo=Math.min(lo,0);hi=Math.max(hi,0)}
 var tk=nice(lo,hi,4);lo=tk[0];hi=tk[tk.length-1];
 var Y=function(v){return mt+ih-(v-lo)/(hi-lo||1)*ih},bw=iw/n,X=function(i){return c.k==="line"?ml0+(n<2?iw/2:i/(n-1)*iw):ml0+(i+.5)*bw};
 var g=tk.map(function(v){return '<line class="'+(v===0?"zero":"gr")+'" x1="'+ml0+'" x2="'+(W-mr)+'" y1="'+Y(v)+'" y2="'+Y(v)+'"/><text class="ax" x="'+(ml0-6)+'" y="'+(Y(v)+4)+'" text-anchor="end">'+esc(fmt(v,c.u))+'</text>'}).join("");

 var lx=-99,xs="",last="",lng=n>1&&(Date.parse(c.x[n-1])-Date.parse(c.x[0]))>480*864e5;for(var j2=0;j2<n;j2++){var m2=c.x[j2].slice(0,7);if(m2!==last&&(!lng||/-0[17]$/.test(m2))){var x2=X(j2);if(x2-lx>48&&x2<W-mr-10){xs+='<text class="ax" x="'+x2+'" y="'+(H-6)+'" text-anchor="middle">'+esc(ml(c.x[j2],lng))+'</text>';lx=x2}}last=m2}
 var mk="";
 if(c.k==="line"){c.s.forEach(function(s){var d="";s.v.forEach(function(v,i){if(v==null)return;d+=(d?"L":"M")+X(i).toFixed(1)+","+Y(v).toFixed(1)});mk+='<path d="'+d+'" fill="none" stroke="var(--'+s.c+')" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'})}
 else{var gap=bw>6?2:bw>3?1:0,w=Math.max(1,bw-gap),rx=Math.min(2,w/2);
  for(var i2=0;i2<n;i2++){var up=0,dn=0;c.s.forEach(function(s){var v=s.v[i2];if(!v)return;var a=v>0?up:dn,b=a+v,y0=Y(Math.max(a,b)),y1=Y(Math.min(a,b)),hh=Math.max(1,y1-y0-(c.s.length>1&&w>3?1:0));
   mk+='<rect x="'+(X(i2)-w/2).toFixed(1)+'" y="'+y0.toFixed(1)+'" width="'+w.toFixed(1)+'" height="'+hh.toFixed(1)+'" rx="'+rx+'" fill="var(--'+s.c+')"/>';if(v>0)up=b;else dn=b})}}
 pl.innerHTML='<svg role="img" aria-label="'+esc(P[L].c[id][0])+'" viewBox="0 0 '+W+' '+H+'">'+g+xs+mk+'<line class="rule" id="r-'+id+'" y1="'+mt+'" y2="'+(mt+ih)+'" visibility="hidden"/><circle id="d-'+id+'" r="4" fill="var(--c1)" stroke="var(--surface)" stroke-width="2" visibility="hidden"/></svg><div class="lq-tip" hidden></div>';
 var tip=pl.querySelector(".lq-tip"),rule=$("r-"+id),dot=$("d-"+id);
 function show(ev){var r=pl.getBoundingClientRect(),px=(ev.touches?ev.touches[0].clientX:ev.clientX)-r.left,i=c.k==="line"?Math.round((px-ml0)/iw*(n-1)):Math.floor((px-ml0)/bw);
  if(i<0||i>=n){hide();return}var x=X(i);rule.setAttribute("x1",x);rule.setAttribute("x2",x);rule.setAttribute("visibility","visible");
  if(c.k==="line"&&c.s.length===1&&c.s[0].v[i]!=null){dot.setAttribute("cx",x);dot.setAttribute("cy",Y(c.s[0].v[i]));dot.setAttribute("fill","var(--"+c.s[0].c+")");dot.setAttribute("visibility","visible")}else dot.setAttribute("visibility","hidden");
  var tot=0,h='<b>'+esc(c.lab?c.lab[i]:dl(c.x[i]))+'</b>'+c.s.map(function(s){tot+=s.v[i]||0;return '<div><i style="background:var(--'+s.c+')"></i>'+esc(N[s.n])+' '+esc(fmt(s.v[i],c.u))+'</div>'}).join("")+(c.k==="stack"&&c.tot?'<div>'+esc(N.total)+' '+esc(fmt(Math.round(tot*10)/10,c.u))+'</div>':"");
  tip.innerHTML=h;tip.hidden=false;var tw=tip.offsetWidth;tip.style.left=Math.max(0,Math.min(W-tw,x+12>W-tw?x-tw-12:x+12))+"px"}
 function hide(){tip.hidden=true;rule.setAttribute("visibility","hidden");dot.setAttribute("visibility","hidden")}
 pl.onpointermove=show;pl.onpointerdown=show;pl.onpointerleave=hide}
function all(l){L=l||L;Object.keys(P[L].c).forEach(draw)}
window.onPageLang=(function(prev){return function(l){all(l);if(prev)prev(l)}})(window.onPageLang);
var rt;window.addEventListener("resize",function(){clearTimeout(rt);rt=setTimeout(function(){all()},150)});
all(window.PAGE_LANG||"zh");
})();
</script>"""

def charts(d):
    w, dy = d["weekly"], d["daily"]
    xs = lambda a: [x[0] for x in a]; vs = lambda a, k=1: [x[k] for x in a]
    k = 27   # weekly changes for the last 26 weeks
    wd = w["d"][-k:]
    dif = lambda key, sign=1: [round(sign * (w[key][-k + i] - w[key][-k + i - 1]), 1) for i in range(1, k)]
    ch = {
        "net": {"k": "line", "u": "$", "x": xs(dy["net"]), "s": [{"n": "net", "c": "c1", "v": vs(dy["net"])}]},
        "dec": {"k": "stack", "u": "$", "tot": True, "x": wd[1:], "s": [
            {"n": "assets", "c": "c1", "v": dif("assets")}, {"n": "tga", "c": "c2", "v": dif("tga", -1)}, {"n": "rrp", "c": "c3", "v": dif("rrp", -1)}]},
        "rmp": {"k": "stack", "u": "$", "x": [p["from"] for p in d["rmp"]],
                "lab": [f'{p["from"]} – {p["to"]}' for p in d["rmp"]],
                "s": [{"n": "rmp", "c": "c1", "v": [p["rmp"] for p in d["rmp"]]}, {"n": "reinv", "c": "c2", "v": [p["reinv"] for p in d["rmp"]]}]},
        "tga": {"k": "line", "u": "$", "x": xs(dy["tga"]), "s": [{"n": "tgaL", "c": "c2", "v": vs(dy["tga"])}]},
        "res": {"k": "line", "u": "$", "x": w["d"], "s": [{"n": "res", "c": "c1", "v": w["reserves"]}]},
        "sofr": {"k": "bar", "u": "bp", "x": xs(dy["sofr_iorb"]), "s": [{"n": "sofr", "c": "c1", "v": vs(dy["sofr_iorb"])}]},
        "srp": {"k": "bar", "u": "$", "x": xs(dy["srp"]), "s": [{"n": "srp", "c": "c3", "v": vs(dy["srp"])}]},
        "hy": {"k": "line", "u": "bp", "x": xs(dy.get("hy", [])), "s": [{"n": "hy", "c": "c2", "v": vs(dy.get("hy", []))}]},
    }
    return ch

ORDER = (("net", True), ("dec", False), ("rmp", False), ("tga", False), ("res", False), ("sofr", False), ("srp", False), ("hy", False))

def build(out, page):
    d = load()
    if not d or "net" not in d.get("signals", {}): return None
    asof = d["signals"]["net"]["date"]
    top = "".join(
        f'<div data-l="{l}" lang="{LOC[l]}"><p class="crumb"><a href="/market/">{P[l]["back"]}</a></p>'
        f'<p class="meta">{P[l]["asof"]} {E(asof)}</p><h1>{P[l]["title"]}</h1><p class="sub">{P[l]["sub"]}</p>'
        f'<section class="lq-sec">{home_inner(l, d)}</section>'
        f'<section class="lq-sec lq-calc"><h2>{P[l]["calcH"]}</h2>' + "".join(f"<p>{x}</p>" for x in P[l]["calc"]) + "</section></div>"
        for l in LANGS)
    # the charts exist once (unique ids); their titles and captions switch with the language
    figs = "".join(f'<figure class="lq-ch{" wide" if wide else ""}" id="lq-{k}">'
                   + "".join(f'<div data-l="{l}" lang="{LOC[l]}"><h3>{P[l]["c"][k][0]}</h3><p class="cap">{P[l]["c"][k][1]}</p></div>' for l in LANGS)
                   + '<div class="lq-leg"></div><div class="lq-plot"></div></figure>' for k, wide in ORDER)
    read = "".join(f'<div data-l="{l}" lang="{LOC[l]}"><section class="lq-sec"><h2>{P[l]["readH"]}</h2>'
                   + "".join(f"<p>{x}</p>" for x in P[l]["read"]) + f'<p class="fine">{P[l]["fine"]}</p></section></div>' for l in LANGS)
    body = f'<main class="lq">{top}<div class="lq-grid" style="margin:0 0 18px">{figs}</div>{read}</main><style>{PAGE_CSS}</style>'
    js = JS.replace("__CH__", json.dumps(charts(d), separators=(",", ":"))).replace(
        "__P__", json.dumps({l: {"c": P[l]["c"], "names": P[l]["names"], "noHy": P[l]["noHy"]} for l in LANGS}, ensure_ascii=False))
    titles = {l: f'{P[l]["title"]} · April\'s Stock Atlas' for l in LANGS}
    os.makedirs(f"{out}/market/liquidity", exist_ok=True)
    open(f"{out}/market/liquidity/index.html", "w", encoding="utf-8").write(page("market/liquidity/", titles, P["zh"]["card"], body, js))
    return "market/liquidity/"

def home_inner(l, d):
    t, n = T[l], d["signals"]["net"]
    f = n["from"]
    src = {"zh": "近 4 周（周三到周三）：总资产 {a}，TGA {t}，逆回购 {r}",
           "tw": "近 4 週（週三到週三）：總資產 {a}，TGA {t}，逆回購 {r}",
           "en": "Last 4 weeks (Wednesday to Wednesday): total assets {a}, TGA {t}, reverse repo {r}"}[l]
    return (f'<h2>{E(t["h"].format(lv=money(l, n["level"]), c4=money(l, n["chg4w"], True)))}</h2>'
            f'<p class="lead">{E(src.format(a=money(l, f["assets"], True), t=money(l, f["tga"], True), r=money(l, f["rrp"], True)))}</p>{rows(l, d)}')
