# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.itertools_ext import first

from ._test_helpers import ActivityFactoryFixture
from .default_activity import DefaultActivity


def test_create_with_basic_configs(activity_factory: ActivityFactoryFixture):
    activity = activity_factory(DefaultActivity, config_path="ftp")

    jobcfg = activity.context.job.config.job
    assert len(jobcfg.boards) == 1
    assert len(first(jobcfg.boards.values()).placements) > 1

    feederscfg = activity.context.job.config.feeders
    assert len(feederscfg.feeders) > 1


def test_basic_actions(activity_factory: ActivityFactoryFixture):
    activity = activity_factory(DefaultActivity, config_path="ftp")

    activity.set_board_enabled(board_name="ftp", enabled=False)
    assert activity.context.job.config.job.boards["ftp"].is_enabled is False

    activity.set_board_enabled(board_name="ftp", enabled=True)
    assert activity.context.job.config.job.boards["ftp"].is_enabled is True
