"""Membuat SVG terminal animasi. Data diambil dari GitHub GraphQL API."""
import json, math, os, sys, urllib.request
from datetime import datetime, timedelta, timezone
from html import escape

USER = os.getenv("GH_USER", "rzkyaffan")
# Bahasa yang disembunyikan, pisahkan koma. Contoh: "HTML,CSS"
EXCLUDE = {x.strip().lower() for x in os.getenv("EXCLUDE_LANGS", "").split(",") if x.strip()}
CY = "#9ccc65"

QUERY = """query($u:String!,$c:String){user(login:$u){
 createdAt followers{totalCount}
 contributionsCollection{totalCommitContributions totalPullRequestContributions
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}
 repositories(first:100,after:$c,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
  totalCount pageInfo{hasNextPage endCursor}
  nodes{name description pushedAt primaryLanguage{name} stargazerCount languages(first:20){edges{size node{name color}}}}}}}"""

def fetch():
    cursor, stars, langs, projects = None, 0, {}, []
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
            if r["name"].lower() != USER.lower():
                projects.append(dict(name=r["name"], desc=r["description"] or "No description yet",
                    lang=(r["primaryLanguage"] or {}).get("name", "-"), stars=r["stargazerCount"], pushed=r["pushedAt"] or ""))
            for e in r["languages"]["edges"]:
                n = e["node"]["name"]
                if n.lower() in EXCLUDE: continue
                size, _ = langs.get(n, (0, None))
                langs[n] = (size + e["size"], e["node"]["color"] or CY)
        if not repos["pageInfo"]["hasNextPage"]: break
        cursor = repos["pageInfo"]["endCursor"]
    # FEATURED="repo-a,repo-b" untuk memilih sendiri; kalau kosong: bintang terbanyak, lalu terbaru
    pick = [x.strip().lower() for x in os.getenv("FEATURED", "").split(",") if x.strip()]
    projects.sort(key=lambda p: (p["stars"], p["pushed"]), reverse=True)
    if pick:
        projects = sorted((p for p in projects if p["name"].lower() in pick), key=lambda p: pick.index(p["name"].lower()))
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
    return dict(projects=projects[:4], created=u["createdAt"], stars=stars, repos=repos["totalCount"], followers=u["followers"]["totalCount"],
                commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
                total=cal["totalContributions"], cur=cur, best=best, langs=top, weeks=weeks)

W, H, CW = 1075, 700, 8
# Palet: Cyber Lime, Neon Fuchsia, Electric Indigo, Graphite Black
GRN, YEL, WHT, PNK, LINE, ORG = "#CFFF04", "#FF2E9A", "#FFFFFF", "#FF2E9A", "#8c8c8c", "#5D00FF"

def text(x, y, s, fill=WHT, bold=False, cls="", delay=0):
    s = str(s)
    extra = f' class="{cls}" style="animation-delay:{delay:.2f}s"' if cls else ""
    weight = ' font-weight="700"' if bold else ""
    return (f'<text x="{x}" y="{y}" fill="{fill}" textLength="{len(s)*CW}" lengthAdjust="spacingAndGlyphs" '
            f'xml:space="preserve"{weight}{extra}>{escape(s)}</text>')

def art():
    """Pakai assets/art.txt kalau ada; kalau tidak, gambar bunga geometris."""
    if os.path.exists("assets/art.txt"):
        with open("assets/art.txt", encoding="utf-8") as f:
            return [l.rstrip()[:52] for l in f.read().splitlines()][:28]
    rows = []
    for j in range(23):
        row = ""
        for i in range(48):
            x, y = (i - 23.5) / 23.5, (j - 11) / 11
            r, a = math.hypot(x, y), math.atan2(y, x)
            petal = .62 + .38 * abs(math.cos(4 * a))
            v = math.cos(r * 17 - 2 * math.cos(8 * a))
            row += " " if r > petal or v < -.35 else ".:-=+*#"[min(6, int((v + .35) / 1.35 * 7))]
        rows.append(row.rstrip())
    return rows

