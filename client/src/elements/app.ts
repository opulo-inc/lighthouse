/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement } from "lit/decorators.js";
import "./shoelace";
import baseStyles from "./styles";

@customElement("gl-app")
export class GlimmerAppElement extends LitElement {
    static override styles = [baseStyles, css``];

    override connectedCallback(): void {
        super.connectedCallback();
    }

    override render() {
        return html`<p>Hello! <sl-button>Shoelace!</sl-button></p>`;
    }
}
