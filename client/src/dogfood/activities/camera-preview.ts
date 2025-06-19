/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { attribute, booleanAttribute, cache, element, html, query, type PropertyValues } from "@glimmer/lit";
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

    @booleanAttribute()
    showCrosshair: boolean = true;

    @query("canvas") private _canvas!: HTMLCanvasElement;

    _cameras = useSelector(
        this,
        cameraioStore.select(({ top, bottom, vision }) => ({ top, bottom, vision })),
    );

    override render() {
        const { showLive, live } = this;
        const camera = showLive ? (live ?? "vision") : "vision";

        return html`
            <div class="base">
                <div class="image-container">
                    ${cache(
                        showLive
                            ? html`<gl-settings-workbench-camera-preview
                                  which="${live ?? "top"}"></gl-settings-workbench-camera-preview>`
                            : html`<gl-settings-workbench-camera-preview
                                  which="vision"></gl-settings-workbench-camera-preview>`,
                    )}
                    <canvas width="1280" height="720" ?hidden=${!this.showCrosshair}></canvas>
                </div>
                <gl-stack horizontal justify="space-between" padding="3">
                    <gl-button-group align="left">
                        <gl-button
                            name="crosshair"
                            variant="danger"
                            @--button-click=${() => (this.showCrosshair = !this.showCrosshair)}
                            toggle
                            ?checked=${this.showCrosshair}
                            trailing-icon="point_scan">
                        </gl-button>
                    </gl-button-group>
                    <gl-button-group align="right">
                        <gl-button
                            name="camera"
                            variant="ghost"
                            @--button-click=${() => (this.showLive = !this.showLive)}
                            toggle
                            ?checked=${this.showLive}
                            trailing-icon="visibility"
                            checked-trailing-icon="videocam">
                            ${camera}
                        </gl-button>
                    </gl-button-group>
                </gl-stack>
            </div>
        `;
    }

    protected override firstUpdated(_changedProperties: PropertyValues): void {
        super.firstUpdated(_changedProperties);

        const ctx = this._canvas.getContext("2d", { alpha: true, willReadFrequently: false, desynchronized: true });
        if (ctx) {
            this._drawCrosshair(ctx);
        } else {
            console.error("Failed to get 2D context for canvas");
        }
    }

    private _drawCrosshair(ctx: CanvasRenderingContext2D) {
        console.log("drawing crosshair");
        const width = ctx.canvas.width;
        const height = ctx.canvas.height;

        ctx.strokeStyle = "red";
        ctx.lineWidth = 2;

        // Draw horizontal line
        ctx.beginPath();
        ctx.moveTo(0, height / 2);
        ctx.lineTo(width, height / 2);
        ctx.stroke();

        // Draw vertical line
        ctx.beginPath();
        ctx.moveTo(width / 2, 0);
        ctx.lineTo(width / 2, height);
        ctx.stroke();
    }
}