def terminal(d):
    out = []
    step = [0.0]
    def add(x, y, s, fill=WHT, bold=False, delay=None):
        if delay is None:
            step[0] += .008
            delay = step[0]
        out.append(text(x, y, s, fill, bold, "l", delay))

    def typed(y, s, fill=WHT, x=32, speed=.016):
        """Efek ketikan: teks dibuka per karakter."""
        n, i = len(s), len(out)
        out.append(f'<clipPath id="t{i}"><rect x="{x}" y="{y-14}" height="20" width="{n*CW}">'
                   f'<animate attributeName="width" dur="{step[0] + n*speed:.2f}s" calcMode="discrete" '
                   f'values="{";".join(["0"] + [str(k*CW) for k in range(n+1)])}" '
                   f'keyTimes="{";".join(["0"] + [f"{(step[0]+k*speed)/(step[0]+n*speed):.4f}" for k in range(n+1)])}"/></rect></clipPath>'
                   f'<g clip-path="url(#t{i})">{text(x, y, s, fill)}</g>')
        step[0] += n * speed + .08

    def prompt(y, cmd):
        add(32, y, "PS C:\\Users\\Rifan>", YEL, delay=step[0])
        typed(y, cmd, GRN, x=32 + 19 * CW, speed=.035)

    # 1. perkenalan
    add(32, 76, "PowerShell 7.6.3", YEL, delay=0)
    prompt(108, "whoami")
    typed(134, "Hi there! My name is Rifan.", GRN)
    typed(154, "I'm an Information Technology student at Universitas Brawijaya.")
    typed(174, "I love Java, OOP, backend development, and clean code.")

    # 2. ringkasan
    prompt(214, "fetch")
    for i, row in enumerate(art()):
        add(62, 256 + i * 16, row, "url(#flow)", True, step[0] + i * .012)

    def title(y, name, color=GRN, x=32, w=1011):
        add(x, y, name, color, True)
        sx = x + len(name) * CW + 12
        out.append(f'<path d="M{sx} {y-4}H{x+w}" stroke="{LINE}" opacity=".6" class="l" style="animation-delay:{step[0]:.2f}s"/>')

    v = lambda k: d.get(k, "-")
    up = "-"
    now = datetime.now(timezone(timedelta(hours=7)))  # WIB
    if d.get("created"):
        days = (now - datetime.fromisoformat(d["created"].replace("Z", "+00:00"))).days
        up = f"{days // 365} years, {days % 365} days"
    title(250, "GitHub", x=520, w=523)
    for k, (key, value) in enumerate((("REPOS", f"{v('repos')} public"), ("STARS", f"{v('stars')} earned"),
            ("COMMITS", f"{v('commits')} (12 months)"), ("CONTRIB", f"{v('total')} (12 months)"),
            ("PRS", f"{v('prs')} (12 months)"), ("STREAK", f"{v('cur')} days / best {v('best')}"),
            ("FOLLOWERS", v('followers')), ("UPTIME", up), ("SYNCED", now.strftime("%Y-%m-%d %H:%M WIB")))):
        add(520, 276 + k * 20, key, GRN, True)
        add(624, 276 + k * 20, value)

    # 3. grafik bahasa: donut + batang
    prompt(660, "stats --languages")
    title(694, "Most used languages")
    langs = d.get("langs", [])[:6]
    colors = [GRN, PNK, ORG, WHT, "#a066ff", LINE]
    total = sum(p for _, p, _ in langs) or 1
    out.append('<circle cx="170" cy="800" r="70" fill="none" stroke="#303030" stroke-width="24"/>')
    offset = 0
    for i, (n, p, _) in enumerate(langs):
        share = p / total * 100
        out.append(f'<circle cx="170" cy="800" r="70" fill="none" stroke="{colors[i]}" stroke-width="24" pathLength="100" '
                   f'stroke-dasharray="{share:.2f} {100-share:.2f}" stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 170 800)" '
                   f'class="seg" style="animation-delay:{step[0]+i*.2:.2f}s"/>')
        offset += share
        y = 736 + i * 26
        add(310, y, n[:14], WHT, True)
        out.append(f'<rect x="292" y="{y-10}" width="10" height="10" fill="{colors[i]}"/>')
        out.append(f'<rect x="440" y="{y-10}" width="520" height="11" fill="#303030"/>'
                   f'<rect x="440" y="{y-10}" width="{max(p*5.2, 3):.1f}" height="11" fill="{colors[i]}" class="bar" style="animation-delay:{step[0]+i*.15:.2f}s"/>')
        add(976, y, f"{p:.1f}%")
    if not langs:
        add(310, 800, "waiting for sync")

    # 4. grafik kontribusi mingguan
    prompt(910, "stats --activity")
    title(944, "Contributions per week, last 12 months")
    weekly = [sum(w) for w in d.get("weeks", [])][-53:] or [0] * 53
    peak = max(weekly) or 1
    for k in range(3):
        gy = 970 + k * 55
        out.append(f'<path d="M72 {gy}H1043" stroke="{LINE}" opacity=".3" stroke-dasharray="2 5"/>')
        add(32, gy + 4, f"{peak * (2-k) / 2:g}", LINE)
    pts = [(76 + i * 960 / max(len(weekly) - 1, 1), 1080 - c / peak * 110) for i, c in enumerate(weekly)]
    path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    t0 = step[0]
    out.append(f'<path d="{path}L{pts[-1][0]:.1f} 1080L76 1080Z" fill="url(#area)" class="seg" style="animation-delay:{t0+.6:.2f}s"/>')
    for width, op in ((8, .18), (2, 1)):
        out.append(f'<path d="{path}" fill="none" stroke="{GRN}" stroke-width="{width}" stroke-opacity="{op}" stroke-linejoin="round" pathLength="1" class="draw" style="animation-delay:{t0:.2f}s"/>')
    for i, ((x, y), c) in enumerate(zip(pts, weekly)):
        if c:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{YEL}" class="pulse" style="animation-delay:{i*.07:.2f}s"/>')
    out.append(f'<circle r="4" fill="#fff" opacity="0"><set attributeName="opacity" to="1" begin="{t0+1.2:.2f}s"/><animateMotion begin="{t0+1.2:.2f}s" dur="5s" repeatCount="indefinite" path="{path}"/></circle>')
    add(72, 1100, "12 months ago", LINE); add(1003, 1100, "today", LINE)
    # cincin HUD berputar di sekitar donat
    for r, dash, dur, turn in ((90, "2 10", 14, 360), (52, "40 20", 7, -360)):
        out.append(f'<circle cx="170" cy="800" r="{r}" fill="none" stroke="{GRN}" opacity=".55" stroke-dasharray="{dash}"><animateTransform attributeName="transform" type="rotate" from="0 170 800" to="{turn} 170 800" dur="{dur}s" repeatCount="indefinite"/></circle>')
    # kucing piksel: berlari dan melompati "bug"
    body = ["..............X...X.", "..............XX.XX.", "X.............XXXXX.", "XX............XEXEX.",
            ".X...XXXXXXXXXXXXXX.", ".XXXXXXXXXXXXXXXXX..", "....XXXXXXXXXXXX...."]
    legs = (["...XX.XX....XX.XX...", "..XX...XX..XX...XX.."], ["......XXXX....XXXX..", ".......XX......XX..."])
    px = lambda rows, top: "".join(f'<rect x="{580+i*4}" y="{top+j*4}" width="4" height="4" fill="{PNK if c == "E" else GRN}"/>'
                                   for j, row in enumerate(rows) for i, c in enumerate(row) if c != ".")
    loop = 'dur="2.4s" repeatCount="indefinite"'
    out.append(f'<path d="M520 537H1043" stroke="{ORG}" stroke-width="3"/>')
    out.append(f'<path d="M520 545H1043" stroke="{ORG}" stroke-width="2" stroke-dasharray="18 14"><animate attributeName="stroke-dashoffset" from="0" to="64" dur=".4s" repeatCount="indefinite"/></path>')
    for i in range(14):  # bintang melintas
        sx, sy = 540 + (i * 137) % 490, 458 + (i * 29) % 56
        out.append(f'<rect x="{sx}" y="{sy}" width="{6+i%3*5}" height="1.5" fill="{WHT if i % 3 else ORG}" opacity=".35">'
                   f'<animate attributeName="x" values="1035;525" dur="{1.6+i%4*.5}s" begin="-{i*.37:.2f}s" repeatCount="indefinite"/></rect>')
    # bug (rintangan) tiba di posisi kucing tepat di tengah lompatan
    out.append(f'<g><path d="M0 535l8-16 8 16z" fill="{PNK}"/><animateTransform attributeName="transform" type="translate" values="1027 0;520 0" {loop}/></g>')
    cat = "".join(f'<path d="M{574-k*4} {511+k*9}h-{30-k*6}" stroke="{PNK if k == 1 else ORG}" stroke-width="3">'
                  f'<animate attributeName="opacity" values="1;.2;1" dur="{.3+k*.1:.1f}s" repeatCount="indefinite"/></path>' for k in range(3))
    for f, frame in enumerate(legs):
        vis = "visible;hidden" if f == 0 else "hidden;visible"
        cat += f'<g>{px(frame, 527)}<animate attributeName="visibility" values="{vis}" calcMode="discrete" dur=".24s" repeatCount="indefinite"/></g>'
    cat += px(body, 499)
    out.append(f'<g>{cat}<animateTransform attributeName="transform" type="translate" {loop} calcMode="spline" '
               f'values="0 0;0 0;0 -42;0 0;0 0" keyTimes="0;0.56;0.73;0.90;1" keySplines="0 0 1 1;.2 .7 .5 1;.5 0 .8 .3;0 0 1 1"/></g>')
    add(971, 455, "cat.exe", LINE)

    # sudut HUD
    for x, y, w, h in ((500, 232, 563, 318),):
        out.append(f'<path d="M{x} {y+14}V{y}H{x+14}M{x+w-14} {y}H{x+w}V{y+14}M{x+w} {y+h-14}V{y+h}H{x+w-14}M{x+14} {y+h}H{x}V{y+h-14}" fill="none" stroke="{GRN}" opacity=".6"/>')

    # 5. proyek
    prompt(1140, "ls projects")
    title(1174, "Featured repositories")
    projects = d.get("projects", [])
    for i, p in enumerate(projects):
        y = 1202 + i * 46
        add(32, y, p["name"][:38], GRN, True)
        add(372, y, p["lang"][:14], PNK)
        add(520, y, f"* {p['stars']}", WHT)
        add(600, y, "updated " + p["pushed"][:10], LINE)
        desc = " ".join(p["desc"].split())
        add(32, y + 19, desc if len(desc) <= 112 else desc[:109] + "...", WHT)
    if not projects:
        add(32, 1202, "waiting for sync", LINE)

    # 6. catatan belajar (edit sesukamu)
    prompt(1412, "cat learning.log")
    for i, (tag, note) in enumerate((("[NOW] ", "Java OOP: inheritance and method overriding"),
                                     ("[NEXT]", "Backend development with Java and MySQL"),
                                     ("[GOAL]", "Clean code and solid system design"))):
        add(32, 1442 + i * 22, tag, PNK if i == 0 else LINE, True)
        typed(1442 + i * 22, note, WHT, x=96)

    # 7. snake memakan kotak kontribusi
    prompt(1528, "snake --contributions")
    weeks = (d.get("weeks") or [[0] * 7 for _ in range(53)])[-53:]
    gx, gy, gap, dur = 82, 1556, 17, 24
    order = [(c, r) for c in range(len(weeks)) for r in (range(len(weeks[c])) if c % 2 == 0 else reversed(range(len(weeks[c]))))]
    pos = [(gx + c * gap, gy + r * gap) for c, r in order]
    for k, ((c, r), (x, y)) in enumerate(zip(order, pos)):
        n = weeks[c][r]
        out.append(f'<rect x="{x-6}" y="{y-6}" width="12" height="12" rx="2" fill="#303030"/>')
        if n:
            eat = max(k / (len(order) - 1), .0005)
            out.append(f'<rect x="{x-6}" y="{y-6}" width="12" height="12" rx="2" fill="{ORG if n < 3 else PNK if n < 6 else WHT}">'
                       f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" values="1;0" keyTimes="0;{min(eat, .9999):.4f}"/></rect>')
    route = "M" + "L".join(f"{x} {y}" for x, y in pos)
    for i in range(7, -1, -1):
        out.append(f'<rect x="-7" y="-7" width="14" height="14" rx="4" fill="{GRN}" opacity="{1 - i * .1:.1f}">'
                   f'<animateMotion dur="{dur}s" begin="{i * dur / len(order):.3f}s" repeatCount="indefinite" path="{route}"/></rect>')

    height = 1740
    add(32, height - 24, "PS C:\\Users\\Rifan>", YEL, delay=step[0])
    cmds = ["echo 'Thanks for visiting my profile!'", "git commit -m 'keep learning'", "java Rifan.java"]
    x, total_t = 32 + 19 * CW, 12
    for i, c in enumerate(cmds):
        n, start = len(c), i / 3
        keys = [0.0] + [start + k / n * .15 for k in range(n + 1)] + [start + .31]
        vals = [0] + [k * CW for k in range(n + 1)] + [0]
        if i == 0:
            keys, vals = keys[1:], vals[1:]
        keys.append(1.0); vals.append(vals[-1])
        keytimes = ";".join(f"{k:.4f}" for k in keys)
        values = ";".join(map(str, vals))
        cursor_x = ";".join(str(x + v + 2) for v in vals)
        anim = f'dur="{total_t}s" begin="{step[0]:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{keytimes}"'
        out.append(f'<clipPath id="loop{i}"><rect x="{x}" y="{height-38}" width="0" height="20"><animate attributeName="width" {anim} values="{values}"/></rect></clipPath>'
                   f'<g clip-path="url(#loop{i})">{text(x, height-24, c, WHT)}</g>')
        show = "visible;hidden;hidden" if i == 0 else "hidden;visible;hidden"
        when = "0;0.3333;1" if i == 0 else f"0;{start:.4f};{min(start+.3333, 1):.4f}"
        out.append(f'<rect x="{x+2}" y="{height-26}" width="9" height="3" fill="{GRN}" visibility="hidden">'
                   f'<animate attributeName="visibility" dur="{total_t}s" begin="{step[0]:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{when}" values="{show}"/>'
                   f'<animate attributeName="x" {anim} values="{cursor_x}"/></rect>')

    frame = f"""<defs>
<linearGradient id="flow" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="400" y2="0" spreadMethod="repeat">
<stop stop-color="{PNK}"/><stop offset=".5" stop-color="#a64dff"/><stop offset="1" stop-color="{PNK}"/>
<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="400 0" dur="4s" repeatCount="indefinite"/></linearGradient>
<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{GRN}" stop-opacity=".35"/><stop offset="1" stop-color="{GRN}" stop-opacity="0"/></linearGradient>
<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{GRN}" stop-opacity="0"/><stop offset="1" stop-color="{GRN}" stop-opacity=".09"/></linearGradient>
<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="{GRN}" stroke-opacity=".055"/></pattern></defs>
<rect width="{W}" height="{height}" rx="10" fill="#1C1C1C"/>
<rect y="44" width="{W}" height="{height-54}" fill="url(#grid)"/>
<rect y="-120" width="{W}" height="120" fill="url(#beam)"><animate attributeName="y" from="-76" to="{height}" dur="6s" repeatCount="indefinite"/></rect>
<path d="M0 44V10q0-10 10-10H{W-10}q10 0 10 10V44Z" fill="{ORG}"/>
<path d="M8 44V18q0-10 10-10H240q10 0 10 10V44Z" fill="#1C1C1C"/>
<path d="M18 8H240" stroke="{GRN}" stroke-width="2"/>
<rect x="1" y="1" width="{W-2}" height="{height-2}" rx="10" fill="none" stroke="#5D00FF" stroke-width="2"/>
<rect x="1" y="1" width="{W-2}" height="{height-2}" rx="10" fill="none" stroke="{GRN}" stroke-width="2" pathLength="100" stroke-dasharray="12 88"><animate attributeName="stroke-dashoffset" from="100" to="0" dur="7s" repeatCount="indefinite"/></rect>
<path d="M222 21l10 10m0-10l-10 10M266 26h12m-6-6v12M298 24l4 4 4-4M956 24h10M1000 19h9v9h-9zM1043 19l10 10m0-10l-10 10" stroke="#e8f4ff" fill="none"/>"""
    head = text(20, 31, ">_", "#ddd") + text(44, 31, "pwsh", WHT, True)
    with open("assets/terminal.svg", "w", encoding="utf-8") as f:
        f.write(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}">
<style>text{{font-family:'Cascadia Mono','Cascadia Code',Consolas,'DejaVu Sans Mono',monospace;font-size:13.5px}}
.l{{animation:l .25s ease-out both}}@keyframes l{{from{{opacity:0}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:bx 1.2s ease-out both}}@keyframes bx{{from{{transform:scaleX(0)}}}}
.up{{transform-box:fill-box;transform-origin:bottom;animation:by .8s ease-out both}}@keyframes by{{from{{transform:scaleY(0)}}}}
.seg{{animation:l .8s ease-out both}}.draw{{stroke-dasharray:1;animation:dr 1.2s ease-out both}}@keyframes dr{{from{{stroke-dashoffset:1}}}}.pulse{{animation:pu 2.4s ease-in-out infinite}}@keyframes pu{{50%{{opacity:.3}}}}.eq{{transform-box:fill-box;transform-origin:center;animation:eq 1.6s ease-in-out infinite alternate}}@keyframes eq{{from{{transform:scaleY(.08)}}to{{transform:scaleY(.9)}}}}.cur{{animation:b 1s steps(1) infinite}}@keyframes b{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
{frame}{head}{"".join(out)}</svg>""")

if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    terminal({} if "--placeholder" in sys.argv else fetch())
