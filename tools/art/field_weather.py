"""Author the sky, rain, wet ground and lamp materials in UE 5.9. See ArtSource/Environments/Crash/README.md#weather."""

ROOT = "/Game/ProMod/Weapons/Field/Weather"
NAMES = ("M_WeatherSky", "M_WeatherRain", "M_WeatherWet", "M_WeatherLamp")

# Smooth noise from about 0 to 1, added to Sum. A Custom node cannot hold functions, so noise() pastes it in.
NOISE = """{
	float2 Q = At;
	float Weight = .53f;
	for (int O = 0; O < Count; ++O)
	{
		float2 Cell = floor(Q);
		float2 F = Q - Cell;
		F = F * F * (3.f - 2.f * F);
		float4 Key = dot(Cell, float2(1.f, 57.f)) + float4(0.f, 1.f, 57.f, 58.f);
		float4 X = frac(sin(Key) * 43758.5453f);
		Sum += Weight * lerp(lerp(X.x, X.y, F.x), lerp(X.z, X.w, F.x), F.y);
		Q = Q * 2.03f + 17.3f;
		Weight *= .5f;
	}
}"""


def noise(at, octaves, out):
    code = NOISE.replace("At;", f"{at};").replace("Count", str(octaves)).replace("Sum", out)
    return "\n".join("\t" + line for line in code.splitlines())


# Look is the way from the eye to this pixel. Light is the way to the sun or the moon.
SKY = """
float3 Dir = normalize(Look);
float High = saturate(Dir.z);
float3 Colour = lerp(Horizon, Zenith, pow(High, .55f));
float Close = saturate(dot(Dir, Light));
float Lump = 0.f;
@Lump@
float Cover = smoothstep(.62f - .4f * Clouds, .95f - .3f * Clouds, Lump) * smoothstep(.02f, .2f, Dir.z);
Colour += Glow * (.35f * pow(Close, 6.f) + .6f * pow(Close, 60.f));
if (Stars > 0.f && Dir.z > 0.f)
{
	float3 Grid = Dir * 70.f;
	float3 Cell = floor(Grid);
	float3 Rnd = frac(sin(float3(dot(Cell, float3(12.99f, 78.23f, 37.72f)), dot(Cell, float3(39.35f, 11.14f, 83.16f)), dot(Cell, float3(73.16f, 52.24f, 9.15f)))) * 43758.5453f);
	float Away = length(Grid - Cell - .3f - .4f * Rnd);
	float Star = step(.93f, Rnd.x) * smoothstep(.16f, .05f, Away) * (.3f + .7f * Rnd.y);
	float Moon = smoothstep(.99965f, .99975f, dot(Dir, Light));
	Colour += Stars * (Star * smoothstep(.05f, .4f, Dir.z) + Moon * float3(3.2f, 3.4f, 3.6f)) * (1.f - Cover);
}
float3 Cloud = lerp(Horizon, Zenith, .35f) * lerp(1.12f, .82f, Lump) + Glow * .5f * pow(Close, 4.f);
return lerp(Colour, Cloud, Cover * .85f);
""".replace("@Lump@", noise("Dir.xy / (High + .22f) * 1.7f + Time * .006f", 5, "Lump"))

# Four sheets of drops around the eye. A drop shows in front of the scenery and above the roofs only.
RAIN = """
if (Side > 0.f) return 0.f;
float3 Reach = Look * (Scene / max(Near, .001f)) * .01f;
float Far = max(length(Reach), .0001f);
float3 Dir = Reach / Far;
float Flat = max(length(Dir.xy), .0001f);
float Turn = atan2(Dir.y, Dir.x) / 6.2831853f + .5f;
float2 Across = float2(-Dir.y, Dir.x) / Flat;
float Away = 1.4f;
float Sum = 0.f;
for (int L = 0; L < 4; ++L)
{
	float At = Away / Flat;
	float3 P = Eye * .01f + Dir * At;
	float Roof = Texture2DSampleLevel(Roofs, RoofsSampler, (P.xy * 100.f - Corner.xy) / Size.xy, 0).r;
	if (At < Far && P.z * 100.f > Roof)
	{
		float Gap = .085f + .005f * Away;
		float Count = floor(6.2831853f * Away / Gap);
		// The wind pushes the drops aside while they fall.
		float Place = frac(Turn + dot(float2(.1f, .05f), Across) * P.z / (6.2831853f * Away)) * Count;
		float Column = floor(Place);
		float2 Rnd = frac(sin(float2(Column * 12.9898f + L * 4.1f, Column * 78.233f + L * 9.7f)) * 43758.5453f);
		float Fall = P.z / 2.1f + Time * (3.9f + 1.1f * Rnd.y) + Rnd.x * 17.f;
		float Shift = frac(sin(floor(Fall) * 3.17f + Column * 7.31f + L) * 43758.5453f);
		float Miss = abs(frac(Place) - .15f - .7f * Shift) * Gap;
		// Never thinner than about a pixel, but then fainter.
		float Wide = max(.0013f, At * .0008f);
		float Drop = frac(Fall);
		float Length = .13f + .07f * Shift;
		float Shape = saturate(Drop * 30.f) * saturate((Length - Drop) * 14.f);
		Sum += sqrt(.0013f / Wide) * (1.f - smoothstep(.35f, 1.f, Miss / Wide)) * Shape;
	}
	Away *= 2.1f;
}
return saturate(Sum) * .4f * smoothstep(.1f, .3f, Flat);
"""

