/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import "@glimmer/elements";
import { confirm, GlDialog, GlimmerElement, type ButtonClickEvent } from "@glimmer/elements";
import { element, html, query, state } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import "@glimmer/workbenches/base";
import { Formatters } from "../common/formatters";
import "../components/cameras";
import "../components/host-error";
import type { ErrorLike } from "../components/host-error";
import { actions as appActions } from "../stores/app";
import type { LightRGBA, Vec2, Vec3 } from "./schema";
import { default as styles } from "./settings.styles";
import { actions, isBusy, isMutating, selectors, type SimplifiedSettings } from "./store";

@element
export class DfSettings extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @watch(isMutating)
    accessor _isMutating!: boolean;

    @watch(isBusy)
    accessor _isBusy!: boolean;

    @watch(selectors.all)
    accessor _settings!: SimplifiedSettings;

    /* TODO: This should honestly be provided by the RPC controller, so that refreshing the page shows the current
     * error state. Fine for now. */
    @state()
    _error: ErrorLike | null = null;

    override render() {
        const { _settings, _isBusy, _isMutating, _error } = this;

        return html`
            <gl-tab-group>
                <gl-workbench-header>
                    <span slot="title">Settings</span>
                    <gl-tabnav slot="tabs">
                        <gl-tabnav-item value="machine" selected>Machine</gl-tabnav-item>
                        <gl-tabnav-item value="top-camera">Top camera</gl-tabnav-item>
                        <gl-tabnav-item value="bottom-camera">Bottom camera</gl-tabnav-item>
                    </gl-tabnav>
                    <gl-button slot="actions" quiet variant="danger" icon="refresh" @click=${this._handleReload}>
                        Reload
                    </gl-button>
                    <gl-button slot="actions" variant="primary" icon="save" @click=${this._handleSave}>
                        Save
                    </gl-button>
                </gl-workbench-header>
                <form @submit=${(e: Event) => e.preventDefault()} ?inert=${_isBusy}>
                    <gl-tab-panel name="machine">
                        <gl-stack padding="5 2" spacing="l">
                            <gl-field
                                label="Serial port"
                                caption="Full path to the serial port device, leave blank for auto-detection.">
                                <gl-text-input
                                    name="serial_port"
                                    value="${_settings.serial_port ?? ""}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Axis limits">
                                <gl-field horizontal label="Low">
                                    ${xyzField(_settings.axes_limits_low, "axes_limits_low")}
                                </gl-field>
                                <gl-field horizontal label="High">
                                    ${xyzField(_settings.axes_limits_high, "axes_limits_high")}
                                </gl-field>
                            </gl-field>
                            <gl-field label="Velocity">
                                <gl-text-input
                                    name="velocity_mm_s"
                                    value=${_settings.velocity_mm_s}
                                    type="number"
                                    step="0.01"
                                    suffix="mm/s"></gl-text-input>
                            </gl-field>
                            <gl-field label="Acceleration">
                                <gl-text-input
                                    name="acceleration_mm_s2"
                                    value=${_settings.acceleration_mm_s2}
                                    type="number"
                                    step="0.01"
                                    suffix="mm/s²"></gl-text-input>
                            </gl-field>
                            <gl-field label="Safe Z">
                                <gl-text-input
                                    name="safe_z"
                                    value=${Formatters.mm(_settings.safe_z)}
                                    type="number"
                                    step="0.001"
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Park position">
                                ${xyField(_settings.park_position, "park_position")}
                            </gl-field>
                            <gl-field label="Discard position">
                                ${xyField(_settings.discard_position, "discard_position")}
                            </gl-field>
                            <gl-field
                                label="Workplane Z"
                                caption="Z-height of the workplane, should be set to the height of the calibration board">
                                <gl-text-input
                                    name="workplane_z"
                                    value=${Formatters.mm(_settings.workplane_z)}
                                    type="number"
                                    step="0.001"
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                            <gl-field
                                label="Staging plate Z"
                                caption="Z-height of the staging plate, below the workplane, typically -5mm.">
                                <gl-text-input
                                    name="staging_plate_z"
                                    value=${Formatters.mm(_settings.staging_plate_z)}
                                    type="number"
                                    step="0.001"
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Pick dwell time">
                                <gl-text-input
                                    name="pick_dwell_time"
                                    value=${_settings.pick_dwell_time}
                                    type="number"
                                    step="0.001"
                                    suffix="s"></gl-text-input>
                            </gl-field>
                            <gl-field label="Place dwell time">
                                <gl-text-input
                                    name="place_dwell_time"
                                    value=${_settings.place_dwell_time}
                                    type="number"
                                    step="0.001"
                                    suffix="s"></gl-text-input>
                            </gl-field>
                            <gl-field label="Left nozzle offset" caption="Can be calibrated using machine setup">
                                ${xyField(_settings.left_nozzle_offset, "left_nozzle_offset")}
                            </gl-field>
                            <gl-field label="Right nozzle offset" caption="Can be calibrated using machine setup">
                                ${xyField(_settings.right_nozzle_offset, "right_nozzle_offset")}
                            </gl-field>
                            <gl-field
                                label="Homing fiducial position"
                                caption="Rough position, note that changing this will invalidate bottom camera position">
                                ${xyField(
                                    _settings.nominal_homing_fiducial_position,
                                    "nominal_homing_fiducial_position",
                                )}
                            </gl-field>
                        </gl-stack>
                    </gl-tab-panel>
                    <gl-tab-panel name="top-camera">
                        <gl-stack padding="5 2" spacing="l">
                            <df-cameras show-top></df-cameras>
                            <gl-field
                                label="Device"
                                caption="Full path to the camera device, leave blank for auto-detection.">
                                <gl-text-input
                                    name="top_camera_device"
                                    value="${_settings.top_camera_device ?? ""}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Rotation">
                                <gl-combobox name="top_camera_rotation" value=${_settings.top_camera_rotation ?? 0}>
                                    <gl-menu-item value="0">0</gl-menu-item>
                                    <gl-menu-item value="90">90</gl-menu-item>
                                    <gl-menu-item value="180">180</gl-menu-item>
                                    <gl-menu-item value="270">270</gl-menu-item>
                                </gl-combobox>
                            </gl-field>
                            <gl-field label="Flip horizontal">
                                <gl-switch
                                    name="top_camera_flip_horizontal"
                                    ?checked=${_settings.top_camera_flip_horizontal}></gl-switch>
                            </gl-field>
                            <gl-field label="Flip vertical">
                                <gl-switch
                                    name="top_camera_flip_vertical"
                                    ?checked=${_settings.top_camera_flip_vertical}></gl-switch>
                            </gl-field>
                            <gl-field label="Exposure">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="top_camera_exposure"
                                    value=${_settings.top_camera_exposure ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Gain">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="top_camera_gain"
                                    value=${_settings.top_camera_gain ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Gamma">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="top_camera_gamma"
                                    value=${_settings.top_camera_gamma ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Brightness">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="top_camera_brightness"
                                    value=${_settings.top_camera_brightness ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Contrast">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="top_camera_contrast"
                                    value=${_settings.top_camera_contrast ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Saturation">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="top_camera_saturation"
                                    value=${_settings.top_camera_saturation ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Pixels per mm" caption="Can be calibrated using machine setup">
                                <gl-text-input
                                    type="number"
                                    step="0.0001"
                                    name="top_camera_pixels_per_mm"
                                    value=${_settings.top_camera_pixels_per_mm ?? 0}
                                    suffix="px/mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Settle time">
                                <gl-text-input
                                    type="number"
                                    step="0.001"
                                    name="top_camera_settle_time"
                                    value=${_settings.top_camera_settle_time ?? 0}
                                    suffix="s"></gl-text-input>
                            </gl-field>
                            <gl-field label="Focal Z">
                                <gl-text-input
                                    type="number"
                                    step="0.001"
                                    name="top_camera_focal_z"
                                    value=${_settings.top_camera_focal_z ?? 0}
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Light" class="is-color">
                                ${rgbwField(_settings.top_camera_light ?? null, "top_camera_light")}
                            </gl-field>
                        </gl-stack>
                    </gl-tab-panel>
                    <gl-tab-panel name="bottom-camera">
                        <gl-stack padding="5 2" spacing="l">
                            <df-cameras show-bottom></df-cameras>
                            <gl-field
                                label="Device"
                                caption="Full path to the camera device, leave blank for auto-detection.">
                                <gl-text-input
                                    name="bottom_camera_device"
                                    value="${_settings.bottom_camera_device ?? ""}"></gl-text-input>
                            </gl-field>
                            <gl-field label="Rotation">
                                <gl-combobox
                                    name="bottom_camera_rotation"
                                    value=${_settings.bottom_camera_rotation ?? 0}>
                                    <gl-menu-item value="0">0</gl-menu-item>
                                    <gl-menu-item value="90">90</gl-menu-item>
                                    <gl-menu-item value="180">180</gl-menu-item>
                                    <gl-menu-item value="270">270</gl-menu-item>
                                </gl-combobox>
                            </gl-field>
                            <gl-field label="Flip horizontal">
                                <gl-switch
                                    name="bottom_camera_flip_horizontal"
                                    ?checked=${_settings.bottom_camera_flip_horizontal}></gl-switch>
                            </gl-field>
                            <gl-field label="Flip vertical">
                                <gl-switch
                                    name="bottom_camera_flip_vertical"
                                    ?checked=${_settings.bottom_camera_flip_vertical}></gl-switch>
                            </gl-field>
                            <gl-field label="Exposure">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="bottom_camera_exposure"
                                    value=${_settings.bottom_camera_exposure ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Gain">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="bottom_camera_gain"
                                    value=${_settings.bottom_camera_gain ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Gamma">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="bottom_camera_gamma"
                                    value=${_settings.bottom_camera_gamma ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Brightness">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="bottom_camera_brightness"
                                    value=${_settings.bottom_camera_brightness ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Contrast">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="bottom_camera_contrast"
                                    value=${_settings.bottom_camera_contrast ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Saturation">
                                <gl-text-input
                                    type="number"
                                    step="1"
                                    name="bottom_camera_saturation"
                                    value=${_settings.bottom_camera_saturation ?? 0}></gl-text-input>
                            </gl-field>
                            <gl-field label="Pixels per mm" caption="Can be calibrated using machine setup">
                                <gl-text-input
                                    type="number"
                                    step="0.001"
                                    name="bottom_camera_pixels_per_mm"
                                    value=${_settings.bottom_camera_pixels_per_mm ?? 0}
                                    suffix="px/mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Settle time">
                                <gl-text-input
                                    type="number"
                                    step="0.001"
                                    name="bottom_camera_settle_time"
                                    value=${_settings.bottom_camera_settle_time ?? 0}
                                    suffix="s"></gl-text-input>
                            </gl-field>
                            <gl-field label="Focal Z">
                                <gl-text-input
                                    type="number"
                                    step="0.001"
                                    name="bottom_camera_focal_z"
                                    value=${_settings.bottom_camera_focal_z ?? 0}
                                    suffix="mm"></gl-text-input>
                            </gl-field>
                            <gl-field label="Bottom camera position" caption="Can be calibrated using machine setup">
                                ${xyField(_settings.bottom_camera_position, "bottom_camera_position")}
                            </gl-field>
                            <gl-field label="Light" class="is-color">
                                ${rgbwField(_settings.bottom_camera_light ?? null, "bottom_camera_light")}
                            </gl-field>
                        </gl-stack>
                    </gl-tab-panel>
                </form>
            </gl-tab-group>
            <gl-dialog id="dialog" size="${_error ? "large" : "small"}">
                <gl-center grow>
                    <gl-stack align-items="center" ?hidden=${!_isMutating}>
                        <gl-icon class="big" spin optical-size="xl"></gl-icon>
                        <p>Saving settings...</p>
                    </gl-stack>
                    <gl-stack align-items="center" ?hidden=${!!_isMutating}>
                        ${!_error
                            ? html`<p>Settings have been saved.</p>`
                            : html`<p>
                                      Error saving settings, this is usually because of incorrect port or camera device
                                      configuration. Double check and try again.
                                  </p>
                                  <gl-host-error-details .error=${_error}></gl-host-error-details>`}

                        <gl-button ?disabled=${_isMutating} invoke-action="close" invoke-target="dialog">
                            OK
                        </gl-button>
                    </gl-stack>
                </gl-center>
            </gl-dialog>
        `;
    }

    @query("form")
    private _form!: HTMLFormElement;

    @query("gl-dialog")
    private _dialog!: GlDialog;

    private async _handleReload() {
        if (
            await confirm("Are you sure? The settings file will be reloaded from disk. Unsaved changes will be lost.")
        ) {
            await appActions.reloadConfig();
        }
    }

    private async _handleSave(event: ButtonClickEvent) {
        this._error = null;

        const { _form, _dialog } = this;

        if (!_form.checkValidity()) {
            console.log("Form is invalid");
            return;
        }

        const data = getFormData(_form);

        /* TODO: I don't love this logic living here, but it's fine for now. We should use Zod or something at some
         * point. */
        emptyStringAsNull(data, "serial_port");
        xyzToVec3(data, "axes_limits_low");
        xyzToVec3(data, "axes_limits_high");
        xyToVec2(data, "park_position");
        xyToVec2(data, "discard_position");
        xyToVec2(data, "nominal_homing_fiducial_position");
        xyToVec2(data, "left_nozzle_offset");
        xyToVec2(data, "right_nozzle_offset");
        emptyStringAsNull(data, "top_camera_device");
        stringToNumber(data, "top_camera_rotation");
        rgbwToArray(data, "top_camera_light");
        emptyStringAsNull(data, "bottom_camera_device");
        stringToNumber(data, "bottom_camera_rotation");
        xyToVec2(data, "bottom_camera_position");
        rgbwToArray(data, "bottom_camera_light");

        _dialog.show();

        try {
            const result = await actions.saveAndApply(data as unknown as SimplifiedSettings);
            console.log("settings saved successfully", result);
        } catch (err) {
            this._error = err as ErrorLike;
            console.error("failed to save settings", err);
        }
    }
}

function emptyStringAsNull(data: Record<string, unknown>, key: string) {
    data[key] = !data[key] ? null : data[key];
}
function stringToNumber(data: Record<string, unknown>, key: string) {
    data[key] = data[key] ? Number(data[key]) : null;
}
function xyToVec2(data: Record<string, unknown>, key: string) {
    const { x, y } = (data[key] as { x: number; y: number }) ?? { x: 0, y: 0 };
    data[key] = [x, y];
}
function xyzToVec3(data: Record<string, unknown>, key: string) {
    const { x, y, z } = (data[key] as { x: number; y: number; z: number }) ?? { x: 0, y: 0, z: 0 };
    data[key] = [x, y, z];
}
function rgbwToArray(data: Record<string, unknown>, key: string) {
    const { r, g, b, w } = (data[key] as { r: number; g: number; b: number; w: number }) ?? { r: 0, g: 0, b: 0, w: 0 };
    data[key] = [r, g, b, w];
}

function xyField(xy: Vec2 | null, name: string) {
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

function xyzField(xyz: Vec3 | null, name: string) {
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

function rgbwField(rgbw: LightRGBA | null, name: string) {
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
