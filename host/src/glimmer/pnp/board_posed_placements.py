# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any, Protocol

from glimmer.common import canvas2d, colormaps
from glimmer.common.canvas2d import Color
from glimmer.common.geometry import BBox2, CameraPose, Vec2
from glimmer.vision import Annotator, VisionImage

from .board_pose import BoardPose
from .placement_info import PlacementInfo
from .placement_pose import PlacementPose


class BoardPosedPlacements:
    """Combines a `BoardPose` with a set of placements to map them into world space, allowing machine positioning based
    on placement locations.

    This is typically the ultimate goal for board triangulation, as it encapsulates the board's physical location and
    orientation along with the locations and orientations of all placements *in world space*. Altogether this makes
    the "placing" aspect of pick and place possible.
    """

    board_pose: BoardPose
    placements: dict[str, PlacementPose]

    def __init__(self, *, board_pose: BoardPose, placements: Iterable[PlacementInfo] | Mapping[Any, PlacementInfo]):
        super().__init__()
        self.board_pose = board_pose

        if isinstance(placements, Mapping):
            placements = placements.values()

        self.placements = {p.reference: PlacementPose(p, board_pose=self.board_pose) for p in placements}

    def __getitem__(self, key: PlacementPose | PlacementInfo | str) -> PlacementPose:
        return self.get_placement(key)

    def __iter__(self) -> Iterator[PlacementPose]:
        return iter(self.placements.values())

    def get_placement(self, placement: PlacementPose | PlacementInfo | str) -> PlacementPose:
        if isinstance(placement, PlacementPose):
            placement = placement.info.reference
        if isinstance(placement, PlacementInfo):
            placement = placement.reference
        return self.placements[placement]

    def bbox(self, *, include_origin: bool = True) -> BBox2:
        local_points = [p.position for p in self]
        if include_origin:
            local_points.append(Vec2(0, 0))

        return BBox2.create_from_points(*local_points)

    def world_bbox(self, *, include_origin: bool = True) -> BBox2:
        return BBox2.create_from_points(
            *(self.board_pose.board_to_world(p) for p in self.bbox(include_origin=include_origin).corners)
        )

    def draw_placements(self, *, annotator: Annotator, **kwargs):
        for placement in self:
            placement.draw(annotator=annotator, **kwargs)

    def draw_pose_and_bbox(self, *, annotator: Annotator, color: Color | None = None):
        color = color if color is not None else annotator.next_qualitative_color()
        b2i = self.board_pose.board_to_image_transform(annotator)
        position = self.board_pose.position
        rotation = self.board_pose.rotation
        bbox = self.bbox()

        annotator.draw_polyline(
            bbox.corners,
            space=b2i.forward,
            closed=True,
            stroke_color=color,
        )

        annotator.draw_reticle_marker(
            space=b2i.forward,
            position=(0, 0),
            direction=Vec2(1, 0),
            radius=0.5,
            label=f"{position.x:0.2f}, {position.y:0.2f} {rotation.degrees:0.2f}°",
            color=color,
        )

    def draw(self, *, annotator: Annotator):
        self.draw_pose_and_bbox(annotator=annotator)
        self.draw_placements(annotator=annotator)

    def create_visualization(
        self,
        *,
        canvas_size: tuple[int, int] = (2048, 2048),
        margin=200,
    ) -> Annotator:
        """Creates a visualization of board pose and all of its placements, showing all of them in one image."""
        bb = self.world_bbox(include_origin=True)
        camera_pose = CameraPose.create_from_known_properties(
            position=bb.center,
            pixels_per_mm=((canvas_size[0] - margin) / bb.w),
            image_size=canvas_size,
        )
        annotator = Annotator.create(*canvas_size, camera_pose=camera_pose)

        self.draw(annotator=annotator)
        return annotator

    def capture_placement(
        self,
        *,
        robot: ICapturePlacementRobot,
        placement: PlacementPose | PlacementInfo | str,
        create_annotations: bool = True,
        save_as: canvas2d.FSPathLike | None = None,
        **kwargs,
    ) -> VisionImage:
        """Takes a picture of the given placement using the pick and place top camera."""
        placement = self.get_placement(placement)
        position = placement.world_position()

        robot.move(*position)
        img = robot.capture_image()

        if save_as or create_annotations:
            ann = Annotator(img)
            ann.darken(0.1)
            ann.draw_camera_pose()
            placement.draw(
                annotator=ann,
                label="full",
                **kwargs,
            )
            img.timeline.add(annotation=ann, label="placement")

        if save_as:
            img.timeline.save_chart(save_as)

        return img

    def capture_placements(
        self,
        *,
        robot: ICapturePlacementRobot,
        placements: Iterable[PlacementPose | PlacementInfo | str] | None = None,
        create_annotations: bool = True,
        save_as: canvas2d.FSPathLike | None = None,
    ) -> dict[str, tuple[PlacementInfo, VisionImage]]:
        """Takes pictures of all placements or each given placement using the pick and place top camera."""
        results = {}

        if save_as is not None:
            save_as = Path(save_as)

        if placements is None:
            placements = self

        for n, placement_ in enumerate(placements):
            placement = self.get_placement(placement_)
            ss = self.capture_placement(
                robot=robot,
                placement=placement,
                create_annotations=create_annotations,
                save_as=save_as.with_stem(f"{save_as.stem}-{placement.info.reference}")
                if save_as is not None
                else None,
                color=colormaps.nth(colormaps.qualitative_light(), n),
            )
            results[placement.info.reference] = (placement, ss)

        return results


class ICapturePlacementRobot(Protocol):
    def move(self, x: float, y: float) -> None: ...
    def capture_image(self) -> VisionImage: ...
