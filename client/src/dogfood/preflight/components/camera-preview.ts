/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement, GlMenu } from "@glimmer/elements";
import { attribute, booleanAttribute, element, html, ref } from "@glimmer/lit";
import { cameraioStore, type CameraName } from "@glimmer/stores/cameraio";

import styles from "./camera-preview.styles";

import { primitiveColors } from "@glimmer/design-tokens";
import "@glimmer/workbenches/settings/camera-preview";

@element
export class DfCameraPreview extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    selected?: CameraName | null;

    @booleanAttribute()
    showTop: boolean = false;

    @booleanAttribute()
    showBottom: boolean = false;

    @booleanAttribute()
    showVision: boolean = false;

    @booleanAttribute()
    showCrosshair: boolean = true;

    get viewNames() {
        const { showTop, showBottom, showVision } = this;
        const viewNames: CameraName[] = ([
            showTop ? "top" : null,
            showBottom ? "bottom" : null,
            showVision ? "vision" : null,
        ].filter((v) => v != null) as CameraName[]) || ["top"];
        return viewNames;
    }

    get selectedOrDefault(): CameraName {
        const { selected, viewNames } = this;
        return selected ?? viewNames[0] ?? "top";
    }

    _cameras = useSelector(
        this,
        cameraioStore.select(({ top, bottom, vision }) => ({ top, bottom, vision })),
    );

    override render() {
        const { showTop, showBottom, showVision, viewNames, selectedOrDefault } = this;

        const views = viewNames.map(
            (viewName) =>
                html`<gl-settings-workbench-camera-preview
                    which=${viewName}
                    ?hidden=${selectedOrDefault != viewName}></gl-settings-workbench-camera-preview>`,
        );

        return html`
            <gl-contain-aspect-ratio aspect-ratio="16/9">
                <div part="base">
                    ${views}
                    <canvas
                        ${ref(this._handleCanvas)}
                        part="crosshair-overlay"
                        width="1280"
                        height="720"
                        ?hidden=${!this.showCrosshair}></canvas>
                    <canvas
                        part="interaction-overlay"
                        width="1280"
                        height="720"
                        @mousedown=${this._handleInteractionOverlayClick}></canvas>
                    <gl-stack part="message-overlay" align-items="center" padding="3">
                        <slot name="message"></slot>
                    </gl-stack>
                    <gl-stack part="controls-overlay" horizontal justify-content="space-between" padding="3">
                        <gl-button-group align="left" spacing="3">
                            <gl-button
                                title="toggle crosshair"
                                name="crosshair"
                                toggle
                                trailing-icon="point_scan"
                                ?checked=${this.showCrosshair}
                                @--button-click=${() => (this.showCrosshair = !this.showCrosshair)}>
                            </gl-button>
                            <gl-button
                                title="save"
                                name="save"
                                action
                                icon="save"
                                @--button-click=${this._handleSaveClick}></gl-button>
                        </gl-button-group>
                        <gl-menu
                            horizontal
                            selected=${selectedOrDefault}
                            @change=${({ target }: Event) =>
                                (this.selected = (target as GlMenu)?.selected as CameraName)}>
                            <gl-menu-item value="top" ?hidden=${!showTop}>
                                <gl-icon slot="icon">face_down</gl-icon>
                                Top
                            </gl-menu-item>
                            <gl-menu-item value="bottom" ?hidden=${!showBottom}>
                                <gl-icon slot="icon">face_up</gl-icon>
                                Bottom
                            </gl-menu-item>
                            <gl-menu-item value="vision" ?hidden=${!showVision}>
                                <gl-icon slot="icon">visibility</gl-icon>
                                Vision
                            </gl-menu-item>
                        </gl-menu>
                    </gl-stack>
                </div>
            </gl-contain-aspect-ratio>
        `;
    }

    private _handleSaveClick() {
        const selected = this.selectedOrDefault;
        const cameras = this._cameras.get();
        const camera = cameras[selected];
        const snapshotUrl = camera.snapshot_url;

        if (!snapshotUrl) {
            return;
        }

        const anchor = document.createElement("a");
        anchor.href = snapshotUrl;
        anchor.download = `${selected}.jpg`;
        anchor.target = "_blank";
        anchor.type = "image/jpeg";
        anchor.click();
    }

    private _handleCanvas(element?: Element) {
        if (!element) {
            return;
        }

        const ctx = (element as HTMLCanvasElement).getContext("2d", {
            alpha: true,
            willReadFrequently: false,
            desynchronized: true,
        });

        if (!ctx) {
            console.error("failed to get canvas2d context");
            return;
        }

        const w = ctx.canvas.width;
        const h = ctx.canvas.height;
        const cx = w / 2;
        const cy = h / 2;
        const ex = h / 4;

        ctx.strokeStyle = primitiveColors.green[600];
        ctx.lineWidth = 2;

        // Draw horizontal line
        ctx.beginPath();
        ctx.moveTo(cx - ex, cy);
        ctx.lineTo(cx + ex, cy);
        ctx.stroke();

        // Draw vertical line
        ctx.beginPath();
        ctx.moveTo(cx, cy - ex);
        ctx.lineTo(cx, cy + ex);
        ctx.stroke();
    }

    private _handleInteractionOverlayClick(e: MouseEvent) {
        console.log(e);
    }
}
