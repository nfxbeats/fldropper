"""FL Dropper folder search and compatibility imports for FL Tools discovery."""
from __future__ import annotations

import os
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

from fltools.paths import (Candidate, documents_folder, install_candidates,
                           installation_suggestions, known_folder,
                           macos_installation_suggestions, registry_candidates,
                           root_candidates, user_suggestions, validate_root)


@dataclass
class PluginFolderSearch:
    matches: dict[str, list[Candidate]]
    notes: list[str]


def find_plugin_folders(roots: dict[str, str], names: list[str], cancel: threading.Event,
                        *, max_entries: int = 50000, max_depth: int = 10) -> PluginFolderSearch:
    """Find existing exact-name folders, user roots first, without following links."""
    from .transfers import Cancelled, checked_ancestors, is_link
    matches = {name: [] for name in names}
    wanted = {name.casefold(): name for name in names}
    notes = []
    seen = set()
    labels = {"user_data": "User data (preferred)", "shared_data": "Shared user data (preferred)",
              "fl_install": "Installation folder"}
    for kind in ("user_data", "shared_data", "fl_install"):
        raw = roots.get(kind)
        if not raw:
            continue
        base = Path(raw)
        try:
            validate_root(base, kind)
            checked_ancestors(base)
        except (ValueError, OSError) as exc:
            notes.append(str(exc))
            continue
        pending = [(base, 0)]
        examined = 0
        while pending:
            if cancel.is_set():
                raise Cancelled()
            folder, depth = pending.pop()
            key = str(folder).casefold()
            if key in seen:
                continue
            seen.add(key)
            plugin = wanted.get(folder.name.casefold())
            if plugin:
                matches[plugin].append(Candidate(folder, labels[kind]))
            if depth >= max_depth:
                notes.append(f"Depth limit reached at {folder}; browse manually if needed.")
                continue
            try:
                with os.scandir(folder) as entries:
                    for entry in entries:
                        if cancel.is_set():
                            raise Cancelled()
                        examined += 1
                        if examined > max_entries:
                            break
                        try:
                            path = Path(entry.path)
                            if entry.is_dir(follow_symlinks=False) and not is_link(path):
                                pending.append((path, depth + 1))
                        except OSError as exc:
                            notes.append(f"Cannot inspect {entry.path}: {exc}")
            except OSError as exc:
                notes.append(f"Cannot search {folder}: {exc}")
            if examined > max_entries:
                notes.append(f"Search limit reached beneath {base}; browse manually if needed.")
                break
    for candidates in matches.values():
        candidates.sort(key=lambda c: (c.source == "Installation folder", str(c.path).casefold()))
    return PluginFolderSearch(matches, notes)
