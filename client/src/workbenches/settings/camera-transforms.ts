/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, live, nothing, property, query } from "@glimmer/lit";
import { getFormData } from "@glimmer/lit/forms";
import { cameraioStore, type CameraTransforms } from "@glimmer/stores/cameraio";

@element
export class GlSettingsWorkbenchCameraTransforms extends GlimmerElement {
    _cameraio = useStore(this, cameraioStore);

    @property()
    which?: "top" | "bottom" | "vision";

    private get _transforms(): CameraTransforms | null {
        if (!this.which) {
            return null;
        }
        return this._cameraio.get()[this.which].settings.transforms;
    }

    override render() {
        const transforms = this._transforms;
        if (!transforms) {
            return nothing;
        }

        return html`
            <form @change=${this._handleFormChange} @submit=${(e: SubmitEvent) => e.preventDefault()}>
                <gl-stack>
                    <gl-field label="Flip horizontal">
                        <gl-switch name="flip_horizontal" ?checked=${transforms?.flip_horizontal}></gl-switch>
                    </gl-field>
                    <gl-field label="Flip vertical">
                        <gl-switch name="flip_vertical" ?checked=${transforms?.flip_vertical}></gl-switch>
                    </gl-field>
                    <gl-field label="Rotation">
                        <gl-combobox name="rotate" .value=${live(transforms?.rotate ?? 0)}>
                            <gl-menu-item value="0">0</gl-menu-item>
                            <gl-menu-item value="90">90</gl-menu-item>
                            <gl-menu-item value="180">180</gl-menu-item>
                            <gl-menu-item value="270">270</gl-menu-item>
                        </gl-combobox>
                    </gl-field>
                </gl-stack>
            </form>
        `;
    }

    @query("form", true)
    protected _form!: HTMLFormElement;

    async _handleFormChange(e: SubmitEvent) {
        if (!this.which) {
            return;
        }
        if (!this._form.reportValidity()) {
            return;
        }

        const formData = getFormData(this._form);
        const transforms = { ...this._transforms, ...formData } as CameraTransforms;

        const { setTransforms } = this._cameraio.get();

        // TODO: Handle errors here.
        await setTransforms(this.which, transforms);
    }
}
