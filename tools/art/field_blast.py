"""Author the materials of the frag burst in UE 5.9. See docs/match/Combat.md#frag-burst."""

ROOT = "/Game/ProMod/Weapons/Field/Blast"
NAMES = ("M_FieldBlast", "M_FieldShard", "M_FieldSpark", "M_FieldScorch")

# Smooth noise from about 0 to 1. A Custom node cannot hold functions, so noise() pastes it in.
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


# One march through the burst, in metres around the grenade. Low and High are the walls around it,
# Floor is the height of the ground and Ground is zero for a burst in the air.
# The result is the colour with one as white on the screen, and the opacity.
BLAST = """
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

float Grow = 1.f - exp(-Age * 13.f);
float Slow = 1.f - exp(-Age * 3.2f);
float Heat = exp(-Age * 5.f);
float Thin = 1.f - smoothstep(.3f, Seconds, Age);
Thin *= Thin;
float Ball = .55f + 1.6f * Grow + .5f * Slow;
float3 Core = float3(0.f, 0.f, .25f + 1.5f * Slow);
float Ring = .5f + 3.2f * (1.f - exp(-Age * 5.f));
float Throw = 3.5f * (1.f - exp(-Age * 7.f));
float Drop = 2.2f * Age * Age;
float Stretch = 1.7f / (.35f + .65f * Grow + .35f * Slow);
float3 Sun = float3(.45f, -.35f, .82f);

float Step = (End - Start) / 36.f;
float At = Start + Step * frac(sin(dot(Dir, float3(127.1f, 311.7f, 74.7f))) * 43758.5453f);
float Clear = 1.f;
float3 Sum = float3(0.f, 0.f, 0.f);
for (int I = 0; I < 36; ++I)
{
	float3 P = From + Dir * At;
	At += Step;
	float Height = P.z - Floor;
	float3 Arm = P - Core;
	float Away = length(Arm);
	float Flat = length(P.xy);
	float Cone = length(P - float3(0.f, 0.f, Floor));
	if (Height < 0.f || (Away > Ball * 1.35f && Cone > Throw * 1.1f && (Flat > Ring + 1.3f || Height > 1.3f))) continue;

	float Lump = 0.f;
@Lump@
	// The ball, first burning and then soot.
	float Fire = saturate((Ball * (.42f + 1.15f * Lump) - Away) / (.3f * Ball));
	float Soot = Fire * (2.4f + 5.f * Heat);
	// Jets of earth, longer in some directions, that fall back.
	float3 Way = float3(P.xy, Height + Drop * .6f) / max(Cone, .05f);
	float Jet = 0.f;
@Jet@
	float Long = Throw * (.45f + 1.1f * saturate((Jet - .36f) * 2.4f)) * (.35f + 1.35f * Lump);
	float Earth = Ground * saturate((Long - Cone) / 1.3f) * saturate((Way.z - .15f) * 3.f) * saturate(Lump * 5.f - 1.75f)
		* (1.f - smoothstep(.25f, 1.1f, Age)) * 6.f;
	// Dust that runs out over the ground.
	float Edge = (Flat - Ring) / (Flat > Ring ? .4f : 1.2f);
	float Dust = Ground * exp(-Edge * Edge) * saturate(1.f - Height / (.2f + 1.1f * Slow * (.4f + 1.2f * Lump)))
		* saturate(Lump * 2.6f - .55f) * 3.4f;

	// Fade out before a wall or the side of the cube, so neither cuts the cloud with a straight edge.
	float3 Room = min(P - Low, High - P);
	float Sigma = (Soot + Earth + Dust) * Thin * saturate(min(Room.x, min(Room.y, Room.z)) * 3.f);
	if (Sigma < .002f) continue;
	float Lit = .6f + .34f * dot(Arm / max(Away, .1f), Sun) + (Lump - .47f) * 2.1f;
	float3 Colour = (float3(.085f, .075f, .067f) * (1.f + 2.6f * Slow) * Soot + float3(.27f, .2f, .135f) * Earth + float3(.6f, .53f, .43f) * Dust)
		/ (Soot + Earth + Dust) * max(Lit, .2f);
	// Hot in the middle and in the thick lumps. White, yellow, orange, red and out.
	float Hot = Heat * saturate(1.3f - Away / Ball) * saturate(3.3f * (Lump - .27f)) * 1.9f;
	Hot *= Fire;
	Colour += float3(30.f, 11.f, 2.4f) * Hot * Hot * Hot + float3(3.6f, .55f, .03f) * Hot * Hot;
	// The dirt around the ball catches the light of the fire.
	Colour += float3(2.2f, .75f, .16f) * Heat * Heat * exp(-Away * .9f);
	float Block = 1.f - exp(-Sigma * Step);
	Sum += Clear * Block * Colour;
	Clear *= 1.f - Block;
}
float Opacity = 1.f - Clear;
// The first instant: one white flash in the air around the grenade.
float Closest = clamp(dot(-From, Dir), Start, End);
float3 Miss = From + Dir * Closest;
float Flash = exp(-Age * 38.f) * exp(-dot(Miss, Miss) * 1.1f);
Sum += float3(34.f, 25.f, 15.f) * Flash;
Opacity = max(Opacity, saturate(Flash));
return float4(Sum / max(Opacity, .001f), Opacity);
"""
for name, at, octaves in (("Lump", "Arm * Stretch + float3(Seed, Seed * .7f, Seed - Age * .9f)", 4),
                          ("Jet", "Way * 7.5f + Seed * 1.7f", 2)):
    BLAST = BLAST.replace(f"@{name}@", noise(at, octaves, name))


