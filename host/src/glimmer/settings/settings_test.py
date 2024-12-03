# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import json

import pytest

from glimmer.common.testing import resources

from .settings import Settings, SettingsLoadError, SettingsSectionError


def test_load_and_get():
    settings = Settings(resources.path("resources/example-settings.json"))
    assert settings.load()

    example_section = settings.get_section("example")
    assert example_section == dict(a=1, b="hello")


def test_autoload_on_get():
    settings = Settings(resources.path("resources/example-settings.json"))
    example_section = settings.get_section("example")
    assert example_section == dict(a=1, b="hello"), "should automatically call load() when get_section() is called."


def test_get_default():
    settings = Settings(resources.path("resources/empty-settings.json"))

    assert settings.get_section("does_not_exist", {"de": "fault"}) == {
        "de": "fault"
    }, "should return default value when section isn't in settings"

    with pytest.raises(SettingsSectionError):
        settings.get_section("does_not_exist")


def test_load_file_not_found():
    settings = Settings(resources.path("resources/file-not-found.json"))
    assert settings.load() == {}, "should not fail when the settings file doesn't exist"


def test_load_invalid_json():
    settings = Settings(resources.path("resources/invalid-settings.json"))
    with pytest.raises(SettingsLoadError, match="invalid json"):
        settings.load()


def test_set_and_save(tmp_path):
    path = tmp_path / "settings.json"
    settings = Settings(path)

    settings.set_section("section1", dict(a=1, b=2))
    assert settings.get_section("section1") == dict(a=1, b=2)

    saved_json = json.loads(path.read_text())
    assert saved_json == dict(section1=dict(a=1, b=2))


def test_set_and_merge(tmp_path):
    path = tmp_path / "settings.json"
    settings = Settings(path)

    settings.set_section("section1", dict(a=1, b=2))
    settings.set_section("section1", dict(c=42))
    assert settings.get_section("section1") == dict(a=1, b=2, c=42), "should merge sections by default"

    settings.set_section("section1", dict(c=42), merge=False)
    assert settings.get_section("section1") == dict(c=42), "should replace sections when merge=False"
