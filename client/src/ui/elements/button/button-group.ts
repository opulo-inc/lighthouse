/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import {
    attribute,
    booleanAttribute,
    css,
    element,
    html,
    queryAssignedElements,
    type PropertyValueMap,
} from "@glimmer/base/lit";
import { spacingStyles, type Spacing } from "@glimmer/ui/design-tokens/spacing";
import { GlimmerElement } from "@glimmer/ui/internals";

@element
export class GlButtonGroup extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        spacingStyles,
        css`
            :host {
                box-sizing: border-box;
                display: inline-flex;
                gap: var(--spacing);
                align-items: flex-end;
                width: auto;
            }

            ::slotted(gl-text-field) {
                flex: 1;
            }

            :host([split]) {
                gap: 1px;
            }

            :host([split]) ::slotted(gl-button),
            :host([spacing="none"]) ::slotted(gl-button),
            :host([split]) ::slotted(gl-dropdown-menu) {
                --border-radius-left: 0;
                --border-radius-right: 0;
            }
            :host([split]) ::slotted(gl-button:first-child),
            :host([spacing="none"]) ::slotted(gl-button:first-child),
            :host([split]) ::slotted(gl-dropdown-menu:first-child) {
                --border-radius-left: var(--gl-button-radius);
            }
            :host([split]) ::slotted(gl-button:last-child),
            :host([spacing="none"]) ::slotted(gl-button:last-child),
            :host([split]) ::slotted(gl-dropdown-menu) {
                --border-radius-right: var(--gl-button-radius);
            }

            :host([align="right"]) {
                justify-content: flex-end;
            }
        `,
    ];

    @attribute()
    spacing: Spacing = "m";

    @booleanAttribute()
    split: boolean = false;

    @attribute()
    align: "" | "left" | "right" | null = null;

    @queryAssignedElements({ selector: "gl-dropdown-menu" })
    _dropdownMenu!: Array<HTMLElement>;

    override render() {
        return html`<slot></slot>`;
    }

    protected override firstUpdated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
        super.firstUpdated(_changedProperties);
        // If this has a <gl-dropdown-menu> child, automatically set split = true.
        if (this._dropdownMenu.length) {
            this.split = true;
        }
    }
}
