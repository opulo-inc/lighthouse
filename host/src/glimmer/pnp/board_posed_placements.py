# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any, Literal

from glimmer.common import colormaps
from glimmer.common.canvas2d import Color
from glimmer.common.math import BBox2D, Vec2D
from glimmer.common.paths import PathLikeOrStr
from glimmer.vision.annotation import Annotator
from glimmer.vision.camera_pose import CameraPose, HasCameraPose
from glimmer.vision.image import VisionImage
from glimmer.vision.spatial_transform import SpatialTransform

from .board_pose import BoardPose
from .placement_info import PlacementInfo
from .pnp import PickAndPlace


class BoardPosedPlacements:
    """Combines a BoardPose with a set of Placements to map them into world space, allowing machine positioning based
    on placement locations."""

    board_pose: BoardPose
    placements: dict[str, PlacementInfo]

    def __init__(self, *, board_pose: BoardPose, placements: Iterable[PlacementInfo] | Mapping[Any, PlacementInfo]):
        super().__init__()
        self.board_pose = board_pose

        if isinstance(placements, Mapping):
            self.placements = {p.reference: p for p in placements.values()}
        else:
            self.placements = {p.reference: p for p in placements}

    def bbox(self, *, include_origin: bool = True) -> BBox2D:
        local_points = [p.position for p in self.placements.values()]
        if include_origin:
            local_points.append(Vec2D(0, 0))

        return BBox2D.from_points(*local_points)

    def world_bbox(self, *, include_origin: bool = True) -> BBox2D:
        return BBox2D.from_points(
            *(self.board_pose.board_to_world(p) for p in self.bbox(include_origin=include_origin).corners)
        )

    def get_placement(self, placement: PlacementInfo | str):
        if isinstance(placement, str):
            return self.placements[placement]
        return placement

    def placement_to_world_transform(self, placement: PlacementInfo | str) -> SpatialTransform:
        placement = self.get_placement(placement)
        b2l = placement.local().forward
        w2b = self.board_pose.world.forward
        return SpatialTransform.create(forward=w2b @ b2l)

    def placement_world_position(self, placement: PlacementInfo | str) -> Vec2D:
        placement = self.get_placement(placement)
        return self.board_pose.board_to_world(placement.position)

    def placement_to_image_transform(
        self, placement: PlacementInfo | str, camera_pose: HasCameraPose | CameraPose
    ) -> SpatialTransform:
        placement = self.get_placement(placement)
        b2i = self.board_pose.board_to_image_transform(camera_pose).forward
        b2l = placement.local().forward
        l2i = b2i @ b2l
        return SpatialTransform.create(forward=l2i)

    def draw_placement(
        self,
        *,
        annotator: Annotator,
        placement: PlacementInfo | str,
        color: Color | None = None,
        radius: float = 1,
        label: Literal["ref", "position", "full"] | None = "full",
    ):
        placement = self.get_placement(placement)
        p2i = self.placement_to_image_transform(
            placement=placement,
            camera_pose=annotator.camera_pose,
        )

        match label:
            case "ref":
                label_txt = placement.reference
            case "position":
                label_txt = f"{placement.position.x}, {placement.position.y}, {placement.rotation}°"
            case "full":
                label_txt = f"{placement.reference}\n{placement.value}\n{placement.position.x}, {placement.position.y}, {placement.rotation}°"
            case _:
                label_txt = ""

        annotator.draw_reticle_marker(
            space=p2i.forward,
            position=Vec2D(0, 0),
            direction=Vec2D(1, 0),
            radius=radius,
            label=label_txt,
            color=color,
        )

    def draw_placements(self, *, annotator: Annotator, **kwargs):
        for placement in self.placements.values():
            self.draw_placement(annotator=annotator, placement=placement, **kwargs)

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
            color=color,
        )

        annotator.draw_reticle_marker(
            space=b2i.forward,
            position=(0, 0),
            direction=Vec2D(1, 0),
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

    def snapshot_placement(
        self,
        *,
        pnp: PickAndPlace,
        placement: PlacementInfo | str,
        create_annotations: bool = True,
        save_as: PathLikeOrStr | None = None,
        **kwargs,
    ):
        """Takes a snapshot of the given placement using the pick and place top camera."""
        placement = self.get_placement(placement)
        position = self.placement_world_position(placement)

        pnp.move_xy(*position, safe_z=True)

        img = pnp.take_snapshot("top")

        if create_annotations:
            ann = Annotator(img)
            ann.darken(0.1)
            ann.draw_camera_pose()
            self.draw_placement(
                annotator=ann,
                placement=placement,
                label="full",
                **kwargs,
            )
            img.add_annotation(ann, "placement")

        if save_as:
            img.save(save_as)
            if create_annotations:
                img.save_annotations(save_as)

        return img

    def snapshot_placements(
        self,
        *,
        pnp: PickAndPlace,
        placements: Iterable[PlacementInfo | str] | None = None,
        placement: PlacementInfo | str,
        create_annotations: bool = True,
        save_as: PathLikeOrStr | None = None,
    ) -> dict[str, tuple[PlacementInfo, VisionImage]]:
        """Takes snapshots of all placements or each given placement using the pick and place top camera."""
        results = {}

        if save_as is not None:
            save_as = Path(save_as)

        if placements is None:
            placements = self.placements.values()

        for n, placement_ in enumerate(placements):
            placement = self.get_placement(placement_)
            ss = self.snapshot_placement(
                pnp=pnp,
                placement=placement,
                create_annotations=create_annotations,
                save_as=save_as.with_stem(f"{save_as.stem}-{placement.reference}") if save_as is not None else None,
                color=colormaps.nth(colormaps.qualitative_light(), n),
            )
            results[placement.reference] = (placement, ss)

        return results
