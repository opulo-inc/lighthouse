/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector, useStore } from "@glimmer/common/yrsa";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing } from "@glimmer/lit";
import { connectionStore } from "@glimmer/stores/connection";
import { connectionDebugStore, type LogEntry } from "@glimmer/stores/connection-debug";
import styles from "./debug-rpc.styles";

@element
export class GlDebugRpc extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _connectionState = useSelector(
        this,
        connectionStore.select(({ state, url, error }) => ({
            state,
            url,
            error,
        })),
    );
    private _debugState = useStore(this, connectionDebugStore);

    override render() {
        const { state, url, error } = this._connectionState.get();
        const { logs, lastHeartbeat } = this._debugState.get();
        const stateMessage = this._stateMessage(state, url, error);

        return html`<div class="rpc-status ${state}">${stateMessage}, last heartbeat at ${lastHeartbeat}</div>
            <gl-list class="rpc-log"> ${logs.map((entry, index) => this._renderLogEntry(entry, index))} </gl-list>`;
    }

    private _stateMessage(state: string, url: string | null, error: string | null) {
        switch (state) {
            case "none":
                return `Not connected`;
            case "connecting":
                return `Connecting to ${url}...`;
            case "ready":
                return `Connected to ${url}`;
            case "closed":
                return `Error connecting to ${url}: ${error}`;
            default:
                return `Unknown state`;
        }
    }

    private _renderLogEntry({ request, response, notification }: LogEntry, index: number) {
        const htmlId = `rpc-debug-entry-${index}`;
        const arrow = request ? "🡲" : "🡰";
        const badgeVariant = request ? "primary" : notification ? "accent" : response?.error ? "danger" : "success";
        const info = JSON.stringify(
            notification?.params ?? request?.params ?? response?.result ?? response?.error ?? request ?? response,
        );
        const r = request ?? response ?? notification;

        if (!r) {
            return nothing;
        }

        return html`<gl-list-item>
            <span><gl-badge variant=${badgeVariant}>${arrow} ${r.id ?? "*"}</gl-badge></span>
            <span>${r.method}</span>
            <span id=${htmlId} class="truncate">${info.slice(0, 500)}</span>
            <span>
                <gl-copy-to-clipboard .value=${info}></gl-copy-to-clipboard>
            </span>
        </gl-list-item>`;
    }
}
