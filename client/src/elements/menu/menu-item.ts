/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import {
    IsSelectable,
    SlotPresenceController,
    element,
    html,
    nothing,
    query,
    type KeyboardFocusEvent,
} from "@glimmer/lit";
import "../popover";
import type { GlPopover } from "../popover";
import menuItemStyles from "./menu-item.styles";

@element
export class GlMenuItem extends IsSelectable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, menuItemStyles];

    private _slots = new SlotPresenceController(this, "submenu", "icon");

    override tabIndex: number = -1;

    override connectedCallback(): void {
        super.connectedCallback();

        this.listen("click", this._handleClick);
        this.listen("--keyboardfocusin", this._handleKeyboardFocusIn);
        this.listen("--keyboardfocusout", this._handleKeyboardFocusOut);
    }

    override render() {
        const hasChild = this._slots.has("submenu");
        const hasIcon = this._slots.has("icon");

        const icon = hasIcon
            ? html`<div part="icon">
                  <slot name="icon"></slot>
              </div>`
            : nothing;

        const baseContents = html`${icon}
            <div part="content">
                <slot></slot>
            </div>`;

        if (!hasChild) {
            return html`<div part="base">${baseContents}</div>`;
        }

        return html`<div part="base">
                ${baseContents}
                <gl-icon>chevron_right</gl-icon>
            </div>
            <gl-popover id="popover" placement="right" distance="2">
                <slot name="submenu"></slot>
            </gl-popover>`;
    }

    @query("gl-popover", true)
    private _popover?: GlPopover;

    private _handleClick(e: MouseEvent) {
        if (!this._popover) {
            return;
        }
        this._popover.togglePopover();
    }

    private _handleKeyboardFocusIn(e: KeyboardFocusEvent) {
        this._popover?.showPopover();
    }

    private _handleKeyboardFocusOut(e: KeyboardFocusEvent) {
        this._popover?.hidePopover();
    }
}
