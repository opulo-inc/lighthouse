/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, customElement, html, property } from "@glimmer/base/lit";
import { spacingStyles, type Spacing } from "@glimmer/ui/internals/spacing";

@customElement("gl-stack")
export class GlStack extends LitElement {
    static override styles = [
        spacingStyles,
        css`
            :host {
                box-sizing: border-box;
                display: flex;
                flex-direction: column;
                --spacing: var(--sl-spacing-medium);
                gap: var(--spacing);
            }

            :host([horizontal]) {
                flex-direction: row;
            }

            :host([align-items="start"]),
            :host([align-items="left"]) {
                align-items: flex-start;
            }
            :host([align-items="center"]) {
                align-items: center;
            }
            :host([align-items="right"]),
            :host([align-items="end"]) {
                align-items: flex-end;
            }
            :host([align-items="stretch"]) {
                align-items: stretch;
            }

            ::slotted(.grow) {
                flex-grow: 1;
            }
        `,
    ];

    @property({ type: Boolean })
    horizontal: boolean = false;

    @property({ type: String })
    spacing: Spacing = "";

    @property({ attribute: "align-items", type: String })
    alignItems: "left" | "start" | "center" | "right" | "end" | "stretch" | "baseline" | "" = "";

    override render() {
        return html`<slot></slot>`;
    }
}
