/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";

import type { ExceptionInfo } from "@glimmer/dogfood/common/exception-info";
import type { Vec2 } from "@glimmer/dogfood/common/geometry";
import type { Result } from "@glimmer/dogfood/common/result";

import { createActivityStore } from "../../stores/framework";
import type { MeasureNozzleXYOptions } from "../common/nozzles";

export type { MeasureNozzleXYOptions };

export type CheckBottomCameraState = "initial" | "calibrating" | "calibrated" | "errored" | "confirmed" | "skipped";
export type CheckBottomCamera = {
    state: CheckBottomCameraState;
    options: MeasureNozzleXYOptions;
    result: CameraCalibrationResult | null;
};

export type CameraCalibration = {
    image: string | null;
    image_size: [number, number];
    pixels_per_mm: number;
    position: Vec2;
    is_y_flipped: boolean;
};

export type CameraCalibrationError = {
    message: string;
    image?: string | null;
    error: ExceptionInfo | null;
};

export type CameraCalibrationResult = Result<CameraCalibration, CameraCalibrationError>;

export type Store = CheckBottomCamera & {
    busy: boolean;
    lastActionWasCalibrate: boolean;
    start: () => Promise<void>;
    calibrate: () => Promise<void>;
    adjustOptions: (options: MeasureNozzleXYOptions) => Promise<void>;
    confirm: () => Promise<void>;
    skip: () => Promise<void>;
    cancel: () => Promise<void>;
};

export const store = create<Store>(({ set }) => {
    const activity = createActivityStore<CheckBottomCamera>("check_bottom_camera");
    const { run } = activity.get();

    activity.subscribe(({ state, meta: { running_action, completed_action } }) => {
        set({
            ...state,
            busy: !!running_action,
            lastActionWasCalibrate: completed_action?.name == "calibrate",
        });
    });

    return {
        state: "initial",
        options: { light_sensitivity: 0, diameter: 0 },
        result: null,
        busy: false,
        lastActionWasCalibrate: false,

        start: async () => await run("start"),
        calibrate: async () => await run("calibrate"),
        adjustOptions: async (options) => await run("adjust_options", { options }),
        confirm: async () => await run("confirm"),
        skip: async () => await run("skip"),
        cancel: async () => await run("cancel"),
    };
});
