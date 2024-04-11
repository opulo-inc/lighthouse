/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement, property } from "lit/decorators.js";
import { BoundedDeque } from "../base/array";
import type { Request, Response } from "../base/jsonrpc/connection";
import { WithDisposable } from "../base/lit/disposable";
import type { GlimmerState } from "../core/glimmer";
import { glimmer } from "../core/globals";
import "./shoelace";
import baseStyles from "./styles";

@customElement("gl-rpc-debug")
export class GlRPCDebugElement extends WithDisposable(LitElement) {
    static override styles = [
        baseStyles,
        css`
            :host {
                height: 100%;
                display: flex;
                flex-direction: column;
                font-family: var(--sl-font-sans);
                font-size: var(--sl-font-size-small);
                font-weight: var(--sl-font-weight-normal);
                line-height: var(--sl-line-height-normal);
            }

            .rpc-status {
                color: var(--sl-color-neutral-900);
                white-space: nowrap;
                padding: var(--sl-spacing-x-small);
            }
            .rpc-status.ready {
                color: var(--sl-color-success-600);
            }
            .rpc-status.closed {
                color: var(--sl-color-danger-600);
            }

            ul,
            li {
                all: unset;
                box-sizing: inherit;
                font: inherit;
            }

            ul {
                background-color: var(--sl-color-neutral-50);
                display: grid;
                max-height: 100%;
                overflow-y: auto;
                grid-template-columns: min-content min-content 1fr;
                grid-template-rows: min-content;
            }

            li {
                display: contents;
            }

            li:nth-child(even) span {
                background-color: var(--sl-color-neutral-100);
            }

            li span {
                display: block;
                padding: var(--sl-spacing-x-small);
            }

            li span:last-child {
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
            }
        `,
    ];

    @property({ attribute: false })
    private _connectionState: GlimmerState["connection"] = { status: "none" };
    private _entries = new BoundedDeque<LogEntry>(50);

    override connectedCallback(): void {
        super.connectedCallback();

        this._connectionState = glimmer.state.connection;

        this.addDisposables(
            glimmer.onStateChange((state) => {
                this._connectionState = state.connection;
            }),
            glimmer.rpc.connection.onResponseRecv((r) => {
                this._entries.pushEnd({ response: r });
                this.requestUpdate();
            }),
            glimmer.rpc.connection.onRequestSend((r) => {
                this._entries.pushEnd({ request: r });
                this.requestUpdate();
            }),
        );
    }

    override render() {
        const s = this._connectionState;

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

        return html`<div class="rpc-status ${s.status}">${conn_message}</div>
            <ul class="rpc-log">
                ${this._entries.map((entry) => {
                    if (entry.request) {
                        const r = entry.request;
                        return html`<li>
                            <span><sl-badge>${r.id} 🡲</sl-badge></span>
                            <span>${r.method}</span>
                            <span>${JSON.stringify(r)}</span>
                        </li>`;
                    } else if (entry.response) {
                        const r = entry.response;
                        return html`<li>
                            <span><sl-badge>🡰 ${r.id}</sl-badge></span>
                            <span>${r.method}</span>
                            <span>${JSON.stringify(r)}</span>
                        </li>`;
                    } else {
                        return;
                    }
                })}
            </ul>`;
    }
}

type LogEntry = { request?: Request; response?: Response };
