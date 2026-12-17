"""Author opaque Lockyard materials inside Unreal Editor. All dimensions in cm."""

# Course pitch, half joint width and linear joint colour. The same bond continues
# across adjacent meshes irrespective of their non-uniform actor scales.
_BRICK = (22, 7, 0.45, (0.25, 0.22, 0.18))
_COURSES = {
    "brick": _BRICK,
    "brick_dark": _BRICK,
    "brick_pale": _BRICK,
    "cobble": (19, 13, 0.65, (0.048, 0.043, 0.038)),
    "slate": (26, 18, 0.45, (0.025, 0.030, 0.034)),
    "tile": (20, 28, 0.55, (0.056, 0.030, 0.025)),
}
_ROUGHNESS = {
    "glass": 0.18, "water": 0.15, "iron": 0.52, "zinc": 0.43,
    "copper": 0.42, "cobble": 0.55, "teal": 0.50, "oak": 0.62,
}

# Fade detail at grazing angles and in the distance. Derivatives are taken
# before offsetting alternate courses so the filter stays stable at joints.
# Non-raster passes such as ray hits cannot rely on pixel quad derivatives.
_PROJECT = """
float3 n = abs(Facing);
float2 uv = n.z > max(n.x, n.y) ? PosCm.xy :
    float2(n.x > n.y ? PosCm.y : PosCm.x, PosCm.z);
#if PIXELSHADER
float2 footprint = fwidth(uv);
#else
float2 footprint = float2(0.5, 0.5);
#endif
"""
_MASONRY = _PROJECT + """
float2 grid = uv / pitch;
grid.x += frac(floor(grid.y) * 0.5);
float2 seed = frac(floor(grid) * float2(0.1437, 0.3873));
float grain = frac((seed.x + 3.17) * (seed.y + 2.68) * 13.41);
float2 edge = (0.5 - abs(frac(grid) - 0.5)) * pitch;
float2 aa = max(footprint * 0.55, 0.09);
float2 mask = smoothstep(joint - aa, joint + aa, edge);
float3 face = Tint * (0.86 + 0.28 * grain);
float3 color = lerp(mortar, face, mask.x * mask.y);
float2 lod = footprint / pitch;
return lerp(color, Tint, smoothstep(0.20, 0.65, max(lod.x, lod.y)));
"""
_GRAIN = _PROJECT + """
float wave = sin(uv.x * 2.4 + sin(uv.y * 0.13) + 2.0 * sin(uv.x * 0.6));
return Tint * (1.0 + wave * 0.11 * (1.0 - smoothstep(0.2, 1.5, footprint.x)));
"""

# Tangent-space normal on the canal's upper face. Reflections use the project's
# active reflection method. No translucent pass, refraction or geometry offset.
_RIPPLES = """
float2 phase = float2(dot(PosCm.xy, float2(0.027, 0.11)) + Seconds * 0.7,
                      dot(PosCm.xy, float2(0.057, -0.22)) - Seconds * 1.1);
float2 ripple = sin(phase);
#if PIXELSHADER
ripple *= 1.0 - smoothstep(0.6, 2.5, fwidth(phase));
#endif
return normalize(float3(0.018 * ripple.x, 0.036 * ripple.y, 1.0));
"""


def _linear(rgb):
    def channel(byte):
        x = byte / 255
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return tuple(channel(value) for value in bytes.fromhex(rgb.removeprefix("#")))


def _pattern(key):
    if key in ("oak", "timber"):
        return _GRAIN
    width, height, joint, mortar = _COURSES[key]
    return (f"float2 pitch = float2({width}, {height});\n"
            f"float joint = {joint};\nfloat3 mortar = float3{mortar};\n" + _MASONRY)


def _graph(material, key, rgb, detailed):
    import unreal as ue

    editor = ue.MaterialEditingLibrary
    prop = ue.MaterialProperty

    def node(cls, x, y, **properties):
        expression = editor.create_material_expression(material, cls, x, y)
        if not expression:
            raise RuntimeError(f"Failed to create {cls} in {key}")
        for field, value in properties.items():
            expression.set_editor_property(field, value)
        return expression

    def connect(expression, output):
        if not editor.connect_material_property(expression, "", output):
            raise RuntimeError(f"Cannot wire {key} to {output}")

    def custom(code, **sources):
        inputs = []
        for name in sources:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name", name)
            inputs.append(pin)
        result = node(ue.MaterialExpressionCustom, -460, -260, inputs=inputs, code=code,
                      output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3)
        for name, source in sources.items():
            if not editor.connect_material_expressions(source, "", result, name):
                raise RuntimeError(f"Cannot wire {name} in {key}")
        return result

    color = node(ue.MaterialExpressionConstant3Vector, -880, -480,
                 constant=ue.LinearColor(*_linear(rgb), 1.0))
    if detailed and (key in _COURSES or key in ("oak", "timber")):
        color = custom(_pattern(key), Tint=color,
                       PosCm=node(ue.MaterialExpressionWorldPosition, -880, -240),
                       Facing=node(ue.MaterialExpressionPixelNormalWS, -880, -60))
    if detailed and key == "water":
        connect(custom(_RIPPLES, PosCm=node(ue.MaterialExpressionWorldPosition, -880, -240),
                       Seconds=node(ue.MaterialExpressionTime, -880, -60)), prop.MP_NORMAL)
    connect(color, prop.MP_BASE_COLOR)
    connect(node(ue.MaterialExpressionConstant, -400, 140,
                 r=_ROUGHNESS.get(key, 0.78)), prop.MP_ROUGHNESS)
    if key in ("iron", "zinc", "copper"):
        connect(node(ue.MaterialExpressionConstant, -400, 0, r=0.85), prop.MP_METALLIC)
    if key == "lamp":
        connect(color, prop.MP_EMISSIVE_COLOR)
    editor.recompile_material(material)


def create_materials(folder, palette, detailed):
    """Create and save one shared material per palette entry in a fresh folder."""
    import unreal as ue

    assets = ue.AssetToolsHelpers.get_asset_tools()
    materials = {}
    for key, rgb in palette.items():
        name = f"M_Lockyard_{key}"
        material = assets.create_asset(name, folder, ue.Material, ue.MaterialFactoryNew())
        if not material:
            raise RuntimeError(f"Failed to create {folder}/{name}")
        _graph(material, key, rgb, detailed)
        if not ue.EditorAssetLibrary.save_loaded_asset(material, only_if_is_dirty=False):
            raise RuntimeError(f"Failed to save {folder}/{name}")
        materials[key] = material
    return materials
