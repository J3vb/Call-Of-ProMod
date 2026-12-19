"""Layer local procedural surface detail onto the generated Crash materials in UE 5.9."""
import hashlib
import json
import os
from pathlib import Path
import re

import unreal as ue

ROOT = "/Game/ProMod/Maps/Crash"
PROJECT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
SOURCE = PROJECT/"Saved/TexturePass"
TAG = "CrashSurfaceDetailV1"
EDITOR = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
GRAPH = ue.MaterialEditingLibrary
P = ue.MaterialProperty
COMP = ue.TextureCompressionSettings
SAMPLE = ue.MaterialSamplerType


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def texture(path, suffix, digest, pending):
    dest = ROOT+"/Textures"
    package = dest+"/"+path.stem
    compression = COMP.TC_NORMALMAP if suffix=="N" else COMP.TC_MASKS
    if EDITOR.does_asset_exist(package):
        tex = EDITOR.load_asset(package)
        require(isinstance(tex,ue.Texture2D) and EDITOR.get_metadata_tag(tex,TAG)==digest,
                f"Unrecognized or changed detail texture {package}")
    else:
        task = ue.AssetImportTask()
        task.filename = str(path)
        task.destination_path = dest
        task.automated = True
        task.factory = ue.TextureFactory()
        task.save = task.replace_existing = False
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex, = task.get_objects()
        require(isinstance(tex,ue.Texture2D) and tex.get_name()==path.stem, f"Import failed {path.stem}")
        relative = os.path.relpath(path,PROJECT/"Content"/dest.removeprefix("/Game/"))
        tex.get_editor_property("asset_import_data").scripted_add_filename(Path(relative).as_posix(),0,"")
        tex.set_editor_property("compression_settings",compression)
        tex.set_editor_property("srgb",False)
        EDITOR.set_metadata_tag(tex,TAG,digest)
        pending.append(tex)
    require(tex.get_editor_property("compression_settings")==compression and not tex.get_editor_property("srgb"),
            f"Wrong encoding {package}")
    return tex


def layer(mat, key, factor, mask_texture, detail_texture):
    def node(kind, **settings):
        result = GRAPH.create_material_expression(mat,getattr(ue,"MaterialExpression"+kind))
        for name,value in settings.items():
            result.set_editor_property(name,value)
        return result

    def link(src, dst, pin="", out=""):
        require(GRAPH.connect_material_expressions(src,out,dst,pin),f"{key} wiring {pin} from {out}")

    def output(src, prop, out=""):
        require(GRAPH.connect_material_property(src,out,prop),f"{key} output {prop}")

    def source(prop):
        return GRAPH.get_material_property_input_node(mat,prop)

    base = source(P.MP_BASE_COLOR)
    normal = source(P.MP_NORMAL)
    rough = source(P.MP_ROUGHNESS)
    for expr,suffix in ((base,""),(normal,"_N")):
        expected = EDITOR.load_asset(ROOT+"/Textures/T_"+key+suffix)
        require(expected and isinstance(expr,ue.MaterialExpressionTextureSample) and
                expr.get_editor_property("texture")==expected,f"Unexpected texture {key}{suffix}")
    require(isinstance(rough,ue.MaterialExpressionConstant) and not source(P.MP_AMBIENT_OCCLUSION)
            and GRAPH.get_num_material_expressions(mat)==3,f"Not the generated graph M_{key}")

    uv = node("TextureCoordinate",u_tiling=factor,v_tiling=factor)
    mask = node("TextureSample",texture=mask_texture,sampler_type=SAMPLE.SAMPLERTYPE_MASKS)
    fine = node("TextureSample",texture=detail_texture,sampler_type=SAMPLE.SAMPLERTYPE_NORMAL)
    for sample in (mask,fine):
        link(uv,sample,"UVs")
    contrast = node("Multiply",const_b=2.)
    link(mask,contrast,"A","G")
    paint = node("Multiply")
    link(base,paint,"A","RGB")
    link(contrast,paint,"B")
    output(paint,P.MP_BASE_COLOR)
    finish = node("Multiply")
    link(rough,finish,"A")
    link(mask,finish,"B","R")
    output(finish,P.MP_ROUGHNESS)
    output(mask,P.MP_AMBIENT_OCCLUSION,"B")

    # Whiteout blending in the shared UV0 tangent frame. A flat mip leaves
    # the original normal intact. Adding two raw RGB normals would flatten it.
    xy = node("Add")
    z = node("Multiply")
    for sample,pin in ((normal,"A"),(fine,"B")):
        pair = node("ComponentMask",r=True,g=True,b=False,a=False)
        link(sample,pair,out="RGB")
        link(pair,xy,pin)
        link(sample,z,pin,"B")
    xyz = node("AppendVector")
    link(xy,xyz,"A")
    link(z,xyz,"B")
    unit = node("Normalize")
    link(xyz,unit)
    output(unit,P.MP_NORMAL)
    GRAPH.layout_material_expressions(mat)
    GRAPH.recompile_material(mat)


def apply():
    plan = json.loads((SOURCE/"detail.json").read_text(encoding="utf-8"))
    require(set(plan)=={"ground","plaster","brick","wood"},"Incomplete detail plan")
    ue.SystemLibrary.execute_console_command(None,"Interchange.FeatureFlags.Import.Enable 0")
    pending = []
    seen = set()
    for kind,group in plan.items():
        maps = {}
        for suffix in ("M","N"):
            path = SOURCE/f"T_Detail_{kind}_{suffix}.png"
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            require(digest==group["hashes"][suffix],f"Changed input {path.name}")
            maps[suffix] = texture(path,suffix,digest,pending)
        for key,factor in group["materials"].items():
            require(re.fullmatch("[a-z_]+",key) and key not in seen and 0<factor<=80,"Unsafe material entry")
            seen.add(key)
            mat = EDITOR.load_asset(ROOT+"/Surfaces/M_"+key)
            require(isinstance(mat,ue.Material),f"Missing material {key}")
            stamp = f"{kind}:{factor:.6f}"
            if EDITOR.get_metadata_tag(mat,TAG)!=stamp:
                layer(mat,key,factor,maps["M"],maps["N"])
                EDITOR.set_metadata_tag(mat,TAG,stamp)
                pending.append(mat)
            for prop,cls in ((P.MP_NORMAL,ue.MaterialExpressionNormalize),
                             (P.MP_ROUGHNESS,ue.MaterialExpressionMultiply),
                             (P.MP_BASE_COLOR,ue.MaterialExpressionMultiply),
                             (P.MP_AMBIENT_OCCLUSION,ue.MaterialExpressionTextureSample)):
                require(isinstance(GRAPH.get_material_property_input_node(mat,prop),cls),f"{key} missing {prop}")
    if pending:
        require(EDITOR.save_loaded_assets(pending,False),"Detail package save failed")
    ue.log(f"CRASH DETAIL READY materials={len(seen)} textures={2*len(plan)} saved={len(pending)}")


apply()
