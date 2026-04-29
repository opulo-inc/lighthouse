/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { attribute, dotProperty, element, html, nothing } from "@glimmer/lit";
import { CameraURLs, type CameraName, type CameraState } from "@glimmer/stores/cameraio";

import styles from "./camera-stream.styles";

const colorBarsUrl = "/static/images/color-bars.svg";

@element
export class DfCameraStream extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    name: CameraName = "top";

    @dotProperty()
    camera?: CameraState;

    override render() {
        const { camera, name } = this;
        if (!camera) {
            return nothing;
        }

        const { is_streaming, transforms } = camera;

        let errorPart: unknown = nothing;
        let stream_url;

        if (is_streaming) {
            stream_url = CameraURLs[name].stream;
        } else {
            stream_url = colorBarsUrl;
            errorPart = html`<gl-message part="error" variant="danger">${name} camera unavailable</gl-message>`;
        }

        let cssTransforms = null;
        if (transforms && !transforms.is_default) {
            cssTransforms = `transform: matrix(${transforms.matrix.join(", ")})`;
        }

        return html`
            <img src="${stream_url}" style="${cssTransforms ?? ""}" />
            <div part="overlay">${errorPart}</div>
        `;
    }
}
