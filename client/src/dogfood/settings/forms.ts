/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import "@glimmer/elements";
import { html } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import "@glimmer/workbenches/base";
import { Formatters } from "../common/formatters";
import "../components/cameras";
import type { LightRGBA, Vec2, Vec3 } from "./schema";
import { type SimplifiedSettings, actions } from "./store";

export const Templates = {
    machineFields(settings: SimplifiedSettings, options: { isInitial?: boolean } = {}) {
        const { isInitial } = options;
        return html`<gl-field label="Serial port" caption="Full path to the serial port device.">
                <gl-text-input
                    name="serial_port"
                    value="${settings.serial_port ?? ""}"
                    ?readonly=${isInitial}></gl-text-input>
                <gl-button @--button-click=${actions.autoconfigSerialPort} ?hidden=${isInitial}>Find</gl-button>
            </gl-field>
            <gl-field label="Axis limits">
                <gl-field horizontal label="Low"> ${xyzField(settings.axes_limits_low, "axes_limits_low")} </gl-field>
                <gl-field horizontal label="High">
                    ${xyzField(settings.axes_limits_high, "axes_limits_high")}
                </gl-field>
            </gl-field>
            <gl-field label="Velocity">
                <gl-text-input
                    name="velocity_mm_s"
                    value=${settings.velocity_mm_s}
                    type="number"
                    step="0.01"
                    suffix="mm/s"></gl-text-input>
            </gl-field>
            <gl-field label="Acceleration">
                <gl-text-input
                    name="acceleration_mm_s2"
                    value=${settings.acceleration_mm_s2}
                    type="number"
                    step="0.01"
                    suffix="mm/s²"></gl-text-input>
            </gl-field>
            <gl-field label="Safe Z">
                <gl-text-input
                    name="safe_z"
                    value=${Formatters.mm(settings.safe_z)}
                    type="number"
                    step="0.001"
                    suffix="mm"></gl-text-input>
            </gl-field>
            <gl-field label="Park position"> ${xyField(settings.park_position, "park_position")} </gl-field>
            <gl-field label="Discard position"> ${xyField(settings.discard_position, "discard_position")} </gl-field>
            <gl-field
                label="Workplane Z"
                caption="Z-height of the workplane, should be set to the height of the calibration board">
                <gl-text-input
                    name="workplane_z"
                    value=${Formatters.mm(settings.workplane_z)}
                    type="number"
                    step="0.001"
                    suffix="mm"></gl-text-input>
            </gl-field>
            <gl-field label="Pick dwell time">
                <gl-text-input
                    name="pick_dwell_time"
                    value=${settings.pick_dwell_time}
                    type="number"
                    step="0.001"
                    suffix="s"></gl-text-input>
            </gl-field>
            <gl-field label="Place dwell time">
                <gl-text-input
                    name="place_dwell_time"
                    value=${settings.place_dwell_time}
                    type="number"
                    step="0.001"
                    suffix="s"></gl-text-input>
            </gl-field>
            <gl-field
                label="Left nozzle offset"
                caption=${isInitial
                    ? "Will be calibrated during the next steps"
                    : "Can be calibrated using machine setup"}>
                ${xyField(settings.left_nozzle_offset, "left_nozzle_offset")}
            </gl-field>
            <gl-field
                label="Right nozzle offset"
                caption=${isInitial
                    ? "Will be calibrated during the next steps"
                    : "Can be calibrated using machine setup"}>
                ${xyField(settings.right_nozzle_offset, "right_nozzle_offset")}
            </gl-field>
            <gl-field
                label="Homing fiducial hunt position"
                caption="Physical, uncalibrated coordinates for where to start looking for the homing fiducial.">
                ${xyField(settings.homing_fiducial_hunt_position, "homing_fiducial_hunt_position")}
            </gl-field>
            <gl-field
                label="Homing fiducial nominal position"
                caption="After visually homing, this is the 'true' calibrated position. Changing this invalidates positions of other items, like the bottom camera and feeders.">
                ${xyField(settings.nominal_homing_fiducial_position, "nominal_homing_fiducial_position")}
            </gl-field>
            <gl-field
                label="Homing fiducial light sensitivity"
                caption="Used by machine vision to detect the homing fiducial">
                <gl-slider
                    step="0.01"
                    min="0"
                    max="1"
                    name="homing_fiducial_light_sensitivity"
                    value=${settings.homing_fiducial_light_sensitivity ?? 0}></gl-slider>
            </gl-field>
            <gl-field label="Homing fiducial diameter" caption="Used by machine vision to detect the homing fiducial">
                <gl-text-input
                    type="number"
                    step="0.01"
                    name="homing_fiducial_diameter"
                    value=${settings.homing_fiducial_diameter ?? 1}></gl-text-input>
            </gl-field>
            <gl-field label="Homing fiducial margin" caption="Used by machine vision to detect the homing fiducial">
                <gl-text-input
                    type="number"
                    step="0.01"
                    name="homing_fiducial_margin"
                    value=${settings.homing_fiducial_margin ?? 0.25}></gl-text-input>
            </gl-field>`;
    },
    topCameraFields(settings: SimplifiedSettings, options: { isInitial?: boolean } = {}) {
        const { isInitial } = options;
        return html` <df-cameras show-top></df-cameras>
            <gl-field label="Device" caption="Full path to the camera device.">
                <gl-text-input
                    name="top_camera_device"
                    value="${settings.top_camera_device ?? ""}"
                    ?readonly=${isInitial}></gl-text-input>
                <gl-button @--button-click=${async () => await actions.autoconfigCamera("top")} ?hidden=${isInitial}>
                    Find
                </gl-button>
            </gl-field>
            <gl-field label="Rotation">
                <gl-combobox name="top_camera_rotation" value=${settings.top_camera_rotation ?? 0}>
                    <gl-menu-item value="0">0</gl-menu-item>
                    <gl-menu-item value="90">90</gl-menu-item>
                    <gl-menu-item value="180">180</gl-menu-item>
                    <gl-menu-item value="270">270</gl-menu-item>
                </gl-combobox>
            </gl-field>
            <gl-field label="Flip horizontal">
                <gl-switch
                    name="top_camera_flip_horizontal"
                    ?checked=${settings.top_camera_flip_horizontal}></gl-switch>
            </gl-field>
            <gl-field label="Flip vertical">
                <gl-switch name="top_camera_flip_vertical" ?checked=${settings.top_camera_flip_vertical}></gl-switch>
            </gl-field>
            <gl-field label="Exposure">
                <gl-text-input
                    type="number"
                    step="1"
                    name="top_camera_exposure"
                    value=${settings.top_camera_exposure}></gl-text-input>
            </gl-field>
            <gl-field label="Gain">
                <gl-text-input
                    type="number"
                    step="1"
                    name="top_camera_gain"
                    value=${settings.top_camera_gain}></gl-text-input>
            </gl-field>
            <gl-field label="Gamma">
                <gl-text-input
                    type="number"
                    step="1"
                    name="top_camera_gamma"
                    value=${settings.top_camera_gamma}></gl-text-input>
            </gl-field>
            <gl-field label="Brightness">
                <gl-text-input
                    type="number"
                    step="1"
                    name="top_camera_brightness"
                    value=${settings.top_camera_brightness}></gl-text-input>
            </gl-field>
            <gl-field label="Contrast">
                <gl-text-input
                    type="number"
                    step="1"
                    name="top_camera_contrast"
                    value=${settings.top_camera_contrast}></gl-text-input>
            </gl-field>
            <gl-field label="Saturation">
                <gl-text-input
                    type="number"
                    step="1"
                    name="top_camera_saturation"
                    value=${settings.top_camera_saturation}></gl-text-input>
            </gl-field>
            <gl-field
                label="Pixels per mm"
                caption=${isInitial
                    ? "Will be calibrated during the next steps"
                    : "Can be calibrated using machine setup"}>
                <gl-text-input
                    type="number"
                    step="0.0001"
                    name="top_camera_pixels_per_mm"
                    value=${settings.top_camera_pixels_per_mm}
                    suffix="px/mm"></gl-text-input>
            </gl-field>
            <gl-field label="Settle time">
                <gl-text-input
                    type="number"
                    step="0.001"
                    name="top_camera_settle_time"
                    value=${settings.top_camera_settle_time}
                    suffix="s"></gl-text-input>
            </gl-field>
            <gl-field label="Focal Z">
                <gl-text-input
                    type="number"
                    step="0.001"
                    name="top_camera_focal_z"
                    value=${settings.top_camera_focal_z}
                    suffix="mm"></gl-text-input>
            </gl-field>
            <gl-field label="Light" class="is-color">
                ${rgbwField(settings.top_camera_light ?? null, "top_camera_light")}
            </gl-field>`;
    },
    bottomCameraFields(settings: SimplifiedSettings, options: { isInitial?: boolean } = {}) {
        const { isInitial } = options;
        return html` <df-cameras show-bottom></df-cameras>
            <gl-field label="Device" caption="Full path to the camera device">
                <gl-text-input
                    name="bottom_camera_device"
                    value="${settings.bottom_camera_device ?? ""}"
                    ?readonly=${isInitial}></gl-text-input>
                <gl-button @--button-click=${async () => await actions.autoconfigCamera("top")} ?disabled=${isInitial}>
                    Find
                </gl-button>
            </gl-field>
            <gl-field label="Rotation">
                <gl-combobox name="bottom_camera_rotation" value=${settings.bottom_camera_rotation ?? 0}>
                    <gl-menu-item value="0">0</gl-menu-item>
                    <gl-menu-item value="90">90</gl-menu-item>
                    <gl-menu-item value="180">180</gl-menu-item>
                    <gl-menu-item value="270">270</gl-menu-item>
                </gl-combobox>
            </gl-field>
            <gl-field label="Flip horizontal">
                <gl-switch
                    name="bottom_camera_flip_horizontal"
                    ?checked=${settings.bottom_camera_flip_horizontal}></gl-switch>
            </gl-field>
            <gl-field label="Flip vertical">
                <gl-switch
                    name="bottom_camera_flip_vertical"
                    ?checked=${settings.bottom_camera_flip_vertical}></gl-switch>
            </gl-field>
            <gl-field label="Exposure">
                <gl-text-input
                    type="number"
                    step="1"
                    name="bottom_camera_exposure"
                    value=${settings.bottom_camera_exposure}></gl-text-input>
            </gl-field>
            <gl-field label="Gain">
                <gl-text-input
                    type="number"
                    step="1"
                    name="bottom_camera_gain"
                    value=${settings.bottom_camera_gain}></gl-text-input>
            </gl-field>
            <gl-field label="Gamma">
                <gl-text-input
                    type="number"
                    step="1"
                    name="bottom_camera_gamma"
                    value=${settings.bottom_camera_gamma}></gl-text-input>
            </gl-field>
            <gl-field label="Brightness">
                <gl-text-input
                    type="number"
                    step="1"
                    name="bottom_camera_brightness"
                    value=${settings.bottom_camera_brightness}></gl-text-input>
            </gl-field>
            <gl-field label="Contrast">
                <gl-text-input
                    type="number"
                    step="1"
                    name="bottom_camera_contrast"
                    value=${settings.bottom_camera_contrast}></gl-text-input>
            </gl-field>
            <gl-field label="Saturation">
                <gl-text-input
                    type="number"
                    step="1"
                    name="bottom_camera_saturation"
                    value=${settings.bottom_camera_saturation}></gl-text-input>
            </gl-field>
            <gl-field
                label="Pixels per mm"
                caption=${isInitial
                    ? "Will be calibrated during the next steps"
                    : "Can be calibrated using machine setup"}>
                <gl-text-input
                    type="number"
                    step="0.001"
                    name="bottom_camera_pixels_per_mm"
                    value=${settings.bottom_camera_pixels_per_mm}
                    suffix="px/mm"></gl-text-input>
            </gl-field>
            <gl-field label="Settle time">
                <gl-text-input
                    type="number"
                    step="0.001"
                    name="bottom_camera_settle_time"
                    value=${settings.bottom_camera_settle_time}
                    suffix="s"></gl-text-input>
            </gl-field>
            <gl-field label="Focal Z">
                <gl-text-input
                    type="number"
                    step="0.001"
                    name="bottom_camera_focal_z"
                    value=${settings.bottom_camera_focal_z}
                    suffix="mm"></gl-text-input>
            </gl-field>
            <gl-field
                label="Bottom camera position"
                caption=${isInitial
                    ? "Will be calibrated during the next steps"
                    : "Can be calibrated using machine setup"}>
                ${xyField(settings.bottom_camera_position, "bottom_camera_position")}
            </gl-field>
            <gl-field label="Light" class="is-color">
                ${rgbwField(settings.bottom_camera_light ?? null, "bottom_camera_light")}
            </gl-field>`;
    },
};

