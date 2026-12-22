"""Reusable, standard-library tools for FL Studio files and folders."""

from .paths import FLPaths, discover_roots
from .catalog import CONTENT_LOCATIONS, ContentLocation, Location
from .fst import FstMetadata, inspect_bytes, inspect_file
from .fxp import FxpMatch, FxpMetadata, lookup_fxp, inspect_file as inspect_fxp

__all__ = ["FLPaths", "discover_roots", "CONTENT_LOCATIONS", "ContentLocation", "Location",
           "FstMetadata", "inspect_bytes", "inspect_file", "FxpMatch", "FxpMetadata",
           "lookup_fxp", "inspect_fxp"]
