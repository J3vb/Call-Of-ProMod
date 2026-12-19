"""Validate one complete Blender export before starting the disposable editor."""

import json
from pathlib import Path
import re

if __package__ == "environment_import":  # tools/check.py discovers packages from tools/
    from asset_pipeline import plan as pipeline
else:
    from tools.asset_pipeline import plan as pipeline

ROOT, require, checked_path, digest = pipeline.ROOT, pipeline.require, pipeline.checked_path, pipeline.digest

SAVED = "CallOfProMod/Saved/EnvironmentImport"
EXPORT = "ArtSource/Environments/Shared/Export"
TARGET = "/Game/ProMod/Environments/Shared"
MAPS = ("base_color_file", "normal_file", "orm_file")
MATERIAL = {"name", "base_color", "roughness", "metallic", "provenance", *MAPS}
MESH = {"name", "file", "size_cm", "nominal_size_cm", "pivot", "collision", "collision_boxes",
        "materials", "provenance"}


def workspace(slot, root=ROOT):
    require(isinstance(slot, str) and pipeline.safe_name(slot) and len(slot) <= 24, "invalid workspace name")
    return checked_path(root, f"{SAVED}/{slot}")


def number(n, low, high):
    return type(n) in (float, int) and low <= n <= high


def vector(v, low, high):
    return isinstance(v, list) and len(v) == 3 and all(number(n, low, high) for n in v)


def close(a, b):
    return vector(a, -100001, 100001) and all(abs(x - y) <= 0.35 for x, y in zip(a, b, strict=True))


def check_measurements(specs, metrics):
    require(isinstance(metrics, dict) and metrics.keys() == {s["name"] for s in specs},
            "missing or unexpected mesh measurements")
    seen = set()
    for spec in specs:
        name = spec["name"]
        row = metrics[name]
        x, y, z = spec["size_cm"]
        require(isinstance(row, dict) and close(row.get("minimum"), [-x/2, -y/2, 0])
                and close(row.get("maximum"), [x/2, y/2, z]), f"{name}: wrong pivot, axis or scale")
        sha = row.get("geometry_sha256")
        require(isinstance(sha, str) and re.fullmatch("[a-f0-9]{64}", sha) and sha not in seen,
                f"{name}: duplicate or missing geometry")
        seen.add(sha)
        slots = row.get("slots")
        require(isinstance(slots, list) and all(isinstance(s, str) for s in slots)
                and sorted(slots) == sorted(spec["materials"])
                and type(row.get("triangles")) is int and row["triangles"] > 0
                and row.get("boxes") == len(spec["collision_boxes"])
                and isinstance(row.get("blocked_at_center_cm"), list)
                and all(h in (48, 104, 164) for h in row["blocked_at_center_cm"]),
                f"{name}: incomplete or incorrect measurements")


def records(items, fields, prefix, optional):
    require(isinstance(items, list) and items, f"missing {prefix} records")
    names = set()
    for item in items:
        require(isinstance(item, dict) and fields <= item.keys() <= fields | optional, f"expected {sorted(fields)}")
        name, rights = item["name"], item["provenance"]
        require(isinstance(name, str) and pipeline.safe_name(name) and name.startswith(prefix)
                and len(prefix) < len(name) <= 64, f"invalid name {name!r}")
        require(name.casefold() not in names, f"duplicate name {name}")
        names.add(name.casefold())
        require(isinstance(rights, dict) and rights.keys() == pipeline.PROVENANCE
                and all(isinstance(s, str) and s.strip() for s in rights.values())
                and rights["redistribution"] == "local-only"
                and re.match(r"Call Of ProMod\b", rights["author"], re.I)
                and re.match(r"(?:Team )?original\b", rights["origin"], re.I)
                and rights["license"].casefold() in {"internal project use only", "internal project testing only"},
                f"{name}: expected original team work with complete local-only provenance")
    return sorted(items, key=lambda x: x["name"])


