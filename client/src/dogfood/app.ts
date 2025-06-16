/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import "@glimmer/components/connecting-to-host";
import "@glimmer/components/shell";
import { GlimmerElement } from "@glimmer/elements";
import { LocationHashSource, RouteController, element, html } from "@glimmer/lit";
import { connectionStore, initializeWithDefaultConnection, type ConnectionState } from "@glimmer/stores/connection";

import "./activities/default-activity";
import "./activities/flight-activity";
import "./activities/preflight-activity";

import { cameraioStore } from "@glimmer/stores/cameraio";
import appStyles from "./app.styles";
import { dogfoodStore } from "./stores/dogfood";

@element
export class GlDogfoodApp extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, appStyles];

    protected _router = new RouteController(this);

    private _connectionState = useSelector(
        this,
        connectionStore.select(({ state, error }) => ({ state, error })),
    );

    private _currentActivity = useSelector(
        this,
        dogfoodStore.select(({ current_activity }) => current_activity),
    );

    override connectedCallback(): void {
        (async () => {
            await initializeWithDefaultConnection().connect();
            dogfoodStore.get().initialize();
            cameraioStore.get().initialize();
        })().catch((error) => {
            console.error(error);
        });

        this._buildRoutes();

        super.connectedCallback();

        if (!this._router.current) {
            void this._router.goto("/default");
        }
    }

    private _buildRoutes() {
        this._router.source = new LocationHashSource();

        this._router.add("/default", {
            render() {
                return html`<gl-dogfood-job-config></gl-dogfood-job-config>`;
            },
        });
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
        const currentActivity = this._currentActivity.get();

        switch (currentActivity) {
            case "default":
                return html`<gl-dogfood-default-activity></gl-dogfood-default-activity>`;
            case "preflight":
                return html`<gl-dogfood-preflight-activity></gl-dogfood-preflight-activity>`;
            case "flight":
                return html`<gl-dogfood-flight-activity></gl-dogfood-flight-activity>`;
            default:
                return html`<div>
                    Hrm, something went wrong- current activity is ${currentActivity} which isn't handled by the UI.
                </div>`;
        }
    }
}
