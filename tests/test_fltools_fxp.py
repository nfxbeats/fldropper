import struct

import pytest

from fltools import FLPaths, inspect_fxp, lookup_fxp
from fltools.fxp import inspect_bytes


def fxp(plugin_id=b"Test", *, chunk=True):
    data = b"CcnK" + bytes(4) + (b"FPCh" if chunk else b"FxCk")
    data += struct.pack(">I4sII", 1, plugin_id, 1, 1)
    data += b"Test preset".ljust(28, b"\0")
    data += struct.pack(">I", 3) + b"abc" if chunk else struct.pack(">f", 0.5)
    return data[:4] + struct.pack(">I", len(data) - 8) + data[8:]


def event(id, payload):
    assert len(payload) < 128
    return bytes([id, len(payload)]) + payload


def installed_fst(user_data, category, name, plugin_id=b"Test", factory="Factory Synth"):
    directory = user_data / "Presets/Plugin database/Installed" / category
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (name + ".fst")
    text = lambda value: (value + "\0").encode("utf-16-le")
    state = struct.pack("<I", 10)
    for id, payload in ((51, plugin_id[::-1]), (54, factory.encode("utf-8"))):
        state += struct.pack("<IQ", id, len(payload)) + payload
    events = event(199, b"21.0.0\0") + event(201, text("Fruity Wrapper"))
    events += event(203, text("Renamed channel")) + event(213, state)
    path.write_bytes(b"FLhd" + struct.pack("<IHHH", 6, 48, 1, 96) + b"FLdt" + struct.pack("<I", len(events)) + events)
    path.with_suffix(".nfo").write_text("ps_name=" + name, encoding="utf-8")


@pytest.mark.parametrize("chunk", [True, False])
def test_fxp_lookup_uses_plugin_id_and_database_name(tmp_path, chunk):
    installed_fst(tmp_path, "Generators", "Database Synth")
    preset = tmp_path / "arbitrary.fxp"
    preset.write_bytes(fxp(chunk=chunk))
    header = inspect_fxp(preset)
    assert header.plugin_id == "Test"
    assert header.preset_name == "Test preset"
    match = lookup_fxp(preset, FLPaths(user_data=tmp_path))
    assert match.plugin_name == "Factory Synth"
    assert match.plugin_kind == "generator"
    assert match.destination == tmp_path / "Presets/Plugin presets/Generators/Fruity Wrapper - Database Synth"
    assert not match.destination.exists()


def test_fxp_missing_and_ambiguous_matches(tmp_path):
    preset = tmp_path / "test.fxp"
    preset.write_bytes(fxp())
    roots = FLPaths(user_data=tmp_path)
    with pytest.raises(ValueError, match="No installed-plugin FST"):
        lookup_fxp(preset, roots)
    installed_fst(tmp_path, "Effects", "Effect", factory="Effect")
    assert lookup_fxp(preset, roots).plugin_kind == "effect"
    installed_fst(tmp_path, "Generators", "Synth", factory="Synth")
    with pytest.raises(ValueError, match="Multiple installed plugins"):
        lookup_fxp(preset, roots)


def test_malformed_and_truncated_headers():
    for data in (b"", fxp()[:-1], fxp()[:8] + b"FxBk" + fxp()[12:]):
        assert inspect_bytes(data).plugin_id is None


def test_total_file_length_variant_requires_exact_chunk_length():
    data = fxp()
    data = data[:4] + struct.pack(">I", len(data)) + data[8:]
    assert inspect_bytes(data).plugin_id == "Test"
    bad = data[:56] + struct.pack(">I", 2) + data[60:]
    assert inspect_bytes(bad).plugin_id is None
