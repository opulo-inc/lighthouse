# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.app import settings as settingspkg

from . import exporter, importer


def test_export_settings_roundtrip(tmp_path):
    path = tmp_path / "settings.toml"
    default = importer.default_settings()

    exporter.save_settings(tmp_path / "settings.toml", default)

    assert path.exists()
    assert path.is_file()

    loaded = settingspkg.toml.decoder.decode_from(path)

    # Compare individual parts since app's settings contain some extra bits.
    assert loaded.machineio == default.machineio
    assert loaded.cameraio == default.cameraio
    assert loaded.pnp == default.pnp
