"""Membuat semua SVG animasi profil. Data diambil dari GitHub GraphQL API."""
import json, os, sys, urllib.request
from datetime import datetime, timezone
from html import escape

USER = os.getenv("GH_USER", "rzkyaffan")
# Bahasa yang disembunyikan, pisahkan koma. Contoh: "HTML,CSS"
EXCLUDE = {x.strip().lower() for x in os.getenv("EXCLUDE_LANGS", "").split(",") if x.strip()}
CY, VI, PK, TX, DIM, BG = "#ffb000", "#3d8b7d", "#ff5d45", "#f4ead5", "#a9b4c2", "#14213d"
INK, PAPER, MINT = "#14213d", "#f4ead5", "#8fd5b5"
MONO = "'JetBrains Mono','Fira Code',Consolas,monospace"

QUERY = """query($u:String!,$c:String){user(login:$u){
 followers{totalCount}
 contributionsCollection{totalCommitContributions totalPullRequestContributions
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}
 repositories(first:100,after:$c,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
  totalCount pageInfo{hasNextPage endCursor}
  nodes{stargazerCount languages(first:20){edges{size node{name color}}}}}}}"""

def fetch():
    cursor, stars, langs = None, 0, {}
    while True:
        req = urllib.request.Request("https://api.github.com/graphql",
            data=json.dumps({"query": QUERY, "variables": {"u": USER, "c": cursor}}).encode(),
            headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": USER})
        res = json.load(urllib.request.urlopen(req, timeout=30))
        if res.get("errors"):
            sys.exit(f"GraphQL error: {res['errors']}")
        u = res["data"]["user"]
        repos = u["repositories"]
        for r in repos["nodes"]:
            stars += r["stargazerCount"]
            for e in r["languages"]["edges"]:
                n = e["node"]["name"]
                if n.lower() in EXCLUDE: continue
                size, _ = langs.get(n, (0, None))
                langs[n] = (size + e["size"], e["node"]["color"] or CY)
        if not repos["pageInfo"]["hasNextPage"]: break
        cursor = repos["pageInfo"]["endCursor"]
    cc = u["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    days = [c for w in weeks for c in w]
    best = run = 0
    for c in days:
        run = run + 1 if c else 0
        best = max(best, run)
    cur = 0
    for c in reversed(days if days and days[-1] else days[:-1]):  # hari ini boleh masih kosong
        if not c: break
        cur += 1
    total = sum(s for s, _ in langs.values()) or 1
    top = sorted(((n, s * 100 / total, col) for n, (s, col) in langs.items()), key=lambda x: -x[1])[:6]
    return dict(stars=stars, repos=repos["totalCount"], followers=u["followers"]["totalCount"],
                commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
                total=cal["totalContributions"], cur=cur, best=best, langs=top, weeks=weeks)

def svg(name, h, body, css="", bg=BG):
    base = f"""text{{font-family:{MONO};fill:{TX}}}
.in{{animation:in .8s ease-out both}}@keyframes in{{from{{opacity:0;transform:translateY(12px)}}}}

{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""
    frame = f'<rect width="900" height="{h}" rx="6" fill="{bg}"/>'
    with open(f"assets/{name}.svg", "w", encoding="utf-8") as f:
        f.write(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {h}" width="900" height="{h}">
<style>{base}</style>
{frame}{body}</svg>""")

def t(x, y, s, size=14, fill=TX, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" style="fill:{fill}" {extra}>{escape(str(s))}</text>'

def hero():
    b = "".join(f'<circle class="star" cx="{(i*137)%880+10}" cy="{(i*71)%200+10}" r="{1+i%3*.5}" fill="{TX}" style="animation-delay:-{i%7*.6}s"/>' for i in range(60))
    b += f'<circle class="sun" cx="450" cy="210" r="105" fill="{PK}"/><rect y="210" width="900" height="90" fill="#0d172e"/>'
    b += "".join(f'<path d="M450 210L{x} 300" stroke="{VI}" opacity=".35"/>' for x in range(-450, 1400, 110))
    b += "".join(f'<rect class="floor" x="20" y="210" width="860" height="1" fill="{CY}" style="animation-delay:-{i*.5}s"/>' for i in range(6))
    for rx, ry, dur, col, rot in ((300, 62, 9, CY, -8), (340, 80, 14, PK, 7)):
        p = f"M{450-rx} 120a{rx} {ry} 0 1 0 {2*rx} 0a{rx} {ry} 0 1 0 -{2*rx} 0"
        b += f'<g transform="rotate({rot} 450 120)"><path d="{p}" fill="none" stroke="{col}" opacity=".25"/><circle r="5" fill="{col}"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{p}"/></circle></g>'
    big = 'text-anchor="middle" font-weight="800" letter-spacing="8"'
    b += t(450, 140, "RZKYAFFAN", 66, MINT, big + ' class="g1"') + t(450, 140, "RZKYAFFAN", 66, INK, big + ' class="g2"') + t(450, 140, "RZKYAFFAN", 66, TX, big)
    lines = ['System.out.println("Hello, World!");', "Building clean and scalable code.", "Java, OOP, and backend systems."]
    b += f'<rect x="250" y="161" width="400" height="28" rx="4" fill="{INK}"/>'
    for i, s in enumerate(lines):
        w = len(s) * 10
        x = 450 - w / 2
        k = i / 3
        times = f"0;{k:.3f};{k+.17:.3f};{k+.31:.3f};{k+.333:.3f};1" if i else "0;0.17;0.31;0.333;1"
        vals = f"0;0;{w};{w};0;0" if i else f"0;{w};{w};0;0"
        b += f'<clipPath id="c{i}"><rect x="{x}" y="160" height="30" width="0"><animate attributeName="width" dur="12s" repeatCount="indefinite" keyTimes="{times}" values="{vals}"/></rect></clipPath>'
        b += t(x, 180, s, 16, CY, f'clip-path="url(#c{i})" textLength="{w}"')
    svg("hero", 300, b, """.star{animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.1}}
.floor{animation:fl 3s cubic-bezier(.6,0,1,1) infinite}@keyframes fl{from{transform:translateY(0);opacity:0}to{transform:translateY(86px);opacity:.8}}
.sun{animation:su 6s ease-in-out infinite}@keyframes su{50%{transform:translateY(-10px)}}
.g1{animation:g1 4s steps(1) infinite}.g2{transform:translate(5px,5px)}
@keyframes g1{0%,100%{opacity:0}92%{opacity:1;transform:translate(-8px,0)}}""")

def about():
    rows = ["developer:", '  name: "Rifan"', "  focus:", '    - "Object-Oriented Programming (Java)"',
            '    - "Backend Development"', '    - "Clean Code & System Design"',
            '  current_status: "Learning, Building, and Shipping Code"']
    b = "".join(f'<circle cx="{28+i*20}" cy="26" r="6" fill="{c}"/>' for i, c in enumerate((PK, CY, VI)))
    b += t(450, 31, "about_me.yml", 13, "#4a5568", 'text-anchor="middle"')
    for i, r in enumerate(rows):
        b += t(40, 70 + i*26, r, 15, "#c2361f" if r.endswith(":") else INK, f'xml:space="preserve" class="in" style="fill:{"#c2361f" if r.endswith(":") else INK};animation-delay:{i*.35}s"').replace(f' style="fill:{"#c2361f" if r.endswith(":") else INK}" ', " ", 1)
    b += f'<rect class="cur" x="520" y="214" width="9" height="17" fill="{PK}"/>'
    svg("about", 250, b, ".cur{animation:bl 1s steps(1) infinite}@keyframes bl{50%{opacity:0}}", PAPER)

def stack():
    names = ["Java", "Git", "GitHub", "VS Code", "MySQL", "Linux"]
    chips = "".join(f'<g transform="translate({i*150},0)"><rect x="10" y="22" width="130" height="46" rx="4" fill="{(PAPER, CY, MINT)[i%3]}" fill-opacity="1"/>{t(75, 51, n, 15, INK, "text-anchor=\"middle\" font-weight=\"700\"")}</g>' for i, n in enumerate(names))
    b = f'<clipPath id="v"><rect x="16" width="868" height="90"/></clipPath><g clip-path="url(#v)"><g class="mq">{chips}<g transform="translate(900,0)">{chips}</g></g></g>'
    svg("stack", 90, b, ".mq{animation:mq 18s linear infinite}@keyframes mq{to{transform:translateX(-900px)}}", PK)

def stats(d):
    items = [("Total stars", "stars"), ("Commits, 1 thn", "commits"), ("Pull requests", "prs"), ("Repo publik", "repos"),
             ("Kontribusi, 1 thn", "total"), ("Streak sekarang", "cur"), ("Streak terpanjang", "best"), ("Followers", "followers")]
    b = t(30, 40, "Statistik GitHub", 18, CY)
    for i, (label, key) in enumerate(items):
        x, y = 30 + i % 4 * 212, 60 + i // 4 * 90
        fill = {0: CY, 4: PK, 5: MINT}.get(i)
        num, sub = (INK, INK) if fill else (TX, DIM)
        b += f'<g class="in" style="animation-delay:{i*.12}s"><rect x="{x}" y="{y}" width="204" height="78" rx="4" fill="{fill or "#1f3056"}"/>'
        b += t(x+16, y+42, d.get(key, "--"), 30, num, 'font-weight="700"') + t(x+16, y+64, label, 12, sub) + "</g>"
    svg("stats", 250, b)

def languages(d):
    langs = d.get("langs") or []
    b = t(30, 40, "Bahasa paling sering dipakai", 18, CY)
    if not langs:
        b += t(30, 90, "Menunggu sinkronisasi pertama. Jalankan workflow di tab Actions.", 14, DIM)
    for i, (n, pct, col) in enumerate(langs):
        y = 72 + i * 32
        b += t(30, y+10, n, 14) + f'<rect x="190" y="{y}" width="580" height="10" rx="5" fill="#2b3d66"/>'
        b += f'<rect class="bar" x="190" y="{y}" width="{max(pct*5.8, 4):.1f}" height="10" rx="5" fill="{(CY, PK, MINT, TX, "#6fa8dc", "#c9a0dc")[i]}" style="animation-delay:{i*.15}s"/>'
        b += t(870, y+10, f"{pct:.1f}%", 13, DIM, 'text-anchor="end"')
    b += f'<rect class="scan" x="190" y="64" width="3" height="{max(len(langs),1)*32}" fill="{CY}"/>' if langs else ""
    svg("languages", 90 + max(len(langs), 1) * 32, b, """.bar{transform-box:fill-box;transform-origin:left;animation:gr 1.4s cubic-bezier(.2,.8,.2,1) both}@keyframes gr{from{transform:scaleX(0)}}
.scan{opacity:.35;animation:sc 4s linear infinite}@keyframes sc{to{transform:translateX(580px)}}""")

def activity(d):
    weeks = d.get("weeks") or [[0]*7 for _ in range(53)]
    peak = max((c for w in weeks for c in w), default=0) or 1
    b = t(30, 40, "Matriks kontribusi, 12 bulan", 18, CY)
    for i, w in enumerate(weeks[-53:]):
        for j, c in enumerate(w):
            col = "#1f3056" if not c else ("#2f6b63", MINT, CY, PK)[min(3, int(c / peak * 3.99))]
            b += f'<rect class="cell" x="{32+i*15.8:.1f}" y="{62+j*15.8:.1f}" width="12" height="12" rx="3" fill="{col}" style="animation-delay:{(i+j)*.06:.2f}s"/>'
    b += f'<rect class="beam" x="30" y="58" width="4" height="116" fill="{CY}"/>'
    stamp = "Update: " + datetime.now(timezone.utc).strftime("%d-%m-%Y %H:%M UTC") if d else "Menunggu sinkronisasi pertama"
    b += t(870, 192, stamp, 11, DIM, 'text-anchor="end"')
    svg("activity", 205, b, """.cell{animation:pu 5s ease-in-out infinite}@keyframes pu{6%{opacity:.25}14%{opacity:1}}
.beam{opacity:.5;animation:be 6s linear infinite}@keyframes be{to{transform:translateX(836px)}}""")

if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    data = {} if "--placeholder" in sys.argv else fetch()
    hero(); about(); stack(); stats(data); languages(data); activity(data)
