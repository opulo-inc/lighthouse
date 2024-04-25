/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement, property } from "lit/decorators.js";

@customElement("gl-center")
export class GlCenter extends LitElement {
    static override styles = css`
        :host {
            box-sizing: border-box;
            display: grid;
            place-items: center;
        }

        :host([grow]) {
            width: 100%;
            height: 100%;
        }
    `;

    @property({ type: Boolean })
    grow: boolean = false;

    override render() {
        return html`<slot></slot>`;
    }
}
