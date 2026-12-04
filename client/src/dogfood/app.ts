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
import { element, html, state } from "@glimmer/lit";
import { connectionStatus, createWebSocket, Meta } from "@glimmer/rpc";

import appStyles from "./app.styles";
import "./flight";
import "./job";
import "./preflight";
import "./projects";
import "./settings";
import "./setup-wizard";
import { actions, store, type BuildInfo, type Mode } from "./stores/app";
import "./wizards";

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

    @state()
    buildInfo: BuildInfo | null = null;

    override connectedCallback(): void {
        createWebSocket();
        super.connectedCallback();

        void (async () => {
            this.buildInfo = await actions.getBuildInfo();
        })();
    }

    override render() {
        const { _connectionStatus } = this;

        let content;

        if (_connectionStatus == "connected") {
            content = this._renderShell();
        } else {
            content = html`<gl-connecting-to-host .status=${_connectionStatus}></gl-connecting-to-host>`;
        }

        return html`<gl-theme> ${content} ${this._renderFeedbackDialog()} </gl-theme>`;
    }

    private _renderFeedbackDialog() {
        return html`<gl-dialog id="feedback-dialog" icon="bug_report" size="medium" label="Feedback" dismissable>
            <ul>
                <li>
                    <a target="_blank" href="https://github.com/opulo-inc/lighthouse/discussions/categories/questions"
                        >Ask a question</a
                    >
                </li>
                <li><a target="_blank" href="https://github.com/opulo-inc/lighthouse/issues">Report a bug</a></li>
                <li>
                    <a
                        target="_blank"
                        href="https://github.com/opulo-inc/lighthouse/discussions/categories/feature_requests"
                        >Request a feature</a
                    >
                </li>
                <li><a target="_blank" href="https://discordapp.com/invite/TCwy6De">Join our Discord</a></li>
            </ul>
        </gl-dialog>`;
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
                value="manage_projects"
                icon="folder"
                ?selected=${_mode === "manage_projects"}
                ?disabled=${!["edit_job", "manage_projects", "edit_settings"].includes(_mode)}></gl-activity-bar-item>
            <gl-activity-bar-item
                value="edit_settings"
                slot="end"
                icon="settings"
                ?selected=${_mode === "edit_settings" || _mode === "wizard"}
                ?disabled=${!["setup_wizard", "edit_settings", "manage_projects", "edit_job"].includes(
                    _mode,
                )}></gl-activity-bar-item>
        </gl-activity-bar>`;
    }

    private _renderTitlebar() {
        const { _isBusy } = this;

        return html`<gl-title-bar slot="title-bar">
            <gl-badge variant="ghost" class="build-info">${this.buildInfo?.revision ?? "unknown version"}</gl-badge>
            ${_isBusy
                ? html`<gl-icon class="host-status" spin title="host is busy"></gl-icon>`
                : html`<gl-icon class="host-status" title="host connected">signal_wifi_4_bar</gl-icon>`}
            <gl-button
                variant="primary"
                quiet
                action
                icon="bug_report"
                invoke-action="open"
                invoke-target="feedback-dialog"></gl-button>
        </gl-title-bar>`;
    }

    private _renderActivity() {
        const mode = this._mode;

        switch (mode) {
            case "initializing":
                return html`<div>Initializing...</div>`;
            case "edit_settings":
                return html`<df-settings></df-settings>`;
            case "manage_projects":
                return html`<df-manage-projects></df-manage-projects>`;
            case "edit_job":
                return html`<df-setup-job></df-setup-job>`;
            case "wizard":
                return html`<df-wizard></df-wizard>`;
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
            case "manage_projects":
                return await actions.manageProjects();
            case "edit_settings":
                return await actions.editSettings();
            default:
                console.error("unhandled selection", selected);
                return;
        }
    }
}
