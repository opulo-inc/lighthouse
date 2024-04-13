/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement } from "lit/decorators.js";
import baseStyles from "./styles/base";

@customElement("gl-console-output")
export class GlConsoleOutput extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                display: block;
                width: 100%;
                max-width: 100%;
                height: 100%;
                max-height: 100%;
            }

            pre {
                font-family: "IBM Plex Mono", monospace;
                display: block;
                width: 100%;
                max-width: 100%;
                height: 100%;
                max-height: 100%;
                white-space: pre;
                word-wrap: normal;
                overflow-x: scroll;
                overflow-y: scroll;
                line-height: 1.5;
                color: white;
                background: rgb(51, 51, 51);
                padding: 0.5rem;
                margin: 0;
            }
        `,
    ];

    override render() {
        return html`<pre><slot></slot></pre>`;
    }
}
