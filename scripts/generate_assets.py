"""Generate dual-theme (dark & light) SVG assets for swttttt's GitHub profile.

Static assets (banner, stack strip, static dividers) are written to --static-dir.
Live-synced assets (project cards + projects divider with real-time stars and
latest release tags from GitHub API) are written to --live-dir.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_escape

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, 'PingFang SC', 'Microsoft YaHei', sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": {
        "banner_bg1": "#0b1120",
        "banner_bg2": "#0f172a",
        "banner_bg3": "#111c33",
        "card_bg1": "#111827",
        "card_bg2": "#0d1320",
        "tile_bg1": "#111827",
        "tile_bg2": "#0e1523",
        "border": "#1e293b",
        "grid": "#1e293b",
        "grid_opacity": "0.55",
        "ink_primary": "#f8fafc",
        "ink_secondary": "#94a3b8",
        "ink_muted": "#64748b",
        "ink_subtle": "#475569",
        "accent": "#38bdf8",
        "accent2": "#818cf8",
        "teal": "#2dd4bf",
        "emerald": "#34d399",
        "pill_bg": "#172135",
        "pill_border": "#26344d",
        "pill_text": "#cbd5e1",
        "icon_bg": {
            "teal": ("#0f292e", "#164e54"),
            "accent": ("#0f2238", "#1e3a5f"),
            "accent2": ("#1b1d3a", "#312e81"),
            "emerald": ("#0d2a22", "#14532d"),
        },
        "rule": "#1e293b",
        "rule_mid": "#334155",
        "glow1": "#38bdf8",
        "glow2": "#6366f1",
        "glow_opacity1": "0.18",
        "glow_opacity2": "0.14",
        "prism_fill1": "#38bdf8",
        "prism_fill2": "#818cf8",
        "prism_stroke": "#7dd3fc",
        "ring_stroke": "#334155",
        "star": "#fbbf24",
        "lang": {
            "JavaScript": "#facc15",
            "Python": "#38bdf8",
            "TypeScript": "#60a5fa",
            "Shell": "#34d399",
            "Web": "#fb923c",
            "Actions": "#a78bfa",
        },
    },
    "light": {
        "banner_bg1": "#ffffff",
        "banner_bg2": "#f8fafc",
        "banner_bg3": "#f1f5f9",
        "card_bg1": "#ffffff",
        "card_bg2": "#f8fafc",
        "tile_bg1": "#ffffff",
        "tile_bg2": "#f8fafc",
        "border": "#e2e8f0",
        "grid": "#cbd5e1",
        "grid_opacity": "0.45",
        "ink_primary": "#0f172a",
        "ink_secondary": "#475569",
        "ink_muted": "#64748b",
        "ink_subtle": "#94a3b8",
        "accent": "#0284c7",
        "accent2": "#4f46e5",
        "teal": "#0d9488",
        "emerald": "#059669",
        "pill_bg": "#f1f5f9",
        "pill_border": "#e2e8f0",
        "pill_text": "#334155",
        "icon_bg": {
            "teal": ("#f0fdfa", "#ccfbf1"),
            "accent": ("#f0f9ff", "#bae6fd"),
            "accent2": ("#eef2ff", "#c7d2fe"),
            "emerald": ("#ecfdf5", "#a7f3d0"),
        },
        "rule": "#e2e8f0",
        "rule_mid": "#cbd5e1",
        "glow1": "#38bdf8",
        "glow2": "#6366f1",
        "glow_opacity1": "0.16",
        "glow_opacity2": "0.10",
        "prism_fill1": "#0284c7",
        "prism_fill2": "#4f46e5",
        "prism_stroke": "#0284c7",
        "ring_stroke": "#cbd5e1",
        "star": "#d97706",
        "lang": {
            "JavaScript": "#ca8a04",
            "Python": "#0284c7",
            "TypeScript": "#2563eb",
            "Shell": "#059669",
            "Web": "#ea580c",
            "Actions": "#7c3aed",
        },
    },
}

ICON_SHIELD = """<path d="M9 1.5 L15.5 4.2 V9 C15.5 12.9 12.8 15.7 9 17 C5.2 15.7 2.5 12.9 2.5 9 V4.2 Z" stroke="{accent}" stroke-width="1.5" stroke-linejoin="round"/>
      <path d="M6.3 9.2 L8.2 11.1 L12 7.2" stroke="{accent}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>"""

