/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement, property } from "lit/decorators.js";
import { styleMap } from "lit/directives/style-map.js";

@customElement("gl-columns")
export class GlColumns extends LitElement {
    static override styles = css`
        :host {
            display: contents;
            box-sizing: border-box;
            --gap: var(--sl-spacing-medium);
            --min: 15ch;
        }

        slot {
            display: grid;

            display: grid;
            /* See https://smolcss.dev/#smol-css-grid */
            /* min() with 100% prevents overflow in extra narrow spaces */
            grid-template-columns: repeat(auto-fit, minmax(min(100%, var(--min)), 1fr));
            gap: var(--gap);
        }

        :host([spacing="none"]) {
            --gap: 0;
        }
        :host([spacing="3xs"]) {
            --gap: var(--sl-spacing-3x-small);
        }
        :host([spacing="2xs"]) {
            --gap: var(--sl-spacing-2x-small);
        }
        :host([spacing="xs"]) {
            --gap: var(--sl-spacing-x-small);
        }
        :host([spacing="s"]) {
            --gap: var(--sl-spacing-small);
        }
        :host([spacing="m"]) {
            --gap: var(--sl-spacing-medium);
        }
        :host([spacing="l"]) {
            --gap: var(--sl-spacing-large);
        }
        :host([spacing="xl"]) {
            --gap: var(--sl-spacing-x-large);
        }
        :host([spacing="2xl"]) {
            --gap: var(--sl-spacing-2x-large);
        }
        :host([spacing="3xl"]) {
            --gap: var(--sl-spacing-3x-large);
        }
        :host([spacing="4xl"]) {
            --gap: var(--sl-spacing-4x-large);
        }
    `;

    @property({ type: String })
    spacing: "none" | "3xs" | "2xs" | "xs" | "s" | "m" | "l" | "xl" | "2xl" | "3xl" | "4xl" | "" = "";

    @property({ attribute: "min-column-width", type: String })
    minColumnWidth: string = "15ch";

    override render() {
        return html`<slot
            style=${styleMap({
                "--min": this.minColumnWidth,
            })}></slot>`;
    }
}
