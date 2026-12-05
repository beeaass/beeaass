import os
import sys
import base64
from html import escape

import requests


# CONFIG
GITHUB_API = "https://api.github.com"
GITHUB_USERNAME = "beeaass"
TOKEN = os.getenv("GH_TOKEN")
OUTPUT_FILE = "stats.svg"
REQUEST_TIMEOUT = 30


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
ICON_COLORS = {
    "Java": "ED8B00",
    "Go": "00ADD8",
    "TypeScript": "3178C6",
    "Python": "3776AB",
    "Kotlin": "7F52FF",
    "JavaScript": "F7DF1E",
    "Rust": "DEA584",
    "C++": "00599C",
    "C#": "68217A",
    "C": "A8B9CC",
    "HTML": "E34F26",
    "CSS": "1572B6",
    "PHP": "777BB4",
    "Ruby": "CC342D",
    "Swift": "F05138",
    "Dart": "0175C2",
    "Scala": "DC322F",
    "Lua": "000080",
    "Shell": "89E051",
    "PowerShell": "5391FE",
    "Vue": "41B883",
    "React": "61DAFB",
    "Svelte": "FF3E00",
}


# GITHUB SESSION
def github_session():
    if not TOKEN:
        raise RuntimeError("GH_TOKEN environment variable is not set")

    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "GitHub-Stats-Generator",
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
    return escape(profile.get("name") or profile["login"])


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
        page += 1

    unique_repositories = {
        repository["id"]: repository
        for repository in repositories
    }

    return list(unique_repositories.values())


