# FL Tools

A reusable Python library for FL Studio preset metadata and filesystem locations.
It uses only the standard library and works independently of FL Dropper.

Install from the FL Dropper checkout with `python -m pip install ./fltools`,
or copy this entire `fltools` directory into another project's source directory.

## Discover folders

```python
from fltools import discover_roots

paths = discover_roots()
print(paths.fl_install)
print(paths.user_data)
print(paths.shared_data)
print(paths.candidates)  # available choices and sources
```

On Windows, discovery checks Image-Line's registry settings, the Windows
Documents known folder, and conventional installation directories. On macOS,
it checks application bundles and the standard Documents/Image-Line folders.
The install root on macOS points to the app bundle's `Contents/Resources/FL`.
Multiple plausible roots are presented as candidates and the corresponding
root is `None` until you choose one. Mac discovery of custom user-data settings
requires an explicit override. For example:

```python
paths = discover_roots(shared_data="/Volumes/Music/Image-Line")
# user_data is now /Volumes/Music/Image-Line/FL Studio
```

`fl_install`, `user_data`, and `shared_data` can each be overridden with an
absolute path. Folder discovery is read-only. Explicit paths can be planned
folders that do not exist yet.

## Content locations

Use the `Location` enum to get suggestions from your IDE as you type
`Location.`. All catalog entries have a descriptive constant. The original
string IDs are also accepted.

```python
from fltools import Location

print(paths.location(Location.ZGE_PROJECTS))
print(paths.location(Location.ZGE_HUD_FONTS))
print(paths.location(Location.ZGE_VISUALIZER_PRESETS))
print(paths.location(Location.SYTRUS_PRESETS))
print(paths.location(Location.MIXER_PRESETS))
print(paths.plugin_presets("Patcher", kind="effect"))
print(paths.search_locations("zge"))
print(paths.known_locations(extension=".zgeproj"))
print(paths.known_locations(existing_only=True))
```

List every supported constant and its underlying string ID with:

```python
for location in Location:
    print(location.name, location.value)
```

### Find a destination for a file

For example, save this as `find_destination.py` and run
`python find_destination.py "My Visualizer.zgeproj"`:

```python
import sys
from pathlib import Path
from fltools import discover_roots

file = Path(sys.argv[1])
paths = discover_roots()
matches = paths.known_locations(extension=file.suffix)

if file.suffix.casefold() == ".fxp":
    from fltools import lookup_fxp
    try:
        print(lookup_fxp(file, paths).destination / file.name)
    except ValueError as error:
        print(error)
elif file.suffix.casefold() in {".fst", ".h2p"}:
    print("Identify the plugin from the file's metadata before choosing a destination.")
elif len(matches) == 1:
    destination = next(iter(matches.values()))
    if destination is None:
        print("The required FL Studio folder could not be detected.")
    else:
        print(destination / file.name)
elif matches:
    for location_id, destination in matches.items():
        print(location_id, destination)
else:
    print("No known destination for", file.suffix)
```

A `.zgeproj` file maps to `ZGameEditor Visualizer/Effects` beneath the shared
Image-Line data folder. Shared plugin preset extensions such as `.fst` and
`.fxp` require identification from the file itself, even if the catalog
contains just one candidate for the extension. FL Tools includes FXP
identification through the installed plugin database, and FST metadata
inspection. This example returns the destination without copying the file.

Paths are expected locations, even when their subfolders do not exist yet.
An unresolved root produces `None`. Unknown location IDs raise `KeyError`.
Plugin lookup returns a dictionary of matching catalog IDs and paths, including
multiple entries where appropriate (such as Patcher generator and effect).
The shared `CONTENT_LOCATIONS` catalog exposes each entry's ID, name, root,
relative path, extensions and applicable plugin category. It covers the known
FL Dropper destinations, including its additional known plugin folders and the
installed-plugin database. User-selected samples and project organization
folders are configured separately by the calling application.

## Read FST metadata

```python
from pathlib import Path
from fltools import inspect_file

info = inspect_file(Path("My Preset.fst"))
if not info.reason:
    print(info.hosted_plugin_name or info.plugin_name)
    print(info.plugin_kind)
```

The FST reader supports native and hosted plugin names, channel names, mixer
container identification and VST2 IDs. Metadata inspection is bounded to the
first 64 KiB. It does not load plugins or decode their parameter state.

## Read and identify FXP presets

```python
from fltools import inspect_fxp, lookup_fxp

header = inspect_fxp("My Preset.fxp")
print(header.plugin_id, header.preset_name)

try:
    match = lookup_fxp("My Preset.fxp")  # optionally pass discovered paths
    print(match.plugin_name, match.plugin_kind)
    print(match.destination)
except ValueError as error:
    print(error)
```

The reader inspects only the header of single-program VST2 FXP presets,
including parameter-based and opaque-state formats. A valid header can
contain an unknown plugin ID; `lookup_fxp` matches that ID against the FST
metadata in the installed-plugin database and uses the Plugin Manager name
for the suggested default folder. If a matching plugin is missing or the
identity is ambiguous, lookup raises `ValueError`. Scan the plugin in FL Studio
Plugin Manager if it is installed but missing from the database.

This feature reuses FL Dropper's existing FXP implementation. The public
[demberto/fxp format reference](https://github.com/demberto/fxp), which identifies
the VST2 SDK as its source, was consulted for the format and a sample preset.
FL Tools does not incorporate or depend on that project's implementation.
