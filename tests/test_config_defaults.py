"""Built-in routes merge into user settings without a shipped JSON template."""
import json

import pytest

from fldropper import config
from fltools.catalog import ContentLocation


def test_fresh_config_uses_catalog_without_template(tmp_path):
    path = tmp_path / "config.json"
    generated = config.load(path)
    assert generated.to_dict() == config.default_config().to_dict()
    assert not any(generated.roots.values())
    albino = next(d for d in generated.destinations if d.id == "preset-albino3")
    assert albino.extensions == [".fst", ".fxp"]
    assert albino.extra["plugin_name"] == "Fruity Wrapper - Albino3"
    assert "preset_name_history" not in generated.extra
    config.save(generated, path)
    assert config.load(path).to_dict() == config.parse(generated.to_dict()).to_dict()


def test_old_config_gets_missing_defaults_preserving_customizations(tmp_path):
    path = tmp_path / "config.json"
    original = config.default_config()
    original.extra.pop("known_default_destinations")
    original.destinations = [d for d in original.destinations if d.id == "piano"]
    piano = original.destinations[0]
    piano.name = "My scripts"
    piano.root, piano.path = "absolute", str(tmp_path / "scripts")
    piano.enabled = piano.automatic = False
    piano.extensions = [".custom"]
    piano.extra["custom_metadata"] = "keep"
    custom = config.Destination("mine", "My samples", [".wav"], path=str(tmp_path / "audio"))
    original.destinations.append(custom)
    original.roots["user_data"] = str(tmp_path / "user")
    original.last_selection = "mine"
    original.always_replace_duplicates = True
    original.extra["preset_name_history"] = ["My plugin"]
    config.save(original, path)
    before = path.read_bytes()
    merged = config.load(path)
    assert merged.destinations[:2] == original.destinations
    assert merged.roots == original.roots
    assert merged.last_selection == "mine"
    assert merged.always_replace_duplicates
    assert merged.extra["preset_name_history"] == ["My plugin"]
    assert set(config.default_config().extra["known_default_destinations"]) <= {d.id for d in merged.destinations}
    assert path.read_bytes() == before
    config.save(merged, path)
    assert config.load(path).to_dict() == config.parse(merged.to_dict()).to_dict()


def test_new_catalog_entry_added_but_deleted_defaults_stay_deleted(monkeypatch, tmp_path):
    path = tmp_path / "config.json"
    original = config.default_config()
    original.destinations = [d for d in original.destinations if d.id != "zge-fonts"]
    config.save(original, path)
    new = ContentLocation("new-route", "New default", "user_data", "Presets/New", (".new",))
    monkeypatch.setattr(config, "GENERAL_LOCATIONS", (*config.GENERAL_LOCATIONS, new))
    merged = config.load(path)
    assert not any(d.id == "zge-fonts" for d in merged.destinations)
    assert len([d for d in merged.destinations if d.id == new.id]) == 1
    config.save(merged, path)
    assert config.load(path).to_dict() == config.parse(merged.to_dict()).to_dict()
    merged.destinations = [d for d in merged.destinations if d.id != new.id]
    config.save(merged, path)
    assert not any(d.id == new.id for d in config.load(path).destinations)


def test_old_learned_plugin_id_and_custom_path_retained(tmp_path):
    path = tmp_path / "config.json"
    legacy = config.Destination("old-random-id", "My Albino", [".fst", ".fxp"],
                                path=str(tmp_path / "custom"), enabled=False,
                                extra={"plugin_name": "Fruity Wrapper - Albino3", "plugin_kind": "generator"})
    original = config.Config(destinations=[legacy], last_selection=legacy.id,
                             extra={"catalog_revision": config.CATALOG_REVISION})
    config.save(original, path)
    merged = config.load(path)
    assert merged.destinations[0] == legacy
    assert not any(d.id == "preset-albino3" for d in merged.destinations)
    assert merged.last_selection == legacy.id
    config.save(merged, path)
    assert config.load(path).to_dict() == config.parse(merged.to_dict()).to_dict()


@pytest.mark.parametrize("known", [None, "ids", [1], {}])
def test_invalid_merge_metadata_preserves_config(tmp_path, known):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"version": 1, "known_default_destinations": known}))
    before = path.read_bytes()
    with pytest.raises(config.ConfigError, match="Known default destinations"):
        config.load(path)
    assert path.read_bytes() == before
