import hashlib
import math
import os
import random
import sys
from html import escape

import requests

# Config
GITHUB_API = "https://api.github.com"
GITHUB_USERNAME = "beeaass"
TOKEN = os.getenv("GH_TOKEN")
OUTPUT_FILE = "stats.svg"
REQUEST_TIMEOUT = 30

INCLUDE_FORKS = False
ONLY_OWN_REPOS = True

MAX_LANGS = 6

WIDTH, HEIGHT = 1100, 420
RING_CX, RING_CY = 845, 210
RING_RADIUS = 112
RING_WIDTH = 26
PARTICLES = 22


# Language colors
LANG_COLORS = {
    "Java": "ED8B00",
    "Go": "00ADD8",
    "TypeScript": "3178C6",
    "Python": "4B8BBE",
    "Kotlin": "A97BFF",
    "JavaScript": "F7DF1E",
    "Rust": "DEA584",
    "C++": "F34B7D",
    "C#": "9B4F96",
    "C": "A8B9CC",
    "HTML": "E34F26",
    "CSS": "563D7C",
    "PHP": "8892BF",
    "Ruby": "CC342D",
    "Swift": "F05138",
    "Dart": "00B4AB",
    "Scala": "DC322F",
    "Lua": "5C6BC0",
    "Shell": "89E051",
    "PowerShell": "5391FE",
    "Vue": "41B883",
    "Svelte": "FF3E00",
    "Dockerfile": "2496ED",
    "Makefile": "8DC63F",
}


# Template SVG
SVG_TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" width="__W__" height="__H__" viewBox="0 0 __W__ __H__" fill="none" role="img" aria-label="__NAME__ - GitHub language statistics">
    <title>__NAME__ - GitHub language statistics</title>
    <defs>
        <style>
            .name { opacity: 0; animation: appear 1.1s cubic-bezier(.22, 1, .36, 1) .25s forwards; }
            .subtitle { opacity: 0; animation: appear 1s cubic-bezier(.22, 1, .36, 1) .45s forwards; }
            .language { opacity: 0; animation: appear .85s cubic-bezier(.22, 1, .36, 1) forwards; }
            .center { opacity: 0; animation: fade-in 1.2s ease .95s forwards; }
            .pct { opacity: 0; animation: pct-roll .95s cubic-bezier(.22, 1, .36, 1) forwards; }

            .accent {
                transform-box: fill-box;
                transform-origin: left center;
                transform: scaleX(0);
                animation: grow 1.1s cubic-bezier(.22, 1, .36, 1) .7s forwards;
            }

            .dot { animation: dot-pulse 4s ease-in-out infinite; }

            .segment {
                animation: draw 2.2s cubic-bezier(.22, 1, .36, 1) both;
            }

            .particle { animation: rise linear infinite; opacity: 0; }

            @keyframes appear {
                from { opacity: 0; transform: translateY(8px); }
                to { opacity: 1; transform: translateY(0); }
            }
            @keyframes fade-in {
                from { opacity: 0; }
                to { opacity: 1; }
            }
            @keyframes pct-roll {
                0% { opacity: 0; transform: translateX(-10px); }
                65% { opacity: .85; }
                100% { opacity: 1; transform: translateX(0); }
            }
            @keyframes grow {
                to { transform: scaleX(1); }
            }
            @keyframes draw {
                from { stroke-dasharray: 0 __CIRC__; }
            }
            @keyframes dot-pulse {
                0%, 100% { opacity: .78; }
                50% { opacity: 1; }
            }
            @keyframes rise {
                0% { transform: translateY(0); opacity: 0; }
                15% { opacity: .55; }
                85% { opacity: .28; }
                100% { transform: translateY(-110px); opacity: 0; }
            }

            @media (prefers-reduced-motion: reduce) {
                *, *::before, *::after {
                    animation-duration: 0.01ms !important;
                    animation-iteration-count: 1 !important;
                }
            }
        </style>

        <linearGradient id="bg-grad" x1="0" y1="0" x2="__W__" y2="__H__" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stop-color="#12121A"/>
            <stop offset="55%" stop-color="#0E0E14"/>
            <stop offset="100%" stop-color="#0A0A0F"/>
        </linearGradient>

        <radialGradient id="ring-aura" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#8B5CF6" stop-opacity=".14"/>
            <stop offset="65%" stop-color="#6D28D9" stop-opacity=".04"/>
            <stop offset="100%" stop-color="#0E0E14" stop-opacity="0"/>
        </radialGradient>

        <clipPath id="canvas">
            <rect width="__W__" height="__H__" rx="18"/>
        </clipPath>
    </defs>

    <g clip-path="url(#canvas)">
        <rect width="__W__" height="__H__" fill="url(#bg-grad)"/>

        <!-- SOFT RING AURA -->
        <circle cx="__CX__" cy="__CY__" r="190" fill="url(#ring-aura)"/>

        <!-- PARTICLES -->
        <g>
