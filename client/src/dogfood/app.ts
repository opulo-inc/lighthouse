/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector, watch } from "@glimmer/common/yrsa";
import "@glimmer/components/connecting-to-host";
import "@glimmer/components/shell";
import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import { connectionStore, initializeWithDefaultConnection, type ConnectionState } from "@glimmer/stores/connection";

import { cameraioStore } from "@glimmer/stores/cameraio";
import { store, type App } from "./stores/app";

// import "./flight";
import "./job";
import "./preflight";

import appStyles from "./app.styles";

@element
export class GlDogfoodApp extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, appStyles];

    private _connectionState = useSelector(
        this,
        connectionStore.select(({ state, error }) => ({ state, error })),
    );

    @watch(store.leaves.mode)
    accessor _mode!: App["mode"];

    override connectedCallback(): void {
        (async () => {
            await initializeWithDefaultConnection().connect();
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
        const mode = this._mode;

        switch (mode) {
            case "idle":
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
