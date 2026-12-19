"""Single source of hard rules and constants for RGVFX (stdlib only)."""

FPS = 30
IMPACT_MAX_FRACTION = 0.25

# Typical total duration per branch (seconds) and playback style.
BRANCHES = {
    "slash": {"duration_s": (0.3, 0.6), "loop": "one_shot"},
    "projectile": {"duration_s": (0.3, 2.0), "loop": "mixed"},
    "aoe": {"duration_s": (0.5, 3.0), "loop": "mixed"},
    "aura": {"duration_s": (1.0, 3.0), "loop": "loop"},
    "explosion": {"duration_s": (0.6, 2.5), "loop": "one_shot"},
    "beam": {"duration_s": (0.3, 3.0), "loop": "mixed"},
    "summon": {"duration_s": (0.5, 4.0), "loop": "mixed"},
    "heal": {"duration_s": (0.6, 1.5), "loop": "one_shot"},
    "ambience": {"duration_s": (1.0, 10.0), "loop": "loop"},
    "ui_screen": {"duration_s": (0.1, 0.5), "loop": "mixed"},
    "hit_spark": {"duration_s": (0.15, 0.4), "loop": "one_shot"},
    "death_dissolve": {"duration_s": (0.6, 2.0), "loop": "one_shot"},
}

# Intensity tiers: layer range, max emitters, max lights, max particles alive.
TIERS = {
    1: {"layers": (2, 3), "max_emitters": 3, "max_lights": 0, "max_alive": 40},
    2: {"layers": (4, 5), "max_emitters": 5, "max_lights": 0, "max_alive": 80},
    3: {"layers": (6, 8), "max_emitters": 8, "max_lights": 1, "max_alive": 150},
    4: {"layers": (9, 14), "max_emitters": 12, "max_lights": 2, "max_alive": 250},
    5: {"layers": (15, 24), "max_emitters": 20, "max_lights": 3, "max_alive": 400},
}

ROLES = {"telegraph", "payoff", "state", "feedback", "ambience"}
ELEMENTS = {"fire", "ice", "lightning", "poison", "water", "earth", "wind", "holy",
            "shadow", "arcane", "nature", "tech", "neutral"}
STYLES = {"stylized_toon", "anime", "semi_real", "realistic", "pixel", "low_poly"}
PHASES = ("telegraph", "anticipation", "impact", "sustain", "dissipation")
# Pure #FFFFFF is the loudest value: below this tier only the primary layer and
# a flash (particle Lifetime at most FLASH_MAX_S, about 3 frames) may use it.
WHITE_MIN_TIER = 4
FLASH_MAX_S = 0.12
LAYER_ROLES = {"core", "body", "glow", "secondary", "smoke", "shockwave", "decal",
               "light", "camera", "telegraph", "trail", "beam"}
SOURCES = {"roblox_native", "blender_flipbook", "blender_mesh", "ae_flipbook", "ae_texture"}
ROBLOX_CLASSES = {"ParticleEmitter", "Beam", "Trail", "PointLight", "MeshPart", "CameraShake",
                  "ScreenFx", "CameraShot"}

# Full-screen response layers (roblox.class "ScreenFx"). Limits follow the photosensitivity
# guideline of at most three flashes in any one second.
SCREEN_FX = {
    "kinds": {"impact_frame", "flash", "grade", "fov_punch", "overlay"},
    "overlay_flash_max_f": 4,       # an overlay this short counts as a flash
    "flash_kinds": {"impact_frame", "flash"},
    "styles": {"white", "black", "ink", "ink_inverse"},
    "min_tier": 4,
    "max_impact_frame_f": 4,
    "max_flashes_per_second": 3,
    "max_fov_delta": 30,
}

# Camera-role classes carry no visible instance. They do not count toward the tier's layer
# budget; a spec may hold at most this many of them.
CAMERA_CLASSES = {"CameraShake", "ScreenFx", "CameraShot"}
MAX_CAMERA_LAYERS = 10
CAMERA_SHOT = {"min_tier": 4, "eases": {"linear", "in", "out", "inout"}, "fov": (10, 120)}

# Timeline events: named markers the Play module reports to the game (damage, an
# animation cue, a sound). The effect itself never deals damage or moves a character.
EVENT_KINDS = {"hit", "anim", "sound", "custom"}
MAX_EVENTS = 24
EVENT_NAME_RE = r"^[a-z0-9_]{1,32}$"

# texture.recipe is required for these sources and must come from the matching set.
BLENDER_RECIPES = {"slash_arc", "shockwave_ring", "glow_orb", "spark_streak",
                   "star_flash", "erosion_puff",
                   # toon and tiling recipes (see references/recipes.md)
                   "ring_toon", "glint", "impact_splat", "toon_smoke", "toon_fire",
                   "lightning", "ground_crack", "magic_circle", "aura_loop", "ripple_loop",
                   "scorch", "trail_fire", "tile_streaks", "tile_bands", "tile_caustic",
                   "lightning_tile", "speed_lines"}
AE_RECIPES = {"hitspark", "glow_grade", "cel_finish", "sheet_comp"}
# After Effects recipes that finish frames Blender rendered: texture.base names the
# Blender recipe that draws the shape. Required for cel_finish; glow_grade defaults to glow_orb.
AE_FINISH_RECIPES = {"glow_grade", "cel_finish"}
AE_BASE_REQUIRED = {"cel_finish"}
# Meshes vfx-build makes in Blender (recipes/blender/rgvfx_mesh.py), exported as FBX
# for a MeshPart. U runs along the flow (swing, travel, scroll), V across it.
MESH_RECIPES = {"slash_arc", "ring", "ring_radial", "dome", "spike", "tornado",
                "helix_ribbon", "shard"}
# roblox.motion on a MeshPart: pose A to pose B over the layer's dur_f.
MESH_MOTION = {"scale_from": (0.0, 10.0), "scale_to": (0.0, 10.0),
               "spin_deg": (-1080.0, 1080.0), "fade_out": (0.0, 1.0)}
MESH_EASES = {"out_cubic", "out_quint", "linear"}

RECIPES_BY_SOURCE = {
    "blender_flipbook": BLENDER_RECIPES,
    "ae_flipbook": AE_RECIPES,
    "ae_texture": AE_RECIPES,
}

BLENDS = {"additive", "alpha"}
SHAKES = {"none", "micro", "light", "medium", "heavy"}
TEXTURE_BGS = {"black", "rgba"}
FLIPBOOK_MODES = {"OneShot", "Loop", "PingPong", "Random"}

ROBLOX = {
    "max_lifetime": 20,
    "max_rate_pc": 400,
    "max_rate_mobile": 100,
    "max_keypoints": 20,
    "max_texture_px": 1024,
    "grids": {"1x1": 1, "2x2": 2, "4x4": 4, "8x8": 8},
    "max_flipbook_fps": 30,
}

# What vfx-build can construct in v1.
BUILD_SCOPE = {"branches": {"slash", "projectile", "aoe", "aura", "hit_spark",
                            "explosion", "heal", "beam"}, "max_tier": 4}
# roblox.at: where along the effect's length (its X axis) a point layer sits.
LAYER_AT = {"center", "start", "end"}
LAYER_AT_CLASSES = {"ParticleEmitter", "PointLight"}

PATCH_ID_RE = r"^(U|B|R|BL|AE)\d{2}$"
ID_RE = r"^[a-z0-9_]{3,48}$"
HEX_RE = r"^#[0-9A-Fa-f]{6}$"

DEVICES = {"desktop", "mobile", "console"}
