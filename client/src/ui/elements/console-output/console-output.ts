/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement } from "lit/decorators.js";
import baseStyles from "../../styles/base";

@customElement("gl-console-output")
export class GlConsoleOutput extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                display: block;
                width: 100%;
                height: 100%;
                overflow-y: scroll;
                overflow-x: auto;
                background: rgb(51, 51, 51);
            }

            pre {
                font-family: "IBM Plex Mono", monospace;
                display: block;
                white-space: pre;
                word-wrap: normal;
                line-height: 1.5;
                color: white;
                padding: 0.5rem;
                margin: 0;
            }

            * {
                overflow-anchor: none;
            }

            #anchor {
                overflow-anchor: auto;
                height: 1px;
            }
        `,
    ];

    override render() {
        return html`<pre><slot></slot></pre>
            <div id="anchor"></div>`;
    }

    public scrollToBottom() {
        this.shadowRoot?.querySelector("#anchor")?.scrollIntoView();
    }
}
