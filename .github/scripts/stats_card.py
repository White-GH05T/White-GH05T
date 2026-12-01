"""Builds assets for the profile: a glass "activity" card with a 12-month chart.

Reads the public contribution calendar (which includes private contribution
counts when "Include private contributions" is on) through the GitHub GraphQL
API, using the workflow's GITHUB_TOKEN. Writes dist/activity.svg.
"""
import json, os, sys, urllib.request
from collections import OrderedDict
from datetime import date

LOGIN = os.environ.get("GH_LOGIN", "White-GH05T")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.environ.get("OUT_DIR", "dist")
FONT = "'Segoe UI', Inter, -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"

QUERY = """query($login:String!){ user(login:$login){
  contributionsCollection{
    restrictedContributionsCount totalCommitContributions totalPullRequestContributions
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
  } } }"""


def fetch():
    if os.environ.get("SAMPLE_JSON"):
        return json.load(open(os.environ["SAMPLE_JSON"]))
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]


def stats(cc):
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    months = OrderedDict()
    for d in days:
        key = d["date"][:7]
        months[key] = months.get(key, 0) + d["contributionCount"]
    months = list(months.items())[-12:]
    best = max(days, key=lambda d: d["contributionCount"])
    active = sum(1 for d in days if d["contributionCount"] > 0)
    # current streak (today may still be empty)
    streak, seq = 0, list(reversed(days))
    if seq and seq[0]["contributionCount"] == 0:
        seq = seq[1:]
    for d in seq:
        if d["contributionCount"] == 0:
            break
        streak += 1
    return dict(total=cc["contributionCalendar"]["totalContributions"], private=cc["restrictedContributionsCount"],
                months=months, best=best, active=active, streak=streak)


def svg(s):
    W, H = 1200, 340
    MN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    tiles = [(f"{s['total']:,}", "Contributions · last 12 months", "#38bdf8"),
             (f"{s['private']:,}", "In private repositories", "#818cf8"),
             (f"{s['active']}", "Active days", "#2dd4bf"),
             (f"{s['best']['contributionCount']}", f"Best day · {s['best']['date']}", "#a78bfa")]
    t = []
    for i, (big, small, col) in enumerate(tiles):
        x, y = 48 + (i % 2) * 232, 52 + (i // 2) * 122
        t.append(f'<rect x="{x}" y="{y}" width="216" height="106" rx="18" fill="url(#sheen)" stroke="url(#edge)"/>'
                 f'<rect x="{x+20}" y="{y+18}" width="28" height="4" rx="2" fill="{col}"/>'
                 f'<text x="{x+20}" y="{y+62}" font-size="34" font-weight="800" fill="#fff">{big}</text>'
                 f'<text x="{x+20}" y="{y+88}" font-size="13" font-weight="600" fill="#e2e8f0" fill-opacity="0.8">{small}</text>')
    # bar chart
    cx, cy, cw, ch = 560, 92, 590, 176
    mx = max(v for _, v in s["months"]) or 1
    bw = cw / len(s["months"])
    bars = [f'<text x="{cx}" y="{cy-22}" font-size="17" font-weight="800" fill="#fff">Monthly activity</text>',
            f'<line x1="{cx}" y1="{cy+ch}" x2="{cx+cw}" y2="{cy+ch}" stroke="#fff" stroke-opacity="0.2"/>']
    for i, (m, v) in enumerate(s["months"]):
        h = max(4, v / mx * (ch - 30))
        x = cx + i * bw + bw * 0.18
        w = bw * 0.64
        bars.append(f'<rect x="{x:.1f}" y="{cy+ch-h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="7" fill="url(#bar)">'
                    f'<animate attributeName="height" from="0" to="{h:.1f}" dur="1.2s" fill="freeze"/>'
                    f'<animate attributeName="y" from="{cy+ch}" to="{cy+ch-h:.1f}" dur="1.2s" fill="freeze"/></rect>')
        bars.append(f'<text x="{x+w/2:.1f}" y="{cy+ch-h-8:.1f}" font-size="12" font-weight="700" fill="#fff" fill-opacity="0.85" text-anchor="middle">{v}</text>')
        bars.append(f'<text x="{x+w/2:.1f}" y="{cy+ch+20}" font-size="12" font-weight="600" fill="#e2e8f0" fill-opacity="0.7" text-anchor="middle">{MN[int(m[5:])-1]}</text>')
    blobs = ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="0.55"/>' for x, y, r, c in
                    [(150, 60, 260, "#1d4ed8"), (520, 320, 220, "#4338ca"), (900, 40, 260, "#0e7490"), (1150, 300, 220, "#3730a3")])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">
<defs>
  <clipPath id="o"><rect width="{W}" height="{H}" rx="28"/></clipPath>
  <clipPath id="g"><rect x="24" y="24" width="{W-48}" height="{H-48}" rx="24"/></clipPath>
  <filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="55"/></filter>
  <filter id="frost" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="95"/></filter>
  <linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.16"/><stop offset="1" stop-color="#fff" stop-opacity="0.05"/></linearGradient>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.55"/><stop offset="0.5" stop-color="#fff" stop-opacity="0.12"/><stop offset="1" stop-color="#fff" stop-opacity="0.35"/></linearGradient>
  <linearGradient id="bar" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#4f46e5"/><stop offset="1" stop-color="#38bdf8"/></linearGradient>
</defs>
<g clip-path="url(#o)">
  <rect width="{W}" height="{H}" fill="#050816"/>
  <g filter="url(#soft)">{blobs}</g>
  <g clip-path="url(#g)"><g filter="url(#frost)">{blobs}</g><rect width="{W}" height="{H}" fill="#fff" opacity="0.035"/></g>
  <rect x="24" y="24" width="{W-48}" height="{H-48}" rx="24" fill="url(#sheen)" stroke="url(#edge)" stroke-width="1.4"/>
  {''.join(t)}
  {''.join(bars)}
  <text x="{W-48}" y="{H-32}" font-size="11" fill="#fff" fill-opacity="0.45" text-anchor="end">Updated {date.today().isoformat()} · current streak {s['streak']} days</text>
</g>
</svg>'''


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    s = stats(fetch())
    with open(os.path.join(OUT, "activity.svg"), "w") as f:
        f.write(svg(s))
    print(f"total={s['total']} private={s['private']} active={s['active']} streak={s['streak']}")
