"""Exercise release publication without credentials or remote changes."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import zipfile

import pytest


spec = importlib.util.spec_from_file_location("release", Path(__file__).resolve().parents[1] / ".github/packaging/release.py")
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


@pytest.fixture
def publication(monkeypatch, tmp_path):
    def prepare(version="0.9.1", existing=None, fail_upload=False):
        monkeypatch.setenv("GITHUB_REF_TYPE", "tag")
        monkeypatch.setenv("GITHUB_REF_NAME", f"v{version}")
        monkeypatch.setenv("GITHUB_REPOSITORY", "nfxbeats/fldropper")
        for platform in release.PLATFORMS:
            with zipfile.ZipFile(tmp_path / f"FLDropper-{version}-{platform}.zip", "w") as archive:
                archive.writestr("FL Dropper/app", "runtime")
        commands, notes = [], []
        def gh(*args, **kwargs):
            commands.append(args)
            if args[1] == "view":
                return SimpleNamespace(returncode=1 if existing is None else 0,
                                       stdout=json.dumps({"isDraft": existing == "draft"}))
            if args[1] == "create":
                notes.append(Path(args[args.index("--notes-file") + 1]).read_text(encoding="utf-8"))
            if args[1] == "upload" and fail_upload:
                raise RuntimeError("upload failed")
            return SimpleNamespace(returncode=0, stdout="")
        monkeypatch.setattr(release, "gh", gh)
        return commands, notes
    return tmp_path, prepare


@pytest.mark.parametrize("version,prerelease", [("0.9.1", False), ("0.9.2b1", True), ("1.0.0rc2", True), ("1.0.0.dev1", True)])
def test_complete_build_uploads_before_publishing(publication, version, prerelease):
    assets, prepare = publication
    commands, notes = prepare(version)
    url = release.publish(version, assets)
    assert url.endswith(f"/releases/tag/v{version}")
    assert [command[1] for command in commands] == ["view", "create", "upload", "edit"]
    assert "--verify-tag" in commands[1] and "--draft" in commands[1]
    assert f"--prerelease={str(prerelease).lower()}" in commands[-1]
    assert f"--latest={str(not prerelease).lower()}" in commands[-1]
    assert "--draft=false" in commands[-1]
    assert notes[0].count("/releases/download/") == 3
    assert "Source code" in notes[0]


def test_published_release_is_never_overwritten(publication):
    assets, prepare = publication
    commands, _ = prepare(existing="published")
    release.publish("0.9.1", assets)
    assert [command[1] for command in commands] == ["view"]


def test_draft_can_resume(publication):
    assets, prepare = publication
    commands, _ = prepare(existing="draft")
    release.publish("0.9.1", assets)
    assert [command[1] for command in commands] == ["view", "upload", "edit"]


def test_upload_failure_keeps_release_unpublished(publication):
    assets, prepare = publication
    commands, _ = prepare(fail_upload=True)
    with pytest.raises(RuntimeError, match="upload failed"):
        release.publish("0.9.1", assets)
    assert not any(command[1] == "edit" for command in commands)


@pytest.mark.parametrize("problem", ["branch", "wrong-tag", "missing-zip", "invalid-zip"])
def test_invalid_build_cannot_touch_releases(publication, monkeypatch, problem):
    assets, prepare = publication
    commands, _ = prepare()
    if problem == "branch":
        monkeypatch.setenv("GITHUB_REF_TYPE", "branch")
    elif problem == "wrong-tag":
        monkeypatch.setenv("GITHUB_REF_NAME", "v0.1.0")
    elif problem == "missing-zip":
        next(assets.glob("*.zip")).unlink()
    else:
        next(assets.glob("*.zip")).write_text("not a ZIP")
    with pytest.raises(ValueError):
        release.publish("0.9.1", assets)
    assert commands == []
