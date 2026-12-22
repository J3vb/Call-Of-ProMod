"""Author the material of the smoke grenade in UE 5.9. See docs/match/Combat.md#smoke."""

ROOT = "/Game/ProMod/Weapons/Field/Smoke"
NAME = "M_FieldSmoke"
PUFFS = 4

# The same integral as FieldSmoke::Depth, so the picture and the rule for names agree.
# Everything is in the space of the cube that carries the cloud. Scene and Near are distances
# along the view axis, to the scenery and to this side of the cube.
CLOUD = """
float3 Centers[4] = { P0, P1, P2, P3 };
float Radii[4] = { R0, R1, R2, R3 };
float3 Reach = (Pixel - Eye) * (Scene / max(Near, .001f));
float Far = max(length(Reach), .0001f);
float3 Dir = Reach / Far;
float Total = 0.f;
float First = Far;
for (int I = 0; I < 4; ++I)
{
	float3 Local = (Eye - Centers[I]) / Radii[I];
	float Along = dot(Local, Dir);
	float Inside = 1.f - dot(Local - Dir * Along, Local - Dir * Along);
	if (Inside <= 0.f) continue;
	float Half = sqrt(Inside);
	float Start = max(-Half, Along);
	float End = min(Half, Along + Far / Radii[I]);
	if (End <= Start) continue;
	Total += Inside * (End - Start) - (End * End * End - Start * Start * Start) / 3.f;
	First = min(First, (Start - Along) * Radii[I]);
}
float3 Skin = Eye + Dir * First;
float3 Swirl = Skin * .24f + float3(Age * .3f, Age * .2f, -Age * .45f);
float Curl = sin(Swirl.x + 1.7f * sin(Swirl.y * .8f)) * sin(Swirl.y * 1.2f + Swirl.z) + .5f * sin(Swirl.z * 2.1f + Swirl.x * 1.6f);
float Shade = lerp(.8f, 1.f, saturate(Skin.z / 30.f + .5f)) + .06f * Curl;
float Opacity = Side < 0.f ? 1.f - exp(-Total * Thickness) : 0.f;
return float4(Shade, Shade, Shade, Opacity);
"""


def author():
    import unreal as ue

    tools = ue.AssetToolsHelpers.get_asset_tools()
    graph = ue.MaterialEditingLibrary
    editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    if editor.list_assets(ROOT, True, False):
        raise RuntimeError("Only generate into an empty smoke folder")
    mat = tools.create_asset(NAME, ROOT, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    # The far side of the cube draws the cloud, also from within. Scenery cuts it off in the integral.
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("disable_depth_test", True)

    def node(kind, x, y, **settings):
        result = graph.create_material_expression(mat, getattr(ue, "MaterialExpression" + kind), x, y)
        for key, value in settings.items():
            result.set_editor_property(key, value)
        return result

    def wire(src, dst, pin="", out=""):
        if not graph.connect_material_expressions(src, out, dst, pin):
            raise RuntimeError(f"Cannot connect {src} {out} to {dst} {pin}")

    def local(position, y):
        space = ue.MaterialPositionTransformSource
        result = node("TransformPosition", -900, y, transform_source_type=space.TRANSFORMPOSSOURCE_WORLD,
                      transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
        wire(position, result)
        return result

    inputs = {
        "Pixel": (local(node("WorldPosition", -1200, -700), -700), ""),
        "Eye": (local(node("CameraPositionWS", -1200, -560), -560), ""),
        "Scene": (node("SceneDepth", -900, -420), ""),
        "Near": (node("PixelDepth", -900, -320), ""),
        "Side": (node("TwoSidedSign", -900, -220), ""),
        "Thickness": (node("ScalarParameter", -900, -120, parameter_name="Thickness", default_value=8.), ""),
        "Age": (node("ScalarParameter", -900, -20, parameter_name="Age", default_value=0.), ""),
    }
    for i in range(PUFFS):
        puff = node("VectorParameter", -900, 100 + i*200, parameter_name=f"Puff{i}",
                    default_value=ue.LinearColor(0, 0, 0, 25))
        inputs[f"P{i}"] = puff, ""
        inputs[f"R{i}"] = puff, "A"

    pins = []
    for name in inputs:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    cloud = node("Custom", -500, 0, code=CLOUD, inputs=pins, description="Cloud",
                 output_type=ue.CustomMaterialOutputType.CMOT_FLOAT4)
    for name, (src, out) in inputs.items():
        wire(src, cloud, name, out)

    # Divide by the exposure: the same grey on the screen in every map and every room.
    shade = node("ComponentMask", -220, -80, r=True, g=True, b=True, a=False)
    wire(cloud, shade)
    paint = node("Multiply", 0, -80)
    wire(shade, paint, "A")
    wire(node("Constant3Vector", -220, 60, constant=ue.LinearColor(.44, .45, .46, 1)), paint, "B")
    glow = node("Divide", 200, -80)
    wire(paint, glow, "A")
    wire(node("EyeAdaptation", 0, 60), glow, "B")
    opacity = node("ComponentMask", -220, 200, r=False, g=False, b=False, a=True)
    wire(cloud, opacity)
    prop = ue.MaterialProperty
    if not (graph.connect_material_property(glow, "", prop.MP_EMISSIVE_COLOR)
            and graph.connect_material_property(opacity, "", prop.MP_OPACITY)):
        raise RuntimeError("Unable to wire the smoke outputs")
    graph.recompile_material(mat)
    if not editor.save_loaded_assets([mat], False):
        raise RuntimeError("Unable to save the smoke package")
    ue.log(f"SMOKE READY {ROOT}/{NAME}")


if __name__ == "__main__":
    author()
