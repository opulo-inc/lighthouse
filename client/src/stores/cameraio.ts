/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { throttle } from "@glimmer/common/throttle";
import { create } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "./connection";

export type CameraState = {
    config: CameraConfig;
    transforms: CameraTransforms;

    supports_controls: boolean;
    controls: CameraControls | null;

    snapshot_url: string | null;

    supports_streaming: boolean;
    is_streaming: boolean;
    stream_url: string | null;
    stream_error: string | null;
};

export function makeCameraState(): CameraState {
    return {
        config: makeCameraConfig(),
        transforms: makeCameraTransforms(),
        supports_controls: false,
        controls: null,
        snapshot_url: null,
        supports_streaming: false,
        is_streaming: false,
        stream_url: null,
        stream_error: null,
    };
}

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

export type ControlValues = {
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

export type DeviceInfo = {
    path: string;
    driver: string;
    name: string;
    formats: FormatInfo[];
};

export type FormatInfo = {
    format: string;
    width: number;
    height: number;
    min_fps: number;
    max_fps: number;
};

export type CameraTransforms = {
    flip_vertical: boolean;
    flip_horizontal: boolean;
    scale: [number, number];
    rotate: 0 | 90 | 180 | 270;
    translate: [number, number];
    matrix: [number, number, number, number, number, number];
    is_default: boolean;
};

export type CameraConfig = {
    type: "null" | "external" | "virtual" | "ustreamer";
    url: string | null;
    device: string | null;
    port: number | null;
    resolution: string | null;
    format: string | null;
    desired_fps: number | null;
    min_frame_size: number | null;
    persistent: boolean | null;
    quality: number | null;
    device_timeout: number | null;
    device_error_delay: number | null;
    verbose: boolean | null;
    summary: string | null;
};

export type CameraSettings = {
    config: CameraConfig;
    transforms: CameraTransforms;
    controls: ControlValues;
};

export function makeCameraTransforms(): CameraTransforms {
    return {
        flip_vertical: false,
        flip_horizontal: false,
        scale: [1, 1],
        rotate: 0,
        translate: [0, 0],
        matrix: [1, 0, 0, 1, 0, 0],
        is_default: true,
    };
}

export function makeCameraConfig(): CameraConfig {
    return {
        type: "null",
        url: null,
        device: null,
        port: null,
        resolution: null,
        format: null,
        desired_fps: null,
        min_frame_size: null,
        persistent: null,
        quality: null,
        device_timeout: null,
        device_error_delay: null,
        verbose: null,
        summary: "null://",
    };
}

export function makeCameraControlValues(): ControlValues {
    return {
        auto_exposure_mode: null,
        exposure_dynamic_framerate: null,
        exposure_time: null,
        auto_white_balance: null,
        white_balance_temperature: null,
        backlight_compensation: null,
        power_line_frequency: null,
        brightness: null,
        contrast: null,
        gain: null,
        gamma: null,
        hue: null,
        saturation: null,
        sharpness: null,
        other: {},
    };
}

export function makeCameraSettings(): CameraSettings {
    return {
        config: makeCameraConfig(),
        transforms: makeCameraTransforms(),
        controls: makeCameraControlValues(),
    };
}

export type CameraIOState = {
    top: CameraState;
    bottom: CameraState;
    vision: CameraState;
    devices: DeviceInfo[];
};

export type CameraName = "top" | "bottom" | "vision";

export type CameraIOActions = {
    initialize: () => void;
    getState: () => Promise<CameraIOState>;
    listDevices: () => Promise<DeviceInfo[]>;
    setSettings: (camera: CameraName, settings: CameraSettings) => Promise<void> | void;
    setConfig: (camera: CameraName, config: CameraConfig) => Promise<void> | void;
    setControls: (camera: CameraName, controls: ControlValues) => Promise<void> | void;
    setTransforms: (camera: CameraName, transforms: CameraTransforms) => Promise<void> | void;
};

export type CameraIOStore = CameraIOState & CameraIOActions;

export const cameraioStore = create<CameraIOStore>(({ get, set }) => {
    const setControls = throttle(async (camera: CameraName, controls: ControlValues) => {
        await connectionCall("cameraio.set_controls", { camera, controls });
    }, 100);

    return {
        top: makeCameraState(),
        bottom: makeCameraState(),
        vision: makeCameraState(),
        devices: [],
        initialize: () => {
            subscribeOnConnect<[CameraIOState]>(
                "cameraio.on_state_changed",
                ([state]) => {
                    set(state);
                },
                async () => {
                    await get().getState();
                },
            );
        },
        getState: async () => {
            set(await connectionCall<CameraIOState>("cameraio.get_state"));
            return get();
        },
        listDevices: async () => {
            return await connectionCall<DeviceInfo[]>("cameraio.list_devices");
        },
        setConfig: async (camera, driver) => {
            return await connectionCall<void>("cameraio.set_config", { camera, driver });
        },
        setControls,
        setTransforms: async (camera, transforms) => {
            return await connectionCall<void>("cameraio.set_transforms", { camera, transforms });
        },
        setSettings: async (camera, settings) => {
            return await connectionCall<void>("cameraio.set_settings", { camera, settings });
        },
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
