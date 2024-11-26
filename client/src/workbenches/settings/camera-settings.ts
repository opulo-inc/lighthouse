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
import { cameraioStore, type CameraDriverConfig } from "@glimmer/stores/cameraio";

@element
export class GlSettingsWorkbenchCameraSettings extends GlimmerElement {
    _cameraio = useStore(this, cameraioStore);

    @property()
    which?: "top" | "bottom" | "vision";

    private get _driver(): CameraDriverConfig | null {
        if (!this.which) {
            return null;
        }
        return this._cameraio.get()[this.which].settings.driver;
    }

    @state()
    _localState: CameraDriverConfig | undefined;

    override render() {
        if (!this._driver) {
            return nothing;
        }
        if (!this._localState) {
            this._localState = this._driver;
        }
        const driver = { ...this._driver, ...this._localState };

        let driverForm: TemplateResult | typeof nothing = nothing;
        switch (driver.driver ?? "null") {
            case "null":
                driverForm = this._renderNullForm(driver);
                break;
            case "ustreamer":
                driverForm = this._renderUstreamerForm(driver);
                break;
            case "http":
                driverForm = this._renderHTTPForm(driver);
                break;
            case "virtual":
                driverForm = this._renderVirtualForm(driver);
                break;
        }

        return html`
            <form @change=${this._handleFormChange} @submit=${this._handleFormSubmit}>
                <gl-stack>
                    <gl-field label="Driver">
                        <gl-combobox name="driver" .value=${live(driver.driver ?? "null")}>
                            <gl-menu-item value="null">None</gl-menu-item>
                            <gl-menu-item value="ustreamer">USB camera</gl-menu-item>
                            <gl-menu-item value="http">HTTP camera</gl-menu-item>
                            <gl-menu-item value="virtual">Virtual camera</gl-menu-item>
                        </gl-combobox>
                    </gl-field>
                    ${driverForm}
                    <gl-button-group align="right">
                        <gl-button type="submit">Save & apply</gl-button>
                    </gl-button-group>
                </gl-stack>
            </form>
        `;
    }

    private _renderNullForm(driver: CameraDriverConfig) {
        return html``;
    }

    private _renderUstreamerForm(driver: CameraDriverConfig) {
        const { devices } = this._cameraio.get();

        const currentDevice = devices.filter((d) => d.path === driver.device).at(0);
        const resolutions = sortedUsingNumeric(
            unique(currentDevice?.formats.map((f) => `${f.width}x${f.height}`)),
        ).reverse();
        const formats = unique(currentDevice?.formats.map((f) => f.format));

        const resolutionOptions = resolutions.map((v) => html`<gl-menu-item value="${v}">${v}</gl-menu-item>`);
        const formatOptions = formats.map((v) => html`<gl-menu-item value="${v}">${v}</gl-menu-item>`);

        return html`
            <gl-field label="Device">
                <gl-combobox name="device" .value=${live(driver.device ?? "")} freeform>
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
                <gl-text-input name="port" type="number" .value=${live(driver.port ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Resolution">
                <gl-combobox name="resolution" .value=${live(driver.resolution ?? "")} freeform>
                    ${resolutionOptions}
                </gl-combobox>
            </gl-field>
            <gl-field label="Format">
                <gl-combobox name="format" .value=${live(driver.format ?? "MJPEG")} freeform>
                    ${formatOptions}
                </gl-combobox>
            </gl-field>
            <gl-field label="Minimum frame size">
                <gl-text-input name="min_frame_size" .value=${live(driver.min_frame_size ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Persistent">
                <gl-switch name="persistent" ?checked=${driver.persistent}></gl-switch>
            </gl-field>
            <gl-field label="Quality">
                <gl-text-input name="quality" .value=${live(driver.quality ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Device timeout">
                <gl-text-input
                    name="device_timeout"
                    type="number"
                    .value=${live(driver.device_timeout ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Device error delay">
                <gl-text-input
                    name="device_error_delay"
                    type="number"
                    .value=${live(driver.device_error_delay ?? "")}></gl-text-input>
            </gl-field>
            <gl-field label="Verbose logging">
                <gl-switch name="verbose" ?checked=${driver.verbose}></gl-switch>
            </gl-field>
        `;
    }

    private _renderHTTPForm(driver: CameraDriverConfig) {
        return html`<gl-field label="URL">
            <gl-text-input name="url" .value=${live(driver.url ?? "")}></gl-text-input>
        </gl-field>`;
    }

    private _renderVirtualForm(driver: CameraDriverConfig) {
        return html`<gl-field label="Port">
            <gl-text-input name="port" type="number" .value=${live(driver.port ?? "")}></gl-text-input>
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
        const driver = { ...this._driver, ...formData } as CameraDriverConfig;

        const { setDriver } = this._cameraio.get();

        // TODO: Handle errors here.
        await setDriver(this.which, driver);
        this._localState = undefined;
    }

    _handleFormChange(e: Event) {
        const formData = getFormData(this._form);
        this._localState = { ...this._driver, ...formData } as CameraDriverConfig;
    }
}
