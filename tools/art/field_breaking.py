"""Author the glass, wood and bare wall materials of things that break in UE 5.9. See docs/impacts.md."""

ROOT = "/Game/ProMod/Weapons/Field/Breaking"
WOOD = "/Game/ProMod/Maps/Crash/Textures/T_wood"

# One window. Local runs from -.5 to .5 over the pane. Stage 0 is whole, 1 cracked, 2 leaves teeth in the frame.
# Red is how white the glass is, green how much it covers.
PANE = """
float2 P = Local.xz * Half * 2.f;
float2 Rim = Half - abs(P);
float Pixel = max(fwidth(P.x) + fwidth(P.y), .0004f);
#define HASH(X) frac(sin((X) * 12.9898f + Seed * 78.233f) * 43758.5453f)
if (Stage > 1.5f)
{
	// The teeth lean on the nearest side of the frame.
	float Tall = Rim.y < Rim.x ? 0.f : 1.f;
	float Along = (Tall > .5f ? P.y : P.x) * 9.f + 40.f;
	float Cell = floor(Along);
	float Side = Tall * 7.f + (Tall > .5f ? sign(P.x) : sign(P.y)) * 3.f;
	float Peak = .2f + .6f * HASH(Cell + Side + .5f);
	float Tooth = 1.f - abs(frac(Along) - Peak) / max(Peak, 1.f - Peak);
	float High = .015f + .2f * pow(HASH(Cell * 1.7f + Side), 3.f) * Tooth;
	float Depth = High - min(Rim.x, Rim.y);
	float Edge = 1.f - smoothstep(0.f, .004f + Pixel, Depth);
	float Back = 1.f - smoothstep(.014f, .014f + Pixel, Depth);
	return float2(Edge, Depth > 0.f ? .16f + .55f * Back : 0.f);
}
float2 D = P - Hit;
float R = length(D);
float Line = 0.f;
// A dark edge along the light lines keeps them visible against a bright sky.
float Shade = 0.f;
float Hole = 0.f;
if (Stage > .5f)
{
	const float Count = 14.f;
	float Around = (atan2(D.y, D.x) / 6.2831853f + .5f) * Count;
	// Small kinks of about a centimetre keep the rays from being rulers.
	Around += (abs(frac(R * 3.1f + Seed) - .5f) - .25f) * .11f / max(R, .1f);
	for (int I = -1; I <= 1; ++I)
	{
		float Cell = floor(Around) + I;
		float Id = Cell - Count * floor(Cell / Count);
		float Ray = Cell + .2f + .6f * HASH(Id);
		float Off = abs(Around - Ray) * 6.2831853f / Count * R;
		float Reach = .18f + 1.5f * pow(HASH(Id + 31.f), 2.f);
		float Wide = .0035f * saturate(1.3f - R / Reach);
		Line = max(Line, (1.f - smoothstep(Wide, Wide + Pixel, Off)) * step(R, Reach));
		Shade = max(Shade, (1.f - smoothstep(Wide * 2.6f, Wide * 2.6f + Pixel, Off)) * step(R, Reach));
	}
	for (int J = 0; J < 4; ++J)
	{
		// Straight pieces between the rays, some of them missing.
		float Bend = abs(frac(Around) - .5f);
		float Ring = (.045f + .055f * J + .03f * J * J) * (.93f + .14f * Bend);
		float There = step(.3f + .12f * J, HASH(floor(Around) + 17.f * J));
		Line = max(Line, (1.f - smoothstep(.002f, .002f + Pixel, abs(R - Ring))) * There);
		Shade = max(Shade, (1.f - smoothstep(.0055f, .0055f + Pixel, abs(R - Ring))) * There);
	}
	Hole = step(R, .011f + .006f * sin(atan2(D.y, D.x) * 5.f + Seed));
	// Crushed glass around the hit shows a crack from across the street, also against a bright sky.
	float Crush = HASH(floor(P.x * 140.f) + floor(P.y * 140.f) * 57.f);
	float Patch = 1.f - smoothstep(.04f, .17f, R);
	Line = max(Line, Patch * step(.45f, Crush));
	Shade = max(Shade, Patch);
}
// Dirt gathers along the frame.
float Dirt = .1f * (1.f - smoothstep(0.f, .09f, min(Rim.x, Rim.y)));
// Without its reflection a pane cannot be seen. It moves as you walk and stays off the middle, where a player behind it must be clear.
float Side = max(smoothstep(.6f, .95f, abs(P.x) / Half.x), smoothstep(.55f, .95f, P.y / Half.y));
float Band = frac((P.x * .7f + P.y * .7f) * 1.f + Facing * 1.3f + Seed * .37f);
float Streak = smoothstep(0.f, .05f, Band) * (1.f - smoothstep(.14f, .3f, Band))
	+ .7f * smoothstep(.36f, .38f, Band) * (1.f - smoothstep(.41f, .43f, Band));
// Dust in the corners and along the bottom, in soft patches.
float2 G = P * 11.f;
float2 C = floor(G);
float2 F = frac(G);
F = F * F * (3.f - 2.f * F);
float Noise = lerp(lerp(HASH(C.x + C.y * 57.f), HASH(C.x + 1.f + C.y * 57.f), F.x),
	lerp(HASH(C.x + C.y * 57.f + 57.f), HASH(C.x + 58.f + C.y * 57.f), F.x), F.y);
float Corner = 1.f - smoothstep(.03f, .55f, length(Rim));
float Bottom = 1.f - smoothstep(0.f, .1f, P.y + Half.y);
float Grime = saturate(Corner + .7f * Bottom) * (.35f + .65f * Noise);
// The edge of the glass catches the light in its frame.
float Frame = 1.f - smoothstep(.007f, .007f + Pixel, min(Rim.x, Rim.y));
float Sheen = .055f + .3f * pow(1.f - saturate(Facing), 4.f);
float Glass = saturate(Sheen + Side * (.03f + .14f * Streak) + .3f * Grime + Dirt * .5f + .35f * Frame);
float White = max(max(Side * (.3f + .6f * Streak), .45f * Grime), max(Frame, Dirt));
return float2(max(Line, White * (1.f - Shade)), (1.f - Hole) * max(max(Line * .9f, Shade * .75f), Glass));
"""

