/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, customElement, html, property, queryAssignedElements } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import { spacingStyles, type Spacing } from "@glimmer/ui/internals/spacing";
import type { GlButton } from "./button";

@customElement("gl-button-group")
export class GlButtonGroup extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        spacingStyles,
        css`
            :host {
                box-sizing: border-box;
                display: inline-flex;
                align-items: flex-end;
                width: auto;
                gap: var(--spacing);
            }

            :host([spacing="none"]) {
                gap: 1px;
            }

            ::slotted(gl-text-input) {
                flex: 1;
            }

            :host([split]) {
                gap: 1px;
            }
        `,
    ];

    @property({ type: String, reflect: true })
    spacing: Spacing = "m";

    @property({ type: Boolean, reflect: true })
    split: boolean = false;

    @queryAssignedElements({ selector: "[dropdown]" })
    private _dropdown?: GlButton;

    override render() {
        if (this._dropdown) {
            this.split = true;
        }

        return html`<slot></slot>`;
    }
}
