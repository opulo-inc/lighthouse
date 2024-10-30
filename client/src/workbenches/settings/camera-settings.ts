/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { sortedUsingNumeric, unique } from "@glimmer/common/array";
import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, live, nothing, property, query, state, type TemplateResult } from "@glimmer/lit";
import { cameraioStore, type CameraManagerState, type CameraSettings } from "@glimmer/stores/cameraio";
import { getFormData } from "../base";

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
                    <gl-combobox name="driver" label="Driver" .value=${live(driver ?? "null")}>
                        <gl-menu-item value="null">None</gl-menu-item>
                        <gl-menu-item value="ustreamer">USB camera</gl-menu-item>
                        <gl-menu-item value="http">HTTP camera</gl-menu-item>
                        <gl-menu-item value="virtual">Virtual camera</gl-menu-item>
                    </gl-combobox>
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
            <gl-combobox label="Device" name="device" .value=${live(settings.device ?? "")} freeform>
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
            <gl-text-field name="port" label="Port" type="number" .value=${live(settings.port ?? "")}></gl-text-field>
            <gl-combobox name="resolution" label="Resolution" .value=${live(settings.resolution ?? "")} freeform>
                ${resolutionOptions}
            </gl-combobox>
            <gl-combobox name="format" label="Format" .value=${live(settings.format ?? "MJPEG")} freeform>
                ${formatOptions}
            </gl-combobox>
            <gl-switch name="flip_horizontal" label="Flip horizontal" ?checked=${settings.flip_horizontal}></gl-switch>
            <gl-switch name="flip_vertical" label="Flip vertical" ?checked=${settings.flip_vertical}></gl-switch>
            <gl-combobox label="Rotation" name="rotation" .value=${live(settings.rotation ?? 0)}>
                <gl-menu-item value="0">0</gl-menu-item>
                <gl-menu-item value="90">90</gl-menu-item>
                <gl-menu-item value="180">180</gl-menu-item>
                <gl-menu-item value="270">270</gl-menu-item>
            </gl-combobox>
            <gl-text-field
                name="min_frame_size"
                label="Minimum frame size"
                .value=${live(settings.min_frame_size ?? "")}></gl-text-field>
            <gl-switch name="persistent" label="Persistent" ?checked=${settings.persistent}></gl-switch>
            <gl-text-field name="quality" label="Quality" .value=${live(settings.quality ?? "")}></gl-text-field>
            <gl-text-field
                name="device_timeout"
                label="Device timeout"
                type="number"
                .value=${live(settings.device_timeout ?? "")}></gl-text-field>
            <gl-text-field
                name="device_error_delay"
                label="Device error delay"
                type="number"
                .value=${live(settings.device_error_delay ?? "")}></gl-text-field>
            <gl-switch name="verbose" label="Verbose logging" ?checked=${settings.verbose}></gl-switch>
        `;
    }

    private _renderHTTPForm(settings: CameraSettings) {
        return html`<gl-text-field name="url" label="URL" .value=${live(settings.url ?? "")}></gl-text-field>`;
    }

    private _renderVirtualForm(settings: CameraSettings) {
        return html` <gl-text-field
            name="port"
            label="Port"
            type="number"
            .value=${live(settings.port ?? "")}></gl-text-field>`;
    }

    @query("form", true)
    protected _form!: HTMLFormElement;

    async _handleFormSubmit(e: SubmitEvent) {
        e.preventDefault();
        if (!this.which) {
            return;
        }

        const formData: Record<string, FormDataEntryValue | boolean> = getFormData(this._form);

        // TODO: At some point this should be figured out more holistically, checkboxes/switches are a pain in HTML
        // forms, and we shouldn't special case this every time.
        formData["persistent"] = formData["persistent"] === "on";
        formData["verbose"] = formData["verbose"] === "on";
        formData["flip_horizontal"] = formData["flip_horizontal"] === "on";
        formData["flip_vertical"] = formData["flip_vertical"] === "on";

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

        this._settings = {
            ...settings,
            driver: formData["driver"] as CameraSettings["driver"],
            device: formData["device"] as string,
        };
    }
}
