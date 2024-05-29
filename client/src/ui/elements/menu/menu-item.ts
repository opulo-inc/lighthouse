/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { IsSelectable, element, html, query } from "@glimmer/base/lit";
import { SlotPresenceController } from "@glimmer/base/lit/has-slot";
import type { KeyboardFocusEvent } from "@glimmer/base/lit/keyboard-navigation";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../popover";
import type { GlPopover } from "../popover";
import menuItemStyles from "./menu-item.styles";

@element
export class GlMenuItem extends IsSelectable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, menuItemStyles];

    private _slots = new SlotPresenceController(this, "submenu");

    override tabIndex: number = -1;

    override connectedCallback(): void {
        super.connectedCallback();
        this.addEventListener("click", this._handleClick);
        this.addEventListener("--keyboardfocusin", this._handleKeyboardFocusIn);
        this.addEventListener("--keyboardfocusout", this._handleKeyboardFocusOut);
    }

    override disconnectedCallback(): void {
        this.removeEventListener("click", this._handleClick);
        this.removeEventListener("--keyboardfocusin", this._handleKeyboardFocusIn);
        this.removeEventListener("--keyboardfocusout", this._handleKeyboardFocusOut);
        super.disconnectedCallback();
    }

    override render() {
        const hasChild = this._slots.has("submenu");

        if (!hasChild) {
            return html`<slot></slot>`;
        }

        return html`<div class="base">
                <slot></slot>
                <gl-icon>chevron_right</gl-icon>
            </div>
            <gl-popover id="popover" placement="right" distance="2">
                <slot name="submenu"></slot>
            </gl-popover>`;
    }

    @query("gl-popover", true)
    private _popover?: GlPopover;

    private _handleClick = (e: MouseEvent) => {
        if (!this._popover) {
            return;
        }
        this._popover.togglePopover();
    };

    private _handleKeyboardFocusIn = (e: KeyboardFocusEvent) => {
        this._popover?.showPopover();
    };

    private _handleKeyboardFocusOut = (e: KeyboardFocusEvent) => {
        this._popover?.hidePopover();
    };
}
