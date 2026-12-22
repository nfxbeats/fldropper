"""Read-only platform discovery; saved paths always take precedence."""
from __future__ import annotations

import os
import plistlib
import re
import sys
import stat
from dataclasses import dataclass
from pathlib import Path

from .catalog import CONTENT_LOCATIONS, ContentLocation, Location


@dataclass(frozen=True)
class Candidate:
    path: Path
    source: str
    shared_root: Path | None = None


def _check_ancestors(path: Path) -> None:
    for parent in (path, *path.parents):
        if parent.exists() or parent.is_symlink():
            info = parent.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise ValueError(f"Links/reparse points are not allowed: {parent}")


def _data_root(raw: str) -> Path | None:
    """Shared data is an Image-Line parent, while our routes use its FL Studio child."""
    base = Path(os.path.expandvars(raw.strip()))
    if not base.is_absolute():
        return None
    for path in (base / "FL Studio", base):
        try:
            if (path.is_dir() and (path / "Settings").is_dir() and
                    any((path / marker).is_dir() for marker in ("Presets", "Projects")) and
                    os.access(path, os.R_OK | os.X_OK)):
                return path
        except OSError:
            pass
    return None


def registry_candidates(registry=None, *, kind: str = "user_data") -> list[Candidate]:
    """Shared Paths first, then existing version keys. Never write the registry.

    `registry` permits testing without importing Windows APIs on other platforms.
    Version keys are enumerated, not tied to an assumed current version number.
    """
    if kind not in ("user_data", "fl_install"):
        raise ValueError(f"Unknown discovery kind: {kind}")
    if registry is None:
        if os.name != "nt":
            return []
        import winreg as registry

    hives = [("HKCU", registry.HKEY_CURRENT_USER), ("HKLM", registry.HKEY_LOCAL_MACHINE)]
    views = [("64-bit", registry.KEY_WOW64_64KEY), ("32-bit", registry.KEY_WOW64_32KEY)]
    found: list[Candidate] = []
    seen = set()

    def read(hive_name, hive, view_name, view, key_path):
        values = ("Shared data",) if kind == "user_data" else ("Install path", "FL Studio")
        for value_name in values:
            try:
                with registry.OpenKey(hive, key_path, 0, registry.KEY_READ | view) as key:
                    value, value_type = registry.QueryValueEx(key, value_name)
                if value_type not in (registry.REG_SZ, registry.REG_EXPAND_SZ) or not isinstance(value, str):
                    continue
                if kind == "user_data":
                    path = _data_root(value)
                else:
                    path = Path(os.path.expandvars(value.strip().strip('"')))
                    if value_name == "FL Studio":
                        if path.name.casefold() != "fl64.exe":
                            continue
                        path = path.parent
                    if not path.is_absolute():
                        continue
                    validate_root(path, "fl_install")
                if path is not None and (identity := str(path).casefold()) not in seen:
                    seen.add(identity)
                    shared_root = None
                    if kind == "user_data":
                        base = Path(os.path.expandvars(value.strip()))
                        if path == base / "FL Studio":
                            shared_root = base
                        elif path == base and path.name.casefold() == "fl studio":
                            shared_root = path.parent
                    found.append(Candidate(path, f"{hive_name}\\{key_path} · {value_name} · {view_name}", shared_root))
            except (OSError, ValueError):
                pass

    shared = r"Software\Image-Line\Shared\Paths"
    for hive_name, hive in hives:
        for view_name, view in views:
            read(hive_name, hive, view_name, view, shared)
    if found and kind == "user_data":
        return found

    parent = r"Software\Image-Line"
    for hive_name, hive in hives:
        for view_name, view in views:
            try:
                with registry.OpenKey(hive, parent, 0, registry.KEY_READ | view) as key:
                    versions = []
                    index = 0
                    while True:
                        try:
                            name = registry.EnumKey(key, index)
                            index += 1
                        except OSError:
                            break
                        if re.fullmatch(r"FL Studio \d+(?:\.\d+)*", name, re.IGNORECASE):
                            versions.append(name)
                for version in sorted(versions, key=str.casefold):
                    version_path = parent + "\\" + version
                    read(hive_name, hive, view_name, view, version_path)
                    # Only probe actual existing path/general branches, not invented values.
                    branches = []
                    try:
                        with registry.OpenKey(hive, version_path, 0, registry.KEY_READ | view) as key:
                            index = 0
                            while True:
                                try:
                                    name = registry.EnumKey(key, index)
                                    index += 1
                                except OSError:
                                    break
                                if name.casefold() in ("paths", "general"):
                                    branches.append(name)
                    except OSError:
                        continue
                    for branch in branches:
                        read(hive_name, hive, view_name, view, version_path + "\\" + branch)
            except OSError:
                continue
    return found


