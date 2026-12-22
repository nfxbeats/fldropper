# FL Dropper development notes

Installation and basic usage are in [README.md](README.md).

## Setup implementation

Setup creates the app’s `.venv` and installs dependencies from `pyproject.toml`; no `requirements.txt`, manual dependency installation, or environment activation is needed. It reuses a healthy `.venv` and automatically rebuilds one that is broken, missing pip, or uses an incompatible Python. Settings and other app files are preserved. Close FL Dropper before rerunning setup. Links or junctions inside `.venv` require manual removal.

Setup reuses a healthy `.venv` and automatically rebuilds an unusable one, preserving `config.json` and other app files. Close FL Dropper before rerunning setup. A `.venv` that is itself a symlink requires manual removal.

## Reusable FL Tools library

The `fltools` package contains the standard-library FST reader, Windows and
macOS root discovery, and a shared catalog of known content locations. It is
also independently installable with `python -m pip install ./fltools`.
See [FL Tools usage and examples](fltools/README.md). FL Dropper uses the same
discovery and built-in destination definitions while retaining its existing
configuration and compatibility imports.

## Reusable FST reader

`fltools/fst.py` reads FST identity metadata using only Python's standard library.
It has no PyFLP or Construct dependency and can also be copied as a standalone
module into another Python project. Its existing API remains unchanged:

```python
from pathlib import Path
from fltools import inspect_file

info = inspect_file(Path("My Preset.fst"))
if info.reason:
    print(info.reason)
else:
    name = info.hosted_plugin_name or info.plugin_name
    print(name, info.plugin_kind)
```

`inspect_bytes(data, file_size=None)` supports in-memory content and file prefixes;
when passing a prefix, supply the full file size. `read_plugin_name(path)` and
`plugin_name_from_bytes(data, file_size=None)` return the outer identity for
compatibility (for example, `Fruity Wrapper`). Use `hosted_plugin_name` for the
wrapped plugin's factory name. `display_name` / `channel_name` is a user label,
not plugin identity. A nonempty `reason` means identification was incomplete or
the format was unsupported; partial metadata can still be present.

