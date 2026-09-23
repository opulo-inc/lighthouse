/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ReconnectingWebSocketStatus } from "@glimmer/common/websocket";
import { watch } from "@glimmer/common/yrsa";
import "@glimmer/components/connecting-to-host";
import "@glimmer/components/shell";
import { GlimmerElement } from "@glimmer/elements";
import { element, html, state } from "@glimmer/lit";
import { connectionStatus, createWebSocket } from "@glimmer/rpc";

import appStyles from "./app.styles";
import "./flight";
import "./job";
import "./jobs";
import "./preflight";
import { store, type Mode } from "./stores/app";

@element
export class GlDogfoodApp extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, appStyles];

    @state()
    connected: boolean = false;

    @watch(store.leaves.mode)
    accessor _mode!: Mode;

    @watch(connectionStatus)
    accessor _connectionStatus!: ReconnectingWebSocketStatus;

    override connectedCallback(): void {
        createWebSocket();
        super.connectedCallback();
    }

    override render() {
        const { _connectionStatus } = this;

        if (_connectionStatus !== "connected") {
            return html`<gl-theme>
                <gl-connecting-to-host .status=${_connectionStatus}></gl-connecting-to-host>
            </gl-theme>`;
        }

        return html`<gl-theme>${this._renderShell()}</gl-theme>`;
    }

    private _renderShell() {
        return html`<gl-shell>
            ${this._renderTitlebar()}
            <div style="display: contents" slot="main">${this._renderActivity()}</div>
        </gl-shell>`;
    }

    private _renderTitlebar() {
        const { _connectionStatus } = this;
        const icon = {
            connected: "wifi",
            connecting: "signal_wifi_statusbar_not_connected",
            failed: "signal_wifi_bad",
        }[_connectionStatus];

        return html`<gl-title-bar slot="title-bar" icon="pets">
            <div slot="title">Dogfood</div>
            <gl-icon>${icon}</gl-icon>
        </gl-title-bar>`;
    }

    private _renderActivity() {
        const mode = this._mode;

        switch (mode) {
            case "initializing":
                return html`<div>Initializing...</div>`;
            case "manage_jobs":
                return html`<df-manage-jobs></df-manage-jobs>`;
            case "edit_job":
                return html`<df-setup-job></df-setup-job>`;
            case "preflight":
                return html`<df-preflight></df-preflight>`;
            case "flight":
                return html`<df-flight></df-flight>`;
            default:
                return this._renderState();
        }
    }

    private _renderState() {
        const state = store.get();
        return html`<pre>${JSON.stringify(state, null, 2)}</pre>`;
    }
}
