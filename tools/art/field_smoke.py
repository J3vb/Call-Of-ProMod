"""Author the material of the smoke grenade in UE 5.9. See docs/match/Combat.md#smoke."""

ROOT = "/Game/ProMod/Weapons/Field/Smoke"
NAME = "M_FieldSmoke"
PUFFS = 8

# Smooth noise from 0 to 1, added to Sum. A Custom node cannot hold functions, so noise() pastes it in.
NOISE = """{
	float3 Q = At;
	float Weight = .53f;
	for (int O = 0; O < Count; ++O)
	{
		float3 Cell = floor(Q);
		float3 F = Q - Cell;
		F = F * F * (3.f - 2.f * F);
		float4 Seed = dot(Cell, float3(1.f, 57.f, 113.f)) + float4(0.f, 57.f, 113.f, 170.f);
		float4 X = lerp(frac(sin(Seed) * 43758.5453f), frac(sin(Seed + 1.f) * 43758.5453f), F.x);
		float2 Y = lerp(X.xz, X.yw, F.y);
		Sum += Weight * lerp(Y.x, Y.y, F.z);
		Q = Q * 2.03f + 17.3f;
		Weight *= .5f;
	}
}"""


def noise(at, octaves, out):
    code = NOISE.replace("At;", f"{at};").replace("Count", str(octaves)).replace("Sum", out)
    return "\n".join("\t" + line for line in code.splitlines())


# The same integral as FieldSmoke::Depth, with lumps on the edge. Everything is in the space of the
# cube that carries the cloud. Scene and Near are distances along the view axis, to the scenery and
# to this side of the cube.
CLOUD = """
float3 Centers[8] = { P0, P1, P2, P3, P4, P5, P6, P7 };
float Radii[8] = { R0, R1, R2, R3, R4, R5, R6, R7 };
float3 Reach = (Pixel - Eye) * (Scene / max(Near, .001f));
float Far = max(length(Reach), .0001f);
float3 Dir = Reach / Far;
float3 Drift = float3(.3f, .2f, -.45f) * Age;
float3 Light = float3(.45f, -.35f, .82f);
float Gap = max(length(Eye) - 50.f, 0.f);
float Total = 0.f;
float Paint = 0.f;
float Leads = .000001f;
for (int I = 0; I < 8; ++I)
{
	float3 Local = (Eye - Centers[I]) / Radii[I];
	float Along = dot(Local, Dir);
	if (dot(Local - Dir * Along, Local - Dir * Along) > Swell * Swell) continue;
	// Lumps only swell the edge, so the picture hides at least what FieldSmoke::Depth hides.
	float Lump = 0.f;
@Lump@
	float Wide = 1.f + (Swell - 1.f) * saturate((Lump - .3f) * 3.5f);
	Local /= Wide;
	Along /= Wide;
	float Inside = 1.f - dot(Local - Dir * Along, Local - Dir * Along);
	if (Inside <= 0.f) continue;
	float Radius = Radii[I] * Wide;
	float Half = sqrt(Inside);
	float Start = max(-Half, Along);
	float End = min(Half, Along + Far / Radius);
	if (End > Start) Total += Inside * (End - Start) - (End * End * End - Start * Start * Start) / 3.f;
	if (Half <= Start) continue;
	// The colour may not depend on the scenery: it would draw the outline of a player in the smoke.
	float Front = (Start - Along) * Radius;
	float3 Skin = (Eye + Dir * (Front + 5.f)) * .085f + Drift;
	float Bump = 0.f;
	float Lit = 0.f;
@Bump@
@Lit@
	float Lead = Inside * (Half - Start) * exp((Gap - Front) * .12f);
	Leads += Lead;
	Paint += Lead * (.8f + .34f * dot(Local + Dir * (Start - Along), Light) + clamp((Bump - Lit) * 1.5f, -.25f, .25f) + (Bump - .47f) * .5f);
}
float Shade = Paint / Leads;
float Opacity = Side < 0.f ? 1.f - exp(-Total * Thickness) : 0.f;
return float4(Shade, Shade, Shade, Opacity);
"""
for name, at in {"Lump": "(Eye + Dir * max(-Along * Radii[I], 0.f)) * .15f + Drift * .5f",
                 "Bump": "Skin", "Lit": "Skin + Light * .35f"}.items():
    CLOUD = CLOUD.replace(f"@{name}@", noise(at, 3, name))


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
        "Swell": (node("ScalarParameter", -900, 80, parameter_name="Swell", default_value=1.12), ""),
        "Age": (node("ScalarParameter", -900, -20, parameter_name="Age", default_value=0.), ""),
    }
    for i in range(PUFFS):
        puff = node("VectorParameter", -900, 200 + i*200, parameter_name=f"Puff{i}",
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
