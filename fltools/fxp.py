"""Bounded VST2 FXP identity inspection; never loads or decodes plugin state."""
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
import struct
import stat

from .fst import FstMetadata, inspect_file as inspect_fst
from .paths import FLPaths, discover_roots

from .catalog import FXP_PLUGIN_IDS, FXP_ID_ALIASES, Location

HEADER_BYTES = 60


@dataclass(frozen=True)
class FxpMetadata:
    plugin_name: str | None = None
    plugin_kind: str | None = None
    plugin_id: str | None = None
    preset_name: str | None = None
    reason: str = ""


def inspect_bytes(data: bytes, file_size: int | None = None) -> FxpMetadata:
    size = len(data) if file_size is None else file_size
    if len(data) < 56 or size < 56 or data[:4] != b"CcnK":
        return FxpMetadata(reason="Missing or truncated FXP header")
    magic = data[8:12]
    if magic not in (b"FPCh", b"FxCk"):
        return FxpMetadata(reason="Not a single-program FXP format")
    plugin_id = data[16:20]
    known = FXP_PLUGIN_IDS.get(plugin_id)
    declared = struct.unpack_from(">I", data, 4)[0]
    # The supplied PoiZone file counts the size field itself (size - 4),
    # whereas standard FXP excludes both the magic and size fields (size - 8).
    # CracklePad.FXP omits the outer size but supplies an exact chunk size.
    omitted_size = declared == 0 and magic == b"FPCh" and plugin_id in FXP_ID_ALIASES
    # The public Serum fixture counts the entire file. Its inner chunk size
    # still has to match exactly, as checked below.
    whole_file_size = magic == b"FPCh" and declared == size
    if declared != size - 8 and not (known and declared == size - 4) and not omitted_size and not whole_file_size:
        return FxpMetadata(reason="FXP declared length does not match file size")
    if struct.unpack_from(">I", data, 12)[0] != 1:
        return FxpMetadata(reason="Unsupported FXP format version")
    if magic == b"FPCh":
        if len(data) < 60 or size < 60 or struct.unpack_from(">I", data, 56)[0] != size - 60:
            return FxpMetadata(reason="FXP chunk length does not match file size")
    elif 56 + 4 * struct.unpack_from(">I", data, 24)[0] != size:
        return FxpMetadata(reason="FXP parameter count does not match file size")
    preset_name = data[28:56].split(b"\0", 1)[0].decode("latin-1")
    return FxpMetadata(known[0] if known else None, known[1] if known else None,
                       plugin_id.decode("latin-1"), preset_name,
                       "" if known else "Unrecognized FXP plugin ID")


def inspect_file(path: str | Path) -> FxpMetadata:
    try:
        with Path(path).open("rb") as stream:
            size = stream.seek(0, 2)
            stream.seek(0)
            return inspect_bytes(stream.read(HEADER_BYTES), size)
    except OSError as exc:
        return FxpMetadata(reason=f"Cannot read FXP file: {exc}")


def _product_key(name: str) -> str:
    # u-he's observed VST3 factory name is "Diva(x64)" while H2P declares
    # "Diva". Remove only a terminal architecture tag, never arbitrary suffixes.
    import re
    return re.sub(r"\s*\(x(?:64|86)\)$", "", name, flags=re.I).strip().casefold()


class LookupCancelled(Exception):
    """The caller cancelled an installed-plugin search."""


