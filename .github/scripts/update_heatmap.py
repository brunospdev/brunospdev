#!/usr/bin/env python3
"""Fetch real GitHub contributions for brunospdev and generate Framer-style animated SVGs."""

import datetime
import pathlib
import re
import urllib.request

USERNAME = "brunospdev"
ROOT = pathlib.Path(__file__).resolve().parents[2]
ASSETS_DIR = ROOT / "assets"

THEMES = {
    "dark": {
        "bg": "#0C0C0E",
        "border": "#232329",
        "glow": "#22C55E",
        "title": "#FAFAFA",
        "muted": "#8E8E98",
        "subtle": "#5C5C66",
        "pill_bg": "#151519",
        "pill_border": "#26262E",
        "levels": ["#16161B", "#0E3A24", "#15633A", "#1E9E56", "#4ADE80"],
        "cell_stroke": "#1F1F26",
        "shimmer": "rgba(74, 222, 128, 0.14)",
    },
    "light": {
        "bg": "#FFFFFF",
        "border": "#E4E4E7",
        "glow": "#16A34A",
        "title": "#09090B",
        "muted": "#52525B",
        "subtle": "#A1A1AA",
        "pill_bg": "#F4F4F5",
        "pill_border": "#E4E4E7",
        "levels": ["#F1F5F9", "#BBF7D0", "#86EFAC", "#22C55E", "#15803D"],
        "cell_stroke": "#E2E8F0",
        "shimmer": "rgba(22, 163, 74, 0.14)",
    },
}

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fetch_contributions(username: str):
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="replace")

    m_total = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    total = m_total.group(1) if m_total else "0"

    raw_cells = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html)
    by_date = {}
    for date_str, level_str in raw_cells:
        by_date[date_str] = int(level_str)

    sorted_dates = sorted(by_date.keys())
    return total, [(d, by_date[d]) for d in sorted_dates]


