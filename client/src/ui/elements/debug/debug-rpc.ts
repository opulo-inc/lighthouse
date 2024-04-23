/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html, nothing } from "lit";
import { customElement, state } from "lit/decorators.js";
import { BoundedDeque } from "../../../base/array";
import type { Request, Response } from "../../../base/jsonrpc/connection";
import { WithDisposable } from "../../../base/lit/disposable";
import { getGlimmer } from "../../../core/globals";
import type { GlimmerHostConnectionState } from "../../../core/state";
import { GlimmerElement } from "../../internals/glimmer-element";
import { glimmerState } from "../../internals/glimmer-state";
import "../../internals/shoelace";
import "../icon/icon";
import styles from "./debug-rpc.styles";

@customElement("gl-debug-rpc")
export class GlRPCDebug extends WithDisposable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    private _entries = new BoundedDeque<LogEntry>(50);

    @glimmerState("connection")
    private _connection?: GlimmerHostConnectionState;

    @state()
    private _lastHeartbeat: number = 0;

    override connectedCallback(): void {
        super.connectedCallback();

        const glimmer = getGlimmer();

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
                this._lastHeartbeat = (n.params as Record<string, number>)["ts"] as number;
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
                            <span id=${id} class="truncate">${JSON.stringify(r)}</span>
                            ${copyBtn}
                        </li>`;
                    } else if (entry.response) {
                        const r = entry.response;
                        return html`<li>
                            <span><sl-badge>🡰 ${r.id}</sl-badge></span>
                            <span>${r.method}</span>
                            <span id=${id} class="truncate">${JSON.stringify(r)}</span>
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
