"""Compatibility adapter for FL Tools FXP metadata and plugin lookup."""
from fltools.fxp import (HEADER_BYTES, FxpMetadata, InstalledPluginLookup as _Lookup,
                         LookupCancelled, inspect_bytes, inspect_file)
from .transfers import Cancelled


class InstalledPluginLookup(_Lookup):
    def _check_cancel(self):
        try:
            super()._check_cancel()
        except LookupCancelled as exc:
            raise Cancelled() from exc