# Cuts a rectangle down to a piece with four to six straight sides.
SHARD = """
float2 P = Local.xy * 2.f;
float Inside = 1.f;
for (int I = 0; I < 5; ++I)
{
	float2 Pick = frac(sin((I + 1.f) * float2(12.9898f, 78.233f) + Seed * float2(3.17f, 7.71f)) * 43758.5453f);
	float Angle = (I + Pick.x * .8f) * 1.2566371f;
	Inside = min(Inside, .38f + .5f * Pick.y - dot(P, float2(cos(Angle), sin(Angle))));
}
float Pixel = max(fwidth(Inside), .01f);
float Rim = 1.f - smoothstep(.05f, .05f + Pixel * 2.f, Inside);
float Back = 1.f - smoothstep(.12f, .12f + Pixel * 2.f, Inside);
float Cover = .13f + .3f * pow(1.f - saturate(Facing), 3.f) + .5f * Back;
return float2(Rim, saturate(Inside / Pixel) * Cover);
"""

# A ragged bare spot with the sand coloured blocks of the houses. They lie level, because the texture runs along the height of the wall.
SCAR = """
float2 P = (UV - .5f) * 2.f;
float Seed = Look.x * 40.f + Look.y * 9.f;
float R = length(P);
float A = atan2(P.y, P.x);
float Bite = .74f + .1f * sin(A * 3.f + Seed) + .07f * sin(A * 7.f - Seed * 2.f) + .045f * sin(A * 17.f + Seed * 3.f);
float Depth = Bite - R;
float2 Wall = float2(P.y, P.x) * Look.z + Seed;
float Row = floor(Wall.y / .21f);
float2 Brick = float2(Wall.x / .42f + .5f * fmod(abs(Row), 2.f), Wall.y / .21f);
float2 F = frac(Brick);
float Joint = 1.f - smoothstep(.004f, .013f, min(min(F.x, 1.f - F.x) * .42f, min(F.y, 1.f - F.y) * .21f));
float Tone = frac(sin(dot(floor(Brick), float2(12.9898f, 78.233f))) * 43758.5453f);
float Grit = frac(sin(dot(floor(Wall * 420.f), float2(39.3468f, 11.135f))) * 24634.6345f);
float3 Block = lerp(float3(.2f, .17f, .12f), float3(.31f, .27f, .195f), Tone);
float3 Color = lerp(Block, float3(.1f, .085f, .06f), Joint) * (.78f + .4f * Grit);
// Plaster is thick, so its upper edge shades the blocks and its lower edge shows broken and pale.
float Lip = 1.f - smoothstep(.03f, .13f, Depth);
Color = lerp(Color, lerp(float3(.52f, .49f, .43f) * (.8f + .3f * Grit), Color * .3f, smoothstep(-.35f, .25f, P.x)), Lip);
return float4(Color, smoothstep(0.f, .03f, Depth));
"""


