/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, query } from "@glimmer/lit";
import { cameraioStore, iterControls, type CameraControlValues } from "@glimmer/stores/cameraio";
import { getFormData } from "../base";
import styles from "./cameras.styles";

@element
export class GlSettingsWorkbenchCameras extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    _cameraio = useStore(this, cameraioStore);

    override render() {
        const camera = this._cameraio.get().top;

        let stream_url = "about:blank";
        if (camera.stream_url) {
            const modified = new URL(camera.stream_url);
            modified.hostname = window.location.hostname;
            stream_url = modified.toString();
        }

        const control_elms = [];

        for (const [control_name, control] of iterControls(camera)) {
            let elm;
            switch (control.type) {
                case "int":
                    elm = html`<gl-range
                        name="${control_name}"
                        label="${control.description}"
                        min="${control.min ?? 0}"
                        max="${control.max ?? 0}"
                        step="${control.step ?? 1}"
                        value="${control.value ?? control.default ?? 0}"
                        ?readonly=${!control.writeable}></gl-range>`;
                    break;
                case "bool":
                    elm = html`<gl-switch
                        name="${control_name}"
                        label="${control.description}"
                        ?checked="${control.value ?? false}"
                        ?readonly=${!control.writeable}></gl-switch>`;
                    break;
                case "menu":
                    elm = html`<gl-combobox
                        name="${control_name}"
                        label="${control.description}"
                        value="${control.value ?? control.default ?? 0}"
                        ?readonly=${!control.writeable}>
                        ${Object.entries(control.options ?? {}).map(
                            ([k, v]) => html`<gl-menu-item value="${k}">${v}</gl-menu-item>`,
                        )}
                    </gl-combobox>`;
                    break;
                case "unknown":
                    elm = html`<gl-text-field
                        name="${control_name}"
                        label="${control.description}"
                        value="${control.value ?? ""}"
                        readonly></gl-text-field>`;
                    break;
            }
            control_elms.push(elm);
        }

        return html`
            <gl-stack padding="3">
                <h3>Preview</h3>
                <div
                    id="preview"
                    style="width: 100%; aspect-ratio: 4/3; background: rebeccapurple; display: grid; place-items: center;">
                    <img src="${stream_url}" style="width: 100%; height: auto;" />
                </div>

                <h3>Connection</h3>
                <gl-text-field name="device" label="Device" value="${camera.device ?? ""}"></gl-text-field>

                <h3>Controls</h3>
                <form id="controls" @change=${this._handleControlsChange}>
                    <gl-stack>${control_elms}</gl-stack>
                </form>
            </gl-stack>
        `;
    }

    @query("form#controls", true)
    protected _controlsForm!: HTMLFormElement;

    async _handleControlsChange(e: Event) {
        const { top: camera, writeControls } = this._cameraio.get();

        if (!camera || !camera.controls) {
            return;
        }

        const formData = getFormData(this._controlsForm);

        // TODO: At some point this should be figured out more holistically, checkboxes/switches are a pain in HTML
        // forms, and we shouldn't special case this every time.
        for (const [key, control] of iterControls(camera)) {
            if (control.type === "bool") {
                formData[key] = formData[key] === "on";
            }
        }

        await writeControls("top", formData as CameraControlValues);
    }
}
