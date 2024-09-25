/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, property } from "@glimmer/lit";
import { cameraioStore } from "@glimmer/stores/cameraio";
import { fixupHostname } from "@glimmer/stores/connection";

import styles from "./camera-preview.styles";

@element
export class GlSettingsWorkbenchCameraPreview extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @property()
    which?: "top" | "bottom" | "vision";

    _cameraio = useStore(this, cameraioStore);

    private get _state() {
        if (!this.which) {
            return null;
        }
        return this._cameraio.get()[this.which].camera;
    }

    override render() {
        const state = this._state;
        if (!state) {
            return nothing;
        }

        let { stream_url } = state;

        stream_url ??= "about:blank";
        stream_url = fixupHostname(stream_url).toString();

        return html`
            <div part="base">
                <img src="${stream_url}" />
            </div>
        `;
    }
}