def validate_root(path: Path, kind: str) -> None:
    """Validate a configured folder, without requiring FL Studio executables.

    Manual roots are intentional copy locations on either platform. Discovery
    provides suggestions; destination containment is checked by transfers.
    """
    if not path.is_dir():
        raise ValueError(f"Folder does not exist: {path}")
    if not os.access(path, os.R_OK | os.X_OK):
        raise ValueError(f"Cannot read folder: {path}")


def documents_folder() -> Path | None:
    if os.name != "nt":
        return None
    return known_folder("FDD39AD0-238F-46AF-ADB4-6C85480369C7")


def known_folder(folder_id: str) -> Path | None:
    """Resolve a Windows Known Folder without creating it."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes
    import uuid

    class GUID(ctypes.Structure):
        _fields_ = [("data", ctypes.c_ubyte * 16)]

    guid = GUID.from_buffer_copy(uuid.UUID(folder_id).bytes_le)
    result = wintypes.LPWSTR()
    shell = ctypes.windll.shell32
    shell.SHGetKnownFolderPath.argtypes = [ctypes.POINTER(GUID), wintypes.DWORD,
                                         wintypes.HANDLE, ctypes.POINTER(wintypes.LPWSTR)]
    shell.SHGetKnownFolderPath.restype = ctypes.c_long
    if shell.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(result)) != 0:
        return None
    try:
        return Path(result.value)
    finally:
        ctypes.windll.ole32.CoTaskMemFree(ctypes.cast(result, ctypes.c_void_p))


def install_candidates(bases: list[Path] | None = None) -> list[Path]:
    if bases is None:
        bases = [Path(value) / "Image-Line" for key in ("ProgramFiles", "ProgramFiles(x86)")
                 if (value := os.environ.get(key))]
    candidates = set()
    for base in bases:
        try:
            for path in base.glob("FL Studio*"):
                try:
                    validate_root(path, "fl_install")
                    if (path / "FL64.exe").is_file() and (path / "Plugins").is_dir():
                        candidates.add(path)
                except (ValueError, OSError):
                    pass
        except OSError:
            pass
    return sorted(candidates, key=lambda p: str(p).casefold())


def installation_suggestions() -> list[Candidate]:
    if sys.platform == "darwin":
        return macos_installation_suggestions()
    candidates = registry_candidates(kind="fl_install") + [
        Candidate(path, "Conventional installation suggestion") for path in install_candidates()]
    unique = {}
    for candidate in candidates:
        unique.setdefault(str(candidate.path).casefold(), candidate)

    def version(candidate: Candidate):
        # Folder names identify a likely latest version, never proof of the active version.
        match = re.fullmatch(r"FL Studio[ -]*(\d+(?:\.\d+)*)", candidate.path.name, re.IGNORECASE)
        return tuple(int(n) for n in match[1].split(".")) if match else ()

    return sorted(unique.values(), key=lambda c: (version(c), str(c.path).casefold()), reverse=True)


def user_suggestions(*, include_registry: bool = True) -> list[Path]:
    if sys.platform == "darwin":
        path = Path.home() / "Documents/Image-Line/FL Studio"
        try:
            validate_root(path, "user_data")
            return [path]
        except (OSError, ValueError):
            return []
    registered = registry_candidates() if include_registry else []
    if registered:
        return [candidate.path for candidate in registered]
    docs = documents_folder()
    if docs is None:
        return []
    # Suggestions only: the active root must be confirmed against FL's File settings.
    return [p for p in (docs / "Image-Line" / "FL Studio", docs / "Image-Line") if p.is_dir()]


def _macos_version(value: str) -> tuple[int, ...]:
    """Compare numeric releases, including short (26) and year (2026) majors."""
    if not isinstance(value, str) or not re.fullmatch(r"\d+(?:\.\d+)*", value):
        return ()
    parts = [int(part) for part in value.split(".")]
    if 20 <= parts[0] < 100:
        parts[0] += 2000
    # 2026 and 2026.0 describe the same release.
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def macos_installation_suggestions(bases: list[Path] | None = None) -> list[Candidate]:
    """Return the newest verified bundle roots, retaining ties for user choice.

    Read bundle metadata without launching FL Studio. A missing/malformed plist,
    absent executable, or missing internal FL resource tree is not an install.
    Unversioned bundles remain choices only when no version can be identified.
    """
    if bases is None:
        bases = [Path("/Applications"), Path.home() / "Applications"]
    found: dict[str, tuple[tuple[int, ...], Candidate]] = {}
    for base in bases:
        try:
            bundles = list(base.glob("FL Studio*.app"))
        except OSError:
            continue
        for bundle in bundles:
            try:
                root = bundle / "Contents/Resources/FL"
                _check_ancestors(root)
                validate_root(root, "fl_install")
                with (bundle / "Contents/Info.plist").open("rb") as stream:
                    info = plistlib.load(stream)
                if not isinstance(info, dict):
                    continue
                executable = info.get("CFBundleExecutable")
                if (not isinstance(executable, str) or not executable or
                        Path(executable).name != executable or "/" in executable or "\\" in executable):
                    continue
                binary = bundle / "Contents/MacOS" / executable
                _check_ancestors(binary)
                if not binary.is_file() or not any((root / marker).is_dir() for marker in ("Plugins", "Data")):
                    continue
                version = _macos_version(info.get("CFBundleShortVersionString", ""))
                if not version:
                    match = re.fullmatch(r"FL Studio[ -]*(\d+(?:\.\d+)*)", bundle.stem, re.IGNORECASE)
                    version = _macos_version(match[1]) if match else ()
                label = ".".join(map(str, version)) if version else "unknown version"
                found.setdefault(str(root), (version, Candidate(root, f"macOS app bundle · {label}")))
            except (OSError, ValueError, plistlib.InvalidFileException):
                continue
    newest = max((version for version, _ in found.values()), default=())
    return sorted((candidate for version, candidate in found.values() if version == newest),
                  key=lambda c: str(c.path).casefold())


def root_candidates() -> list[tuple[str, Path, str]]:
    """All detected roots and their sources, in suggested order."""
    registered = registry_candidates() if sys.platform != "darwin" else []
    data = []
    if registered:
        for candidate in registered:
            data.append(("user_data", candidate.path, candidate.source))
            if candidate.shared_root is not None:
                data.append(("shared_data", candidate.shared_root, candidate.source))
    else:
        for path in user_suggestions(include_registry=False):
            if path.name.casefold() == "fl studio":
                data.append(("user_data", path, "Conventional Documents suggestion"))
                data.append(("shared_data", path.parent, "Conventional shared-data parent suggestion"))
            else:
                data.append(("shared_data", path, "Conventional Documents suggestion"))
    data.extend(("fl_install", c.path, c.source + " · newest identifiable folder version first")
                for c in installation_suggestions())
    return list(dict.fromkeys(data))


@dataclass(frozen=True)
class FLPaths:
    """Resolved roots and candidate choices. No folders are created."""

    fl_install: Path | None = None
    user_data: Path | None = None
    shared_data: Path | None = None
    candidates: tuple[tuple[str, Path, str], ...] = ()

    def resolve(self, location: ContentLocation) -> Path | None:
        """Return the expected path, even when the content folder is absent."""
        root = self.as_dict()[location.root]
        return root / location.relative_path if root is not None else None

    def as_dict(self) -> dict[str, Path | None]:
        return {"fl_install": self.fl_install, "user_data": self.user_data, "shared_data": self.shared_data}

    def location(self, id: str | Location) -> Path | None:
        """Resolve a Location constant or catalog ID. Unknown IDs raise KeyError."""
        for location in CONTENT_LOCATIONS:
            if location.id == id:
                return self.resolve(location)
        raise KeyError(f"Unknown location {id!r}. Use Location constants or search_locations().")

    def search_locations(self, query: str) -> dict[str, Path | None]:
        """Search location names, IDs, constants, plugin names, paths and extensions."""
        terms = re.findall(r"[\w]+", query.casefold().replace("_", " "))
        results = {}
        for location in CONTENT_LOCATIONS:
            description = " ".join((location.id, location.name, Location(location.id).name.replace("_", " "),
                                    location.relative_path, location.plugin or "", *location.extensions)).casefold()
            if all(term in description for term in terms):
                results[location.id] = self.resolve(location)
        return results

    def known_locations(self, *, extension: str | None = None, existing_only: bool = False) -> dict[str, Path | None]:
        """Return catalog paths by ID, optionally filtered by extension or existence."""
        suffix = "." + extension.lower().lstrip(".") if extension is not None else None
        results = {}
        for location in CONTENT_LOCATIONS:
            if suffix is not None and suffix not in location.extensions:
                continue
            path = self.resolve(location)
            if existing_only and (path is None or not path.is_dir()):
                continue
            results[location.id] = path
        return results

    def plugin_presets(self, name: str, *, kind: str | None = None) -> dict[str, Path | None]:
        """Find known preset folders by case-insensitive plugin name and category."""
        if kind not in (None, "generator", "effect"):
            raise ValueError("kind must be 'generator' or 'effect'")
        return {location.id: self.resolve(location) for location in CONTENT_LOCATIONS
                if location.plugin and name.casefold() in (location.plugin.casefold(), location.name.casefold())
                and (kind is None or kind == location.plugin_kind)}


def discover_roots(*, fl_install: str | Path | None = None,
                   user_data: str | Path | None = None,
                   shared_data: str | Path | None = None) -> FLPaths:
    """Use unambiguous discovered roots, with explicit absolute-path overrides.

    On macOS, discovery checks standard Documents and application locations.
    Pass a custom data location when FL Studio's File settings have been changed.
    """
    candidates = tuple(root_candidates())

    def unique(kind: str) -> Path | None:
        paths = {os.path.normcase(str(path)): path for key, path, _ in candidates if key == kind}
        return next(iter(paths.values())) if len(paths) == 1 else None

    def explicit(value: str | Path) -> Path:
        path = Path(value).expanduser()
        if not path.is_absolute():
            raise ValueError(f"Root must be absolute: {path}")
        return path

    install = explicit(fl_install) if fl_install is not None else unique("fl_install")
    if user_data is not None:
        user = explicit(user_data)
        shared = explicit(shared_data) if shared_data is not None else (
            user.parent if user.name.casefold() == "fl studio" else None)
    elif shared_data is not None:
        shared = explicit(shared_data)
        user = shared / "FL Studio"
    else:
        user, shared = unique("user_data"), unique("shared_data")
        if user is not None and shared is not None and user != shared / "FL Studio":
            shared = None
        if user is None and shared is not None and not any(key == "user_data" for key, _, _ in candidates) and (shared / "FL Studio").is_dir():
            user = shared / "FL Studio"
    return FLPaths(install, user, shared, candidates)
