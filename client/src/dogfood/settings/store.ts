/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import { type ApplyActions, type ApplyResult, type SettingsState, type SimplifiedSettings } from "./schema";

export type { ApplyActions, ApplyResult, SettingsState, SimplifiedSettings };

const { store, query, mutate, isBusy, isMutating } = create<SettingsState>("settings", {
    apply_result: null,
    pending_apply_actions: null,
    settings: {
        serial_port: null,
        axes_limits_low: [0, 0, 0],
        axes_limits_high: [0, 0, 0],
        velocity_mm_s: 0,
        acceleration_mm_s2: 0,
        safe_z: 0,
        park_position: [0, 0],
        discard_position: [0, 0],
        workplane_z: 0,
        pick_dwell_time: 0,
        place_dwell_time: 0,
        left_nozzle_offset: [0, 0],
        right_nozzle_offset: [0, 0],
        nominal_homing_fiducial_position: [0, 0],
        homing_fiducial_hunt_position: [0, 0],
        homing_fiducial_light_sensitivity: 0.5,
        homing_fiducial_diameter: 1,
        homing_fiducial_margin: 0.25,
        top_camera_device: null,
        top_camera_rotation: 0,
        top_camera_flip_horizontal: false,
        top_camera_flip_vertical: false,
        top_camera_exposure: null,
        top_camera_gain: null,
        top_camera_gamma: null,
        top_camera_brightness: null,
        top_camera_contrast: null,
        top_camera_saturation: null,
        top_camera_pixels_per_mm: 0,
        top_camera_settle_time: 0,
        top_camera_focal_z: 0,
        top_camera_light: [0, 0, 0, 0],
        bottom_camera_device: null,
        bottom_camera_rotation: 0,
        bottom_camera_flip_horizontal: false,
        bottom_camera_flip_vertical: false,
        bottom_camera_exposure: null,
        bottom_camera_gain: null,
        bottom_camera_gamma: null,
        bottom_camera_brightness: null,
        bottom_camera_contrast: null,
        bottom_camera_saturation: null,
        bottom_camera_pixels_per_mm: 0,
        bottom_camera_settle_time: 0,
        bottom_camera_focal_z: 0,
        bottom_camera_position: [0, 0],
        bottom_camera_light: [0, 0, 0, 0],
    },
});

export { isBusy, isMutating, store };

export const selectors = {
    all: store.select((state: SettingsState) => state),
};

export const actions = {
    async get() {
        return await query<SettingsState>("get");
    },
    async save(settings: SimplifiedSettings) {
        return await mutate<SettingsState>("save", { settings });
    },
    async saveAndApply(settings: SimplifiedSettings) {
        return await mutate<SettingsState>("save_and_apply", { settings });
    },
    async autoconfigSerialPort() {
        return await mutate("autoconfig_serial_port");
    },
    async autoconfigCamera(which: "top" | "bottom") {
        return await mutate("autoconfig_camera", { which });
    },
};
