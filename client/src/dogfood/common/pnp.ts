/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { identitySpatialTransform, type SpatialTransform } from "./geometry";

export type BoardPose = {
    world: SpatialTransform;
};

export const emptyBoardPose = (): BoardPose => ({
    world: identitySpatialTransform(),
});
