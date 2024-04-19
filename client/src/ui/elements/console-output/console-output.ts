/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, html } from "lit";
import { customElement } from "lit/decorators.js";
import baseStyles from "../../styles/base.styles";
import styles from "./console-output.styles";

@customElement("gl-console-output")
export class GlConsoleOutput extends LitElement {
    static override styles = [baseStyles, styles];

    override render() {
        return html`<pre><slot></slot></pre>
            <div id="anchor"></div>`;
    }

    public scrollToBottom() {
        this.shadowRoot?.querySelector("#anchor")?.scrollIntoView();
    }
}
