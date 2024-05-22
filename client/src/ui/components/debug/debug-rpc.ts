/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { BoundedDeque } from "@glimmer/base/array";
import type { Request, Response } from "@glimmer/base/jsonrpc";
import { WithDisposable, customElement, html, nothing, state, useStore } from "@glimmer/base/lit";
import { connectionStore, type ConnectionState } from "@glimmer/core";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/badge";
import "../../elements/icon";
import "../../elements/layout";
import "../../elements/shoelace";
import styles from "./debug-rpc.styles";

@customElement("gl-debug-rpc")
export class GlDebugRPC extends WithDisposable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    private _entries = new BoundedDeque<LogEntry>(50);

    @useStore(connectionStore)
    private _connection?: ConnectionState;

    @state()
    private _lastHeartbeat: number = 0;

    override connectedCallback(): void {
        super.connectedCallback();

        const conn = connectionStore.connection;

        this.addDisposables(
            conn.onResponseRecv((r) => {
                this._entries.pushEnd({ response: r });
                this.requestUpdate();
            }),
            conn.onRequestSend((r) => {
                this._entries.pushEnd({ request: r });
                this.requestUpdate();
            }),
            conn.subscribe<{ ts: number }>("event.heartbeat", ({ ts }) => {
                this._lastHeartbeat = ts;
            }),
        );
    }

    override render() {
        const { state, url, error } = this._connection ?? {};

        if (!state) {
            return nothing;
        }

        let conn_message;
        switch (state) {
            case "none":
                conn_message = `Not connected`;
                break;
            case "connecting":
                conn_message = `Connecting to ${url}...`;
                break;
            case "ready":
                conn_message = `Connected to ${url}`;
                break;
            case "closed":
                conn_message = `Error connecting to ${url}: ${error}`;
                break;
        }

        return html`<div class="rpc-status ${state}">${conn_message}, last heartbeat at ${this._lastHeartbeat}</div>
            <gl-list class="rpc-log">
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
                            <span><gl-badge>🡲 ${r.id}</gl-badge></span>
                            <span>${r.method}</span>
                            <span id=${id} class="truncate">${JSON.stringify(r)}</span>
                            ${copyBtn}
                        </gl-list-item>`;
                    } else if (entry.response) {
                        const r = entry.response;
                        return html`<gl-list-item>
                            <span><gl-badge variant="success">🡰 ${r.id}</gl-badge></span>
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