def build_svg(total: str, days: list[tuple[str, int]], mode: str) -> str:
    t = THEMES[mode]
    active_days = sum(1 for _, lvl in days if lvl > 0)

    # Align start to Sunday so rows 0..6 map cleanly to Sun..Sat
    if not days:
        return ""

    first_dt = datetime.date.fromisoformat(days[0][0])
    # weekday(): Mon=0..Sun=6 -> Sunday offset = (weekday + 1) % 7
    sun_offset = (first_dt.weekday() + 1) % 7
    start_sunday = first_dt - datetime.timedelta(days=sun_offset)

    day_map = {datetime.date.fromisoformat(d): lvl for d, lvl in days}
    last_dt = datetime.date.fromisoformat(days[-1][0])
    total_days = (last_dt - start_sunday).days + 1
    num_weeks = (total_days + 6) // 7

    # Keep last 53 weeks max so it fits 1000px cleanly
    if num_weeks > 53:
        start_sunday += datetime.timedelta(days=(num_weeks - 53) * 7)
        num_weeks = 53

    # Layout constants
    width = 1000
    height = 258
    cell = 13.5
    gap = 4.0
    step = cell + gap
    grid_w = num_weeks * step - gap
    grid_x = (width - grid_w) / 2
    grid_y = 106

    # Month labels
    month_labels = []
    seen_month = None
    last_label_x = -999
    for w in range(num_weeks):
        col_date = start_sunday + datetime.timedelta(days=w * 7)
        if col_date.month != seen_month:
            seen_month = col_date.month
            x = grid_x + w * step
            if x - last_label_x >= 42:
                month_labels.append(
                    f'<text x="{x:.1f}" y="{grid_y - 12}" class="mono" font-size="10.5" fill="{t["subtle"]}">{MONTH_NAMES[col_date.month - 1]}</text>'
                )
                last_label_x = x

    # Cells
    rects = []
    for w in range(num_weeks):
        for d in range(7):
            cur = start_sunday + datetime.timedelta(days=w * 7 + d)
            if cur > last_dt or cur < first_dt:
                continue
            lvl = day_map.get(cur, 0)
            x = grid_x + w * step
            y = grid_y + d * step
            fill = t["levels"][min(lvl, 4)]
            extra_cls = ""
            if lvl >= 3:
                delay = ((w * 7 + d) % 9) * 0.35
                extra_cls = f' class="cell-hi" style="animation-delay:{delay:.2f}s"'
            stroke_attr = f' stroke="{t["cell_stroke"]}" stroke-width="0.6"' if lvl == 0 else ""
            rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="3.5" fill="{fill}"{stroke_attr}{extra_cls} />'
            )

    # Legend squares
    legend_x = width - 166
    legend_y = 48
    legend_rects = []
    for idx, color in enumerate(t["levels"]):
        lx = legend_x + 36 + idx * 16
        legend_rects.append(
            f'<rect x="{lx}" y="{legend_y - 9}" width="11" height="11" rx="2.8" fill="{color}" />'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="GitHub Contribution Heatmap — {total} contributions in the last year">
  <defs>
    <radialGradient id="hmGlow_{mode}" cx="15%" cy="0%" r="55%">
      <stop offset="0%" stop-color="{t['glow']}" stop-opacity="0.11" />
      <stop offset="100%" stop-color="{t['bg']}" stop-opacity="0" />
    </radialGradient>
    <linearGradient id="sweep_{mode}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['glow']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{t['glow']}" stop-opacity="0.14" />
      <stop offset="100%" stop-color="{t['glow']}" stop-opacity="0" />
    </linearGradient>
    <clipPath id="gridClip_{mode}">
      <rect x="{grid_x:.1f}" y="{grid_y:.1f}" width="{grid_w:.1f}" height="{7 * step - gap:.1f}" rx="6" />
    </clipPath>
    <style>
      .sans {{ font-family: 'SF Pro Display', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: 'SF Mono', 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      @keyframes pulseDot {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes cellPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.68; }}
      }}
      @keyframes sweepAcross {{
        0% {{ transform: translateX(-220px); }}
        55%, 100% {{ transform: translateX(1120px); }}
      }}
      .dot {{ animation: pulseDot 2.4s ease-in-out infinite; }}
      .cell-hi {{ animation: cellPulse 3.6s ease-in-out infinite; }}
      .sweep {{ animation: sweepAcross 7.5s ease-in-out infinite; }}
    </style>
  </defs>

  <!-- Framer Bento Card -->
  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="20" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.5" />
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="20" fill="url(#hmGlow_{mode})" />

  <!-- Top Header -->
  <g transform="translate(36, 40)">
    <circle cx="5" cy="-4" r="3.8" fill="{t['glow']}" class="dot" />
    <text x="17" y="0" class="mono" font-size="11" fill="{t['muted']}" letter-spacing="1.4">CONTRIBUTION HEATMAP · LIVE</text>
  </g>

  <text x="36" y="72" class="sans" font-size="24" font-weight="600" fill="{t['title']}" letter-spacing="-0.6">{total} <tspan font-size="15" font-weight="400" fill="{t['muted']}">contributions in the last year</tspan></text>

  <!-- Active days pill -->
  <g transform="translate(428, 52)">
    <rect x="0" y="0" width="128" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
    <text x="64" y="15.5" text-anchor="middle" class="mono" font-size="11" fill="{t['muted']}">{active_days} active days</text>
  </g>

  <!-- Legend -->
  <text x="{legend_x}" y="{legend_y}" class="mono" font-size="10.5" fill="{t['subtle']}">Less</text>
  {"".join(legend_rects)}
  <text x="{legend_x + 122}" y="{legend_y}" class="mono" font-size="10.5" fill="{t['subtle']}">More</text>

  <!-- Month labels -->
  {"".join(month_labels)}

  <!-- Heatmap Grid -->
  <g>
    {"".join(rects)}
  </g>

  <!-- Subtle kinetic light sweep -->
  <g clip-path="url(#gridClip_{mode})">
    <rect x="0" y="{grid_y - 4:.1f}" width="180" height="{7 * step + 8:.1f}" fill="url(#sweep_{mode})" class="sweep" />
  </g>

  <!-- Subtle footer caption -->
  <text x="36" y="{height - 16}" class="mono" font-size="10" fill="{t['subtle']}">synced daily via github actions · @{USERNAME}</text>
  <text x="{width - 36}" y="{height - 16}" text-anchor="end" class="mono" font-size="10" fill="{t['subtle']}">52 weeks · 7 days</text>
</svg>
"""
    return svg


def main():
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    total, days = fetch_contributions(USERNAME)
    for mode in ("dark", "light"):
        svg = build_svg(total, days, mode)
        (ASSETS_DIR / f"heatmap-{mode}.svg").write_text(svg, encoding="utf-8")
    print(f"Generated dark & light heatmaps for {USERNAME} ({total} contributions, {len(days)} days).")


if __name__ == "__main__":
    main()
