/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "../../common/geometry";

export type Jogger<T extends Vec2 | Vec3 = Vec2 | Vec3> = {
    name: string;
    was_moved: boolean;
    saved: T;
    target: T;
    position: T;
    is_moving: boolean;
};

export type JoggerXY = Jogger<Vec2>;
export type JoggerXYZ = Jogger<Vec3>;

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
