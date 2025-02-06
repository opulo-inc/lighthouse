# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for loading/saving settings using Pydantic models"""

from __future__ import annotations

from typing import cast

import pydantic

from glimmer.common.pydantic import model_validate_default

from .settings import Settings, SettingsSection


def get_section_as_model[T: pydantic.BaseModel](
    settings: Settings,
    model_t: type[T],
    *,
    default: T | None = None,
    section: str | None = None,
) -> tuple[T, pydantic.ValidationError | None]:
    section = _get_section_name_for_model(section=section, model_t=model_t)

    data = settings.get_section(section, {}).unwrap()
    default = default if default is not None else model_t()

    return model_validate_default(model_t, data, default)


def update_section_from_model(
    settings: Settings,
    value: pydantic.BaseModel,
    *,
    section: str | None = None,
) -> SettingsSection:
    section = _get_section_name_for_model(section=section, model_t=value.__class__)
    data = value.model_dump(mode="json", exclude_none=True)
    return settings.update_section(section, data)


def _get_section_name_for_model(*, section: str | None, model_t: type) -> str:
    if section is not None:
        return section
    return cast(str, model_t.SETTINGS_SECTION)
