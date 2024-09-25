/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, property } from "@glimmer/lit";
import { cameraioStore } from "@glimmer/stores/cameraio";
import styles from "./cameras.styles";

import "./camera-controls";
import "./camera-settings";

@element
export class GlSettingsWorkbenchCameraStatus extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @property()
    which?: "top" | "bottom" | "vision";

    _cameraio = useStore(this, cameraioStore);

    private get _state() {
        if (!this.which) {
            return null;
        }
        return this._cameraio.get()[this.which];
    }

    override render() {
        const state = this._state;
        if (!state) {
            return nothing;
        }

        const { connected, error, device } = state.camera;
        const errorTmpl = error ? html`<gl-message variant="danger">${error}</gl-message>` : nothing;

        const connectedTmpl = connected
            ? html`<gl-message variant="success">Connected to <code>${device}</code><br /></gl-message>`
            : nothing;

        return html`${errorTmpl} ${connectedTmpl}`;
    }
}
