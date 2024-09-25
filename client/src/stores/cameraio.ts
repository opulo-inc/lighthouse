/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { throttle } from "@glimmer/common/throttle";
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
    writeControls: (camera: "top" | "bottom" | "vision", values: CameraControlValues) => Promise<void> | void;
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

    const writeControls = throttle(async (camera: "top" | "bottom" | "vision", values: CameraControlValues) => {
        await connectionCall("cameraio.write_controls", { camera, values });
    }, 100);

    return {
        top: { connected: false, device: null, error: null, snapshot_url: null, stream_url: null, controls: null },
        bottom: { connected: false, device: null, error: null, snapshot_url: null, stream_url: null, controls: null },
        vision: { connected: false, device: null, error: null, snapshot_url: null, stream_url: null, controls: null },
        getState: async (): Promise<CameraIOState> => {
            set(await connectionCall<CameraIOState>("cameraio.get_state"));
            return get();
        },
        writeControls,
    };
});

export function* iterControls(camera: CameraState): Generator<[string, ControlInfo]> {
    const controlKeys: (keyof Omit<CameraControls, "other">)[] = [
        "auto_exposure_mode",
        "exposure_time",
        "exposure_dynamic_framerate",
        "auto_white_balance",
        "white_balance_temperature",
        "backlight_compensation",
        "power_line_frequency",
        "brightness",
        "contrast",
        "gain",
        "gamma",
        "hue",
        "saturation",
        "sharpness",
    ];

    for (const key of controlKeys) {
        const control = camera.controls?.[key];
        if (control != null) {
            control.description = humanControlDescriptions[key];
            yield [key, control];
        }
    }
    for (const [key, control] of Object.entries(camera.controls?.other ?? {})) {
        yield [key, control];
    }
}

const humanControlDescriptions: Record<keyof Omit<CameraControls, "other">, string> = {
    auto_exposure_mode: "Exposure mode",
    exposure_dynamic_framerate: "Auto exposure dynamic framerate",
    exposure_time: "Exposure time",
    auto_white_balance: "Auto white balance",
    white_balance_temperature: "White balance temperature",
    backlight_compensation: "Backlight compensation",
    power_line_frequency: "Power line filter frequency",
    brightness: "Brightness",
    contrast: "Contrast",
    gain: "Gain",
    gamma: "Gamma",
    hue: "Hue",
    saturation: "Saturation",
    sharpness: "Sharpness",
};
