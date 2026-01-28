/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, property } from "@glimmer/lit";
import { cameraioStore, type CameraName } from "@glimmer/stores/cameraio";

import "./camera-controls";
import "./camera-settings";

@element
export class GlSettingsWorkbenchCameraStatus extends GlimmerElement {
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

        const {
            config: { summary },
            is_streaming,
            stream_error,
        } = camera;
        const errorTmpl = stream_error ? html`<gl-message variant="danger">${stream_error}</gl-message>` : nothing;

        const connectedTmpl = is_streaming
            ? html`<gl-message variant="success">Streaming <code>${summary}</code><br /></gl-message>`
            : nothing;

        return html`${errorTmpl} ${connectedTmpl}`;
    }
}
