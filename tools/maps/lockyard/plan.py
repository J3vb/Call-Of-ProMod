"""Draw the plan from the same centimetre transforms used by the editor."""

from html import escape

INK, PAPER = "#183330", "#f7f5eb"
TEAMS = {"Attack": "#bd431d", "Defense": "#23559a"}
WALL, LOW, RISE, WATER = "#74847d", "#ac9980", "#d0c4aa", "#75bcca"
LEFT, TOP, WIDTH, HEIGHT = 50, 130, 1120, 800


def xy(point):
    return LEFT + WIDTH / 2 + point[0] / 10, TOP + HEIGHT / 2 + point[1] / 10


def rect(x, y, w, h, color, extra=""):
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
            f'fill="{color}"{extra}/>')


def label(x, y, value, size=17, *, bold=False, anchor="start", color=INK):
    weight = "bold" if bold else "normal"
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" fill="{color}">{escape(str(value))}</text>')


def geometry(parts):
    """Cut away overhead parts. Draw the canal below the deck, walls above cover."""
    yield rect(LEFT, TOP, WIDTH, HEIGHT, "#eae7db")
    layers = []
    for part in parts:
        x, y = xy(part["center"])
        w, d, h = part["size"]
        z = part["center"][2]
        upper = z + h / 2
        if part["material"] == "water":
            color = WATER
        elif not part["collision"] or z - h / 2 >= 192:
            continue
        elif upper <= 0:
            color = "#eae7db"
        elif part["name"] == "LoadingDock" or part["name"].endswith("Steps"):
            color = RISE
        elif upper < 192:
            color = LOW
        else:
            color = WALL
        edge = ' stroke="#40574e" stroke-width=".8"' if upper > 0 else ""
        layers.append((upper, rect(x - w / 20, y - d / 20, w / 10, d / 10, color, edge)))
    for _, box in sorted(layers):
        yield box
    for i in range(-5, 6):
        x, _ = xy((1000 * i, 0))
        yield rect(x, TOP, 1, HEIGHT, INK, ' opacity=".09"')
    for i in range(-3, 4):
        _, y = xy((0, 1000 * i))
        yield rect(LEFT, y, WIDTH, 1, INK, ' opacity=".09"')


def routes():
    for team in TEAMS:
        for destination in ("A", "Mid", "B"):
            yield f"{team}1-{destination}", TEAMS[team]
    yield "A-B", INK


def markings(scene, report):
    for key, color in routes():
        points = " ".join("%.1f,%.1f" % xy(p) for p in report["paths"][key])
        line = f'<polyline points="{points}" fill="none" stroke-linejoin="round"'
        if key == "A-B":
            line += ' stroke-dasharray="10 7"'
        yield line + ' stroke="white" stroke-width="8"/>'
        yield line + f' stroke="{color}" stroke-width="5"/>'

    for name, position in scene["callouts"].items():
        x, y = xy(position)
        width = 10 * len(name) + 17
        # A site can move up to the bridge. Offset a nearby label to keep the
        # site letter readable while retaining a pointer to the feature.
        for point in scene["points"].values():
            px, py = xy(point)
            if abs(px - x) < width / 2 + 24 and abs(py - y) < 37:
                offset = 40 if y >= py else -40
                yield f'<path d="M{x:g} {y:g}v{offset}" stroke="{INK}" stroke-width="2"/>'
                y += offset
        x = max(LEFT + width / 2, min(x, LEFT + WIDTH - width / 2))
        y = max(TOP + 13, min(y, TOP + HEIGHT - 13))
        yield rect(x - width / 2, y - 13, width, 26, PAPER, ' opacity=".94" rx="3"')
        yield label(x, y + 5, name, 15, anchor="middle", bold=True)

    for start in scene["starts"]:
        x, y = xy(start["position"])
        color = TEAMS[start["name"][:-1]]
        yield f'<circle cx="{x:g}" cy="{y:g}" r="6" fill="{color}" stroke="white" stroke-width="2"/>'
        if start["name"].endswith("1"):
            yield label(x, y + 3, 1, 9, bold=True, anchor="middle", color="white")
    for name, position in scene["points"].items():
        x, y = xy(position)
        if name == "Mid":
            yield rect(x - 25, y - 14, 50, 28, INK)
            yield label(x, y + 6, "MID", 16, bold=True, anchor="middle", color=PAPER)
        else:
            yield (f'<circle cx="{x:g}" cy="{y:g}" r="20" fill="#fdd36b" '
                   f'stroke="{INK}" stroke-width="3"/>')
            yield label(x, y + 7, name, 21, bold=True, anchor="middle")