export function formToSimplifiedSettings(form: HTMLFormElement): SimplifiedSettings | null {
    if (!form.checkValidity()) {
        return null;
    }

    const data = getFormData(form);

    /* TODO: I don't love this logic living here, but it's fine for now. We should use Zod or something at some
     * point. */
    FieldDataHelpers.emptyStringAsNull(data, "serial_port");
    FieldDataHelpers.xyzToVec3(data, "axes_limits_low");
    FieldDataHelpers.xyzToVec3(data, "axes_limits_high");
    FieldDataHelpers.xyToVec2(data, "park_position");
    FieldDataHelpers.xyToVec2(data, "discard_position");
    FieldDataHelpers.xyToVec2(data, "nominal_homing_fiducial_position");
    FieldDataHelpers.xyToVec2(data, "homing_fiducial_hunt_position");
    FieldDataHelpers.xyToVec2(data, "left_nozzle_offset");
    FieldDataHelpers.xyToVec2(data, "right_nozzle_offset");
    FieldDataHelpers.emptyStringAsNull(data, "top_camera_device");
    FieldDataHelpers.stringToNumber(data, "top_camera_rotation");
    FieldDataHelpers.rgbwToArray(data, "top_camera_light");
    FieldDataHelpers.emptyStringAsNull(data, "bottom_camera_device");
    FieldDataHelpers.stringToNumber(data, "bottom_camera_rotation");
    FieldDataHelpers.xyToVec2(data, "bottom_camera_position");
    FieldDataHelpers.rgbwToArray(data, "bottom_camera_light");
    for (const key of [
        "top_camera_exposure",
        "top_camera_gain",
        "top_camera_gamma",
        "top_camera_brightness",
        "top_camera_contrast",
        "top_camera_saturation",
        "bottom_camera_exposure",
        "bottom_camera_gain",
        "bottom_camera_gamma",
        "bottom_camera_brightness",
        "bottom_camera_contrast",
        "bottom_camera_saturation",
    ]) {
        FieldDataHelpers.NaNAsNull(data, key);
    }

    return data as unknown as SimplifiedSettings;
}