__PARTICLES__
        </g>

        <!-- RING -->
        <g>
            <g transform="rotate(-90 __CX__ __CY__)">
__SEGMENTS__
            </g>

            <g class="center" font-family="Montserrat, 'Segoe UI', Helvetica, Arial, sans-serif"
               text-anchor="middle">
                <text x="__CX__" y="__COUNT_Y__" fill="#E4E2EC" font-size="54" font-weight="700">__COUNT__</text>
                <text x="__CX__" y="__LABEL_Y__" fill="#8D8A99" font-size="14" font-weight="500">repositories</text>
            </g>
        </g>

        <!-- NAME -->
        <text class="name" x="64" y="150"
              fill="#C4C1CC"
              font-family="Montserrat, 'Segoe UI', Helvetica, Arial, sans-serif"
              font-size="__FONT_SIZE__"
              font-weight="600"
              letter-spacing="-1.8">__NAME__</text>

        <text class="subtitle" x="66" y="188"
              fill="#8D8A99"
              font-family="Montserrat, 'Segoe UI', Helvetica, Arial, sans-serif"
              font-size="15"
              font-weight="500">__SUBTITLE__</text>

        <rect class="accent" x="66" y="208" width="56" height="3" rx="1.5" fill="#A78BFA"/>

        <!-- LEGEND -->
        <g font-family="Montserrat, 'Segoe UI', Helvetica, Arial, sans-serif">
__LEGEND__
        </g>

        <rect x="0.5" y="0.5" width="__W_M1__" height="__H_M1__" rx="17.5"
              stroke="#FFFFFF" stroke-opacity=".06"/>
    </g>
