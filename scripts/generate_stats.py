#!/usr/bin/env python3
"""Generate Roronoa Zoro-themed GitHub stats SVGs for krishkumarcodes."""

import datetime
import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USER", "krishkumarcodes")
OUT_DIR = Path(os.environ.get("STATS_OUT_DIR", "dist-stats"))

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    followers {
      totalCount
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
    }
    repositories(
      first: 100
      privacy: PUBLIC
      isFork: false
      ownerAffiliations: [OWNER]
      orderBy: {field: PUSHED_AT, direction: DESC}
    ) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


def fetch_github_stats(username: str, token: str | None) -> dict:
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "krishkumarcodes-stats-generator",
    }
    if token:
        headers["Authorization"] = f"bearer {token}"

    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=payload, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data and not data.get("data"):
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def compute_rank(contributions: int, commits: int, stars: int, repos: int) -> tuple[str, float]:
    score = contributions * 1.2 + commits * 1.0 + stars * 15 + repos * 5
    if score >= 500:
        return "S+", 0.92
    if score >= 300:
        return "S", 0.84
    if score >= 180:
        return "A+", 0.76
    if score >= 100:
        return "A", 0.66
    return "B+", 0.55


def render_combat_record_svg(user_data: dict, updated_str: str) -> str:
    cc = user_data.get("contributionsCollection") or {}
    cal = cc.get("contributionCalendar") or {}
    total_contrib = int(cal.get("totalContributions") or 0)
    commits = int(cc.get("totalCommitContributions") or 0)
    prs = int(cc.get("totalPullRequestContributions") or 0)
    issues = int(cc.get("totalIssueContributions") or 0)
    followers = int((user_data.get("followers") or {}).get("totalCount") or 0)

    repos_conn = user_data.get("repositories") or {}
    repo_nodes = repos_conn.get("nodes") or []
    repo_count = int(repos_conn.get("totalCount") or len(repo_nodes))
    total_stars = sum(int(r.get("stargazerCount") or 0) for r in repo_nodes)

    rank, pct = compute_rank(total_contrib, commits, total_stars, repo_count)
    radius = 44
    circumference = 2 * 3.14159265 * radius
    dash_offset = circumference * (1.0 - pct)

    rows = [
        ("Yearly Contributions", f"{total_contrib:,}", "#00FF41"),
        ("Commits (This Year)", f"{commits:,}", "#E6EDF3"),
        ("Public Repositories", f"{repo_count:,}", "#E6EDF3"),
        ("Stars Earned", f"{total_stars:,}", "#00FF41"),
        ("PRs & Issues", f"{prs + issues:,}", "#E6EDF3"),
        ("Followers", f"{followers:,}", "#E6EDF3"),
    ]

    rows_svg = []
    y = 66
    for idx, (label, value, val_color) in enumerate(rows):
        rows_svg.append(
            f'<g transform="translate(24, {y + idx * 22})">'
            f'<circle cx="4" cy="-4" r="2.5" fill="#00FF41" fill-opacity="0.85"/>'
            f'<text x="16" y="0" font-family="\'JetBrains Mono\', \'Fira Code\', monospace" font-size="11.5" fill="#8B949E">{html.escape(label)}</text>'
            f'<text x="278" y="0" text-anchor="end" font-family="\'JetBrains Mono\', \'Fira Code\', monospace" font-size="12" font-weight="700" fill="{val_color}">{html.escape(value)}</text>'
            f'</g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 495 215" width="495" height="215" fill="none">
  <defs>
    <linearGradient id="cardBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#080C12"/>
      <stop offset="100%" stop-color="#0D1117"/>
    </linearGradient>
    <radialGradient id="rankAura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#00FF41" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#00FF41" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect x="2" y="2" width="491" height="211" rx="12" fill="url(#cardBg)" stroke="#00FF41" stroke-opacity="0.45" stroke-width="1.3"/>
  <path d="M 14 26 L 14 14 L 26 14" stroke="#00FF41" stroke-width="1.6" stroke-linecap="round"/>
  <path d="M 469 14 L 481 14 L 481 26" stroke="#00FF41" stroke-width="1.6" stroke-linecap="round"/>

  <circle cx="28" cy="29" r="3.5" fill="#00FF41"/>
  <text x="40" y="33" font-family="'JetBrains Mono', 'Fira Code', monospace" font-size="12.5" font-weight="700" letter-spacing="1.2" fill="#00FF41">
    COMBAT RECORD // GITHUB TELEMETRY
  </text>
  <line x1="22" y1="45" x2="473" y2="45" stroke="#00FF41" stroke-opacity="0.18" stroke-width="1"/>

  {''.join(rows_svg)}

  <!-- Right Rank Dial -->
  <g transform="translate(402, 120)">
    <circle cx="0" cy="0" r="60" fill="url(#rankAura)"/>
    <circle cx="0" cy="0" r="{radius}" stroke="#1F2937" stroke-width="7"/>
    <circle cx="0" cy="0" r="{radius}" stroke="#00FF41" stroke-width="7" stroke-linecap="round"
            stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dash_offset:.2f}"
            transform="rotate(-90)"/>
    <text x="0" y="5" text-anchor="middle" font-family="'Segoe UI', 'Inter', sans-serif" font-size="24" font-weight="800" fill="#FFFFFF">{html.escape(rank)}</text>
    <text x="0" y="23" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.5" font-weight="700" letter-spacing="1.4" fill="#00FF41">SANTORYU</text>
  </g>

  <text x="472" y="200" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9" fill="#6E7681">
    SYNCED {html.escape(updated_str)}
  </text>
