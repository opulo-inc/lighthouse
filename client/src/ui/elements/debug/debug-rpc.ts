/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { BoundedDeque } from "@glimmer/base/array";
import type { Request, Response } from "@glimmer/base/jsonrpc";
import { WithDisposable, customElement, html, nothing, state } from "@glimmer/base/lit";
import type { GlimmerHostConnectionState } from "@glimmer/core";
import { GlimmerElement, glimmer, glimmerState } from "@glimmer/ui/internals";
import "../icon";
import "../layout";
import "../shoelace";
import styles from "./debug-rpc.styles";

@customElement("gl-debug-rpc")
export class GlDebugRPC extends WithDisposable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    private _entries = new BoundedDeque<LogEntry>(50);

    @glimmerState("connection")
    private _connection?: GlimmerHostConnectionState;

    @state()
    private _lastHeartbeat: number = 0;

    override connectedCallback(): void {
        super.connectedCallback();

        this.addDisposables(
            this[glimmer].rpc.connection.onResponseRecv((r) => {
                this._entries.pushEnd({ response: r });
                this.requestUpdate();
            }),
            this[glimmer].rpc.connection.onRequestSend((r) => {
                this._entries.pushEnd({ request: r });
                this.requestUpdate();
            }),
            this[glimmer].rpc.connection.subscribe<{ ts: number }>("event.heartbeat", ({ ts }) => {
                this._lastHeartbeat = ts;
            }),
        );
    }

    override render() {
        const s = this._connection;

        if (!s) {
            return nothing;
        }

        let conn_message;
        switch (s.state) {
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

        return html`<div class="rpc-status ${s.state}">${conn_message}, last heartbeat at ${this._lastHeartbeat}</div>
            <gl-list class="rpc-log is-monospace">
                ${this._entries.map((entry, index) => {
                    const id = `rpc-debug-entry-${index}`;
                    const copyBtn = html`<span>
                        <sl-copy-button from=${id}>
                            <gl-icon slot="copy-icon">content_copy</gl-icon>
                        </sl-copy-button>
                    </span>`;
                    if (entry.request) {
                        const r = entry.request;
                        return html`<gl-list-item>
                            <span><sl-badge>🡲 ${r.id}</sl-badge></span>
                            <span>${r.method}</span>
                            <span id=${id} class="truncate">${JSON.stringify(r)}</span>
                            ${copyBtn}
                        </gl-list-item>`;
                    } else if (entry.response) {
                        const r = entry.response;
                        return html`<gl-list-item>
                            <span><sl-badge variant="success">🡰 ${r.id}</sl-badge></span>
                            <span>${r.method}</span>
                            <span id=${id} class="truncate">${JSON.stringify(r)}</span>
                            ${copyBtn}
                        </gl-list-item>`;
                    } else {
                        return;
                    }
                })}
            </gl-list>`;
    }
}

type LogEntry = { request?: Request; response?: Response };
