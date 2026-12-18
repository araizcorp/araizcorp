import json, os, re, urllib.request
from datetime import datetime, timezone

TOKEN = os.environ.get("TRAFFIC_TOKEN") or os.environ.get("GITHUB_TOKEN")
if not TOKEN:
    raise SystemExit("TRAFFIC_TOKEN is not configured")

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "User-Agent": "AraizCorp-Traffic",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

def gh_get(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)

repos = gh_get("https://api.github.com/users/araizcorp/repos?per_page=100")
rows = []
for repo in repos:
    if repo["private"]:
        continue
    name = repo["name"]
    try:
        clones = gh_get(f"https://api.github.com/repos/araizcorp/{name}/traffic/clones")
        views = gh_get(f"https://api.github.com/repos/araizcorp/{name}/traffic/views")
    except Exception as exc:
        print(f"Skipping {name}: {exc}")
        continue
    rows.append({
        "name": name,
        "url": repo["html_url"],
        "stars": int(repo["stargazers_count"]),
        "forks": int(repo["forks_count"]),
        "clones": int(clones["count"]),
        "unique_cloners": int(clones["uniques"]),
        "views": int(views["count"]),
        "unique_visitors": int(views["uniques"]),
    })

if not rows:
    raise SystemExit("No traffic data returned; verify TRAFFIC_TOKEN permissions")

rows.sort(key=lambda item: (item["clones"], item["views"]), reverse=True)
now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
summary = {
    "updated_at": now,
    "window_days": 14,
    "total_clones": sum(item["clones"] for item in rows),
    "total_views": sum(item["views"] for item in rows),
    "tools": {item["name"]: item for item in rows},
}
with open("traffic_summary.json", "w", encoding="utf-8") as handle:
    json.dump(summary, handle, indent=2, ensure_ascii=False)
    handle.write("\n")

lines = [
    "<!-- TRAFFIC_START -->",
    "## Live Repository Traffic (14-day rolling window)",
    "",
    f"**Total across public repos:** \`{summary['total_clones']}\` clones · \`{summary['total_views']}\` views *(Updated: {now})*",
    "",
    "| Repository | Clones | Unique cloners | Views | Unique visitors | Stars | Forks |",
    "|---|---:|---:|---:|---:|---:|---:|",
]
for item in rows:
    lines.append(
        f"| [{item['name']}]({item['url']}) | {item['clones']} | {item['unique_cloners']} | "
        f"{item['views']} | {item['unique_visitors']} | {item['stars']} | {item['forks']} |"
    )
lines.append("<!-- TRAFFIC_END -->")
block = "\n".join(lines)

with open("README.md", "r", encoding="utf-8") as handle:
    readme = handle.read()
if "<!-- TRAFFIC_START -->" in readme:
    readme = re.sub(r"<!-- TRAFFIC_START -->.*?<!-- TRAFFIC_END -->", block, readme, flags=re.DOTALL)
else:
    readme = readme.rstrip() + "\n\n" + block + "\n"
with open("README.md", "w", encoding="utf-8") as handle:
    handle.write(readme)