ICON_DOWNLOAD = """<path d="M9 2.5 V11.5 M5.5 8.5 L9 12 L12.5 8.5" stroke="{accent}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M3 13.2 V14.5 C3 15.3 3.7 16 4.5 16 H13.5 C14.3 16 15 15.3 15 14.5 V13.2" stroke="{accent}" stroke-width="1.5" stroke-linecap="round"/>"""

ICON_SUBTITLE = """<rect x="2" y="3.5" width="14" height="11" rx="2.2" stroke="{accent}" stroke-width="1.45"/>
      <path d="M5 9.5 H9.5 M11.5 9.5 H13 M5 12 H7.2 M9.2 12 H13" stroke="{accent}" stroke-width="1.45" stroke-linecap="round"/>"""

ICON_ZEROG = """<circle cx="9" cy="9" r="6.2" stroke="{accent}" stroke-width="1.4" stroke-dasharray="2.4 2.2"/>
      <polygon points="9,4.2 13,9 9,13.8 5,9" fill="{accent}" fill-opacity="0.2" stroke="{accent}" stroke-width="1.35" stroke-linejoin="round"/>
      <circle cx="9" cy="9" r="1.4" fill="{accent}"/>"""

PROJECTS = [
    {
        "slug": "zerog",
        "repo": "swttttt/ZeroG-AGY-Toolkit",
        "title": "ZeroG-AGY-Toolkit",
        "side": "left",
        "row": 0,
        "kind": "PINNED",
        "default_tag": "v0.4.0",
        "default_stars": 0,
        "default_lang": "TypeScript",
        "desc_en": "Local-first enhancement toolkit for Google Antigravity IDE.",
        "desc_zh": "Google Antigravity 本地增强工具箱 · 额度、上下文与窗口增强",
        "tag_label": "Local-First",
        "accent_key": "accent2",
        "icon_svg": ICON_ZEROG,
    },
    {
        "slug": "tgdl",
        "repo": "swttttt/telegram-media-downloader",
        "title": "telegram-media-downloader",
        "side": "right",
        "row": 0,
        "kind": "CLI",
        "default_tag": "v1.2.0",
        "default_stars": 5,
        "default_lang": "Python",
        "desc_en": "Original-quality Telegram album & discussion media downloader.",
        "desc_zh": "原画质相册与评论区批量保存 · Win / Linux / macOS",
        "tag_label": "MTProto",
        "accent_key": "accent",
        "icon_svg": ICON_DOWNLOAD,
    },
    {
        "slug": "clearview",
        "repo": "swttttt/ClearViewBlocker",
        "title": "ClearViewBlocker",
        "side": "left",
        "row": 1,
        "kind": "MV3",
        "default_tag": "v0.2.0",
        "default_stars": 4,
        "default_lang": "JavaScript",
        "desc_en": "Privacy-first YouTube & web ad blocker for Chromium & Firefox.",
        "desc_zh": "轻量零遥测 · 油管与网页广告屏蔽及跟踪拦截扩展",
        "tag_label": "Zero Telemetry",
        "accent_key": "teal",
        "icon_svg": ICON_SHIELD,
    },
    {
        "slug": "easysub",
        "repo": "llwhitecola/EasySub",
        "title": "EasySub",
        "side": "right",
        "row": 1,
        "kind": "GUI",
        "default_tag": "v1.9.11",
        "default_stars": 1,
        "default_lang": "Python",
        "desc_en": "Zero-friction Windows bilingual ASS & Blu-ray PGS subtitle studio.",
        "desc_zh": "零门槛双语字幕工坊 · 声波打轴 · AI 精翻 · 蓝光 SUP 压制",
        "tag_label": "Subtitle Studio",
        "accent_key": "emerald",
        "icon_svg": ICON_SUBTITLE,
    },
]


def github_get_json(url: str, token: str | None) -> dict | list | None:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "swttttt-profile-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError) as exc:
        print(f"  [warn] GET {url} failed ({exc}); using fallback.")
        return None