</svg>
"""


def render_language_arsenal_svg(user_data: dict, updated_str: str) -> str:
    repos_conn = user_data.get("repositories") or {}
    repo_nodes = repos_conn.get("nodes") or []

    lang_totals: dict[str, int] = {}
    lang_colors: dict[str, str] = {}

    for repo in repo_nodes:
        edges = (repo.get("languages") or {}).get("edges") or []
        for edge in edges:
            size = int(edge.get("size") or 0)
            node = edge.get("node") or {}
            name = node.get("name")
            color = node.get("color") or "#00FF41"
            if name and size > 0:
                lang_totals[name] = lang_totals.get(name, 0) + size
                if name not in lang_colors:
                    lang_colors[name] = color

    total_bytes = sum(lang_totals.values()) or 1
    sorted_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:6]
    emerald_palette = ["#00FF41", "#00DC38", "#10B981", "#059669", "#047857", "#065F46"]

    # Stacked top progress bar segments (width 447)
    bar_width = 447.0
    x_cursor = 0.0
    bar_segments = []
    shown_bytes = sum(size for _, size in sorted_langs)
    for idx, (name, size) in enumerate(sorted_langs):
        seg_w = max(4.0, (size / total_bytes) * bar_width)
        color = emerald_palette[idx % len(emerald_palette)]
        bar_segments.append(
            f'<rect x="{x_cursor:.2f}" y="0" width="{seg_w:.2f}" height="10" fill="{color}"/>'
        )
        x_cursor += seg_w
    if x_cursor < bar_width and total_bytes > shown_bytes:
        bar_segments.append(
            f'<rect x="{x_cursor:.2f}" y="0" width="{bar_width - x_cursor:.2f}" height="10" fill="#1B2A22"/>'
        )

    # 2 columns x 3 rows of language telemetry bars (symmetric 24px left & right margins)
    lang_rows = []
    for idx, (name, size) in enumerate(sorted_langs):
        pct = (size / total_bytes) * 100.0
        col = idx % 2
        row = idx // 2
        gx = 24 + col * 235
        gy = 92 + row * 35
        color = emerald_palette[idx % len(emerald_palette)]
        track_w = 212.0
        fill_w = max(5.0, (pct / 100.0) * track_w)
        lang_rows.append(
            f'<g transform="translate({gx}, {gy})">'
            f'<circle cx="5" cy="-4" r="4" fill="{color}"/>'
            f'<text x="15" y="0" font-family="\'JetBrains Mono\', \'Fira Code\', monospace" font-size="11.5" font-weight="700" fill="#E6EDF3">{html.escape(name)}</text>'
            f'<text x="212" y="0" text-anchor="end" font-family="\'JetBrains Mono\', \'Fira Code\', monospace" font-size="11" font-weight="600" fill="#00FF41">{pct:.1f}%</text>'
            f'<rect x="0" y="7" width="{track_w}" height="5.5" rx="2.75" fill="#161B22"/>'
            f'<rect x="0" y="7" width="{fill_w:.2f}" height="5.5" rx="2.75" fill="{color}"/>'
            f'</g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 495 215" width="495" height="215" fill="none">
  <defs>
    <linearGradient id="langBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#080C12"/>
      <stop offset="100%" stop-color="#0D1117"/>
    </linearGradient>
    <clipPath id="stackedClip">
      <rect x="0" y="0" width="447" height="10" rx="5"/>
    </clipPath>
  </defs>

  <rect x="2" y="2" width="491" height="211" rx="12" fill="url(#langBg)" stroke="#00FF41" stroke-opacity="0.45" stroke-width="1.3"/>
  <path d="M 14 26 L 14 14 L 26 14" stroke="#00FF41" stroke-width="1.6" stroke-linecap="round"/>
  <path d="M 469 14 L 481 14 L 481 26" stroke="#00FF41" stroke-width="1.6" stroke-linecap="round"/>

  <circle cx="28" cy="29" r="3.5" fill="#00FF41"/>
  <text x="40" y="33" font-family="'JetBrains Mono', 'Fira Code', monospace" font-size="12.5" font-weight="700" letter-spacing="1.2" fill="#00FF41">
    CODE ARSENAL // TOP LANGUAGES
  </text>
  <line x1="22" y1="45" x2="473" y2="45" stroke="#00FF41" stroke-opacity="0.18" stroke-width="1"/>

  <!-- Stacked Summary Bar -->
  <g transform="translate(24, 57)">
    <rect x="0" y="0" width="447" height="10" rx="5" fill="#161B22"/>
    <g clip-path="url(#stackedClip)">
      {''.join(bar_segments)}
    </g>
  </g>

  {''.join(lang_rows)}

  <text x="472" y="200" text-anchor="end" font-family="'JetBrains Mono', monospace" font-size="9" fill="#6E7681">
    BYTE-WEIGHTED • {html.escape(updated_str)}
  </text>
</svg>
"""


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    updated_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d UTC")

    user_data = fetch_github_stats(USERNAME, token)
    combat_svg = render_combat_record_svg(user_data, updated_str)
    lang_svg = render_language_arsenal_svg(user_data, updated_str)

    (OUT_DIR / "combat-record.svg").write_text(combat_svg, encoding="utf-8")
    (OUT_DIR / "language-arsenal.svg").write_text(lang_svg, encoding="utf-8")
    print(f"Generated stats SVGs for {USERNAME} in {OUT_DIR}/")


if __name__ == "__main__":
    main()
