
def generate_svg(languages, repository_count):
    import re
    import urllib.request
    from html import escape

    width, height = 1100, 420

    # LANGUAGE ICONS
    icon_map = {
        "Java": "java",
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

    def get_icon(slug):
        url = f"https://cdn.simpleicons.org/{slug}"

        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
            )

            with urllib.request.urlopen(request, timeout=10) as response:
                svg = response.read().decode("utf-8")

            match = re.search(
                r'<svg[^>]*viewBox="([^"]+)"[^>]*>(.*?)</svg>',
                svg,
                re.DOTALL,
            )

            if not match:
                return None

            view_box, content = match.groups()

            return (
                f'<svg x="{{x}}" y="210" width="32" height="32" '
                f'viewBox="{view_box}" '
                f'xmlns="http://www.w3.org/2000/svg">'
                f'{content}</svg>'
            )

        except Exception:
            return None

    # ICON COLLECTION
    sorted_languages = sorted(
        languages.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    icons = []

    for name, _ in sorted_languages:
        slug = icon_map.get(name)

        if not slug:
            continue

        icon = get_icon(slug)

        if not icon:
            continue

        x = 68 + len(icons) * 64

        if x > 452:
            break

        icons.append(icon.replace("{x}", str(x)))

    icons_svg = "\n".join(icons)

    # SVG
    return f"""<svg
    xmlns="http://www.w3.org/2000/svg"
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

            .node:nth-child(3n) {{
                animation-delay: -1.7s;
            }}

            .node:nth-child(3n + 1) {{
                animation-delay: -3.2s;
            }}

            .highlight {{
                animation: breathe 4.5s ease-in-out infinite;
            }}

            .connection {{
                stroke-dasharray: 500;
                animation: connection-flow 12s linear infinite;
            }}

            .connection:nth-child(3n) {{
                animation-delay: -4s;
            }}

            .connection:nth-child(3n + 1) {{
                animation-delay: -8s;
            }}

            @keyframes appear {{
                from {{
                    opacity: 0;
                    transform: translateY(9px);
                }}
                to {{
                    opacity: 1;
                    transform: translateY(0);
                }}
            }}

            @keyframes graph-drift {{
                0% {{
                    transform: translate(0, 0) scale(1);
                }}
                50% {{
                    transform: translate(-5px, 4px) scale(1.012);
                }}
                100% {{
                    transform: translate(4px, -5px) scale(1);
                }}
            }}

            @keyframes graph-float {{
                0% {{
                    transform: translate(0, 0);
                }}
                50% {{
                    transform: translate(2px, -4px);
                }}
                100% {{
                    transform: translate(-3px, 2px);
                }}
            }}

            @keyframes pulse {{
                0%, 100% {{
                    opacity: .7;
                    transform: scale(.9);
                }}
                50% {{
                    opacity: 1;
                    transform: scale(1.15);
                }}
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
        <!-- BACKGROUND -->
        <rect width="1100" height="420" fill="#0D0D12"/>

        <!-- GRAPH -->
        <g class="graph-motion">

            <!-- CONNECTIONS -->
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

            <!-- NODES -->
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

            <!-- HIGHLIGHTS -->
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

            <!-- PERIPHERAL NODES -->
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
        <text
            class="name"
            x="64"
            y="150"
            fill="#C4C1CC"
            font-family="Montserrat, sans-serif"
            font-size="52"
            font-weight="600"
            letter-spacing="-1.8"
        >Alexander Gritsuk</text>

        <!-- LANGUAGE ICONS -->
        <g class="language">
            {icons_svg}
        </g>
    </g>
</svg>"""
