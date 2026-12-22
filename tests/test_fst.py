"""FST identity tests use generated containers; no plugin binaries are loaded."""
import os
from pathlib import Path
import struct
import subprocess
import sys

import pytest

from fldropper.fst import MAX_PREFIX, inspect_bytes, inspect_file, read_plugin_name


def varint(value):
    result = bytearray()
    while value >= 128:
        result.append((value & 127) | 128)
        value >>= 7
    result.append(value)
    return bytes(result)


def event(identifier, payload):
    return bytes([identifier]) + (varint(len(payload)) if identifier >= 192 else b"") + payload


def fst(*events, kind=0x30):
    payload = b"".join(events)
    return b"FLhd" + struct.pack("<IHHH", 6, kind, 1, 96) + b"FLdt" + struct.pack("<I", len(payload)) + payload


def text(identifier, value, encoding="utf-16-le"):
    return event(identifier, (value + "\0").encode(encoding))


def version(value="21.0.0"):
    return text(199, value, "ascii")


def wrapper(generator):
    return event(212, bytes(16) + struct.pack("<H", 16 if generator else 0))


def record(identifier, payload):
    return struct.pack("<IQ", identifier, len(payload)) + payload


@pytest.mark.parametrize("release,encoding", [("10.0", "ascii"), ("11.4.0", "ascii"), ("11.5.0", "utf-16-le"), ("26.0.0", "utf-16-le")])
@pytest.mark.parametrize("generator", [True, False])
def test_native_identity_and_category(release, encoding, generator):
    data = fst(version(release), text(201, "Patcher", encoding), wrapper(generator),
               text(203, "My renamed preset", encoding), event(213, b"opaque state"))
    info = inspect_bytes(data)
    assert not info.reason
    assert info.plugin_name == "Patcher"
    assert info.display_name == "My renamed preset"
    assert info.plugin_kind == ("generator" if generator else "effect")
    assert info.fl_version == release
    assert info.encoding == encoding
    assert data[info.name_offset:].startswith(("Patcher\0").encode(encoding))


@pytest.mark.parametrize("marker", [8, 10, 12])
@pytest.mark.parametrize("name", ["Strum GS-2", "Synth Ω"])
def test_hosted_identity_is_not_channel_label(marker, name):
    hosted = struct.pack("<I", marker) + record(51, b"ABCD") + record(54, name.encode("utf-8") + b"\0")
    info = inspect_bytes(fst(version(), text(201, "Fruity Wrapper"), wrapper(True),
                             text(203, "Gtr Lead1"), event(213, hosted)))
    assert not info.reason
    assert info.plugin_name == "Fruity Wrapper"
    assert info.hosted_plugin_name == name
    assert info.channel_name == "Gtr Lead1"
    assert info.vst2_id == int.from_bytes(b"ABCD", "little")


def test_wrapped_vst3_without_vst2_id():
    hosted = struct.pack("<I", 12) + record(52, bytes(16)) + record(54, b"VST3 Synth")
    info = inspect_bytes(fst(version(), text(201, "Fruity Wrapper"), event(213, hosted)))
    assert info.hosted_plugin_name == "VST3 Synth"
    assert info.vst2_id is None


def test_skips_state_records_without_searching_for_fake_names():
    hosted = struct.pack("<I", 10) + record(53, record(54, b"Fake Synth")) + record(54, b"Real Synth")
    info = inspect_bytes(fst(version(), text(201, "Fruity Wrapper"), event(213, hosted)))
    assert info.hosted_plugin_name == "Real Synth"


@pytest.mark.parametrize("hosted", [
    struct.pack("<I", 99) + record(54, b"Name"),
    struct.pack("<I", 10) + record(53, record(54, b"Fake Name")),
    struct.pack("<I", 10) + struct.pack("<IQ", 54, 100) + b"short",
    struct.pack("<I", 10) + record(54, b"\xff"),
    struct.pack("<I", 10) + record(54, b"Name\0Other"),
    struct.pack("<I", 10) + record(54, b"x" * 513),
])
def test_unknown_hosted_identity_never_uses_channel_label(hosted):
    info = inspect_bytes(fst(version(), text(201, "Fruity Wrapper"), text(203, "Gtr Lead1"), event(213, hosted)))
    assert info.reason
    assert info.hosted_plugin_name is None
    assert info.display_name == "Gtr Lead1"


def test_channel_and_mixer_containers():
    channel = inspect_bytes(fst(version(), text(201, ""), kind=0x20))
    assert (channel.plugin_name, channel.fst_type) == ("Channel preset", "channel")
    mixer = inspect_bytes(fst(version(), text(201, "Fruity Reeverb 2"), kind=0x40))
    assert (mixer.plugin_name, mixer.fst_type) == ("Mixer preset", "mixer")
    assert inspect_bytes(fst(kind=0x40)).reason


@pytest.mark.parametrize("payload", [
    b"FLhd", b"FLhd" + bytes(40), fst(version(), kind=0),
    fst(event(199, b"bad version\0")),
    fst(version(), event(201, b"A\0\0\0B\0\0\0")),
    fst(version(), event(201, b"odd")),
    fst(version(), event(201, b"missing terminator")),
    fst(b"\xc9\x80"), fst(b"\xc9" + b"\x80" * 5),
    fst(event(213, text(201, "Fake Synth"))),
])
def test_malformed_or_opaque_data_is_not_an_identity(payload):
    info = inspect_bytes(payload)
    assert info.reason
    assert info.plugin_name is None


def test_partial_file_prefix_and_size_validation():
    data = fst(version(), text(201, "Sytrus"), event(213, b"x" * (MAX_PREFIX * 2)))
    assert inspect_bytes(data[:MAX_PREFIX], len(data)).plugin_name == "Sytrus"
    assert inspect_bytes(data[:MAX_PREFIX]).reason
    assert inspect_bytes(data + b"extra").reason


def test_large_state_hides_hosted_name_beyond_prefix():
    hosted = struct.pack("<I", 10) + record(53, b"x" * MAX_PREFIX) + record(54, b"Late Name")
    data = fst(version(), text(201, "Fruity Wrapper"), event(213, hosted))
    info = inspect_bytes(data[:MAX_PREFIX], len(data))
    assert info.reason
    assert info.hosted_plugin_name is None


def test_file_api(tmp_path):
    path = tmp_path / "Preset.FST"
    path.write_bytes(fst(version(), text(201, "Sytrus")))
    assert read_plugin_name(path) == "Sytrus"
    assert inspect_file(tmp_path / "missing.fst").reason.startswith("Cannot read file")
    assert inspect_file(tmp_path / "other.txt").reason == "Not an FST file"


def test_import_and_parse_without_site_packages():
    root = Path(__file__).resolve().parents[1]
    code = "from fldropper.fst import inspect_bytes; assert inspect_bytes(b'').reason"
    result = subprocess.run([sys.executable, "-S", "-c", code], cwd=root,
                            capture_output=True, text=True, timeout=10,
                            env={**os.environ, "PYTHONPATH": str(root)})
    assert result.returncode == 0, result.stderr
