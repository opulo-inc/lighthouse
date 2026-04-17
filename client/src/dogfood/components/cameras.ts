/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { primitiveColors } from "@glimmer/design-tokens";
import { GlimmerElement, GlMenu } from "@glimmer/elements";
import { attribute, booleanAttribute, dotProperty, element, html, nothing, ref } from "@glimmer/lit";
import type { Result } from "@glimmer/schema/glimmer.common.result";
import { cameraioStore, type CameraName, type CameraState } from "@glimmer/stores/cameraio";

import { resolveImageUrl } from "../stores/images";
import "./camera-stream";
import styles from "./cameras.styles";

type ViewName = CameraName | "vision";

type ResultWithImage = Result<
    {
        image_url?: string;
        original_image_url?: string;
        annotated_image_url?: string;
    },
    {
        image_url?: string;
        original_image_url?: string;
        annotated_image_url?: string;
    }
>;

@element
export class DfCameras extends GlimmerElement {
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

    @dotProperty()
    visionResult?: ResultWithImage | null = null;

    @booleanAttribute()
    showCrosshair: boolean = true;

    @watch(cameraioStore.leaves.top)
    accessor _topCamera!: CameraState | null;

    @watch(cameraioStore.leaves.bottom)
    accessor _bottomCamera!: CameraState | null;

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
        const { visionImageUrl, visionResult } = this;

        const resultValue = visionResult?.value ?? visionResult?.error ?? null;
        const resultImage =
            resultValue?.annotated_image_url ?? resultValue?.original_image_url ?? resultValue?.image_url ?? null;

        const imageUrl = resultImage ?? visionImageUrl;
        return resolveImageUrl(imageUrl);
    }

    private _interactionOverlay = new InteractionOverlay();

    override render() {
        const {
            showTop,
            showBottom,
            showVision,
            resolvedVisionImageUrl,
            selectedOrDefault,
            _topCamera,
            _bottomCamera,
        } = this;

        const views = [
            showTop
                ? html`<df-camera-stream
                      name="top"
                      .camera=${_topCamera}
                      ?hidden=${selectedOrDefault != "top"}></df-camera-stream>`
                : nothing,
            showBottom
                ? html`<df-camera-stream
                      name="bottom"
                      .camera=${_bottomCamera}
                      ?hidden=${selectedOrDefault != "bottom"}></df-camera-stream>`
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
                        ${ref(this._interactionOverlay.handleCanvas)}
                        part="crosshair-overlay"
                        width="1280"
                        height="720"
                        ?hidden=${!this.showCrosshair}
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
                            padding="1"
                            spacing="3"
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
        const { selectedOrDefault: selected, _topCamera, _bottomCamera } = this;

        let imageUrl = null;

        switch (selected) {
            case "top":
                imageUrl = _topCamera?.snapshot_url;
                break;
            case "bottom":
                imageUrl = _bottomCamera?.snapshot_url;
                break;
            case "vision":
                imageUrl = this.resolvedVisionImageUrl;
                break;
        }

        if (!imageUrl) {
            console.error(`no image URL available for view: ${selected}`);
            return;
        }

        const href = resolveImageUrl(imageUrl).href;

        const anchor = document.createElement("a");
        anchor.href = href;
        anchor.download = `${selected}.jpg`;
        anchor.target = "_blank";
        anchor.type = "image/jpeg";
        anchor.click();
    }

    private _handleInteractionOverlayClick(e: MouseEvent) {
        console.log(e);
    }
}

class InteractionOverlay {
    public handleCanvas = (element?: Element) => {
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

        this.drawCrosshair(ctx);
    };

    public drawCrosshair(ctx: CanvasRenderingContext2D) {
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
}