The reader supports channel (0x20), plugin (0x30), and mixer (0x40) containers.
Outer event 201 holds the plugin identity; event 203 holds its display label.
Text is ASCII before FL 11.5 and UTF-16LE thereafter. Wrapper event 212 has
16-bit little-endian flags at offset 16; bit 4 identifies a generator. Hosted
event 213 starts with a 32-bit marker (8, 10, or 12), followed by records with
32-bit IDs and 64-bit lengths. Record 54 holds a UTF-8 factory name and record
51 can hold a four-byte VST2 ID. Unknown records are skipped by length.
These layouts are community documented; see the
[container documentation](https://pyflp.readthedocs.io/en/latest/architecture/flp-format.html),
[preset types](https://pyflp.readthedocs.io/en/latest/reference/project.html), and
[wrapper metadata definitions](https://github.com/demberto/PyFLP/blob/master/pyflp/plugin.py).
The reader implements these fields directly without importing PyFLP code.

File reads are bounded to the first 64 KiB. Hosted names after a large state
record may be unavailable. The reader never searches plugin state for names,
loads plugins, or assumes a renamed channel is the factory identity. Mixer
presets return the routing label `Mixer preset`, not the names of contained
effects. Plugin parameters and nested Patcher contents are outside its scope.
Generated fixtures cover encodings, native and hosted identities, categories,
VST2 IDs, malformed records, prefix limits, and import without site packages.
Validation also read all 61 FST fixtures from PyFLP's public test assets,
identifying their channel, mixer, native-plugin, and hosted-plugin metadata
without importing PyFLP. These samples do not establish coverage of every
FL Studio version or plugin.

## Preset detection and routing

**ZGameEditor HUD fonts** accepts `.ttf` and `.zfo`, relative to FL Studio Install Folder at `Plugins/Fruity/Effects/ZGameEditor Visualizer/Effects/HUD/fonts`. Verified read-only on Windows against installed FL Studio 2024, 2025, and 2026: the folder contains both formats, and `HUD Text.zgeproj` assigns `FontDir = FLPluginPath + "Effects/HUD/fonts/"` (or the backslash equivalent) and enumerates `*.ttf;*.zfo`. Image-Line's [ZGE font-folder discussion](https://forum.image-line.com/viewtopic.php?t=336559) confirms a separate HUD font folder; the exact path and filter were verified from the installed effect source. `.otf` and macOS font loading remain unverified. Catalog revision 18 adds the destination once for existing configurations without replacing user edits. The configured installation root supplies the selected version; no machine-specific path is shipped. Font loading inside FL Studio has not been manually tested.

The generic **Generator presets** and **Effect presets** destinations default to `Presets/Plugin presets/Generators` and `Presets/Plugin presets/Effects` inside User Data Folder.

For wrapped plugins, the factory plugin name from VST metadata is used automatically. For example, Strum GS-2 uses `Generators/Fruity Wrapper - Strum GS-2` even if its channel was renamed to `Gtr Lead1`. The channel label appears separately in details. If the factory name is unavailable, choose a previously used plugin name or type one; the channel label is never assumed to be the plugin identity. Wrapped-plugin folder names always use **Fruity Wrapper - <plugin name>**. You choose Generator or Effect when the file does not identify its category. Named locations are remembered for future imports.

Patcher presets are identified as **Effect** or **Generator** and go to their respective `Effects/Patcher` or `Generators/Patcher` preset folders. Both destinations appear in Settings. If a preset does not include enough information to identify its type, you choose the destination.

FPC kits use `Presets/Plugin presets/Generators/FPC` inside User Data Folder. The preset and its accompanying samples are copied together into the kit folder.

Morphine presets in either `.fst` or native `.mrp` format use the same destination: `Presets/Plugin presets/Generators/Morphine` inside User Data Folder.

Sampler channel-state `.fst` files with an empty internal plugin identity use `Presets/Channel presets` inside User Data Folder.

Channel envelope `.chenv` files use `Presets/Channel envelopes` inside User Data Folder.

Mixer-track `.fst` presets are recognized by their mixer-state header and copied to `Presets/Mixer presets` inside User Data Folder, including folder and ZIP imports.

Sawer presets in `.fst` or `.sawer` format use `Presets/Plugin presets/Generators/Sawer` inside User Data Folder.

Toxic Biohazard presets in `.fst`, `.txd`, or `.tbio` format use `Presets/Plugin presets/Generators/Toxic Biohazard` inside User Data Folder.

FXP imports look up the embedded VST2 plugin ID in the FST files under your configured User Data folder’s `Presets/Plugin database/Installed/Generators` and `Effects`. The matching FST supplies the plugin identity and category; its Plugin Manager `.nfo` name (or database FST filename) supplies the destination name, using the normal `Fruity Wrapper - <plugin name>` destination. No plugin is loaded or executed. Missing or conflicting matches fail with a message; scan the plugin in FL Studio Plugin Manager before retrying. Verified native-plugin IDs, such as PoiZone’s `SawW`, can also match their installed native FST, which has no VST ID. This applies to loose FXPs and FXPs inside folders or ZIPs. If a package contains an unmatched FXP, that package fails inspection before copying.

The supplied Albino CracklePad FXP uses ID `H4M9` and an omitted outer size. FL Dropper checks its exact inner chunk length and, if no direct match exists, looks up installed Albino ID `g7U0`. A matching installed FST is still required; this alias comes from the user-identified sample and local Albino metadata.

H2P presets are identified by their embedded `#AM` product name and matched to an installed-plugin FST, including VST3 entries. The FST supplies the identity and category, and the Plugin Manager name supplies the normal `Fruity Wrapper - <plugin name>` destination. Missing or conflicting matches stop the import with a message. Loose files, folders, and ZIPs are supported; source files remain unchanged. H2P is shared by multiple u-he plugins, so the extension alone does not imply Diva. See [u-he’s Diva user guide](https://u-he.com/downloads/manuals/plugins/diva/Diva-user-guide.pdf).


FST headers distinguish **channel states** from **plugin presets**. **3x Osc channel states** are an exception to the User Data preference: they go to `Data/Patches/Channel presets/3x Osc` inside FL Studio Install Folder. The detected channel-state type appears in the highlighted filename and import details. Installation-folder permissions may prevent copying; the app reports the failing path.

When a new plugin is recognized, FL Dropper looks for its folder in User Data first. A single matching user-data folder is remembered automatically. Otherwise, the location dialog defaults to a User Data folder, offering to create it even if a matching installation folder already exists. You can explicitly choose an installation folder or browse elsewhere. New destinations in Settings also default to User Data.

## Structured packages and scripts

### Folders and ZIP files

- In **Auto Detect**, `.fst` presets are grouped by plugin, including presets in subfolders. Companion files such as samples and images are copied with each plugin group, keeping their relative paths.
- Each destination receives a folder named after the dropped folder or ZIP archive. If a ZIP already has one enclosing folder containing everything, that folder is reused without adding a second ZIP-name folder.
- To keep a package together in one place, select a destination before dropping it. For a general mixed package, use a custom destination that accepts any file.
- ZIP archives containing an FL Studio project offer **Keep ZIP as file**. Nested ZIP archives are not unpacked automatically.

### Scripts and helper files

Auto Detect reads script imports without running them:

| Script type | Recognized by | Destination inside User Data Folder |
| --- | --- | --- |
| [Piano Roll](https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/) | A `.pyscript` importing `flpianoroll`, directly or through a supplied helper | `Settings/Piano roll scripts` |
| [Edison / Slicex](https://il-group.github.io/FL-Studio-API-Stubs/edison_scripting/) | A `.pyscript` importing `enveditor`, directly or through a supplied helper | `Settings/Audio scripts` |
| [MIDI hardware](https://il-group.github.io/FL-Studio-API-Stubs/midi_controller_scripting/script_files/) | A `device_*.py` entry point | `Settings/Hardware/<script folder>` |

Drop the complete script folder or ZIP to include its `.py` helpers and resources. Script packages stay together, preserving internal paths. If you drop loose script files together from the same folder, only those selected files are grouped and copied; other files beside them are not included automatically.

Unidentified scripts, helpers without an entry point, and packages containing different script types require a destination choice. Import separate script folders individually when they need different destinations. Review dependency notes in the import summary or the Details dialog; external and dynamic imports cannot be fully verified.

Hardware entry points must be directly inside their controller folder. ZIPs with a single enclosing controller folder are handled automatically. For deeper nesting or multiple controller folders, extract the ZIP and drop each folder containing `device_*.py`. FL Dropper flags these deeper layouts rather than automatically installing them at the wrong depth.

### Scores and MIDI

`.fsc`, `.mid`, and `.midi` files use **Scores**, which defaults to `Presets/Scores` inside your FL Studio User Data Folder. If Scores has subfolders, an import asks which folder to use. Choose the Scores root, an existing subfolder, or enter a new subfolder name to create it. The choice applies to all scores in that import. With no existing subfolders, scores copy directly into Scores. Folder and ZIP imports preserve their package structure inside the chosen location.

## Your settings

Folders, custom destinations, and preferences are saved in **config.json in the app folder**, beside `run.bat` and `setup.command`. Each copy of FL Dropper has its own settings. FL Tools supplies the built-in destinations directly; no `defaults.json` template is needed. Install, Shared User Data, and User Data root paths start blank and are detected on that computer. On launch, newly introduced built-in destinations are added to existing settings without replacing custom folders, edited destinations, disabled entries, or preferences. Once a built-in destination has been offered, deleting it keeps it deleted. Personal plugin-name history starts empty and is saved as you use the app.

To reset a copy, close the app and rename its `config.json` as a backup. To move your settings to another copy, copy that file. **Settings → Advanced → Open configuration** opens the configuration file after it has been saved. Keep the app in a writable folder.

Settings from older versions stored under your user profile are not imported automatically. To keep them, copy the old `config.json` into the app folder before launching.

First-install destinations come from the shared FL Tools catalog, with blank root paths and no shipped `defaults.json`. `config.load` runs legacy catalog migrations, then adds missing defaults whose IDs have not previously been offered. `known_default_destinations` records offered IDs so user deletions survive subsequent launches. Existing IDs retain their paths, names, extensions, flags, and metadata; older learned plugin routes with random IDs are matched by name or plugin tag without replacing them. New configuration is persisted by the normal UI atomic-save path. `example-config.json` remains an optional legacy configuration example and is not loaded automatically. Personal plugin-name history is no longer seeded from a developer snapshot.

## Checking macOS setup without a Mac

A manually triggered **macOS test** workflow is included in `.github/workflows/macos-test.yaml`. After pushing the repository to GitHub, open **Actions → macOS test → Run workflow**. It uses a real GitHub-hosted macOS runner to install dependencies, rebuild a broken environment, verify reuse and config preservation, and create a Qt window offscreen. No FL Studio installation is required. [GitHub-hosted runners](https://docs.github.com/en/actions/how-tos/manage-runners/github-hosted-runners/use-github-hosted-runners).

The workflow has not been run from this Windows development machine. It tests setup using preinstalled Python, not Homebrew installation on a clean Mac or the interactive Python installer. Finder launching, macOS permission dialogs, FL Studio paths, and actual imports still need a Mac user to verify. Windows shell simulations cannot establish macOS compatibility.

## Compact interface

The main window keeps a fixed size and shows the destination selector, drop area, and status. Filename, progress, Cancel, Open folder, and Details controls appear when relevant. Details opens a separate, resizable dialog; opening a result folder uses the last completed import target even if the destination selection changes. Settings has Folders, Destinations, and Advanced tabs. Destination search filters names, extensions, and resolved paths. Plugin folders added in Settings remain pending until Save; Cancel discards them. The destination dropdown includes a Manage destinations action that restores the prior selection before opening Settings.
