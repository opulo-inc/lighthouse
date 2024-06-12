/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { attribute, booleanAttribute, css, element, html, query, queryAssignedElements } from "@glimmer/lit";
import type { SemanticColorName } from "@glimmer/ui/design-tokens";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../button";
import "../icon";
import type { GlPopover, PopoverOpenEvent } from "../popover/popover";
import "./menu";
import type { GlMenu } from "./menu";

@element
export class GlDropdownMenu extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        css`
            :host {
                --border-radius-left: var(--gl-button-radius);
                --border-radius-right: var(--gl-button-radius);
            }

            gl-button {
                --border-radius-left: inherit;
                --border-radius-right: inherit;
            }

            gl-popover {
                padding: 1px;
            }
        `,
    ];

    @attribute()
    variant: SemanticColorName = "primary";

    @booleanAttribute()
    quiet: boolean = false;

    @booleanAttribute()
    disabled: boolean = false;

    override connectedCallback(): void {
        super.connectedCallback();
        this.addEventListener("focusout", this._handleFocusOut);
    }

    override disconnectedCallback(): void {
        this.removeEventListener("focusout", this._handleFocusOut);
        super.disconnectedCallback();
    }

    override render() {
        return html`
            <gl-button
                part="button"
                id="dropdown-toggle"
                popovertarget="dropdown-menu"
                dropdown
                variant=${this.variant}
                ?quiet=${this.quiet}
                ?disabled=${this.disabled}></gl-button>
            <gl-popover
                part="dropdown"
                id="dropdown-menu"
                anchor="dropdown-toggle"
                placement="bottom-end"
                distance="4"
                @--popover-open=${this._handlePopoverOpen}>
                <slot></slot>
            </gl-popover>
        `;
    }

    @queryAssignedElements({ selector: "gl-menu" })
    private _menu!: GlMenu[];

    @query("gl-popover", true)
    private _popover!: GlPopover;

    private _handlePopoverOpen(e: PopoverOpenEvent) {
        if (!this._menu) {
            return;
        }

        const [menu] = this._menu;
        if (!menu) {
            return;
        }

        menu.tabIndex = -1;
        menu.focus();
        console.log(e, menu);
    }

    private _handleFocusOut = (e: FocusEvent) => {
        // Don't close the menu if focus changed due to a click on a menu item
        if (
            e.relatedTarget &&
            (this.contains(e.relatedTarget as HTMLElement) || this.shadowRoot?.contains(e.relatedTarget as HTMLElement))
        ) {
            return;
        }

        this._popover.hidePopover();
    };
}
