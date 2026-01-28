/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlimmerElement, GlMenu } from "@glimmer/elements";
import { attribute, booleanAttribute, element, html, nothing, ref } from "@glimmer/lit";
import { cameraioStore, type CameraName } from "@glimmer/stores/cameraio";

import styles from "./camera-preview.styles";

import { primitiveColors } from "@glimmer/design-tokens";
import { resolveHostUrl } from "@glimmer/stores/connection";
import "@glimmer/workbenches/settings/camera-preview";

type ViewName = CameraName | "vision";

@element
export class DfCameraPreview extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    selected?: ViewName | null;

    @booleanAttribute()
    showTop: boolean = false;

    @booleanAttribute()
    showBottom: boolean = false;

    @booleanAttribute()
    showVision: boolean = false;

    @attribute()
    visionImageUrl?: string | null;

    @booleanAttribute()
    showCrosshair: boolean = true;

    get viewNames() {
        const { showTop, showBottom, showVision } = this;
        const viewNames: ViewName[] = ([
            showTop ? "top" : null,
            showBottom ? "bottom" : null,
            showVision ? "vision" : null,
        ].filter((v) => v != null) as ViewName[]) || ["top"];
        return viewNames;
    }

    get selectedOrDefault(): ViewName {
        const { selected, viewNames } = this;
        return selected ?? viewNames[0] ?? "top";
    }

    get resolvedVisionImageUrl(): URL | null {
        const { visionImageUrl } = this;
        return visionImageUrl ? resolveHostUrl(visionImageUrl) : null;
    }

    _cameras = useSelector(
        this,
        cameraioStore.select(({ top, bottom }) => ({ top, bottom })),
    );

    override render() {
        const { showTop, showBottom, showVision, resolvedVisionImageUrl, selectedOrDefault } = this;

        const views = [
            showTop
                ? html`<gl-settings-workbench-camera-preview
                      which="top"
                      ?hidden=${selectedOrDefault != "top"}></gl-settings-workbench-camera-preview>`
                : nothing,
            showBottom
                ? html`<gl-settings-workbench-camera-preview
                      which="bottom"
                      ?hidden=${selectedOrDefault != "bottom"}></gl-settings-workbench-camera-preview>`
                : nothing,
            showVision && resolvedVisionImageUrl
                ? html`<img
                      part="vision-image"
                      src=${resolvedVisionImageUrl.href}
                      ?hidden=${selectedOrDefault != "vision"} />`
                : nothing,
        ];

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
                                (this.selected = (target as GlMenu)?.selected as ViewName)}>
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

        let imageUrl = null;

        switch (selected) {
            case "top":
            case "bottom":
                imageUrl = cameras[selected].snapshot_url;
                break;
            case "vision":
                imageUrl = this.resolvedVisionImageUrl?.href;
                break;
        }

        if (!imageUrl) {
            console.error(`no image URL available for view: ${selected}`);
            return;
        }

        const anchor = document.createElement("a");
        anchor.href = imageUrl;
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
