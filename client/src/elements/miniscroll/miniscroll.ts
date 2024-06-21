/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { booleanAttribute, element, eventOptions, html, query, state, type PropertyValueMap } from "@glimmer/lit";
import { MutationController } from "@lit-labs/observers/mutation-controller.js";
import { ResizeController } from "@lit-labs/observers/resize-controller.js";
import "../button";
import "../icon";
import styles from "./miniscroll.styles";

/**
 * <gl-miniscroll> is a utility element that provides scroll controls instead
 * of a scroll bar when its slotted content overflows.
 *
 * This is useful for situations where a scrollbar would be undesirable, such
 * as for overflowing tabs or an overflowing activity bar.
 */
@element
export class GlMiniscroll extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @booleanAttribute()
    watchSubtree: boolean = false;

    @booleanAttribute()
    horizontal: boolean = false;

    @booleanAttribute()
    shadow: boolean = false;

    @query(".scrollable-area", true)
    _scrollableArea!: HTMLElement;

    @state()
    _overflow: boolean = false;

    @state()
    _scrolledMin: boolean = false;

    @state()
    _scrolledMax: boolean = false;

    _resizeController: ResizeController;
    _mutationController?: MutationController;

    constructor() {
        super();
        this._resizeController = new ResizeController(this, { callback: this._handleResize });
    }

    override render() {
        return html`<gl-button
                ?hidden=${!this._overflow}
                ?disabled=${this._scrolledMin}
                class="scroll-button"
                variant="ghost"
                icon=${this.horizontal ? "arrow_left" : "arrow_drop_up"}
                @click=${this._handleClickScrollNegative}></gl-button>
            <div class="scrollable-area" @mousewheel=${this._handleMouseWheel}>
                <slot @slotchange=${this._handleSlotChange}></slot>
            </div>
            <gl-button
                ?hidden=${!this._overflow}
                ?disabled=${this._scrolledMax}
                class="scroll-button"
                variant="ghost"
                icon=${this.horizontal ? "arrow_right" : "arrow_drop_down"}
                @click=${this._handleClickScrollPositive}></gl-button>`;
    }

    protected override firstUpdated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
        super.firstUpdated(_changedProperties);
        this._resizeController.observe(this._scrollableArea);

        if (this.watchSubtree && !this._mutationController) {
            this._mutationController = new MutationController(this, {
                target: this,
                callback: this._handleMutation,
                config: {
                    subtree: true,
                    childList: true,
                },
            });
        }
    }

    private get _scrollSize() {
        return this.horizontal ? this._scrollableArea.scrollWidth : this._scrollableArea.scrollHeight;
    }

    private get _clientSize() {
        return this.horizontal ? this._scrollableArea.clientWidth : this._scrollableArea.clientHeight;
    }

    private get _scrollAmount(): number {
        return this.horizontal ? this._scrollableArea.scrollLeft : this._scrollableArea.scrollTop;
    }

    private get _scrollButtonStep(): number {
        return this._clientSize / 2;
    }

    private _handleResize = () => {
        if (this._scrollSize > this._clientSize + 1) {
            this._overflow = true;
            this._checkScrollMinMax();
        } else {
            this._overflow = false;
        }
    };

    private _checkScrollMinMax() {
        this._scrolledMin = this._scrollAmount == 0;
        this._scrolledMax = Math.abs(this._scrollSize - this._clientSize - this._scrollAmount) <= 1;
    }
    private _scroll(delta: number) {
        this._scrollableArea.scrollBy(this.horizontal ? { left: delta } : { top: delta });
        this._checkScrollMinMax();
    }
    private _handleClickScrollNegative() {
        this._scroll(-this._scrollButtonStep);
    }
    private _handleClickScrollPositive() {
        this._scroll(this._scrollButtonStep);
    }

    @eventOptions({ passive: false })
    private _handleMouseWheel(e: WheelEvent) {
        if (!this._overflow) {
            return;
        }

        e.preventDefault();

        let amount = e.deltaY;

        if (this.horizontal) {
            // For a horizontal miniscroll, allow scrolling through items using either vertical or
            // horizontal scrolling. This makes the element a little easier to interact with, since
            // mouse users don't have to hold shift and trackpad users can scroll horizontally.
            amount = -e.deltaY + e.deltaX;
        }

        this._scroll(amount);
    }

    private _handleSlotChange() {
        window.requestAnimationFrame(() => {
            this._handleResize();
        });
    }

    private _handleMutation = () => {
        window.requestAnimationFrame(() => {
            this._handleResize();
        });
    };
}
