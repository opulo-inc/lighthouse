/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, booleanAttribute, css, element, html } from "@glimmer/base/lit";

@element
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

    @booleanAttribute()
    grow: boolean = false;

    override render() {
        return html`<slot></slot>`;
    }
}