# Burnt ground: a ragged dark spot with streaks to the outside.
SCORCH = """
float2 P = (Place - .5f) * 2.f;
float Away = length(P);
float2 Way = P / max(Away, .001f);
float Streak = 0.f;
@Streak@
float Grit = 0.f;
@Grit@
float Edge = .3f + .95f * saturate(Streak - .18f);
return saturate((Edge - Away) * 2.6f) * saturate(.45f + Grit) * .88f;
"""
for name, at in {"Streak": "float3(Way * 5.f, 3.f)", "Grit": "float3(P * 9.f, 7.f)"}.items():
    SCORCH = SCORCH.replace(f"@{name}@", noise(at, 3, name))


def author():
    import unreal as ue

    tools = ue.AssetToolsHelpers.get_asset_tools()
    graph = ue.MaterialEditingLibrary
    editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    prop = ue.MaterialProperty
    if editor.list_assets(ROOT, True, False):
        raise RuntimeError("Only generate into an empty blast folder")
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

    def custom(mat, code, inputs, kind, description):
        pins = []
        for name in inputs:
            pin = ue.CustomInput()
            pin.set_editor_property("input_name", name)
            pins.append(pin)
        result = node(mat, "Custom", -500, 0, code=code, inputs=pins, description=description, output_type=kind)
        for name, src in inputs.items():
            wire(src, result, name)
        return result

    # The burst itself, in a cube like the smoke grenade. See field_smoke.py for the depth and the exposure.
    mat = made["M_FieldBlast"]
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

    burst = custom(mat, BLAST, {
        "Pixel": local(node(mat, "WorldPosition", -1200, -700), -700),
        "Eye": local(node(mat, "CameraPositionWS", -1200, -560), -560),
        "Scene": node(mat, "SceneDepth", -900, -420),
        "Near": node(mat, "PixelDepth", -900, -320),
        "Side": node(mat, "TwoSidedSign", -900, -220),
        "Age": scalar("Age", 0., -100),
        "Seconds": scalar("Seconds", 2.8, 0),
        "Metre": scalar("Metre", .09, 100),
        "Seed": scalar("Seed", 0., 200),
        "Floor": scalar("Floor", -.06, 300),
        "Ground": scalar("Ground", 1., 400),
        "Middle": vector("Middle", 0, 0, 2.5, 500),
        "Low": vector("Low", -4.5, -4.5, -2, 700),
        "High": vector("High", 4.5, 4.5, 7, 900),
    }, ue.CustomMaterialOutputType.CMOT_FLOAT4, "Burst")
    colour = node(mat, "ComponentMask", -220, -80, r=True, g=True, b=True, a=False)
    wire(burst, colour)
    glow = node(mat, "Divide", 200, -80)
    wire(colour, glow, "A")
    wire(node(mat, "EyeAdaptation", 0, 60), glow, "B")
    opacity = node(mat, "ComponentMask", -220, 200, r=False, g=False, b=False, a=True)
    wire(burst, opacity)
    finish(glow, prop.MP_EMISSIVE_COLOR)
    finish(opacity, prop.MP_OPACITY)

    # Lumps of earth and stone.
    mat = made["M_FieldShard"]
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    finish(node(mat, "Constant3Vector", -300, 0, constant=ue.LinearColor(.13, .1, .075, 1)), prop.MP_BASE_COLOR)
    finish(node(mat, "Constant", -300, 200, r=.95), prop.MP_ROUGHNESS)

    # Glowing splinters.
    mat = made["M_FieldSpark"]
    mat.set_editor_property("used_with_instanced_static_meshes", True)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    glow = node(mat, "Divide", -100, 0)
    wire(node(mat, "Constant3Vector", -400, 0, constant=ue.LinearColor(22, 8, 1.6, 1)), glow, "A")
    wire(node(mat, "EyeAdaptation", -400, 200), glow, "B")
    finish(glow, prop.MP_EMISSIVE_COLOR)

    # The burnt spot, with the same facing mask as the bullet marks in field_impacts.py.
    mat = made["M_FieldScorch"]
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("material_domain", ue.MaterialDomain.MD_DEFERRED_DECAL)
    spot = custom(mat, SCORCH, {"Place": node(mat, "TextureCoordinate", -800, 0)},
                  ue.CustomMaterialOutputType.CMOT_FLOAT1, "Scorch")
    fade = node(mat, "Multiply", -200, 0)
    wire(spot, fade, "A")
    wire(node(mat, "DecalLifetimeOpacity", -500, 160), fade, "B")
    normal = node(mat, "SceneTexture", -1750, 350, scene_texture_id=ue.SceneTextureId.PPI_WORLD_NORMAL)
    rgb = node(mat, "ComponentMask", -1470, 350, r=True, g=True, b=True, a=False)
    wire(normal, rgb)
    dot = node(mat, "DotProduct", -1200, 400)
    wire(rgb, dot, "A")
    wire(node(mat, "ObjectOrientation", -1470, 540), dot, "B")
    facing = node(mat, "Multiply", -980, 400, const_b=-2.5)
    wire(dot, facing, "A")
    bias = node(mat, "Add", -760, 400, const_b=-1.25)
    wire(facing, bias, "A")
    mask = node(mat, "Saturate", -560, 400)
    wire(bias, mask)
    opacity = node(mat, "Multiply", 0, 100)
    wire(fade, opacity, "A")
    wire(mask, opacity, "B")
    finish(node(mat, "Constant3Vector", -200, -200, constant=ue.LinearColor(.018, .015, .013, 1)), prop.MP_BASE_COLOR)
    finish(opacity, prop.MP_OPACITY)

    for mat in made.values():
        graph.recompile_material(mat)
    if not editor.save_loaded_assets(list(made.values()), False):
        raise RuntimeError("Unable to save the blast packages")
    ue.log(f"BLAST READY {ROOT}")


if __name__ == "__main__":
    author()
