/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { emptyBoardPose, type BoardPose } from "@glimmer/dogfood/common/pnp";
import type { ConfirmedFiducial, Fiducial } from "./fiducials";

export type Boards = {
    boards: Record<string, Board>;
};

export type PendingBoards = {
    initial: Boards;
    boards: Record<string, ConfirmedBoard>;
};

export type ConfirmedBoards = {
    initial: Boards;
    boards: Record<string, ConfirmedBoard>;
};

export type Board = {
    name: string;
    rough_pose: BoardPose;
    fiducials: Record<string, Fiducial>;
    pose: BoardPose | null;
};

export type PendingBoard = {
    initial: Board;
    fiducials: Record<string, ConfirmedFiducial>;
};

export type PosedBoard = {
    initial: Board;
    fiducials: Record<string, ConfirmedFiducial>;
    pose: BoardPose;
};

export type ConfirmedBoard = {
    posed: PosedBoard;
};

export const emptyBoard = (): Board => ({
    name: "",
    fiducials: {},
    rough_pose: emptyBoardPose(),
    pose: null,
});

export const emptyPendingBoard = (): PendingBoard => ({
    initial: emptyBoard(),
    fiducials: {},
});

export const emptyPosedBoard = (initial?: Board): PosedBoard => ({
    initial: initial ?? emptyBoard(),
    fiducials: {},
    pose: emptyBoardPose(),
});

export const emptyBoards = (): Boards => ({
    boards: {},
});

export const emptyPendingBoards = (initial?: Boards): PendingBoards => ({
    initial: initial ?? emptyBoards(),
    boards: {},
});
