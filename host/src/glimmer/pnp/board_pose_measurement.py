# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


# TODO: At some point we should allow using non-fiducial markers to do calibration, like plated through holes.

from glimmer.common.math import Vec2D
from glimmer.pnp.pnp import PickAndPlace

from .board_pose import BoardPose


class BoardPoseMeasurer:
    """A helper for triangulating a board by measuring marker points on a PCB and creating a `BoardPose`."""

    def __init__(self, pnp: PickAndPlace):
        super().__init__()
        self.pnp = pnp
        self.measurements: dict[str, tuple[Vec2D, Vec2D]] = {}

    def measure_fiducial(self, ref: str, *, board_location: Vec2D, approx_world_location: Vec2D):
        self.pnp.move_xy(*approx_world_location)
        result = self.pnp.seek_fiducial(approx_world_location)
        self.add_measurement(ref, board_location=board_location, world_location=result.final_location)
        return result.final_location

    def add_measurement(self, ref: str, *, board_location: Vec2D, world_location: Vec2D):
        self.measurements[ref] = (board_location, world_location)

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

        for fid, board_location in fids.items():
            print(f"Locating fiducial {fid} at board location {board_location}")
            jogger.cmdloop(
                f"Jog to the rough location of {fid}, then use q to continue. snapshot-top.webp is updated after every move."
            )

            print("Performing fiducial seek...")
            final = measurer.measure_fiducial(
                fid,
                board_location=board_location,
                approx_world_location=pnp.state().head_location,
            )
            print(f"Located {fid} at {final}")

        print("Estimating board pose...")
        pose = measurer.estimate_board_pose()

        print(f"Estimated: {pose}")

        print("Taking snapshots of re-projected fiducial locations")

        for fid, board_location in fids.items():
            pnp.move_xy(*pose.board_to_world(board_location))
            save_as = f"snapshot-{fid}.webp"
            pnp.take_snapshot("top", save_as=save_as, annotate_pose=True)
            print(f"saved {save_as}")

        print("done!")


if __name__ == "__main__":
    _main()
