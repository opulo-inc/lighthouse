/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, html } from "lit";
import { customElement, state } from "lit/decorators.js";
import { BoundedDeque } from "../base/array";
import type { Request, Response } from "../base/jsonrpc/connection";
import { WithDisposable } from "../base/lit/disposable";
import { glimmer } from "../core/globals";
import { GlimmerStateController } from "./controllers/glimmer-state";
import "./icon";
import "./shoelace";
import baseStyles from "./styles/base";

@customElement("gl-rpc-debug")
export class GlRPCDebugElement extends WithDisposable(LitElement) {
    static override styles = [
        baseStyles,
        css`
            :host {
                height: 100%;
                display: flex;
                flex-direction: column;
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
                grid-template-columns: min-content min-content 1fr min-content;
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

            li span.truncate {
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
            }
        `,
    ];

    private _glimmerState = new GlimmerStateController(this, "connection");
    private _entries = new BoundedDeque<LogEntry>(50);

    @state()
    private _lastHeartbeat: number = 0;

    override connectedCallback(): void {
        super.connectedCallback();

        this.addDisposables(
            glimmer.rpc.connection.onResponseRecv((r) => {
                this._entries.pushEnd({ response: r });
                this.requestUpdate();
            }),
            glimmer.rpc.connection.onRequestSend((r) => {
                this._entries.pushEnd({ request: r });
                this.requestUpdate();
            }),
            glimmer.rpc.connection.subscribe("event.heartbeat", (n) => {
                this._lastHeartbeat = (n.params as Record<string, number>)[
                    "ts"
                ] as number;
            }),
        );
    }

    override render() {
        const s = this._glimmerState.value.connection;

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

        return html`<div class="rpc-status ${s.status}">
                ${conn_message}, last heartbeat at ${this._lastHeartbeat}
            </div>
            <ul class="rpc-log is-monospace">
                ${this._entries.map((entry, index) => {
                    const id = `rpc-debug-entry-${index}`;
                    const copyBtn = html`<span
                        ><sl-copy-button from=${id}>
                            <gl-icon slot="copy-icon">content_copy</gl-icon>
                        </sl-copy-button></span
                    >`;
                    if (entry.request) {
                        const r = entry.request;
                        return html`<li>
                            <span><sl-badge>🡲 ${r.id}</sl-badge></span>
                            <span>${r.method}</span>
                            <span id=${id} class="truncate"
                                >${JSON.stringify(r)}</span
                            >
                            ${copyBtn}
                        </li>`;
                    } else if (entry.response) {
                        const r = entry.response;
                        return html`<li>
                            <span><sl-badge>🡰 ${r.id}</sl-badge></span>
                            <span>${r.method}</span>
                            <span id=${id} class="truncate"
                                >${JSON.stringify(r)}</span
                            >
                            ${copyBtn}
                        </li>`;
                    } else {
                        return;
                    }
                })}
            </ul>`;
    }
}

type LogEntry = { request?: Request; response?: Response };