def check_shape(mesh):
    name, size, boxes = mesh["name"], mesh["size_cm"], mesh["collision_boxes"]
    require(vector(size, 0.1, 100000) and mesh["pivot"] == "bottom_center", f"{name}: size or pivot")
    nominal = mesh["nominal_size_cm"]
    require(vector(nominal, 10, 100000) and all(v % 10 == 0 for v in nominal),
            f"{name}: nominal dimensions off grid")
    require(isinstance(boxes, list) and boxes and mesh["collision"] == ("box" if len(boxes) == 1 else "boxes"),
            f"{name}: collision type or count")
    for box in boxes:
        require(isinstance(box, dict) and box.keys() == {"center_cm", "size_cm"}
                and vector(box["center_cm"], -100000, 100000) and vector(box["size_cm"], 0.1, 100000),
                f"{name}: collision box")
        for mid, extent, center, width in zip((0, 0, size[2] / 2), size, box["center_cm"], box["size_cm"]):
            require(abs(center - mid) + width / 2 <= extent / 2 + 0.35, f"{name}: collision outside bounds")
    require(len({tuple(b["center_cm"] + b["size_cm"]) for b in boxes}) == len(boxes),
            f"{name}: duplicate collision box")


def plan(root=ROOT):
    manifest = checked_path(root, f"{EXPORT}/manifest.json")
    data = json.loads(manifest.read_text(encoding="utf-8-sig"), object_pairs_hook=pipeline.unique_keys)
    require(isinstance(data, dict) and data.keys() == {"version", "units", "grid_cm", "meshes", "materials"}
            and type(data["version"]) is int and data["version"] == 1
            and data["units"] == "cm" and data["grid_cm"] == 10, "expected v1, cm and 10 cm grid")
    materials = records(data["materials"], MATERIAL, "M_EK_", {"tile_cm"})
    meshes = records(data["meshes"], MESH, "SM_EK_", {"triangles", "category", "use"})
    textures, texture_names, seen, available, used = {}, {}, set(), set(), set()
    for mat in materials:
        name = mat["name"]
        require(vector(mat["base_color"], 0, 1) and number(mat["metallic"], 0, 1)
                and number(mat["roughness"], 0, 1), f"{name}: invalid PBR values")
        for channel in MAPS:
            file = mat[channel]
            require(isinstance(file, str) and re.fullmatch(r"T_[A-Za-z0-9_]{1,61}\.png", file)
                    and not re.search(r"_1\d{3}\.png$", file), f"{name}: invalid single PNG {file!r}")
            sha = pipeline.source_hash(root, f"{EXPORT}/{file}", "texture")
            entry = dict(name=Path(file).stem, file=file, channel=channel, sha256=sha)
            prior = textures.setdefault(entry["name"].casefold(), entry)
            require(prior == entry, f"conflicting texture {file}")
            require(texture_names.setdefault((channel, sha), file) == file,
                    f"duplicate texture {file}, reference the same PNG")
        # Texture maps contain final values. Identical sets must share one material.
        identity = tuple(textures[Path(mat[k]).stem.casefold()]["sha256"] for k in MAPS)
        require(identity not in seen, f"duplicate material {name}")
        seen.add(identity)
        available.add(name)
    for mesh in meshes:
        name, refs = mesh["name"], mesh["materials"]
        require(mesh["file"] == name + ".fbx", f"{name}: FBX name mismatch")
        require(isinstance(refs, list) and refs and all(isinstance(r, str) and r in available for r in refs)
                and len(refs) == len(set(refs)), f"{name}: unknown or duplicate material")
        used.update(refs)
        check_shape(mesh)
        sha = pipeline.source_hash(root, f"{EXPORT}/{name}.fbx", "static_mesh")
        require(sha not in seen, f"duplicate mesh {name}")
        seen.add(sha)
        mesh["sha256"] = sha
    require(available == used, f"unused materials {sorted(available - used)}")
    data.update(textures=list(textures.values()), materials=materials, meshes=meshes, target=TARGET)
    return dict(data, plan_sha256=digest(data))
