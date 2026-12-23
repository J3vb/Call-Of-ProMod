"""Author the materials of the flash burst in UE 5.9. See docs/match/Combat.md#flash-burst."""

ROOT = "/Game/ProMod/Weapons/Field/Flashbang"
NAMES = ("M_FieldFlashbang", "M_FieldFlashSpark")

# Smooth noise from about 0 to 1, the same as in field_blast.py. Generators run alone in the editor.
NOISE = """{
	float3 Q = At;
	float Weight = .53f;
	for (int O = 0; O < Count; ++O)
	{
		float3 Cell = floor(Q);
		float3 F = Q - Cell;
		F = F * F * (3.f - 2.f * F);
		float4 Key = dot(Cell, float3(1.f, 57.f, 113.f)) + float4(0.f, 57.f, 113.f, 170.f);
		float4 X = lerp(frac(sin(Key) * 43758.5453f), frac(sin(Key + 1.f) * 43758.5453f), F.x);
		float2 Y = lerp(X.xz, X.yw, F.y);
		Sum += Weight * lerp(Y.x, Y.y, F.z);
		Q = Q * 2.03f + 17.3f;
		Weight *= .5f;
	}
}"""


def noise(at, octaves, out):
    code = NOISE.replace("At;", f"{at};").replace("Count", str(octaves)).replace("Sum", out)
    return "\n".join("\t" + line for line in code.splitlines())


# In metres around the grenade, with the same inputs as the frag burst: Low and High are the walls around
# it and Floor is the height of the ground. The result is the colour with one as white on the screen, and
# the opacity.
FLASH = """
float3 From = Eye * Metre + Middle;
float3 Reach = (Pixel - Eye) * (Metre * Scene / max(Near, .001f));
float Far = max(length(Reach), .0001f);
float3 Dir = Reach / Far;
float3 Safe = float3(abs(Dir.x) < .00001f ? .00001f : Dir.x, abs(Dir.y) < .00001f ? .00001f : Dir.y, abs(Dir.z) < .00001f ? .00001f : Dir.z);
float3 SlabA = (Low - From) / Safe;
float3 SlabB = (High - From) / Safe;
float3 Enter = min(SlabA, SlabB);
float3 Leave = max(SlabA, SlabB);
float Start = max(max(Enter.x, max(Enter.y, Enter.z)), 0.f);
float End = min(min(Leave.x, min(Leave.y, Leave.z)), Far);
if (Side > 0.f || End <= Start) return float4(0.f, 0.f, 0.f, 0.f);

float Grow = 1.f - exp(-Age * 15.f);
float Slow = 1.f - exp(-Age * 2.4f);
float Burn = exp(-Age * 11.f);
float Thin = 1.f - smoothstep(.15f, Seconds, Age);
Thin *= Thin;
float Ball = .5f + 1.1f * Grow + .9f * Slow;
float3 Core = float3(0.f, 0.f, .15f + .9f * Slow);

// Pale smoke, white hot in the first moments.
float Step = (End - Start) / 28.f;
float At = Start + Step * frac(sin(dot(Dir, float3(127.1f, 311.7f, 74.7f))) * 43758.5453f);
float Clear = 1.f;
float3 Sum = float3(0.f, 0.f, 0.f);
for (int I = 0; I < 28; ++I)
{
	float3 P = From + Dir * At;
	At += Step;
	float3 Arm = P - Core;
	float Away = length(Arm);
	if (P.z < Floor || Away > Ball * 1.35f) continue;
	float Lump = 0.f;
@Lump@
	// Before a wall or the side of the cube it fades out, so neither cuts it with a straight edge.
	float3 Room = min(P - Low, High - P);
	float Sigma = saturate((Ball * (.3f + 1.2f * Lump) - Away) / (.45f * Ball)) * 1.9f * Thin
		* saturate(min(Room.x, min(Room.y, Room.z)) * 3.f);
	if (Sigma < .002f) continue;
	float Lit = .62f + .2f * dot(Arm / max(Away, .1f), float3(.45f, -.35f, .82f)) + (Lump - .47f) * 1.3f;
	float3 Colour = float3(.66f, .67f, .68f) * max(Lit, .25f) + float3(26.f, 25.f, 23.f) * Burn * exp(-Away * .8f);
	float Block = 1.f - exp(-Sigma * Step);
	Sum += Clear * Block * Colour;
	Clear *= 1.f - Block;
}
float Opacity = 1.f - Clear;

// The light itself: a white ball in the air with rays, that swallows everything close to it.
float Closest = clamp(dot(-From, Dir), Start, End);
float3 Miss = From + Dir * Closest;
float Gap = length(Miss);
float3 Way = Miss / max(Gap, .01f);
float Ray = 0.f;
@Ray@
Ray = saturate((Ray - .42f) * 4.5f);
float Wide = .8f + 2.2f * Ray * Grow;
float Blaze = exp(-Gap * Gap / (Wide * Wide));
float Halo = exp(-Gap * .7f) * .45f;
float3 Edge = min(Miss - Low, High - Miss);
float Glow = (Blaze + Halo) * exp(-Age * 9.f) * saturate(1.f - Age * 2.2f) * saturate(min(Edge.x, min(Edge.y, Edge.z)) * .8f + .4f);
Sum += float3(46.f, 45.f, 42.f) * Glow;
Opacity = max(Opacity, saturate(Glow * 6.f));
return float4(Sum / max(Opacity, .001f), Opacity);
"""
for name, at, octaves in (("Lump", "Arm * 1.5f / (.4f + .6f * Grow) + float3(Seed, Seed * .7f, Seed - Age * .7f)", 4),
                          ("Ray", "Way * 6.f + Seed * 1.7f", 2)):
    FLASH = FLASH.replace(f"@{name}@", noise(at, octaves, name))


