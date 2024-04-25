/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement, property } from "lit/decorators.js";

@customElement("gl-stack")
export class GlStack extends LitElement {
    static override styles = css`
        :host {
            box-sizing: border-box;
            display: flex;
            flex-direction: column;
            gap: var(--sl-spacing-medium);
        }

        :host([spacing="none"]) {
            gap: 0;
        }
        :host([spacing="3xs"]) {
            gap: var(--sl-spacing-3x-small);
        }
        :host([spacing="2xs"]) {
            gap: var(--sl-spacing-2x-small);
        }
        :host([spacing="xs"]) {
            gap: var(--sl-spacing-x-small);
        }
        :host([spacing="s"]) {
            gap: var(--sl-spacing-small);
        }
        :host([spacing="m"]) {
            gap: var(--sl-spacing-medium);
        }
        :host([spacing="l"]) {
            gap: var(--sl-spacing-large);
        }
        :host([spacing="xl"]) {
            gap: var(--sl-spacing-x-large);
        }
        :host([spacing="2xl"]) {
            gap: var(--sl-spacing-2x-large);
        }
        :host([spacing="3xl"]) {
            gap: var(--sl-spacing-3x-large);
        }
        :host([spacing="4xl"]) {
            gap: var(--sl-spacing-4x-large);
        }

        :host([align="start"]),
        :host([align="left"]) {
            align-items: flex-start;
        }
        :host([align="center"]) {
            align-items: center;
        }
        :host([align="right"]),
        :host([align="end"]) {
            align-items: flex-end;
        }
        :host([align="stretch"]) {
            align-items: stretch;
        }
    `;

    @property({ type: String })
    spacing: "none" | "3xs" | "2xs" | "xs" | "s" | "m" | "l" | "xl" | "2xl" | "3xl" | "4xl" | "" = "";

    @property({ type: String })
    align: "left" | "start" | "center" | "right" | "end" | "stretch" | "baseline" | "" = "";

    override render() {
        return html`<slot></slot>`;
    }
}