def fetch_project_metrics(project: dict, token: str | None, offline: bool) -> dict:
    stars = project["default_stars"]
    lang = project["default_lang"]
    tag = project["default_tag"]
    if not offline:
        repo_data = github_get_json(f"https://api.github.com/repos/{project['repo']}", token)
        if isinstance(repo_data, dict):
            if isinstance(repo_data.get("stargazers_count"), int):
                stars = repo_data["stargazers_count"]
            if repo_data.get("language"):
                lang = str(repo_data["language"])
        rel_data = github_get_json(
            f"https://api.github.com/repos/{project['repo']}/releases?per_page=1", token
        )
        if isinstance(rel_data, list) and rel_data and rel_data[0].get("tag_name"):
            tag = str(rel_data[0]["tag_name"])
        else:
            tag_data = github_get_json(
                f"https://api.github.com/repos/{project['repo']}/tags?per_page=1", token
            )
            if isinstance(tag_data, list) and tag_data and tag_data[0].get("name"):
                tag = str(tag_data[0]["name"])
    return {**project, "stars": stars, "lang": lang, "tag": tag}


def make_banner(mode: str) -> str:
    t = THEMES[mode]
    wordmark_grad_end = "#bae6fd" if mode == "dark" else "#1e3a5f"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="212" viewBox="0 0 900 212" fill="none" role="img" aria-label="swttttt — Building quiet, lightweight, privacy-first tools">
  <defs>
    <clipPath id="banner-clip">
      <rect x="0.5" y="0.5" width="899" height="211" rx="14" />
    </clipPath>
    <linearGradient id="bg-grad" x1="0" y1="0" x2="900" y2="212" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['banner_bg1']}" />
      <stop offset="55%" stop-color="{t['banner_bg2']}" />
      <stop offset="100%" stop-color="{t['banner_bg3']}" />
    </linearGradient>
    <radialGradient id="glow-a" cx="78%" cy="22%" r="48%">
      <stop offset="0%" stop-color="{t['glow1']}" stop-opacity="{t['glow_opacity1']}" />
      <stop offset="100%" stop-color="{t['glow1']}" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="glow-b" cx="62%" cy="88%" r="42%">
      <stop offset="0%" stop-color="{t['glow2']}" stop-opacity="{t['glow_opacity2']}" />
      <stop offset="100%" stop-color="{t['glow2']}" stop-opacity="0" />
    </radialGradient>
    <linearGradient id="top-sheen" x1="0" y1="0" x2="900" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0" />
      <stop offset="30%" stop-color="{t['accent']}" stop-opacity="0.45" />
      <stop offset="70%" stop-color="{t['accent2']}" stop-opacity="0.35" />
      <stop offset="100%" stop-color="{t['accent2']}" stop-opacity="0" />
    </linearGradient>
    <linearGradient id="wordmark-grad" x1="0" y1="64" x2="0" y2="112" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['ink_primary']}" />
      <stop offset="68%" stop-color="{t['ink_primary']}" />
      <stop offset="100%" stop-color="{wordmark_grad_end}" />
    </linearGradient>
    <linearGradient id="prism-grad" x1="700" y1="50" x2="796" y2="162" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['prism_fill1']}" stop-opacity="0.22" />
      <stop offset="100%" stop-color="{t['prism_fill2']}" stop-opacity="0.06" />
    </linearGradient>
    <pattern id="dot-grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="12" cy="12" r="1" fill="{t['grid']}" fill-opacity="{t['grid_opacity']}" />
    </pattern>
    <linearGradient id="grid-fade" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="white" stop-opacity="0.15" />
      <stop offset="55%" stop-color="white" stop-opacity="0.6" />
      <stop offset="100%" stop-color="white" stop-opacity="0.95" />
    </linearGradient>
    <mask id="grid-mask">
      <rect width="900" height="212" fill="url(#grid-fade)" />
    </mask>
  </defs>

  <style>
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    @keyframes glowDrift {{
      0%, 100% {{ opacity: 0.85; }}
      50% {{ opacity: 1; }}
    }}
    @keyframes orbitSlow {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    .pulse-dot {{ animation: pulseDot 2.8s ease-in-out infinite; }}
    .ambient-glow {{ animation: glowDrift 7s ease-in-out infinite; }}
    .orbit-ring {{
      transform-origin: 748px 106px;
      animation: orbitSlow 42s linear infinite;
    }}
  </style>

  <g clip-path="url(#banner-clip)">
    <rect width="900" height="212" fill="url(#bg-grad)" />
    <rect width="900" height="212" fill="url(#dot-grid)" mask="url(#grid-mask)" />
    <rect class="ambient-glow" width="900" height="212" fill="url(#glow-a)" />
    <rect width="900" height="212" fill="url(#glow-b)" />
    <line x1="60" y1="1" x2="840" y2="1" stroke="url(#top-sheen)" stroke-width="1.2" />

    <g stroke="{t['ink_subtle']}" stroke-width="1" opacity="0.45">
      <path d="M22 18 H30 M26 14 V22" />
      <path d="M870 18 H878 M874 14 V22" />
      <path d="M22 194 H30 M26 190 V198" />
      <path d="M870 194 H878 M874 190 V198" />
    </g>

    <g>
      <line x1="648" y1="106" x2="848" y2="106" stroke="{t['ring_stroke']}" stroke-width="0.75" stroke-dasharray="2 4" opacity="0.55" />
      <line x1="748" y1="20" x2="748" y2="192" stroke="{t['ring_stroke']}" stroke-width="0.75" stroke-dasharray="2 4" opacity="0.55" />
      <circle cx="748" cy="106" r="76" stroke="{t['ring_stroke']}" stroke-width="0.85" opacity="0.5" />
      <circle cx="748" cy="106" r="53" stroke="{t['ring_stroke']}" stroke-width="0.85" stroke-dasharray="3 5" opacity="0.75" />
      <circle cx="748" cy="106" r="32" stroke="{t['accent']}" stroke-width="0.9" stroke-opacity="0.32" />

      <g class="orbit-ring">
        <circle cx="748" cy="30" r="3.2" fill="{t['accent']}" />
        <circle cx="748" cy="30" r="6.5" fill="{t['accent']}" fill-opacity="0.18" />
        <circle cx="795" cy="133" r="2.2" fill="{t['accent2']}" fill-opacity="0.85" />
      </g>

      <polygon points="748,64 784,106 748,148 712,106" fill="url(#prism-grad)" stroke="{t['prism_stroke']}" stroke-width="1" stroke-opacity="0.45" />
      <polygon points="748,79 770,106 748,133 726,106" fill="{t['accent']}" fill-opacity="0.08" stroke="{t['accent']}" stroke-width="0.9" stroke-opacity="0.6" />
      <polygon points="748,64 784,106 748,106" fill="{t['accent']}" fill-opacity="0.1" />
      <circle cx="748" cy="106" r="3" fill="{t['accent']}" />
    </g>

    <g transform="translate(52, 0)">
      <rect x="0" y="30" width="236" height="24" rx="12" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1" />
      <circle class="pulse-dot" cx="14" cy="42" r="3.2" fill="{t['teal']}" />
      <text x="25" y="45.5" class="mono" font-size="10" font-weight="500" letter-spacing="1.1" fill="{t['pill_text']}">OPEN SOURCE · TOOLS &amp; PRIVACY</text>

      <text x="0" y="108" class="sans" font-size="46" font-weight="700" letter-spacing="-1.6" fill="url(#wordmark-grad)">swttttt</text>
      <text x="0" y="137" class="sans" font-size="14.2" font-weight="400" fill="{t['ink_secondary']}">Building quiet, lightweight, privacy-first utilities for the web &amp; desktop.</text>

      <line x1="0" y1="159" x2="494" y2="159" stroke="{t['border']}" stroke-width="1" />
      <text x="0" y="179" class="mono" font-size="10.4" letter-spacing="0.8" fill="{t['ink_muted']}">
        <tspan fill="{t['accent']}" font-weight="600">FOCUS</tspan>
        <tspan dx="10" fill="{t['ink_subtle']}">/</tspan>
        <tspan dx="10">BROWSER PRIVACY</tspan>
        <tspan dx="10" fill="{t['ink_subtle']}">·</tspan>
        <tspan dx="10">DESKTOP UTILITIES</tspan>
        <tspan dx="10" fill="{t['ink_subtle']}">·</tspan>
        <tspan dx="10">CLEAN ENGINEERING</tspan>
      </text>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="899" height="211" rx="14" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def make_divider(mode: str, num: str, label: str, right_label: str) -> str:
    t = THEMES[mode]
    left_chars = len(num) + 2 + len(label)
    line_x1 = int(left_chars * 7.65 + 16)
    right_chars = len(right_label)
    line_x2 = int(900 - right_chars * 7.1 - 16)
    e_num = xml_escape(num)
    e_label = xml_escape(label)
    e_right = xml_escape(right_label)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="24" viewBox="0 0 900 24" fill="none" role="img" aria-label="{e_label}">
  <defs>
    <linearGradient id="rule-grad" x1="{line_x1}" y1="0" x2="{line_x2}" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['rule_mid']}" />
      <stop offset="50%" stop-color="{t['rule']}" />
      <stop offset="100%" stop-color="{t['rule_mid']}" />
    </linearGradient>
  </defs>
  <style>
    .mono {{ font-family: {MONO}; }}
  </style>
  <text x="2" y="16" class="mono" font-size="11" font-weight="600" letter-spacing="1.2" fill="{t['accent']}">{e_num}</text>
  <text x="21" y="16" class="mono" font-size="11" font-weight="500" letter-spacing="1.4" fill="{t['ink_muted']}">· {e_label}</text>
  <line x1="{line_x1}" y1="12" x2="{line_x2}" y2="12" stroke="url(#rule-grad)" stroke-width="1" />
  <text x="898" y="16" text-anchor="end" class="mono" font-size="10" font-weight="500" letter-spacing="1.0" fill="{t['ink_subtle']}">{e_right}</text>