def ledger(report):
    yield label(1220, 157, "Route distances", 26, bold=True)
    for x, name in [(1400, "LENGTH"), (1510, "WALK"), (1620, "SPRINT")]:
        yield label(x, 201, name, 14, anchor="end", bold=True)
    y = 201
    for key, color in routes():
        if key.endswith("1-A") or key == "A-B":
            y += 42
            title = "Site rotation" if key == "A-B" else key[:-3] + " 1"
            yield rect(1220, y - 10, 30, 5, color)
            yield label(1261, y, title, 19, bold=True, color=color)
        y += 37
        row = report["timings"][key]
        yield label(1220, y, "A to B" if key == "A-B" else key.split("-")[1], bold=True)
        for x, value in [(1400, f'{row["cm"] / 100:.1f} m'),
                         (1510, f'{row["walk_s"]:.1f} s'), (1620, f'{row["sprint_s"]:.1f} s')]:
            yield label(x, y, value, anchor="end")
    yield label(1220, 639, "Estimates from rest · 4.90 and 6.95 m/s", 16)
    yield rect(1220, 670, 400, 1, "#9fa99e")
    yield label(1220, 717, "Map key", 26, bold=True)
    for i, (color, name) in enumerate([(WALL, "Tall solids"), (LOW, "Low cover"),
                                       (RISE, "Steps and dock"), (WATER, "Water")]):
        x, y = 1220 + i % 2 * 210, 765 + i // 2 * 43
        yield rect(x, y - 16, 27, 18, color)
        yield label(x + 40, y, name)
    yield f'<path d="M1220 847h28" stroke="{INK}" stroke-width="5" stroke-dasharray="11 6"/>'
    yield label(1260, 853, "A to B rotation")
    for i, (name, color) in enumerate(TEAMS.items()):
        x = 1220 + 210 * i
        yield f'<circle cx="{x + 13}" cy="895" r="7" fill="{color}"/>'
        yield label(x + 40, 901, name + " start")


def draw(scene, report):
    """Return a self-contained SVG. North is -Y, with 10 drawing units per metre."""
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1670" height="1020" '
        'viewBox="0 0 1670 1020" font-family="DejaVu Sans, sans-serif">',
        '<title>Lockyard tactical plan and estimated traversal times</title>',
        f'<defs><clipPath id="bounds">{rect(LEFT, TOP, WIDTH, HEIGHT, "white")}</clipPath></defs>',
        rect(0, 0, 1670, 1020, PAPER),
        label(50, 80, "LOCKYARD", 46, bold=True),
        label(367, 77, "Weir Street   /   Tactical plan", 24),
        label(1620, 76, "5v5  /  SEARCH & DESTROY", 17, bold=True, anchor="end"),
        '<g clip-path="url(#bounds)">', *geometry(scene["parts"]), *markings(scene, report), '</g>',
        rect(LEFT, TOP, WIDTH, HEIGHT, "none", f' stroke="{INK}" stroke-width="2"'),
        *ledger(report),
        rect(50, 972, 200, 10, "none", f' stroke="{INK}" stroke-width="2"'),
        rect(50, 972, 100, 10, INK),
        label(266, 983, "20 m", bold=True),
        label(375, 983, "112 × 80 m   /   10 m grid"),
        label(1170, 983, "NORTH  ↑", bold=True, anchor="end"),
        '</svg>',
    ]
    return "\n".join(lines) + "\n"
