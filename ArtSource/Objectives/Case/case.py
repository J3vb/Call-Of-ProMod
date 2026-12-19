"""Blender background authoring for the KITE case. All coordinates in game cm."""

from collections import defaultdict
from math import cos, sin, pi
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import glove

OUT = HERE.parents[2] / "CallOfProMod/Saved/ObjectiveCase/Export"
parts = defaultdict(list)
pivots = {"Lid": (12, 0, 6.4), "Index": (-7.5, 0, 3.8), "Tip": (-3.5, 0, 2.4)}
ink, rubber, steel, mist = "#0e1920", "#243038", "#657983", "#b3c5bf"
paint, edge, sun, fire = "#354c57", "#465e69", "#ffae42", "#df5025"


def emit(part, vertices, faces, color, smooth=False):
    parts[part].append((vertices, faces, color, smooth))


def block(x, y, z, length, width, height, color, r=.1, angle=0, bevel=.05, n=3):
    """Extruded rounded rectangle with chamfered perimeter. Rotate about local Z."""
    verts, faces = [], []
    if length != width:
        r = min(r, min(length,width)*.46)
    r = min(length/2, width/2, r)
    b = min(bevel, r*.8, height*.42)
    a = angle*pi/180
    layers = [(b, -height/2), (0, b-height/2), (0, height/2-b), (b, height/2)]
    if not b:
        layers = [(0, -height/2), (0, height/2)]
    circle = 2*r == length == width
    count = 4*(n if circle else n+1)
    for inset, h in layers:
        for j, (sx, sy) in enumerate(((1,1), (-1,1), (-1,-1), (1,-1))):
            for i in range(count//4):
                t = (j+i/n)*pi/2
                u = sx*(length/2-r) + (r-inset)*cos(t)
                v = sy*(width/2-r) + (r-inset)*sin(t)
                verts.append((x+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a), z+h))
        start = len(verts)-count
        if start:
            for i in range(count):
                p, q = start+i, start+(i+1)%count
                faces.append((p-count, q-count, q, p))
    faces.extend([tuple(reversed(range(count))), tuple(range(start, start+count))])
    emit(part, verts, faces, color)


def disc(x, y, z, d, h, color, n=10):
    block(x,y,z,d,d,h,color,d/2,n=n)


def badge(x, y, z, s, color):
    # Folded kite mark. Leave a slit between the two wings.
    for sign in (-1,1):
        wing = [(x+u*s, y+v*sign*s, z) for u, v in
                ((1,.06), (-.4,1.12), (-.04,.28), (-1,.06))]
        emit(part, wing, [(0,1,2,3) if sign > 0 else (3,2,1,0)], color)


part = "Base"
block(0,0,2.38,23.5,39.6,4.52,paint,1.85,bevel=.57,n=6)
block(0,0,4.34,24,40,1.22,rubber,1.7,bevel=.22)
block(0,0,4.98,23.5,39.55,.18,sun,1.65)
block(0,0,5.25,24,40,.44,ink,1.7)
block(0,0,5.42,22.7,38.8,.26,steel,1.45)
block(0,0,5.55,22,38,.22,paint,1.22)
for sign in (-1,1):
    for side in (-1,1):
        block(9.46*sign,17.1*side,2.22,5.52,6.42,4.44,rubber,1.53,bevel=.34)
        for i in (-1,0,1):
            block(9.5*sign+i*1.14,20.18*side,2.68,.67,.67,3.54,edge,.24)
    for y in (-14,-8,8,14):
        block(11.9*sign,y,2.77,.93,2.27,3.6,edge,.39,bevel=.14)
    block(-12.2,12.1*sign,3.96,1.17,4.54,4.21,rubber,.37)
    block(-12.7,12.1*sign,4.56,.54,3.53,2.69,fire,.2)
    block(-12.98,12.1*sign,4.85,.13,2.1,.48,sun)
    block(-13.66,6.58*sign,2.53,5.28,1.44,1.92,steel,.6,bevel=.35)
    block(11.96,12*sign,6.12,1.83,6.33,1.74,ink,.68,bevel=.54)
block(-15.89,0,2.53,2.38,14.7,2.16,rubber,.97,bevel=.61)
for i in range(-5,6):
    block(-15.89,i*.96,3.58,1.18,.34,.15,edge)
block(-11.98,0,3.27,.53,7.44,1.25,ink)
for i in range(-1,2):
    block(-12.26,i*1.89,3.27,.22,1.4,.61,"Signal")

# The left-hand dial frames an abstract illuminated token.
block(0,-8.7,5.68,19.5,18.3,.22,rubber,1.29)
for d, z, color in [(15.91,5.81,ink),(15.2,5.92,edge),(12.48,6.03,ink),
                    (11.4,6.14,steel),(10.9,6.25,paint),(9.5,6.36,"Signal"),(9,6.47,ink)]:
    disc(.77,-8.7,z,d,.16,color,16)
for i in range(40):
    a = 2*pi*i/40
    block(.77+6.9*cos(a),-8.7+6.9*sin(a),6.02,.92 if i%5==0 else .44,.21,.08,
          sun if i < 10 else mist,.06,9*i,0,1)
badge(.77,-8.7,6.57,2.77,"Signal")
for i in range(11):
    block(-8.14,-8.7+(i-5)*1.21,5.81,1.56,.58,.14,ink,.25,17)
block(-.02,9.32,5.72,19.52,16.9,.26,ink,1.15)
block(-.02,9.32,5.89,18.73,16.11,.22,edge,1)
for x in (-7.82,7.82):
    for i in range(3):
        block(x,4.25+i*5,6.02,.97,3.96,.14,ink)
        block(x,4.25+i*5,6.12,.41,3.47,.12,"Signal")
