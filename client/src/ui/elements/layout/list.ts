/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, attribute, booleanAttribute, css, element, html } from "@glimmer/base/lit";
import { spacingStyles, type Spacing } from "@glimmer/ui/design-tokens/spacing";

@element
export class GlList extends LitElement {
    static override styles = [
        spacingStyles,
        css`
            :host {
                box-sizing: border-box;
                display: flex;
                flex-direction: column;
                background: var(--bg);
                --bg: transparent;
                --bg-odd: var(--sl-color-neutral-50);
                --bg-even: var(--sl-color-neutral-100);
                --bg-hover: var(--sl-color-neutral-0);
            }

            :host([striped]) ::slotted(gl-list-item:nth-of-type(odd)) {
                background: var(--bg-odd);
            }
            :host([striped]) ::slotted(gl-list-item:nth-of-type(even)) {
                background: var(--bg-even);
            }
            :host([hoverable]) ::slotted(gl-list-item:hover) {
                background: var(--bg-hover);
            }
        `,
    ];

    @booleanAttribute()
    striped: boolean = false;

    @booleanAttribute()
    hoverable: boolean = false;

    @attribute()
    spacing: Spacing = "2";

    override render() {
        return html`<slot></slot>`;
    }
}

@element
export class GlListItem extends LitElement {
    static override styles = css`
        :host {
            display: block;
            padding-block: var(--spacing);
            padding-inline: var(--spacing);
        }
    `;

    override render() {
        return html`<slot></slot>`;
    }
}
