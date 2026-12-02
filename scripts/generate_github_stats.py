import json
import os
import urllib.error
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Surya538")
TOKEN = os.environ["GITHUB_TOKEN"]
API = "https://api.github.com"
HEADERS = {
    "Accept": "application/vnd.github+json",
    "Authorization": f"Bearer {TOKEN}",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "github-profile-stats-generator",
}

def api_get(url):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

def fetch_profile():
    return api_get(f"{API}/users/{USERNAME}")

def fetch_repositories():
    repos = []
    page = 1
    while True:
        batch = api_get(
            f"{API}/users/{USERNAME}/repos?type=owner&sort=updated&per_page=100&page={page}"
        )
        if not batch:
            break
        repos.extend(repo for repo in batch if not repo.get("fork") and not repo.get("private"))
        if len(batch) < 100:
            break
        page += 1
    return repos

def fetch_languages(repos):
    totals = Counter()
    for repo in repos:
        try:
            languages = api_get(repo["languages_url"])
            totals.update(languages)
        except (urllib.error.URLError, KeyError, ValueError) as error:
            print(f"Skipping language data for {repo.get('name', 'unknown')}: {error}")
    return totals

def svg_card(title, width, height, body, subtitle=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#080d20"/><stop offset="100%" stop-color="#151238"/>
  </linearGradient>
  <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0%" stop-color="#22d3ee"/><stop offset="100%" stop-color="#a78bfa"/>
  </linearGradient>
</defs>
<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="14" fill="url(#bg)" stroke="#334155"/>
<text x="25" y="36" fill="#22d3ee" font-family="Segoe UI,Arial,sans-serif" font-size="18" font-weight="700">{escape(title)}</text>
{f'<text x="25" y="57" fill="#94a3b8" font-family="Segoe UI,Arial,sans-serif" font-size="10">{escape(subtitle)}</text>' if subtitle else ''}
{body}
</svg>'''

def make_stats(profile, repos):
    stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    forks = sum(repo.get("forks_count", 0) for repo in repos)
    values = [
        ("Public repositories", len(repos)),
        ("Total stars", stars),
        ("Total forks", forks),
        ("Followers", profile.get("followers", 0)),
    ]
    positions = [(25, 95), (260, 95), (25, 155), (260, 155)]
    body = ""
    for (label, value), (x, y) in zip(values, positions):
        body += f'<text x="{x}" y="{y}" fill="#f8fafc" font-family="Segoe UI,Arial,sans-serif" font-size="24" font-weight="700">{value:,}</text>'
        body += f'<text x="{x}" y="{y+19}" fill="#94a3b8" font-family="Segoe UI,Arial,sans-serif" font-size="12">{escape(label)}</text>'
    return svg_card("GitHub Statistics", 495, 195, body, "Public, non-fork repositories")

def make_languages(languages):
    total = sum(languages.values())
    if not total:
        body = '<text x="25" y="105" fill="#cbd5e1" font-family="Segoe UI,Arial,sans-serif" font-size="13">No public repository language data found yet.</text>'
        return svg_card("Most Used Languages", 495, 190, body)
    palette = ["#22d3ee", "#a78bfa", "#60a5fa", "#34d399", "#fbbf24", "#fb7185", "#c084fc", "#2dd4bf"]
    top = languages.most_common(8)
    x, y, bar_width = 25, 72, 445
    body = f'<rect x="{x}" y="{y}" width="{bar_width}" height="10" rx="5" fill="#263247"/>'
    offset = 0
    for index, (name, size) in enumerate(top):
        segment = bar_width * size / total
        body += f'<rect x="{x+offset:.2f}" y="{y}" width="{max(segment, 1):.2f}" height="10" fill="{palette[index % len(palette)]}"/>'
        offset += segment
    for index, (name, size) in enumerate(top):
        col = index % 2
        row = index // 2
        tx = 25 + col * 230
        ty = 112 + row * 29
        color = palette[index % len(palette)]
        percent = size * 100 / total
        body += f'<circle cx="{tx+5}" cy="{ty-4}" r="4" fill="{color}"/>'
        body += f'<text x="{tx+17}" y="{ty}" fill="#e2e8f0" font-family="Segoe UI,Arial,sans-serif" font-size="12">{escape(name)}</text>'
        body += f'<text x="{tx+205}" y="{ty}" text-anchor="end" fill="#94a3b8" font-family="Segoe UI,Arial,sans-serif" font-size="12">{percent:.1f}%</text>'
    return svg_card("Most Used Languages", 495, 235, body, "Based on code bytes in public, non-fork repositories")

def main():
    profile = fetch_profile()
    repos = fetch_repositories()
    languages = fetch_languages(repos)
    output = Path("assets")
    output.mkdir(parents=True, exist_ok=True)
    (output / "github-stats.svg").write_text(make_stats(profile, repos), encoding="utf-8")
    (output / "top-languages.svg").write_text(make_languages(languages), encoding="utf-8")
    print(f"Generated cards for {USERNAME}: {len(repos)} public non-fork repositories.")

if __name__ == "__main__":
    main()