for x in (-9.8,9.8):
    for y in (-17.72,-.16,17.72):
        disc(x,y,5.84,.85,.37,steel,2)
        block(x,y,6.04,.53,.15,.05,ink,.04,35,0,1)

part = "Key"
block(0,0,.17,4.32,4.72,.38,rubber,.4)
block(0,0,.37,4.1,4.5,.18,"Signal",.36)
block(0,0,.66,3.98,4.38,.58,paint,.4,bevel=.19)
for k in (-1,1):
    block(.07,.53*k,.97,1.64,.35,.08,mist,.13,46*k)
block(-1.22,0,.97,.17,1.66,.08,"Signal",.07)

part = "Lid"
block(0,0,9.58,23.9,39.9,3.04,paint,1.89,bevel=.47,n=6)
block(0,0,8.05,24,40,.79,rubber,1.77)
block(0,0,7.5,23.26,39.22,.39,steel,1.37)
block(0,0,7.31,22.91,38.9,.22,rubber,1.31)
for s in (-1,1):
    block(11.45*s,0,6.45,.95,37.28,1.96,ink,.42)
    block(0,19.36*s,6.45,22.5,.97,1.96,ink,.42)
block(0,0,7.12,14.54,32.33,.32,edge,.75)
block(0,0,6.94,13.43,31.72,.22,ink,.58)
emit(part,[(-5.625,-15,6.81),(-5.625,15,6.81),(5.625,15,6.81),(5.625,-15,6.81)],[(0,1,2,3)],"Display")
for s in (-1,1):
    for y in (-17.6,17.6):
        block(9.58*s,y,10.06,5.6,5.32,2.55,rubber,1.26,bevel=.32)
        block(9.55*s,y,11.31,3.86,3.93,.36,edge,.63)
        disc(9.55*s,y,11.53,1.36,.19,rubber,2)
        disc(9.1*s,y,7.21,1,.29,steel,2)
        block(9.1*s,y,7.04,.61,.16,.08,ink,.04,-33)
    block(0,17.65*s,7.18,13.45,1.33,.35,ink,.3)
    for i in (-1,0,1):
        block(i*3.1,17.65*s,6.96,2.43,.68,.19,"Signal",.2)
    for i in range(13):
        block(8.81*s,(i-6)*2.22,7.14,1.52,1.16,.19,ink,.28,17)
    for y in (8,10.6,13.2):
        block(0,y*s,11.18,20.55,1.75,.91,edge,.57,bevel=.26)
    block(-11.94,12.1*s,7.87,1.66,4.51,2.93,ink,.48)
    block(-12.68,12.1*s,7.55,.61,3.48,1.92,fire,.19)
    block(11.88,12*s,7.52,1.7,4.53,2.42,steel,.47)
block(0,0,11.16,18.02,12.83,.48,ink,1.72)
block(0,0,11.43,16.21,10.92,.17,fire,1.16)
badge(1.69,0,11.53,3.9,mist)
for i in range(3):
    block(-5.05,(i-1)*2.24,11.55,1.28,1.34,.09,sun,.18,21)

glove.build(emit)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = .01
OUT.mkdir(exist_ok=True, parents=True)
for name, batches in parts.items():
    vertices, faces, colors, smooth, slots, ids = [], [], [], [], [], []
    dx,dy,dz = pivots.get(name, (0,0,0))
    for points, polygons, color, rounded in batches:
        slot = "Paint" if color.startswith("#") else color
        if slot not in slots:
            slots.append(slot)
        offset = len(vertices)
        # Legacy FBX import mirrors X. Reverse winding with the pre-reflection.
        vertices.extend((dx-x,y-dy,z-dz) for x,y,z in points)
        for polygon in polygons:
            faces.append(tuple(offset+i for i in reversed(polygon)))
            colors.append(color if slot == "Paint" else "#ffffff")
            smooth.append(rounded)
            ids.append(slots.index(slot))
    mesh = bpy.data.meshes.new("SM_Case"+name)
    mesh.from_pydata(vertices,[],faces)
    for slot in slots:
        mesh.materials.append(bpy.data.materials.get(slot) or bpy.data.materials.new(slot))
    uv = mesh.uv_layers.new()
    tint = mesh.color_attributes.new(name="Finish", type="FLOAT_COLOR", domain="CORNER")
    for p in mesh.polygons:
        p.material_index = ids[p.index]
        p.use_smooth = smooth[p.index]
        rgb = bytes.fromhex(colors[p.index][1:])
        for j in p.loop_indices:
            tint.data[j].color_srgb = (*[v/255 for v in rgb], 1)
            x,y,z = mesh.vertices[mesh.loops[j].vertex_index].co
            if slots[p.material_index] == "Display":
                uv.data[j].uv = (y/30+.5, (x-dx)/11.25+.5)
            else:
                u,v = sorted(range(3),key=lambda a:abs(p.normal[a]))[:2]
                uv.data[j].uv = (mesh.vertices[mesh.loops[j].vertex_index].co[u]/32,
                                 mesh.vertices[mesh.loops[j].vertex_index].co[v]/32)
    assert not mesh.validate(verbose=True)
    obj = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    print(name,len(mesh.loop_triangles),"triangles")
    bpy.ops.export_scene.fbx(filepath=str(OUT/(mesh.name+".fbx")), use_selection=True,
                             axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE",
                             colors_type="SRGB", bake_anim=False, path_mode="STRIP")
    obj.select_set(False)
