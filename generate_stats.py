
import os
import sys
import math
import time
import random
import base64

from html import escape

import requests


# CONFIG
GITHUB_API = "https://api.github.com"
GITHUB_USERNAME = "beeaass"

TOKEN = os.getenv("GH_TOKEN")
OUTPUT_FILE = "stats.svg"

REQUEST_TIMEOUT = 30
GRAPH_REPOSITORIES_LIMIT = 48
GRAPH_NEIGHBORS = 3

SVG_WIDTH = 1200
GRAPH_HEIGHT = 390

ACCENT = "#A78BFA"
BACKGROUND = "#0D0D12"
TEXT_COLOR = "#C4C1CC"


# LANGUAGE ICONS
ICON_MAP = {
    "Java": "openjdk",
    "Go": "go",
    "TypeScript": "typescript",
    "Python": "python",
    "Kotlin": "kotlin",
    "JavaScript": "javascript",
    "Rust": "rust",
    "C++": "cplusplus",
    "C#": "csharp",
    "C": "c",
    "HTML": "html5",
    "CSS": "css3",
    "PHP": "php",
    "Ruby": "ruby",
    "Swift": "swift",
    "Dart": "dart",
    "Scala": "scala",
    "Lua": "lua",
    "Shell": "gnubash",
    "PowerShell": "powershell",
    "Vue": "vuedotjs",
    "React": "react",
    "Svelte": "svelte",
}


# LANGUAGE COLORS
LANGUAGE_COLORS = {
    "Java": "#ED8B00",
    "Go": "#00ADD8",
    "TypeScript": "#3178C6",
    "Python": "#3776AB",
    "Kotlin": "#A97BFF",
    "JavaScript": "#F7DF1E",
    "Rust": "#DEA584",
    "C++": "#00599C",
    "C#": "#68217A",
    "C": "#555555",
    "HTML": "#E34F26",
    "CSS": "#1572B6",
    "PHP": "#777BB4",
    "Ruby": "#CC342D",
    "Swift": "#F05138",
    "Dart": "#0175C2",
    "Scala": "#DC322F",
    "Lua": "#000080",
    "Shell": "#89E051",
    "PowerShell": "#5391FE",
    "Vue": "#41B883",
    "React": "#61DAFB",
    "Svelte": "#FF3E00",
}


# HTTP
def github_session():
    if not TOKEN:
        raise RuntimeError(
            "GH_TOKEN is missing. Add it to repository Actions secrets."
        )

    session = requests.Session()

    session.headers.update({
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "beeaass-github-stats",
    })

    return session