def author():
    import unreal as ue

    tools = ue.AssetToolsHelpers.get_asset_tools()
    graph = ue.MaterialEditingLibrary
    editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    prop = ue.MaterialProperty
    if editor.list_assets(ROOT, True, False):
        raise RuntimeError("Only generate into an empty flashbang folder")
    made = {name: tools.create_asset(name, ROOT, ue.Material, ue.MaterialFactoryNew()) for name in NAMES}

    def node(mat, kind, x, y, **settings):
        result = graph.create_material_expression(mat, getattr(ue, "MaterialExpression" + kind), x, y)
        for key, value in settings.items():
            result.set_editor_property(key, value)
        return result

    def wire(src, dst, pin="", out=""):
        if not graph.connect_material_expressions(src, out, dst, pin):
            raise RuntimeError(f"Cannot connect {src} {out} to {dst} {pin}")

    def finish(src, target, out=""):
        if not graph.connect_material_property(src, out, target):
            raise RuntimeError(f"Cannot connect {src} to {target}")

    # The burst, in a cube like the frag. See field_smoke.py for the depth and the exposure.
    mat = made["M_FieldFlashbang"]
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("disable_depth_test", True)

    def local(position, y):
        space = ue.MaterialPositionTransformSource
        result = node(mat, "TransformPosition", -900, y, transform_source_type=space.TRANSFORMPOSSOURCE_WORLD,
                      transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
        wire(position, result)
        return result

    def scalar(name, value, y):
        return node(mat, "ScalarParameter", -900, y, parameter_name=name, default_value=value)

    def vector(name, x, y, z, at):
        # Without a mask the node gives four numbers.
        result = node(mat, "ComponentMask", -700, at, r=True, g=True, b=True, a=False)
        wire(node(mat, "VectorParameter", -900, at, parameter_name=name, default_value=ue.LinearColor(x, y, z, 0)), result)
        return result

    inputs = {
        "Pixel": local(node(mat, "WorldPosition", -1200, -700), -700),
        "Eye": local(node(mat, "CameraPositionWS", -1200, -560), -560),
        "Scene": node(mat, "SceneDepth", -900, -420),
        "Near": node(mat, "PixelDepth", -900, -320),
        "Side": node(mat, "TwoSidedSign", -900, -220),
        "Age": scalar("Age", 0., -100),
        "Seconds": scalar("Seconds", 2.2, 0),
        "Metre": scalar("Metre", .12, 100),
        "Seed": scalar("Seed", 0., 200),
        "Floor": scalar("Floor", -.06, 300),
        "Middle": vector("Middle", 0, 0, 3, 500),
        "Low": vector("Low", -6, -6, -3, 700),
        "High": vector("High", 6, 6, 9, 900),
    }
    pins = []
    for name in inputs:
        pin = ue.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    burst = node(mat, "Custom", -500, 0, code=FLASH, inputs=pins, description="Flash",
                 output_type=ue.CustomMaterialOutputType.CMOT_FLOAT4)
    for name, src in inputs.items():
        wire(src, burst, name)
    colour = node(mat, "ComponentMask", -220, -80, r=True, g=True, b=True, a=False)
    wire(burst, colour)
    glow = node(mat, "Divide", 200, -80)
    wire(colour, glow, "A")
    wire(node(mat, "EyeAdaptation", 0, 60), glow, "B")
    opacity = node(mat, "ComponentMask", -220, 200, r=False, g=False, b=False, a=True)
    wire(burst, opacity)
    finish(glow, prop.MP_EMISSIVE_COLOR)
    finish(opacity, prop.MP_OPACITY)

    # White splinters that add light to the picture. A solid one would light the walls through Lumen.
    mat = made["M_FieldFlashSpark"]
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    glow = node(mat, "Divide", -100, 0)
    wire(node(mat, "Constant3Vector", -400, 0, constant=ue.LinearColor(20, 17, 12, 1)), glow, "A")
    wire(node(mat, "EyeAdaptation", -400, 200), glow, "B")
    finish(glow, prop.MP_EMISSIVE_COLOR)

    for mat in made.values():
        graph.recompile_material(mat)
    if not editor.save_loaded_assets(list(made.values()), False):
        raise RuntimeError("Unable to save the flashbang packages")
    ue.log(f"FLASHBANG READY {ROOT}")


if __name__ == "__main__":
    author()
