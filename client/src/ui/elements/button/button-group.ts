/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, customElement, html, property } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import { spacingStyles, type Spacing } from "@glimmer/ui/internals/spacing";

@customElement("gl-button-group")
export class GlButtonGroup extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        spacingStyles,
        css`
            :host {
                box-sizing: border-box;
                display: inline-flex;
                width: fit-content;
                gap: var(--spacing);
            }

            :host([spacing="none"]) {
                gap: 1px;
            }
        `,
    ];

    @property({ type: String, reflect: true })
    spacing: Spacing = "m";

    override render() {
        return html`<slot></slot>`;
    }
}
