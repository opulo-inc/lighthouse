/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "../../common/geometry";

type IJogger<PositionT> = {
    name: string;
    was_moved: boolean;
    saved: PositionT;
    target: PositionT;
    position: PositionT;
    is_moving: boolean;
};

export type XYR = [Vec2, number];

export type JoggerXY = IJogger<Vec2>;
export type JoggerXYZ = IJogger<Vec3>;
export type JoggerXYR = IJogger<XYR>;
export type Jogger = JoggerXY | JoggerXYZ | JoggerXYR;

export const emptyJoggerXY = (): JoggerXY => ({
    name: "",
    was_moved: false,
    saved: [0, 0],
    target: [0, 0],
    position: [0, 0],
    is_moving: false,
});

export const emptyJoggerXYZ = (): JoggerXYZ => ({
    name: "",
    was_moved: false,
    saved: [0, 0, 0],
    target: [0, 0, 0],
    position: [0, 0, 0],
    is_moving: false,
});

export const emptyJoggerXYR = (): JoggerXYR => ({
    name: "",
    was_moved: false,
    saved: [[0, 0], 0],
    target: [[0, 0], 0],
    position: [[0, 0], 0],
    is_moving: false,
});
