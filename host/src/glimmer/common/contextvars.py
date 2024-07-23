# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Extensions/helpers to Python's built-in ContextVars"""

import contextlib
import functools
from contextvars import ContextVar
from typing import Any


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


def use_contextvars_decorator(values: dict[ContextVar, Any]):
    """
    Creates a new decorator that can be used to wrap a function with `use_contextvars`.

    Example:

    ```python
    my_var = ContextVar("my_var", None)

    @use_contextvars_decorator({my_var: "hello"})
    def my_fn():
        return my_var.get()

    print(my_fn())  # prints "hello"
    """

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            with use_contextvars(values):
                return fn(*args, **kwargs)

        return wrapper

    return decorator
