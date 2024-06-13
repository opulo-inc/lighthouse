/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { designTokensStyles } from "@glimmer/design-tokens";
import { css, element, html, LitElement } from "@glimmer/lit";

/**
 * Adds all design tokens as css custom properties.
 *
 * This element is generally the highest-level parent element to all other
 * <gl-*> elements, since they almost all depend in some way on the CSS
 * variables.
 */
@element
export class GlTheme extends LitElement {
    static override styles = [
        designTokensStyles,
        css`
            :host {
                display: contents;
            }
        `,
    ];

    override render() {
        return html`<slot></slot>`;
    }
}
