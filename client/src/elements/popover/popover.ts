/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { autoUpdate, computePosition, flip, offset, size, type Placement } from "@floating-ui/dom";
import { GlimmerElement } from "@glimmer/elements/base";
import { attribute, booleanAttribute, element, html, numberAttribute } from "@glimmer/lit";
import styles from "./popover.styles";

/**
 * Element wrapper over floating-ui
 *
 * Refs:
 * - https://floating-ui.com
 */
@element
export class GlPopover extends GlimmerElement {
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

    private _cleanupAutoUpdate: (() => void) | null = null;
    private _anchor: HTMLElement | null = null;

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

    private _handleToggle = (e: Event) => {
        // Workaround for TS not quite having the right typedefs for this event
        if ((e as ToggleEvent).newState == "open") {
            this._startFloating();
        } else {
            this._stopFloating();
        }
    };
}

export class PopoverOpenEvent extends Event {
    constructor() {
        super("--popover-open", { bubbles: true, composed: true });
    }
}

export class PopoverCloseEvent extends Event {
    constructor() {
        super("--popover-close", { bubbles: true, composed: true });
    }
}
