# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from .fura import Fura
from .global_context import current_context, with_global_context


def test_current_context():
    def handle_has_current_context():
        return current_context() is not None  # type: ignore

    fura = Fura()
    context = fura.create_service_context("text")
    context = with_global_context(context)
    context.register_command("has_current_context", handle_has_current_context)

    fura.start()

    assert fura.execute_command("has_current_context").result()

    fura.stop()