# LANGUAGE STATISTICS
def collect_languages(session, repositories):
    languages = {}

    for repository in repositories:
        name = repository["full_name"]

        try:
            response = session.get(
                repository["languages_url"],
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()

            repository_languages = response.json()

            for language, size in repository_languages.items():
                languages[language] = (
                    languages.get(language, 0) + size
                )

            print(f"  Collected: {name}")

        except requests.RequestException as error:
            print(f"  Failed: {name} — {error}", file=sys.stderr)

    return dict(
        sorted(
            languages.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    )


# FORMAT SIZE
def format_size(size):
    value = float(size)

    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}"

        value /= 1024


# DOWNLOAD LANGUAGE ICONS

def download_language_icons(session, languages):
    icons = {}

    for language, _ in languages:
        slug = ICON_MAP.get(language)
        color = ICON_COLORS.get(language)

        if not slug or not color:
            continue

        url = f"https://cdn.simpleicons.org/{slug}/{color}"

        try:
            response = session.get(
                url,
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()

            if b"<svg" not in response.content[:1000]:
                continue

            encoded = base64.b64encode(
                response.content
            ).decode("ascii")

            icons[language] = (
                f"data:image/svg+xml;base64,{encoded}"
            )

            print(f"  Icon downloaded: {language}")

        except requests.HTTPError as error:
            if error.response is not None and error.response.status_code == 404:
                print(f"  Icon unavailable: {language}")
            else:
                print(
                    f"  Icon failed: {language} — {error}",
                    file=sys.stderr,
                )

        except requests.RequestException as error:
            print(
                f"  Icon failed: {language} — {error}",
                file=sys.stderr,
            )

    return icons


# LANGUAGE ICONS SVG
def render_language_icons(languages, icons):
    total = sum(languages.values())

    if not total:
        return ""

    elements = []
    displayed = 0

    for language, size in languages.items():
        if language not in icons:
            continue

        if displayed >= 6:
            break

        x = 68 + displayed * 64
        percentage = size / total * 100

        elements.append(f"""
            <g class="language">
                <image
                    x="{x}"
                    y="210"
                    width="32"
                    height="32"
                    href="{icons[language]}"
                />

                <text
                    x="{x + 16}"
                    y="257"
                    text-anchor="middle"
                    class="language-name"
                >{escape(language)}</text>

                <text
                    x="{x + 16}"
                    y="273"
                    text-anchor="middle"
                    class="language-percent"
                >{percentage:.1f}%</text>
            </g>
        """)

        displayed += 1

    return "\n".join(elements)


# SVG GENERATOR
def generate_svg(languages, name, icons):
    icons_svg = render_language_icons(languages, icons)

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg
    width="1100"
    height="420"
    viewBox="0 0 1100 420"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    xmlns:xlink="http://www.w3.org/1999/xlink"
>
    <defs>
        <linearGradient id="background" x1="0" y1="0" x2="1100" y2="420">
            <stop offset="0%" stop-color="#0D0D12"/>
            <stop offset="100%" stop-color="#11111B"/>
        </linearGradient>

        <filter id="glow">
            <feGaussianBlur stdDeviation="3" result="blur"/>
            <feMerge>
                <feMergeNode in="blur"/>
                <feMergeNode in="SourceGraphic"/>
            </feMerge>
        </filter>

        <style>
            @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700&amp;display=swap');

            text {{
                font-family: 'Montserrat', sans-serif;
            }}

            .title {{
                fill: #FFFFFF;
                font-size: 25px;
                font-weight: 700;
            }}

            .subtitle {{
                fill: #A1A1AA;
                font-size: 13px;
                font-weight: 400;
            }}

            .language-name {{
                fill: #D4D4D8;
                font-size: 10px;
                font-weight: 500;
            }}

            .language-percent {{
                fill: #A78BFA;
                font-size: 10px;
                font-weight: 600;
            }}

            .graph-line {{
                stroke: #8B5CF6;
                stroke-width: 1;
                opacity: 0.22;
            }}

            .graph-node {{
                fill: #A78BFA;
                filter: url(#glow);
            }}

            .language {{
                opacity: 0;
                animation: fadeIn 0.6s ease forwards;
            }}

            .language:nth-child(1) {{ animation-delay: 0.2s; }}
            .language:nth-child(2) {{ animation-delay: 0.3s; }}
            .language:nth-child(3) {{ animation-delay: 0.4s; }}
            .language:nth-child(4) {{ animation-delay: 0.5s; }}
            .language:nth-child(5) {{ animation-delay: 0.6s; }}
            .language:nth-child(6) {{ animation-delay: 0.7s; }}

            @keyframes fadeIn {{
                to {{ opacity: 1; }}
            }}

            @keyframes pulse {{
                0%, 100% {{ opacity: 0.35; }}
                50% {{ opacity: 0.9; }}
            }}

            .pulse {{
                animation: pulse 3s ease-in-out infinite;
            }}
        </style>
    </defs>

    <rect
        width="1100"
        height="420"
        rx="16"
        fill="url(#background)"
    />

    <!-- GRAPH -->
    <g>
        <path class="graph-line" d="M40 40 L180 110 L320 55 L460 130 L600 65 L740 125 L880 50 L1060 115"/>
        <path class="graph-line" d="M40 180 L180 110 L320 220 L460 130 L600 240 L740 125 L880 220 L1060 115"/>
        <path class="graph-line" d="M40 180 L180 300 L320 220 L460 340 L600 240 L740 330 L880 220 L1060 310"/>
        <path class="graph-line" d="M180 110 L180 300"/>
        <path class="graph-line" d="M320 55 L320 220"/>
        <path class="graph-line" d="M460 130 L460 340"/>
        <path class="graph-line" d="M600 65 L600 240"/>
        <path class="graph-line" d="M740 125 L740 330"/>
        <path class="graph-line" d="M880 50 L880 220"/>
        <path class="graph-line" d="M1060 115 L1060 310"/>

        <circle class="graph-node pulse" cx="40" cy="40" r="3"/>
        <circle class="graph-node" cx="180" cy="110" r="4"/>
        <circle class="graph-node pulse" cx="320" cy="55" r="3"/>
        <circle class="graph-node" cx="460" cy="130" r="4"/>
        <circle class="graph-node pulse" cx="600" cy="65" r="3"/>
        <circle class="graph-node" cx="740" cy="125" r="4"/>
        <circle class="graph-node pulse" cx="880" cy="50" r="3"/>
        <circle class="graph-node" cx="1060" cy="115" r="4"/>

        <circle class="graph-node pulse" cx="40" cy="180" r="3"/>
        <circle class="graph-node" cx="320" cy="220" r="4"/>
        <circle class="graph-node pulse" cx="600" cy="240" r="3"/>
        <circle class="graph-node" cx="880" cy="220" r="4"/>
        <circle class="graph-node pulse" cx="1060" cy="310" r="3"/>

        <circle class="graph-node" cx="180" cy="300" r="4"/>
        <circle class="graph-node pulse" cx="460" cy="340" r="3"/>
        <circle class="graph-node" cx="740" cy="330" r="4"/>
    </g>

    <!-- HEADER -->
    <g>
        <text x="68" y="75" class="title">{name}</text>
        <text x="68" y="101" class="subtitle">
            GitHub Language Statistics
        </text>
    </g>

    <!-- LANGUAGES -->
    <g>
        {icons_svg}
    </g>
</svg>
'''


# MAIN
def main():
    try:
        session = github_session()

        print("Fetching GitHub profile...")
        name = get_profile(session)
        print(f"Profile name: {name}")

        print("Fetching repositories...")
        repositories = get_repositories(session)
        print(f"Found {len(repositories)} repositories")

        print("Collecting language statistics...")
        languages = collect_languages(session, repositories)

        if not languages:
            raise RuntimeError("No language statistics found")

        total = sum(languages.values())

        print("\nLanguage statistics:")

        for language, size in languages.items():
            percentage = size / total * 100
            print(
                f"  {language}: {format_size(size)} "
                f"({percentage:.1f}%)"
            )

        print("\nDownloading language icons...")
        icons = download_language_icons(
            session,
            list(languages.items()),
        )

        print("\nGenerating SVG...")
        svg = generate_svg(
            languages,
            name,
            icons,
        )

        with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
            file.write(svg)

        print(f"Successfully generated {OUTPUT_FILE}")

    except Exception as error:
        print(
            f"Generation failed: {error}",
            file=sys.stderr,
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
