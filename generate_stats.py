
import os
import requests
from html import escape

GITHUB_USERNAME = "beeaass"
GITHUB_API = "https://api.github.com"

TOKEN = os.environ["GH_TOKEN"]

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

LANGUAGE_COLORS = {
    "Python": "#3572A5",
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "HTML": "#E34C26",
    "CSS": "#663399",
    "Java": "#B07219",
    "Kotlin": "#A97BFF",
    "C": "#555555",
    "C++": "#F34B7D",
    "C#": "#178600",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "PHP": "#4F5D95",
    "Ruby": "#701516",
    "Shell": "#89E051",
    "Dart": "#00B4AB",
    "Vue": "#41B883",
    "Swift": "#F05138",
    "Lua": "#000080",
    "SCSS": "#C6538C",
    "Markdown": "#083FA1",
    "PowerShell": "#012456",
    "Dockerfile": "#384D54",
}

DEFAULT_COLOR = "#83EBD0"


def github_get(url, params=None):
    response = requests.get(
        url,
        headers=HEADERS,
        params=params,
        timeout=30,
    )
    response.raise_for_status()
    return response


def get_repositories():
    """Получение всех собственных публичных и приватных репозиториев."""
    repositories = []
    url = f"{GITHUB_API}/user/repos"

    params = {
        "visibility": "all",
        "affiliation": "owner",
        "per_page": 100,
        "sort": "updated",
        "direction": "desc",
    }

    while url:
        response = github_get(url, params=params)
        repositories.extend(response.json())
        url = response.links.get("next", {}).get("url")
        params = None

    return repositories


def collect_languages(repositories):
    """Суммирование байтов языков по всем репозиториям."""
    totals = {}

    for repo in repositories:
        if repo.get("fork"):
            continue

        url = repo["languages_url"]
        languages = github_get(url).json()

        for language, size in languages.items():
            totals[language] = totals.get(language, 0) + size

    return totals


def format_size(size):
    if size >= 1024 * 1024:
        return f"{size / (1024 * 1024):.1f} MB"
    if size >= 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size} B"


def generate_svg(languages, repository_count):
    width = 1200
    height = 480

    total_bytes = sum(languages.values())

    if total_bytes == 0:
        raise RuntimeError("No language statistics found.")

    sorted_languages = sorted(
        languages.items(),
        key=lambda item: item[1],
        reverse=True,
    )[:7]

    rows = []

    start_y = 190
    row_height = 39
    bar_width = 490
    bar_height = 7

    for index, (name, size) in enumerate(sorted_languages):
        y = start_y + index * row_height
        percentage = size / total_bytes * 100
        color = LANGUAGE_COLORS.get(name, DEFAULT_COLOR)

        rows.append(f"""
        <g>
            <text x="100" y="{y}"
                  fill="#E8F0EC"
                  font-family="Arial, sans-serif"
                  font-size="15"
                  font-weight="600">{escape(name)}</text>

            <rect x="300" y="{y - 11}"
                  width="{bar_width}" height="{bar_height}"
                  rx="4" fill="#26332F"/>

            <rect x="300" y="{y - 11}"
                  width="{bar_width * percentage / 100:.2f}"
                  height="{bar_height}"
                  rx="4" fill="{color}"/>

            <text x="825" y="{y}"
                  fill="#83EBD0"
                  font-family="monospace"
                  font-size="14"
                  text-anchor="end">{percentage:.1f}%</text>

            <text x="850" y="{y}"
                  fill="#71847B"
                  font-family="monospace"
                  font-size="12">{format_size(size)}</text>
        </g>
        """)

    rows_svg = "\n".join(rows)

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
        width="{width}" height="{height}"
        viewBox="0 0 {width} {height}"
        fill="none">

    <defs>
        <pattern id="grid" width="32" height="32"
                 patternUnits="userSpaceOnUse">
            <path d="M32 0H0V32"
                  stroke="#83EBD0" stroke-opacity=".045"/>
        </pattern>
        <radialGradient id="glow">
            <stop stop-color="#36D9B5" stop-opacity=".12"/>
            <stop offset="1" stop-color="#36D9B5" stop-opacity="0"/>
        </radialGradient>
    </defs>

    <!-- Background -->
    <rect width="1200" height="480" rx="16" fill="#0C1212"/>
    <rect width="1200" height="480" rx="16" fill="url(#grid)"/>
    <ellipse cx="1100" cy="0" rx="400" ry="300" fill="url(#glow)"/>

    <!-- Header -->
    <path d="M55 38V115" stroke="#83EBD0" stroke-width="3"/>

    <text x="80" y="75"
          fill="#83EBD0"
          font-family="Arial, sans-serif"
          font-size="34"
          font-weight="700">Alexander Gritsuk</text>

    <text x="80" y="101"
          fill="#71847B"
          font-family="monospace"
          font-size="12"
          letter-spacing="3">GITHUB LANGUAGE STATISTICS</text>

    <text x="1125" y="63"
          fill="#83EBD0"
          font-family="monospace"
          font-size="13"
          text-anchor="end">BEEAASS / GITHUB</text>

    <text x="1125" y="88"
          fill="#71847B"
          font-family="monospace"
          font-size="12"
          text-anchor="end">{repository_count} REPOSITORIES</text>

    <path d="M55 140H1145" stroke="#29413B"/>

    <!-- Section -->
    <text x="80" y="171"
          fill="#E8F0EC"
          font-family="Arial, sans-serif"
          font-size="17"
          font-weight="600">LANGUAGE DISTRIBUTION</text>

    {rows_svg}

    <!-- Footer -->
    <path d="M55 447H1145" stroke="#29413B"/>

    <text x="80" y="468"
          fill="#71847B"
          font-family="monospace"
          font-size="11">PUBLIC + PRIVATE REPOSITORIES</text>

    <text x="1120" y="468"
          fill="#83EBD0"
          font-family="monospace"
          font-size="11"
          text-anchor="end">TOTAL: {format_size(total_bytes)}</text>

    <rect x=".5" y=".5" width="1199" height="479"
          rx="15.5" stroke="#29413B"/>

    </svg>"""


def main():
    print("Fetching GitHub repositories...")

    repositories = get_repositories()

    print(f"Found {len(repositories)} owned repositories.")

    languages = collect_languages(repositories)

    if not languages:
        raise RuntimeError("No language data available.")

    svg = generate_svg(languages, len(repositories))

    with open("stats.svg", "w", encoding="utf-8") as file:
        file.write(svg)

    print("stats.svg successfully generated.")

    for name, size in sorted(
        languages.items(),
        key=lambda item: item[1],
        reverse=True,
    ):
        percentage = size / sum(languages.values()) * 100
        print(f"{name}: {percentage:.2f}%")


if __name__ == "__main__":
    main()
