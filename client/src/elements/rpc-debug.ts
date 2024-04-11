/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement, property } from "lit/decorators.js";
import { glimmer } from "../core/globals";
import "./console-output";
import "./shoelace";
import baseStyles from "./styles";
import type { GlimmerState } from "../core/glimmer";

@customElement("gl-rpc-debug")
export class GlRPCDebugElement extends LitElement {
    static override styles = [
        baseStyles,
        css`
            :host {
                height: 100%;
                display: grid;
                grid-template-rows: min-content auto;
            }

            .rpc-status {
                font-family: var(--sl-font-sans);
                font-size: var(--sl-font-size-small);
                font-weight: var(--sl-font-weight-normal);
                color: var(--sl-color-neutral-900);
                line-height: var(--sl-line-height-normal);
                white-space: nowrap;
                padding: var(--sl-spacing-x-small);
            }
            .rpc-status.ready {
                color: var(--sl-color-success-600);
            }
            .rpc-status.closed {
                color: var(--sl-color-danger-600);
            }
        `,
    ];

    @property({ attribute: false })
    private connectionState: GlimmerState["connection"] = { status: "none" };

    override connectedCallback(): void {
        super.connectedCallback();
        this.connectionState = glimmer.state.connection;
        // TODO: Dispose
        glimmer.onStateChange((state) => {
            this.connectionState = state.connection;
        });
    }

    override render() {
        const s = this.connectionState;

        let conn_message;
        switch (s.status) {
            case "none":
                conn_message = `Not connected`;
                break;
            case "connecting":
                conn_message = `Connecting to ${s.url}...`;
                break;
            case "ready":
                conn_message = `Connected to ${s.url}`;
                break;
            case "closed":
                conn_message = `Error connecting to ${s.url}: ${s.error}`;
                break;
        }
        const conn_info = html`<div class="rpc-status ${s.status}">
            ${conn_message}
        </div>`;

        return html`
            ${conn_info}
            <gl-console-output>...</gl-console-output>
        `;
    }
}