def author():
    import unreal as ue

    tools = ue.AssetToolsHelpers.get_asset_tools()
    graph = ue.MaterialEditingLibrary
    editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    prop = ue.MaterialProperty
    if editor.list_assets(ROOT, True, False):
        raise RuntimeError("Only generate into an empty breaking folder")
    wood = ue.load_asset(WOOD)
    if not wood:
        raise RuntimeError(f"Missing {WOOD}")

    class Sheet:
        """One material and its nodes."""

        def __init__(self, name, instanced=True):
            self.name = name
            self.mat = tools.create_asset(name, ROOT, ue.Material, ue.MaterialFactoryNew())
            if instanced:
                self.mat.set_editor_property("used_with_instanced_static_meshes", True)

        def node(self, kind, x, y, **settings):
            result = graph.create_material_expression(self.mat, getattr(ue, "MaterialExpression" + kind), x, y)
            for key, value in settings.items():
                result.set_editor_property(key, value)
            return result

        def wire(self, src, dst, pin="", out=""):
            if not graph.connect_material_expressions(src, out, dst, pin):
                raise RuntimeError(f"Cannot connect {src} {out} to {dst} {pin}")

        def output(self, src, target, out=""):
            if not graph.connect_material_property(src, out, target):
                raise RuntimeError(f"Unable to wire {self.name}")

        def pixels(self, value, x, y):
            # Instance data and the unmoved position exist in the vertex shader. Pass them on.
            result = self.node("VertexInterpolator", x, y)
            self.wire(value, result)
            return result

        def data(self, index, y, default=0.):
            return self.pixels(self.node("PerInstanceCustomData", -1300, y, data_index=index,
                                         const_default_value=default), -1080, y)

        def pair(self, a, b, x, y):
            result = self.node("AppendVector", x, y)
            self.wire(a, result, "A")
            self.wire(b, result, "B")
            return result

        def local(self, y):
            size = self.node("Multiply", -1300, y, const_b=.01)
            self.wire(self.node("PreSkinnedPosition", -1500, y), size, "A")
            return self.pixels(size, -1080, y)

        def custom(self, x, y, code, kind, **inputs):
            pins = []
            for name in inputs:
                pin = ue.CustomInput()
                pin.set_editor_property("input_name", name)
                pins.append(pin)
            result = self.node("Custom", x, y, code=code, inputs=pins,
                               output_type=getattr(ue.CustomMaterialOutputType, kind))
            for name, src in inputs.items():
                self.wire(src, result, name)
            return result

        def split(self, src, channel, x, y):
            result = self.node("ComponentMask", x, y, **{key: key == channel for key in "rgba"})
            self.wire(src, result)
            return result

    def clear(name):
        # The cheapest light that still leaves glass in a dark room dark.
        sheet = Sheet(name)
        sheet.mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
        sheet.mat.set_editor_property("translucency_lighting_mode",
                                      ue.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
        # Straight into the scene saves a layer over the whole screen. Smoke and dust still draw over it.
        sheet.mat.set_editor_property("translucency_pass", ue.MaterialTranslucencyPass.MTP_BEFORE_DOF)
        # How straight the camera looks at it, whatever the side.
        facing = sheet.node("DotProduct", -1080, 700)
        sheet.wire(sheet.node("VertexNormalWS", -1300, 660), facing, "A")
        sheet.wire(sheet.node("CameraVectorWS", -1300, 760), facing, "B")
        both = sheet.node("Abs", -900, 700)
        sheet.wire(facing, both)
        return sheet, both

    def glass(sheet, look):
        white = sheet.node("LinearInterpolate", -300, -120)
        sheet.wire(sheet.node("Constant3Vector", -560, -220, constant=ue.LinearColor(.1, .15, .14, 1)), white, "A")
        sheet.wire(sheet.node("Constant3Vector", -560, -80, constant=ue.LinearColor(.62, .7, .69, 1)), white, "B")
        sheet.wire(sheet.split(look, "r", -480, 60), white, "Alpha")
        sheet.output(white, prop.MP_BASE_COLOR)
        sheet.output(sheet.split(look, "g", -480, 180), prop.MP_OPACITY)
        sheet.output(sheet.node("Constant", -300, 280, r=.12), prop.MP_ROUGHNESS)
        sheet.output(sheet.node("Constant", -300, 340, r=.5), prop.MP_SPECULAR)
        graph.recompile_material(sheet.mat)
        return sheet.mat

    pane, facing = clear("M_FieldPane")
    look = pane.custom(-700, 100, PANE, "CMOT_FLOAT2", Local=pane.local(-400), Stage=pane.data(0, -260),
                       Hit=pane.pair(pane.data(1, -140), pane.data(2, -20), -900, -80),
                       Half=pane.pair(pane.data(3, 100, .7), pane.data(4, 220, .7), -900, 160),
                       Seed=pane.data(5, 340, 1.), Facing=facing)
    ready = [glass(pane, look)]

    shard, facing = clear("M_FieldShard")
    look = shard.custom(-700, 100, SHARD, "CMOT_FLOAT2", Local=shard.local(-200), Seed=shard.data(4, 0, 1.),
                        Facing=facing)
    ready.append(glass(shard, look))

    # Boards show the wood of the crates. Fruit has no grain and keeps its own colour.
    board = Sheet("M_FieldBoard")
    place = board.custom(-800, 260, "return float2(Local.y * .09f + Local.z * .02f + Seed * .37f, Local.x * .32f + Seed * .61f);",
                         "CMOT_FLOAT2", Local=board.local(260), Seed=board.data(4, 380, 1.))
    grain = board.node("TextureSample", -560, 260, texture=wood)
    board.wire(place, grain, "UVs")
    plain = board.node("LinearInterpolate", -300, 200)
    board.wire(board.node("Constant3Vector", -560, 80, constant=ue.LinearColor(1, 1, 1, 1)), plain, "A")
    board.wire(grain, plain, "B", "RGB")
    amount = board.node("Saturate", -560, 520)
    board.wire(board.data(3, 520, 1.), amount)
    board.wire(amount, plain, "Alpha")
    tint = board.pair(board.pair(board.data(0, -400, .5), board.data(1, -280, .5), -880, -340), board.data(2, -160, .5), -680, -240)
    color = board.node("Multiply", -120, 40)
    board.wire(tint, color, "A")
    board.wire(plain, color, "B")
    board.output(color, prop.MP_BASE_COLOR)
    board.output(board.node("Constant", -120, 160, r=.8), prop.MP_ROUGHNESS)
    board.output(board.node("Constant", -120, 220, r=.25), prop.MP_SPECULAR)
    graph.recompile_material(board.mat)
    ready.append(board.mat)

    scar = Sheet("M_FieldScar", instanced=False)
    scar.mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    scar.mat.set_editor_property("material_domain", ue.MaterialDomain.MD_DEFERRED_DECAL)
    rgb = scar.node("ComponentMask", -900, 0, r=True, g=True, b=True, a=False)
    scar.wire(scar.node("DecalColor", -1100, 0), rgb, out="RGB")
    look = scar.custom(-640, -60, SCAR, "CMOT_FLOAT4", UV=scar.node("TextureCoordinate", -900, -120), Look=rgb)
    paint = scar.node("ComponentMask", -380, -120, r=True, g=True, b=True, a=False)
    scar.wire(look, paint)
    scar.output(paint, prop.MP_BASE_COLOR)
    scar.output(scar.node("Constant", -380, -20, r=.95), prop.MP_ROUGHNESS)
    # Only on the wall itself, not on what crosses the projection. The same test as M_FieldImpacts.
    normal = scar.node("ComponentMask", -900, 300, r=True, g=True, b=True, a=False)
    scar.wire(scar.node("SceneTexture", -1150, 300, scene_texture_id=ue.SceneTextureId.PPI_WORLD_NORMAL), normal)
    dot = scar.node("DotProduct", -700, 340)
    scar.wire(normal, dot, "A")
    scar.wire(scar.node("ObjectOrientation", -900, 440), dot, "B")
    steep = scar.node("Multiply", -540, 340, const_b=-2.5)
    scar.wire(dot, steep, "A")
    bias = scar.node("Add", -400, 340, const_b=-1.25)
    scar.wire(steep, bias, "A")
    mask = scar.node("Saturate", -260, 340)
    scar.wire(bias, mask)
    fade = scar.node("Multiply", -260, 120)
    scar.wire(scar.split(look, "a", -420, 100), fade, "A")
    scar.wire(scar.node("DecalLifetimeOpacity", -420, 200), fade, "B")
    alpha = scar.node("Multiply", -100, 200)
    scar.wire(fade, alpha, "A")
    scar.wire(mask, alpha, "B")
    scar.output(alpha, prop.MP_OPACITY)
    graph.recompile_material(scar.mat)
    ready.append(scar.mat)

    if not editor.save_loaded_assets(ready, False):
        raise RuntimeError("Unable to save the breaking packages")
    ue.log(f"BREAKING READY {ROOT}")


if __name__ == "__main__":
    author()
