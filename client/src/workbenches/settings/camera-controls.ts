/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement, GlSlider, GlTextInput } from "@glimmer/elements";
import { element, html, live, nothing, property, query } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import {
    cameraioStore,
    iterControls,
    type CameraName,
    type CameraState,
    type ControlValues,
} from "@glimmer/stores/cameraio";
import cameraControlsStyles from "./camera-controls.styles";

@element
export class GlSettingsWorkbenchCameraControls extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, cameraControlsStyles];

    _cameraio = useStore(this, cameraioStore);

    @property()
    which?: CameraName;

    private get _camera(): CameraState | null {
        if (!this.which) {
            return null;
        }
        return this._cameraio.get()[this.which];
    }

    override render() {
        const camera = this._camera;
        if (!camera) {
            return nothing;
        }

        const control_elms = [];

        for (const [control_name, control] of iterControls(camera)) {
            let inputElm;
            const valNum = control.value ?? control.default ?? 0;
            const valBool = control.value ?? control.default ?? false;
            const valStr = control.value ?? control.default ?? "";

            switch (control.type) {
                case "int":
                    inputElm = html`<gl-slider
                            name="${control_name}"
                            min="${control.min ?? 0}"
                            max="${control.max ?? 0}"
                            step="${control.step ?? 1}"
                            .value=${live(valNum)}
                            ?readonly=${!control.writeable}></gl-slider>
                        <gl-text-input
                            target="${control_name}"
                            type="number"
                            min="${control.min ?? 0}"
                            max="${control.max ?? 0}"
                            step="${control.step ?? 1}"
                            .value=${live(valNum)}
                            @change=${this._handleRangeTextChange}></gl-text-input>`;
                    break;
                case "bool":
                    inputElm = html`<gl-switch
                        name="${control_name}"
                        ?checked="${valBool}"
                        ?readonly=${!control.writeable}></gl-switch>`;
                    break;
                case "menu":
                    inputElm = html`<gl-combobox
                        name="${control_name}"
                        .value=${live(`${valNum}`)}
                        ?readonly=${!control.writeable}>
                        ${Object.entries(control.options ?? {}).map(
                            ([k, v]) => html`<gl-menu-item value="${k}">${v}</gl-menu-item>`,
                        )}
                    </gl-combobox>`;
                    break;
                case "unknown":
                    inputElm = html`<gl-text-input
                        name="${control_name}"
                        .value=${live(valStr)}
                        readonly></gl-text-input>`;
                    break;
            }

            control_elms.push(html`<gl-field label="${control.description}">${inputElm}</gl-field>`);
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

        if (!this._form.reportValidity()) {
            return;
        }

        const formData = getFormData(this._form);
        const controls = { ...formData } as ControlValues;

        const { setControls } = this._cameraio.get();
        await setControls(this.which, controls);
    }

    async _handleRangeTextChange(e: Event) {
        e.stopPropagation();
        const target = e.target as GlTextInput | null;
        if (!target || !target.checkValidity()) {
            return;
        }

        const value = target.valueAsNumber;
        const rangeName = target.getAttribute("target");

        if (!rangeName || !value) {
            return;
        }

        const range = this._form[rangeName] as GlSlider;
        range.value = value;
        await this._handleFormChange(e);
    }
}