# How much of the sky a puddle mirrors. Real water gives back a tenth here, which looks the same as the wet street.
MIRROR = .3

# Slope of the ripples in xy, opacity in z and puddle in w. The opacity darkens the ground and makes it shine.
# The decal also reaches the ceilings under a roof. Those are the only flat parts above the eye.
# Slack is the same number as in Effects/MapWeather.cpp.
WET = """
float3 Dx = ddx(Place);
float3 Dy = ddy(Place);
float Up = abs(normalize(cross(Dx, Dy) + float3(0.f, 0.f, .00001f)).z);
float Lump = 0.f;
@Lump@
float Rough = 0.f;
@Rough@
// Uneven, because the cells of the map from above are 25 cm.
float2 Spot = Place.xy + (float2(Rough, .5f + .4f * sin(Place.x / 19.f + Rough * 5.f)) - .5f) * 34.f;
float Roof = Texture2DSampleLevel(Roofs, RoofsSampler, (Spot - Corner.xy) / Size.xy, 0).r;
float Open = step(Roof - 35.f, Place.z) * step(Place.z, Eye.z);
float Wet = Open * smoothstep(.45f, .8f, Up) * (.82f + .36f * Rough);
float Puddle = Open * smoothstep(.985f, .998f, Up) * smoothstep(.6f, .66f, Lump + .05f * Rough);
// Soaked and darker around a puddle.
float Soaked = smoothstep(.46f, .6f, Lump + .05f * Rough);
float2 Slope = float2(0.f, 0.f);
float Fine = saturate(1.f - max(length(Dx), length(Dy)) / 3.f);
if (Puddle * Fine > .01f)
{
	for (int I = 0; I < 2; ++I)
	{
		float2 Grid = Place.xy / 27.f + I * 5.37f;
		float2 Cell = floor(Grid);
		float Rnd = frac(sin(dot(Cell, float2(12.9898f, 78.233f)) + I) * 43758.5453f);
		float Clock = Time * 1.5f + Rnd * 9.f;
		float Age = frac(Clock);
		float2 Mid = .35f + .3f * frac(sin(float2(floor(Clock) + Rnd * 31.f, floor(Clock) * 2.3f + Rnd * 57.f)) * 43758.5453f);
		float2 Way = Grid - Cell - Mid;
		float Off = length(Way) - Age * .33f;
		Slope += Way / max(length(Way), .01f) * sin(Off * 60.f) * exp(-abs(Off) * 26.f) * (1.f - Age) * .4f;
	}
}
return float4(Slope * Fine * Puddle, lerp(saturate(Wet * lerp(.66f, .9f, Soaked)), .97f, Puddle), Puddle);
""".replace("@Lump@", noise("Place.xy / 330.f", 3, "Lump")).replace("@Rough@", noise("Place.xy / 31.f", 2, "Rough"))


