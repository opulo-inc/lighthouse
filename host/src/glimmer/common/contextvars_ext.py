# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Extensions/helpers to Python's built-in ContextVars"""

import contextlib
from contextvars import ContextVar
from typing import Any

# TODO: In Python 3.14, contextvars can be used as contextmanagers, which should simplify all this code.


@contextlib.contextmanager
def use_contextvar[T](var: ContextVar[T], value: T):
    """
    A context manager that sets a contextvar on enter and resets it on exit.

    This is useful in situations where using `copy_context` and `context.run` isn't ideal, like in temporarily setting
    context variables while otherwise leaving the context the same.
    """
    token = var.set(value)
    try:
        yield
    finally:
        var.reset(token)


@contextlib.contextmanager
def use_contextvars(values: dict[ContextVar, Any]):
    """
    A context manager that sets contextvars on enter and resets them on exit.

    This can be used in situations where `contextvars.Context.run()` isn't exactly the right primitive.

    Example:

    ```python
    my_var = ContextVar("my_var", None)

    with use_contextvars({my_var: "hello"}):
        print(my_var.get())  # prints "hello"

    print(my_var.get())  # prints None
    ```
    """
    reset_tokens = [var.set(value) for var, value in values.items()]
    try:
        yield
    finally:
        _ = [token.var.reset(token) for token in reset_tokens]
