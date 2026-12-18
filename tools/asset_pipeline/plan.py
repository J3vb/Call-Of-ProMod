"""Version 1 source checks. This module has no Unreal dependencies."""

import hashlib
import json
from graphlib import CycleError, TopologicalSorter
from pathlib import Path, PurePosixPath
import re
import stat

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "CallOfProMod/CallOfProMod.uproject"
CATEGORIES = {"Characters", "Weapons", "Materials", "Environments", "Props"}
FORMATS = {"texture": {".png"}, "static_mesh": {".glb", ".fbx"}, "skeletal_mesh": {".glb", ".fbx"}}
PROVENANCE = {"author", "origin", "license", "redistribution", "attribution", "modifications"}
FIELDS = {"source", "type", "target", "scale", "references", "provenance"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def digest(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def safe_name(name):
    return (re.fullmatch(r"[A-Za-z0-9_]{1,100}", name) and
            not re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]", name, re.I))


def check_target(target):
    require(isinstance(target, str) and target.startswith("/Game/ProMod/")
            and all(safe_name(part) for part in target.split("/")[3:]),
            f"unsafe /Game/ProMod package {target!r}")


def checked_path(root, relative):
    """Reject symlinks, Windows junctions and case aliases, including dangling links."""
    path = root
    for part in relative.split("/"):
        if path.is_dir():
            for child in path.iterdir():
                if child.name.casefold() == part.casefold():
                    require(child.name == part, f"case mismatch for {part!r}")
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        require(not stat.S_ISLNK(info.st_mode)
                and not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),
                f"unsafe link in {relative!r}")
    return path


def source_hash(root, source, kind):
    require(isinstance(source, str), "expected a source path")
    parts = source.split("/")
    stem, dot, extension = parts[-1].rpartition(".")
    require(len(parts) >= 3 and parts[0] == "ArtSource" and parts[1] in CATEGORIES
            and all(safe_name(p) for p in [*parts[2:-1], stem])
            and dot and re.fullmatch("[a-z0-9]+", extension), f"unsafe source {source!r}")
    require(isinstance(kind, str) and "." + extension in FORMATS.get(kind, set()),
            f"unsupported type or extension for {source!r}")
    path = checked_path(root, source)
    require(path.is_file(), f"missing source {source!r}")
    with path.open("rb") as stream:
        header = stream.read(256)
        require(not header.startswith(b"version https://git-lfs.github.com/spec/"),
                f"missing Git LFS data for {source!r}")
        require(header, f"empty source {source!r}")
        if extension == "png":
            require(header.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") and len(header) >= 33,
                    f"invalid PNG header for {source!r}")
        elif extension == "glb":
            require(header.startswith(b"glTF\x02\x00\x00\x00"), f"invalid GLB header for {source!r}")
        else:
            require(header.startswith(b"Kaydara FBX Binary") or b"FBXHeaderExtension:" in header
                    or header.lstrip().startswith(b"; FBX"), f"invalid FBX header for {source!r}")
        checksum = hashlib.sha256(header)
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
        return checksum.hexdigest()


def validate(item, root):
    require(isinstance(item, dict) and item.keys() == FIELDS, f"expected fields {sorted(FIELDS)}")
    check_target(item["target"])
    refs = item["references"]
    require(isinstance(refs, list), "references must be an array")
    for ref in refs:
        check_target(ref)
    require(len(set(refs)) == len(refs), "duplicate reference")
    provenance = item["provenance"]
    require(isinstance(provenance, dict) and provenance.keys() == PROVENANCE
            and all(isinstance(s, str) and s.strip() for s in provenance.values()),
            f"expected nonempty provenance fields {sorted(PROVENANCE)}")
    require(provenance["redistribution"] == "permitted", "redistribution must be permitted")
    scale = item["scale"]
    require(type(scale) in (float, int) and 0 < scale <= 10000, "scale must be in (0, 10000]")
    texture = item["type"] == "texture"
    require(not texture or scale == 1, "texture scale must be 1")
    sha = source_hash(root, item["source"], item["type"])
    # Interchange may ignore destination_name. Only import a texture under its original name.
    name = Path(item["source"]).stem
    single_tile = not re.search(r"_1[0-9]{3}$", name)
    supported = texture and single_tile and name == item["target"].split("/")[-1]
    action = "create-or-verify" if supported else "review-only"
    return dict(item, sha256=sha, action=action)


def plan(manifest, root=ROOT):
    data = json.loads(manifest.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
    require(isinstance(data, dict) and data.keys() == {"version", "assets"}
            and type(data["version"]) is int and data["version"] == 1, "expected manifest version 1")
    require(isinstance(data["assets"], list) and data["assets"], "expected a nonempty assets array")
    assets, errors = {}, []
    folders = {}
    seen = {key: set() for key in ("source", "target", "sha256")}
    for index, item in enumerate(data["assets"]):
        try:
            entry = validate(item, root)
            for key, values in seen.items():
                value = entry[key].casefold()
                require(value not in values, f"duplicate {key} {entry[key]!r}")
                values.add(value)
            # The first import may create a folder absent during preflight.
            for parent in PurePosixPath(entry["target"]).parents:
                previous = folders.setdefault(str(parent).casefold(), parent)
                require(previous == parent, f"target folder case mismatch: {parent} vs {previous}")
            assets[entry["target"]] = entry
        except (ValueError, OSError) as exc:
            errors.append(f"assets[{index}]: {exc}")
    for target, entry in assets.items():
        for ref in entry["references"]:
            if ref not in assets:
                errors.append(f"{target}: missing reference {ref}")
    require(not errors, "\n".join(errors))
    graph = {name: sorted(assets[name]["references"]) for name in sorted(assets)}
    try:
        ordered = list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError(f"reference cycle: {exc.args[1]}") from exc
    result = {"version": 1, "assets": [assets[name] for name in ordered]}
    return dict(result, plan_sha256=digest(result))


def approved_plan(manifest, approval, root=ROOT):
    result = plan(manifest, root)
    require(result["plan_sha256"] == approval, "plan changed or incorrect approval hash")
    for item in result["assets"]:
        require(item["action"] == "create-or-verify", f"review-only asset: {item['target']}")
    return result
