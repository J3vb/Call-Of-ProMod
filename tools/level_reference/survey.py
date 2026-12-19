"""Measure the authored placements. Distances are Blender metres, yaw is in degrees."""

from collections import Counter
from math import cos, dist, isfinite, radians, sin
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]
EYES = (1.64, 1.04, .48)  # CallOfProModCharacter.h, default standing, crouch and prone


def first_box(boxes, start, end):
    """Clip a finite 3D segment against each yawed collision box in its local frame."""
    nearest = None
    for index, x, y, z, w, d, h, angle in boxes:
        c, s = cos(radians(angle)), sin(radians(angle))

        def local(point):
            u, v, t = point
            return (u-x)*c + (v-y)*s, (v-y)*c - (u-x)*s, t-z

        lo, hi = 0., 1.
        for a, b, half in zip(local(start), local(end), (w, d, h)):
            if abs(a-b) < 1e-10:
                if abs(a) > half:
                    break
                continue
            t1, t2 = sorted(((-half-a)/(b-a), (half-a)/(b-a)))
            lo, hi = max(lo, t1), min(hi, t2)
            if lo > hi:
                break
        else:
            if nearest is None or lo < nearest[0]:
                nearest = lo, index
    return nearest


def identifier(value):
    """Output path components also serve as URL segments and SVG identifiers."""
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", value):
        raise ValueError(f"Invalid study or camera ID: {value!r}")
    return value


def world_boxes(layout, assets):
    for index, (key, (x, y, z), yaw) in enumerate(layout):
        c, s = cos(radians(yaw)), sin(radians(yaw))
        for (u, v, t), (w, d, h), angle in assets[key]["boxes"]:
            if min(w, d, h) <= 0:
                raise ValueError(f"Non-positive box on {key}")
            yield index, x+u*c-v*s, y+u*s+v*c, z+t, w/2, d/2, h/2, yaw+angle


def survey(spec, placement):
    name = identifier(spec["name"])
    plan = dict(spec["plan"])
    w, h = plan["pixels"]
    ppm, grid = plan["ppm"], plan["grid"]
    vw, vh = spec["view_pixels"]
    if not (all(type(v) is int for v in (w, h, vw, vh))
            and 4 <= h <= w <= 8192 and 4 <= vh <= vw <= 8192
            and 0 < grid*ppm < w and min(grid, ppm) > 0):
        raise ValueError("Check landscape or square frame, scale and grid")
    edge = spec["edge"]
    cx, cy = plan["center"]
    if len(edge) < 3 or not all(abs(x-cx)*ppm < w/2 and abs(y-cy)*ppm < h/2 for x, y in edge):
        raise ValueError("Perimeter must fit inside the frame")
    xs, ys = zip(*edge)
    plan["extent"] = [max(xs)-min(xs), max(ys)-min(ys)]
    cameras = [cam for cam in placement["cameras"] if not cam[0].endswith("Plan")]
    keys = [identifier(cam[0]).lower() for cam in cameras]
    if not keys or len(set(keys)) != len(keys) or "overhead" in keys:
        raise ValueError("Expected distinct perspective camera IDs other than overhead")
    layout = placement["layout"]
    boxes = list(world_boxes(layout, placement["assets"]))
    counts = Counter(key for key, _, _ in layout)
    assets = {}
    for key, part in placement["assets"].items():
        assets[key] = dict(part, instances=counts[key])
        assets[key].setdefault("source", spec["source"] + "#SM_" + key)
        assets[key].setdefault("use", spec["use"])
    rays = []
    for label, a, b in spec["probes"]:
        if len(a) != 3 or len(b) != 3 or not isfinite(dist(a, b)) or dist(a, b) == 0:
            raise ValueError(f"Invalid segment: {label}")
        hit = first_box(boxes, a, b)
        box = None
        if hit:
            t, index = hit
            box = dict(asset=layout[index][0], placement=index, distance=dist(a, b)*t)
        rays.append(dict(label=label, start=a, end=b, length=dist(a, b), box=box))
    if not rays:
        raise ValueError("Supply at least one sightline")
    return dict(name=name, plan=plan, edge=edge, starts=placement["starts"], cameras=cameras,
                layout=layout, boxes=boxes, rays=rays, assets=assets, materials=placement["materials"],
                notes=spec["notes"], view_pixels=spec["view_pixels"], source=spec["source"])
