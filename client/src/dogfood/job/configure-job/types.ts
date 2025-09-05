/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export type JobConfig = {
    boards: Record<string, BoardConfig>;
    parts: Record<string, PartConfig>;
    use_visual_home: boolean;
    use_visual_nozzle_calibration: boolean;
};

export type BoardConfig = {
    name: string;
    is_enabled: boolean;
    fiducials: Record<string, FiducialConfig>;
    placements: Record<string, PlacementConfig>;
    rough_position: [number, number];
    rough_rotation: number;

    use_visual_positioning: boolean;
};

export type FiducialConfig = {
    reference: string;
    position: [number, number];
    diameter: number;
    light_sensitivity: number;
    is_enabled: boolean;
};

export type PlacementConfig = {
    reference: string;
    value: string;
    package: string | null;
    position: [number, number];
    rotation: number;
    part: string | null;
    is_enabled: boolean;
    is_fiducial: boolean;
};

export type PartConfig = {
    name: string;
    size: [number, number] | number;
    thickness: number;
    light_sensitivity: number;
    use_visual_align: boolean;
    nozzle: "left" | "right";
};

export type FeedersConfig = {
    feeders: Record<string, FeederConfig>;
};

export type FeederConfig = {
    name: string;
    photon_address: number;
    is_enabled: boolean;
    part_name: string | null;
    pick_xyz: [number, number, number] | null;
    feed_distance_mm: number;
};
