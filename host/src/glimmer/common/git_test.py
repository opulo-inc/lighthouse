# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from . import git


def test_root():
    assert git.root().is_dir()


def test_describe():
    desc = git.describe(always=True)
    assert isinstance(desc, str)
