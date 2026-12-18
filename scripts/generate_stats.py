"""Auto-generate animated Spider-Verse SVG analytics cards from live GitHub data.

Uses only Python stdlib so it runs anywhere (locally or in GitHub Actions)
with zero pip installs required. Pure SVG CSS/SMIL animations — zero GIFs.
"""

from __future__ import annotations

import json
import math
import os
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Anmol954")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

HEADERS = {
    "User-Agent": "Anmol954-SpiderVerse-Profile-Bot",
    "Accept": "application/vnd.github+json",
}
if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"


def api_get(url: str) -> dict | list:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_profile_data() -> dict:
    user = api_get(f"https://api.github.com/users/{USERNAME}")
    repos: list[dict] = []
    page = 1
    while True:
        batch = api_get(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&page={page}&sort=updated"
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    lang_counts: Counter[str] = Counter()
    for r in repos:
        lang = r.get("language")
        if lang:
            lang_counts[lang] += 1

    month_counts: Counter[str] = Counter()
    for r in repos:
        pushed = r.get("pushed_at") or r.get("updated_at") or ""
        if len(pushed) >= 7:
            month_counts[pushed[:7]] += 1

    now = datetime.now(timezone.utc)
    months_series: list[tuple[str, int]] = []
    for offset in range(11, -1, -1):
        y = now.year
        m = now.month - offset
        while m <= 0:
            m += 12
            y -= 1
        key = f"{y:04d}-{m:02d}"
        label = datetime(y, m, 1).strftime("%b")
        months_series.append((label, month_counts.get(key, 0)))

    top_repos = sorted(
        [r for r in repos if r.get("name", "").lower() != USERNAME.lower()],
        key=lambda x: (x.get("stargazers_count", 0), x.get("pushed_at") or ""),
        reverse=True,
    )[:8]

    return {
        "username": user.get("login", USERNAME),
        "public_repos": user.get("public_repos", len(repos)),
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "created_year": (user.get("created_at") or "2022")[:4],
        "total_stars": total_stars,
        "languages": lang_counts.most_common(7),
        "total_lang_repos": sum(lang_counts.values()) or 1,
        "months_series": months_series,
        "top_repos": top_repos,
        "updated_utc": now.strftime("%Y-%m-%d %H:%M UTC"),
    }


def xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def render_stats_dashboard(data: dict) -> str:
    palette = ["#FF1E42", "#00E5FF", "#C77DFF", "#FF79C6", "#00FF9F", "#FFFFFF"]
    langs = data["languages"]
    total = data["total_lang_repos"]

    cx, cy, r = 490, 158, 66
    circumference = 2 * math.pi * r
    offset = 0.0
    donut_segments = []
    bar_rows = []
    for i, (lang, count) in enumerate(langs[:6]):
        color = palette[i % len(palette)]
        pct = count / total
        dash = max(pct * circumference - 3, 2)
        donut_segments.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" '
            f'stroke-width="15" stroke-dasharray="{dash:.2f} {circumference:.2f}" '
            f'stroke-dashoffset="-{offset:.2f}" transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += pct * circumference

        y = 78 + i * 32
        bar_rows.append(
            f'<text x="665" y="{y}" font-family="\'Fira Code\',monospace" font-size="11.5" '
            f'font-weight="600" fill="#F0F5FF">{xml_escape(lang[:16])}</text>'
            f'<text x="955" y="{y}" font-family="\'Fira Code\',monospace" font-size="11" '
            f'fill="{color}" text-anchor="end">{count} ({pct*100:.1f}%)</text>'
            f'<rect x="665" y="{y+6}" width="290" height="7" rx="3.5" fill="#17142E"/>'
            f'<rect class="bar-grow" x="665" y="{y+6}" width="{int(pct*290)}" height="7" rx="3.5" fill="{color}"/>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 310" width="100%" height="310">
  <defs>
    <linearGradient id="sdBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070714"/>
      <stop offset="50%" stop-color="#140920"/>
      <stop offset="100%" stop-color="#070C1F"/>
    </linearGradient>
    <linearGradient id="sdBorder" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FF1E42"/>
      <stop offset="50%" stop-color="#8A2BE2"/>
      <stop offset="100%" stop-color="#00E5FF"/>
    </linearGradient>
    <pattern id="sdDots" width="18" height="18" patternUnits="userSpaceOnUse">
      <circle cx="9" cy="9" r="0.8" fill="#FF1E42" fill-opacity="0.14"/>
    </pattern>
    <filter id="sdGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <clipPath id="sdClip"><rect x="2" y="2" width="996" height="306" rx="16"/></clipPath>
    <style>
      .orbit {{ transform-origin: 490px 158px; animation: spinOrbit 18s linear infinite; }}
      .orbit-inner {{ transform-origin: 490px 158px; animation: spinOrbitRev 28s linear infinite; }}
      .kpi-red {{ animation: glowRed 3.2s ease-in-out infinite; }}
      .kpi-blue {{ animation: glowBlue 3.2s ease-in-out 1.6s infinite; }}
      .led-blink {{ animation: ledBlink 1.4s ease-in-out infinite; }}
      .bar-grow {{ transform-box: fill-box; transform-origin: left center; animation: growX 1.6s ease-out both; }}
      @keyframes spinOrbit {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
      @keyframes spinOrbitRev {{ from {{ transform: rotate(360deg); }} to {{ transform: rotate(0deg); }} }}
      @keyframes glowRed {{ 0%, 100% {{ stroke-opacity: 0.95; stroke-width: 1.8; }} 50% {{ stroke-opacity: 0.4; stroke-width: 1.1; }} }}
      @keyframes glowBlue {{ 0%, 100% {{ stroke-opacity: 0.95; stroke-width: 1.8; }} 50% {{ stroke-opacity: 0.4; stroke-width: 1.1; }} }}
      @keyframes ledBlink {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.25; }} }}
      @keyframes growX {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
    </style>
  </defs>
  <g clip-path="url(#sdClip)">
    <rect width="1000" height="310" fill="url(#sdBg)"/>
    <rect width="1000" height="310" fill="url(#sdDots)"/>
    <rect x="0" y="0" width="1000" height="38" fill="#060612" opacity="0.95"/>
    <line x1="0" y1="38" x2="1000" y2="38" stroke="url(#sdBorder)" stroke-width="1.4"/>
    <circle class="led-blink" cx="24" cy="19" r="4" fill="#00FF9F"/>
    <text x="36" y="24" font-family="'Fira Code',monospace" font-size="12" font-weight="700" fill="#FF4D6D" letter-spacing="1.5">SPIDER-HUD // LIVE GITHUB TELEMETRY</text>
    <text x="976" y="24" font-family="'Fira Code',monospace" font-size="10.5" fill="#00E5FF" text-anchor="end">AUTO-SYNC · {xml_escape(data["updated_utc"])}</text>
    <g transform="translate(26, 62)">
      <rect class="kpi-red" width="152" height="96" rx="12" fill="#130D24" stroke="#FF1E42" stroke-width="1.6"/>
      <text x="76" y="48" font-family="'Segoe UI',sans-serif" font-size="38" font-weight="900" fill="#FFFFFF" text-anchor="middle" filter="url(#sdGlow)">{data["public_repos"]}</text>
      <text x="76" y="72" font-family="'Fira Code',monospace" font-size="10.5" font-weight="600" fill="#FF4D6D" text-anchor="middle" letter-spacing="1.2">PUBLIC REPOS</text>
    </g>
    <g transform="translate(194, 62)">
      <rect class="kpi-blue" width="152" height="96" rx="12" fill="#0D1528" stroke="#00E5FF" stroke-width="1.6"/>
      <text x="76" y="48" font-family="'Segoe UI',sans-serif" font-size="38" font-weight="900" fill="#FFFFFF" text-anchor="middle" filter="url(#sdGlow)">{data["total_stars"]}</text>
      <text x="76" y="72" font-family="'Fira Code',monospace" font-size="10.5" font-weight="600" fill="#00E5FF" text-anchor="middle" letter-spacing="1.2">TOTAL STARS</text>
    </g>
    <g transform="translate(26, 174)">
      <rect class="kpi-blue" width="152" height="96" rx="12" fill="#0D1528" stroke="#00E5FF" stroke-width="1.6"/>
      <text x="76" y="48" font-family="'Segoe UI',sans-serif" font-size="34" font-weight="900" fill="#FFFFFF" text-anchor="middle">{data["followers"]} / {data["following"]}</text>
      <text x="76" y="72" font-family="'Fira Code',monospace" font-size="10" font-weight="600" fill="#00E5FF" text-anchor="middle" letter-spacing="1">FOLLOWERS / ING</text>
    </g>
    <g transform="translate(194, 174)">
      <rect class="kpi-red" width="152" height="96" rx="12" fill="#130D24" stroke="#FF1E42" stroke-width="1.6"/>
      <text x="76" y="48" font-family="'Segoe UI',sans-serif" font-size="34" font-weight="900" fill="#FFFFFF" text-anchor="middle">{xml_escape(data["created_year"])}</text>
      <text x="76" y="72" font-family="'Fira Code',monospace" font-size="10.5" font-weight="600" fill="#FF4D6D" text-anchor="middle" letter-spacing="1.2">ACTIVE SINCE</text>
    </g>
    <g class="orbit"><circle cx="{cx}" cy="{cy}" r="85" fill="none" stroke="#FF1E42" stroke-width="1.2" stroke-dasharray="10,7" opacity="0.65"/></g>
    <g class="orbit-inner"><circle cx="{cx}" cy="{cy}" r="93" fill="none" stroke="#00E5FF" stroke-width="0.9" stroke-dasharray="4,10" opacity="0.45"/></g>
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#181533" stroke-width="15"/>
    {"".join(donut_segments)}
    <text x="{cx}" y="{cy - 4}" font-family="'Segoe UI',sans-serif" font-size="22" font-weight="900" fill="#FFFFFF" text-anchor="middle">{len(langs)}</text>
    <text x="{cx}" y="{cy + 14}" font-family="'Fira Code',monospace" font-size="9.5" fill="#00E5FF" text-anchor="middle" letter-spacing="1">LANGUAGES</text>
    <line x1="634" y1="62" x2="634" y2="270" stroke="url(#sdBorder)" stroke-width="1" stroke-dasharray="4,4" opacity="0.45"/>
    <text x="665" y="57" font-family="'Fira Code',monospace" font-size="11" font-weight="700" fill="#00E5FF" letter-spacing="1.4">// REPOSITORY LANGUAGE SHARE</text>
    {"".join(bar_rows)}
  </g>
  <rect x="2" y="2" width="996" height="306" rx="16" fill="none" stroke="url(#sdBorder)" stroke-width="1.8"/>
</svg>
'''


def render_activity_graph(data: dict) -> str:
    series = data["months_series"]
    max_val = max((v for _, v in series), default=1) or 1
    peak_label = max(series, key=lambda kv: kv[1])[0]

    left, right, top, bottom = 68, 956, 76, 224
    w = right - left
    h = bottom - top

    pts = []
    nodes = []
    x_labels = []
    peak_x, peak_y = left, bottom
    for i, (label, val) in enumerate(series):
        x = left + (i / (len(series) - 1)) * w
        y = bottom - (val / max_val) * (h - 14)
        pts.append((x, y))
        is_peak = val == max_val and val > 0 and label == peak_label
        if is_peak:
            peak_x, peak_y = x, y
        color = "#FF1E42" if is_peak else "#00E5FF"
        nodes.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{"6" if is_peak else "4.5"}" '
            f'fill="#070714" stroke="{color}" stroke-width="{"2.8" if is_peak else "2.2"}"/>'
        )
        if val > 0:
            nodes.append(
                f'<text x="{x:.1f}" y="{y - 12:.1f}" font-family="\'Fira Code\',monospace" '
                f'font-size="{"11" if is_peak else "10"}" font-weight="700" '
                f'fill="{"#FF4D6D" if is_peak else "#FFFFFF"}" text-anchor="middle">{val}</text>'
            )
        x_labels.append(
            f'<text x="{x:.1f}" y="246" font-family="\'Fira Code\',monospace" '
            f'font-size="10.5" fill="{"#FF4D6D" if is_peak else "#9AA8D6"}" '
            f'font-weight="{"700" if is_peak else "400"}" text-anchor="middle">{label}</text>'
        )

    line_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area_d = f"{line_d} L {right},{bottom} L {left},{bottom} Z"

    grid_lines = []
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        gy = bottom - frac * (h - 14)
        gv = round(max_val * frac)
        grid_lines.append(
            f'<line x1="{left}" y1="{gy:.1f}" x2="{right}" y2="{gy:.1f}" stroke="#2A244A" stroke-width="0.9" stroke-dasharray="3,4"/>'
            f'<text x="{left - 12}" y="{gy + 4:.1f}" font-family="\'Fira Code\',monospace" font-size="10" fill="#7D8AB8" text-anchor="end">{gv}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 272" width="100%" height="272">
  <defs>
    <linearGradient id="agBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#070714"/>
      <stop offset="50%" stop-color="#14081E"/>
      <stop offset="100%" stop-color="#070B1E"/>
    </linearGradient>
    <linearGradient id="agArea" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FF1E42" stop-opacity="0.44"/>
      <stop offset="55%" stop-color="#8A2BE2" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#00E5FF" stop-opacity="0.02"/>
    </linearGradient>
    <linearGradient id="agLine" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FF1E42"/>
      <stop offset="50%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#00E5FF"/>
    </linearGradient>
    <filter id="agGlow" x="-20%" y="-30%" width="140%" height="160%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <path id="pulsePath" d="{line_d}"/>
    <clipPath id="agClip"><rect x="2" y="2" width="996" height="268" rx="16"/></clipPath>
    <style>
      .draw-line {{ stroke-dasharray: 1400; stroke-dashoffset: 1400; animation: drawPulse 2.4s ease-out forwards; }}
      .radar-ring {{ transform-origin: {peak_x:.1f}px {peak_y:.1f}px; animation: radarPing 2.2s ease-out infinite; }}
      @keyframes drawPulse {{ to {{ stroke-dashoffset: 0; }} }}
      @keyframes radarPing {{ 0% {{ transform: scale(1); opacity: 0.9; }} 100% {{ transform: scale(4.2); opacity: 0; }} }}
    </style>
  </defs>
  <g clip-path="url(#agClip)">
    <rect width="1000" height="272" fill="url(#agBg)"/>
    <rect x="0" y="0" width="1000" height="38" fill="#060612" opacity="0.95"/>
    <line x1="0" y1="38" x2="1000" y2="38" stroke="url(#agLine)" stroke-width="1.3"/>
    <text x="24" y="24" font-family="'Fira Code',monospace" font-size="12" font-weight="700" fill="#00E5FF" letter-spacing="1.5">SPIDER-SENSE // REPOSITORY ACTIVITY PULSE (LAST 12 MONTHS)</text>
    <text x="976" y="24" font-family="'Fira Code',monospace" font-size="10.5" fill="#FF4D6D" text-anchor="end">PEAK {max_val} ({peak_label.upper()})</text>
    {"".join(grid_lines)}
    <path d="{area_d}" fill="url(#agArea)"/>
    <path class="draw-line" d="{line_d}" fill="none" stroke="url(#agLine)" stroke-width="2.8" filter="url(#agGlow)"/>
    <circle r="5.5" fill="#FFFFFF" filter="url(#agGlow)">
      <animateMotion dur="5s" repeatCount="indefinite" rotate="auto"><mpath href="#pulsePath"/></animateMotion>
    </circle>
    <circle class="radar-ring" cx="{peak_x:.1f}" cy="{peak_y:.1f}" r="6" fill="none" stroke="#FF1E42" stroke-width="2"/>
    {"".join(nodes)}
    {"".join(x_labels)}
  </g>
  <rect x="2" y="2" width="996" height="268" rx="16" fill="none" stroke="url(#agLine)" stroke-width="1.6"/>
</svg>
'''


def render_projects_grid(data: dict) -> str:
    repos = data["top_repos"]
    cards = []
    for idx, repo in enumerate(repos[:8]):
        col = idx % 2
        row = idx // 2
        x = 24 + col * 488
        y = 22 + row * 120
        accent = "#FF1E42" if (idx % 3 == 0 or idx == 5) else "#00E5FF"
        text_accent = "#FF4D6D" if accent == "#FF1E42" else "#00E5FF"

        name = xml_escape((repo.get("name") or "project")[:34])
        lang = xml_escape((repo.get("language") or "Analytics / Docs")[:20])
        stars = repo.get("stargazers_count", 0)
        desc_raw = (repo.get("description") or "Built & maintained on GitHub by Anmol Madhav.").strip()
        if len(desc_raw) > 74:
            desc_raw = desc_raw[:71] + "..."
        desc = xml_escape(desc_raw)
        pushed = (repo.get("pushed_at") or repo.get("updated_at") or "")[:10]

        cards.append(
            f'<g transform="translate({x}, {y})">'
            f'<rect width="464" height="104" rx="12" fill="#100D22" stroke="{accent}" stroke-width="1.4" stroke-opacity="0.82"/>'
            f'<rect x="0" y="0" width="6" height="104" rx="2" fill="{accent}"/>'
            f'<text x="22" y="31" font-family="\'Segoe UI\',sans-serif" font-size="14.5" font-weight="800" fill="#FFFFFF">{name}</text>'
            f'<text x="442" y="30" font-family="\'Fira Code\',monospace" font-size="11" font-weight="700" fill="{text_accent}" text-anchor="end">★ {stars}</text>'
            f'<text x="22" y="54" font-family="\'Segoe UI\',sans-serif" font-size="11.5" fill="#BFC8E6">{desc}</text>'
            f'<rect x="22" y="69" width="118" height="21" rx="5" fill="#1A1230" stroke="{accent}" stroke-width="0.9"/>'
            f'<text x="81" y="83" font-family="\'Fira Code\',monospace" font-size="10" fill="{text_accent}" text-anchor="middle">{lang}</text>'
            f'<text x="442" y="83" font-family="\'Fira Code\',monospace" font-size="10" fill="#8D99C9" text-anchor="end">UPDATED {pushed}</text>'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 508" width="100%" height="508">
  <defs>
    <linearGradient id="pgBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#060612"/>
      <stop offset="50%" stop-color="#13081C"/>
      <stop offset="100%" stop-color="#06091A"/>
    </linearGradient>
    <pattern id="pgDots" width="18" height="18" patternUnits="userSpaceOnUse">
      <circle cx="9" cy="9" r="0.8" fill="#00E5FF" fill-opacity="0.1"/>
    </pattern>
    <clipPath id="pgClip"><rect x="2" y="2" width="996" height="504" rx="16"/></clipPath>
  </defs>
  <g clip-path="url(#pgClip)">
    <rect width="1000" height="508" fill="url(#pgBg)"/>
    <rect width="1000" height="508" fill="url(#pgDots)"/>
    {"".join(cards)}
  </g>
</svg>
'''


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_profile_data()
    (ASSETS_DIR / "stats-dashboard.svg").write_text(render_stats_dashboard(data), encoding="utf-8")
    (ASSETS_DIR / "activity-graph.svg").write_text(render_activity_graph(data), encoding="utf-8")
    (ASSETS_DIR / "projects.svg").write_text(render_projects_grid(data), encoding="utf-8")
    print(
        f"Updated animated SVGs for {data['username']}: "
        f"{data['public_repos']} repos, {data['total_stars']} stars, "
        f"{data['followers']} followers"
    )


if __name__ == "__main__":
    main()
