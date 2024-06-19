/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { autoUpdate, computePosition, flip, offset, size, type Placement } from "@floating-ui/dom";
import { GlimmerElement } from "@glimmer/elements/base";
import { attribute, booleanAttribute, element, html, numberAttribute } from "@glimmer/lit";
import { IsInvokable } from "@glimmer/lit/invokers";
import { PopoverCloseEvent, PopoverOpenEvent } from "./popover.events";
import styles from "./popover.styles";

/**
 * Element wrapper over floating-ui, similar to the HTML Popover API
 *
 * This differs from the native Popover API:
 * - It provides positioning via floating-ui, which could be replaced with CSS Anchor Positioning but at the time of
 *   writing it wasn't quite as useful as floating-ui.
 * - It uses our invokers implementation instead of native popovertarget attribtues. This is mostly to reduce code
 *   and be consistent.
 *
 *
 * Refs:
 * - https://floating-ui.com
 * - https://developer.mozilla.org/en-US/docs/Web/API/Popover_API
 * - https://developer.chrome.com/blog/anchor-positioning-api
 */
@element
export class GlPopover extends IsInvokable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    anchor?: string;

    @attribute()
    placement: Placement = "top";

    @booleanAttribute()
    flip: boolean = false;

    @numberAttribute()
    distance: number = 0;

    @attribute()
    sync?: "width" | "height" | "both";

    /* Lifecycle callbacks */

    override connectedCallback(): void {
        super.connectedCallback();
        this.addEventListener("toggle", this._handleToggle);

        if (!this.popover) {
            this.popover = "auto";
        }
    }

    override disconnectedCallback(): void {
        this.removeEventListener("toggle", this._handleToggle);
        super.disconnectedCallback();
    }

    override render() {
        return html`<slot></slot>`;
    }

    /* Event handlers */

    public override invokeCallback(action: string, invoker: HTMLElement): void {
        console.log("invoked", action);
        switch (action) {
            case "open":
                this.showPopover();
                break;
            case "close":
            case "closed":
                this.hidePopover();
                break;
            case "toggle":
            default:
                this.togglePopover();
                break;
        }
    }

    private _handleToggle = (e: Event) => {
        // Workaround for TS not quite having the right typedefs for this event
        const newState = (e as ToggleEvent).newState;

        if (newState == "open") {
            this._startFloating();
        } else {
            this._stopFloating();
        }
    };

    /* Internals */

    private _cleanupAutoUpdate: (() => void) | null = null;
    private _anchor: HTMLElement | null = null;

    private _determineAnchor() {
        if (!this.anchor) {
            this._anchor = this.parentElement ?? ((this.getRootNode() as ShadowRoot).host as HTMLElement);
            return this._anchor;
        }
        const root = this.getRootNode() as Document | ShadowRoot;
        this._anchor = root.getElementById(this.anchor);
        return this._anchor;
    }

    private _startFloating() {
        super.showPopover();
        this._determineAnchor();

        if (!this._anchor) {
            return;
        }

        if (!this._cleanupAutoUpdate) {
            this._cleanupAutoUpdate = autoUpdate(this._anchor, this, () => {
                void this._updatePosition();
            });
        }

        this.dispatchEvent(new PopoverOpenEvent());
    }

    private _stopFloating() {
        super.hidePopover();

        if (this._cleanupAutoUpdate) {
            this._cleanupAutoUpdate();
            this._cleanupAutoUpdate = null;
        }

        this.dispatchEvent(new PopoverCloseEvent());
    }

    private async _updatePosition() {
        if (!this._anchor) {
            return;
        }

        const middleware = [];

        if (this.sync) {
            middleware.push(
                size({
                    apply: ({ rects }) => {
                        const syncWidth = this.sync === "width" || this.sync === "both";
                        const syncHeight = this.sync === "height" || this.sync === "both";
                        this.style.width = syncWidth ? `${rects.reference.width}px` : "";
                        this.style.height = syncHeight ? `${rects.reference.height}px` : "";
                    },
                }),
            );
        }

        if (this.flip) {
            middleware.push(flip({ padding: this.distance }));
        }

        if (this.distance != 0) {
            middleware.push(offset(this.distance));
        }

        middleware.push(
            size({
                apply({ availableWidth, availableHeight, elements }) {
                    Object.assign(elements.floating.style, {
                        maxWidth: `${availableWidth}px`,
                        maxHeight: `${availableHeight}px`,
                    });
                },
                padding: this.distance,
            }),
        );

        const { x, y } = await computePosition(this._anchor, this, {
            placement: this.placement,
            middleware: middleware,
        });

        Object.assign(this.style, {
            left: `${x}px`,
            top: `${y}px`,
        });
    }
}
