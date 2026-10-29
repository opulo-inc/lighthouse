# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.dogfood.common.store import DoesNotExistError

from .service import Service


@pytest.fixture
def service(tmp_path: Path) -> Service:
    return Service.create_with_file_storage(config_path=tmp_path)


def test_basics(service: Service, tmp_path: Path):
    projects_path = tmp_path / "jobs"

    # Create a job
    job1 = service.create("job1").job
    assert job1.name == "job1"

    assert (projects_path / "job1.toml").exists()

    # Load the job
    job1 = service.load("job1").job
    assert job1.name == "job1"

    # Rename the job
    job2 = service.rename("job1", "job2").job
    assert job2.name == "job2"

    assert not (projects_path / "job1.toml").exists()
    assert (projects_path / "job2.toml").exists()

    # Duplicate the job
    job3 = service.duplicate("job2", "job3").job
    assert job3.name == "job3"

    assert (projects_path / "job3.toml").exists()

    # Delete the jobs
    service.delete("job2")
    service.delete("job3")

    assert not (projects_path / "job2.toml").exists()
    assert not (projects_path / "job3.toml").exists()

    # Delete a job that doesn't exist, shouldn't raise an error.
    service.delete("job1")

    # Try to load a non-existent job, should raise an error.
    with pytest.raises(DoesNotExistError):
        service.load("job1")
