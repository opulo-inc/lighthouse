# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest
import tomlkit

from glimmer.common.testing import resources

from .settings import Settings, SettingsLoadError, SettingsSectionNotFoundError


def test_load_and_get():
    settings = Settings(resources.path("resources/example-settings.toml"))
    assert settings.load()

    example_section = settings.get_section("example")
    assert example_section == dict(a=1, b="hello")


def test_autoload_on_get():
    settings = Settings(resources.path("resources/example-settings.toml"))
    example_section = settings.get_section("example")
    assert example_section == dict(a=1, b="hello"), "should automatically call load() when get_section() is called."


def test_get_default():
    settings = Settings(resources.path("resources/empty-settings.toml"))

    assert settings.get_section("does_not_exist", {"de": "fault"}) == {
        "de": "fault"
    }, "should return default value when section isn't in settings"

    with pytest.raises(SettingsSectionNotFoundError):
        settings.get_section("does_not_exist")


def test_load_file_not_found():
    settings = Settings(resources.path("resources/file-not-found.toml"))
    assert settings.load() == {}, "should not fail when the settings file doesn't exist"


def test_load_invalid_syntax():
    settings = Settings(resources.path("resources/invalid-settings.toml"))
    with pytest.raises(SettingsLoadError, match="invalid syntax"):
        settings.load()


def test_update_section_and_save(tmp_path):
    path = tmp_path / "settings.toml"
    settings = Settings(path)

    settings.update_section("section1", dict(a=1, b=2))
    assert settings.get_section("section1") == dict(a=1, b=2)

    saved_toml = tomlkit.loads(path.read_text())
    assert saved_toml == dict(section1=dict(a=1, b=2))


def test_update_section_merges(tmp_path):
    path = tmp_path / "settings.toml"
    settings = Settings(path)

    settings.update_section("section1", dict(a=1, b=[1, 2]))
    settings.update_section("section1", dict(b=[3, 4], c=42))
    assert settings.get_section("section1") == dict(a=1, b=[3, 4], c=42), "should merge sections by default"


def test_replace_section(tmp_path):
    path = tmp_path / "settings.toml"
    settings = Settings(path)

    settings.update_section("section1", dict(a=1, b=[1, 2]))
    settings.replace_section("section1", dict(c=42))
    assert settings.get_section("section1") == dict(c=42), "should replace sections when merge=False"


def test_preserves_comments(tmp_path):
    reference = resources.read_text("resources/example-with-comments.toml")
    path = tmp_path / "settings.toml"
    path.write_text(reference)
    settings = Settings(path)
    settings.load()

    # Don't change anything, just write the file. It should be exactly the same as the reference.
    settings.save()
    assert path.read_text() == reference, "should preserve comments and whitespace when no changes are made."

    # Modify an existing section
    settings.update_section("section1", dict(c=42))
    settings.save()
    reference = resources.read_text("resources/example-with-comments-modified-1.toml")

    assert (
        path.read_text() == reference
    ), "should preserve comments and whitespace when an existing section is modified."

    # Add a new section
    settings.update_section("section3", dict(d="e"))
    settings.save()
    reference = resources.read_text("resources/example-with-comments-modified-2.toml")

    assert path.read_text() == reference, "should preserve comments and whitespace when a new section is added."
