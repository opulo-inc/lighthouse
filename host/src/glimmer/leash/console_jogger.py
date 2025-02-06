# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import cmd
from typing import Literal, override

import rich.markdown
from rich import print

from glimmer.pnp.pnp import PickAndPlace


class ConsoleJogger(cmd.Cmd):
    """A simple console-based interactive jogger."""

    intro = "Interactive jogger, use `help` for details."
    prompt = "jog > "

    def __init__(self, move_abs, move_rel, get_pos):
        self._move_abs = move_abs
        self._move_rel = move_rel
        self._get_pos = get_pos

        super().__init__()

    @classmethod
    def create_head_jogger(
        cls,
        *,
        pnp: PickAndPlace,
        save_snapshot_after_move: str | Literal[False] = "snapshot-top.webp",
    ):
        def take_snapshot():
            if save_snapshot_after_move is False:
                return

            pnp.take_snapshot(
                "top",
                settle_time=0.2,
                save_as=save_snapshot_after_move,
                annotate_pose=True,
            )

        def move_abs(xy):
            pnp.move_xy(*xy)
            take_snapshot()

        def move_rel(xy):
            pnp.move_xy_relative(*xy)
            take_snapshot()

        def get_pos():
            return pnp.state().head_position

        return cls(move_abs=move_abs, move_rel=move_rel, get_pos=get_pos)

    def _parse_xy(self, arg: str) -> tuple[float, float] | None:
        try:
            res = tuple(map(float, arg.split()))
            if len(res) != 2:
                msg = "expected exactly two elements"
                raise ValueError(msg)  # noqa: TRY301

        except ValueError as err:
            print(f"could not parse `{arg}` as `x y`: {err}")
            return None
        else:
            return res

    @override
    def do_help(self, arg: str):
        funcs = (self.do_m, self.do_r, self.do_p, self.do_q)
        md = "\n".join(f" - {func.__doc__}" for func in funcs)
        print(rich.markdown.Markdown(md))

    @override
    def emptyline(self):
        self.do_p()
        return False

    def do_m(self, arg: str):
        """`m x y`                    - Move absolute, for example: `m 120 120.4`"""
        if (xy := self._parse_xy(arg)) is None:
            return

        self._move_abs(xy)
        self.do_p()

    def do_r(self, arg):
        """`r x y`                    - Move relative: for example: `r +10 -5`"""
        if (xy := self._parse_xy(arg)) is None:
            return

        self._move_rel(xy)
        self.do_p()

    def do_p(self, arg=""):
        """`p`                        - Print current position"""
        xy = self._get_pos()
        print(xy)

    def do_q(self, arg):
        """`q`, `quit`, `exit`, `done`      - Exit jogger and continue program"""
        return True

    do_quit = do_q
    do_exit = do_q
    do_done = do_q
