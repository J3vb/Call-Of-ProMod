"""Author the muzzle flash material in UE 5.9. See docs/impacts.md."""

ROOT = "/Game/ProMod/Weapons/Field/Flash"
NAME = "M_FieldFlash"

# A flame along +X with a few side jets, summed along the view ray through the cube that carries it.
# Local space of that cube: 100 units wide, muzzle in the middle of the -X face.
FLAME = """
float3 From = Pixel / 50.f;
float3 Step = (Pixel - Eye) / 50.f;
float3 Low = (-1.f - From) / Step;
float3 High = (1.f - From) / Step;
float3 Last = max(Low, High);
float Way = max(min(Last.x, min(Last.y, Last.z)), 0.f);
float Thick = Way * length(Step * float3(13.f, 8.f, 8.f)) / 18.f;
float Glow = 0.f;
for (int I = 0; I < 18; ++I)
{
	float3 P = From + Step * (Way * (I + .5f) / 18.f);
	float T = clamp((P.x + 1.f) * .5f, .0001f, 1.f);
	float R = length(P.yz);
	if (R > 1.f) continue;
	float A = atan2(P.z, P.y) + Seed;
	float3 Q = P * float3(1.6f, 3.2f, 3.2f) + Seed * float3(-1.f, 3.1f, 1.7f);
	float Sum = 0.f;
	float Weight = .55f;
	for (int O = 0; O < 3; ++O)
	{
		float3 Cell = floor(Q);
		float3 F = Q - Cell;
		F = F * F * (3.f - 2.f * F);
		float4 Hash = dot(Cell, float3(1.f, 57.f, 113.f)) + float4(0.f, 57.f, 113.f, 170.f);
		float4 X = lerp(frac(sin(Hash) * 43758.5453f), frac(sin(Hash + 1.f) * 43758.5453f), F.x);
		float2 Y = lerp(X.xz, X.yw, F.y);
		Sum += Weight * lerp(Y.x, Y.y, F.z);
		Q = Q * 2.03f + 17.3f;
		Weight *= .5f;
	}
	float Wide = .09f + .62f * sqrt(T) * pow(1.f - T, .8f);
	float Core = exp(-3.2f * R * R / (Wide * Wide)) * saturate((1.f - T) * 1.9f - (1.f - Sum) * 1.1f);
	float Off = (T - .1f - .16f * R) / .055f;
	float Jet = pow(abs(cos(A * 2.5f)), 14.f) * exp(-Off * Off) * saturate(.7f - R - .3f * sin(Seed * 7.f + A)) * 1.5f;
	Glow += (Core + Jet) * Thick;
}
Glow *= .55f * Strength;
return float3(1.f, .36f, .07f) * Glow * 1.6f + float3(1.f, .72f, .38f) * Glow * Glow * 1.2f;
"""


def author():
    import unreal as ue

    tools = ue.AssetToolsHelpers.get_asset_tools()
    graph = ue.MaterialEditingLibrary
    editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    if editor.list_assets(ROOT, True, False):
        raise RuntimeError("Only generate into an empty flash folder")
    mat = tools.create_asset(NAME, ROOT, ue.Material, ue.MaterialFactoryNew())
    # Lumen traces solid surfaces on the screen. A solid flash lights the wall behind it, however far.
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)

    def node(kind, x, y, **settings):
        result = graph.create_material_expression(mat, getattr(ue, "MaterialExpression" + kind), x, y)
        for key, value in settings.items():
            result.set_editor_property(key, value)
        return result

    def wire(src, dst, pin="", out=""):
        if not graph.connect_material_expressions(src, out, dst, pin):
            raise RuntimeError(f"Cannot connect {src} {out} to {dst} {pin}")

    # The mesh position stays right under the narrower first-person view, unlike the world position.
    pixel = node("VertexInterpolator", -900, -300)
    wire(node("PreSkinnedPosition", -1150, -300), pixel)
    space = ue.MaterialPositionTransformSource
    eye = node("TransformPosition", -900, -160, transform_source_type=space.TRANSFORMPOSSOURCE_WORLD,
               transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
    wire(node("CameraPositionWS", -1150, -160), eye)
    inputs = {
        "Pixel": pixel,
        "Eye": eye,
        "Seed": node("ScalarParameter", -900, 60, parameter_name="Seed", default_value=1.),
        "Strength": node("ScalarParameter", -900, 160, parameter_name="Strength", default_value=1.),
    }
    pins = []
    for name in inputs:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    flame = node("Custom", -550, 0, code=FLAME, inputs=pins, description="Flame",
                 output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3)
    for name, src in inputs.items():
        wire(src, flame, name)

    # Divide by the exposure: equally bright on the screen in every map and every room.
    bright = node("Multiply", -300, 0, const_b=2.5)
    wire(flame, bright, "A")
    glow = node("Divide", -100, 0)
    wire(bright, glow, "A")
    wire(node("EyeAdaptation", -300, 140), glow, "B")
    if not graph.connect_material_property(glow, "", ue.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("Unable to wire the flash output")
    graph.recompile_material(mat)
    if not editor.save_loaded_assets([mat], False):
        raise RuntimeError("Unable to save the flash package")
    ue.log(f"FLASH READY {ROOT}/{NAME}")


if __name__ == "__main__":
    author()
