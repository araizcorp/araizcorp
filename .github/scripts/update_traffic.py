import base64, json, os, re, urllib.request
from datetime import datetime, timezone

TOKEN = os.environ.get("TRAFFIC_TOKEN") or os.environ.get("GITHUB_TOKEN")
HEADERS = {"Authorization": f"token {TOKEN}", "User-Agent": "AraizCorp-Traffic", "Accept": "application/vnd.github+json"}

def gh_get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=15) as r:
        return json.load(r)

repos = gh_get("https://api.github.com/users/araizcorp/repos?per_page=100")
rows = []
for repo in repos:
    if repo["private"]:
        continue
    name = repo["name"]
    try:
        cl = gh_get(f"https://api.github.com/repos/araizcorp/{name}/traffic/clones")
        vw = gh_get(f"https://api.github.com/repos/araizcorp/{name}/traffic/views")
        rows.append({
            "name": name, "url": repo["html_url"], "stars": repo["stargazers_count"],
            "clones": cl["count"], "unique_cloners": cl["uniques"],
            "views": vw["count"], "unique_visitors": vw["uniques"],
        })
    except Exception:
        pass

if not rows:
    raise SystemExit("No traffic data returned (check TRAFFIC_TOKEN secret)")

rows.sort(key=lambda x: (x["clones"], x["views"]), reverse=True)
tot_clones = sum(r["clones"] for r in rows)
tot_uniq_cl = sum(r["unique_cloners"] for r in rows)
tot_views = sum(r["views"] for r in rows)
tot_stars = sum(r["stars"] for r in rows)
now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

lines = [
    "<!-- TRAFFIC_START -->",
    "## Live Repository Traffic & Impact (14-Day Rolling + History)",
    "",
    f"**Total across public repos:** `{tot_clones}` clones (`{tot_uniq_cl}` unique cloners) · `{tot_views}` views · `{tot_stars}` stars *(Updated: {now})*",
    "",
    "| Repository | Clones | Unique Cloners | Views | Stars |",
    "|---|---:|---:|---:|---:|",
]
for r in rows:
    lines.append(f"| [{r['name']}]({r['url']}) | {r['clones']} | {r['unique_cloners']} | {r['views']} | {r['stars']} |")
lines.append("<!-- TRAFFIC_END -->")
block = "\n".join(lines)

with open("README.md", "r", encoding="utf-8") as f:
    readme = f.read()
readme = re.sub(r"<!-- TRAFFIC_START -->.*?<!-- TRAFFIC_END -->", block, readme, flags=re.DOTALL)
with open("README.md", "w", encoding="utf-8") as f:
    f.write(readme)
