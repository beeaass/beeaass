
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


# ICON COLORS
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

    return escape(
        profile.get("name") or profile["login"]
    )


# REPOSITORIES
def get_repositories(session):
    """Fetch all repositories accessible to the authenticated account."""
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

    # Deduplicate repositories by their immutable GitHub ID.
    unique = {
        repository["id"]: repository
        for repository in repositories
    }

    return list(unique.values())


# LANGUAGE STATISTICS
def collect_languages(session, repositories):
    """Aggregate language byte counts across accessible repositories."""
    totals = {}

    for index, repository in enumerate(repositories, start=1):
        languages_url = repository.get("languages_url")

        if not languages_url:
            continue

        response = session.get(
            languages_url,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        for language, size in response.json().items():
            totals[language] = totals.get(language, 0) + size

        print(
            f"[{index}/{len(repositories)}] "
            f"{repository.get('full_name', repository.get('name', 'repository'))}"
        )

    return dict(
        sorted(
            totals.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    )


# LANGUAGE ICONS
def download_language_icons(session, languages):
    """Download colored Simple Icons and encode them as Base64."""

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
                print(
                    f"Invalid SVG icon: {language}",
                    file=sys.stderr,
                )
                continue

            encoded = base64.b64encode(
                response.content
            ).decode("ascii")

            icons[language] = (
                f"data:image/svg+xml;base64,{encoded}"
            )

            print(f"Downloaded icon: {language}")

        except requests.RequestException as error:
            print(
                f"Icon download failed ({language}): {error}",
                file=sys.stderr,
            )

    return icons


# LANGUAGE ICONS SVG
def render_language_icons(languages, icons):
    total = sum(size for _, size in languages)

    elements = []
    displayed = 0

    for language, size in languages:
        if displayed >= 6:
            break

        icon = icons.get(language)

        if not icon:
            continue

        x = 68 + displayed * 64

        percentage = (
            size / total * 100
            if total
            else 0
        )

        elements.append(
            f"""
            <g class="language">
                <image
                    x="{x}"
                    y="210"
                    width="32"
                    height="32"
                    xlink:href="{icon}"
                />

                <text
                    x="{x + 16}"
                    y="257"
                    fill="#C4C1CC"
                    font-family="Montserrat, sans-serif"
                    font-size="9"
                    text-anchor="middle"
                >{escape(language)}</text>

                <text
                    x="{x + 16}"
                    y="273"
                    fill="#A78BFA"
                    font-family="Montserrat, sans-serif"
                    font-size="9"
                    text-anchor="middle"
                >{percentage:.1f}%</text>
            </g>
            """
        )

        displayed += 1

    return "\n".join(elements)


# SVG GENERATOR
def generate_svg(languages, name, icons):
    width, height = 1100, 420

    if not languages:
        raise RuntimeError(
            "No language statistics found in accessible repositories."
        )

    icons_svg = render_language_icons(
        languages,
        icons,
    )

    return f"""<svg
    xmlns="http://www.w3.org/2000/svg"
    xmlns:xlink="http://www.w3.org/1999/xlink"
    width="{width}"
    height="{height}"
    viewBox="0 0 {width} {height}"
    fill="none">

    <defs>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@500;600;700&amp;display=swap');

            .name {{
                opacity: 0;
                animation: appear 1.2s ease .3s forwards;
            }}

            .language {{
                opacity: 0;
                animation: appear .7s ease forwards;
            }}

            .language:nth-child(2) {{ animation-delay: .45s; }}
            .language:nth-child(3) {{ animation-delay: .55s; }}
            .language:nth-child(4) {{ animation-delay: .65s; }}
            .language:nth-child(5) {{ animation-delay: .75s; }}
            .language:nth-child(6) {{ animation-delay: .85s; }}

            .graph-motion {{
                transform-box: view-box;
                transform-origin: center;
                animation: graph-drift 24s ease-in-out infinite alternate;
            }}

            .graph-nodes {{
                transform-box: view-box;
                transform-origin: center;
                animation: graph-float 11s ease-in-out infinite alternate;
            }}

            .node {{
                transform-box: fill-box;
                transform-origin: center;
                animation: pulse 5s ease-in-out infinite;
            }}

            .node:nth-child(3n) {{ animation-delay: -1.7s; }}
            .node:nth-child(3n + 1) {{ animation-delay: -3.2s; }}

            .highlight {{
                animation: breathe 4.5s ease-in-out infinite;
            }}

            .connection {{
                stroke-dasharray: 500;
                stroke-dashoffset: 0;
                animation: connection-flow 12s linear infinite;
            }}

            .connection:nth-child(3n) {{ animation-delay: -4s; }}
            .connection:nth-child(3n + 1) {{ animation-delay: -8s; }}

            @keyframes appear {{
                from {{ opacity: 0; transform: translateY(9px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}

            @keyframes graph-drift {{
                0% {{ transform: translate(0, 0) scale(1); }}
                50% {{ transform: translate(-5px, 4px) scale(1.012); }}
                100% {{ transform: translate(4px, -5px) scale(1); }}
            }}

            @keyframes graph-float {{
                0% {{ transform: translate(0, 0); }}
                50% {{ transform: translate(2px, -4px); }}
                100% {{ transform: translate(-3px, 2px); }}
            }}

            @keyframes pulse {{
                0%, 100% {{ opacity: .7; transform: scale(.9); }}
                50% {{ opacity: 1; transform: scale(1.15); }}
            }}

            @keyframes breathe {{
                0%, 100% {{ opacity: .2; }}
                50% {{ opacity: .65; }}
            }}

            @keyframes connection-flow {{
                0% {{ stroke-dashoffset: 500; }}
                100% {{ stroke-dashoffset: 0; }}
            }}

            @media (prefers-reduced-motion: reduce) {{
                *, *::before, *::after {{
                    animation-duration: 0.01ms !important;
                    animation-iteration-count: 1 !important;
                }}
            }}
        </style>

        <filter id="glow" x="-100%" y="-100%" width="300%" height="300%">
            <feGaussianBlur stdDeviation="5" result="blur"/>
            <feMerge>
                <feMergeNode in="blur"/>
                <feMergeNode in="SourceGraphic"/>
            </feMerge>
        </filter>

        <filter id="soft-glow" x="-100%" y="-100%" width="300%" height="300%">
            <feGaussianBlur stdDeviation="11"/>
        </filter>

        <clipPath id="canvas">
            <rect width="1100" height="420" rx="18"/>
        </clipPath>
    </defs>

    <g clip-path="url(#canvas)">
        <rect width="1100" height="420" fill="#0D0D12"/>

        <!-- GRAPH -->
        <g class="graph-motion">
            <g stroke="#8B7AB8" stroke-width="1" stroke-opacity=".28">
                <path class="connection" d="M624 139 L683 91 L753 112 L821 65 L899 103"/>
                <path class="connection" d="M624 139 L677 201 L742 176 L753 112"/>
                <path class="connection" d="M683 91 L714 43 L821 65"/>
                <path class="connection" d="M753 112 L812 151 L899 103"/>
                <path class="connection" d="M742 176 L812 151 L874 208 L899 103"/>
                <path class="connection" d="M677 201 L719 267 L790 242 L874 208"/>
                <path class="connection" d="M742 176 L790 242"/>
                <path class="connection" d="M812 151 L851 296 L790 242"/>
                <path class="connection" d="M874 208 L951 175 L1007 222"/>
                <path class="connection" d="M899 103 L951 175"/>
                <path class="connection" d="M951 175 L1031 129 L1052 190"/>
                <path class="connection" d="M1007 222 L1052 190 L1067 270"/>
                <path class="connection" d="M874 208 L919 278 L1007 222"/>
                <path class="connection" d="M790 242 L851 296 L919 278"/>
                <path class="connection" d="M719 267 L770 333 L851 296"/>
                <path class="connection" d="M919 278 L974 337 L1067 270"/>
                <path class="connection" d="M951 175 L1007 222"/>
                <path class="connection" d="M821 65 L899 103 L951 175"/>
                <path class="connection" d="M624 139 L590 229 L677 201"/>
                <path class="connection" d="M590 229 L719 267"/>
                <path class="connection" d="M683 91 L624 139"/>
                <path class="connection" d="M770 333 L851 296 L919 278"/>
                <path class="connection" d="M974 337 L919 278"/>
                <path class="connection" d="M1031 129 L899 103"/>
            </g>

            <g stroke="#A78BFA" stroke-width="1.3" stroke-opacity=".42">
                <path class="connection" d="M683 91 L742 176"/>
                <path class="connection" d="M753 112 L899 103"/>
                <path class="connection" d="M812 151 L951 175"/>
                <path class="connection" d="M790 242 L919 278"/>
                <path class="connection" d="M874 208 L1007 222"/>
            </g>

            <g class="graph-nodes" fill="#A99AD2">
                <circle class="node" cx="624" cy="139" r="3"/>
                <circle class="node" cx="683" cy="91" r="4"/>
                <circle class="node" cx="753" cy="112" r="5"/>
                <circle class="node" cx="821" cy="65" r="3"/>
                <circle class="node" cx="899" cy="103" r="5"/>
                <circle class="node" cx="677" cy="201" r="3"/>
                <circle class="node" cx="742" cy="176" r="7"/>
                <circle class="node" cx="812" cy="151" r="4"/>
                <circle class="node" cx="874" cy="208" r="6"/>
                <circle class="node" cx="719" cy="267" r="3"/>
                <circle class="node" cx="790" cy="242" r="5"/>
                <circle class="node" cx="851" cy="296" r="3"/>
                <circle class="node" cx="919" cy="278" r="5"/>
                <circle class="node" cx="951" cy="175" r="4"/>
                <circle class="node" cx="1007" cy="222" r="6"/>
                <circle class="node" cx="1031" cy="129" r="3"/>
                <circle class="node" cx="1052" cy="190" r="4"/>
                <circle class="node" cx="1067" cy="270" r="3"/>
                <circle class="node" cx="974" cy="337" r="3"/>
                <circle class="node" cx="770" cy="333" r="3"/>
                <circle class="node" cx="590" cy="229" r="2.5"/>
                <circle class="node" cx="714" cy="43" r="2.5"/>
            </g>

            <g class="highlight" filter="url(#soft-glow)" fill="#A78BFA">
                <circle cx="742" cy="176" r="15"/>
                <circle cx="899" cy="103" r="13"/>
                <circle cx="1007" cy="222" r="14"/>
            </g>

            <g class="graph-nodes" fill="#C4B5FD" filter="url(#glow)">
                <circle class="node" cx="742" cy="176" r="5"/>
                <circle class="node" cx="899" cy="103" r="4"/>
                <circle class="node" cx="1007" cy="222" r="4"/>
            </g>

            <g class="graph-nodes" fill="#8D80B1" opacity=".55">
                <circle class="node" cx="648" cy="54" r="1.5"/>
                <circle class="node" cx="705" cy="143" r="1.5"/>
                <circle class="node" cx="781" cy="81" r="1.5"/>
                <circle class="node" cx="839" cy="225" r="1.5"/>
                <circle class="node" cx="925" cy="63" r="1.5"/>
                <circle class="node" cx="982" cy="92" r="1.5"/>
                <circle class="node" cx="1038" cy="303" r="1.5"/>
                <circle class="node" cx="828" cy="351" r="1.5"/>
                <circle class="node" cx="664" cy="302" r="1.5"/>
                <circle class="node" cx="1080" cy="115" r="1.5"/>
            </g>
        </g>

        <!-- NAME -->
        <text class="name" x="64" y="150"
              fill="#C4C1CC"
              font-family="Montserrat, sans-serif"
              font-size="52"
              font-weight="600"
              letter-spacing="-1.8">{name}</text>

        <!-- LANGUAGE ICONS -->
        <g>
            {icons_svg}
        </g>
    </g>
</svg>"""

# FORMAT SIZE
def format_size(size):
    value = float(size)

    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}"

        value /= 1024

# MAIN
def main():
    session = github_session()

    print(f"Fetching GitHub profile: {GITHUB_USERNAME}...")

    name = get_profile(session)

    print(f"Profile name: {name}")

    print("Fetching repositories...")

    repositories = get_repositories(session)

    if not repositories:
        raise RuntimeError(
            "GitHub API returned no accessible repositories."
        )

    print(f"Found {len(repositories)} repositories.")

    print("Collecting language statistics...")

    languages = collect_languages(
        session,
        repositories,
    )

    if not languages:
        raise RuntimeError(
            "No language data returned by GitHub API."
        )

    print("\nLanguage statistics:")

    for language, size in languages.items():
        percentage = (
            size / sum(languages.values()) * 100
        )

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

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8",
        newline="\n",
    ) as file:
        file.write(svg)

    print(
        f"Generated {OUTPUT_FILE} "
        f"({len(svg)} characters)."
    )


# ENTRY POINT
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
