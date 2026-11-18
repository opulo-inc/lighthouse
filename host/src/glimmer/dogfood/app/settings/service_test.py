# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common.geometry import Vec2

from .service import Service


@pytest.fixture
def settings_path(tmp_path: Path) -> Path:
    return tmp_path / "settings.toml"


@pytest.fixture
def service(settings_path: Path) -> Service:
    return Service(path=settings_path)


def test_non_existent(service: Service):
    settings = service._load_full()  # pyright: ignore[reportPrivateUsage]
    assert settings is None


def test_full_round_trip(service: Service):
    settings = service.get_full()
    settings.pnp.park_position = Vec2(42, 24)
    saved_settings = service._save_full(settings)  # pyright: ignore[reportPrivateUsage]
    loaded_settings = service._load_full()  # pyright: ignore[reportPrivateUsage]
    assert loaded_settings == saved_settings


def test_modify_simplified(service: Service):
    simplified = service.simplified()
    simplified.park_position = Vec2(42, 24)

    actions = service.save(simplified).pending_apply_actions

    updated_settings = service._load_full()  # pyright: ignore[reportPrivateUsage]
    assert updated_settings is not None
    assert updated_settings.pnp.park_position == Vec2(42, 24)

    assert actions is not None
    assert actions.update_pnp is True
