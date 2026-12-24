"""Build, export and photograph the winter city set.

blender -b --factory-startup -P studio.py -- [render] [export] [only=Name,Name] [out=DIR] [samples=N] [width=N]
Works in Blender 5.3 or with the bpy package."""
import json
from math import atan, cos, radians, sin, tan
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa"), str(HERE.parent/"Crash")]
import bpy
from mathutils import Matrix, Vector

import catalogue
import geometry
import palette
import scene
import snow
import textures

scene.frost = textures
scene.ROUGH |= {"enamel": .52, "setts": .8}
PREFIX = "WinterCity_"
words = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
opt = dict(w.split("=", 1) for w in words if "=" in w)
OUT = Path(opt.get("out", HERE.parents[2]/"CallOfProMod/Saved/WinterCity"))
EXPORT = OUT/"Export"
EXPORT.mkdir(parents=True, exist_ok=True)
only = opt["only"].split(",") if "only" in opt else list(catalogue.MODELS)


class Kit(geometry.Kit):
    """A model can be split into pieces that share one origin. Rooms light better that way."""
    def model(self, name):
        self.name, self.memory = PREFIX+name, {}
        self.piece("")

    def piece(self, label):
        key = self.name+("_"+label if label else "")
        if key not in self.memory:
            self.asset(key)
            self.memory[key] = self.index
        self.current, self.index = self.parts[key], self.memory[key]

    def closed(self, faces):
        """Let the grain of a beam or board follow its long side."""
        mat = faces[0][0]
        kind = self.materials[mat][1]
        if len(faces) != 6 or kind not in ("wood", "planks") or len({m for m, _ in faces}) > 1:
            return super().closed(faces)
        a, b, c, d = (Vector(p) for p in faces[0][1])
        e = Vector(faces[1][1][0])
        axes = sorted(((b-a), (d-a), (e-a)), key=lambda v: v.length)
        long, mid, thin = (v.normalized() for v in axes[::-1])
        k = self.materials[mat][2]
        shift = sum(a)*7.31 % 1
        plain, self.face = self.face, None
        def grain(m, points):
            pts = [Vector(p) for p in points]
            n = (pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
            u = mid if abs(n.dot(thin)) > .7 else thin
            if abs(n.dot(long)) > .7:
                return plain(m, points)
            uv = [(p.dot(u)/k+shift, p.dot(long)/k+shift) for p in pts]
            plain(m, points, uv if kind == "wood" else [(t, s) for s, t in uv])
        self.face = grain
        try:
            super().closed(faces)
        finally:
            del self.face


def kit():
    g = Kit()
    palette.apply(g)
    g.group = "WinterCity"
    return g


def build(name):
    g = kit()
    g.model(name)
    catalogue.MODELS[name][0](g)
    for key in [k for k, p in g.parts.items() if not p["faces"]]:
        del g.parts[key]
    g.layout.clear()
    return g


def stage(sc, g, verts, camera):
    """Trodden snow in the street, the model, and a camera that frames it."""
    lo = [min(v[i] for v in verts) for i in range(3)]
    hi = [max(v[i] for v in verts) for i in range(3)]
    g.asset("Ground")
    g.mat("yard", "#c9ccce", "trodden", 9)
    n, r = 80, 200
    q = [-r+2*r*i/n for i in range(n+1)]
    z = lambda x, y: -.015+(.35*max(0, max(abs(x), abs(y))/40-1)*snow.rough(x*.1, y*.1, 3))
    for a, b in zip(q, q[1:]):
        for c, d in zip(q, q[1:]):
            g.face("yard", [(a, c, z(a, c)), (b, c, z(b, c)), (b, d, z(b, d)), (a, d, z(a, d))])
    yaw, pitch, lens, zoom = camera
    cam = bpy.data.cameras.new("View")
    cam.lens = lens
    cam.shift_y = -.028
    ob = bpy.data.objects.new("View", cam)
    sc.collection.objects.link(ob)
    mid = Vector([(a+b)/2 for a, b in zip(lo, hi)])
    back = Vector((sin(radians(yaw))*cos(radians(pitch)), -cos(radians(yaw))*cos(radians(pitch)), sin(radians(pitch))))
    ob.rotation_euler = (-back).to_track_quat("-Z", "Y").to_euler()
    m = ob.rotation_euler.to_matrix()
    wide = 18/lens
    tall = wide*sc.render.resolution_y/sc.render.resolution_x
    far = 0
    for p in verts:
        v = m.transposed() @ (Vector(p)-mid)
        far = max(far, abs(v.x)/wide+v.z, abs(v.y)/tall+v.z)
    ob.location = mid+back*far*1.08/zoom
    ob.location.z = max(ob.location.z, .35)
    sc.camera = ob


def photo(name):
    g = build(name)
    pieces = list(g.parts)
    verts = [v for p in g.parts.values() for v in p["verts"]]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.resolution_x = int(opt.get("width", 1600))
    sc.render.resolution_y = sc.render.resolution_x*9//16
    views = catalogue.MODELS[name][1:]
    stage(sc, g, verts, views[0])
    first = sc.camera
    g.layout[:] = [(p, (0, 0, 0), 0) for p in pieces]+[("Ground", (0, 0, 0), 0)]
    scene.assemble(sc, g, OUT/"tex")
    scene.light(sc)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = .55
    bpy.data.objects["Sun"].data.energy = 4.2
    sc.cycles.samples = int(opt.get("samples", 24))
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 93
    for i, view in enumerate(views):
        if i:
            g2 = kit()
            stage(sc, g2, verts, view)
        else:
            sc.camera = first
        sc.render.filepath = str(OUT/f"{PREFIX}{name}{'_'+str(i+1) if i else ''}.jpg")
        bpy.ops.render.render(write_still=True)
    size = [float(max(v[i] for v in verts)-min(v[i] for v in verts)) for i in range(3)]
    if "label" in words:
        for i in range(len(views)):
            caption(OUT/f"{PREFIX}{name}{'_'+str(i+1) if i else ''}.jpg",
                    f"{PREFIX}{name}   {size[0]:.1f} x {size[1]:.1f} m, {size[2]:.1f} m hoog".replace(".", ","))
    print("PHOTO", name, "size", [round(s, 2) for s in size], "pieces", len(pieces),
          "faces", sum(len(g.parts[p]["faces"]) for p in pieces),
          "boxes", sum(len(g.parts[p]["boxes"]) for p in pieces), flush=True)


def caption(path, text):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(im, "RGBA")
    k = im.width/1600
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", round(26*k))
    d.rectangle((0, im.height-round(52*k), im.width, im.height), fill=(24, 28, 32, 190))
    d.text((round(20*k), im.height-round(41*k)), text, font=font, fill=(238, 240, 242))
    im.save(path, quality=92)


def refresh():
    """Remake only the surfaces whose recipe changed."""
    folder = OUT/"tex"
    folder.mkdir(exist_ok=True)
    known = folder/"recipes.json"
    old = json.loads(known.read_text()) if known.exists() else {}
    new = {k: list(v) for k, v in kit().materials.items() if k in palette.MATERIALS}
    new["yard"] = ["#c9ccce", "trodden", 9]
    for key, spec in new.items():
        if old.get(key) != spec or not (folder/f"T_{key}.png").exists():
            textures.create(folder, key, tuple(spec))
    known.write_text(json.dumps(new))


def export():
    """One FBX per piece with its collision boxes, a manifest and a Blender library of the set."""
    import meshes as finish
    folder = OUT/"tex"
    built = {name: build(name) for name in only}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    used = sorted({s for g in built.values() for p in g.parts.values() for s in p["slots"]})
    recipes = kit().materials
    materials = {k: scene.surface(k, recipes[k], folder) for k in used}
    culled = finish.one_sided({(n, k): p for n, g in built.items() for k, p in g.parts.items()})
    manifest = dict(materials={}, models={}, assets={})
    for key, (_, props) in materials.items():
        manifest["materials"][key] = dict(bump=props["bump"], rough=props["rough"], two_sided=key not in culled)
        for suffix in ("", "_N"):
            source = folder/f"T_{key}{suffix}.png"
            if source.exists():
                (EXPORT/source.name).write_bytes(source.read_bytes())
    spot = [0, 0, 0]
    for name, g in built.items():
        manifest["models"][PREFIX+name] = list(g.parts)
        group = bpy.data.collections.new(PREFIX+name)
        sc.collection.children.link(group)
        xs = [v[0] for p in g.parts.values() for v in p["verts"]]
        ys = [v[1] for p in g.parts.values() for v in p["verts"]]
        wide, deep = max(xs)-min(xs), max(ys)-min(ys)
        if spot[0]+wide > 70:
            spot = [0, spot[1]-spot[2]-4, 0]
        home = (spot[0]-min(xs), spot[1]-max(ys), 0)
        spot = [spot[0]+wide+3, spot[1], max(spot[2], deep)]
        for key, part in g.parts.items():
            mesh = scene.mesh_of(key, part, materials)
            obj = bpy.data.objects.new("SM_"+key, mesh)
            group.objects.link(obj)
            hulls = []
            for i, (center, size, angle) in enumerate(part["boxes"]):
                corners = [(x, y, z) for z in (-.5, .5) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]
                box = bpy.data.meshes.new(f"UBX_SM_{key}_{i:02d}")
                box.from_pydata(corners, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
                turn = Matrix.Translation(center) @ Matrix.Rotation(radians(angle), 4, "Z") @ Matrix.Diagonal((*size, 1))
                box.transform(turn)
                hull = bpy.data.objects.new(box.name, box)
                sc.collection.objects.link(hull)
                hulls.append(hull)
            bpy.context.view_layer.update()
            bpy.ops.object.select_all(action="DESELECT")
            for ob in [obj, *hulls]:
                ob.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.export_scene.fbx(filepath=str(EXPORT/("SM_"+key+".fbx")), use_selection=True, axis_forward="-Y",
                                     axis_up="Z", global_scale=1, apply_unit_scale=True,
                                     apply_scale_options="FBX_SCALE_NONE", bake_anim=False, use_mesh_modifiers=False,
                                     mesh_smooth_type="FACE", object_types={"MESH"}, path_mode="STRIP")
            for hull in hulls:
                bpy.data.meshes.remove(hull.data)
            lo = [float(min(v[i] for v in part["verts"])) for i in range(3)]
            hi = [float(max(v[i] for v in part["verts"])) for i in range(3)]
            mesh.calc_loop_triangles()
            manifest["assets"][key] = dict(slots=part["slots"], boxes=len(part["boxes"]), lo=lo, hi=hi,
                                           tris=len(mesh.loop_triangles))
            obj.location = home
    (EXPORT/"set.json").write_text(json.dumps(manifest, indent=1))
    scene.light(sc)
    for image in bpy.data.images:
        if image.packed_file:
            image.filepath_raw = "/"*1023
            image.filepath_raw = "//Textures/"+image.name
            for entry in image.packed_files:
                entry.filepath = "/"*1023
                entry.filepath = "//Textures/"+image.name
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"WinterCity.blend"), compress=True, relative_remap=False)
    print("EXPORT models", len(built), "pieces", len(manifest["assets"]), "materials", len(used),
          "tris", sum(a["tris"] for a in manifest["assets"].values()), flush=True)


if "textures" in words:
    refresh()
    sys.exit()
if "export" in words:
    export()
for item in only:
    if "render" in words:
        photo(item)
