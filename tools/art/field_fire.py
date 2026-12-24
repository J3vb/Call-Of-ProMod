"""Author the materials of a burning wreck in UE 5.9. See ArtSource/Environments/Crash/README.md#fire-at-the-wreck."""

ROOT = "/Game/ProMod/Weapons/Field/Fire"
NAMES = ("M_WreckFlame", "M_WreckSmoke", "M_WreckCoal")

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


# The ray through this pixel, in metres around the foot of the cube. Metre turns the space of the cube into metres.
RAY = """
float3 From = Eye * Metre + float3(0.f, 0.f, 50.f * Metre.z);
float3 Reach = (Pixel - Eye) * Metre * (Scene / max(Near, .001f));
float Far = max(length(Reach), .0001f);
float3 Dir = Reach / Far;
if (Side > 0.f) return float4(0.f, 0.f, 0.f, 0.f);
"""

# One march through the flames. The result is the colour with one as white on the screen, and the opacity.
FLAME = RAY + """
float Tall = 100.f * Metre.z;
float3 Safe = float3(abs(Dir.x) < .00001f ? .00001f : Dir.x, abs(Dir.y) < .00001f ? .00001f : Dir.y, abs(Dir.z) < .00001f ? .00001f : Dir.z);
float3 Half = float3(50.f * Metre.x, 50.f * Metre.y, 0.f);
float3 SlabA = (-Half - From) / Safe;
float3 SlabB = (Half + float3(0.f, 0.f, Tall) - From) / Safe;
float3 Enter = min(SlabA, SlabB);
float3 Leave = max(SlabA, SlabB);
float Start = max(max(Enter.x, max(Enter.y, Enter.z)), 0.f);
float Out = min(Leave.x, min(Leave.y, Leave.z));
float End = min(Out, Far);
if (End <= Start) return float4(0.f, 0.f, 0.f, 0.f);

float Wide = 32.f * Metre.x;
float Step = (End - Start) / 22.f;
float At = Start + Step * frac(sin(dot(Dir, float3(127.1f, 311.7f, 74.7f))) * 43758.5453f);
float Clear = 1.f;
float3 Sum = float3(0.f, 0.f, 0.f);
// Bright flames hide a soldier long before they are opaque. So they only burn bright in front of what cannot be one:
// the wreck itself, the bare street and the sky. In front of all else they are a faint glow. Floor is the height of the
// foot above the street, and the wreck ends Room metres behind the cube.
float Level = From.z + Dir.z * Far + Floor;
float Faint = smoothstep(Room, Room + .4f, Far - Out) * smoothstep(.12f, .3f, Level) * (1.f - smoothstep(110.f, 125.f, Far));
// The whole fire swells and sinks, and leans now and then.
float Swell = .9f + .1f * sin(Time * 2.3f + Seed) + .06f * sin(Time * 5.9f + Seed * 3.f);
float2 Sway = float2(sin(Time * 1.3f + Seed * 2.f), sin(Time * 1.7f + Seed)) * .16f;
for (int I = 0; I < 22; ++I)
{
	float3 P = From + Dir * At;
	At += Step;
	float Up = P.z / (Tall * Swell);
	if (Up >= 1.f) continue;
	float2 Flat = P.xy / Wide - (Sway + float2(.22f, .1f)) * Up * Up;
	float Away = length(Flat);
	if (Away > 1.5f) continue;
	float Lump = 0.f;
@Lump@
	// Broad at the foot and split into tongues above. Hot air pulls the edge inwards.
	float Body = (1.f - .62f * Up) * smoothstep(-.12f, .1f, Up);
	float Lick = Body - Away - (1.f - Lump * 2.1f) * (.45f + 1.35f * Up) - .5f * Up * Up;
	// Fade out before the top of the cube, which would cut the tongues off straight.
	float Hot = saturate(Lick * 2.9f) * saturate((1.f - P.z / Tall) * 5.f);
	if (Hot <= 0.f) continue;
	float Heat = Hot * (1.f - .45f * Up);
	float3 Colour = lerp(float3(1.5f, .2f, .015f), float3(3.3f, 1.25f, .16f), saturate(Heat * 2.f));
	Colour = lerp(Colour, float3(4.2f, 2.7f, 1.f), saturate(Heat * 2.f - .85f));
	float Block = 1.f - exp(-Hot * Step * 7.f / Wide);
	Sum += Clear * Block * Colour;
	Clear *= 1.f - Block;
}
float Opacity = 1.f - Clear;
Sum /= max(Opacity, .001f);
return float4(lerp(Sum, float3(1.1f, .3f, .03f), Faint), Opacity * lerp(.72f, .13f, Faint));
"""
FLAME = FLAME.replace("@Lump@", noise(
    "float3(Flat * 2.5f + Seed, P.z / Wide * 1.15f - Time * 3.6f / sqrt(max(Tall, .3f)))", 3, "Lump"))

