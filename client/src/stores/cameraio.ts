/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";

export type CameraState = {
    device: string | null;
    connected: boolean;
    error: string | null;
    snapshot_url: string | null;
    stream_url: string | null;
    controls: CameraControls | null;
};

export type CameraControls = {
    auto_exposure_mode: ControlInfo | null;
    exposure_dynamic_framerate: ControlInfo | null;
    exposure_time: ControlInfo | null;
    auto_white_balance: ControlInfo | null;
    white_balance_temperature: ControlInfo | null;
    backlight_compensation: ControlInfo | null;
    power_line_frequency: ControlInfo | null;
    brightness: ControlInfo | null;
    contrast: ControlInfo | null;
    gain: ControlInfo | null;
    gamma: ControlInfo | null;
    hue: ControlInfo | null;
    saturation: ControlInfo | null;
    sharpness: ControlInfo | null;
    other: Record<number, ControlInfo>;
};

export type ControlInfo = {
    id: number;
    name: string;
    description: string;
    writeable: boolean;
    value: boolean | number | null;
    default: boolean | number | null;
    type: "unknown" | "int" | "bool" | "menu";
    min: number | null;
    max: number | null;
    step: number | null;
    options: Record<number, string> | null;
};

export type CameraControlValues = {
    auto_exposure_mode: 0 | 1 | 2 | 3 | null;
    exposure_dynamic_framerate: boolean | null;
    exposure_time: number | null;
    auto_white_balance: boolean | null;
    white_balance_temperature: number | null;
    backlight_compensation: number | null;
    power_line_frequency: 0 | 1 | 2 | 3 | null;
    brightness: number | null;
    contrast: number | null;
    gain: number | null;
    gamma: number | null;
    hue: number | null;
    saturation: number | null;
    sharpness: number | null;
    other: Record<number, number | boolean | null>;
};

export type CameraIOState = {
    top: CameraState;
    bottom: CameraState;
    vision: CameraState;
};

export type CameraIOActions = {
    getState: () => Promise<CameraIOState>;
};

export type CameraIOStore = CameraIOState & CameraIOActions;

export const cameraioStore = create<CameraIOStore>(({ get, set }) => {
    subscribeOnConnect<[CameraIOState]>(
        "cameraio.on_state_changed",
        ([state]) => {
            set(state);
        },
        async () => {
            await get().getState();
        },
    );

    return {
        top: { connected: false, device: null, error: null, snapshot_url: null, stream_url: null, controls: null },
        bottom: { connected: false, device: null, error: null, snapshot_url: null, stream_url: null, controls: null },
        vision: { connected: false, device: null, error: null, snapshot_url: null, stream_url: null, controls: null },
        getState: async (): Promise<CameraIOState> => {
            set(await connectionCall<CameraIOState>("cameraio.get_state"));
            return get();
        },
    };
});
