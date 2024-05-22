/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, customElement, html, property } from "@glimmer/base/lit";
import { spacingStyles, type Spacing } from "@glimmer/ui/design-tokens/spacing";
import { GlimmerElement } from "@glimmer/ui/internals";

@customElement("gl-button-group")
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
            :host([spacing="none"]) ::slotted(gl-button) {
                --border-radius-left: 0;
                --border-radius-right: 0;
            }
            :host([split]) ::slotted(gl-button:first-child),
            :host([spacing="none"]) ::slotted(gl-button:first-child) {
                --border-radius-left: var(--gl-button-radius);
            }
            :host([split]) ::slotted(gl-button:last-child),
            :host([spacing="none"]) ::slotted(gl-button:last-child) {
                --border-radius-right: var(--gl-button-radius);
            }
        `,
    ];

    @property({ type: String, reflect: true })
    spacing: Spacing = "m";

    @property({ type: Boolean, reflect: true })
    split: boolean = false;

    override render() {
        return html`<slot></slot>`;
    }
}