# The smoke column is one upright sheet that turns to the eye, so it costs one sample. It stays thin up to Roof metres
# above its foot, where players look across the map, and gets thick only over their heads. A few sparks rise in it.
SMOKE = RAY + """
float Tall = 100.f * Metre.z;
float2 Face = normalize(From.xy + float2(.0001f, 0.f));
float Speed = dot(Dir.xy, Face);
if (Speed > -.01f) return float4(0.f, 0.f, 0.f, 0.f);
float At = -dot(From.xy, Face) / Speed;
float2 Centre = float2(0.f, 0.f);
for (int I = 0; I < 3; ++I)
{
	float Rise = clamp(From.z + Dir.z * At, 0.f, Tall);
	Centre = Wind * Rise * Rise / (Rise + 3.f) + float2(sin(Rise * .7f - Time * .8f), cos(Rise * .6f - Time * .7f)) * .05f * Rise;
	At = dot(Centre - From.xy, Face) / Speed;
}
float3 P = From + Dir * At;
if (At <= 0.f || P.z < 0.f || P.z > Tall) return float4(0.f, 0.f, 0.f, 0.f);
float Up = P.z / Tall;
float Radius = .5f + .17f * P.z;
float Across = dot(P.xy - Centre, float2(-Face.y, Face.x)) / Radius;
float Opacity = 0.f;
float Shade = 0.f;
if (abs(Across) < 1.6f)
{
	// Puffs grow with the column. The logarithm keeps them round.
	float Climb = log(Radius) / .17f;
	float3 Skin = float3(Across * 1.15f + Seed, Climb * 1.15f - Time * .75f, Time * .11f + Seed);
	float Lump = 0.f;
	float Lit = 0.f;
@Lump@
@Lit@
	float Body = saturate(1.15f - Across * Across * .85f + (Lump - .5f) * 3.f + .12f);
	float Limit = lerp(.55f, .9f, smoothstep(Roof, Roof + 3.5f, P.z));
	Opacity = Body * Limit * smoothstep(0.f, .6f, P.z) * (1.f - smoothstep(.45f, 1.f, Up));
	Shade = clamp(.018f + .06f * Up + (Lump - Lit) * .17f + (Lump - .47f) * .06f, .008f, .16f);
}
// Fade out before scenery and before the eye, so the sheet shows no edge.
Opacity *= saturate((Far - At) * 1.2f) * saturate((At - .4f) * .7f);
float3 Colour = float3(1.f, .94f, .87f) * Shade;

float Glow = 0.f;
for (int S = 0; S < 7; ++S)
{
	float Turn = Time * (.28f + .05f * S) + S * .37f + Seed;
	float Life = frac(Turn);
	float Which = floor(Turn) * 7.f + S * 13.f + Seed;
	float2 Way = frac(sin(float2(Which, Which + 5.f)) * 43758.5453f) - .5f;
	float High = Life * (1.6f + 2.2f * frac(Which * .37f));
	float3 Spark = float3(Way * (.35f + 1.3f * Life) + Wind * High * .5f
		+ .09f * float2(sin(Life * 17.f + Which), cos(Life * 13.f + Which)), High - .5f);
	float Along = dot(Spark - From, Dir);
	if (Along < .3f || Along > Far) continue;
	float3 Miss = From + Dir * Along - Spark;
	// Never thinner than about a pixel, but then dimmer.
	float Size = .008f + .0009f * Along;
	Glow += exp(-dot(Miss, Miss) / (Size * Size)) * (1.f - Life) * min(1.f, .016f / Size);
}
Glow = min(Glow, 1.f);
Colour = lerp(Colour, float3(6.f, 2.1f, .35f), Glow / max(Glow + Opacity, .001f));
return float4(Colour, max(Opacity, Glow));
"""
for name, shift in (("Lump", ""), ("Lit", " + float3(.16f, .2f, 0.f)")):
    SMOKE = SMOKE.replace(f"@{name}@", noise("Skin" + shift, 4 if name == "Lump" else 2, name))


# The coals under the flames. The still flames of the old model stand higher than Top centimetres and are cut away.
COAL = """
float Glow = 0.f;
@Glow@
return smoothstep(.25f, .75f, Glow);
"""
COAL = COAL.replace("@Glow@", noise("Place * .11f + float3(0.f, 0.f, Time * .35f)", 2, "Glow"))
TOP = 13.5