</svg>
"""


def make_project_card(mode: str, proj: dict) -> str:
    t = THEMES[mode]
    accent_key = proj["accent_key"]
    accent = t[accent_key]
    icon_bg, icon_border = t["icon_bg"][accent_key]
    lang = proj["lang"]
    lang_color = t["lang"].get(lang, t["accent"])

    # Horizontal gutter: 7.5px right on left card + 7.5px left on right card = 15px exact
    x0 = 0.5 if proj["side"] == "left" else 7.5
    card_w = 442.0
    card_h = 154.0
    # Row 1 sits slightly lower (y0=10) when rendered inside the same <p> via <br> so vertical gutter matches 15px
    y0 = 1.0 if proj["row"] == 0 else 10.0
    svg_h = 156 if proj["row"] == 0 else 165

    badge = f"{proj['kind']} · {proj['tag']}"
    badge_w = int(len(badge) * 6.3 + 18)
    badge_x = x0 + card_w - 22 - badge_w - 18
    is_pinned = proj["kind"] == "PINNED"
    pill_bg = icon_bg if is_pinned else t["pill_bg"]
    pill_border = icon_border if is_pinned else t["pill_border"]
    pill_text = accent if is_pinned else t["pill_text"]

    e_title = xml_escape(proj["title"])
    e_repo = xml_escape(proj["repo"])
    e_badge = xml_escape(badge)
    e_desc_en = xml_escape(proj["desc_en"])
    e_desc_zh = xml_escape(proj["desc_zh"])
    e_lang = xml_escape(lang)
    e_tag_label = xml_escape(proj["tag_label"])
    if proj["stars"] > 0:
        stars_str = xml_escape(f"★ {proj['stars']}")
        right_meta = (
            f'<tspan fill="{t["star"]}" font-weight="600">{stars_str}</tspan>'
            f'<tspan dx="6" fill="{t["ink_subtle"]}">·</tspan>'
            f'<tspan dx="6">{e_tag_label}</tspan>'
        )
    else:
        right_meta = (
            f'<tspan fill="{accent}" font-weight="500">Flagship</tspan>'
            f'<tspan dx="6" fill="{t["ink_subtle"]}">·</tspan>'
            f'<tspan dx="6">{e_tag_label}</tspan>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="450" height="{svg_h}" viewBox="0 0 450 {svg_h}" fill="none" role="img" aria-label="{e_title}">
  <defs>
    <clipPath id="card-clip">
      <rect x="{x0}" y="{y0}" width="{card_w}" height="{card_h}" rx="12" />
    </clipPath>
    <linearGradient id="card-bg" x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + card_h}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_bg1']}" />
      <stop offset="100%" stop-color="{t['card_bg2']}" />
    </linearGradient>
    <linearGradient id="card-top-accent" x1="{x0}" y1="{y0}" x2="{x0 + card_w}" y2="{y0}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0" />
      <stop offset="28%" stop-color="{accent}" stop-opacity="0.65" />
      <stop offset="72%" stop-color="{accent}" stop-opacity="0.2" />
      <stop offset="100%" stop-color="{accent}" stop-opacity="0" />
    </linearGradient>
  </defs>
  <style>
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
  </style>

  <g clip-path="url(#card-clip)">
    <rect x="{x0}" y="{y0}" width="{card_w}" height="{card_h}" rx="12" fill="url(#card-bg)" />
    <line x1="{x0 + 20}" y1="{y0 + 0.5}" x2="{x0 + card_w - 20}" y2="{y0 + 0.5}" stroke="url(#card-top-accent)" stroke-width="1.4" />
  </g>

  <rect x="{x0}" y="{y0}" width="{card_w}" height="{card_h}" rx="12" stroke="{t['border']}" stroke-width="1" />

  <g transform="translate({x0 + 20}, {y0 + 19})">
    <rect x="0" y="0" width="34" height="34" rx="9" fill="{icon_bg}" stroke="{icon_border}" stroke-width="1" />
    <g transform="translate(8, 8)">
      {proj['icon_svg'].format(accent=accent)}
    </g>
    <text x="45" y="15" class="sans" font-size="14.6" font-weight="650" letter-spacing="-0.25" fill="{t['ink_primary']}">{e_title}</text>
    <text x="45" y="31" class="mono" font-size="9.8" fill="{t['ink_muted']}">{e_repo}</text>
  </g>

  <rect x="{badge_x}" y="{y0 + 23}" width="{badge_w}" height="21" rx="6" fill="{pill_bg}" stroke="{pill_border}" stroke-width="1" />
  <text x="{badge_x + badge_w / 2:.1f}" y="{y0 + 37}" text-anchor="middle" class="mono" font-size="9.4" font-weight="500" fill="{pill_text}">{e_badge}</text>
  <path d="M{x0 + card_w - 27} {y0 + 29.5} H{x0 + card_w - 20} V{y0 + 36.5} M{x0 + card_w - 20.4} {y0 + 29.9} L{x0 + card_w - 27.5} {y0 + 37}" stroke="{t['ink_subtle']}" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" />

  <text x="{x0 + 20}" y="{y0 + 78}" class="sans" font-size="12.5" font-weight="450" fill="{t['ink_primary']}" opacity="0.92">{e_desc_en}</text>
  <text x="{x0 + 20}" y="{y0 + 98}" class="sans" font-size="11.5" font-weight="400" fill="{t['ink_secondary']}">{e_desc_zh}</text>

  <line x1="{x0 + 20}" y1="{y0 + 116}" x2="{x0 + card_w - 20}" y2="{y0 + 116}" stroke="{t['border']}" stroke-width="1" />

  <circle cx="{x0 + 24}" cy="{y0 + 135}" r="3.8" fill="{lang_color}" />
  <text x="{x0 + 34}" y="{y0 + 138.5}" class="mono" font-size="10.5" font-weight="500" fill="{t['ink_secondary']}">{e_lang}</text>

  <text x="{x0 + card_w - 20}" y="{y0 + 138.5}" text-anchor="end" class="mono" font-size="10.2" fill="{t['ink_muted']}">
    {right_meta}
  </text>
</svg>
"""


