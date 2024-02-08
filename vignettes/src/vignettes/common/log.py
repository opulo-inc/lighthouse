# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for pretty-printed logging."""

import colorsys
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
        caller = (
            inspect.currentframe().f_back.f_code.co_qualname  # pyright: ignore [reportOptionalMemberAccess]
        )
        caller = caller.removesuffix(".__call__")
    except AttributeError:
        caller = "unknown"

    kwargs["flush"] = True
    return rich.print(f"{thread_emoji()} {caller}():", *args, **kwargs)


class ColorWheel:
    def __init__(self, hue_step=0.05) -> None:
        self.hue = 0
        self.hue_step = hue_step

    def next(self):
        r, g, b = colorsys.hsv_to_rgb(self.hue, 1, 1)
        color = f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"
        self.hue += self.hue_step
        return color

    def __rich__(self):
        return f"[{self.next()}]"

    def __str__(self):
        return self.__rich__()
