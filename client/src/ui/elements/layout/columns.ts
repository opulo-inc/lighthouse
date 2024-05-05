/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, customElement, html, property, styleMap } from "@glimmer/base/lit";
import { spacingStyles, type Spacing } from "@glimmer/ui/internals/spacing";

@customElement("gl-columns")
export class GlColumns extends LitElement {
    static override styles = [
        spacingStyles,
        css`
            :host {
                display: contents;
                box-sizing: border-box;
                --spacing: var(--sl-spacing-medium);
                --min: 15ch;
            }

            slot {
                display: grid;
                /* See https://smolcss.dev/#smol-css-grid */
                /* min() with 100% prevents overflow in extra narrow spaces */
                grid-template-columns: repeat(auto-fit, minmax(min(100%, var(--min)), 1fr));
                gap: var(--spacing);
            }
        `,
    ];

    @property({ type: String })
    spacing: Spacing = "";

    @property({ attribute: "min-column-width", type: String })
    minColumnWidth: string = "15ch";

    override render() {
        return html`<slot
            style=${styleMap({
                "--min": this.minColumnWidth,
            })}></slot>`;
    }
}