export const FieldDataHelpers = {
    NaNAsNull(data: Record<string, unknown>, key: string) {
        data[key] = isNaN(data[key] as number) ? null : data[key];
    },
    emptyStringAsNull(data: Record<string, unknown>, key: string) {
        data[key] = !data[key] ? null : data[key];
    },
    stringToNumber(data: Record<string, unknown>, key: string) {
        data[key] = data[key] ? Number(data[key]) : null;
    },
    xyToVec2(data: Record<string, unknown>, key: string) {
        const { x, y } = (data[key] as { x: number; y: number }) ?? { x: 0, y: 0 };
        data[key] = [x, y];
    },
    xyzToVec3(data: Record<string, unknown>, key: string) {
        const { x, y, z } = (data[key] as { x: number; y: number; z: number }) ?? { x: 0, y: 0, z: 0 };
        data[key] = [x, y, z];
    },
    rgbwToArray(data: Record<string, unknown>, key: string) {
        const { r, g, b, w } = (data[key] as { r: number; g: number; b: number; w: number }) ?? {
            r: 0,
            g: 0,
            b: 0,
            w: 0,
        };
        data[key] = [r, g, b, w];
    },
};

export function xyField(xy: Vec2 | null, name: string) {
    const [x, y] = xy ?? [0, 0];
    return html`
        <label class="x">X</label>
        <gl-text-input
            name="${name}.x"
            value=${Formatters.mm(x)}
            type="number"
            step="0.001"
            suffix="mm"></gl-text-input>
        <label class="y">Y</label>
        <gl-text-input
            name="${name}.y"
            value=${Formatters.mm(y)}
            type="number"
            step="0.001"
            suffix="mm"></gl-text-input>
    `;
}

