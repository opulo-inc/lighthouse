/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { cameraioStore } from "@glimmer/stores/cameraio";
import styles from "./cameras.styles";

import "./camera-controls";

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
                <gl-settings-workbench-camera-controls which="top"></gl-settings-workbench-camera-controls>
            </gl-stack>
        `;
    }
}
