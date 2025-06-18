/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { attribute, booleanAttribute, cache, element, html } from "@glimmer/lit";
import { cameraioStore, type CameraName } from "@glimmer/stores/cameraio";

import styles from "./camera-preview.styles";

import "@glimmer/workbenches/settings/camera-preview";

@element
export class GlDogfoodCameraPreview extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];
    @attribute()
    live?: CameraName;

    @booleanAttribute()
    showLive: boolean = false;

    _cameras = useSelector(
        this,
        cameraioStore.select(({ top, bottom, vision }) => ({ top, bottom, vision })),
    );

    override render() {
        const { showLive, live } = this;
        const camera = showLive ? (live ?? "vision") : "vision";

        return html`
            <div>
                ${cache(
                    showLive
                        ? html`<gl-settings-workbench-camera-preview
                              which="${live ?? "top"}"></gl-settings-workbench-camera-preview>`
                        : html`<gl-settings-workbench-camera-preview
                              which="vision"></gl-settings-workbench-camera-preview>`,
                )}
                <gl-button-group align="right">
                    <gl-button
                        variant="ghost"
                        @--button-click=${() => (this.showLive = !this.showLive)}
                        toggle
                        ?checked=${this.showLive}
                        trailing-icon="visibility"
                        checked-trailing-icon="videocam">
                        ${camera}
                    </gl-button>
                </gl-button-group>
            </div>
        `;
    }
}
