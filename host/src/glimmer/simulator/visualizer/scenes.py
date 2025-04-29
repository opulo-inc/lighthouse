# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.simulator.state import Board, BoardState

from .nodes import (
    BoardNode,
    BottomCameraNode,
    CameraFrameNode,
    ContainerNode,
    NozzleMarkNode,
    NozzleNode,
    WorkspaceBoardsNode,
    WorkspaceNode,
    WorkspacePartsNode,
)


@dataclass(kw_only=True)
class SimulatorScene(ContainerNode):
    def __post_init__(self):
        workspace = WorkspaceNode()
        datum_board = BoardNode(
            board_state=lambda n: BoardState(
                board=Board.load("datum"),
                position=n.state.datum_board_position,
                rotation=0,
            ),
        )
        boards = WorkspaceBoardsNode()
        parts = WorkspacePartsNode()
        bottom_camera = BottomCameraNode()
        top_camera_frame = CameraFrameNode(camera_pose=lambda n: n.state.top_camera.pose())
        nozzle_mark = NozzleMarkNode()
        bottom_camera_frame = CameraFrameNode(camera_pose=lambda n: n.state.bottom_camera.pose())
        left_nozzle = NozzleNode(nozzle_state=lambda n: n.state.left_nozzle, color="#f00")
        right_nozzle = NozzleNode(nozzle_state=lambda n: n.state.right_nozzle, color="#0f0")

        self.children = [
            workspace,
            datum_board,
            boards,
            parts,
            nozzle_mark,
            bottom_camera,
            top_camera_frame,
            bottom_camera_frame,
            left_nozzle,
            right_nozzle,
        ]
