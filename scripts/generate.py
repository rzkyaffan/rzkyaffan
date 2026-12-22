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
    step = [0.9]  # jeda muncul baris demi baris
    def add(x, y, s, fill=WHT, bold=False):
        step[0] += .04
        out.append(text(x, y, s, fill, bold, "l", step[0]))

    for i, row in enumerate(art()):
        out.append(text(62, 150 + i * 17, row, PNK, True, "l", 1 + i * .05))

    add(487, 120, "Hey,", WHT, True); add(527, 120, "Rifan", GRN)

    def box(y, title, rows, color):
        height = len(rows) * 17 + 16
        mid, half = 663, len(title) * CW / 2 + 10
        out.append(f'<path d="M{mid-half} {y}H491V{y+height}H836V{y}H{mid+half}" fill="none" stroke="{LINE}" class="l" style="animation-delay:{step[0]:.2f}s"/>')
        add(int(mid - len(title) * CW / 2), y + 4, title, color)
        for k, (key, value, pct) in enumerate(rows):
            yy = y + 21 + k * 17
            out.append(f'<path d="M491 {yy-4}h12" stroke="{color}"/>')
            add(511, yy, key, color, True)
            add(599, yy, value)
            if pct is not None:
                bx = 599 + len(value) * CW + 8
                n = max(0, min(12, round(pct / 100 * 12)))
                add(bx, yy, "[", LINE)
                for c in range(12):
                    on = c < n
                    out.append(f'<rect x="{bx+9+c*8}" y="{yy-8 if on else yy-5}" width="{6 if on else 2}" height="{7 if on else 2}" fill="{GRN if on else LINE}" class="l" style="animation-delay:{step[0]+c*.05:.2f}s"/>')
                add(bx + 9 + 96, yy, "]", LINE)
                add(bx + 9 + 112, yy, ("<1%" if 0 < pct < 1 else f"{pct:.0f}%"), WHT, True)
        return y + height + 30

    v = lambda k: d.get(k, "-")
    y = box(150, "GitHub", [
        ("REPOS", f"{v('repos')} public", None),
        ("STARS", f"{v('stars')} earned", None),
        ("COMMITS", f"{v('commits')} (12 months)", None),
        ("CONTRIB", f"{v('total')} (12 months)", None),
        ("STREAK", f"{v('cur')} days / best {v('best')}", None),
    ], GRN)
    langs = [("LANG", f"{n[:14]:<14}", p) for n, p, _ in d.get("langs", [])[:5]] or [("LANG", "waiting for sync", None)]
    y = box(y, "Languages", langs, GRN)

    now = datetime.now(timezone(timedelta(hours=7)))  # WIB
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")
    y = box(y, "Session", [("LOGIN", f"{USER} // {stamp}", None)], GRN)
    up = "-"
    if d.get("created"):
        days = (now - datetime.fromisoformat(d["created"].replace("Z", "+00:00"))).days
        up = f"{days // 365} years, {days % 365} days"
    y = box(y, "Uptime / Date", [("UPTIME", up, None), ("DATE", stamp, None)], YEL)

    add(487, y + 6, "Bonsoir! Rifan.", ORG, True)
    for i, c in enumerate(("#a0a0a0", "#fff", "#0ff", "#f0f", "#22f", "#fc0", "#0f0", "#f22")):
        out.append(f'<circle cx="{499+i*16}" cy="{y+36}" r="4" fill="{c}" class="dot" style="animation-delay:{i*.2}s"/>')
    end = y + 72

    height = end + 74
    cmd = "PS C:\\Users\\Rifan>"
    frame = f"""<rect width="{W}" height="{height}" fill="#0b140d"/>
<g filter="url(#blur)"><ellipse cx="930" cy="20" rx="260" ry="190" fill="#b9e67a"/><ellipse cx="520" cy="{height}" rx="300" ry="170" fill="#5f8f45"/><ellipse cx="1060" cy="{height-200}" rx="130" ry="220" fill="#2f5b33"/></g>
<rect x="39" y="42" width="994" height="{height-87}" rx="10" fill="#161a16" fill-opacity=".86" stroke="#7f9468"/>
<path d="M40 82V52q0-9 9-9H1023q9 0 9 9V82Z" fill="#2b2d2b"/>
<path d="M47 82V60q0-9 9-9H278q9 0 9 9V82Z" fill="#000"/>
<rect x="57" y="59" width="15" height="14" rx="2" fill="none" stroke="#ddd"/>
<path d="M260 61l10 10m0-10l-10 10M303 66h12m-6-6v12M334 64l4 4 4-4M912 62h10M958 58h9v9h-9zM1004 57l10 10m0-10l-10 10" stroke="#e8e8e8" fill="none"/>"""
    head = text(57, 70, ">_", "#ddd") + text(82, 71, "pwsh", WHT, True) + text(47, 103, "PowerShell 7.6.3", "#d4f06a")
    prompt = (text(47, end, cmd, "#d4f06a", False, "l", step[0] + .5) +
              f'<rect class="cur" x="{47+(len(cmd)+1)*CW}" y="{end+2}" width="9" height="3" fill="#bfe4ff"/>')
    with open("assets/terminal.svg", "w", encoding="utf-8") as f:
        f.write(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}">
<style>text{{font-family:'Cascadia Mono','Cascadia Code',Consolas,'DejaVu Sans Mono',monospace;font-size:13.5px}}
.l{{animation:l .25s ease-out both}}@keyframes l{{from{{opacity:0;transform:translateX(-6px)}}}}
.cur{{animation:b 1s steps(1) infinite}}@keyframes b{{50%{{opacity:0}}}}
.dot{{animation:d 2.4s ease-in-out infinite}}@keyframes d{{20%{{opacity:.25}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="55"/></filter></defs>
{frame}{head}{"".join(out)}{prompt}</svg>""")

if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    terminal({} if "--placeholder" in sys.argv else fetch())
