/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import "@glimmer/components/connecting-to-host";
import "@glimmer/components/shell";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { connectionStore, initializeWithDefaultConnection, type ConnectionState } from "@glimmer/stores/connection";

import { cameraioStore } from "@glimmer/stores/cameraio";
import { frameworkStore } from "./stores/framework";

import "./flight";
import "./preflight";
import "./setup-job";

import appStyles from "./app.styles";

@element
export class GlDogfoodApp extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, appStyles];

    private _connectionState = useSelector(
        this,
        connectionStore.select(({ state, error }) => ({ state, error })),
    );

    private _appState = useSelector(
        this,
        frameworkStore.select((state) => state),
    );

    override connectedCallback(): void {
        (async () => {
            await initializeWithDefaultConnection().connect();
            frameworkStore.get().initialize();
            cameraioStore.get().initialize();
        })().catch((error) => {
            console.error(error);
        });

        super.connectedCallback();
    }

    override render() {
        const { state, error } = this._connectionState.get();

        if (state != "ready") {
            return html`<gl-theme>
                <gl-connecting-to-host .state=${state} .error=${error}></gl-connecting-to-host>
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
        const { state } = this._connectionState.get();
        const stateIcons: Record<ConnectionState["state"], string> = {
            none: "signal_wifi_bad",
            ready: "wifi",
            connecting: "signal_wifi_statusbar_not_connected",
            closed: "signal_wifi_bad",
        };

        return html`<gl-title-bar slot="title-bar" icon="pets">
            <div slot="title">Dogfood</div>
            <gl-icon>${stateIcons[state ?? "none"]}</gl-icon>
        </gl-title-bar>`;
    }

    private _renderActivity() {
        const { activities } = this._appState.get();

        if (activities["/main/setup_job"]) {
            return html`<df-setup-job></df-setup-job>`;
        }
        if (activities["/main/preflight"]) {
            return html`<df-preflight></df-preflight>`;
        }
        if (activities["/main/flight"]) {
            return html`<df-flight></df-flight>`;
        }

        return this._renderState();
    }

    private _renderState() {
        const state = this._appState.get();
        return html`<pre>${JSON.stringify(state, null, 2)}</pre>`;
    }
}
