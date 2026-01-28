/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, ifDefined, nothing, property } from "@glimmer/lit";
import { cameraioStore, type CameraName } from "@glimmer/stores/cameraio";
import { fixupHostname } from "@glimmer/stores/connection";

import styles from "./camera-preview.styles";

const colorBarsUrl = "/static/images/color-bars.svg";

@element
export class GlSettingsWorkbenchCameraPreview extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @property()
    which?: CameraName;

    _cameraio = useStore(this, cameraioStore);

    private get _camera() {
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

        let { is_streaming, stream_url, transforms } = camera;

        if (!is_streaming || !stream_url) {
            return html`
                <div part="base">
                    <img src="${colorBarsUrl}" />
                    <p part="error">stream ${this.which} unavailable</p>
                </div>
            `;
        }

        stream_url = fixupHostname(stream_url).toString();

        let cssTransforms = undefined;
        if (transforms && !transforms.is_default) {
            cssTransforms = `transform: matrix(${transforms.matrix.join(", ")})`;
        }

        return html`
            <div part="base">
                <img src="${stream_url}" style="${ifDefined(cssTransforms)}" />
            </div>
        `;
    }
}