# PROFILE
def get_profile(session):
    response = session.get(
        f"{GITHUB_API}/users/{GITHUB_USERNAME}",
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    profile = response.json()

    return {
        "name": profile.get("name") or profile["login"],
        "login": profile["login"],
        "avatar": profile.get("avatar_url"),
        "public_repos": profile.get("public_repos", 0),
    }


# REPOSITORIES
def get_repositories(session):
    repositories = []
    page = 1

    while True:
        response = session.get(
            f"{GITHUB_API}/user/repos",
            params={
                "visibility": "all",
                "affiliation": "owner,collaborator,organization_member",
                "per_page": 100,
                "page": page,
                "sort": "updated",
            },
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        batch = response.json()

        if not batch:
            break

        repositories.extend(batch)

        if len(batch) < 100:
            break

        page += 1

    # Deduplicate by immutable GitHub repository ID.
    unique = {
        repository["id"]: repository
        for repository in repositories
    }

    return list(unique.values())


# LANGUAGE STATISTICS
def collect_repository_data(session, repositories):
    totals = {}
    repository_data = []

    for index, repository in enumerate(repositories, start=1):
        response = session.get(
            repository["languages_url"],
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        languages = response.json()

        for language, size in languages.items():
            totals[language] = totals.get(language, 0) + size

        repository_data.append({
            "id": repository["id"],
            "name": repository["name"],
            "full_name": repository["full_name"],
            "languages": languages,
            "stars": repository.get("stargazers_count", 0),
            "forks": repository.get("forks_count", 0),
        })

        print(
            f"[{index}/{len(repositories)}] "
            f"{repository['full_name']}"
        )

    totals = dict(
        sorted(
            totals.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    )

    return repository_data, totals


# GRAPH
def get_repository_language(repository):
    languages = repository["languages"]

    if not languages:
        return None

    return max(languages.items(), key=lambda item: item[1])[0]


def build_graph(repositories):
    """
    Build repository connections using language similarity.

    Each repository is represented by a node.
    Shared languages create weighted connections.
    """

    # Select repositories with the most code.
    nodes = sorted(
        repositories,
        key=lambda repository: (
            sum(repository["languages"].values()),
            repository["stars"],
        ),
        reverse=True,
    )[:GRAPH_REPOSITORIES_LIMIT]

    if not nodes:
        return [], []

    # Calculate language proportions.
    proportions = []

    for repository in nodes:
        languages = repository["languages"]
        total = sum(languages.values())

        if total == 0:
            proportions.append({})
            continue

        proportions.append({
            language: size / total
            for language, size in languages.items()
        })

    # Calculate similarity between repositories.
    candidates = {}

    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            shared = (
                set(proportions[i])
                & set(proportions[j])
            )

            if not shared:
                continue

            similarity = sum(
                min(
                    proportions[i][language],
                    proportions[j][language],
                )
                for language in shared
            )

            candidates[(i, j)] = similarity

    # Keep only the strongest connections per repository.
    selected_edges = set()

    for index in range(len(nodes)):
        neighbors = []

        for (i, j), weight in candidates.items():
            if i == index:
                neighbors.append((j, weight))
            elif j == index:
                neighbors.append((i, weight))

        neighbors.sort(
            key=lambda item: item[1],
            reverse=True,
        )

        for neighbor, _ in neighbors[:GRAPH_NEIGHBORS]:
            selected_edges.add(
                tuple(sorted((index, neighbor)))
            )

    edges = [
        {
            "source": i,
            "target": j,
            "weight": candidates[(i, j)],
        }
        for i, j in sorted(selected_edges)
    ]

    return nodes, edges


# FORCE-DIRECTED LAYOUT
def calculate_positions(nodes, edges):
    """
    Fruchterman-Reingold-inspired force-directed layout.

    Nodes repel each other.
    Connected repositories attract each other.
    """

    count = len(nodes)

    if count == 0:
        return []

    if count == 1:
        return [(SVG_WIDTH / 2, 330)]

    random.seed(42)

    left = 75
    right = SVG_WIDTH - 75
    top = 170
    bottom = 485

    width = right - left
    height = bottom - top

    area = width * height
    k = math.sqrt(area / count)

    positions = [
        [
            random.uniform(left, right),
            random.uniform(top, bottom),
        ]
        for _ in range(count)
    ]

    temperature = min(width, height) * 0.12

    for iteration in range(180):
        displacement = [
            [0.0, 0.0]
            for _ in range(count)
        ]

        # Repulsion between all nodes.
        for i in range(count):
            for j in range(i + 1, count):
                dx = positions[i][0] - positions[j][0]
                dy = positions[i][1] - positions[j][1]

                distance = math.sqrt(dx * dx + dy * dy) or 0.01

                force = (k * k) / distance

                fx = (dx / distance) * force
                fy = (dy / distance) * force

                displacement[i][0] += fx
                displacement[i][1] += fy

                displacement[j][0] -= fx
                displacement[j][1] -= fy

        # Attraction between connected repositories.
        for edge in edges:
            i = edge["source"]
            j = edge["target"]

            dx = positions[i][0] - positions[j][0]
            dy = positions[i][1] - positions[j][1]

            distance = math.sqrt(dx * dx + dy * dy) or 0.01

            similarity = edge["weight"]

            force = (
                distance * distance / k
            ) * (0.4 + similarity * 1.5)

            fx = (dx / distance) * force
            fy = (dy / distance) * force

            displacement[i][0] -= fx
            displacement[i][1] -= fy

            displacement[j][0] += fx
            displacement[j][1] += fy

        # Move nodes and gradually cool the simulation.
        for i in range(count):
            dx, dy = displacement[i]

            distance = math.sqrt(dx * dx + dy * dy) or 0.01

            scale = min(distance, temperature) / distance

            positions[i][0] += dx * scale
            positions[i][1] += dy * scale

            positions[i][0] = min(
                max(positions[i][0], left),
                right,
            )

            positions[i][1] = min(
                max(positions[i][1], top),
                bottom,
            )

        temperature *= 0.965

    return [
        (round(x, 2), round(y, 2))
        for x, y in positions
    ]


# LANGUAGE ICONS
def download_language_icons(session, languages):
    """
    Download Simple Icons and embed them as Base64 SVG images.
    """

    icons = {}

    for language, _ in languages:
        slug = ICON_MAP.get(language)

        if not slug:
            continue

        url = f"https://cdn.simpleicons.org/{slug}/C4C1CC"

        try:
            response = session.get(
                url,
                timeout=REQUEST_TIMEOUT,
            )

            response.raise_for_status()

            svg_content = response.content

            if b"<svg" not in svg_content[:1000]:
                print(f"Invalid icon received: {language}")
                continue

            encoded = base64.b64encode(
                svg_content
            ).decode("ascii")

            icons[language] = (
                f"data:image/svg+xml;base64,{encoded}"
            )

            print(f"Downloaded icon: {language}")

        except requests.RequestException as error:
            print(
                f"Could not download {language} icon: {error}",
                file=sys.stderr,
            )

    return icons


# SVG HELPERS
def format_size(size):
    value = float(size)

    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}"

        value /= 1024


def render_graph(nodes, edges, positions):
    elements = []

    # Connections.
    for edge in edges:
        x1, y1 = positions[edge["source"]]
        x2, y2 = positions[edge["target"]]

        source_language = get_repository_language(
            nodes[edge["source"]]
        )

        color = LANGUAGE_COLORS.get(
            source_language,
            ACCENT,
        )

        opacity = 0.15 + edge["weight"] * 0.4

        elements.append(
            f"""
            <line
                x1="{x1}" y1="{y1}"
                x2="{x2}" y2="{y2}"
                stroke="{color}"
                stroke-width="{1 + edge['weight'] * 1.5:.2f}"
                stroke-opacity="{opacity:.2f}"
                class="edge"
            />
            """
        )

    # Nodes.
    for index, repository in enumerate(nodes):
        x, y = positions[index]

        language = get_repository_language(repository)

        color = LANGUAGE_COLORS.get(
            language,
            ACCENT,
        )

        stars = repository["stars"]

        radius = min(
            11,
            5 + math.log1p(stars) * 1.2,
        )

        full_name = escape(repository["full_name"])
        short_name = escape(repository["name"])

        if len(short_name) > 19:
            short_name = short_name[:17] + "…"

        elements.append(
            f"""
            <g class="repo-node">
                <title>{full_name} · {stars} stars · {escape(language or "Unknown")}</title>

                <circle
                    cx="{x}" cy="{y}"
                    r="{radius + 7:.2f}"
                    fill="{color}"
                    opacity=".10"
                    filter="url(#glow)"
                />

                <circle
                    cx="{x}" cy="{y}"
                    r="{radius:.2f}"
                    fill="{color}"
                    stroke="#0D0D12"
                    stroke-width="2"
                />

                <circle
                    cx="{x}" cy="{y}"
                    r="2"
                    fill="#FFFFFF"
                    opacity=".8"
                />

                <text
                    x="{x}"
                    y="{y + radius + 15:.2f}"
                    fill="#B9B5C5"
                    font-family="Arial, sans-serif"
                    font-size="10"
                    text-anchor="middle"
                >{short_name}</text>
            </g>
            """
        )

    return "\n".join(elements)


def render_language_icons(languages, icons):
    elements = []

    columns = 8
    cell_width = 137
    start_x = 64
    start_y = 565

    supported = [
        (language, size)
        for language, size in languages
        if language in icons
    ]

    total_bytes = sum(size for _, size in languages)

    for index, (language, size) in enumerate(supported):
        column = index % columns
        row = index // columns

        x = start_x + column * cell_width
        y = start_y + row * 64

        percentage = (
            size / total_bytes * 100
            if total_bytes
            else 0
        )

        color = LANGUAGE_COLORS.get(
            language,
            TEXT_COLOR,
        )

        elements.append(
            f"""
            <g>
                <image
                    href="{icons[language]}"
                    x="{x}"
                    y="{y}"
                    width="23"
                    height="23"
                />

                <text
                    x="{x + 32}"
                    y="{y + 10}"
                    fill="{TEXT_COLOR}"
                    font-family="Arial, sans-serif"
                    font-size="11"
                    font-weight="600"
                >{escape(language)}</text>

                <text
                    x="{x + 32}"
                    y="{y + 25}"
                    fill="{color}"
                    font-family="Arial, sans-serif"
                    font-size="10"
                >{percentage:.1f}%</text>
            </g>
            """
        )

    return "\n".join(elements), len(supported)


# SVG GENERATOR
def generate_svg(profile, repositories, languages, icons):
    nodes, edges = build_graph(repositories)

    positions = calculate_positions(
        nodes,
        edges,
    )

    graph_svg = render_graph(
        nodes,
        edges,
        positions,
    )

    language_svg, language_count = render_language_icons(
        languages,
        icons,
    )

    columns = 8
    rows = math.ceil(language_count / columns)

    height = max(
        640,
        565 + rows * 64 + 25,
    )

    name = escape(profile["name"])
    login = escape(profile["login"])

    repository_count = len(repositories)
    graph_count = len(nodes)
    connection_count = len(edges)

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg
    xmlns="http://www.w3.org/2000/svg"
    width="{SVG_WIDTH}"
    height="{height}"
    viewBox="0 0 {SVG_WIDTH} {height}"
    fill="none">

    <defs>
        <filter id="glow" x="-100%" y="-100%" width="300%" height="300%">
            <feGaussianBlur stdDeviation="5"/>
        </filter>

        <linearGradient id="panel" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#15141D"/>
            <stop offset="100%" stop-color="#101016"/>
        </linearGradient>

        <style>
            .edge {{
                animation: flow 18s linear infinite;
                stroke-dasharray: 4 9;
            }}

            .repo-node {{
                animation: appear .7s ease both;
            }}

            .repo-node:nth-child(3n) {{
                animation-delay: .15s;
            }}

            .repo-node:nth-child(3n + 1) {{
                animation-delay: .3s;
            }}

            @keyframes flow {{
                to {{ stroke-dashoffset: -130; }}
            }}

            @keyframes appear {{
                from {{
                    opacity: 0;
                    transform: translateY(5px);
                }}
                to {{
                    opacity: 1;
                    transform: translateY(0);
                }}
            }}

            @media (prefers-reduced-motion: reduce) {{
                *, *::before, *::after {{
                    animation: none !important;
                }}
            }}
        </style>
    </defs>

    <!-- BACKGROUND -->
    <rect
        width="{SVG_WIDTH}"
        height="{height}"
        rx="18"
        fill="{BACKGROUND}"
    />

    <!-- HEADER -->
    <text
        x="64"
        y="83"
        fill="{TEXT_COLOR}"
        font-family="Arial, sans-serif"
        font-size="43"
        font-weight="600"
        letter-spacing="-1.5"
    >{name}</text>

    <text
        x="66"
        y="112"
        fill="#777386"
        font-family="Arial, sans-serif"
        font-size="12"
        letter-spacing="2"
    >@{login} / GITHUB REPOSITORY MAP</text>

    <text
        x="1136"
        y="77"
        fill="{ACCENT}"
        font-family="Arial, sans-serif"
        font-size="13"
        text-anchor="end"
    >{repository_count} REPOSITORIES</text>

    <!-- GRAPH PANEL -->
    <rect
        x="40"
        y="140"
        width="1120"
        height="{GRAPH_HEIGHT}"
        rx="15"
        fill="url(#panel)"
        stroke="#282431"
        stroke-width="1"
    />

    <text
        x="65"
        y="168"
        fill="#777386"
        font-family="Arial, sans-serif"
        font-size="10"
        letter-spacing="1.5"
    >REPOSITORY CONNECTIONS</text>

    <text
        x="1135"
        y="168"
        fill="#777386"
        font-family="Arial, sans-serif"
        font-size="10"
        text-anchor="end"
    >{graph_count} NODES · {connection_count} EDGES</text>

    <!-- GRAPH -->
    {graph_svg}

    <!-- LANGUAGES -->
    <text
        x="64"
        y="538"
        fill="#777386"
        font-family="Arial, sans-serif"
        font-size="11"
        letter-spacing="1.5"
    >LANGUAGES &amp; TECHNOLOGIES</text>

    {language_svg}

    <!-- FOOTER -->
    <text
        x="1136"
        y="{height - 15}"
        fill="#55515F"
        font-family="Arial, sans-serif"
        font-size="9"
        text-anchor="end"
    >GENERATED AUTOMATICALLY · GITHUB API</text>

</svg>"""


# MAIN
def main():
    session = github_session()

    print(f"Fetching GitHub profile: {GITHUB_USERNAME}")

    profile = get_profile(session)

    print(f"Profile name: {profile['name']}")

    print("Fetching repositories...")

    repositories = get_repositories(session)

    if not repositories:
        raise RuntimeError(
            "GitHub API returned no accessible repositories."
        )

    print(f"Found {len(repositories)} repositories.")

    print("Collecting language statistics...")

    repository_data, languages = collect_repository_data(
        session,
        repositories,
    )

    if not languages:
        raise RuntimeError(
            "No language data returned by GitHub API."
        )

    print("\nLanguage statistics:")

    for language, size in languages.items():
        print(f"  {language}: {format_size(size)}")

    print("\nDownloading language icons...")

    icons = download_language_icons(
        session,
        list(languages.items()),
    )

    print("\nGenerating repository graph...")

    svg = generate_svg(
        profile,
        repository_data,
        list(languages.items()),
        icons,
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8",
        newline="\n",
    ) as file:
        file.write(svg)

    print(
        f"\nGenerated {OUTPUT_FILE} "
        f"({len(svg)} characters)."
    )


if __name__ == "__main__":
    try:
        main()

    except requests.RequestException as error:
        print(
            f"GitHub API request failed: {error}",
            file=sys.stderr,
        )
        sys.exit(1)

    except Exception as error:
        print(
            f"Generation failed: {error}",
            file=sys.stderr,
        )
        sys.exit(1)