def author():
    import unreal as ue

    tools = ue.AssetToolsHelpers.get_asset_tools()
    graph = ue.MaterialEditingLibrary
    editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    prop = ue.MaterialProperty
    if editor.list_assets(ROOT, True, False):
        raise RuntimeError("Only generate into an empty fire folder")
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

    def local(mat, position, y):
        space = ue.MaterialPositionTransformSource
        result = node(mat, "TransformPosition", -900, y, transform_source_type=space.TRANSFORMPOSSOURCE_WORLD,
                      transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
        wire(position, result)
        return result

    def clock(mat, y):
        # Starts again every ten minutes, so the noise keeps its precision in a long session.
        return node(mat, "Time", -900, y, override_period=True, period=600.)

    def mask(mat, src, x, y, channels):
        result = node(mat, "ComponentMask", x, y, **{c: c in channels for c in "rgba"})
        wire(src, result)
        return result

    # Flames and smoke are drawn in a cube, like the frag burst. See field_smoke.py for the depth and the exposure.
    for name, code, extra in (("M_WreckFlame", FLAME, {"Floor": 0., "Room": 0.}), ("M_WreckSmoke", SMOKE, {"Roof": 5.})):
        mat = made[name]
        mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
        mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
        mat.set_editor_property("two_sided", True)
        mat.set_editor_property("disable_depth_test", True)
        size = node(mat, "VectorParameter", -900, 100, parameter_name="Metre", default_value=ue.LinearColor(.02, .02, .02, 0))
        inputs = {
            "Pixel": local(mat, node(mat, "WorldPosition", -1200, -700), -700),
            "Eye": local(mat, node(mat, "CameraPositionWS", -1200, -560), -560),
            "Scene": node(mat, "SceneDepth", -900, -420),
            "Near": node(mat, "PixelDepth", -900, -320),
            "Side": node(mat, "TwoSidedSign", -900, -220),
            "Time": clock(mat, -100),
            "Metre": mask(mat, size, -700, 100, "rgb"),
            "Seed": node(mat, "ScalarParameter", -900, 300, parameter_name="Seed", default_value=0.),
        }
        if name == "M_WreckSmoke":
            wind = node(mat, "VectorParameter", -900, 400, parameter_name="Wind", default_value=ue.LinearColor(0, 0, 0, 0))
            inputs["Wind"] = mask(mat, wind, -700, 400, "rg")
        for i, (key, value) in enumerate(extra.items()):
            inputs[key] = node(mat, "ScalarParameter", -900, 600 + 100 * i, parameter_name=key, default_value=value)
        drawn = custom(mat, code, inputs, ue.CustomMaterialOutputType.CMOT_FLOAT4, name)
        glow = node(mat, "Divide", 200, -80)
        wire(mask(mat, drawn, -220, -80, "rgb"), glow, "A")
        wire(node(mat, "EyeAdaptation", 0, 60), glow, "B")
        finish(glow, prop.MP_EMISSIVE_COLOR)
        finish(mask(mat, drawn, -220, 200, "a"), prop.MP_OPACITY)

    mat = made["M_WreckCoal"]
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_MASKED)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("used_with_nanite", True)
    place = local(mat, node(mat, "WorldPosition", -1200, 0), 0)
    glow = custom(mat, COAL, {"Place": place, "Time": clock(mat, 200)}, ue.CustomMaterialOutputType.CMOT_FLOAT1, "Coal")
    paint = node(mat, "LinearInterpolate", -200, 0)
    wire(node(mat, "Constant3Vector", -500, -300, constant=ue.LinearColor(.16, .02, .004, 1)), paint, "A")
    wire(node(mat, "Constant3Vector", -500, -180, constant=ue.LinearColor(2.6, .62, .07, 1)), paint, "B")
    wire(glow, paint, "Alpha")
    shown = node(mat, "Divide", 0, 0)
    wire(paint, shown, "A")
    wire(node(mat, "EyeAdaptation", -200, 160), shown, "B")
    finish(shown, prop.MP_EMISSIVE_COLOR)
    low = custom(mat, f"return Place.z < {TOP}f ? 1.f : 0.f;", {"Place": place}, ue.CustomMaterialOutputType.CMOT_FLOAT1, "Low")
    finish(low, prop.MP_OPACITY_MASK)

    for mat in made.values():
        graph.recompile_material(mat)
    if not editor.save_loaded_assets(list(made.values()), False):
        raise RuntimeError("Unable to save the fire packages")
    ue.log(f"FIRE READY {ROOT}")


if __name__ == "__main__":
    author()