def make_stack_strip(mode: str) -> str:
    t = THEMES[mode]
    items = [
        (
            "Python",
            "cli & desktop",
            t["lang"]["Python"],
            '<path d="M4.5 5.5 L8 9 L4.5 12.5 M9.5 12.5 H13.5" stroke="{c}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        (
            "JavaScript",
            "extensions & web",
            t["lang"]["JavaScript"],
            '<rect x="3" y="3" width="12" height="12" rx="2.5" stroke="{c}" stroke-width="1.4"/><path d="M6.5 9 H11.5 M9 6.5 V11.5" stroke="{c}" stroke-width="1.4" stroke-linecap="round"/>',
        ),
        (
            "TypeScript",
            "apps & tooling",
            t["lang"]["TypeScript"],
            '<path d="M9 3 L15 6.5 L9 10 L3 6.5 Z M3 10 L9 13.5 L15 10" stroke="{c}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        (
            "Shell / PS",
            "cross-platform",
            t["lang"]["Shell"],
            '<rect x="2.5" y="3.5" width="13" height="11" rx="2" stroke="{c}" stroke-width="1.4"/><path d="M5.5 7.5 L7.5 9.2 L5.5 11 M9 11 H12" stroke="{c}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>',
        ),
        (
            "Web / MV3",
            "privacy & filters",
            t["lang"]["Web"],
            '<path d="M9 2.5 L14.5 4.8 V9.2 C14.5 12.4 12.2 14.7 9 15.8 C5.8 14.7 3.5 12.4 3.5 9.2 V4.8 Z" stroke="{c}" stroke-width="1.4" stroke-linejoin="round"/>',
        ),
        (
            "Actions",
            "ci & releases",
            t["lang"]["Actions"],
            '<circle cx="5" cy="5" r="2" stroke="{c}" stroke-width="1.4"/><circle cx="13" cy="13" r="2" stroke="{c}" stroke-width="1.4"/><path d="M7 5 H11 C12.1 5 13 5.9 13 7 V11" stroke="{c}" stroke-width="1.4" stroke-linecap="round"/>',
        ),
    ]

    tiles_svg = []
    tile_w = 140
    gap = 12
    for idx, (name, sub, dot_c, icon_path) in enumerate(items):
        x = idx * (tile_w + gap)
        rx = x + 0.5
        rw = tile_w - 1
        tiles_svg.append(
            f"""  <g>
    <rect x="{rx}" y="1" width="{rw}" height="78" rx="10" fill="url(#tile-bg)" stroke="{t['border']}" stroke-width="1" />
    <g transform="translate({x + 14}, 12)">
      {icon_path.format(c=t['ink_secondary'])}
    </g>
    <circle cx="{x + tile_w - 15}" cy="21" r="3" fill="{dot_c}" />
    <text x="{x + 15}" y="49" class="sans" font-size="13.2" font-weight="600" letter-spacing="-0.15" fill="{t['ink_primary']}">{xml_escape(name)}</text>
    <text x="{x + 15}" y="66" class="mono" font-size="9.5" fill="{t['ink_muted']}">{xml_escape(sub)}</text>
  </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="80" viewBox="0 0 900 80" fill="none" role="img" aria-label="Toolkit and Stack">
  <defs>
    <linearGradient id="tile-bg" x1="0" y1="1" x2="0" y2="79" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['tile_bg1']}" />
      <stop offset="100%" stop-color="{t['tile_bg2']}" />
    </linearGradient>
  </defs>
  <style>
    .sans {{ font-family: {SANS}; }}
    .mono {{ font-family: {MONO}; }}
  </style>
{chr(10).join(tiles_svg)}
</svg>
"""


def write_and_validate(path: Path, svg: str) -> None:
    ET.fromstring(svg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate dual-theme GitHub profile SVG assets.")
    parser.add_argument("--static-dir", type=Path, default=None, help="Directory for static SVGs")
    parser.add_argument("--live-dir", type=Path, required=True, help="Directory for live-synced SVGs")
    parser.add_argument("--offline", action="store_true", help="Skip GitHub API calls and use defaults")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    enriched = [fetch_project_metrics(p, token, args.offline) for p in PROJECTS]
    total_stars = sum(p["stars"] for p in enriched)

    print("Project metrics:")
    for p in enriched:
        print(f"  - {p['repo']}: {p['lang']} | {p['tag']} | ★ {p['stars']}")

    if args.static_dir is not None:
        for mode in ("dark", "light"):
            write_and_validate(args.static_dir / f"banner-{mode}.svg", make_banner(mode))
            write_and_validate(
                args.static_dir / f"divider-stack-{mode}.svg",
                make_divider(mode, "02", "TOOLKIT & STACK", "CORE ENVIRONMENT"),
            )
            write_and_validate(args.static_dir / f"stack-{mode}.svg", make_stack_strip(mode))
            write_and_validate(
                args.static_dir / f"divider-activity-{mode}.svg",
                make_divider(mode, "03", "CONTRIBUTION GRAPH", "UPDATED DAILY"),
            )

    for mode in ("dark", "light"):
        write_and_validate(
            args.live_dir / f"divider-projects-{mode}.svg",
            make_divider(mode, "01", "SELECTED WORK", f"04 PROJECTS · ★ {total_stars}"),
        )
        for p in enriched:
            write_and_validate(
                args.live_dir / f"card-{p['slug']}-{mode}.svg",
                make_project_card(mode, p),
            )

    print(f"Done! Validated all SVGs (total featured stars: {total_stars}).")


if __name__ == "__main__":
    main()
