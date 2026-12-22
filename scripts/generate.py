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
    return dict(created=u["createdAt"], stars=stars, repos=repos["totalCount"], followers=u["followers"]["totalCount"],
                commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
                total=cal["totalContributions"], cur=cur, best=best, langs=top, weeks=weeks)

W, H, CW = 1075, 700, 8
GRN, YEL, WHT, PNK, LINE, ORG = "#a6d670", "#f2e96b", "#f4f4f4", "#ff8fb1", "#8d99a6", "#ffc66d"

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
            step[0] += .02
            delay = step[0]
        out.append(text(x, y, s, fill, bold, "l", delay))

    def typed(y, s, fill=WHT, x=32, speed=.045):
        """Efek ketikan: teks dibuka per karakter."""
        n, i = len(s), len(out)
        out.append(f'<clipPath id="t{i}"><rect x="{x}" y="{y-14}" height="20" width="{n*CW}">'
                   f'<animate attributeName="width" dur="{step[0] + n*speed:.2f}s" calcMode="discrete" '
                   f'values="{";".join(["0"] + [str(k*CW) for k in range(n+1)])}" '
                   f'keyTimes="{";".join(["0"] + [f"{(step[0]+k*speed)/(step[0]+n*speed):.4f}" for k in range(n+1)])}"/></rect></clipPath>'
                   f'<g clip-path="url(#t{i})">{text(x, y, s, fill)}</g>')
        step[0] += n * speed + .25

    def prompt(y, cmd):
        add(32, y, "PS C:\\Users\\Rifan>", "#d4f06a", delay=step[0])
        typed(y, cmd, YEL, x=32 + 19 * CW, speed=.07)

    # 1. perkenalan
    add(32, 76, "PowerShell 7.6.3", "#d4f06a", delay=0)
    prompt(108, "whoami")
    typed(134, "Hi there! My name is Rifan.", GRN)
    typed(154, "I'm a technology student at Universitas Brawijaya.")
    typed(174, "I love Java, OOP, backend development, and clean code.")

    # 2. ringkasan
    prompt(214, "fetch")
    for i, row in enumerate(art()):
        add(62, 256 + i * 16, row, PNK, True, step[0] + i * .03)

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
    colors = [GRN, PNK, YEL, "#7fd4ff", ORG, "#c5a3ff"]
    total = sum(p for _, p, _ in langs) or 1
    out.append('<circle cx="170" cy="800" r="70" fill="none" stroke="#2b332b" stroke-width="24"/>')
    offset = 0
    for i, (n, p, _) in enumerate(langs):
        share = p / total * 100
        out.append(f'<circle cx="170" cy="800" r="70" fill="none" stroke="{colors[i]}" stroke-width="24" pathLength="100" '
                   f'stroke-dasharray="{share:.2f} {100-share:.2f}" stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 170 800)" '
                   f'class="seg" style="animation-delay:{step[0]+i*.2:.2f}s"/>')
        offset += share
        y = 736 + i * 26
        add(310, y, n[:14], colors[i], True)
        out.append(f'<rect x="440" y="{y-10}" width="520" height="11" fill="#2b332b"/>'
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
        out.append(f'<path d="M72 {gy}H1043" stroke="{LINE}" opacity=".2"/>')
        add(32, gy + 4, f"{peak * (2-k) / 2:g}", LINE)
    for i, c in enumerate(weekly):
        h = c / peak * 110
        out.append(f'<rect x="{76+i*18.2:.1f}" y="{1080-max(h, 2):.1f}" width="12" height="{max(h, 2):.1f}" '
                   f'fill="{GRN if c else LINE}" class="up" style="animation-delay:{step[0]+i*.025:.2f}s"/>')
    step[0] += 1.4

    height = 1140
    add(32, height - 20, "PS C:\\Users\\Rifan>", "#d4f06a", delay=step[0])
    out.append(f'<rect class="cur" x="{32+19*CW}" y="{height-22}" width="9" height="3" fill="#bfe4ff"/>')

    frame = f"""<rect width="{W}" height="{height}" rx="10" fill="#161a16"/>
<path d="M0 44V10q0-10 10-10H{W-10}q10 0 10 10V44Z" fill="#2b2d2b"/>
<path d="M8 44V18q0-10 10-10H240q10 0 10 10V44Z" fill="#161a16"/>
<path d="M222 21l10 10m0-10l-10 10M266 26h12m-6-6v12M298 24l4 4 4-4M956 24h10M1000 19h9v9h-9zM1043 19l10 10m0-10l-10 10" stroke="#e8e8e8" fill="none"/>"""
    head = text(20, 31, ">_", "#ddd") + text(44, 31, "pwsh", WHT, True)
    with open("assets/terminal.svg", "w", encoding="utf-8") as f:
        f.write(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}">
<style>text{{font-family:'Cascadia Mono','Cascadia Code',Consolas,'DejaVu Sans Mono',monospace;font-size:13.5px}}
.l{{animation:l .25s ease-out both}}@keyframes l{{from{{opacity:0}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:bx 1.2s ease-out both}}@keyframes bx{{from{{transform:scaleX(0)}}}}
.up{{transform-box:fill-box;transform-origin:bottom;animation:by .8s ease-out both}}@keyframes by{{from{{transform:scaleY(0)}}}}
.seg{{animation:l .8s ease-out both}}.cur{{animation:b 1s steps(1) infinite}}@keyframes b{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
{frame}{head}{"".join(out)}</svg>""")

if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    terminal({} if "--placeholder" in sys.argv else fetch())
