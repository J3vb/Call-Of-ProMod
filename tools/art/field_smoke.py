"""Author the material of the smoke grenade in UE 5.9. See docs/match/Combat.md#smoke."""

ROOT = "/Game/ProMod/Weapons/Field/Smoke"
NAME = "M_FieldSmoke"
PUFFS = 8
GAPS = 12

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


# The same integral as FieldSmoke::Depth, with lumps on the edge and rough walls in the gaps. Everything is in the space of the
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
// The parts of this ray without smoke, sorted and without overlap, as in FieldSmoke::Depth.
// The third number tells the gap of a blast, which shows its far wall, from a tunnel.
float3 Open[12] = (float3[12])0;
int Count = 0;
int Used = min(int(Gaps + .5f), 12);
if (Used > 0)
{
	float3 From[12] = { @From@ };
	float Wide[12] = { @Wide@ };
	float3 To[12] = { @To@ };
	for (int G = 0; G < Used; ++G)
	{
		float3 Offset = Eye - From[G];
		float3 Slope = Dir;
		float3 Way = To[G] - From[G];
		float Size = length(Way);
		float2 Span = float2(0.f, 100000.f);
		if (Size > .001f)
		{
			float3 Axis = Way / Size;
			float Speed = dot(Dir, Axis);
			float At = dot(Offset, Axis);
			if (abs(Speed) > .00001f)
			{
				float One = -At / Speed;
				float Two = (Size - At) / Speed;
				Span = float2(max(0.f, min(One, Two)), max(One, Two));
			}
			else if (At < 0.f || At > Size) continue;
			Offset -= Axis * At;
			Slope -= Axis * Speed;
		}
		float A = dot(Slope, Slope);
		float B = dot(Offset, Slope);
		float C = dot(Offset, Offset);
		// The wall is rough, but never narrower than the gap that shows names.
		float3 Nearest = (Eye - From[G] + Dir * clamp(-B / max(A, .000001f), Span.x, Span.y)) * (2.6f / Wide[G]);
		float Rough = sin(dot(Nearest, float3(.9f, .5f, -.7f)) + Age * 2.f) * sin(dot(Nearest, float3(-.6f, 1.1f, .8f)) - Age);
		float Radius = Wide[G] * (1.f + (Ragged - 1.f) * (.5f + .5f * Rough));
		C -= Radius * Radius;
		if (A > .000001f)
		{
			float Root = B * B - A * C;
			if (Root <= 0.f) continue;
			Span.x = max(Span.x, (-B - sqrt(Root)) / A);
			Span.y = min(Span.y, (-B + sqrt(Root)) / A);
		}
		else if (C >= 0.f) continue;
		if (Span.y <= Span.x) continue;
		int Place = Count++;
		for (; Place > 0 && Open[Place - 1].x > Span.x; --Place) Open[Place] = Open[Place - 1];
		Open[Place] = float3(Span, Size > .001f ? 0.f : 1.f);
	}
	int Kept = 0;
	for (int M = 1; M < Count; ++M)
	{
		if (Open[M].x > Open[Kept].y) Open[++Kept] = Open[M];
		else Open[Kept].yz = max(Open[Kept].yz, Open[M].yz);
	}
	Count = min(Count, Kept + 1);
}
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
	float Deep = Start;
	float Moved = 0.f;
	float Blend = 0.f;
	for (int H = 0; H < Count; ++H)
	{
		float2 Cut = Along + Open[H].xy / Radius;
		if (Cut.y > Start && Cut.x < Half)
		{
			// Through the smoke in front of a gap, the wall behind it still shows a little.
			float Seen = exp(-max(Cut.x - Start, 0.f) * Inside * Thickness);
			float Chord = min(Cut.y, Half) - max(Cut.x, Start);
			Moved += Seen * Chord * (1.f - Open[H].z);
			// A thin slice at the rim of a blast would squeeze the lumps of its far wall into creases.
			Seen *= smoothstep(.1f, 1.1f, Chord) * Open[H].z;
			if (Seen > Blend)
			{
				Blend = Seen;
				Deep = Cut.y;
			}
		}
		Cut = float2(max(Start, Cut.x), min(End, Cut.y));
		if (Cut.y > Cut.x) Total -= Inside * (Cut.y - Cut.x) - (Cut.y * Cut.y * Cut.y - Cut.x * Cut.x * Cut.x) / 3.f;
	}
	if (Half <= Start) continue;
	// The front of the cloud, and the far wall of a blast where one shows.
	// Both share one distance, or the nearer one would win until it is gone and leave a hard edge.
	float Ahead = exp((Gap - (lerp(Start, min(Deep, Half), Blend) - Along) * Radius) * .12f);
	for (int V = 0; V < (Blend > 0.f ? 2 : 1); ++V)
	{
		if (V == 1) Start = Deep;
		if (Half <= Start) continue;
		// The colour may not depend on the scenery: it would draw the outline of a player in the smoke.
		float Front = (Start - Along) * Radius;
		float3 Skin = (Eye + Dir * (Front + 5.f)) * .085f + Drift;
		float Bump = 0.f;
		float Lit = 0.f;
@Bump@
@Lit@
		float Lead = Inside * (Half - Start) * Ahead * (V == 1 ? Blend : 1.f - Blend);
		Leads += Lead;
		// Less light reaches the wall of a gap.
		float Dark = .2f * (V == 1 ? 1.f : saturate(Moved));
		Paint += Lead * (.8f + .34f * dot(Local + Dir * (Start - Along), Light) + clamp((Bump - Lit) * 1.5f, -.25f, .25f) + (Bump - .47f) * .5f - Dark);
	}
}
float Shade = Paint / Leads;
float Opacity = Side < 0.f ? 1.f - exp(-max(Total, 0.f) * Thickness) : 0.f;
return float4(Shade, Shade, Shade, Opacity);
"""
for name, at in {"Lump": "(Eye + Dir * max(-Along * Radii[I], 0.f)) * .15f + Drift * .5f",
                 "Bump": "Skin", "Lit": "Skin + Light * .35f"}.items():
    CLOUD = CLOUD.replace(f"@{name}@", noise(at, 3, name))
for name, pin in {"From": "A", "Wide": "W", "To": "B"}.items():
    CLOUD = CLOUD.replace(f"@{name}@", ", ".join(f"{pin}{i}" for i in range(GAPS)))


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
    inputs["Gaps"] = node("ScalarParameter", -1200, -120, parameter_name="Gaps", default_value=0.), ""
    inputs["Ragged"] = node("ScalarParameter", -1200, -20, parameter_name="Ragged", default_value=1.35), ""
    for i in range(GAPS):
        # The names that FName("GapFrom", i + 1) gives in AFieldGrenade::UpdateCloud.
        start = node("VectorParameter", -1200, 200 + i*200, parameter_name=f"GapFrom_{i}",
                     default_value=ue.LinearColor(0, 0, 0, 1))
        end = node("VectorParameter", -1500, 200 + i*200, parameter_name=f"GapTo_{i}",
                   default_value=ue.LinearColor(0, 0, 0, 1))
        inputs[f"A{i}"] = start, ""
        inputs[f"W{i}"] = start, "A"
        inputs[f"B{i}"] = end, ""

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
    # A dark map lowers this for the colour only. How much the smoke hides never changes.
    daylight = node("Multiply", 100, -80)
    wire(paint, daylight, "A")
    wire(node("ScalarParameter", -220, 120, parameter_name="Daylight", default_value=1.), daylight, "B")
    glow = node("Divide", 200, -80)
    wire(daylight, glow, "A")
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
