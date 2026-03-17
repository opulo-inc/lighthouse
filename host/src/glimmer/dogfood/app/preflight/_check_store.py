# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Final, override

from glimmer.dogfood.common import datastore

from . import (
    boards,
    bottom_camera,
    feeders,
    fiducial,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)
from . import model as m
from .check import CheckSavedDetails


def create_check_store(parent: datastore.IDatastore) -> datastore.Hookable:
    """Creates a datastore that "slices" preflight and allows individual checks to be retrieved/stored from the
    datastore. This allows check implementations to be oblivious to the fact that they're actually stored as part of a
    larger Preflight model, and allows them to be retrieved/stored directly from the datastore without needing to first
    retrieve the Preflight.

    Taking `mechanical_home` as an example, its `Service` is able to do:

    ```python
    with self.store.writer() as s:
        check = s.get(Check)
        ...
        s.save(check)
    ```

    Whereas without this, it would have to do:

    ```
    with self.store.writer() as s:
        preflight = s.get(Preflight)
        check = preflight.mechanical_home
        ...
        s.save(preflight)
    ```

    Which is altogether undesirable as it's more verbose, couples check implementation to preflight, and introduces
    annoying circular dependencies between check modules and preflight. In general, preflight should be aware of checks,
    but checks shouldn't be aware of preflight.
    """
    return datastore.Hookable(
        parent=parent,
        hooks=_Hooks(),
    )


_CHECK_CLASSES: Final = (
    mechanical_home.Check,
    visual_home.Check,
    primary_nozzle.Check,
    bottom_camera.Check,
    secondary_nozzle.Check,
    feeders.Check,
    feeders.FeederCheck,
    boards.Check,
    boards.BoardCheck,
    fiducial.Check,
    review.Check,
)


class _Hooks(datastore.Hooks):
    @override
    def get(self, reader, model):
        if model not in _CHECK_CLASSES:
            return reader.get(model)

        preflight = reader.get(m.Preflight)

        match model:
            case mechanical_home.Check:
                return preflight.mechanical_home
            case visual_home.Check:
                return preflight.visual_home
            case primary_nozzle.Check:
                return preflight.primary_nozzle
            case bottom_camera.Check:
                return preflight.bottom_camera
            case secondary_nozzle.Check:
                return preflight.secondary_nozzle
            case feeders.Check:
                return preflight.feeders
            case feeders.FeederCheck:
                return preflight.feeders.expect_current_feeder
            case boards.Check:
                return preflight.boards
            case boards.BoardCheck:
                return preflight.boards.expect_current_board
            case fiducial.Check:
                return preflight.boards.expect_current_board.expect_current_fiducial
            case review.Check:
                return preflight.review
            case _:
                raise datastore.InvalidModelError(model)

    @override
    def save(self, writer, value, *, details=None):
        if not isinstance(value, _CHECK_CLASSES):
            return writer.save(value, details=details)

        preflight = writer.get(m.Preflight)
        details = CheckSavedDetails(check=value, details=details)
        writer.save(preflight, details=details)

        return value
