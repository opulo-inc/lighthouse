/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/* See host/src/glimmer/dogfood/app/job/schema.py */

import type { Vec2, Vec3 } from "../common/geometry";

export type Job = {
    boards: Board[];
    parts: Part[];
    feeders: Feeder[];
};

export type Part = {
    name: string;
    thickness: number;
    size: Vec2;
    nozzle: string;
    light_sensitivity: number;
    rotation_in_tape: number;
    use_visual_align: boolean;
};

export type Feeder = {
    name: string;
    part: string | null;
    pick_position: Vec3 | null;
    feed_distance_mm: number;
    type: string;
    nozzle: string;
    rotation_in_tape: number;
    photon_address: number | null;
    is_enabled: boolean;
    is_initialized: boolean;
    is_confirmed: boolean;
    has_valid_config: boolean;
    is_ready_for_preflight: boolean;
    is_ready_for_flight: boolean;
};

export type Board = {
    name: string;
    is_enabled: boolean;
    position: Vec2;
    rotation: number;
    is_pose_confirmed: boolean;
    fiducials: Fiducial[];
    placements: Placement[];
};

export type Fiducial = {
    board_name: string;
    name: string;
    is_enabled: boolean;
    position: Vec2;
    light_sensitivity: number;
    diameter: number;
    world_position: Vec2;
};

export type Placement = {
    board_name: string;
    name: string;
    is_enabled: boolean;
    part: string | null;
    nozzle: string | null;
    position: Vec2;
    rotation: number;
    value: string | null;
    package: string | null;
    is_placeable: boolean;
    world_position: Vec2;
    world_rotation: number;
};
