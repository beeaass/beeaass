
import os
import math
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

COLORS = {
    "Java": "#B07219",
    "Go": "#00ADD8",
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "Python": "#3572A5",
    "Kotlin": "#A97BFF",
    "Rust": "#DEA584",
    "C": "#555555",
    "C++": "#F34B7D",
    "C#": "#178600",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "SCSS": "#C6538C",
    "PHP": "#4F5D95",
    "Ruby": "#701516",
    "Swift": "#F05138",
    "Dart": "#00B4AB",
    "Vue": "#41B883",
    "Shell": "#89E051",
    "Lua": "#000080",
    "Dockerfile": "#384D54",
    "PowerShell": "#012456",
    "Markdown": "#083FA1",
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
    """Получение всех доступных репозиториев."""
    repositories = []
    url = f"{GITHUB_API}/user/repos"

    params = {
        "visibility": "all",
        "affiliation": "owner,collaborator,organization_member",
        "per_page": 100,
        "sort": "updated",
    }

    while url:
        response = github_get(url, params=params)
        repositories.extend(response.json())

        url = response.links.get("next", {}).get("url")
        params = None

    # Убираем возможные дубликаты
    unique = {
        repo["full_name"]: repo
        for repo in repositories
    }

    return list(unique.values())


def collect_languages(repositories):
    """Суммирование языков всех доступных репозиториев."""
    totals = {}

    for index, repo in enumerate(repositories, start=1):
        print(f"[{index}/{len(repositories)}] {repo['full_name']}")

        languages = github_get(repo["languages_url"]).json()

        for language, size in languages.items():
            totals[language] = totals.get(language, 0) + size

    return totals


def format_size(size):
    if size >= 1024 * 1024:
        return f"{size / (1024 * 1024):.1f} MB"

    if size >= 1024:
        return f"{size / 1024:.1f} KB"

    return f"{size} B"


def render_language(name, size, total, x, y):
    percentage = size / total * 100
    color = COLORS.get(name, DEFAULT_COLOR)

    bar_width = 390
    filled_width = bar_width * percentage / 100

    return f"""
    <g>
        <text x="{x}" y="{y}"
              fill="#E8F0EC"
              font-family="Arial, sans-serif"
              font-size="15"
              font-weight="600">{escape(name)}</text>

        <text x="{x + 490}" y="{y}"
              fill="#83EBD0"
              font-family="monospace"
              font-size="13"
              text-anchor="end">{percentage:.1f}%</text>

        <rect x="{x}" y="{y + 10}"
              width="{bar_width}" height="8"
              rx="4" fill="#26332F"/>

        <rect x="{x}" y="{y + 10}"
              width="{filled_width:.2f}" height="8"
              rx="4" fill="{color}"/>

        <text x="{x}" y="{y + 38}"
              fill="#71847B"
              font-family="monospace"
              font-size="11">{format_size(size)}</text>
    </g>
    """


def generate_svg(languages, repository_count):
    if not languages:
        raise RuntimeError("No language statistics found.")

    sorted_languages = sorted(
        languages.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    total = sum(size for _, size in sorted_languages)

    columns = 2
    rows = math.ceil(len(sorted_languages) / columns)

    row_height = 68
    height = 190 + rows * row_height + 65

    rendered = []

    for index, (name, size) in enumerate(sorted_languages):
        column = index // rows
        row = index % rows

        x = 75 if column == 0 else 635
        y = 190 + row * row_height

        rendered.append(
            render_language(name, size, total, x, y)
        )

    languages_svg = "\n".join(rendered)

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
    width="1200" height="{height}"
    viewBox="0 0 1200 {height}"
    fill="none">

    <defs>
        <pattern id="grid" width="32" height="32"
                 patternUnits="userSpaceOnUse">
            <path d="M32 0H0V32"
                  stroke="#83EBD0" stroke-opacity=".035"/>
        </pattern>

        <radialGradient id="glow">
            <stop stop-color="#36D9B5" stop-opacity=".12"/>
            <stop offset="1" stop-color="#36D9B5" stop-opacity="0"/>
        </radialGradient>
    </defs>

    <!-- Background -->
    <rect width="1200" height="{height}" rx="16" fill="#0C1212"/>
    <rect width="1200" height="{height}" rx="16" fill="url(#grid)"/>
    <ellipse cx="1100" cy="0" rx="400" ry="300" fill="url(#glow)"/>

    <!-- Header -->
    <path d="M65 38V112" stroke="#83EBD0" stroke-width="3"/>

    <text x="90" y="76"
          fill="#E8F0EC"
          font-family="Arial, sans-serif"
          font-size="34"
          font-weight="700">Alexander Gritsuk</text>

    <text x="90" y="101"
          fill="#71847B"
          font-family="monospace"
          font-size="12"
          letter-spacing="2">GITHUB LANGUAGE STATISTICS</text>

    <text x="1135" y="65"
          fill="#83EBD0"
          font-family="monospace"
          font-size="13"
          text-anchor="end">BEEAASS</text>

    <text x="1135" y="89"
          fill="#71847B"
          font-family="monospace"
          font-size="12"
          text-anchor="end">{repository_count} REPOSITORIES</text>

    <path d="M65 140H1135" stroke="#29413B"/>

    <!-- Languages -->
    {languages_svg}

    <!-- Footer -->
    <path d="M65 {height - 55}H1135" stroke="#29413B"/>

    <text x="75" y="{height - 27}"
          fill="#71847B"
          font-family="monospace"
          font-size="11">PUBLIC + PRIVATE REPOSITORIES</text>

    <text x="1125" y="{height - 27}"
          fill="#83EBD0"
          font-family="monospace"
          font-size="11"
          text-anchor="end">TOTAL: {format_size(total)}</text>

    <rect x=".5" y=".5" width="1199" height="{height - 1}"
          rx="15.5" stroke="#29413B"/>

</svg>"""


def main():
    print("Fetching repositories...")

    repositories = get_repositories()

    print(f"Found {len(repositories)} repositories.")

    languages = collect_languages(repositories)

    print("\nLanguage totals:")

    for name, size in sorted(
        languages.items(),
        key=lambda item: item[1],
        reverse=True,
    ):
        percentage = size / sum(languages.values()) * 100
        print(f"{name}: {percentage:.2f}%")

    svg = generate_svg(languages, len(repositories))

    with open("stats.svg", "w", encoding="utf-8") as file:
        file.write(svg)

    print("\nstats.svg successfully generated.")


if __name__ == "__main__":
    main()