export function xyzField(xyz: Vec3 | null, name: string) {
    const [x, y, z] = xyz ?? [0, 0, 0];
    return html`
        <label class="x">X</label>
        <gl-text-input
            name="${name}.x"
            value=${Formatters.mm(x)}
            type="number"
            step="0.001"
            suffix="mm"></gl-text-input>
        <label class="y">Y</label>
        <gl-text-input
            name="${name}.y"
            value=${Formatters.mm(y)}
            type="number"
            step="0.001"
            suffix="mm"></gl-text-input>
        <label class="z">Z</label>
        <gl-text-input
            name="${name}.z"
            value=${Formatters.mm(z)}
            type="number"
            step="0.001"
            suffix="mm"></gl-text-input>
    `;
}

export function rgbwField(rgbw: LightRGBA | null, name: string) {
    const [r, g, b, w] = rgbw ?? [0, 0, 0, 0];
    return html`
        <label class="r">R</label>
        <gl-text-input name="${name}.r" value=${r} type="number" step="1" min="0" max="255"></gl-text-input>
        <label class="g">G</label>
        <gl-text-input name="${name}.g" value=${g} type="number" step="1" min="0" max="255"></gl-text-input>
        <label class="b">B</label>
        <gl-text-input name="${name}.b" value=${b} type="number" step="1" min="0" max="255"></gl-text-input>
        <label class="w">W</label>
        <gl-text-input name="${name}.w" value=${w} type="number" step="1" min="0" max="255"></gl-text-input>
    `;
}
