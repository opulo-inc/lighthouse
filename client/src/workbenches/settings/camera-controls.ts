/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement, GlRange, GlTextField } from "@glimmer/elements";
import { element, html, live, nothing, property, query } from "@glimmer/lit";
import { cameraioStore, iterControls, type CameraState, type ControlValues } from "@glimmer/stores/cameraio";
import { getFormData } from "../base";
import cameraControlsStyles from "./camera-controls.styles";

@element
export class GlSettingsWorkbenchCameraControls extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, cameraControlsStyles];

    _cameraio = useStore(this, cameraioStore);

    @property()
    which?: "top" | "bottom" | "vision";

    private get _camera(): CameraState | null {
        if (!this.which) {
            return null;
        }
        return this._cameraio.get()[this.which].camera;
    }

    override render() {
        const camera = this._camera;
        if (!camera) {
            return nothing;
        }

        const control_elms = [];

        for (const [control_name, control] of iterControls(camera)) {
            let elm;
            const valNum = control.value ?? control.default ?? 0;
            const valBool = control.value ?? control.default ?? false;
            const valStr = control.value ?? control.default ?? "";

            switch (control.type) {
                case "int":
                    elm = html`<gl-field-group>
                        <gl-range
                            name="${control_name}"
                            label="${control.description}"
                            min="${control.min ?? 0}"
                            max="${control.max ?? 0}"
                            step="${control.step ?? 1}"
                            .value=${live(valNum)}
                            ?readonly=${!control.writeable}></gl-range>
                        <gl-text-field
                            target="${control_name}"
                            type="number"
                            min="${control.min ?? 0}"
                            max="${control.max ?? 0}"
                            step="${control.step ?? 1}"
                            .value=${live(valNum)}
                            @change=${this._handleRangeTextChange}></gl-text-field>
                    </gl-field-group>`;
                    break;
                case "bool":
                    elm = html`<gl-switch
                        name="${control_name}"
                        label="${control.description}"
                        ?checked="${valBool}"
                        ?readonly=${!control.writeable}></gl-switch>`;
                    break;
                case "menu":
                    elm = html`<gl-combobox
                        name="${control_name}"
                        label="${control.description}"
                        .value=${live(valNum)}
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
                        .value=${live(valStr)}
                        readonly></gl-text-field>`;
                    break;
            }
            control_elms.push(elm);
        }

        return html`
            <form @change=${this._handleFormChange} @submit=${this._handleFormSubmit}>
                <gl-stack>${control_elms}</gl-stack>
            </form>
        `;
    }

    @query("form", true)
    protected _form!: HTMLFormElement;

    _handleFormSubmit(e: SubmitEvent) {
        e.preventDefault();
    }

    async _handleFormChange(e: Event) {
        const camera = this._camera;

        if (!this.which || !camera || !camera.controls) {
            return;
        }

        const formData: Record<string, FormDataEntryValue | boolean> = getFormData(this._form);

        // TODO: At some point this should be figured out more holistically, checkboxes/switches are a pain in HTML
        // forms, and we shouldn't special case this every time.
        for (const [key, control] of iterControls(camera)) {
            if (control.type === "bool") {
                formData[key] = formData[key] === "on";
            }
        }

        const { writeControls } = this._cameraio.get();
        await writeControls(this.which, formData as unknown as ControlValues);
    }

    async _handleRangeTextChange(e: Event) {
        e.stopPropagation();
        const target = e.target as GlTextField | null;
        if (!target || !target.checkValidity()) {
            return;
        }

        const value = target.valueAsNumber;
        const rangeName = target.getAttribute("target");

        if (!rangeName || !value) {
            return;
        }

        const range = this._form[rangeName] as GlRange;
        range.value = value;
        await this._handleFormChange(e);
    }
}
