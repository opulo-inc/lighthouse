/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ReconnectingWebSocketStatus } from "@glimmer/common/websocket";
import { watch } from "@glimmer/common/yrsa";
import "@glimmer/components/connecting-to-host";
import "@glimmer/components/shell";
import { GlActivityBar, GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, state } from "@glimmer/lit";
import { connectionStatus, createWebSocket, Meta } from "@glimmer/rpc";

import appStyles from "./app.styles";
import "./flight";
import "./job";
import "./jobs";
import "./preflight";
import "./settings";
import { actions, store, type Mode } from "./stores/app";

@element
export class GlDogfoodApp extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, appStyles];

    @state()
    connected: boolean = false;

    @watch(store.leaves.mode)
    accessor _mode!: Mode;

    @watch(connectionStatus)
    accessor _connectionStatus!: ReconnectingWebSocketStatus;

    @watch(Meta.isBusy)
    accessor _isBusy!: boolean;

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
            ${this._renderTitlebar()} ${this._renderActivityBar()}
            <div style="display: contents" slot="main">${this._renderActivity()}</div>
        </gl-shell>`;
    }

    private _renderActivityBar() {
        const { _mode } = this;

        return html`<gl-activity-bar slot="activity-bar" @change=${this._handleActivityBarChange}>
            <gl-activity-bar-item
                value="edit_job"
                icon="assignment"
                ?selected=${_mode === "edit_job"}
                ?disabled=${!["edit_job"].includes(_mode)}></gl-activity-bar-item>
            <gl-activity-bar-item
                value="manage_jobs"
                icon="folder"
                ?selected=${_mode === "manage_jobs"}
                ?disabled=${!["edit_job", "manage_jobs", "edit_settings"].includes(_mode)}></gl-activity-bar-item>
            <gl-activity-bar-item
                value="setup_wizard"
                slot="end"
                icon="tour"
                ?selected=${_mode === "setup_wizard"}
                ?disabled=${!["setup_wizard", "edit_settings"].includes(_mode)}></gl-activity-bar-item>
            <gl-activity-bar-item
                value="edit_settings"
                slot="end"
                icon="settings"
                ?selected=${_mode === "edit_settings"}
                ?disabled=${!["setup_wizard", "edit_settings", "manage_jobs", "edit_job"].includes(
                    _mode,
                )}></gl-activity-bar-item>
        </gl-activity-bar>`;
    }

    private _renderTitlebar() {
        const { _isBusy } = this;

        return html`<gl-title-bar slot="title-bar" icon="moon_stars">
            <div slot="title">Glimmer</div>
            ${_isBusy ? html`<gl-icon spin title="host is busy"></gl-icon>` : nothing}
        </gl-title-bar>`;
    }

    private _renderActivity() {
        const mode = this._mode;

        switch (mode) {
            case "initializing":
                return html`<div>Initializing...</div>`;
            case "edit_settings":
                return html`<df-settings></df-settings>`;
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

    private async _handleActivityBarChange(event: Event) {
        const selected = (event.target as GlActivityBar).selected;

        switch (selected) {
            case "edit_job":
                return;
            case "manage_jobs":
                return await actions.manageJobs();
            case "setup_wizard":
                return await actions.setupWizard();
            case "edit_settings":
                return await actions.editSettings();
            default:
                console.error("unhandled selection", selected);
                return;
        }
    }
}
