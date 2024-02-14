# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for pretty-printed logging."""

import inspect
import threading

import rich

ANIMALS = list(
    "🐶🐱🐭🐹🐰🦊🐻🐼🐨🐯🦁🐮🐷🐽🐸🐵🐔🐧🐦🐤🪿🦆🦉🦇🦇🐺🐗🐴🦄🫎🐝🪱🐛🦋🐌🐞🐜🪰🪲🪳🦟🦗🕷️🕸️🦂🐢🐍🦎🦖🦕🐙🦑🪼🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🦭🐊🐅🐆🦓🦍🦧🦣🐘🦛🦏🐪🐫🦒🦘🦬🐃🐂🐄🫏🐎🐖🐏🐑🦙🐐🦌🐕🐩🐈🐓🦃🦤🦚🦜🦢🦩🕊️🐇🦝🦨🦡🦫🦦🦥🐁🐀🐿️🦔🐉🐲"
)
ANIMALS_LEFT = []
THREAD_EMOJI = {}


def thread_emoji(thread_id=None):
    """Cute little helper that assigns each thread a unique emoji."""
    if thread_id is None and threading.current_thread() is threading.main_thread():
        return "⭐️"

    if thread_id is None:
        thread_id = threading.get_native_id()

    if thread_id not in THREAD_EMOJI:
        if not ANIMALS_LEFT:
            ANIMALS_LEFT[:] = reversed(ANIMALS)

        THREAD_EMOJI[thread_id] = ANIMALS_LEFT.pop()

    return THREAD_EMOJI[thread_id]


def log(*args, **kwargs):
    """print() wrapper to help with dev/debugging"""
    try:
        caller_fn = inspect.currentframe().f_back  # pyright: ignore [reportOptionalMemberAccess]
        caller = caller_fn.f_code.co_qualname  # pyright: ignore [reportOptionalMemberAccess]
        caller = caller.removesuffix(".__call__")
        caller = caller.replace(".<locals>", "()")
    except AttributeError:
        caller = "unknown"

    kwargs["flush"] = True
    return rich.print(f"{thread_emoji()} {caller}():", *args, **kwargs)
