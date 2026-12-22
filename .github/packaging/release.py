"""Publish a complete, verified tag build; never replace a published release."""
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import tempfile
import zipfile


PLATFORMS = {
    "Windows-AMD64": "Windows 64-bit",
    "macOS-arm64": "Mac Apple Silicon",
    "macOS-x86_64": "Mac Intel",
}


def gh(*args, check=True):
    result = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and result.returncode:
        raise RuntimeError(f"GitHub CLI failed: {result.stderr.strip() or result.stdout.strip()}")
    return result


def publish(version: str, assets: Path) -> str:
    tag = f"v{version}"
    if os.environ.get("GITHUB_REF_TYPE") != "tag" or os.environ.get("GITHUB_REF_NAME") != tag:
        raise ValueError("Release publishing requires a tag matching the application version.")
    if not re.fullmatch(r"\d+(?:\.\d+)*(?:(?:a|b|rc)\d+)?(?:\.post\d+)?(?:\.dev\d+)?", version):
        raise ValueError(f"Unsupported release version: {version}")
    repository = os.environ["GITHUB_REPOSITORY"]
    prerelease = bool(re.search(r"(?:a|b|rc|\.dev)\d+", version))
    filenames = {f"FLDropper-{version}-{platform}.zip": label for platform, label in PLATFORMS.items()}
    archives = sorted(assets.glob("*.zip"))
    if {path.name for path in archives} != set(filenames):
        raise ValueError("Release requires exactly the Windows, Mac Apple Silicon, and Mac Intel ZIPs for this version.")
    for archive in archives:
        if not zipfile.is_zipfile(archive):
            raise ValueError(f"Invalid release ZIP: {archive.name}")
    url = f"https://github.com/{repository}/releases/tag/{tag}"
    existing = gh("release", "view", tag, "--repo", repository, "--json", "isDraft", check=False)
    if existing.returncode == 0 and not json.loads(existing.stdout)["isDraft"]:
        print(f"Already published; existing release and downloads preserved: {url}")
        return url

    notes = ["## Download FL Dropper", "", "Choose your computer below. Python is not required.", "",
             "| Computer | Download |", "| --- | --- |"]
    notes.extend(f"| {label} | [{name}](https://github.com/{repository}/releases/download/{tag}/{name}) |"
                 for name, label in filenames.items())
    notes.extend(["", "Extract the ZIP once. Keep the complete Windows app folder or Mac .app bundle together.",
                  "", "These downloads contain the app and its runtime dependencies. Tests and development files are excluded.",
                  "Use the app ZIP above; GitHub's Source code downloads are for development.",
                  "", "macOS support is experimental. Builds are unsigned and are not notarized.", ""])
    if existing.returncode != 0:
        with tempfile.TemporaryDirectory() as temporary:
            body = Path(temporary) / "release-notes.md"
            body.write_text("\n".join(notes), encoding="utf-8")
            gh("release", "create", tag, "--repo", repository, "--verify-tag", "--draft",
               "--title", f"FL Dropper {version}", "--notes-file", str(body), "--generate-notes",
               f"--prerelease={'true' if prerelease else 'false'}")
    # Upload while still a draft, so a failed upload cannot publish an incomplete
    # release. Retrying may replace draft assets, but published assets are kept.
    gh("release", "upload", tag, *(str(path) for path in archives), "--repo", repository, "--clobber")
    gh("release", "edit", tag, "--repo", repository, "--draft=false",
       f"--prerelease={'true' if prerelease else 'false'}", f"--latest={'false' if prerelease else 'true'}")
    print(f"Published: {url}")
    return url


def main():
    root = Path(__file__).resolve().parents[2]
    version = runpy.run_path(str(root / "fldropper/__init__.py"))["__version__"]
    url = publish(version, root / "release-assets")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write(f"## FL Dropper downloads\n\n[Open the GitHub Release]({url})\n")


if __name__ == "__main__":
    main()