def _is_link(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def _database_name(path: Path) -> str:
    """Plugin Manager's name, never the renameable channel label in the FST."""
    nfo = path.with_suffix(".nfo")
    if nfo.is_file() and not _is_link(nfo):
        with nfo.open("rb") as stream:
            text = stream.read(64 * 1024).decode("utf-8-sig", errors="replace")
        for line in text.splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip().casefold() == "ps_name":
                value = value.strip()
                if value and len(value) <= 256 and all(c.isprintable() for c in value):
                    return value
    return path.stem


class InstalledPluginLookup:
    """Lazily index verified FST identity metadata once per import batch."""

    def __init__(self, user_data: Path | None, cancel=None):
        self.root = user_data / "Presets/Plugin database/Installed" if user_data else None
        self.cancel = cancel
        self.entries = None
        self.names = {}
        self.native_entries = {}

    def _check_cancel(self):
        if self.cancel and self.cancel.is_set():
            raise LookupCancelled()

    def _build(self):
        if self.entries is None:
            import os
            entries, names, native_entries = {}, {}, {}
            if self.root and self.root.is_dir():
                for category, kind in (("Generators", "generator"), ("Effects", "effect")):
                    base = self.root / category
                    if not base.is_dir() or _is_link(base):
                        continue
                    for folder, dirs, files in os.walk(base, followlinks=False):
                        dirs[:] = sorted(d for d in dirs if not _is_link(Path(folder) / d))
                        for filename in sorted(files):
                            self._check_cancel()
                            path = Path(folder) / filename
                            if path.suffix.casefold() != ".fst" or _is_link(path):
                                continue
                            info = inspect_fst(path)
                            if (info.plugin_name and not info.hosted_plugin_name and not info.reason
                                    and info.fst_type == "plugin" and info.plugin_name.casefold() not in ("fruity wrapper", "fruit wrapper")):
                                native_entries.setdefault(info.plugin_name.casefold(), []).append((path, info, kind))
                            if info.plugin_name and info.hosted_plugin_name and not info.reason:
                                entry = (path, info, kind)
                                names.setdefault(_product_key(info.hosted_plugin_name), []).append(entry)
                                if info.vst2_id is not None:
                                    entries.setdefault(info.vst2_id, []).append(entry)
            self.entries, self.names, self.native_entries = entries, names, native_entries

    def resolve(self, metadata: FxpMetadata) -> FstMetadata:
        if not metadata.plugin_id:
            raise ValueError(metadata.reason or "Invalid FXP header")
        self._build()
        ident = int.from_bytes(metadata.plugin_id.encode("latin-1"), "big")
        matches = self.entries.get(ident, [])
        if not matches:
            alias = FXP_ID_ALIASES.get(metadata.plugin_id.encode("latin-1"))
            if alias:
                ident = int.from_bytes(alias, "big")
                matches = self.entries.get(ident, [])
        if not matches:
            # Native FL plugins do not store a VST ID. Only bridge IDs already
            # verified in our catalog, requiring the matching native database FST.
            known = FXP_PLUGIN_IDS.get(metadata.plugin_id.encode("latin-1"))
            native = self.native_entries.get(known[0].casefold(), []) if known else []
            native = [(path, info, kind) for path, info, kind in native if kind == known[1]]
            if native:
                path, _, kind = native[0]
                info = inspect_fst(path)
                if info.reason or info.plugin_name != known[0] or info.fst_type != "plugin" or info.hosted_plugin_name:
                    raise ValueError(f"Matched native plugin FST could not be read: {path}")
                from dataclasses import replace
                return replace(info, plugin_kind=kind, database_name=_database_name(path))
        if not matches:
            raise ValueError(f"No installed-plugin FST matches FXP ID 0x{ident:08X}. Scan the plugin in FL Studio Plugin Manager and try again.")
        identities = {(info.hosted_plugin_name.casefold(), kind) for _, info, kind in matches}
        if len(identities) != 1:
            raise ValueError(f"Multiple installed plugins match FXP ID 0x{ident:08X}; import cannot determine a unique plugin.")
        path, info, kind = matches[0]
        # Read the matched FST again to use its current routing metadata.
        from dataclasses import replace
        info = inspect_fst(path)
        if info.vst2_id != ident or not info.hosted_plugin_name or info.reason:
            raise ValueError(f"Matched plugin FST could not be read: {path}")
        return replace(info, plugin_kind=kind, fst_type="plugin", database_name=_database_name(path))


    def resolve_name(self, name: str) -> FstMetadata:
        """Resolve a native preset's declared product name, including VST3 FSTs."""
        from dataclasses import replace
        self._build()
        matches = self.names.get(_product_key(name), [])
        if not matches:
            raise ValueError(f"No installed-plugin FST matches H2P plugin '{name}'. Scan the plugin in FL Studio Plugin Manager and try again.")
        if len({(_product_key(info.hosted_plugin_name), kind) for _, info, kind in matches}) != 1:
            raise ValueError(f"Conflicting installed-plugin FST matches for H2P plugin '{name}'.")
        path, _, kind = matches[0]
        info = inspect_fst(path)
        if info.reason or not info.hosted_plugin_name or _product_key(info.hosted_plugin_name) != _product_key(name):
            raise ValueError(f"Matched plugin FST could not be read: {path}")
        return replace(info, plugin_kind=kind, fst_type="plugin", database_name=_database_name(path))


@dataclass(frozen=True)
class FxpMatch:
    """An FXP header, its installed plugin identity, and its suggested folder."""

    metadata: FxpMetadata
    plugin: FstMetadata
    destination: Path

    @property
    def plugin_name(self) -> str | None:
        return self.plugin.hosted_plugin_name or self.plugin.plugin_name

    @property
    def plugin_kind(self) -> str | None:
        return self.plugin.plugin_kind


def _preset_folder_name(name: str, *, hosted: bool) -> str:
    name = name.strip()
    if hosted:
        for prefix in ("Fruity Wrapper - ", "Fruit Wrapper - "):
            if name.casefold().startswith(prefix.casefold()):
                name = name[len(prefix):].strip()
                break
    win = PureWindowsPath(name)
    if (not name or name.casefold() in ("fruity wrapper", "fruit wrapper") or name in (".", "..")
            or win.drive or win.root or win.is_reserved() or name.endswith((".", " "))
            or any(char in '<>:"/\\|?*' or ord(char) < 32 for char in name)):
        raise ValueError(f"Invalid plugin folder name: {name!r}")
    return "Fruity Wrapper - " + name if hosted else name


def lookup_fxp(file: str | Path, paths: FLPaths | None = None) -> FxpMatch:
    """Identify an FXP's installed plugin and suggest its FL preset folder.

    Raises ValueError if the file, user-data root or plugin match is unresolved.
    Does not create directories, copy presets or execute any plugin.
    """
    roots = paths if paths is not None else discover_roots()
    if roots.user_data is None:
        raise ValueError("FL Studio user-data folder could not be determined.")
    metadata = inspect_file(file)
    plugin = InstalledPluginLookup(roots.user_data).resolve(metadata)
    hosted = bool(plugin.hosted_plugin_name)
    if not hosted and plugin.plugin_name:
        known = roots.plugin_presets(plugin.plugin_name, kind=plugin.plugin_kind)
        if len(known) == 1:
            destination = next(iter(known.values()))
            if destination is not None:
                return FxpMatch(metadata, plugin, destination)
    if plugin.plugin_kind == "generator":
        base = roots.location(Location.GENERATOR_PRESETS)
    elif plugin.plugin_kind == "effect":
        base = roots.location(Location.EFFECT_PRESETS)
    else:
        raise ValueError("Installed plugin category is unavailable.")
    name = plugin.database_name or plugin.hosted_plugin_name or plugin.plugin_name
    if base is None or not name:
        raise ValueError("Plugin preset destination could not be determined.")
    destination = base / _preset_folder_name(name, hosted=hosted)
    return FxpMatch(metadata, plugin, destination)
