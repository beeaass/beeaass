
def generate_svg(languages, repository_count):
    import math
    from html import escape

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

    width = 1200
    header_height = 245
    row_height = 91
    footer_height = 85
    height = header_height + rows * row_height + footer_height

    palette = [
        "#A78BFA",
        "#818CF8",
        "#60A5FA",
        "#C084FC",
        "#8B9CF6",
        "#A78BFA",
    ]

    cards = []

    for index, (name, size) in enumerate(sorted_languages):
        column = index // rows
        row = index % rows

        x = 64 if column == 0 else 620
        y = header_height + row * row_height

        percentage = size / total * 100
        color = COLORS.get(name, palette[index % len(palette)])

        card_width = 516
        bar_width = 480
        filled_width = bar_width * percentage / 100

        delay = index * 0.075

        cards.append(f"""
        <g class="language-card"
           style="animation-delay:{delay:.3f}s">

            <rect x="{x}" y="{y}"
                  width="{card_width}" height="76"
                  rx="9"
                  fill="#11131D"
                  stroke="#25263A"
                  stroke-width="1"/>

            <rect x="{x}" y="{y}"
                  width="3" height="76"
                  rx="1.5"
                  fill="{color}"
                  opacity=".9"/>

            <text x="{x + 22}" y="{y + 26}"
                  fill="#F0EFF8"
                  font-family="Arial, sans-serif"
                  font-size="15"
                  font-weight="600">{escape(name)}</text>

            <text x="{x + 494}" y="{y + 26}"
                  fill="{color}"
                  font-family="monospace"
                  font-size="14"
                  text-anchor="end"
                  font-weight="600">{percentage:.2f}%</text>

            <rect x="{x + 22}" y="{y + 39}"
                  width="{bar_width}" height="5"
                  rx="2.5"
                  fill="#292A3C"/>

            <rect class="progress"
                  x="{x + 22}" y="{y + 39}"
                  width="{filled_width:.3f}" height="5"
                  rx="2.5"
                  fill="{color}"
                  style="transform-origin:{x + 22}px {y + 41.5}px;
                         animation-delay:{0.3 + delay:.3f}s"/>

            <text x="{x + 22}" y="{y + 63}"
                  fill="#77798E"
                  font-family="monospace"
                  font-size="10">{format_size(size)}</text>

            <circle cx="{x + 494}" cy="{y + 59}"
                    r="2.5" fill="{color}" opacity=".8"/>
        </g>
        """)

    cards_svg = "\n".join(cards)

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
        xmlns:xlink="http://www.w3.org/1999/xlink"
        width="{width}"
        height="{height}"
        viewBox="0 0 {width} {height}"
        fill="none">

    <defs>
        <linearGradient id="background" x1="0" y1="0" x2="1" y2="1">
            <stop stop-color="#090A10"/>
            <stop offset=".55" stop-color="#10111B"/>
            <stop offset="1" stop-color="#0A0B12"/>
        </linearGradient>

        <linearGradient id="titleGradient" x1="0" y1="0" x2="1" y2="0">
            <stop stop-color="#FFFFFF"/>
            <stop offset=".65" stop-color="#C8B9FF"/>
            <stop offset="1" stop-color="#818CF8"/>
        </linearGradient>

        <radialGradient id="purpleGlow">
            <stop stop-color="#8B5CF6" stop-opacity=".2"/>
            <stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/>
        </radialGradient>

        <radialGradient id="blueGlow">
            <stop stop-color="#3B82F6" stop-opacity=".12"/>
            <stop offset="1" stop-color="#3B82F6" stop-opacity="0"/>
        </radialGradient>

        <pattern id="grid" width="36" height="36"
                 patternUnits="userSpaceOnUse">
            <path d="M36 0H0V36"
                  stroke="#FFFFFF" stroke-opacity=".025"/>
        </pattern>

        <style>
            .language-card {{
                opacity: 0;
                animation: appear .7s ease forwards;
            }}

            .progress {{
                transform: scaleX(0);
                animation: fillBar 1.4s cubic-bezier(.16,1,.3,1) forwards;
            }}

            .orb {{
                transform-box: fill-box;
                transform-origin: center;
                animation: breathe 5s ease-in-out infinite;
            }}

            .orbit {{
                transform-box: fill-box;
                transform-origin: center;
                animation: rotate 24s linear infinite;
            }}

            .light {{
                animation: pulse 3s ease-in-out infinite;
            }}

            @keyframes appear {{
                from {{ opacity: 0; transform: translateY(12px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}

            @keyframes fillBar {{
                to {{ transform: scaleX(1); }}
            }}

            @keyframes breathe {{
                0%, 100% {{ opacity: .35; }}
                50% {{ opacity: .85; }}
            }}

            @keyframes rotate {{
                to {{ transform: rotate(360deg); }}
            }}

            @keyframes pulse {{
                0%, 100% {{ opacity: .35; }}
                50% {{ opacity: 1; }}
            }}
        </style>
    </defs>

    <!-- BACKGROUND -->
    <rect width="{width}" height="{height}" rx="16"
          fill="url(#background)"/>

    <rect width="{width}" height="{height}" rx="16"
          fill="url(#grid)"/>

    <ellipse class="orb" cx="1060" cy="60"
             rx="290" ry="210" fill="url(#purpleGlow)"/>

    <ellipse class="orb" cx="120" cy="420"
             rx="280" ry="250" fill="url(#blueGlow)"/>

    <!-- DECORATION -->
    <path d="M0 0H330L0 330V0Z"
          fill="#8B5CF6" fill-opacity=".025"/>

    <path d="M1200 0H1120L1200 80"
          stroke="#A78BFA" stroke-opacity=".4"/>

    <g class="orbit" opacity=".35">
        <circle cx="1060" cy="95" r="65"
                stroke="#A78BFA" stroke-dasharray="2 8"/>
        <circle cx="1060" cy="95" r="88"
                stroke="#818CF8" stroke-opacity=".35"/>
    </g>

    <circle class="light" cx="1060" cy="7"
            r="3" fill="#A78BFA"/>

    <!-- HEADER -->
    <text x="65" y="57"
          fill="#8B7ABF"
          font-family="monospace"
          font-size="11"
          letter-spacing="4">PERSONAL DEVELOPER ARCHIVE</text>

    <text x="65" y="119"
          fill="url(#titleGradient)"
          font-family="Arial, Helvetica, sans-serif"
          font-size="48"
          font-weight="700"
          letter-spacing="-1.5">Alexander Gritsuk</text>

    <text x="68" y="151"
          fill="#77798E"
          font-family="monospace"
          font-size="12"
          letter-spacing="2">LANGUAGE DISTRIBUTION / GITHUB</text>

    <!-- METRICS -->
    <g>
        <rect x="65" y="177" width="220" height="48"
              rx="7" fill="#171724"
              stroke="#303047"/>

        <text x="82" y="195"
              fill="#77798E"
              font-family="monospace"
              font-size="9">REPOSITORIES</text>

        <text x="82" y="215"
              fill="#EDEAF9"
              font-family="monospace"
              font-size="15"
              font-weight="600">{repository_count}</text>

        <rect x="297" y="177" width="220" height="48"
              rx="7" fill="#171724"
              stroke="#303047"/>

        <text x="314" y="195"
              fill="#77798E"
              font-family="monospace"
              font-size="9">LANGUAGES</text>

        <text x="314" y="215"
              fill="#EDEAF9"
              font-family="monospace"
              font-size="15"
              font-weight="600">{len(languages)}</text>

        <rect x="529" y="177" width="220" height="48"
              rx="7" fill="#171724"
              stroke="#303047"/>

        <text x="546" y="195"
              fill="#77798E"
              font-family="monospace"
              font-size="9">TOTAL CODE SIZE</text>

        <text x="546" y="215"
              fill="#EDEAF9"
              font-family="monospace"
              font-size="15"
              font-weight="600">{format_size(total)}</text>
    </g>

    <text x="1135" y="195"
          fill="#A78BFA"
          font-family="monospace"
          font-size="11"
          text-anchor="end">01 / LANGUAGE INDEX</text>

    <text x="1135" y="215"
          fill="#77798E"
          font-family="monospace"
          font-size="10"
          text-anchor="end">ALL AVAILABLE LANGUAGES</text>

    <path d="M65 238H1135" stroke="#343148"/>

    <!-- LANGUAGE GRID -->
    <text x="65" y="268"
          fill="#D8D3EA"
          font-family="monospace"
          font-size="10"
          letter-spacing="2">TECHNOLOGY COMPOSITION</text>

    {cards_svg}

    <!-- FOOTER -->
    <path d="M65 {height - 55}H1135"
          stroke="#343148"/>

    <circle cx="72" cy="{height - 29}"
            r="3" fill="#A78BFA"/>

    <text x="84" y="{height - 25}"
          fill="#77798E"
          font-family="monospace"
          font-size="10"
          letter-spacing="1">PUBLIC + PRIVATE REPOSITORIES</text>

    <text x="1135" y="{height - 25}"
          fill="#77798E"
          font-family="monospace"
          font-size="10"
          text-anchor="end">BEEAASS / 2026</text>

    <!-- BORDER -->
    <rect x=".5" y=".5"
          width="1199" height="{height - 1}"
          rx="15.5"
          stroke="#343148"/>

</svg>"""
