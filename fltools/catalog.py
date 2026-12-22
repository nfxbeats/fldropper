"""Known FL Studio content locations relative to their respective roots.

Plugin-specific formats are declared separately from shared FST presets.
"""
from dataclasses import dataclass
from enum import Enum


class Location(str, Enum):
    """Public location IDs with descriptive, autocomplete-friendly names."""

    PIANO_ROLL_SCRIPTS = "piano"
    EDISON_AUDIO_SCRIPTS = "edison"
    MIDI_HARDWARE_SCRIPTS = "hardware"
    ZGE_PROJECTS = "zge"
    ZGE_HUD_FONTS = "zge-fonts"
    ZGE_VISUALIZER_PRESETS = "visualizer"
    CHANNEL_PRESETS = "channel-presets"
    CHANNEL_ENVELOPES = "channel-envelopes"
    MIXER_PRESETS = "mixer"
    GENERATOR_PRESETS = "generator"
    EFFECT_PRESETS = "effect"
    SCORES = "scores"
    AUTOGUN_PRESETS = "preset-autogun"
    DIRECTWAVE_PRESETS = "preset-directwave"
    FPC_PRESETS = "preset-fpc"
    HARMLESS_PRESETS = "preset-harmless"
    HARMOR_PRESETS = "preset-harmor"
    KEPLER_EXO_PRESETS = "preset-kepler-exo"
    MINISYNTH_PRESETS = "preset-minisynth"
    MORPHINE_PRESETS = "preset-morphine"
    OGUN_PRESETS = "preset-ogun"
    PATCHER_EFFECT_PRESETS = "preset-patcher"
    PATCHER_GENERATOR_PRESETS = "preset-patcher-generator"
    POIZONE_PRESETS = "preset-poizone"
    SAWER_PRESETS = "preset-sawer"
    SYTRUS_PRESETS = "preset-sytrus"
    TOXIC_BIOHAZARD_PRESETS = "preset-toxic-biohazard"
    TRANSISTOR_BASS_PRESETS = "preset-transistor-bass"
    WAVE_CANDY_PRESETS = "preset-wave-candy"
    OSC_3X_CHANNEL_PRESETS = "channel-3x-osc"
    SIMSYNTH_PRESETS = "preset-simsynth"
    FRUITY_CONVOLVER_PRESETS = "preset-fruity-convolver"
    VFX_SCRIPT_PRESETS = "preset-vfx-script"
    GROSS_BEAT_PRESETS = "preset-gross-beat"
    KEPLER_PRESETS = "preset-kepler"
    FLEX_PRESETS = "preset-flex"
    FRUITY_WRAPPER_PRESETS = "preset-fruity-wrapper"
    STRUM_GS_2_PRESETS = "preset-strum-gs-2"
    ALBINO3_PRESETS = "preset-albino3"
    PLUGIN_DATABASE_GENERATORS = "plugin-database-generators"
    PLUGIN_DATABASE_EFFECTS = "plugin-database-effects"

PLUGIN_PRESETS = (
    ("autogun", "Autogun", "Generators", "Autogun"),
    ("directwave", "DirectWave", "Generators", "DirectWave"),
    ("fpc", "FPC", "Generators", "FPC"),
    ("harmless", "Harmless", "Generators", "Harmless"),
    ("harmor", "Harmor", "Generators", "Harmor"),
    ("kepler-exo", "Kepler EXO", "Generators", "Kepler Exo"),
    ("minisynth", "MiniSynth", "Generators", "MiniSynth"),
    ("morphine", "Morphine", "Generators", "Morphine"),
    ("ogun", "Ogun", "Generators", "Ogun"),
    ("patcher", "Patcher (Effect)", "Effects", "Patcher"),
    ("patcher-generator", "Patcher (Generator)", "Generators", "Patcher"),
    ("poizone", "PoiZone", "Generators", "PoiZone"),
    ("sawer", "Sawer", "Generators", "Sawer"),
    ("sytrus", "Sytrus", "Generators", "Sytrus"),
    ("toxic-biohazard", "Toxic Biohazard", "Generators", "Toxic Biohazard"),
    ("transistor-bass", "Transistor Bass", "Generators", "Transistor Bass"),
    ("wave-candy", "Wave Candy", "Effects", "Wave Candy"),
)

CHANNEL_PRESETS = (("3x-osc", "3x Osc channel states", "Data/Patches/Channel presets/3x Osc"),)

PLUGIN_EXTENSIONS = {"morphine": (".fst", ".mrp"), "toxic-biohazard": (".fst", ".txd", ".tbio"),
                     "poizone": (".fst", ".fxp"), "sawer": (".fst", ".sawer")}
NATIVE_PRESET_PLUGINS = {ext: name for id, name, _, _ in PLUGIN_PRESETS
                         for ext in PLUGIN_EXTENSIONS.get(id, ()) if ext not in (".fst", ".fxp")}

