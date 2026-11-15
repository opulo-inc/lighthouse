# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import sys
from collections.abc import Sequence
from os import PathLike
from pathlib import Path

import pytest

from glimmer.common import resources

from .main import main


@pytest.fixture
def workdir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def run(capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch):

    def _run(*args: Sequence[str | PathLike], code: int = 0):
        try:
            monkeypatch.setattr(sys, "argv", ["glimmer-openpnp-importer", *args])
            sys.argv = ["", *(str(arg) for arg in args)]
            assert main() == code

        except SystemExit as e:
            if e.code != code:
                raise

        return capsys.readouterr()

    return _run


def test_help(run):
    run("--help")


def test_no_args(run):
    run(code=2)


def test_invalid_path(run):
    run("nonexistent/path", code=1)


def test_v3(workdir, run):
    run(resources.path("v3"))
    assert (workdir / "settings.toml").read_text() == resources.read_text("v3/settings.expected.toml")
    assert (workdir / "project.toml").read_text() == resources.read_text("v3/job.expected.toml")