def author():
    import unreal as ue

    tools = ue.AssetToolsHelpers.get_asset_tools()
    graph = ue.MaterialEditingLibrary
    editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    prop = ue.MaterialProperty
    float1, float3, float4 = (getattr(ue.CustomMaterialOutputType, f"CMOT_FLOAT{n}") for n in (1, 3, 4))
    if editor.list_assets(ROOT, True, False):
        raise RuntimeError("Only generate into an empty weather folder")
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
        result = node(mat, "Custom", -400, 0, code=code, inputs=pins, description=description, output_type=kind)
        for name, src in inputs.items():
            wire(src, result, name)
        return result

    def mask(mat, src, x, y, channels):
        result = node(mat, "ComponentMask", x, y, **{c: c in channels for c in "rgba"})
        wire(src, result)
        return result

    def vector(mat, name, y, channels="rgb"):
        src = node(mat, "VectorParameter", -900, y, parameter_name=name, default_value=ue.LinearColor(1, 1, 1, 0))
        return mask(mat, src, -650, y, channels)

    def scalar(mat, name, y):
        return node(mat, "ScalarParameter", -900, y, parameter_name=name, default_value=0.)

    def near(mat, position, y, reach=10240.):
        """A place as plain numbers. Frac leaves the large world coordinates. Right up to this many centimetres from the origin."""
        for kind, value in (("Add", reach), ("Divide", 2 * reach)):
            step = node(mat, kind, -1100, y, const_b=value)
            wire(position, step, "A")
            position = step
        part = node(mat, "Frac", -1000, y)
        wire(position, part)
        for kind, value in (("Multiply", 2 * reach), ("Subtract", reach)):
            step = node(mat, kind, -900, y, const_b=value)
            wire(part, step, "A")
            part = step
        return part

    def look(mat, y):
        """From the eye to the pixel, also as far as the sky at 215 m."""
        result = node(mat, "Subtract", -800, y)
        wire(near(mat, node(mat, "WorldPosition", -1300, y), y, 40960.), result, "A")
        wire(near(mat, node(mat, "CameraPositionWS", -1300, y + 90), y + 90, 40960.), result, "B")
        return result

    def clock(mat, y):
        # Starts again every ten minutes, so the noise keeps its precision in a long session.
        return node(mat, "Time", -900, y, override_period=True, period=600.)

    def roofs(mat):
        # The game puts its own map from above here. The default is only there to compile.
        empty = ue.load_asset("/Engine/EngineResources/DefaultTexture")
        return {"Roofs": node(mat, "TextureObjectParameter", -900, 700, parameter_name="Roofs", texture=empty,
                              sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_COLOR),
                "Corner": vector(mat, "Corner", 900, "rg"), "Size": vector(mat, "Size", 1050, "rg")}

    mat = made["M_WeatherSky"]
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("is_sky", True)
    inputs = {"Look": look(mat, -400), "Time": clock(mat, -200)}
    for i, name in enumerate(("Zenith", "Horizon", "Glow", "Light")):
        inputs[name] = vector(mat, name, 130 * i)
    for i, name in enumerate(("Clouds", "Stars")):
        inputs[name] = scalar(mat, name, 600 + 100 * i)
    finish(custom(mat, SKY, inputs, float3, "Sky"), prop.MP_EMISSIVE_COLOR)

    mat = made["M_WeatherRain"]
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("disable_depth_test", True)
    eye = near(mat, node(mat, "CameraPositionWS", -1300, -650), -650)
    drops = custom(mat, RAIN, {
        "Look": look(mat, -400), "Eye": eye, "Scene": node(mat, "SceneDepth", -900, -150),
        "Near": node(mat, "PixelDepth", -900, -50), "Side": node(mat, "TwoSidedSign", -900, 50),
        "Time": clock(mat, 150), **roofs(mat)}, float1, "Rain")
    # The game sets the colour of the drops per mood.
    tint = node(mat, "VectorParameter", -150, -100, parameter_name="Tint", default_value=ue.LinearColor(.62, .68, .74, 1))
    finish(tint, prop.MP_EMISSIVE_COLOR)
    finish(drops, prop.MP_OPACITY)

    mat = made["M_WeatherWet"]
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("material_domain", ue.MaterialDomain.MD_DEFERRED_DECAL)
    ground = custom(mat, WET, {"Place": near(mat, node(mat, "WorldPosition", -1300, -400), -400),
                               "Eye": near(mat, node(mat, "CameraPositionWS", -1300, -250), -250),
                               "Time": clock(mat, 150), **roofs(mat)}, float4, "Wet")
    normal = node(mat, "AppendVector", 0, 200)
    wire(mask(mat, ground, -150, 200, "rg"), normal, "A")
    wire(node(mat, "Constant", -150, 320, r=1.), normal, "B")
    puddle = mask(mat, ground, -150, 0, "a")
    colour = node(mat, "LinearInterpolate", 0, -200)
    wire(node(mat, "Constant3Vector", -150, -300, constant=ue.LinearColor(.018, .018, .017, 1)), colour, "A")
    wire(node(mat, "Constant3Vector", -150, -200, constant=ue.LinearColor(MIRROR * .95, MIRROR * .98, MIRROR, 1)), colour, "B")
    wire(puddle, colour, "Alpha")
    finish(colour, prop.MP_BASE_COLOR)
    # As a metal the colour is the strength of the mirror.
    finish(puddle, prop.MP_METALLIC)
    # Mirror-smooth in a puddle only. Elsewhere the ground stays above .4, where Lumen would start to trace reflections.
    smooth = node(mat, "LinearInterpolate", 0, 0, const_a=.4, const_b=.04)
    wire(puddle, smooth, "Alpha")
    finish(smooth, prop.MP_ROUGHNESS)
    finish(normal, prop.MP_NORMAL)
    finish(mask(mat, ground, -150, 100, "b"), prop.MP_OPACITY)

    mat = made["M_WeatherLamp"]
    mat.set_editor_property("shading_model", ue.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("used_with_nanite", True)
    finish(node(mat, "Constant3Vector", -200, 0, constant=ue.LinearColor(9, 6.2, 3.4, 1)), prop.MP_EMISSIVE_COLOR)

    for mat in made.values():
        graph.recompile_material(mat)
    if not editor.save_loaded_assets(list(made.values()), False):
        raise RuntimeError("Unable to save the weather packages")
    ue.log(f"WEATHER READY {ROOT}")


if __name__ == "__main__":
    author()