# Measured from the user-identified PoiZone ABS Abysmal ARP.fxp sample.
FXP_PLUGIN_IDS = {b"SawW": ("PoiZone", "generator")}

# User-identified CracklePad.FXP uses H4M9; the installed Albino3 FST
# and Plugin Manager NFO both identify Albino3 64 as g7U0.
FXP_ID_ALIASES = {b"H4M9": b"g7U0"}


# Verified in installed FL Studio 2024/2025/2026 HUD Text.zgeproj:
# FontDir = FLPluginPath + "Effects/HUD/fonts/"; filter: "*.ttf;*.zfo".
HUD_FONT_PATH = "Plugins/Fruity/Effects/ZGameEditor Visualizer/Effects/HUD/fonts"

CATALOG_REVISION = 18


@dataclass(frozen=True)
class ContentLocation:
    id: str
    name: str
    root: str
    relative_path: str
    extensions: tuple[str, ...] = ()
    plugin: str | None = None
    plugin_kind: str | None = None


GENERAL_LOCATIONS = (
    ContentLocation("piano", "Piano Roll scripts", "user_data", "Settings/Piano roll scripts", (".pyscript", ".py")),
    ContentLocation("edison", "Edison audio scripts", "user_data", "Settings/Audio scripts", (".pyscript", ".py")),
    ContentLocation("hardware", "MIDI hardware scripts", "user_data", "Settings/Hardware", (".py",)),
    ContentLocation("zge", "ZGameEditor objects (.zgeproj)", "shared_data", "ZGameEditor Visualizer/Effects", (".zgeproj",)),
    ContentLocation("zge-fonts", "ZGameEditor HUD fonts", "fl_install", HUD_FONT_PATH, (".ttf", ".zfo")),
    ContentLocation("visualizer", "Visualizer plugin presets", "user_data", "Presets/Plugin presets/Effects/ZGameEditor Visualizer", (".fst",), "ZGameEditor Visualizer", "effect"),
    ContentLocation("channel-presets", "Channel presets", "user_data", "Presets/Channel presets", (".fst",)),
    ContentLocation("channel-envelopes", "Channel envelopes", "user_data", "Presets/Channel envelopes", (".chenv",)),
    ContentLocation("mixer", "Mixer presets", "user_data", "Presets/Mixer presets", (".fst",)),
    ContentLocation("generator", "Generator presets", "user_data", "Presets/Plugin presets/Generators", (".fst",)),
    ContentLocation("effect", "Effect presets", "user_data", "Presets/Plugin presets/Effects", (".fst",)),
    ContentLocation("scores", "Scores", "user_data", "Presets/Scores", (".fsc", ".mid", ".midi")),
)

PLUGIN_LOCATIONS = tuple(
    ContentLocation(f"preset-{id}", name, "user_data", f"Presets/Plugin presets/{category}/{folder}",
                    PLUGIN_EXTENSIONS.get(id, (".fst",)), name if folder != "Patcher" else folder,
                    "generator" if category == "Generators" else "effect")
    for id, name, category, folder in PLUGIN_PRESETS
)

CHANNEL_LOCATIONS = tuple(
    ContentLocation(f"channel-{id}", name, "fl_install", path, (".fst",), "3x Osc", "generator")
    for id, name, path in CHANNEL_PRESETS
)

# Additional known plugin folders shared with FL Dropper.
LEARNED_PLUGIN_LOCATIONS = tuple(
    ContentLocation(f"preset-{id}", name, "user_data", f"Presets/Plugin presets/{category}/{name}",
                    (".fst", ".fxp") if id == "albino3" else (".fst",),
                    name.removeprefix("Fruity Wrapper - "), "generator" if category == "Generators" else "effect")
    for id, name, category in (
        ("simsynth", "SimSynth", "Generators"),
        ("fruity-convolver", "Fruity Convolver", "Effects"),
        ("vfx-script", "VFX Script", "Effects"),
        ("gross-beat", "Gross Beat", "Effects"),
        ("kepler", "Kepler", "Generators"),
        ("flex", "FLEX", "Generators"),
        ("fruity-wrapper", "Fruity Wrapper", "Generators"),
        ("strum-gs-2", "Fruity Wrapper - Strum GS-2", "Generators"),
        ("albino3", "Fruity Wrapper - Albino3", "Generators"),
    )
)

DATABASE_LOCATIONS = (
    ContentLocation("plugin-database-generators", "Installed generators", "user_data", "Presets/Plugin database/Installed/Generators"),
    ContentLocation("plugin-database-effects", "Installed effects", "user_data", "Presets/Plugin database/Installed/Effects"),
)

CONTENT_LOCATIONS = GENERAL_LOCATIONS + PLUGIN_LOCATIONS + CHANNEL_LOCATIONS + LEARNED_PLUGIN_LOCATIONS + DATABASE_LOCATIONS
