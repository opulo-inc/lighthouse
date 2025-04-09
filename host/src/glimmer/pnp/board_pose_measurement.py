# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


# TODO: At some point we should allow using non-fiducial markers to do calibration, like plated through holes.

from glimmer.common.geometry import Vec2D
from glimmer.pnp.errors import PickAndPlaceError
from glimmer.pnp.vision.result import raise_if_failure

from .board_pose import BoardPose
from .pnp import PickAndPlace


class BoardPoseMeasurer:
    """A helper for triangulating a board by measuring marker points on a PCB and creating a `BoardPose`."""

    def __init__(self, pnp: PickAndPlace):
        super().__init__()
        self.pnp = pnp
        self.measurements: dict[str, tuple[Vec2D, Vec2D]] = {}

    def measure_fiducial(self, ref: str, *, board_position: Vec2D, approx_world_position: Vec2D) -> None | Vec2D:
        self.pnp.move_xy(*approx_world_position)

        result = self.pnp.seek_fiducial(approx_world_position)

        result = raise_if_failure(result, PickAndPlaceError("couldn't locate fiducial"))

        self.add_measurement(ref, board_position=board_position, world_position=result.next_measurement_position)

        return result.next_measurement_position

    def add_measurement(self, ref: str, *, board_position: Vec2D, world_position: Vec2D):
        self.measurements[ref] = (board_position, world_position)

    def estimate_board_pose(self):
        return BoardPose.create_from_corresponding_points(
            board_points=[board for board, _ in self.measurements.values()],
            world_points=[world for _, world in self.measurements.values()],
        )


def _main():
    from rich import print

    from glimmer.leash import Lumen
    from glimmer.leash.console_jogger import ConsoleJogger

    lumen = Lumen()
    pnp = lumen.pnp
    measurer = BoardPoseMeasurer(pnp)

    fids = {
        "FID1": Vec2D(62.5000, 5.0000),
        "FID2": Vec2D(12.5000, 70.0000),
        "FID3": Vec2D(62.5000, 70.0000),
    }

    with lumen:
        print("this tests board triangulation using the FTP board")
        input("make sure machine is safe to home, then press enter to continue")
        pnp.calibrate_xy()

        jogger = ConsoleJogger.create_head_jogger(pnp=pnp, save_snapshot_after_move="snapshot-top.webp")

        for fid, board_position in fids.items():
            print(f"Locating fiducial {fid} at board position {board_position}")
            jogger.cmdloop(
                f"Jog to the rough location of {fid}, then use q to continue. snapshot-top.webp is updated after every move."
            )

            print("Performing fiducial seek...")
            final = measurer.measure_fiducial(
                fid,
                board_position=board_position,
                approx_world_position=pnp.state().head_position,
            )
            print(f"Located {fid} at {final}")

        print("Estimating board pose...")
        pose = measurer.estimate_board_pose()

        print(f"Estimated: {pose}")

        print("Taking snapshots of re-projected fiducial positions")

        for fid, board_position in fids.items():
            pnp.move_xy(*pose.board_to_world(board_position))
            save_as = f"snapshot-{fid}.webp"
            pnp.take_snapshot("top", save_as=save_as, annotate_pose=True)
            print(f"saved {save_as}")

        print("done!")


if __name__ == "__main__":
    _main()
