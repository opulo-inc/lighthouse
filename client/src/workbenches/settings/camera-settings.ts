/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { sortedUsingNumeric, unique } from "@glimmer/common/array";
import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, live, nothing, property, query, state, type TemplateResult } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import { cameraioStore, type CameraManagerState, type CameraSettings } from "@glimmer/stores/cameraio";

@element
export class GlSettingsWorkbenchCameraSettings extends GlimmerElement {
    _cameraio = useStore(this, cameraioStore);

    @property()
    which?: "top" | "bottom" | "vision";

    private get _state(): CameraManagerState | null {
        if (!this.which) {
            return null;
        }
        return this._cameraio.get()[this.which];
    }

    @state()
    private _settings: CameraSettings | null = null;

    @state()
    private _modified: boolean = false;

    override render() {
        if (!this._settings) {
            this._settings = this._state?.settings ?? null;
        }

        const settings = this._settings;
        if (!settings) {
            return nothing;
        }

        const driver = settings.driver ?? "null";

        let driverForm: TemplateResult | typeof nothing = nothing;
        switch (driver) {
            case "null":
                driverForm = this._renderNullForm(settings);
                break;
            case "ustreamer":
                driverForm = this._renderUstreamerForm(settings);
                break;
            case "http":
                driverForm = this._renderHTTPForm(settings);
                break;
            case "virtual":
                driverForm = this._renderVirtualForm(settings);
                break;
        }

        const canSave = this._modified || !this._state?.camera.connected;

        return html`
            <form @change=${this._handleFormChange} @submit=${this._handleFormSubmit}>
                <gl-stack>
                    <gl-field label="Driver">
                        <gl-combobox name="driver" .value=${live(driver ?? "null")}>
                            <gl-menu-item value="null">None</gl-menu-item>
                            <gl-menu-item value="ustreamer">USB camera</gl-menu-item>
                            <gl-menu-item value="http">HTTP camera</gl-menu-item>
                            <gl-menu-item value="virtual">Virtual camera</gl-menu-item>
                        </gl-combobox>
                    </gl-field>
                    ${driverForm}
                    <gl-button-group align="right">
                        <gl-button type="submit" ?disabled=${!canSave}>Save & apply</gl-button>
                    </gl-button-group>
                </gl-stack>
            </form>
        `;
    }

    private _renderNullForm(settings: CameraSettings) {
        return html``;
    }

    private _renderUstreamerForm(settings: CameraSettings) {
        const { devices } = this._cameraio.get();

        const currentDevice = devices.filter((d) => d.path === settings.device).at(0);
        const resolutions = sortedUsingNumeric(
            unique(currentDevice?.formats.map((f) => `${f.width}x${f.height}`)),
        ).reverse();
        const formats = unique(currentDevice?.formats.map((f) => f.format));

        const resolutionOptions = resolutions.map((v) => html`<gl-menu-item value="${v}">${v}</gl-menu-item>`);
        const formatOptions = formats.map((v) => html`<gl-menu-item value="${v}">${v}</gl-menu-item>`);

        return html`
            <gl-field label="Device">
                <gl-combobox name="device" .value=${live(settings.device ?? "")} freeform>
                    <gl-menu-item value=""><strong>No device</strong></gl-menu-item>
                    ${devices.map(
                        (device) => html`
                            <gl-menu-item value="${device.path}" text="${device.name}">
                                <strong>${device.name}</strong>
                                <code>${device.path}</code>
                            </gl-menu-item>
                        `,
                    )}
                </gl-combobox>
            </gl-field>
            <gl-field label="Port">
                <gl-text-input name="port" type="number" .value=${live(settings.port ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Resolution">
                <gl-combobox name="resolution" .value=${live(settings.resolution ?? "")} freeform>
                    ${resolutionOptions}
                </gl-combobox>
            </gl-field>
            <gl-field label="Format">
                <gl-combobox name="format" .value=${live(settings.format ?? "MJPEG")} freeform>
                    ${formatOptions}
                </gl-combobox>
            </gl-field>
            ${this._renderTransformsForm(settings)}
            <gl-field label="Minimum frame size">
                <gl-text-input name="min_frame_size" .value=${live(settings.min_frame_size ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Persistent">
                <gl-switch name="persistent" ?checked=${settings.persistent}></gl-switch>
            </gl-field>
            <gl-field label="Quality">
                <gl-text-input name="quality" .value=${live(settings.quality ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Device timeout">
                <gl-text-input
                    name="device_timeout"
                    type="number"
                    .value=${live(settings.device_timeout ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Device error delay">
                <gl-text-input
                    name="device_error_delay"
                    type="number"
                    .value=${live(settings.device_error_delay ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Verbose logging">
                <gl-switch name="verbose" ?checked=${settings.verbose}></gl-switch>
            </gl-field>
        `;
    }

    private _renderHTTPForm(settings: CameraSettings) {
        return html`<gl-field label="URL">
            <gl-text-input name="url" .value=${live(settings.url ?? "")}></gl-text-input>
            ${this._renderTransformsForm(settings)}
        </gl-field>`;
    }

    private _renderVirtualForm(settings: CameraSettings) {
        return html`<gl-field label="Port">
            <gl-text-input name="port" type="number" .value=${live(settings.port ?? "")}></gl-text-input>
            ${this._renderTransformsForm(settings)}
        </gl-field>`;
    }

    private _renderTransformsForm(settings: CameraSettings) {
        const transforms = settings.transforms;
        return html`<gl-field label="Flip horizontal">
                <gl-switch name="transforms.flip_horizontal" ?checked=${transforms?.flip_horizontal}></gl-switch>
            </gl-field>
            <gl-field label="Flip vertical">
                <gl-switch name="transforms.flip_vertical" ?checked=${transforms?.flip_vertical}></gl-switch>
            </gl-field>
            <gl-field label="Rotation">
                <gl-combobox name="transforms.rotate" .value=${live(transforms?.rotate ?? 0)}>
                    <gl-menu-item value="0">0</gl-menu-item>
                    <gl-menu-item value="90">90</gl-menu-item>
                    <gl-menu-item value="180">180</gl-menu-item>
                    <gl-menu-item value="270">270</gl-menu-item>
                </gl-combobox>
            </gl-field>`;
    }

    @query("form", true)
    protected _form!: HTMLFormElement;

    async _handleFormSubmit(e: SubmitEvent) {
        e.preventDefault();
        if (!this.which) {
            return;
        }

        if (!this._form.reportValidity()) {
            return;
        }

        const formData = getFormData(this._form);
        const settings = { ...this._settings, ...formData } as CameraSettings;

        const { applySettings } = this._cameraio.get();
        this._settings = await applySettings(this.which, settings);
        this._modified = false;
    }

    _handleFormChange(e: Event) {
        const settings = this._settings;
        if (!settings) {
            return;
        }

        this._modified = true;
        const formData = getFormData(this._form);

        console.log(formData);

        this._settings = {
            ...settings,
            ...formData,
        };
    }
}
