/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import styles from "./console-output.styles";

@customElement("gl-console-output")
export class GlConsoleOutput extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    override render() {
        return html`<pre><slot></slot></pre>
            <div id="anchor"></div>`;
    }

    public scrollToBottom() {
        this.shadowRoot?.querySelector("#anchor")?.scrollIntoView();
    }
}
