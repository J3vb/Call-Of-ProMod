"""Draw ground-level collision plans registered to the orthographic PNGs."""

from html import escape
import json
from pathlib import Path
import struct

from .survey import EYES


def project(plan, x, y, *_):
    cx, cy = plan["center"]
    width, height = plan["pixels"]
    return width/2 + (x-cx)*plan["ppm"], height/2 - (y-cy)*plan["ppm"]


def diagram(data):
    name, plan = data["name"], data["plan"]
    w, h = plan["pixels"]
    ppm = plan["ppm"]
    step = plan["grid"] * ppm
    ox, oy = project(plan, 0, 0)
    points = " ".join("%.2f,%.2f" % project(plan, *p) for p in data["edge"])
    font = 26 if w == h else 32
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"
        font-family="Arial, sans-serif" font-size="{font}" font-weight="bold" text-anchor="middle">
        <title>{name} · local study · north up · {ppm} px/m at native size</title>
        <defs><pattern id="grid{name}" x="{ox}" y="{oy}" width="{step}" height="{step}" patternUnits="userSpaceOnUse">
        <path d="M {step} 0 H 0 V {step}" fill="none" stroke="#71918b" stroke-width="2"/></pattern></defs>
        <g class="ground"><rect width="100%" height="100%" fill="#c6d1c9"/>
        <polygon points="{points}" fill="#f3f0e5"/></g>
        <rect width="100%" height="100%" fill="url(#grid{name})" opacity=".58"/>
        <g class="objects">''']
    labels = []
    for index, x, y, z, a, b, half, angle in sorted(data["boxes"], key=lambda box: box[3]+box[6]):
        key = data["layout"][index][0]
        top = z + half
        if top <= .1 or z-half > EYES[0]:
            continue
        px, py = project(plan, x, y)
        fill = "#25545a" if top >= EYES[0] else "#d89546"
        if key in plan.get("limits", []):
            fill = "#102f35"
        svg.append(f'''<rect x="{-a*ppm:.2f}" y="{-b*ppm:.2f}" width="{2*a*ppm:.2f}" height="{2*b*ppm:.2f}"
            transform="translate({px:.2f} {py:.2f}) rotate({-angle:.3f})" fill="{fill}" stroke="#173438">
            <title>{escape(key)} · #{index} · Z {z-half:.2f} to {top:.2f} m</title></rect>''')
        if data["assets"][key]["group"] == "Cover":
            labels.append(f'<text x="{px}" y="{py+8}" fill="white">{top:.2f}</text>')
    if plan.get("labels"):
        for key, pos, _ in data["layout"]:
            if key in plan["labels"]:
                px, py = project(plan, *pos)
                labels.append(f'<text x="{px}" y="{py+10}" fill="white">{escape(key)}</text>')
    svg.append(f'''</g><g class="labels" stroke="#183537" stroke-width="6" paint-order="stroke">
        {''.join(labels)}</g><g class="starts">''')
    for i, (x, y, yaw) in enumerate(data["starts"], 1):
        px, py = project(plan, x, y)
        svg.append(f'''<g transform="translate({px:.2f} {py:.2f})"><title>Start {i} · yaw {yaw}°</title>
            <path d="M16 -14 L43 0 L16 14Z" fill="#3269c0" transform="rotate({-yaw})"/>
            <circle r="23" fill="#3269c0" stroke="white" stroke-width="3"/>
            <text y="9" font-size="26" fill="white">{i}</text></g>''')
    svg.append(f'''</g><g fill="#102f35" stroke="white" stroke-width="5" paint-order="stroke">
        <text x="{w-58}" y="43">N</text><path d="M{w-58} 55 l-19 49 19 -13 19 13Z"/>
        <text x="{40+step/2}" y="{h-44}">{plan['grid']} m</text>
        <path d="M40 {h-34} v12 h{step} v-12" fill="none" stroke-width="13"/>
        <path d="M40 {h-34} v12 h{step} v-12" fill="none" stroke="#102f35" stroke-width="7"/>
        <text x="{w-30}" y="{h-22}" text-anchor="end">{name.upper()}  /  LOCAL STUDY</text></g></svg>''')
    return "".join(svg)


def require_png(path, size):
    with path.open("rb") as stream:
        header = stream.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", header[16:24]) != tuple(size):
        raise ValueError(f"Missing or incorrect render dimensions for {path.name}")


def publish(root, names):
    sections = []
    for name in names:
        folder = root / name
        data = json.loads((folder / "survey.json").read_text(encoding="utf-8"))
        evidence = json.loads((folder / "render.json").read_text(encoding="utf-8"))
        plan = data["plan"]
        require_png(folder / "overhead.png", plan["pixels"])
        svg = diagram(data)
        (folder / "tactical.svg").write_text(svg, encoding="utf-8")
        views = []
        for key, pos, yaw, pitch, fov in data["cameras"]:
            require_png(folder / (key+".png"), data["view_pixels"])
            views.append(dict(key=key, pos=pos, yaw=yaw, pitch=pitch, fov=fov, xy=project(plan, *pos)))
        for ray, hit in zip(data["rays"], evidence["hits"], strict=True):
            ray.update(mesh=hit, a=project(plan, *ray["start"]), b=project(plan, *ray["end"]))
        sections.append(dict(name=name, plan=plan, views=views, rays=data["rays"],
                             objects=len(data["assets"]), instances=len(data["layout"]),
                             notes=data["notes"], source=data["source"],
                             starts=len(data["starts"]), blender=evidence["blender"], svg=svg))
    template = Path(__file__).with_name("atlas.html").read_text(encoding="utf-8")
    payload = json.dumps(sections).replace("<", "\\u003c")
    (root / "index.html").write_text(template.replace("/*DATA*/", payload), encoding="utf-8")
