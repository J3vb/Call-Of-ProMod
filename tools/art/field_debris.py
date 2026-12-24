"""Author the dust and chip materials of bullet hits in UE 5.9. See docs/impacts.md."""

ROOT = "/Game/ProMod/Weapons/Field/Debris"

# A soft round puff with a ragged edge. Seed gives every puff its own shape.
PUFF = """
float2 P = UV * 2.f - 1.f;
float Sum = 0.f;
float Weight = .55f;
float2 Q = P * 1.7f + Seed;
for (int O = 0; O < 3; ++O)
{
	float2 Cell = floor(Q);
	float2 F = Q - Cell;
	F = F * F * (3.f - 2.f * F);
	float4 Corner = frac(sin(dot(Cell, float2(12.9898f, 78.233f)) + float4(0.f, 12.9898f, 78.233f, 91.2228f)) * 43758.5453f);
	float2 Row = lerp(Corner.xz, Corner.yw, F.x);
	Sum += Weight * lerp(Row.x, Row.y, F.y);
	Q = Q * 2.1f + 13.7f;
	Weight *= .5f;
}
float Edge = saturate(1.f - length(P));
return saturate(Edge * 1.7f - (1.f - Sum) * .8f) * smoothstep(0.f, .25f, Edge);
"""


# Pulls every corner of the cube towards the middle by its own amount, so each bit is a different splinter.
SHARD = """
float Keep = frac(sin(dot(sign(Local), float3(12.9898f, 78.233f, 37.719f)) + Seed * 7.13f) * 43758.5453f);
return (Keep - 1.f) * .65f;
"""

# The corners moved, so the normals of the cube no longer fit. Take the slope of the drawn surface.
# Point is relative to the camera. The normal has to face it.
FACET = """
float3 N = normalize(cross(ddx(Point), ddy(Point)));
return dot(N, Point) > 0.f ? -N : N;
"""


def author():
    import unreal as ue

    tools = ue.AssetToolsHelpers.get_asset_tools()
    graph = ue.MaterialEditingLibrary
    editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    prop = ue.MaterialProperty
    if editor.list_assets(ROOT, True, False):
        raise RuntimeError("Only generate into an empty debris folder")

    def create(name):
        mat = tools.create_asset(name, ROOT, ue.Material, ue.MaterialFactoryNew())
        mat.set_editor_property("used_with_instanced_static_meshes", True)

        def node(kind, x, y, **settings):
            result = graph.create_material_expression(mat, getattr(ue, "MaterialExpression" + kind), x, y)
            for key, value in settings.items():
                result.set_editor_property(key, value)
            return result

        def wire(src, dst, pin="", out=""):
            if not graph.connect_material_expressions(src, out, dst, pin):
                raise RuntimeError(f"Cannot connect {src} {out} to {dst} {pin}")

        def data(index, y, default):
            # Instance data exists in the vertex shader. Pass it on to the pixels.
            value = node("PerInstanceCustomData", -1100, y, data_index=index, const_default_value=default)
            result = node("VertexInterpolator", -880, y)
            wire(value, result)
            return result

        def output(src, target):
            if not graph.connect_material_property(src, "", target):
                raise RuntimeError(f"Unable to wire {name}")

        rg = node("AppendVector", -640, -300)
        wire(data(0, -400, .4), rg, "A")
        wire(data(1, -300, .4), rg, "B")
        color = node("AppendVector", -440, -260)
        wire(rg, color, "A")
        wire(data(2, -200, .4), color, "B")
        output(color, prop.MP_BASE_COLOR)
        output(node("Constant", -440, -80, r=1.), prop.MP_ROUGHNESS)
        output(node("Constant", -440, -20, r=0.), prop.MP_SPECULAR)
        return mat, node, wire, data, output

    def custom(node, wire, x, y, code, kind, **inputs):
        pins = []
        for name in inputs:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name", name)
            pins.append(pin)
        result = node("Custom", x, y, code=code, inputs=pins, output_type=getattr(ue.CustomMaterialOutputType, kind))
        for name, src in inputs.items():
            wire(src, result, name)
        return result

    chip, node, wire, data, output = create("M_FieldChip")
    chip.set_editor_property("tangent_space_normal", False)
    space = ue.MaterialPositionTransformSource
    middle = node("TransformPosition", -900, 460, transform_source_type=space.TRANSFORMPOSSOURCE_INSTANCE,
                  transform_type=space.TRANSFORMPOSSOURCE_WORLD)
    wire(node("Constant3Vector", -1150, 460, constant=ue.LinearColor(0, 0, 0, 0)), middle)
    arm = node("Subtract", -640, 400)
    wire(node("WorldPosition", -900, 340), arm, "A")
    wire(middle, arm, "B")
    pull = custom(node, wire, -640, 560, SHARD, "CMOT_FLOAT1", Local=node("PreSkinnedPosition", -900, 600),
                  Seed=node("PerInstanceCustomData", -900, 700, data_index=4, const_default_value=1.))
    shift = node("Multiply", -400, 460)
    wire(arm, shift, "A")
    wire(pull, shift, "B")
    output(shift, prop.MP_WORLD_POSITION_OFFSET)
    near = node("WorldPosition", -900, 200,
                world_position_shader_offset=ue.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE)
    output(custom(node, wire, -640, 200, FACET, "CMOT_FLOAT3", Point=near), prop.MP_NORMAL)
    graph.recompile_material(chip)

    dust, node, wire, data, output = create("M_FieldDust")
    dust.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    # Lit like the wall behind it: as dark as the room, but always paler than the wall.
    # The volumetric modes spread the light in every direction and make the dust as grey as the wall.
    dust.set_editor_property("translucency_lighting_mode",
                             ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    dust.set_editor_property("tangent_space_normal", False)
    side = node("AppendVector", -640, 560)
    wire(data(5, 540, 0.), side, "A")
    wire(data(6, 640, 0.), side, "B")
    normal = node("AppendVector", -440, 580)
    wire(side, normal, "A")
    wire(data(7, 740, 1.), normal, "B")
    output(normal, prop.MP_NORMAL)
    puff = custom(node, wire, -640, 200, PUFF, "CMOT_FLOAT1", UV=node("TextureCoordinate", -880, 140),
                  Seed=data(4, 260, 0.))
    alpha = node("Multiply", -400, 200)
    wire(puff, alpha, "A")
    wire(data(3, 400, 0.), alpha, "B")
    # Without this the flat puff shows a hard line where it meets the wall.
    soft = node("Multiply", -200, 200)
    wire(alpha, soft, "A")
    wire(node("DepthFade", -400, 380, opacity_default=1., fade_distance_default=6.), soft, "B")
    output(soft, prop.MP_OPACITY)
    graph.recompile_material(dust)

    if not editor.save_loaded_assets([chip, dust], False):
        raise RuntimeError("Unable to save the debris packages")
    ue.log(f"DEBRIS READY {ROOT}")


if __name__ == "__main__":
    author()