</svg>
"""


# Helpers
def format_size(size):
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}"
        value /= 1024


def language_color(language):
    hex_color = LANG_COLORS.get(language)
    if hex_color:
        return f"#{hex_color}"

    hue = int(hashlib.md5(language.encode()).hexdigest()[:4], 16) % 360
    return f"hsl({hue}, 60%, 66%)"


# GitHub
def github_session():
    if not TOKEN:
        raise RuntimeError("GH_TOKEN is missing. Add it to repository Actions secrets.")

    session = requests.Session()
    session.headers.update(
        {
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"{GITHUB_USERNAME}-github-stats",
        }
    )
    return session


def get_display_name(session):
    response = session.get(
        f"{GITHUB_API}/users/{GITHUB_USERNAME}",
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    profile = response.json()
    return profile.get("name") or profile["login"]


def get_repositories(session):
    repositories = []
    page = 1

    while True:
        response = session.get(
            f"{GITHUB_API}/user/repos",
            params={
                "visibility": "all",
                "affiliation": "owner"
                if ONLY_OWN_REPOS
                else "owner,collaborator,organization_member",
                "per_page": 100,
                "page": page,
                "sort": "updated",
            },
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        batch = response.json()
        repositories.extend(batch)

        if len(batch) < 100:
            break
        page += 1

    unique = {}
    for repo in repositories:
        if not INCLUDE_FORKS and repo.get("fork"):
            continue
        if ONLY_OWN_REPOS and repo["owner"]["login"].lower() != GITHUB_USERNAME.lower():
            continue
        unique[repo["id"]] = repo

    return list(unique.values())


def collect_languages(session, repositories):
    """Aggregate byte counts per language across all repositories."""
    totals = {}

    for index, repo in enumerate(repositories, start=1):
        name = repo.get("full_name", repo.get("name", "repository"))

        try:
            response = session.get(repo["languages_url"], timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
        except requests.RequestException as error:
            print(
                f"[{index}/{len(repositories)}] {name} - skipped ({error})",
                file=sys.stderr,
            )
            continue

        for language, size in response.json().items():
            if language == "Smali":  # ← фильтр
                continue
            totals[language] = totals.get(language, 0) + size

        print(f"[{index}/{len(repositories)}] {name}")

    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))


# Rendering
FONT_STACK = "Montserrat, 'Segoe UI', Helvetica, Arial, sans-serif"


def render_segments(totals):
    """Толстый donut в стиле скрина."""
    circumference = 2 * math.pi * RING_RADIUS
    total = sum(totals.values())
    shown = list(totals.items())[:MAX_LANGS]

    parts = [(language_color(language), size) for language, size in shown]
    other = total - sum(size for _, size in shown)
    if other > 0:
        parts.append(("#4B5563", other))  # нейтральный серый

    gap = 0.0
    elements = []
    start = 0.0

    for index, (color, size) in enumerate(parts):
        length = size / total * circumference
        visible = max(length - gap, 0.0)
        delay = 0.25 + index * 0.06

        elements.append(
            f'                <circle class="segment" cx="{RING_CX}" cy="{RING_CY}" '
            f'r="{RING_RADIUS}" stroke="{color}" stroke-width="{RING_WIDTH + 6}" '
            f'stroke-linecap="butt" '
            f'style="stroke-dasharray:{visible:.2f} {circumference:.2f};'
            f'stroke-dashoffset:{-start:.2f};animation-delay:{delay:.2f}s"/>'
        )
        start += length

    return "\n".join(elements), circumference


def render_particles():
    rng = random.Random(11)
    elements = []

    for _ in range(PARTICLES):
        x = rng.uniform(30, WIDTH - 30)
        y = rng.uniform(80, HEIGHT - 10)
        radius = rng.uniform(1.0, 2.2)
        duration = rng.uniform(11, 22)
        delay = -rng.uniform(0, duration)
        color = rng.choice(("#A78BFA", "#8D80B1", "#C4B5FD"))

        elements.append(
            f'            <circle class="particle" cx="{x:.0f}" cy="{y:.0f}" r="{radius:.1f}" '
            f'fill="{color}" style="animation-duration:{duration:.1f}s;'
            f'animation-delay:{delay:.1f}s"/>'
        )

    return "\n".join(elements)


def render_legend(totals):
    total = sum(totals.values())
    elements = []

    for index, language in enumerate(list(totals)[:MAX_LANGS]):
        y = 250 + index * 38          # вертикальный список
        delay = 0.45 + index * 0.07
        pct_delay = delay + 0.14
        percent = totals[language] / total * 100

        elements.append(
            f'            <g class="language" style="animation-delay:{delay:.2f}s">\n'
            f'                <circle class="dot" cx="74" cy="{y}" r="7" '
            f'fill="{language_color(language)}"/>\n'
            f'                <text x="94" y="{y + 5}" fill="#E4E2EC" '
            f'font-size="16" font-weight="500">{escape(language)}</text>\n'
            f'                <text class="pct" x="320" y="{y + 5}" fill="#9CA3AF" '
            f'font-size="15" font-weight="500" text-anchor="end" '
            f'style="animation-delay:{pct_delay:.2f}s">{percent:.1f}%</text>\n'
            f"            </g>"
        )

    return "\n".join(elements)


def generate_svg(name, totals, repository_count):
    font_size = min(52, int(560 / (0.6 * max(len(name), 1))))

    segments, circumference = render_segments(totals)

    replacements = {
        "__W__": str(WIDTH),
        "__H__": str(HEIGHT),
        "__W_M1__": str(WIDTH - 1),
        "__H_M1__": str(HEIGHT - 1),
        "__CX__": str(RING_CX),
        "__CY__": str(RING_CY),
        "__COUNT_Y__": str(RING_CY + 8),
        "__LABEL_Y__": str(RING_CY + 34),
        "__CIRC__": f"{circumference:.2f}",
        "__FONT_SIZE__": str(font_size),
        "__NAME__": escape(name),
        "__COUNT__": str(repository_count),
        "__SUBTITLE__": "",
        "__LEGEND__": render_legend(totals),
        "__PARTICLES__": "",
        "__SEGMENTS__": segments,
    }

    svg = SVG_TEMPLATE
    for placeholder, value in replacements.items():
        svg = svg.replace(placeholder, value)

    return svg


def main():
    session = github_session()

    print(f"Fetching profile for {GITHUB_USERNAME}...")
    name = get_display_name(session)

    print("Fetching repositories...")
    repositories = get_repositories(session)
    if not repositories:
        raise RuntimeError("No repositories found after filtering.")
    print(f"Found {len(repositories)} repositories.")

    totals = collect_languages(session, repositories)
    if not totals:
        raise RuntimeError("No language data returned by GitHub API.")

    total = sum(totals.values())
    print("Language statistics:")
    for language, size in totals.items():
        print(f"  {language}: {format_size(size)} ({size / total * 100:.1f}%)")

    svg = generate_svg(name, totals, len(repositories))

    with open(OUTPUT_FILE, "w", encoding="utf-8", newline="\n") as file:
        file.write(svg)

    print(f"Generated {OUTPUT_FILE} ({len(svg)} characters).")


def cli():
    try:
        main()
    except requests.RequestException as error:
        print(f"GitHub API request failed: {error}", file=sys.stderr)
        sys.exit(1)
    except Exception as error:
        print(f"Generation failed: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    cli()
